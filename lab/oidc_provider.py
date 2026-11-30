import json
import os
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"ok": True})
        elif self.path == "/.well-known/openid-configuration":
            self.send_json(200, {
                "issuer": f"https://{os.environ.get('PUBLIC_HOST', 'oidc')}:8443",
                "authorization_endpoint": f"https://{os.environ.get('PUBLIC_HOST', 'oidc')}:8443/authorize",
                "token_endpoint": f"https://{os.environ.get('PUBLIC_HOST', 'oidc')}:8443/{'token-spaced' if os.environ.get('ERROR_STYLE') == 'spaced' else 'token'}",
                "jwks_uri": f"https://{os.environ.get('PUBLIC_HOST', 'oidc')}:8443/jwks.json",
                "response_types_supported": ["code"],
                "grant_types_supported": ["authorization_code", "refresh_token", "client_credentials"],
                "subject_types_supported": ["public"],
                "id_token_signing_alg_values_supported": ["RS256"],
            })
        elif self.path == "/jwks.json":
            self.send_json(200, {"keys": []})
        else:
            self.send_json(404, {"error": "not_found"})

    def do_POST(self):
        if self.path not in ("/token", "/token-spaced"):
            self.send_json(404, {"error": "not_found"})
            return
        raw = self.rfile.read(min(int(self.headers.get("Content-Length", "0")), 4096))
        form = parse_qs(raw.decode("utf-8", "replace"), keep_blank_values=True)
        print(json.dumps({
            "event": "token_request",
            "endpoint": self.path,
            "grant_type": form.get("grant_type", [""])[0],
            "client_id_is_invalid_probe": form.get("client_id", [""])[0].startswith("probe-"),
            "client_secret_is_invalid_probe": form.get("client_secret", [""])[0].startswith("probe-"),
        }), flush=True)
        # This lab provider deliberately never issues tokens.
        if self.path == "/token-spaced":
            self.send_json(400, {"error": "invalid_client"}, compact=False)
        else:
            self.send_json(401, {"error": "invalid_client"})

    def send_json(self, code, data, compact=True):
        body = json.dumps(data, separators=(",", ":") if compact else None).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


server = ThreadingHTTPServer(("0.0.0.0", 8443), Handler)
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain("/lab/certs/oidc.crt", "/lab/certs/oidc.key")
server.socket = context.wrap_socket(server.socket, server_side=True)
server.serve_forever()
