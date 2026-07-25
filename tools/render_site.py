#!/usr/bin/env python3
"""Deterministic static-site builder for the BasicAPI demo.

It mirrors BasicAPI's Mojo template syntax. The deployed server and framework
remain Mojo; this build helper works around a Mojo 1.0.0b2 compiler deadlock
when rendered template output is written in the same compilation unit.
"""

from __future__ import annotations

import argparse
import html
import re
from pathlib import Path
from urllib.parse import urlsplit

_INCLUDE = re.compile(r'\{include\("([^"\n]+)"\)\}')


def _inline_markdown(text: str) -> str:
    text = html.escape(text, quote=True)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)

    def link(match: re.Match[str]) -> str:
        label, url = match.groups()
        scheme = urlsplit(html.unescape(url)).scheme.lower()
        if scheme and scheme not in {"http", "https", "mailto"}:
            return label
        return f'<a href="{url}">{label}</a>'

    text = re.sub(r"\[([^]]+)]\(([^)]+)\)", link, text)
    return text


def render_markdown(source: str) -> str:
    output: list[str] = []
    paragraph: list[str] = []
    in_list = False

    def flush_paragraph() -> None:
        if paragraph:
            output.append(f"<p>{_inline_markdown(' '.join(paragraph))}</p>")
            paragraph.clear()

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            output.append("</ul>")
            in_list = False

    for line in source.splitlines() + [""]:
        if not line:
            flush_paragraph()
            close_list()
        elif line.startswith("### "):
            flush_paragraph()
            close_list()
            output.append(f"<h3>{_inline_markdown(line[4:])}</h3>")
        elif line.startswith("## "):
            flush_paragraph()
            close_list()
            output.append(f"<h2>{_inline_markdown(line[3:])}</h2>")
        elif line.startswith("# "):
            flush_paragraph()
            close_list()
            output.append(f"<h1>{_inline_markdown(line[2:])}</h1>")
        elif line.startswith("- "):
            flush_paragraph()
            if not in_list:
                output.append("<ul>")
                in_list = True
            output.append(f"<li>{_inline_markdown(line[2:])}</li>")
        else:
            close_list()
            paragraph.append(line)
    return "\n".join(output) + "\n"


def render_template(
    root: Path, name: str, context: dict[str, str], *, depth: int = 0
) -> str:
    if depth > 16:
        raise ValueError("template include depth exceeded")
    relative = Path(name)
    if not name or relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"unsafe template path: {name}")

    canonical_root = root.resolve()
    candidate = (canonical_root / relative).resolve()
    try:
        candidate.relative_to(canonical_root)
    except ValueError as error:
        raise ValueError(f"unsafe template path: {name}") from error
    source = candidate.read_text(encoding="utf-8")

    def include(match: re.Match[str]) -> str:
        child = match.group(1)
        rendered = render_template(root, child, context, depth=depth + 1)
        return render_markdown(rendered) if child.endswith(".md") else rendered

    rendered = _INCLUDE.sub(include, source)
    for key, value in context.items():
        rendered = rendered.replace("{" + key + "}", value)
    return rendered


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("examples/site/templates"))
    parser.add_argument("--output", type=Path, action="append", required=True)
    args = parser.parse_args()

    context = {
        "title": "BasicAPI · Mojo web framework",
        "tagline": (
            "A tiny, readable web framework for handlers, HTML templates, "
            "nested includes, and Markdown — built in Mojo."
        ),
        "health_example": '{"status":"ok","framework":"BasicAPI","language":"Mojo"}',
    }
    rendered = render_template(args.root, "index.html", context)
    for output in args.output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
        print(f"rendered {output}")


if __name__ == "__main__":
    main()
