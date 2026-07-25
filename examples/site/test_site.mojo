from std.testing import assert_equal, assert_true, TestSuite
from basicapi import Request
from app import create_app, dispatch


def test_site_handlers_return_multiple_response_types() raises:
    var app = create_app()

    var home = dispatch(app, Request("GET", "/"), "public")
    assert_equal(home.status, 200)
    assert_equal(home.content_type, "text/html; charset=utf-8")
    assert_true("BasicAPI" in home.body)

    var health = dispatch(app, Request("GET", "/health"), "public")
    assert_equal(health.content_type, "application/json; charset=utf-8")
    assert_true('"status":"ok"' in health.body)

    var hello = dispatch(app, Request("GET", "/hello"), "public")
    assert_equal(hello.body, "Hello from Mojo!")

    var echo = dispatch(app, Request("POST", "/echo", "payload"), "public")
    assert_equal(echo.body, "payload")

    var redirect = dispatch(app, Request("GET", "/docs"), "public")
    assert_equal(redirect.status, 302)
    assert_equal(redirect.location, "https://github.com/USBashka/BasicAPI")


def test_site_returns_404() raises:
    var app = create_app()
    var response = dispatch(app, Request("GET", "/missing"), "public")
    assert_equal(response.status, 404)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
