from std.collections import Dict
from std.pathlib import Path
from .markdown import render_markdown


struct TemplateEngine(Copyable, Movable):
    var root: String
    var max_depth: Int

    def __init__(out self, root: String, max_depth: Int = 16):
        self.root = root
        self.max_depth = max_depth

    def render(
        self, name: String, context: Dict[String, String]
    ) raises -> String:
        return self._render_file(name, context, 0)

    def _validate_name(self, name: String) raises:
        if name == "" or name.startswith("/"):
            raise Error("unsafe template path: " + name)
        for component in name.split("/"):
            if String(component) == "..":
                raise Error("unsafe template path: " + name)

    def _render_file(
        self, name: String, context: Dict[String, String], depth: Int
    ) raises -> String:
        self._validate_name(name)
        if depth > self.max_depth:
            raise Error("template include depth exceeded")

        var source = Path(self.root + "/" + name).read_text()
        var expanded = self._expand_includes(source, context, depth)
        for entry in context.items():
            expanded = expanded.replace("{" + entry.key + "}", entry.value)

        if name.endswith(".md"):
            return render_markdown(expanded)
        return expanded^

    def _expand_includes(
        self, source: String, context: Dict[String, String], depth: Int
    ) raises -> String:
        var output = String("")
        var cursor = 0
        var prefix = '{include("'
        var suffix = '")}'

        while True:
            var directive_begin = source.find(prefix, cursor)
            if directive_begin == -1:
                output += String(source[byte = cursor : source.byte_length()])
                break

            var name_begin = directive_begin + prefix.byte_length()
            var name_end = source.find(suffix, name_begin)
            if name_end == -1:
                raise Error("unterminated include directive")

            output += String(source[byte=cursor:directive_begin])
            var included_name = String(source[byte=name_begin:name_end])
            output += self._render_file(included_name, context, depth + 1)
            cursor = name_end + suffix.byte_length()

        return output^
