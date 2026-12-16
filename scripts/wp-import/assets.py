import truststore; truststore.inject_into_ssl()
import requests, re, os, json, sys
from urllib.parse import urljoin, urlparse, unquote
from concurrent.futures import ThreadPoolExecutor

SITE = sys.argv[1]      # crawl dir
DEST = sys.argv[2]      # public dir
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
HOSTS = ("www.cihanpandoor.com", "cihanpandoor.com")
URLRE = re.compile(r"""(?:https?:)?(?:\\?/){2}(?:www\.)?cihanpandoor\.com(?:\\?/)[^"'\s<>()\\,]*(?:\\/[^"'\s<>()\\,]*)*""")
CSSURL = re.compile(r"""url\(\s*['"]?([^'")]+)['"]?\s*\)""")
ASSET_EXT = re.compile(r"\.(css|js|png|jpe?g|webp|gif|svg|avif|ico|woff2?|ttf|eot|otf|pdf|mp4|webm|json)$", re.I)

found = set()
for fn in os.listdir(SITE + "/html"):
    h = open(f"{SITE}/html/{fn}", encoding="utf-8").read()
    for m in URLRE.findall(h):
        u = m.replace("\\/", "/")
        path = urlparse(u).path
        if ASSET_EXT.search(path) and ("/wp-content/" in path or "/wp-includes/" in path or path.count("/") == 1):
            found.add(path)
    # relative wp paths
    for m in re.findall(r"""["'(](/wp-(?:content|includes)/[^"'\s)?#]+)""", h):
        if ASSET_EXT.search(m): found.add(m)

done, failed = {}, []
def fetch(path):
    local = os.path.join(DEST, unquote(path).lstrip("/"))
    if os.path.exists(local):
        return path, local, None
    try:
        r = S.get("https://www.cihanpandoor.com" + path, timeout=60)
        if r.status_code != 200:
            return path, None, r.status_code
        os.makedirs(os.path.dirname(local), exist_ok=True)
        open(local, "wb").write(r.content)
        return path, local, None
    except Exception as e:
        return path, None, str(e)

queue = sorted(found)
seen = set(queue)
while queue:
    batch, queue = queue, []
    with ThreadPoolExecutor(12) as ex:
        for path, local, err in ex.map(fetch, batch):
            if err is not None:
                failed.append((path, err)); continue
            done[path] = local
            if path.endswith(".css"):
                css = open(local, encoding="utf-8", errors="ignore").read()
                for ref in CSSURL.findall(css):
                    if ref.startswith("data:"): continue
                    u = urljoin("https://www.cihanpandoor.com" + path, ref)
                    p = urlparse(u)
                    if p.netloc in HOSTS and p.path not in seen and ASSET_EXT.search(p.path):
                        seen.add(p.path); queue.append(p.path)

json.dump({"ok": sorted(done), "failed": failed}, open(SITE + "/assets.json", "w"), indent=1)
print("ok", len(done), "failed", len(failed))
for f in failed[:50]: print("FAIL", f)

# CSS files sometimes reference the live domain (e.g. Elementor local Google Fonts): make them root-relative
for path in done:
    if path.endswith(".css"):
        f = done[path]
        css = open(f, encoding="utf-8", errors="ignore").read()
        new = re.sub(r"https?://(?:www\.)?cihanpandoor\.com", "", css)
        if new != css:
            open(f, "w", encoding="utf-8").write(new)
