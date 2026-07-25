import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src" / "basicapi"))

from transport import HTTPTransport, _MAX_HEADER, parse_request


def test_parse_get_query():
    request = parse_request(
        b"GET /search?q=mojo%20web HTTP/1.1\r\nHost: example.test\r\n\r\n"
    )
    assert request["method"] == "GET"
    assert request["path"] == "/search"
    assert request["query"] == "q=mojo%20web"
    assert request["body"] == ""


def test_parse_post_body():
    request = parse_request(
        b"POST /items HTTP/1.1\r\nHost: example.test\r\nContent-Length: 9\r\n\r\nname=Mojo"
    )
    assert request["method"] == "POST"
    assert request["path"] == "/items"
    assert request["body"] == "name=Mojo"


@pytest.mark.parametrize(
    "headers",
    [
        b"Content-Length: 0\r\nContent-Length: 0",
        b"Transfer-Encoding: chunked",
        b"Transfer-Encoding: identity",
        b"Bad Header: value",
        b"Host : value",
        b" Host: value",
        b"Host\t: value",
        b"Host: value\x7f",
        b"Content-Length: nope",
    ],
)
def test_rejects_ambiguous_or_malformed_request_framing(headers):
    with pytest.raises(ValueError):
        parse_request(b"POST / HTTP/1.1\r\n" + headers + b"\r\n\r\n")


class ChunkSocket:
    def __init__(self, data=b"", *, fail_send=False, fail_close=False):
        self.data = bytearray(data)
        self.sent = []
        self.fail_send = fail_send
        self.fail_close = fail_close
        self.closed = False

    def recv(self, size):
        chunk = bytes(self.data[:size])
        del self.data[:size]
        return chunk

    def sendall(self, data):
        self.sent.append(data)
        if self.fail_send:
            raise BrokenPipeError("peer disconnected")

    def close(self):
        self.closed = True
        if self.fail_close:
            raise OSError("close failed")


def test_header_limit_does_not_count_body_received_with_headers():
    # The header itself is legal, while the final recv also contains enough body
    # bytes to take the combined buffer beyond the 64 KiB header limit.
    prefix = b"POST / HTTP/1.1\r\nContent-Length: 6000\r\nX-Pad: "
    padding = b"a" * (_MAX_HEADER - len(prefix) - 2)
    raw = prefix + padding + b"\r\n\r\n" + b"b" * 6000
    received = HTTPTransport._receive(ChunkSocket(raw))
    assert parse_request(received)["body"] == "b" * 6000


def test_rejects_header_section_over_64_kib():
    raw = b"GET / HTTP/1.1\r\nX-Pad: " + b"a" * _MAX_HEADER + b"\r\n\r\n"
    with pytest.raises(ValueError, match="headers too large"):
        HTTPTransport._receive(ChunkSocket(raw))


def test_response_rejects_invalid_status_and_header_injection():
    transport = HTTPTransport.__new__(HTTPTransport)
    request = {"_client": ChunkSocket(), "method": "GET"}
    with pytest.raises(ValueError, match="between 200 and 599"):
        transport.respond(request, 99, "", "text/plain")
    with pytest.raises(ValueError, match="content type"):
        transport.respond(request, 200, "", "text/plain\r\nInjected: yes")
    with pytest.raises(ValueError, match="location"):
        transport.respond(request, 302, "", "text/plain", "/ok\nInjected: yes")


def test_response_uses_one_send_and_swallows_send_and_close_failures():
    transport = HTTPTransport.__new__(HTTPTransport)
    client = ChunkSocket(fail_send=True, fail_close=True)
    transport.respond({"_client": client, "method": "GET"}, 200, "body", "text/plain")
    assert len(client.sent) == 1
    assert client.sent[0].endswith(b"\r\n\r\nbody")


@pytest.mark.parametrize("status", [204, 205, 304])
def test_no_body_statuses_omit_payload_and_content_length(status):
    transport = HTTPTransport.__new__(HTTPTransport)
    client = ChunkSocket()
    transport.respond(
        {"_client": client, "method": "GET"}, status, "must-not-send", "text/plain"
    )
    assert client.sent[0].endswith(b"\r\n\r\n")
    assert b"must-not-send" not in client.sent[0]
    assert b"Content-Length:" not in client.sent[0]


def test_head_sends_get_content_length_without_payload():
    transport = HTTPTransport.__new__(HTTPTransport)
    client = ChunkSocket()
    transport.respond(
        {"_client": client, "method": "HEAD"}, 200, "payload", "text/plain"
    )
    assert b"Content-Length: 7\r\n" in client.sent[0]
    assert client.sent[0].endswith(b"\r\n\r\n")
    assert not client.sent[0].endswith(b"payload")


def test_informational_statuses_are_rejected():
    transport = HTTPTransport.__new__(HTTPTransport)
    with pytest.raises(ValueError, match="between 200 and 599"):
        transport.respond(
            {"_client": ChunkSocket(), "method": "GET"},
            100,
            "",
            "text/plain",
        )


def test_error_response_swallows_send_and_close_failures():
    HTTPTransport._send_error(
        ChunkSocket(fail_send=True, fail_close=True), 400, "Bad Request"
    )
