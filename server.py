import json
import re
import urllib.parse
import urllib.request
import urllib.error
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).parent
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"

class ResultParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.current = None
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a":
            href = a.get("href", "")
            if href.startswith("/") and len(href.strip("/").split("/")) >= 2 and not any(x in href for x in ("/search", "/tag/", "/category/")):
                self.current = {"url": urllib.parse.urljoin("https://apkpure.com", href), "title": "", "icon": ""}
        elif tag == "img" and self.current and not self.current["icon"]:
            self.current["icon"] = a.get("src") or a.get("data-src") or a.get("data-original") or ""
        elif tag in ("span", "div") and self.current:
            pass

    def handle_data(self, data):
        if self.current and data.strip():
            value = data.strip()
            if len(value) > 1 and value not in self.current["title"]:
                self.current["title"] = (self.current["title"] + " " + value).strip()

    def handle_endtag(self, tag):
        if tag == "a" and self.current:
            title = re.sub(r"\s+", " ", self.current["title"]).strip()
            if title and len(title) < 100 and not any(x["url"] == self.current["url"] for x in self.items):
                self.current["title"] = title
                self.items.append(self.current)
            self.current = None

class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, payload):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/search":
            q = urllib.parse.parse_qs(parsed.query).get("q", [""])[0].strip()
            if not q:
                return self.send_json(400, {"ok": False, "error": "نام برنامه را وارد کنید."})
            search_url = "https://apkpure.com/search?q=" + urllib.parse.quote(q)
            req = urllib.request.Request(search_url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
            try:
                with urllib.request.urlopen(req, timeout=15) as response:
                    html = response.read(3_000_000).decode("utf-8", "ignore")
                parser = ResultParser()
                parser.feed(html)
                results = parser.items[:20]
                if not results:
                    return self.send_json(200, {"ok": True, "results": [], "message": "صفحه دریافت شد، اما نتیجه قابل‌تشخیص پیدا نشد.", "search_url": search_url})
                return self.send_json(200, {"ok": True, "results": results, "search_url": search_url})
            except urllib.error.HTTPError as e:
                message = "APKPure درخواست را نپذیرفت (HTTP %s). جست‌وجوی مستقیم سایت را باز کنید." % e.code
                return self.send_json(502, {"ok": False, "error": message, "search_url": search_url})
            except Exception:
                return self.send_json(502, {"ok": False, "error": "ارتباط با APKPure برقرار نشد. جست‌وجوی مستقیم سایت را باز کنید.", "search_url": search_url})

        path = parsed.path.lstrip("/") or "index.html"
        target = (BASE / path).resolve()
        if BASE.resolve() not in target.parents and target != BASE.resolve():
            self.send_error(403)
            return
        if not target.is_file():
            self.send_error(404)
            return
        content = target.read_bytes()
        types = {".html":"text/html; charset=utf-8", ".js":"application/javascript; charset=utf-8", ".css":"text/css; charset=utf-8", ".json":"application/json; charset=utf-8", ".webmanifest":"application/manifest+json"}
        self.send_response(200)
        self.send_header("Content-Type", types.get(target.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))

if __name__ == "__main__":
    port = int(__import__("os").environ.get("PORT", "8000"))
    print("APK Finder V10 listening on port", port)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
