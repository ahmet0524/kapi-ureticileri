"""WordPress (cihanpandoor.com) crawl -> Astro data files.

Usage: python convert.py <crawl_dir> <project_dir>
Writes:
  <project>/src/wp/pages.json      route metadata (one record per URL)
  <project>/src/wp/blocks.json     deduplicated head/tail HTML blocks
  <project>/src/wp/chrome/*.html   shared header/footer shells (before/after content)
  <project>/src/wp/content/**.html page bodies (#qodef-page-outer)
"""
import json, re, os, sys, hashlib
from urllib.parse import unquote
from bs4 import BeautifulSoup, Comment

CRAWL, PROJ = sys.argv[1], sys.argv[2]
OUT = os.path.join(PROJ, "src", "wp")
for d in ("chrome", "content/en", "content/tr", "content/ar"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)

crawl = json.load(open(os.path.join(CRAWL, "crawl.json"), encoding="utf-8"))
DOMAIN = re.compile(r"(?:https?:)?(?:\\?/){2}(?:www\.)?cihanpandoor\.com")

# ---------------------------------------------------------------- helpers
def split_lang(path):
    m = re.match(r"^/(tr|ar)(/.*)$", path)
    return (m.group(1), m.group(2)) if m else ("en", path)

def lang_url(lang, base):
    return base if lang == "en" else f"/{lang}{base}"

def rel(html):
    """Absolute site URLs -> root-relative; /en/ links -> root."""
    html = DOMAIN.sub("", html)
    html = re.sub(r'(href=["\'])/en(["\'])', r"\1/\2", html)
    html = re.sub(r'(href=["\'])/en/', r"\1/", html)
    return html

DROP_SRC = re.compile(r"/woocommerce/|select2|woocommerce-add-to-cart|contact-form-7/includes/(swv/)?js|akismet|comment-reply|elfsight-form-builder|wp-emoji|sourcebuster|order-attribution")
DROP_ID = re.compile(r"^(wc-|woocommerce|contact-form-7-js|wp-emoji|wc_|vc_woocommerce|elfsight-form-builder)")
DROP_INLINE = re.compile(r"woocommerce|wc_order_attribution|ak_js_1|wpcf7|wp-emoji-settings|wpEmojiSettingsSupports")

def keep_script(t):
    if t.get("type") == "speculationrules":
        return False
    if t.get("src") and DROP_SRC.search(t["src"]):
        return False
    if t.get("id") and DROP_ID.search(t["id"]):
        return False
    if not t.get("src") and DROP_INLINE.search(t.string or ""):
        return False
    return True

def keep_head(t):
    n = t.name
    if n == "meta":
        if t.get("name") in ("generator", "redi-version"):
            return False
        if t.get("property") == "og:url" or t.get("charset") or t.get("name") == "viewport":
            return False  # layout writes these
        return True
    if n == "title":
        return False
    if n == "link":
        relv = " ".join(t.get("rel", []))
        if relv in ("canonical", "shortlink", "EditURI", "https://api.w.org/", "pingback", "profile"):
            return False
        if relv == "alternate":
            return False  # feeds, oembed, json, hreflang -> regenerated
        if "stylesheet" in relv and re.search(r"woocommerce|wc-blocks", t.get("href", "")):
            return False
        if relv == "dns-prefetch" and "s.w.org" in t.get("href", ""):
            return False
        return True
    if n == "style":
        if t.get("id") in ("woocommerce-inline-inline-css", "wp-emoji-styles-inline-css"):
            return False
        return True
    if n == "script":
        return keep_script(t)
    if n == "noscript":
        return "woocommerce" not in str(t)
    return True

BLOCKS = {}
def block(html):
    h = hashlib.md5(html.encode()).hexdigest()[:10]
    BLOCKS[h] = html
    return h

CHROME = {}
def chrome(html):
    h = hashlib.md5(html.encode()).hexdigest()[:10]
    if h not in CHROME:
        CHROME[h] = html
        open(os.path.join(OUT, "chrome", h + ".html"), "w", encoding="utf-8").write(html)
    return h

CURRENT = re.compile(r"\s*\b(current-menu-item|current_page_item|current-menu-ancestor|current-menu-parent|current_page_parent|current_page_ancestor|current-page-ancestor|qodef--active)\b")

# --------------------------------------------- Elfsight quote form -> static form
FORM_TXT = {
    "en": {"select": "Select", "ok": "Form Submitted Successfully", "err": "Please fill in all required fields"},
    "tr": {"select": "Seçiniz", "ok": "Form Başarıyla Gönderildi", "err": "Lütfen gerekli tüm alanları doldurun"},
    "ar": {"select": "اختر", "ok": "تم تقديم النموذج بنجاح", "err": "يرجى ملء جميع الحقول اللازمة"},
}

