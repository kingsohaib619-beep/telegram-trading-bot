import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from bot import main


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"Telegram Trading Bot is running")

    def log_message(self, format, *args):
        return


def start_server():
    port = int(os.getenv("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


if __name__ == "__main__":
    threading.Thread(target=start_server, daemon=True).start()
    main()
