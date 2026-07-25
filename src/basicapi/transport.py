"""Tiny blocking HTTP/1.1 transport used by BasicAPI's Mojo runtime."""

from __future__ import annotations

import re
import socket
from http import HTTPStatus
from urllib.parse import urlsplit

_MAX_HEADER = 64 * 1024
_MAX_BODY = 2 * 1024 * 1024
_HEADER_NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+\Z")


def _parse_head(head: bytes) -> tuple[str, str, dict[str, str], int]:
    if len(head) > _MAX_HEADER:
        raise ValueError("headers too large")
    try:
        lines = head.decode("iso-8859-1").split("\r\n")
        method, target, version = lines[0].split(" ")
    except (UnicodeDecodeError, ValueError) as error:
        raise ValueError("invalid request line") from error
    if not method or not target or not version.startswith("HTTP/"):
        raise ValueError("invalid request line")

    headers: dict[str, str] = {}
    content_length_seen = False
    for line in lines[1:]:
        if not line:
            raise ValueError("invalid header")
        if line[0] in " \t":
            raise ValueError("invalid header whitespace")
        name, colon, value = line.partition(":")
        if not colon or not _HEADER_NAME.fullmatch(name):
            raise ValueError("invalid header name")
        if any(
            (ord(character) < 32 and character != "\t") or ord(character) == 127
            for character in value
        ):
            raise ValueError("invalid header value")
        normalized_name = name.lower()
        normalized_value = value.strip(" \t")
        if normalized_name == "content-length":
            if content_length_seen:
                raise ValueError("duplicate content length")
            content_length_seen = True
        if normalized_name == "transfer-encoding":
            raise ValueError("unsupported transfer encoding")
        headers[normalized_name] = normalized_value

    raw_content_length = headers.get("content-length", "0")
    if not raw_content_length.isascii() or not raw_content_length.isdecimal():
        raise ValueError("invalid content length")
    content_length = int(raw_content_length)
    if content_length > _MAX_BODY:
        raise ValueError("invalid content length")
    return method, target, headers, content_length


def parse_request(raw: bytes) -> dict[str, object]:
    """Parse one complete HTTP request into Mojo-friendly scalar values."""
    head, separator, body = raw.partition(b"\r\n\r\n")
    if not separator:
        raise ValueError("incomplete HTTP request")

    method, target, headers, content_length = _parse_head(head)
    if len(body) < content_length:
        raise ValueError("incomplete request body")

    url = urlsplit(target)
    return {
        "method": method.upper(),
        "path": url.path or "/",
        "query": url.query,
        "body": body[:content_length].decode("utf-8", errors="replace"),
        "headers": headers,
    }


def _validate_response_value(value: str, field: str) -> None:
    if "\r" in value or "\n" in value:
        raise ValueError(f"invalid {field}")


class HTTPTransport:
    """A deliberately small synchronous development socket transport.

    Routing, handlers, responses, templates, and Markdown stay in Mojo; this
    single-request, single-connection adapter only performs blocking socket I/O
    while Mojo's native networking evolves. It is not a production HTTP server.
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 8000):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((host, port))
        self.socket.listen(128)

    def accept(self) -> dict[str, object]:
        while True:
            client, address = self.socket.accept()
            try:
                client.settimeout(10)
                raw = self._receive(client)
                request = parse_request(raw)
                request["_client"] = client
                request["remote"] = address[0]
                return request
            except Exception:
                self._send_error(client, 400, "Bad Request")

    @staticmethod
    def _receive(client: socket.socket) -> bytes:
        raw = bytearray()
        delimiter = b"\r\n\r\n"
        while True:
            header_end = raw.find(delimiter)
            if header_end != -1:
                break
            # Permit the three bytes which could be the beginning of delimiter,
            # but never count an already-received request body against the limit.
            if len(raw) > _MAX_HEADER + len(delimiter) - 1:
                raise ValueError("headers too large")
            chunk = client.recv(8192)
            if not chunk:
                raise ValueError("connection closed")
            raw.extend(chunk)

        head = bytes(raw[:header_end])
        _, _, _, content_length = _parse_head(head)
        body_start = header_end + len(delimiter)
        received_body = len(raw) - body_start
        while received_body < content_length:
            chunk = client.recv(min(8192, content_length - received_body))
            if not chunk:
                raise ValueError("connection closed")
            raw.extend(chunk)
            received_body += len(chunk)
        return bytes(raw)

    def respond(
        self,
        request: dict[str, object],
        status: int,
        body: str,
        content_type: str,
        location: str = "",
    ) -> None:
        if isinstance(status, bool) or not isinstance(status, int) or not 200 <= status <= 599:
            raise ValueError("status must be between 200 and 599")
        _validate_response_value(content_type, "content type")
        _validate_response_value(location, "location")

        client = request["_client"]
        payload = body.encode("utf-8")
        phrase = HTTPStatus(status).phrase if status in HTTPStatus._value2member_map_ else "Unknown"
        headers = [
            f"HTTP/1.1 {status} {phrase}",
            f"Content-Type: {content_type}",
            "Connection: close",
            "X-Content-Type-Options: nosniff",
            "Referrer-Policy: no-referrer",
        ]
        no_body_status = status in (204, 205, 304)
        if not no_body_status:
            headers.insert(2, f"Content-Length: {len(payload)}")
        if location:
            headers.append(f"Location: {location}")
        response = ("\r\n".join(headers) + "\r\n\r\n").encode("ascii")
        if request.get("method") != "HEAD" and not no_body_status:
            response += payload
        try:
            client.sendall(response)  # type: ignore[union-attr]
        except (OSError, ValueError):
            pass
        finally:
            try:
                client.close()  # type: ignore[union-attr]
            except OSError:
                pass

    @staticmethod
    def _send_error(client: socket.socket, status: int, message: str) -> None:
        payload = message.encode("utf-8")
        response = (
            f"HTTP/1.1 {status} {message}\r\n"
            f"Content-Type: text/plain; charset=utf-8\r\n"
            f"Content-Length: {len(payload)}\r\n"
            "Connection: close\r\n\r\n"
        ).encode("ascii") + payload
        try:
            client.sendall(response)
        except (OSError, ValueError):
            pass
        finally:
            try:
                client.close()
            except OSError:
                pass
