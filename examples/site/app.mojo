from std.pathlib import Path
from basicapi import BasicAPI, Request, Response


comptime HOME = 0
comptime HEALTH = 1
comptime HELLO = 2
comptime ECHO = 3
comptime DOCS = 4


def create_app() -> BasicAPI:
    var app = BasicAPI()
    app.get("/", HOME)
    app.get("/health", HEALTH)
    app.get("/hello", HELLO)
    app.post("/echo", ECHO)
    app.put("/echo", ECHO)
    app.delete("/echo", ECHO)
    app.get("/docs", DOCS)
    return app^


def dispatch(
    ref app: BasicAPI, request: Request, public_root: String
) raises -> Response:
    var handler = app.resolve(request)

    if handler == HOME:
        return Response.html(Path(public_root + "/index.html").read_text())
    if handler == HEALTH:
        return Response.json(
            '{"status":"ok","framework":"BasicAPI","language":"Mojo"}'
        )
    if handler == HELLO:
        return Response.text("Hello from Mojo!")
    if handler == ECHO:
        return Response.text(request.body)
    if handler == DOCS:
        return Response.redirect("https://github.com/USBashka/BasicAPI")
    return Response.html("<h1>404</h1><p>Route not found.</p>", status=404)
