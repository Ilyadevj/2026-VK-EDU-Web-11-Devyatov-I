import json
from urllib.parse import parse_qsl

MAX_BODY = 64 * 1024


def parse_pairs(value):
    return parse_qsl(value, keep_blank_values=True, max_num_fields=1000, errors="strict")


def post_parameters(environ):
    length = int(environ.get("CONTENT_LENGTH") or "0")
    if length < 0:
        raise ValueError("Invalid Content-Length")
    if length > MAX_BODY:
        return "413 Content Too Large", {"error": "Maximum body size is 64 KiB"}
    content_type = environ.get("CONTENT_TYPE", "").split(";", 1)[0].strip().lower()
    if length and content_type != "application/x-www-form-urlencoded":
        return "415 Unsupported Media Type", {"error": "Use application/x-www-form-urlencoded"}
    raw = environ["wsgi.input"].read(length)
    return "200 OK", parse_pairs(raw.decode("utf-8"))


def application(environ, start_response):
    status = "200 OK"
    headers = [("Content-Type", "application/json; charset=utf-8")]
    method = environ["REQUEST_METHOD"]
    try:
        if method not in {"GET", "POST"}:
            status = "405 Method Not Allowed"
            headers.append(("Allow", "GET, POST"))
            payload = {"error": "Use GET or POST"}
        else:
            query = parse_pairs(environ.get("QUERY_STRING", ""))
            status, form = post_parameters(environ) if method == "POST" else (status, [])
            payload = {"GET": query, "POST": form} if status == "200 OK" else form
    except (ValueError, UnicodeError):
        status, payload = "400 Bad Request", {"error": "Invalid parameters"}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers.append(("Content-Length", str(len(body))))
    start_response(status, headers)
    return [body]
