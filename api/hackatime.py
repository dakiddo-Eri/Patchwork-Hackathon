from http.server import BaseHTTPRequestHandler
import json
import urllib.request
import urllib.parse
import urllib.error

hackatime_base = "https://hackatime.hackclub.com/api/hackatime/v1"

class handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw)
        except Exception:
            self.send_json(400, {"error": "Invalid JSON Body."})
            return

        api_key = (data.get("apiKey") or "").strip()
        start_date = (data.get("start") or "").strip()
        end_date = (data.get("end") or "").strip()

        if not api_key:
            self.send_json(400, {"error": "Please paste your Hackatime API key."})
            return

        headers = {
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "Patchwork-Hackathon/1.0"
        }

        #veryfication for profile
        try:
            user_req = urllib.request.Request(f"{hackatime_base}/users/current", headers=headers)
            with urllib.request.urlopen(user_req, timeout=8) as res:
                user_json = json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 401:
                self.sendjson(401, {"error": "Invalid Hackatime API key."})
            else:
                self.send_json(502, {"error": f"Hackatime error ({e.code})."})
            return
        except Exception:
            self.send_json(502, {"error": "Could not reach Hackatime right now."})
            return

        user_data = user_json.get("data", {})
        username = user_data.get("username") or user_data.get("display_name") or "builder"

        query = {}
        if start_date and end_date:
            query["start"] = start_date
            query["end"] = end_date

        summary_url = f"{hackatime_base}/users/current/summaries"
        if query:
            summary_url += "?" + urllib.parse.urlencode(query)

        total_seconds = 0
        try:
            sum_req = urllib.request.Request(summary_url, headers=headers)
            with urllib.request.urlopen(sum_req, timeout=8) as res:
                sum_json = json.loads(res.read().decode("utf-8"))
                total_seconds = sum_json.get("cumulative_total", {}).get("seconds", 0)
        except Exception:
            total_seconds = 0

        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)

        self.send_json(200, {
            "username": username,
            "formattedTime": f"{hours}h {minutes:02d}m",
            "totalSeconds": total_seconds
        })