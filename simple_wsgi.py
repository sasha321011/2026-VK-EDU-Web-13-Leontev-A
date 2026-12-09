from urllib.parse import parse_qs

def app(environ, start_response):
    method = environ['REQUEST_METHOD']
    query = parse_qs(environ.get('QUERY_STRING', ''))
    post = {}
    
    if method == 'POST':
        try:
            length = int(environ.get('CONTENT_LENGTH') or 0)
            body = environ['wsgi.input'].read(length).decode()
            post = parse_qs(body)
        except Exception:
            pass

    body = f"METHOD: {method}\nGET: {query}\nPOST: {post}\n"
    body_bytes = body.encode('utf-8')
    
    start_response("200 OK", [
        ("Content-Type", "text/plain; charset=utf-8"),
        ("Content-Length", str(len(body_bytes))),
    ])
    return [body_bytes]
