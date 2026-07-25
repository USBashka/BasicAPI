import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))

from render_site import render_markdown, render_template


def test_static_builder_supports_variables_nested_includes_and_markdown(tmp_path):
    (tmp_path / "index.html").write_text(
        '<title>{title}</title>{include("part.html")}{include("article.md")}',
        encoding="utf-8",
    )
    (tmp_path / "part.html").write_text("<p>{message}</p>", encoding="utf-8")
    (tmp_path / "article.md").write_text("# Heading\n\n**Bold**", encoding="utf-8")

    rendered = render_template(tmp_path, "index.html", {"title": "T", "message": "M"})

    assert "<title>T</title>" in rendered
    assert "<p>M</p>" in rendered
    assert "<h1>Heading</h1>" in rendered
    assert "<strong>Bold</strong>" in rendered


def test_markdown_escapes_html_and_link_attributes():
    rendered = render_markdown(
        '# <script>alert("x")</script>\n\n[quoted](https://example.test/?a=1&b="x")'
    )
    assert "<script>" not in rendered
    assert "&lt;script&gt;alert(&quot;x&quot;)" in rendered
    assert 'href="https://example.test/?a=1&amp;b=&quot;x&quot;"' in rendered


@pytest.mark.parametrize("url", ["javascript:alert(1", "data:text/html,boom", "vbscript:boom"])
def test_markdown_does_not_render_unsafe_link_schemes(url):
    rendered = render_markdown(f"[click]({url})")
    assert "<a " not in rendered
    assert "click" in rendered


def test_markdown_closes_list_before_heading_and_paragraph_without_blank_line():
    rendered = render_markdown("- item\n## Heading\n- next\nParagraph")
    assert "<li>item</li>\n</ul>\n<h2>Heading</h2>" in rendered
    assert "<li>next</li>\n</ul>\n<p>Paragraph</p>" in rendered


def test_template_path_validation_is_component_based(tmp_path):
    (tmp_path / "version..html").write_text("safe", encoding="utf-8")
    assert render_template(tmp_path, "version..html", {}) == "safe"
    with pytest.raises(ValueError, match="unsafe template path"):
        render_template(tmp_path, "../outside.html", {})
    with pytest.raises(ValueError, match="unsafe template path"):
        render_template(tmp_path, str((tmp_path / "version..html").resolve()), {})


def test_template_rejects_symlink_escape(tmp_path):
    outside = tmp_path.parent / "outside-basicapi-test.html"
    outside.write_text("secret", encoding="utf-8")
    (tmp_path / "escape.html").symlink_to(outside)
    try:
        with pytest.raises(ValueError, match="unsafe template path"):
            render_template(tmp_path, "escape.html", {})
    finally:
        outside.unlink()


def _write_include_chain(root: Path, edges: int) -> None:
    for index in range(edges):
        (root / f"{index}.html").write_text(
            f'{{include("{index + 1}.html")}}', encoding="utf-8"
        )
    (root / f"{edges}.html").write_text("leaf", encoding="utf-8")


def test_template_allows_16_include_edges(tmp_path):
    _write_include_chain(tmp_path, 16)
    assert render_template(tmp_path, "0.html", {}) == "leaf"


def test_template_rejects_17th_include_edge(tmp_path):
    _write_include_chain(tmp_path, 17)
    with pytest.raises(ValueError, match="include depth exceeded"):
        render_template(tmp_path, "0.html", {})
