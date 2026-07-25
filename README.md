<p align="center">
  <img src="assets/banner.svg" alt="BasicAPI — a minimal web framework written in Mojo" width="100%">
</p>

<p align="center">
  <a href="https://github.com/USBashka/BasicAPI/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/USBashka/BasicAPI/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://mojolang.org/"><img alt="Mojo 1.0.0b2" src="https://img.shields.io/badge/Mojo-1.0.0b2-ff5a1f"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-ffb224"></a>
  <a href="https://usbashka.github.io/BasicAPI/"><img alt="GitHub Pages" src="https://img.shields.io/badge/docs-GitHub%20Pages-222"></a>
</p>

**BasicAPI** is a deliberately small web framework written in [Mojo](https://mojolang.org/). It provides method-aware routing, typed responses, composable HTML templates, and Markdown includes while keeping the implementation readable.

- **Live Mojo server:** [89.150.41.194](http://89.150.41.194/)
- **Project page:** [usbashka.github.io/BasicAPI](https://usbashka.github.io/BasicAPI/)

> BasicAPI targets Mojo `1.0.0b2`. Mojo is evolving quickly, so syntax and compiler behavior may change between releases.

## Features

- Route `GET`, `POST`, `PUT`, and `DELETE` independently
- Carry request method, path, query, and UTF-8 body
- Return text, HTML, JSON, redirects, custom status codes, and content types
- Substitute simple template values: `{title}`
- Compose templates recursively: `{include("card.html")}`
- Include Markdown directly: `{include("article.md")}`
- Render headings, paragraphs, lists, links, emphasis, strong text, and inline code
- Reject unsafe template traversal such as `../secret.html`
- Run behind nginx with a tiny blocking HTTP transport

## Quick start

### 1. Install Mojo

The current official package is a prerelease:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv .venv
uv pip install --python .venv/bin/python --prerelease allow 'mojo==1.0.0b2' 'pytest==9.1.1'
source .venv/bin/activate
mojo --version
```

On Debian/Ubuntu, the demo transport also needs the CPython development library:

```bash
sudo apt-get install libpython3-dev
```

### 2. Test

```bash
make test
```

### 3. Build and run the demo

```bash
make build
BASICAPI_PORT=8000 ./dist/basicapi-site
```

Then open `http://127.0.0.1:8000/` or inspect the handlers:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/hello
curl -X POST --data 'Hello, Mojo' http://127.0.0.1:8000/echo
```

For an uncompiled development run from the repository root, use
`mojo run -I src -I examples/site examples/site/server.mojo`.

## Define an application

Routes map an HTTP method and path to a compact handler ID. The application dispatches IDs to ordinary Mojo handler branches. This explicit design avoids unstable runtime function erasure in the current Mojo beta.

```mojo
from basicapi import BasicAPI, Request, Response

comptime HOME = 0
comptime HEALTH = 1

def create_app() -> BasicAPI:
    var app = BasicAPI()
    app.get("/", HOME)
    app.get("/health", HEALTH)
    return app^


def dispatch(ref app: BasicAPI, request: Request) -> Response:
    var handler = app.resolve(request)

    if handler == HOME:
        return Response.html("<h1>Hello from Mojo!</h1>")
    if handler == HEALTH:
        return Response.json('{"status":"ok"}')
    return Response.text("Not found", status=404)
```

Available response constructors:

```mojo
Response.text("hello")
Response.html("<h1>Hello</h1>")
Response.json('{"ok":true}', status=201)
Response.redirect("/new-location")
```

## Templates

Given these files:

```html
<!-- templates/base.html -->
<!doctype html>
<title>{title}</title>
<main>{include("article.md")}</main>
<footer>{include("footer.html")}</footer>
```

```markdown
<!-- templates/article.md -->
# Hello, Mojo

BasicAPI renders **Markdown** inside HTML.
```

Render them in Mojo:

```mojo
from std.collections import Dict
from basicapi import TemplateEngine

var context: Dict[String, String] = {"title": "BasicAPI"}
var engine = TemplateEngine("templates")
var html = engine.render("base.html", context)
```

Includes are recursive up to a depth of 16. Paths beginning with `/` or containing a `..` component are rejected.

## Architecture

```text
nginx :80
   │
   ▼
BasicAPI Mojo executable :8000
   ├── Router + Request/Response       Mojo
   ├── application handlers           Mojo
   ├── templates + Markdown renderer  Mojo
   └── blocking socket bridge         Python standard library via Mojo FFI
```

The transport is intentionally thin: it synchronously handles one connection and one HTTP/1.1 request at a time, then closes that connection after sending the Mojo-produced response. It is a blocking development/demo bridge, not a production HTTP server; it does not provide concurrency, keep-alive, or streaming. Routing, handlers, response types, and template primitives remain in Mojo.

The demo page is pre-rendered during `make site`. This works around a compiler deadlock observed in Mojo `1.0.0b2` when the full recursive template renderer and HTTP response construction are optimized in one compilation unit. The framework renderer itself is covered by native Mojo tests.

## Project layout

```text
src/basicapi/           framework modules
examples/site/          runnable Mojo application and templates
tests/                  Mojo and transport tests
tools/render_site.py    deterministic demo/Pages builder
docs/                   GitHub Pages output
```

## Current scope

BasicAPI is an experimental synchronous framework, not yet a production replacement for mature ASGI servers. It currently omits TLS termination, streaming, multipart forms, middleware, async I/O, and dynamic path parameters. nginx should terminate public traffic and enforce operational limits.

## License

[MIT](LICENSE) © 2026 USBashka
