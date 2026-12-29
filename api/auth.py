import base64
import binascii
import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler
from pathlib import Path


AUTHORIZATION_ENDPOINT = "https://auth.hackclub.com/oauth/authorize"
TOKEN_ENDPOINT = "https://auth.hackclub.com/oauth/token"
USERINFO_ENDPOINT = "https://auth.hackclub.com/oauth/userinfo"
DEFAULT_SCOPE = "openid email profile verification_status slack_id"
SESSION_COOKIE = "patchwork_session"
STATE_COOKIE = "patchwork_oauth_state"
RETURN_COOKIE = "patchwork_oauth_return"
SESSION_MAX_AGE = 60 * 60 * 24 * 7
OWNER_EMAIL = "dakiddosasu@gmail.com"


def _load_env_file():
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return {}

    values = {}
    for line_number, line in enumerate(env_path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if not separator or not key.strip():
            raise ValueError(f"Invalid .env entry on line {line_number}")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key.strip()] = value
    return values


ENV_VALUES = _load_env_file()


def base64url(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def read_cookie(handler, name):
    cookies = SimpleCookie()
    cookies.load(handler.headers.get("Cookie", ""))
    morsel = cookies.get(name)
    return morsel.value if morsel else None


def cookie_header(name, value, max_age, secure, path=None):
    if path is None:
        path = "/" if name == SESSION_COOKIE else "/api/auth"
    parts = [f"{name}={value}", f"Path={path}", "HttpOnly", "SameSite=Lax"]
    if max_age is not None:
        parts.append(f"Max-Age={max_age}")
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def encode_session(account, secret):
    payload = {
        "sub": account["sub"],
        "email": account["email"],
        "name": account.get("name", ""),
        "exp": int(time.time()) + SESSION_MAX_AGE,
    }
    encoded = base64url(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = base64url(
        hmac.new(secret.encode("utf-8"), encoded.encode("ascii"), hashlib.sha256).digest()
    )
    return f"{encoded}.{signature}"


def decode_session(value, secret):
    if not value or "." not in value:
        return None

    encoded, signature = value.rsplit(".", 1)
    expected = base64url(
        hmac.new(secret.encode("utf-8"), encoded.encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(signature, expected):
        return None

    try:
        payload = json.loads(
            base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        )
    except (binascii.Error, UnicodeDecodeError, ValueError, json.JSONDecodeError):
        return None

    if not isinstance(payload, dict):
        return None
    expiry = payload.get("exp")
    if not isinstance(expiry, (int, float)) or isinstance(expiry, bool) or expiry < time.time():
        return None
    if (
        not isinstance(payload.get("email"), str)
        or not payload["email"]
        or not isinstance(payload.get("sub"), str)
        or not payload["sub"]
    ):
        return None
    return payload


def get_session_account(handler):
    secret = get_config()["session_secret"]
    if not secret:
        return None
    return decode_session(read_cookie(handler, SESSION_COOKIE), secret)


def is_owner(account):
    email = account.get("email", "")
    return isinstance(email, str) and hmac.compare_digest(
        email.strip().casefold(), OWNER_EMAIL.casefold()
    )


def get_config():
    def get(key, default=""):
        return os.environ.get(key, ENV_VALUES.get(key, default))

    return {
        "client_id": get("PATCHWORK_AUTH_CLIENT_ID"),
        "client_secret": get("PATCHWORK_AUTH_CLIENT_SECRET"),
        "redirect_uri": get("PATCHWORK_AUTH_REDIRECT_URI"),
        "session_secret": get("PATCHWORK_AUTH_SESSION_SECRET"),
        "authorization_endpoint": get(
            "PATCHWORK_AUTH_AUTHORIZATION_ENDPOINT", AUTHORIZATION_ENDPOINT
        ),
        "token_endpoint": get("PATCHWORK_AUTH_TOKEN_ENDPOINT", TOKEN_ENDPOINT),
        "userinfo_endpoint": get("PATCHWORK_AUTH_USERINFO_ENDPOINT", USERINFO_ENDPOINT),
        "scope": get("PATCHWORK_AUTH_SCOPE", DEFAULT_SCOPE),
        "supabase_url": get("PATCHWORK_SUPABASE_URL").rstrip("/"),
        "supabase_service_role_key": get("PATCHWORK_SUPABASE_SERVICE_ROLE_KEY"),
    }


def request_is_secure(handler):
    forwarded_proto = handler.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower()
    if forwarded_proto == "https":
        return True
    host = handler.headers.get("Host", "").lower()
    return os.environ.get("VERCEL") == "1" and not host.startswith(
        ("localhost", "127.0.0.1")
    )


class handler(BaseHTTPRequestHandler):
    def send_json(self, status, value, extra_headers=()):
        body = json.dumps(value).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        for name, content in extra_headers:
            self.send_header(name, content)
        self.end_headers()
        self.wfile.write(body)

    def redirect(self, path, extra_headers=()):
        self.send_response(HTTPStatus.FOUND)
        self.send_header("Location", path)
        self.send_header("Cache-Control", "no-store")
        for name, content in extra_headers:
            self.send_header(name, content)
        self.end_headers()

    def fail_auth(self, secure):
        destination = (
            "/submit.html?auth=failed"
            if read_cookie(self, RETURN_COOKIE) == "submit"
            else "/?auth=failed"
        )
        self.redirect(
            destination,
            [
                ("Set-Cookie", cookie_header(STATE_COOKIE, "", 0, secure)),
                ("Set-Cookie", cookie_header(RETURN_COOKIE, "", 0, secure)),
            ],
        )

    def do_GET(self):
        action = urllib.parse.parse_qs(
            urllib.parse.urlsplit(self.path).query, keep_blank_values=True
        ).get("action", [""])[0]
        secure = request_is_secure(self)

        if action == "status":
            config = get_config()
            self.send_json(
                HTTPStatus.OK,
                {
                    "enabled": all(
                        config[key]
                        for key in (
                            "client_id",
                            "client_secret",
                            "redirect_uri",
                            "session_secret",
                        )
                    )
                },
            )
            return
        if action == "login":
            self.start_login(secure)
            return
        if action == "callback":
            self.finish_login(secure)
            return
        if action == "me":
            self.account_info()
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self):
        action = urllib.parse.parse_qs(
            urllib.parse.urlsplit(self.path).query, keep_blank_values=True
        ).get("action", [""])[0]
        secure = request_is_secure(self)
        if action == "logout":
            self.send_json(
                HTTPStatus.OK,
                {"ok": True},
                [("Set-Cookie", cookie_header(SESSION_COOKIE, "", 0, secure))],
            )
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def start_login(self, secure):
        config = get_config()
        if not all(
            config[key]
            for key in (
                "client_id",
                "client_secret",
                "redirect_uri",
                "session_secret",
            )
        ):
            self.send_json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": "Authentication is not configured"},
            )
            return

        state = secrets.token_urlsafe(32)
        return_target = urllib.parse.parse_qs(
            urllib.parse.urlsplit(self.path).query, keep_blank_values=True
        ).get("return_to", [""])[0]
        return_cookie = "submit" if return_target == "/submit.html" else "home"
        query = urllib.parse.urlencode(
            {
                "response_type": "code",
                "client_id": config["client_id"],
                "redirect_uri": config["redirect_uri"],
                "scope": config["scope"],
                "state": state,
            }
        )
        self.redirect(
            f"{config['authorization_endpoint']}?{query}",
            [
                ("Set-Cookie", cookie_header(STATE_COOKIE, state, 600, secure)),
                ("Set-Cookie", cookie_header(RETURN_COOKIE, return_cookie, 600, secure)),
            ],
        )

    def finish_login(self, secure):
        config = get_config()
        params = urllib.parse.parse_qs(
            urllib.parse.urlsplit(self.path).query, keep_blank_values=True
        )
        returned_state = params.get("state", [""])[0]
        expected_state = read_cookie(self, STATE_COOKIE)
        code = params.get("code", [""])[0]

        if (
            params.get("error")
            or not expected_state
            or not returned_state
            or not hmac.compare_digest(expected_state, returned_state)
            or not code
            or not all(
                config[key]
                for key in (
                    "client_id",
                    "client_secret",
                    "redirect_uri",
                    "session_secret",
                )
            )
        ):
            self.fail_auth(secure)
            return

        try:
            credentials = base64.b64encode(
                f"{config['client_id']}:{config['client_secret']}".encode("utf-8")
            ).decode("ascii")
            token_request = urllib.request.Request(
                config["token_endpoint"],
                data=urllib.parse.urlencode(
                    {
                        "grant_type": "authorization_code",
                        "code": code,
                        "redirect_uri": config["redirect_uri"],
                    }
                ).encode("utf-8"),
                headers={
                    "Authorization": f"Basic {credentials}",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(token_request, timeout=10) as response:
                token_data = json.loads(response.read())

            if not isinstance(token_data, dict):
                raise ValueError("Token response was not an object")
            access_token = token_data.get("access_token")
            if not isinstance(access_token, str) or not access_token:
                raise ValueError("Token response did not contain an access token")

            user_request = urllib.request.Request(
                config["userinfo_endpoint"],
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/json",
                },
            )
            with urllib.request.urlopen(user_request, timeout=10) as response:
                user = json.loads(response.read())

            if not isinstance(user, dict):
                raise ValueError("User profile was not an object")
            if not isinstance(user.get("sub"), str) or not isinstance(user.get("email"), str):
                raise ValueError("User profile did not contain a subject and email")

            session = encode_session(user, config["session_secret"])
            destination = (
                "/submit.html?auth=success"
                if read_cookie(self, RETURN_COOKIE) == "submit"
                else "/?auth=success"
            )
            self.redirect(
                destination,
                [
                    ("Set-Cookie", cookie_header(STATE_COOKIE, "", 0, secure)),
                    ("Set-Cookie", cookie_header(RETURN_COOKIE, "", 0, secure)),
                    (
                        "Set-Cookie",
                        cookie_header(SESSION_COOKIE, session, SESSION_MAX_AGE, secure),
                    ),
                ],
            )
        except (
            urllib.error.URLError,
            urllib.error.HTTPError,
            TimeoutError,
            ValueError,
            TypeError,
            AttributeError,
            json.JSONDecodeError,
        ) as error:
            print(f"Hack Club OAuth callback failed: {type(error).__name__}")
            self.fail_auth(secure)

    def account_info(self):
        config = get_config()
        secret = config["session_secret"]
        if not secret:
            self.send_json(HTTPStatus.UNAUTHORIZED, {"account": None})
            return

        session = decode_session(read_cookie(self, SESSION_COOKIE), secret)
        if not session:
            self.send_json(HTTPStatus.UNAUTHORIZED, {"account": None})
            return

        self.send_json(
            HTTPStatus.OK,
            {"account": {"email": session["email"], "name": session.get("name", "")}},
        )
