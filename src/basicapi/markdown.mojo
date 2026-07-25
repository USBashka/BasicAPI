def _replace_wrapped(
    text: String,
    opening: String,
    closing: String,
    html_open: String,
    html_close: String,
) -> String:
    var output = String("")
    var cursor = 0
    while True:
        var begin = text.find(opening, cursor)
        if begin == -1:
            output += String(text[byte = cursor : text.byte_length()])
            break
        var content_begin = begin + opening.byte_length()
        var end = text.find(closing, content_begin)
        if end == -1:
            output += String(text[byte = cursor : text.byte_length()])
            break
        output += String(text[byte=cursor:begin])
        output += html_open
        output += String(text[byte=content_begin:end])
        output += html_close
        cursor = end + closing.byte_length()
    return output^


def _render_links(text: String) -> String:
    var output = String("")
    var cursor = 0
    while True:
        var label_begin = text.find("[", cursor)
        if label_begin == -1:
            output += String(text[byte = cursor : text.byte_length()])
            break
        var label_end = text.find("](", label_begin + 1)
        if label_end == -1:
            output += String(text[byte = cursor : text.byte_length()])
            break
        var url_begin = label_end + 2
        var url_end = text.find(")", url_begin)
        if url_end == -1:
            output += String(text[byte = cursor : text.byte_length()])
            break
        output += String(text[byte=cursor:label_begin])
        var url = String(text[byte=url_begin:url_end])
        var colon = url.find(":")
        if (
            colon == -1
            or url.startswith("http://")
            or url.startswith("https://")
            or url.startswith("mailto:")
        ):
            output += '<a href="' + url + '">'
            output += String(text[byte = label_begin + 1 : label_end])
            output += "</a>"
        else:
            output += String(text[byte = label_begin + 1 : label_end])
        cursor = url_end + 1
    return output^


def _escape_html(text: String) -> String:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#x27;")
    )


def _inline_markdown(text: String) -> String:
    var result = _replace_wrapped(
        _escape_html(text), "`", "`", "<code>", "</code>"
    )
    result = _replace_wrapped(result, "**", "**", "<strong>", "</strong>")
    result = _replace_wrapped(result, "*", "*", "<em>", "</em>")
    return _render_links(result)


def render_markdown(markdown: String) -> String:
    var html = String("")
    var paragraph = String("")
    var in_list = False

    for raw_line in markdown.split("\n"):
        var line = String(raw_line)
        if line == "":
            if paragraph != "":
                html += "<p>" + _inline_markdown(paragraph) + "</p>\n"
                paragraph = ""
            if in_list:
                html += "</ul>\n"
                in_list = False
        elif line.startswith("### "):
            if paragraph != "":
                html += "<p>" + _inline_markdown(paragraph) + "</p>\n"
                paragraph = ""
            if in_list:
                html += "</ul>\n"
                in_list = False
            html += (
                "<h3>"
                + _inline_markdown(String(line.removeprefix("### ")))
                + "</h3>\n"
            )
        elif line.startswith("## "):
            if paragraph != "":
                html += "<p>" + _inline_markdown(paragraph) + "</p>\n"
                paragraph = ""
            if in_list:
                html += "</ul>\n"
                in_list = False
            html += (
                "<h2>"
                + _inline_markdown(String(line.removeprefix("## ")))
                + "</h2>\n"
            )
        elif line.startswith("# "):
            if paragraph != "":
                html += "<p>" + _inline_markdown(paragraph) + "</p>\n"
                paragraph = ""
            if in_list:
                html += "</ul>\n"
                in_list = False
            html += (
                "<h1>"
                + _inline_markdown(String(line.removeprefix("# ")))
                + "</h1>\n"
            )
        elif line.startswith("- "):
            if paragraph != "":
                html += "<p>" + _inline_markdown(paragraph) + "</p>\n"
                paragraph = ""
            if not in_list:
                html += "<ul>\n"
                in_list = True
            html += (
                "<li>"
                + _inline_markdown(String(line.removeprefix("- ")))
                + "</li>\n"
            )
        else:
            if in_list:
                html += "</ul>\n"
                in_list = False
            if paragraph != "":
                paragraph += " "
            paragraph += line

    if paragraph != "":
        html += "<p>" + _inline_markdown(paragraph) + "</p>\n"
    if in_list:
        html += "</ul>\n"
    return html^
