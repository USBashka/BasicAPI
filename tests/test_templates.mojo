from std.testing import assert_equal, assert_true, assert_raises, TestSuite
from std.collections import Dict
from basicapi import TemplateEngine, render_markdown


def context() -> Dict[String, String]:
    return {
        "title": "BasicAPI",
        "heading": "Hello",
        "message": "Mojo & friends",
    }


def test_variables_and_nested_html_includes() raises:
    var engine = TemplateEngine("tests/fixtures")
    var rendered = engine.render("base.html", context())
    assert_true("<title>BasicAPI</title>" in rendered)
    assert_true("<section><h1>Hello</h1>" in rendered)
    assert_true("<p>Mojo & friends</p>" in rendered)
    assert_true("include(" not in rendered)


def test_markdown_include_is_rendered_to_html() raises:
    var engine = TemplateEngine("tests/fixtures")
    var rendered = engine.render("markdown_page.html", context())
    assert_true("<h1>Mojo article</h1>" in rendered)
    assert_true("<strong>fast</strong>" in rendered)
    assert_true("<em>small</em>" in rendered)
    assert_true("<li>Routes</li>" in rendered)
    assert_true('<a href="https://mojolang.org">Mojo</a>' in rendered)


def test_markdown_function_renders_core_syntax() raises:
    var html = render_markdown("## Title\n\nA `code` sample.")
    assert_true("<h2>Title</h2>" in html)
    assert_true("<code>code</code>" in html)


def test_markdown_is_html_safe_and_rejects_unsafe_links() raises:
    var html = render_markdown(
        '- <script>bad</script>\n# Next\n[click](javascript:alert)\n- item\nParagraph'
    )
    assert_true("<script>" not in html)
    assert_true("&lt;script&gt;bad&lt;/script&gt;" in html)
    assert_true('<a href="javascript:' not in html)
    assert_true("</ul>\n<h1>Next</h1>" in html)
    assert_true("</ul>\n<p>Paragraph</p>" in html)


def test_template_rejects_path_traversal() raises:
    var engine = TemplateEngine("tests/fixtures")
    with assert_raises():
        _ = engine.render("../secret.html", context())


def test_template_path_checks_components_and_absolute_paths() raises:
    var engine = TemplateEngine("tests/fixtures")
    assert_equal(engine.render("version..html", context()), "innocent\n")
    with assert_raises():
        _ = engine.render("/tmp/secret.html", context())


def test_template_depth_counts_include_edges() raises:
    var no_includes = TemplateEngine("tests/fixtures", max_depth=0)
    assert_equal(no_includes.render("leaf.html", context()), "<p>Mojo & friends</p>\n")
    with assert_raises():
        _ = no_includes.render("card.html", context())


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
