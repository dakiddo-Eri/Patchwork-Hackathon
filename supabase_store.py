import base64
import binascii
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid

from api.auth import get_config


PROJECTS_TABLE = "/rest/v1/projects"
REVIEWERS_TABLE = "/rest/v1/reviewers"
SCREENSHOT_BUCKET = "project-screenshots"
MAX_SCREENSHOT_BYTES = 2 * 1024 * 1024


class StoreError(RuntimeError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def is_configured():
    config = get_config()
    return bool(config["supabase_url"] and config["supabase_service_role_key"])


def _request(path, method="GET", data=None, content_type="application/json", prefer=None):
    config = get_config()
    base_url = config["supabase_url"]
    service_key = config["supabase_service_role_key"]
    if not base_url or not service_key:
        raise StoreError(503, "Project storage is not configured.")

    try:
        parsed_url = urllib.parse.urlsplit(base_url)
        local_http = parsed_url.scheme == "http" and parsed_url.hostname in {
            "localhost",
            "127.0.0.1",
            "::1",
        }
    except ValueError as error:
        raise StoreError(503, "Project storage URL is invalid. Use the Supabase project URL.") from error

    if (
        not (parsed_url.scheme == "https" or local_http)
        or not parsed_url.netloc
        or parsed_url.path not in ("", "/")
        or parsed_url.query
        or parsed_url.fragment
        or any(character.isspace() or ord(character) < 32 for character in base_url)
    ):
        raise StoreError(503, "Project storage URL is invalid. Use the Supabase project URL.")
    if any(character.isspace() or ord(character) < 32 for character in service_key):
        raise StoreError(503, "Project storage key must be a single-line value.")

    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Accept": "application/json",
    }
    body = None
    if data is not None:
        headers["Content-Type"] = content_type
        body = data if isinstance(data, bytes) else json.dumps(data).encode("utf-8")
    if prefer:
        headers["Prefer"] = prefer

    try:
        request = urllib.request.Request(
            f"{base_url}{path}", data=body, headers=headers, method=method
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            content = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        print(f"Supabase request failed with HTTP {error.code}: {detail[:500]}")
        raise StoreError(502, "Project storage request failed.") from error
    except urllib.error.URLError as error:
        print(f"Supabase request failed: {type(error.reason).__name__}")
        raise StoreError(502, "Project storage is unavailable.") from error
    except (TypeError, ValueError, UnicodeError) as error:
        print(f"Supabase request configuration is invalid: {type(error).__name__}")
        raise StoreError(503, "Project storage configuration is invalid.") from error

    if not content:
        return None
    try:
        return json.loads(content)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise StoreError(502, "Project storage returned an invalid response.") from error


def list_projects(status=None):
    query = {
        "select": "*",
        "order": "created_at.desc",
    }
    if status and status != "all":
        query["status"] = f"eq.{status}"
    result = _request(f"{PROJECTS_TABLE}?{urllib.parse.urlencode(query)}")
    if not isinstance(result, list):
        raise StoreError(502, "Project storage returned an invalid project list.")
    return result


def list_user_projects(user_sub):
    query = {
        "select": "*",
        "order": "created_at.desc",
        "submitted_by_sub": f"eq.{user_sub}",
    }
    result = _request(f"{PROJECTS_TABLE}?{urllib.parse.urlencode(query)}")
    if not isinstance(result, list):
        raise StoreError(502, "Project storage returned an invalid project list.")
    return result


def insert_project(project):
    result = _request(
        PROJECTS_TABLE,
        method="POST",
        data=project,
        prefer="return=representation",
    )
    if not isinstance(result, list) or not result:
        raise StoreError(502, "Project storage did not confirm the submission.")
    return result[0]


def update_project(project_id, values):
    query = urllib.parse.urlencode({"id": f"eq.{project_id}"})
    result = _request(
        f"{PROJECTS_TABLE}?{query}",
        method="PATCH",
        data=values,
        prefer="return=representation",
    )
    if not isinstance(result, list):
        raise StoreError(502, "Project storage returned an invalid update response.")
    return result[0] if result else None


def delete_project(project_id):
    query = urllib.parse.urlencode({"id": f"eq.{project_id}"})
    _request(f"{PROJECTS_TABLE}?{query}", method="DELETE")


def list_reviewers():
    result = _request(f"{REVIEWERS_TABLE}?select=email&order=email.asc")
    if not isinstance(result, list):
        raise StoreError(502, "Project storage returned an invalid reviewer list.")
    return [
        row["email"]
        for row in result
        if isinstance(row, dict) and isinstance(row.get("email"), str)
    ]


def is_reviewer(email):
    query = urllib.parse.urlencode(
        {"select": "email", "email": f"eq.{email}", "limit": "1"}
    )
    result = _request(f"{REVIEWERS_TABLE}?{query}")
    return isinstance(result, list) and bool(result)


def add_reviewer(email):
    _request(
        REVIEWERS_TABLE,
        method="POST",
        data={"email": email},
        prefer="resolution=merge-duplicates,return=minimal",
    )


def remove_reviewer(email):
    query = urllib.parse.urlencode({"email": f"eq.{email}"})
    _request(f"{REVIEWERS_TABLE}?{query}", method="DELETE")


def upload_screenshot(data_url):
    match = re.fullmatch(
        r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/]*={0,2})", data_url
    )
    if not match:
        raise StoreError(400, "Screenshot must be a PNG, JPEG, or WebP image.")

    image_type, encoded = match.groups()
    try:
        image = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise StoreError(400, "Screenshot data is invalid.") from error
    if not image or len(image) > MAX_SCREENSHOT_BYTES:
        raise StoreError(400, "Screenshot must be smaller than 2 MB.")

    signatures = {
        "png": image.startswith(b"\x89PNG\r\n\x1a\n"),
        "jpeg": image.startswith(b"\xff\xd8\xff"),
        "webp": len(image) >= 12 and image[:4] == b"RIFF" and image[8:12] == b"WEBP",
    }
    if not signatures[image_type]:
        raise StoreError(400, "Screenshot content does not match its file type.")

    extension = "jpg" if image_type == "jpeg" else image_type
    object_path = f"{uuid.uuid4()}.{extension}"
    encoded_path = urllib.parse.quote(object_path, safe="")
    _request(
        f"/storage/v1/object/{SCREENSHOT_BUCKET}/{encoded_path}",
        method="POST",
        data=image,
        content_type=f"image/{image_type}",
        prefer=None,
    )
    url = (
        f"{get_config()['supabase_url']}/storage/v1/object/public/"
        f"{SCREENSHOT_BUCKET}/{encoded_path}"
    )
    return url, object_path


def remove_screenshot(object_path):
    encoded_path = urllib.parse.quote(object_path, safe="")
    _request(
        f"/storage/v1/object/{SCREENSHOT_BUCKET}/{encoded_path}",
        method="DELETE",
    )
