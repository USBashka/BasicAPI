from std.testing import assert_equal, TestSuite
from basicapi import BasicAPI, Request, Response


def test_routes_requests_by_method_and_path() raises:
    var app = BasicAPI()
    app.get("/", 10)
    app.post("/items", 20)
    app.put("/items", 30)
    app.delete("/items", 40)

    assert_equal(app.resolve(Request("GET", "/")), 10)
    assert_equal(app.resolve(Request("POST", "/items")), 20)
    assert_equal(app.resolve(Request("PUT", "/items")), 30)
    assert_equal(app.resolve(Request("DELETE", "/items")), 40)


def test_resolve_returns_minus_one_for_missing_route() raises:
    var app = BasicAPI()
    app.get("/", 1)
    assert_equal(app.resolve(Request("POST", "/")), -1)
    assert_equal(app.resolve(Request("GET", "/missing")), -1)


def main() raises:
    TestSuite.discover_tests[__functions_in_module()]().run()
