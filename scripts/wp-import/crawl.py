import truststore; truststore.inject_into_ssl()
import requests, re, os, json, sys, hashlib
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

BASE = "https://www.cihanpandoor.com"
OUT = sys.argv[1]
os.makedirs(OUT + "/html", exist_ok=True)
S = requests.Session()
S.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"

seeds = [l.strip() for l in open(OUT + "/seeds.txt") if l.strip()]
SKIP = re.compile(r"/(wp-content|wp-json|wp-admin|wp-includes|feed|comments|xmlrpc|cart|checkout|my-account|shop|product|product-category|product-tag)(/|$)|\.(pdf|jpg|jpeg|png|webp|gif|svg|zip|xml|php)$|[?#]", re.I)

def norm(u):
    p = urlparse(u)
    if p.netloc not in ("www.cihanpandoor.com", "cihanpandoor.com"):
        return None
    path = p.path or "/"
    if SKIP.search(path) or p.query:
        return None
    if not path.endswith("/"):
        path += "/"
    return path

queue, seen, results = [], set(), {}
for s in seeds:
    path = norm(s)
    for pre in ("", "/tr", "/ar", "/en"):
        q = (pre + path) if path != "/" else (pre + "/" if pre else "/")
        if q not in seen:
            seen.add(q); queue.append(q)

while queue:
    path = queue.pop(0)
    try:
        r = S.get(BASE + path, allow_redirects=False, timeout=30)
    except Exception as e:
        results[path] = {"status": "ERR", "err": str(e)}; continue
    info = {"status": r.status_code}
    if r.is_redirect:
        info["location"] = r.headers.get("Location")
        results[path] = info
        loc = norm(urljoin(BASE + path, info["location"]))
        if loc and loc not in seen:
            seen.add(loc); queue.append(loc)
        print(path, r.status_code, "->", info["location"], flush=True)
        continue
    if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
        fn = hashlib.md5(path.encode()).hexdigest()[:12] + ".html"
        open(f"{OUT}/html/{fn}", "w", encoding="utf-8").write(r.text)
        info["file"] = fn
        soup = BeautifulSoup(r.text, "lxml")
        info["title"] = soup.title.string.strip() if soup.title and soup.title.string else ""
        for a in soup.find_all(["a", "link"], href=True):
            n = norm(urljoin(BASE + path, a["href"]))
            if n and n not in seen:
                seen.add(n); queue.append(n)
    results[path] = info
    print(path, r.status_code, info.get("title", "")[:60], flush=True)

json.dump(results, open(OUT + "/crawl.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TOTAL", len(results))
