#!/usr/bin/env python3
import http.server
import ssl
import urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler

FORMBRICKS_URL = "http://localhost:3000"
PROXY_PORT = 3443


class ProxyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.proxy_request()

    def do_POST(self):
        self.proxy_request()

    def do_PUT(self):
        self.proxy_request()

    def do_DELETE(self):
        self.proxy_request()

    def proxy_request(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else None

        target_url = f"{FORMBRICKS_URL}{self.path}"

        headers = {}
        for key, value in self.headers.items():
            if key.lower() not in ['host', 'connection']:
                headers[key] = value

        headers['X-Forwarded-Proto'] = 'https'
        headers['X-Forwarded-Ssl'] = 'on'

        try:
            req = urllib.request.Request(target_url, data=body, headers=headers, method=self.command)

            with urllib.request.urlopen(req) as response:
                self.send_response(response.status)
                for key, value in response.headers.items():
                    if key.lower() not in ['connection', 'transfer-encoding']:
                        self.send_header(key, value)
                self.end_headers()
                self.wfile.write(response.read())

        except urllib.error.HTTPError as e:
            self.send_response(e.code)
            for key, value in e.headers.items():
                if key.lower() not in ['connection', 'transfer-encoding']:
                    self.send_header(key, value)
            self.end_headers()
            self.wfile.write(e.read())

        except Exception as e:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(str(e).encode())

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    import subprocess
    import os

    cert_file = "/tmp/formbricks-proxy.pem"

    if not os.path.exists(cert_file):
        print("Generating certificate...")
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:4096",
            "-keyout", cert_file, "-out", cert_file,
            "-days", "365", "-nodes",
            "-subj", "/CN=localhost"
        ], check=True, capture_output=True)

    httpd = HTTPServer(('localhost', PROXY_PORT), ProxyHandler)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert_file)
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)

    print(f"HTTPS proxy running on https://localhost:{PROXY_PORT}")
    print(f"Forwarding to {FORMBRICKS_URL}")
    print(f"Press Ctrl+C to stop")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nProxy stopped")
