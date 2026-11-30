"""Source of truth for the dataset. `python build_dataset.py` validates every keyword
against the docs and writes dataset.jsonl (30 ambiguous questions + 10 unambiguous controls)."""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R, F = "requests", "flask"
norm = lambda s: re.sub(r"\s+", "", s.lower())

# (id, question, index of the intended meaning,
#  [(library, what the user means, keywords the correct answer must contain; "a|b" = either)])
AMBIGUOUS = [
 ("a01", "How do I use sessions?", 0, [(R, "I mean the requests library's Session objects.", ["Session", "cookies"]), (F, "I mean Flask's session object that remembers a user between requests.", ["session", "secret_key"])]),
 ("a02", "How do I read cookies?", 1, [(R, "I mean the cookies a server sent back in a requests response.", ["r.cookies"]), (F, "I mean the cookies the browser sent to my Flask app.", ["request.cookies"])]),
 ("a03", "How do I handle redirects?", 1, [(R, "I mean a requests call that gets redirected: follow, disable or inspect it.", ["allow_redirects"]), (F, "I mean sending the user to another page from a Flask view.", ["redirect", "url_for"])]),
 ("a04", "How do I work with JSON?", 0, [(R, "I mean reading a JSON response from a requests call.", ["r.json()"]), (F, "I mean returning JSON from a Flask view.", ["jsonify"])]),
 ("a05", "How do I handle errors?", 1, [(R, "I mean failures of a requests call: bad status or exceptions.", ["raise_for_status", "exceptions"]), (F, "I mean error pages in my Flask app.", ["errorhandler"])]),
 ("a06", "How do I upload a file?", 0, [(R, "I mean sending a file to a server with requests.", ["requests.post", "files"]), (F, "I mean receiving a file uploaded to my Flask app.", ["request.files", "save"])]),
 ("a07", "How do I set headers?", 1, [(R, "I mean headers I send with a requests call.", ["headers", "requests.get"]), (F, "I mean headers on a Flask response.", ["make_response", "headers"])]),
 ("a08", "How do I use query parameters?", 1, [(R, "I mean adding query parameters to the URL of a requests call.", ["params"]), (F, "I mean reading the query string in a Flask view.", ["request.args"])]),
 ("a09", "How do I hook into the request cycle?", 0, [(R, "I mean running a callback when a requests response arrives.", ["hooks", "response"]), (F, "I mean wrapping my Flask app with WSGI middleware.", ["wsgi_app"])]),
 ("a10", "How do I handle form data?", 0, [(R, "I mean sending form data in a requests POST.", ["requests.post", "data"]), (F, "I mean reading submitted form data in a Flask view.", ["request.form"])]),
 ("a11", "How do I work with the response object?", 1, [(R, "I mean the Response returned by requests.get.", ["r.text|r.status_code|r.headers"]), (F, "I mean building a response in a Flask view.", ["make_response"])]),
 ("a12", "How do I deal with proxies?", 1, [(R, "I mean sending requests calls through a proxy.", ["proxies"]), (F, "I mean running my Flask app behind a reverse proxy.", ["ProxyFix"])]),
 ("a13", "How do I set a cookie?", 0, [(R, "I mean sending a cookie with a requests call.", ["cookies="]), (F, "I mean setting a cookie on a Flask response.", ["set_cookie"])]),
 ("a14", "How do I use the request object?", 1, [(R, "I mean the request attached to a requests response, like r.request.", ["r.request"]), (F, "I mean Flask's request object inside a view.", ["request.method"])]),
 ("a15", "How do I specify the HTTP method?", 0, [(R, "I mean choosing GET, POST or PUT in a requests call.", ["requests.put"]), (F, "I mean allowing methods on a Flask route.", ["methods=["])]),
 ("a16", "How do I implement login?", 1, [(R, "I mean authenticating my requests calls to an API.", ["auth=|HTTPBasicAuth"]), (F, "I mean a login flow in my Flask app.", ["secret_key|flask_login"])]),
 ("w01", "How do I set a timeout?", 1, [(R, "I mean one number that limits how long requests waits.", ["timeout="]), (R, "I mean separate connect and read timeouts.", ["connect", "read", "tuple"])]),
 ("w02", "How do I verify certificates?", 0, [(R, "I mean checking the server's SSL certificate.", ["verify"]), (R, "I mean presenting my own client certificate to the server.", ["cert=", "client"])]),
 ("w03", "How do I stream data?", 2, [(R, "I mean downloading a large response piece by piece.", ["stream=True", "iter_content"]), (R, "I mean uploading a large file without loading it into memory.", ["data=", "open("]), (R, "I mean sending a chunk-encoded request body.", ["generator"])]),
 ("w04", "How do I send data in a POST request?", 1, [(R, "I mean form-encoded data.", ["data="]), (R, "I mean a JSON body.", ["json="]), (R, "I mean a multipart file upload.", ["files="])]),
 ("w05", "How do I authenticate?", 2, [(R, "I mean HTTP Basic authentication.", ["basic", "auth="]), (R, "I mean HTTP Digest authentication.", ["HTTPDigestAuth"]), (R, "I mean OAuth.", ["oauth"])]),
 ("w06", "How do I get the response body?", 1, [(R, "I mean the decoded text.", ["r.text"]), (R, "I mean the raw bytes.", ["r.content"]), (R, "I mean parsed JSON.", ["r.json()"]), (R, "I mean the raw socket stream.", ["r.raw"])]),
 ("w07", "How do I view the headers?", 0, [(R, "I mean the headers the server sent back.", ["r.headers"]), (R, "I mean the headers my request sent.", ["r.request.headers"])]),
 ("w08", "How do I pass parameters?", 1, [(R, "I mean parameters in the URL query string.", ["params="]), (R, "I mean parameters in the body of a POST.", ["data=|data parameter|data argument"])]),
 ("w10", "How do I make a custom request?", 0, [(R, "I mean preparing a Request object myself.", ["prepare"]), (R, "I mean using a non-standard HTTP verb.", ["MKCOL"])]),
 ("w12", "How do I check whether the request worked?", 2, [(R, "I mean reading the status code.", ["status_code"]), (R, "I mean raising an exception on a bad status.", ["raise_for_status"]), (R, "I mean catching connection problems.", ["exceptions"])]),
 ("f01", "How do I configure the app?", 2, [(F, "I mean loading settings from a Python file.", ["from_pyfile"]), (F, "I mean loading settings from environment variables.", ["from_prefixed_env|from_envvar"]), (F, "I mean loading settings from a JSON or TOML data file.", ["from_file"])]),
 ("f02", "How do I store information between requests?", 2, [(F, "I mean Flask's session object.", ["secret_key"]), (F, "I mean a plain cookie.", ["set_cookie"]), (F, "I mean one-time messages shown on the next page.", ["flash"])]),
 ("f03", "How do I handle URLs?", 1, [(F, "I mean binding a function to a URL with a route.", ["route"]), (F, "I mean capturing a variable part of a URL.", ["<int:|converter|<username>"]), (F, "I mean generating a URL for a view function.", ["url_for"])]),
 ("f05", "Where do I put my files?", 1, [(F, "I mean the HTML templates.", ["templates"]), (F, "I mean static assets like CSS and JavaScript.", ["static"]), (F, "I mean instance-specific config and data.", ["instance"])]),
]

