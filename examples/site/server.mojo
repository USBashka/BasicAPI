from std.python import Python
from basicapi import Request
from app import create_app, dispatch


def main() raises:
    Python.add_to_path("src/basicapi")
    var transport_module = Python.import_module("transport")
    var os = Python.import_module("os")
    var host = String(py=os.environ.get("BASICAPI_HOST", "127.0.0.1"))
    var port = Int(py=os.environ.get("BASICAPI_PORT", "8000"))
    var server = transport_module.HTTPTransport(host, port)
    var app = create_app()
    print("BasicAPI listening on http://", host, ":", port, sep="")

    while True:
        var incoming = server.accept()
        var request = Request(
            String(py=incoming["method"]),
            String(py=incoming["path"]),
            String(py=incoming["body"]),
            String(py=incoming["query"]),
        )
        try:
            var response = dispatch(app, request, "examples/site/public")
            server.respond(
                incoming,
                response.status,
                response.body,
                response.content_type,
                response.location,
            )
        except error:
            server.respond(
                incoming,
                500,
                "Internal Server Error",
                "text/plain; charset=utf-8",
                "",
            )
            print("request error:", error)
