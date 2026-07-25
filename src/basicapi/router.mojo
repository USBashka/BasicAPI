from std.collections import List
from .types import Request


struct Route(Movable):
    var method: String
    var path: String
    var handler_id: Int

    def __init__(out self, method: String, path: String, handler_id: Int):
        self.method = method
        self.path = path
        self.handler_id = handler_id


struct BasicAPI(Movable):
    var routes: List[Route]

    def __init__(out self):
        self.routes = List[Route]()

    def route(mut self, method: String, path: String, handler_id: Int):
        self.routes.append(Route(method, path, handler_id))

    def get(mut self, path: String, handler_id: Int):
        self.route("GET", path, handler_id)

    def post(mut self, path: String, handler_id: Int):
        self.route("POST", path, handler_id)

    def put(mut self, path: String, handler_id: Int):
        self.route("PUT", path, handler_id)

    def delete(mut self, path: String, handler_id: Int):
        self.route("DELETE", path, handler_id)

    def resolve(ref self, request: Request) -> Int:
        for i in range(len(self.routes)):
            if (
                self.routes[i].method == request.method
                and self.routes[i].path == request.path
            ):
                return self.routes[i].handler_id
        return -1