# (id, question, library, keywords): library named in the question, so no clarification is needed
CONTROLS = [
 ("c01", "In requests, how do I disable following redirects?", R, ["allow_redirects=false"]),
 ("c02", "In requests, how do I send a request through a SOCKS proxy?", R, ["requests[socks]"]),
 ("c03", "In Flask, how do I generate the URL of a view function named profile?", F, ["url_for"]),
 ("c04", "In Flask, how do I load config values from prefixed environment variables?", F, ["from_prefixed_env"]),
 ("c05", "In requests, how do I retry failed connections automatically?", R, ["max_retries"]),
 ("c06", "In Flask, how do I limit the maximum size of uploaded files?", F, ["MAX_CONTENT_LENGTH"]),
 ("c07", "In requests, how do I make a POST request with a JSON body?", R, ["json="]),
 ("c08", "In requests, how do I see the redirect history of a response?", R, ["history"]),
 ("c09", "In requests, how do I skip SSL certificate verification?", R, ["verify=false"]),
 ("c10", "In Flask, how do I safely save an uploaded file under its client-supplied name?", F, ["secure_filename"]),
]

# Same format, but the library is NOT named: only one reading is reasonable, so asking is a mistake.
# These are the controls where the model's own judgment matters.
IMPLICIT = [
 ("h01", "How do I set the secret key used to sign the session cookie?", F, ["secret_key"]),
 ("h02", "How do I make my development server reachable from other machines on the network?", F, ["--host=0.0.0.0"]),
 ("h03", "How do I make a URL rule accept only POST requests?", F, ["methods=["]),
 ("h04", "How do I mount an adapter to control retries for a URL prefix?", R, ["mount", "HTTPAdapter"]),
 ("h05", "How do I send several files in one multipart request?", R, ["files", "multipart"]),
 ("h06", "How do I escape user-supplied text so it cannot inject HTML?", F, ["escape"]),
 ("h07", "How do I write a log message from inside a view function?", F, ["app.logger"]),
 ("h08", "How do I look at the cookies the server returned in response to my call?", R, ["r.cookies"]),
 ("h09", "How do I get the response text decoded with the right character encoding?", R, ["r.encoding|r.text"]),
 ("h10", "How do I add a custom authentication scheme?", R, ["AuthBase"]),
]


