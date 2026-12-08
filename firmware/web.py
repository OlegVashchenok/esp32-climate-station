import json
import select
import socket
from time import ticks_diff, ticks_ms


HTTP_PORT = 8080
MAX_HEADER_BYTES = 2048
HEADER_TIMEOUT_MS = 300


class DashboardServer:
    def __init__(self, address, readings):
        self.readings = readings
        with open("dashboard.html", "rb") as page:
            self.page = page.read()

        self.listener = socket.socket()
        try:
            self.listener.bind((address, HTTP_PORT))
            self.listener.listen(2)
            self.listener.setblocking(False)
            self.poller = select.poll()
            self.poller.register(self.listener, select.POLLIN)
        except OSError:
            self.listener.close()
            raise
        self.client = None

    def poll(self):
        if self.client is None:
            if not self.poller.poll(0):
                return
            self.accept_client()
            return

        try:
            if ticks_diff(ticks_ms(), self.accepted_at) >= HEADER_TIMEOUT_MS:
                self.close_client()
                return
            if not self.client_poller.poll(0):
                return

            chunk = self.client.recv(MAX_HEADER_BYTES - len(self.request))
            if not chunk:
                self.close_client()
                return
            self.request += chunk
            if b"\r\n\r\n" in self.request or len(self.request) >= MAX_HEADER_BYTES:
                self.respond()
                self.close_client()
        except OSError as error:
            print("HTTP client error:", error)
            self.close_client()

    def accept_client(self):
        try:
            self.client, _ = self.listener.accept()
            self.client.setblocking(False)
            self.client_poller = select.poll()
            self.client_poller.register(self.client, select.POLLIN)
            self.accepted_at = ticks_ms()
            self.request = b""
        except OSError as error:
            print("HTTP accept failed:", error)
            self.close_client()

    def respond(self):
        request_line = self.request.split(b"\r\n", 1)[0].split()
        content_type = "application/json"
        if b"\r\n\r\n" not in self.request or len(request_line) != 3:
            status = "400 Bad Request"
            body = b'{"error":"Invalid request"}'
        elif request_line[0] != b"GET":
            status = "405 Method Not Allowed"
            body = b'{"error":"Method not allowed"}'
        elif request_line[1] == b"/":
            status = "200 OK"
            content_type = "text/html; charset=utf-8"
            body = self.page
        elif request_line[1] == b"/readings":
            status = "200 OK"
            body = json.dumps(self.readings()).encode()
        else:
            status = "404 Not Found"
            body = b'{"error":"Route not found"}'

        headers = (
            "HTTP/1.1 {}\r\nContent-Type: {}\r\nContent-Length: {}\r\n"
            "Cache-Control: no-store\r\nConnection: close\r\n"
        ).format(status, content_type, len(body))
        if status.startswith("405"):
            headers += "Allow: GET\r\n"
        self.client.settimeout(0.2)
        self.client.write((headers + "\r\n").encode())
        self.client.write(body)

    def close_client(self):
        if self.client is not None:
            self.client.close()
            self.client = None

    def close(self):
        self.close_client()
        self.listener.close()
