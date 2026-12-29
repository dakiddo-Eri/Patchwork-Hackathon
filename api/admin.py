from http import HTTPStatus
from http.server import BaseHTTPRequestHandler

from admin_page import ADMIN_PAGE
import supabase_store as store
from api.auth import get_session_account, is_owner


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        account = get_session_account(self)
        if not account:
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", "/")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return

        try:
            if not is_owner(account) and not store.is_reviewer(
                account["email"].strip().casefold()
            ):
                self.send_response(HTTPStatus.FOUND)
                self.send_header("Location", "/")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
        except store.StoreError as error:
            body = str(error).encode("utf-8")
            self.send_response(error.status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        body = ADMIN_PAGE.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
