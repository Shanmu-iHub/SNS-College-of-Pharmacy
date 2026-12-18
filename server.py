import http.server
import json
import os
import random
import re
import socketserver
import time
import urllib.request
import urllib.error

PORT = 8000
OTP_STORE = {}


def load_env(path=".env"):
    env = {}
    if not os.path.exists(path):
        return env
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


class PharmacyHandler(http.server.SimpleHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {}

        env = load_env()

        if self.path == "/api/send-otp.php":
            digits = re.sub(r"\D", "", str(data.get("phone", "")))
            if len(digits) < 10:
                return self._send_json({"success": False, "message": "Please provide a valid 10-digit mobile number"})
            phone10 = digits[-10:]
            otp = str(random.randint(100000, 999999))
            OTP_STORE[phone10] = {"code": otp, "expires": time.time() + 600}

            api_key = env.get("PAYPERWA_API_KEY", "")
            base_url = env.get("PAYPERWA_BASE_URL", "https://payperwa.com/api/v1").rstrip("/")
            template = env.get("PAYPERWA_OTP_TEMPLATE", "snsgroups_adm_otp")

            if not api_key:
                print(f"[DEV OTP] Phone: +91 {phone10} | OTP: {otp}")
                return self._send_json({
                    "success": True,
                    "message": f"WhatsApp verification sent to +91 {phone10} (Dev mode: check terminal for OTP)",
                    "to": f"91{phone10}",
                })

            payload = json.dumps({
                "to": f"91{phone10}",
                "template_name": template,
                "variables": [otp],
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{base_url}/messages/send",
                data=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    res_data = json.loads(resp.read().decode("utf-8"))
                    return self._send_json({"success": True, "message": f"WhatsApp verification sent to +91 {phone10}", "data": res_data})
            except Exception as e:
                return self._send_json({"success": False, "message": f"WhatsApp dispatch failed: {e}"})

        if self.path == "/api/verify-otp.php":
            digits = re.sub(r"\D", "", str(data.get("phone", "")))
            phone10 = digits[-10:] if len(digits) >= 10 else ""
            entered_otp = str(data.get("otp", "")).strip()
            if not phone10 or not entered_otp:
                return self._send_json({"success": False, "message": "Phone number and OTP code are required"})

            record = OTP_STORE.get(phone10)
            if not record:
                return self._send_json({"success": False, "message": "No OTP request found for this number or expired. Please request a new OTP."})
            if time.time() > record["expires"]:
                OTP_STORE.pop(phone10, None)
                return self._send_json({"success": False, "message": "OTP has expired. Please request a new OTP."})
            if record["code"] == entered_otp:
                OTP_STORE.pop(phone10, None)
                return self._send_json({"success": True, "message": "Phone number successfully verified via WhatsApp OTP"})
            return self._send_json({"success": False, "message": "Incorrect OTP code. Please check your WhatsApp and try again."})

        if self.path == "/api/send-confirmation.php":
            digits = re.sub(r"\D", "", str(data.get("phone", "")))
            if len(digits) < 10:
                return self._send_json({"success": False, "message": "Please provide a valid 10-digit mobile number"})
            phone10 = digits[-10:]
            name = str(data.get("name", "")).strip() or "Applicant"
            api_key = env.get("PAYPERWA_API_KEY", "")
            if not api_key:
                print(f"[DEV CONFIRMATION] Phone: +91 {phone10} | Name: {name}")
                return self._send_json({"success": True, "message": f"Enquiry acknowledgement sent to +91 {phone10}"})

            base_url = env.get("PAYPERWA_BASE_URL", "https://payperwa.com/api/v1").rstrip("/")
            template = env.get("PAYPERWA_CONFIRMATION_TEMPLATE", "verification_message")
            payload = json.dumps({
                "to": f"91{phone10}",
                "template_name": template,
                "variables": [name],
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{base_url}/messages/send",
                data=payload,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    res_data = json.loads(resp.read().decode("utf-8"))
                    return self._send_json({"success": True, "message": f"Enquiry acknowledgement sent to +91 {phone10}", "data": res_data})
            except Exception as e:
                return self._send_json({"success": False, "message": f"Failed to dispatch acknowledgement: {e}"})

        return self._send_json({"success": False, "message": "Endpoint not found"}, status=404)


if __name__ == "__main__":
    with socketserver.TCPServer(("", PORT), PharmacyHandler) as httpd:
        print(f"Serving SNS College of Pharmacy at http://localhost:{PORT}")
        httpd.serve_forever()