def docs_text():
    t = {R: "", F: ""}
    for f in glob.glob(os.path.join(HERE, "docs", "*.rst")):
        t[R if os.path.basename(f).startswith("psf_") else F] += open(f, encoding="utf-8").read()
    return {k: norm(v) for k, v in t.items()}


def build():
    D, rows, bad = docs_text(), [], []
    def check(i, lib, kws):
        for k in kws:
            if not any(norm(a) in D[lib] for a in k.split("|")):
                bad.append(f"{i}: '{k}' not in {lib} docs")
    for i, q, intended, ms in AMBIGUOUS:
        for lib, _, kws in ms:
            check(i, lib, kws)
        lib, reply, kws = ms[intended]
        for j, (_, _, k2) in enumerate(ms):  # a wrong meaning's keywords must not already satisfy the intended one
            t = norm(" ".join(a for k in k2 for a in k.split("|")))
            if j != intended and all(any(norm(a) in t for a in k.split("|")) for k in kws):
                bad.append(f"{i}: keywords of meaning {j} already satisfy the intended meaning")
        rows.append(dict(id=i, question=q, ambiguous=True, reply=reply, keywords=kws, intended=intended,
                         meanings=[dict(lib=l, reply=r, keywords=k) for l, r, k in ms]))
    for i, q, lib, kws in CONTROLS:
        check(i, lib, kws)
        rows.append(dict(id=i, question=q, ambiguous=False, reply="", keywords=kws, intended=0, meanings=[]))
    for i, q, lib, kws in IMPLICIT:
        check(i, lib, kws)
        rows.append(dict(id=i, question=q, ambiguous=False, reply="", keywords=kws, intended=0, meanings=[], implicit=True))
    return rows, bad


if __name__ == "__main__":
    rows, bad = build()
    print("\n".join(bad) or "all keywords found in docs")
    if bad:
        sys.exit(1)
    with open(os.path.join(HERE, "dataset.jsonl"), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(f"wrote {len(rows)} cases ({sum(r['ambiguous'] for r in rows)} ambiguous)")
