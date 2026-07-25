struct Request(Copyable, Movable):
    var method: String
    var path: String
    var body: String
    var query: String

    def __init__(
        out self,
        method: String,
        path: String,
        body: String = "",
        query: String = "",
    ):
        self.method = method
        self.path = path
        self.body = body
        self.query = query


struct Response(Copyable, Movable):
    var status: Int
    var body: String
    var content_type: String
    var location: String

    def __init__(
        out self,
        body: String,
        status: Int = 200,
        content_type: String = "text/plain; charset=utf-8",
        location: String = "",
    ):
        self.status = status
        self.body = body
        self.content_type = content_type
        self.location = location

    @staticmethod
    def text(body: String, status: Int = 200) -> Self:
        return Self(body, status=status)

    @staticmethod
    def html(body: String, status: Int = 200) -> Self:
        return Self(
            body, status=status, content_type="text/html; charset=utf-8"
        )

    @staticmethod
    def json(body: String, status: Int = 200) -> Self:
        return Self(
            body, status=status, content_type="application/json; charset=utf-8"
        )

    @staticmethod
    def redirect(location: String, status: Int = 302) -> Self:
        return Self("", status=status, location=location)