def slugify(s):
    s = re.sub(r"[\[\]]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "field"

def elfsight_form(opts, lang):
    t = FORM_TXT[lang]
    out = ['<form class="wpcf7-form cp-static-form" data-form-name="quote" method="post" novalidate>',
           '<input type="hidden" name="access_key" value="{{WEB3FORMS_KEY}}"/>',
           '<input type="hidden" name="subject" value="CihanpanDoor - Teklif Al ({})"/>'.format(lang.upper()),
           '<input type="hidden" name="from_name" value="cihanpandoor.com"/>',
           '<input type="checkbox" name="botcheck" class="cp-hp" tabindex="-1" autocomplete="off"/>',
           '<div class="cp-form-grid">']
    for i, f in enumerate(opts["fields"]):
        label = (f.get("label") or "").strip()
        name = label or f"field-{i}"
        req = " required" if f.get("required") else ""
        star = " *" if f.get("required") else ""
        w = f.get("columnWidth", 100)
        cell = f'<div class="cp-form-cell" style="--cp-w:{w}%">'
        esc = lambda s: s.replace('"', "&quot;")
        if f["type"] in ("text", "email", "phone"):
            typ = {"phone": "tel"}.get(f["type"], f["type"])
            cell += (f'<label class="cp-form-label">{label}{star}</label>'
                     f'<span class="wpcf7-form-control-wrap"><input class="wpcf7-form-control wpcf7-text" type="{typ}" name="{esc(name)}"{req}/></span>')
        elif f["type"] == "dropdown":
            opts_html = "".join(f"<option>{o}</option>" for o in dict.fromkeys(f.get("options", "").split("\n")) if o)
            cell += (f'<label class="cp-form-label">{label}{star}</label>'
                     f'<span class="wpcf7-form-control-wrap"><select class="wpcf7-form-control wpcf7-select" name="{esc(name)}"{req}>'
                     f'<option value="">{t["select"]}</option>{opts_html}</select></span>')
        elif f["type"] == "textarea":
            cell += (f'<label class="cp-form-label">{label}{star}</label>'
                     f'<span class="wpcf7-form-control-wrap"><textarea class="wpcf7-form-control wpcf7-textarea" rows="6" name="{esc(name)}"{req}></textarea></span>')
        elif f["type"] == "checkbox":
            text = rel(f.get("options", ""))
            cell += (f'<label class="cp-form-check"><input type="checkbox" name="consent" value="yes"{req}/> <span>{text}</span></label>')
        cell += "</div>"
        out.append(cell)
    out.append("</div>")
    out.append(f'<button class="wpcf7-form-control wpcf7-submit qodef-button qodef-size--normal qodef-layout--filled qodef-m" type="submit">'
               f'<span class="qodef-m-reveal"></span><span class="qodef-m-text">{opts.get("submitText", "Send")}</span></button>')
    out.append(f'<div class="wpcf7-response-output" aria-hidden="true" data-ok="{t["ok"]}" data-err="{t["err"]}"></div></form>')
    return '<div class="wpcf7 cp-form-wrap">' + "".join(out) + "</div>"

CF7_TXT = {"en": FORM_TXT["en"], "tr": FORM_TXT["tr"], "ar": FORM_TXT["ar"]}

def convert_forms(soup, lang):
    # Contact Form 7 -> static (Web3Forms) form keeping the same markup/classes
    for form in soup.select("form.wpcf7-form"):
        for el in form.select("fieldset.hidden-fields-container, .akismet-fields-container"):
            el.decompose()
        form.attrs = {"class": ["wpcf7-form", "cp-static-form"], "method": "post", "novalidate": "", "data-form-name": "contact"}
        hidden = BeautifulSoup(
            '<input type="hidden" name="access_key" value="{{WEB3FORMS_KEY}}"/>'
            f'<input type="hidden" name="subject" value="CihanpanDoor - İletişim Formu ({lang.upper()})"/>'
            '<input type="hidden" name="from_name" value="cihanpandoor.com"/>'
            '<input type="checkbox" name="botcheck" class="cp-hp" tabindex="-1" autocomplete="off"/>', "html.parser")
        form.insert(0, hidden)
        for el in form.select("[aria-required=true]"):
            el["required"] = ""
        out = form.select_one(".wpcf7-response-output")
        if out:
            out["data-ok"] = FORM_TXT[lang]["ok"]; out["data-err"] = FORM_TXT[lang]["err"]
    # Elfsight form builder -> static form
    for div in soup.select("div.elfsight-widget-form-builder"):
        opts = json.loads(unquote(div["data-elfsight-form-builder-options"]))
        div.replace_with(BeautifulSoup(elfsight_form(opts, lang), "html.parser"))

# ---------------------------------------------------------------- main loop
pages = []
groups = {}
for path, info in crawl.items():
    if info.get("status") != 200 or "file" not in info:
        continue
    lang, base = split_lang(path)
    groups.setdefault(base, set()).add(lang)

for path, info in sorted(crawl.items()):
    if info.get("status") != 200 or "file" not in info:
        continue
    lang, base = split_lang(path)
    raw = open(os.path.join(CRAWL, "html", info["file"]), encoding="utf-8").read()
    soup = BeautifulSoup(raw, "html.parser")
    html_el, head, body = soup.find("html"), soup.find("head"), soup.find("body")

    title = head.title.get_text().strip() if head.title else ""
    desc = head.find("meta", attrs={"name": "description"})
    robots = head.find("meta", attrs={"name": "robots"})

    # ---- head blocks
    head_blocks = []
    for t in head.find_all(recursive=False):
        if not keep_head(t):
            continue
        s = str(t)
        if not (t.name == "script" and t.get("type") == "application/ld+json"):
            s = rel(s)
        head_blocks.append(block(s))

    # ---- body
    for c in body.find_all(string=lambda x: isinstance(x, Comment)):
        c.extract()
    convert_forms(body, lang)
    outer = body.find(id="qodef-page-outer")
    # scripts outside content -> tail (order preserved)
    tail = []
    for s in body.find_all(["script", "style", "link"]):
        if outer in s.parents:
            continue
        if s.name == "link" and re.search(r"woocommerce|wc-blocks", s.get("href", "")):
            s.extract(); continue
        if s.name != "script" or keep_script(s):
            tail.append(block(rel(str(s))))
        s.extract()
    # scripts inside content: drop unwanted ones, keep the rest in place
    for s in outer.find_all("script"):
        if not keep_script(s):
            s.extract()
    content = rel(str(outer))
    marker = "<!--CP_CONTENT-->"
    outer.replace_with(Comment("CP_CONTENT"))
    shell = rel(body.decode_contents())
    # language-switch links -> placeholders
    for l in ("tr", "en", "ar"):
        target = lang_url(l, base) if l != "en" else base
        for variant in {f"/{l}{base}" if base != "/" else f"/{l}/", target}:
            shell = shell.replace(f'href="{variant}" title=', f'href="{{{{ALT_{l.upper()}}}}}" title=')
    shell = CURRENT.sub("", shell).replace(' aria-current="page"', "")
    shell = re.sub(r"qodef-custom-font-\d+", "qodef-custom-font-0", shell)
    shell = re.sub(r'"page_id":\d+', '"page_id":0', shell)
    shell = re.sub(r"\s*\bpage_item page-item-\d+", "", shell)
    shell = re.sub(r">\s+<", ">\n<", shell).strip()
    before, after = shell.split(marker)
    before = before.replace(' loading="lazy"', "")
    pages.append({
        "path": path,
        "lang": lang,
        "base": base,
        "htmlLang": html_el.get("lang", lang),
        "dir": html_el.get("dir"),
        "bodyAttrs": {k: (" ".join(v) if isinstance(v, list) else v) for k, v in body.attrs.items()},
        "title": title,
        "description": desc["content"] if desc else "",
        "robots": robots["content"] if robots else "",
        "head": head_blocks,
        "before": chrome(before),
        "after": chrome(after),
        "tail": tail,
        "content": f"{lang}/{(base.strip('/') or 'index').replace('/', '__')}.html",
        "alternates": sorted(groups[base]),
    })
    open(os.path.join(OUT, "content", pages[-1]["content"]), "w", encoding="utf-8").write(content)

json.dump(pages, open(os.path.join(OUT, "pages.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(BLOCKS, open(os.path.join(OUT, "blocks.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("pages", len(pages), "blocks", len(BLOCKS), "chrome", len(CHROME))

# ------------------------------------------- Yoast sitemap groups (same file names)
import glob
sitemaps = {}
for f in sorted(glob.glob(os.path.join(CRAWL, "sm-*.xml"))):
    name = os.path.basename(f)[3:-4] + "-sitemap.xml"
    xml = open(f, encoding="utf-8").read()
    entries = []
    for m in re.finditer(r"<url>\s*<loc>([^<]+)</loc>(?:\s*<lastmod>([^<]+)</lastmod>)?", xml):
        base = DOMAIN.sub("", m.group(1)) or "/"
        if any(p["path"] == base for p in pages):
            entries.append({"base": base, "lastmod": m.group(2)})
    if entries:
        sitemaps[name] = entries
json.dump(sitemaps, open(os.path.join(OUT, "sitemaps.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("sitemaps", {k: len(v) for k, v in sitemaps.items()})
