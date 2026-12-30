import json
import re
import urllib.parse
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler

import supabase_store as store
from api.auth import get_session_account, is_owner


MAX_REQUEST_BYTES = 4 * 1024 * 1024
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
VALID_STATUSES = {"pending", "approved", "rejected", "all"}


def public_project(row, include_owner=False, include_review_note=False):
    project = {
        "id": row["id"],
        "title": row["title"],
        "city": row["city"],
        "requirement": row["requirement"],
        "description": row["description"],
        "hours": row["hours"],
        "demoUrl": row["demo_url"],
        "repoUrl": row["repo_url"],
        "hackatimeUrl": row.get("hackatime_url") or "",
        "screenshot": row["screenshot_url"],
        "status": row["status"],
        "createdAt": row["created_at"],
    }
    if include_owner:
        project["ownerEmail"] = row["submitted_by_email"]
    if include_review_note:
        review_note = row.get("review_note")
        if not isinstance(review_note, str):
            raise store.StoreError(
                503, "Supabase is missing the review-note column. Run supabase/schema.sql."
            )
        project["reviewNote"] = review_note
    return project


class handler(BaseHTTPRequestHandler):
    def send_json(self, status, value):
        body = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def current_account(self):
        account = get_session_account(self)
        if not account:
            self.send_json(HTTPStatus.UNAUTHORIZED, {"error": "Sign in with Hack Club first."})
            return None
        return account

    def has_reviewer_access(self, account):
        return is_owner(account) or store.is_reviewer(account["email"].strip().casefold())

    def reviewer_account(self):
        account = self.current_account()
        if not account:
            return None
        try:
            if not self.has_reviewer_access(account):
                self.send_json(HTTPStatus.FORBIDDEN, {"error": "Reviewer access is required."})
                return None
        except store.StoreError as error:
            self.handle_store_error(error)
            return None
        return account

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid request body length."})
            return None
        if length < 0 or length > MAX_REQUEST_BYTES:
            self.send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Request is too large."})
            return None
        try:
            body = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Request body must be valid JSON."})
            return None
        if not isinstance(body, dict):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Request body must be a JSON object."})
            return None
        return body

    def same_origin(self):
        origin = self.headers.get("Origin", "")
        forwarded_host = self.headers.get("X-Forwarded-Host", "")
        expected_host = forwarded_host.split(",")[0].strip() or self.headers.get("Host", "")
        return bool(origin and expected_host and urllib.parse.urlsplit(origin).netloc.casefold() == expected_host.casefold())

    def project_id(self):
        value = urllib.parse.parse_qs(
            urllib.parse.urlsplit(self.path).query, keep_blank_values=True
        ).get("id", [""])[0]
        try:
            return str(uuid.UUID(value))
        except (ValueError, AttributeError):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "A valid project ID is required."})
            return None

    def handle_store_error(self, error):
        self.send_json(error.status, {"error": str(error)})

    def do_GET(self):
        try:
            query = urllib.parse.parse_qs(
                urllib.parse.urlsplit(self.path).query, keep_blank_values=True
            )
            action = query.get("action", ["public"])[0]

            if action == "permissions":
                account = self.current_account()
                if not account:
                    return
                owner = is_owner(account)
                reviewer = owner or store.is_reviewer(account["email"].strip().casefold())
                self.send_json(
                    HTTPStatus.OK,
                    {
                        "account": {
                            "email": account["email"],
                            "name": account.get("name", ""),
                        },
                        "isReviewer": reviewer,
                        "isOwner": owner,
                    },
                )
                return

            if action == "queue":
                if not self.reviewer_account():
                    return
                status = query.get("status", ["all"])[0]
                if status not in VALID_STATUSES:
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid project status."})
                    return
                projects = store.list_projects(status)
                self.send_json(
                    HTTPStatus.OK,
                    {
                        "projects": [
                            public_project(row, include_owner=True, include_review_note=True)
                            for row in projects
                        ]
                    },
                )
                return

            if action == "mine":
                account = self.current_account()
                if not account:
                    return
                projects = store.list_user_projects(account["sub"])
                self.send_json(
                    HTTPStatus.OK,
                    {
                        "projects": [
                            public_project(row, include_review_note=True)
                            for row in projects
                        ]
                    },
                )
                return

            if action == "reviewers":
                account = self.current_account()
                if not account:
                    return
                if not is_owner(account):
                    self.send_json(HTTPStatus.FORBIDDEN, {"error": "Only the owner can manage reviewers."})
                    return
                self.send_json(HTTPStatus.OK, {"reviewers": store.list_reviewers()})
                return

            if action != "public":
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
                return
            projects = store.list_projects("approved")
            self.send_json(HTTPStatus.OK, {"projects": [public_project(row) for row in projects]})
        except store.StoreError as error:
            self.handle_store_error(error)

    def do_POST(self):
        if not self.same_origin():
            self.send_json(HTTPStatus.FORBIDDEN, {"error": "Request origin is not allowed."})
            return

        try:
            query = urllib.parse.parse_qs(
                urllib.parse.urlsplit(self.path).query, keep_blank_values=True
            )
            action = query.get("action", [""])[0]
            body = self.read_json()
            if body is None:
                return

            if action == "submit":
                account = self.current_account()
                if not account:
                    return
                self.submit_project(account, body)
                return

            if action == "reviewers":
                account = self.current_account()
                if not account:
                    return
                if not is_owner(account):
                    self.send_json(HTTPStatus.FORBIDDEN, {"error": "Only the owner can manage reviewers."})
                    return
                email = body.get("email")
                if not isinstance(email, str):
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": "A reviewer email is required."})
                    return
                email = email.strip().casefold()
                if not EMAIL_PATTERN.fullmatch(email):
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Enter a valid reviewer email."})
                    return
                if email == account["email"].strip().casefold():
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": "The owner already has reviewer access."})
                    return
                store.add_reviewer(email)
                self.send_json(HTTPStatus.CREATED, {"reviewers": store.list_reviewers()})
                return

            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
        except store.StoreError as error:
            self.handle_store_error(error)

    def do_PATCH(self):
        if not self.same_origin():
            self.send_json(HTTPStatus.FORBIDDEN, {"error": "Request origin is not allowed."})
            return

        account = self.reviewer_account()
        if not account:
            return
        project_id = self.project_id()
        if not project_id:
            return
        body = self.read_json()
        if body is None:
            return

        allowed_fields = {
            "title": ("title", 100, True),
            "city": ("city", 80, True),
            "requirement": ("requirement", 200, True),
            "description": ("description", 2000, True),
            "hours": ("hours", 40, False),
            "demoUrl": ("demo_url", 500, False),
            "repoUrl": ("repo_url", 500, True),
            "hackatimeUrl": ("hackatime_url", 500, False),
            "status": ("status", 10, True),
            "reviewNote": ("review_note", 2000, False),
        }

        update = {}
        for key, value in body.items():
            if key not in allowed_fields or not isinstance(value, str):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid project update."})
                return
            column, limit, required = allowed_fields[key]
            value = value.strip()
            if len(value) > limit or (required and not value):
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid {key} value."})
                return
            if key in ("demoUrl", "repoUrl", "hackatimeUrl") and value:
                parsed = urllib.parse.urlsplit(value)
                if parsed.scheme not in ("http", "https") or not parsed.netloc:
                    self.send_json(HTTPStatus.BAD_REQUEST, {"error": f"{key} must be an HTTP(S) URL. "})
                    return
            if key == "status" and value not in {"pending", "approved", "rejected"}:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid project status."})
                return
            update[column] = None if key in ("demoUrl", "hackatimeUrl") and not value else value

        if not update:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "No project fields were provided."})
            return
        update["updated_at"] = datetime.now(timezone.utc).isoformat()
        try:
            project = store.update_project(project_id, update)
            if not project:
                self.send_json(HTTPStatus.NOT_FOUND, {"error": "Project not found."})
                return
            self.send_json(
                HTTPStatus.OK,
                {"project": public_project(project, include_review_note=True)},
            )
        except store.StoreError as error:
            self.handle_store_error(error)

    def submit_project(self, account, body):
        required_fields = {
            "title": 100,
            "city": 80,
            "requirement": 200,
            "description": 2000,
            "repoUrl": 500,
            "hackatime_url": 500,
        }
        values = {}
        for key, limit in required_fields.items():
            value = body.get(key)
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": f"Invalid {key} value."})
                return
            values[key] = value.strip()

        hours = body.get("hours", "")
        demo_url = body.get("demoUrl", "")
        screenshot_data = body.get("screenshot")
        hackatime_url = body.get["hackatimeUrl"]
        if not isinstance(hours, str) or len(hours) > 40:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid hours value."})
            return
        if not isinstance(demo_url, str) or len(demo_url) > 500:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid demo URL."})
            return
        if not isinstance(screenshot_data, str):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "A project screenshot is required."})
            return
        if not isinstance(hackatime_url, str) or len(hackatime_url) > 500:
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Hackatime URL"})
            return

        for key, value in (("repoUrl", values["repoUrl"]), ("demoUrl", demo_url), ("hackatimeUrl", hackatime_url)):
            if not value:
                continue
            parsed = urllib.parse.urlsplit(value)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                self.send_json(HTTPStatus.BAD_REQUEST, {"error": f"{key} must be an HTTP(S) URL."})
                return

        requirement = values["requirement"]
        if not requirement.casefold().startswith("patch req:"):
            requirement = f"Patch Req: {requirement}"

        screenshot_path = None
        try:
            screenshot_url, screenshot_path = store.upload_screenshot(screenshot_data)
            project = store.insert_project(
                {
                    "submitted_by_sub": account["sub"],
                    "submitted_by_email": account["email"].strip().casefold(),
                    "title": values["title"],
                    "city": values["city"],
                    "requirement": requirement,
                    "description": values["description"],
                    "hours": hours.strip(),
                    "demo_url": demo_url.strip() or None,
                    "repo_url": values["repoUrl"],
                    "hackatime_url": hackatime_url.strip() or None,
                    "screenshot_url": screenshot_url,
                    "screenshot_path": screenshot_path,
                    "status": "pending",
                }
            )
        except store.StoreError as error:
            if screenshot_path:
                try:
                    store.remove_screenshot(screenshot_path)
                except store.StoreError as cleanup_error:
                    print(f"Couldn't remove an unlinked project screenshot: {cleanup_error}")
            self.handle_store_error(error)
            return
        self.send_json(HTTPStatus.CREATED, {"project": public_project(project)})

    def do_DELETE(self):
        if not self.same_origin():
            self.send_json(HTTPStatus.FORBIDDEN, {"error": "Request origin is not allowed."})
            return

        account = self.reviewer_account()
        if not account:
            return
        query = urllib.parse.parse_qs(
            urllib.parse.urlsplit(self.path).query, keep_blank_values=True
        )
        action = query.get("action", [""])[0]
        if action != "reviewers":
            self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found."})
            return
        if not is_owner(account):
            self.send_json(HTTPStatus.FORBIDDEN, {"error": "Only the owner can manage reviewers."})
            return
        email = query.get("email", [""])[0].strip().casefold()
        if not EMAIL_PATTERN.fullmatch(email):
            self.send_json(HTTPStatus.BAD_REQUEST, {"error": "A valid reviewer email is required."})
            return
        try:
            store.remove_reviewer(email)
            self.send_json(HTTPStatus.OK, {"reviewers": store.list_reviewers()})
        except store.StoreError as error:
            self.handle_store_error(error)
