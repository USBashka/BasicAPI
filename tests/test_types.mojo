from std.testing import assert_equal, TestSuite
from basicapi import Request, Response


def test_text_response_defaults() raises:
    var response = Response.text("hello")
    assert_equal(response.status, 200)
    assert_equal(response.content_type, "text/plain; charset=utf-8")
    assert_equal(response.body, "hello")


def test_html_json_and_redirect_responses() raises:
    var html = Response.html("<h1>Hi</h1>", status=201)
    assert_equal(html.status, 201)
    assert_equal(html.content_type, "text/html; charset=utf-8")

    var json = Response.json('{"ok":true}')
    assert_equal(json.content_type, "application/json; charset=utf-8")

    var redirect = Response.redirect("/next")
    assert_equal(redirect.status, 302)
    assert_equal(redirect.location, "/next")


def test_request_carries_http_data() raises:
    var request = Request("POST", "/items", "name=Mojo", "q=fast")
    assert_equal(request.method, "POST")
    assert_equal(request.path, "/items")
    assert_equal(request.body, "name=Mojo")
    assert_equal(request.query, "q=fast")


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
