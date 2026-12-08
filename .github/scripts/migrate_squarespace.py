"""Jednokratni prijenos sadržaja sa stare davorko.net (Squarespace) u novu stranicu.

Pokreće ga GitHub Actions (migracija.yml). Skida tekstove, fotografije,
videe i PDF-ove sa stare stranice i zapisuje data/works.json i data/site.json.
"""
import io
import json
import re
import sys
import time
import unicodedata
import urllib.parse
from pathlib import Path

import requests
from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from PIL import Image

BASE = "https://www.davorko.net"
ROOT = Path(__file__).resolve().parents[2]
IMG_DIR = ROOT / "images"
FILE_DIR = ROOT / "files"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}

PAGES = [
    ("work", "/mantika/"), ("work", "/slana/"), ("work", "/autoput-highway/"), ("work", "/aura-f37/"),
    ("work", "/aura-f37-welcome/"), ("work", "/holy-people-sveti-ljudi/"), ("work", "/red-mud/"),
    ("work", "/you-can-not-send-a-postcard-from-the-bottom-of-the-sea/"), ("work", "/genogram/"),
    ("work", "/the-viewers-promatraci/"),
    ("other", "/sea-of-dead-stars/"), ("other", "/branko-savic/"), ("other", "/smoki/"),
    ("other", "/typologies-of-faith/"), ("other", "/typologies-of-lostness/"), ("other", "/summer-photo-diary/"),
    ("other", "/moscowhorizons2011/"), ("other", "/montenegrin-pictorialism/"),
    ("book", "/crveno-svjetlo/"), ("book", "/red-glow/"), ("book", "/tu-nema-nicega/"), ("book", "/our-house/"),
]
LISTINGS = {"other": "/vidi-vidi", "book": "/books"}
TEXT_TAGS = {"p", "h1", "h2", "h3", "h4", "li", "blockquote"}
CAPTION_CLASSES = ("image-caption", "gallery-caption")

session = requests.Session()
session.headers.update(UA)


def get(url, **kw):
    for attempt in range(4):
        try:
            r = session.get(url, timeout=60, **kw)
            if r.status_code == 200:
                return r
            print(f"  {r.status_code} {url}")
        except requests.RequestException as exc:
            print(f"  greška {url}: {exc}")
        time.sleep(2 + attempt * 3)
    return None


def slugify(text):
    s = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "rad"


def clean(text):
    text = text.replace(" ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def in_caption(el):
    for parent in el.parents:
        if not isinstance(parent, Tag):
            continue
        if parent.name == "figcaption":
            return True
        if any(c in (parent.get("class") or []) for c in CAPTION_CLASSES):
            return True
    return False


def file_link(href):
    """PDF i slične datoteke sa Squarespacea prebaci u files/, da ne nestanu."""
    absolute = urllib.parse.urljoin(BASE + "/", href)
    host = urllib.parse.urlparse(absolute).netloc
    is_sqsp_file = "static1.squarespace.com" in host or (
        host.endswith("davorko.net") and urllib.parse.urlparse(absolute).path.startswith("/s/")
    )
    if not is_sqsp_file:
        return absolute
    name = urllib.parse.unquote(urllib.parse.urlparse(absolute).path.rsplit("/", 1)[-1]) or "datoteka"
    name = re.sub(r"[^\w.\-]+", "-", name)
    dest = FILE_DIR / name
    if not dest.exists():
        r = get(absolute)
        if r is None:
            return absolute
        FILE_DIR.mkdir(exist_ok=True)
        dest.write_bytes(r.content)
        print(f"  datoteka {name} ({len(r.content) // 1024} KB)")
    return "files/" + name


def text_of(el):
    """Tekst elementa; poveznice postaju [tekst](adresa), <br> postaje novi red."""
    out = []
    for node in el.descendants:
        if isinstance(node, Comment):
            continue
        if isinstance(node, NavigableString):
            if any(isinstance(a, Tag) and a.name == "a" for a in node.parents if a is not el and el in a.parents):
                continue
            out.append(str(node))
        elif node.name == "br":
            out.append("\n")
        elif node.name == "a":
            label = clean(node.get_text())
            href = (node.get("href") or "").strip()
            if not href or href.startswith("#") or not label:
                out.append(node.get_text())
                continue
            if href.startswith("/") and not href.startswith("/s/"):
                href = BASE + href
            if href.startswith(("http", "/s/")):
                href = file_link(href)
            out.append(f"[{label}]({href})" if href.startswith(("http", "files/", "mailto:")) else label)
    return clean("".join(out))


def parse(url):
    r = get(BASE + url)
    if r is None:
        sys.exit(f"Ne mogu otvoriti {url}")
    soup = BeautifulSoup(r.text, "html.parser")
    main = soup.find("main") or soup.find(id="page") or soup.body
    for bad in main.find_all(["script", "style", "noscript", "nav", "header", "footer"]):
        bad.decompose()
    title = (soup.title.get_text() if soup.title else url).split(" — ")[0].strip()
    blocks, seen = [], set()
    for el in main.find_all(True):
        name = el.name
        if name in TEXT_TAGS:
            if in_caption(el) or el.find(list(TEXT_TAGS)):
                continue
            t = text_of(el)
            if t:
                blocks.append({"t": "text", "text": t})
        elif name == "img":
            src = (el.get("data-src") or el.get("data-image") or el.get("src") or "").split("?")[0]
            if not re.search(r"squarespace-cdn|static1\.squarespace", src) or src in seen:
                continue
            seen.add(src)
            cap = ""
            fig = el.find_parent(["figure"]) or el.find_parent(class_=re.compile("slide|image-block-wrapper|sqs-block"))
            if fig:
                c = fig.find("figcaption") or fig.find(class_="image-caption")
                cap = clean(c.get_text()) if c else ""
            blocks.append({"t": "img", "src": src, "cap": cap})
        elif name == "iframe" or el.has_attr("data-html"):
            raw = (el.get("src") or "") + " " + (el.get("data-html") or "")
            m = re.search(r"https?://[^\"' <>]*(vimeo\.com|youtube\.com|youtu\.be)[^\"' <>]*", raw)
            if m:
                v = m.group(0).replace("&amp;", "&")
                if v not in [b.get("src") for b in blocks if b["t"] == "video"]:
                    blocks.append({"t": "video", "src": v})
    return title, blocks


def save_image(src, dest):
    r = get(src, headers={"Accept": "image/jpeg,image/png;q=0.9,*/*;q=0.5"})
    if r is None:
        print(f"  PRESKOČENO {src}")
        return False
    data = r.content
    ctype = r.headers.get("content-type", "")
    if "jpeg" in ctype or data[:3] == b"\xff\xd8\xff":
        dest.write_bytes(data)
    else:
        im = Image.open(io.BytesIO(data))
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        im.save(dest, "JPEG", quality=90, optimize=True, progressive=True)
    return True


def is_heading(text):
    t = text.strip()
    return len(t) < 70 and not re.match(r"^\d{4}", t) and not t.endswith(".") and "\n" not in t


def norm(s):
    return re.sub(r"[^a-z0-9čćšžđ]+", " ", s.lower()).strip()


def listing_info(path, titles):
    """Opisi i naslovne slike s popisnih stranica (/books, /vidi-vidi)."""
    _, blocks = parse(path)
    descs, covers = {}, {}
    current, last_title = None, None
    for b in blocks:
        if b["t"] == "text":
            t = b["text"]
            if t == "— view —":
                continue
            match = next((k for k in titles if norm(k) == norm(t) or norm(t) in norm(k) or norm(k) in norm(t)), None)
            if match and is_heading(t):
                current = last_title = match
                continue
            if current and current not in covers:
                descs.setdefault(current, []).append(t)
        elif b["t"] == "img" and last_title:
            covers.setdefault(last_title, b["src"])
            current = None
    return descs, covers


def sections_from(blocks):
    sections, cur = [], {"title": "", "text": []}
    for b in blocks:
        if b["t"] != "text":
            continue
        t = b["text"]
        if is_heading(t) and len(t) < 60:
            if cur["title"] or cur["text"]:
                sections.append(cur)
            cur = {"title": t, "text": []}
        else:
            cur["text"].append(t)
    if cur["title"] or cur["text"]:
        sections.append(cur)
    return [{"title": s["title"], "text": "\n\n".join(s["text"])} for s in sections]


def main():
    if (ROOT / "data" / ".migrirano").exists():
        print("Prijenos je već napravljen, ništa ne diram.")
        return
    IMG_DIR.mkdir(exist_ok=True)
    pages = []
    for section, url in PAGES:
        title, blocks = parse(url)
        print(f"{url}: {title} – {sum(b['t'] == 'img' for b in blocks)} fotki")
        pages.append({"section": section, "url": url, "title": title, "blocks": blocks})

    extra = {}
    for section, path in LISTINGS.items():
        titles = [p["title"] for p in pages if p["section"] == section]
        extra[section] = listing_info(path, titles)

    works, used = [], set()
    for p in pages:
        slug = slugify(p["url"].strip("/"))
        texts = [b["text"] for b in p["blocks"] if b["t"] == "text" and b["text"] != "— view —"]
        if texts and norm(texts[0]) == norm(p["title"]):
            texts = texts[1:]
        descs, covers = extra.get(p["section"], ({}, {}))
        intro = descs.get(p["title"], [])
        body = "\n\n".join(texts)
        if intro and norm(intro[0])[:60] not in norm(body):
            texts = intro + texts
        photos, caps = [], []
        for b in [b for b in p["blocks"] if b["t"] == "img"]:
            n = len(photos) + 1
            name = f"{slug}-{n:03d}.jpg"
            if save_image(b["src"], IMG_DIR / name):
                photos.append("/images/" + name)
                caps.append(b["cap"] or "-")
                used.add(b["src"])
        thumb = ""
        cover = covers.get(p["title"])
        if cover and cover not in used:
            name = f"{slug}-cover.jpg"
            if save_image(cover, IMG_DIR / name):
                thumb = "/images/" + name
        while caps and caps[-1] == "-":
            caps.pop()
        works.append({
            "title": p["title"],
            "section": p["section"],
            "year": "",
            "info": "",
            "text": "\n\n".join(texts),
            "photos": photos,
            "videos": "\n".join(b["src"] for b in p["blocks"] if b["t"] == "video"),
            "thumbnail": thumb,
            "captions": "\n".join(caps),
        })

    _, about_blocks = parse("/about")
    _, ref_blocks = parse("/references")
    portrait = ""
    about_img = next((b for b in about_blocks if b["t"] == "img"), None)
    if about_img and save_image(about_img["src"], IMG_DIR / "portret.jpg"):
        portrait = "/images/portret.jpg"
    site = {
        "name": "Davor Konjikušić",
        "portrait": portrait,
        "about": sections_from(about_blocks),
        "references": sections_from(ref_blocks),
        "email": "",
    }
    (ROOT / "data" / "works.json").write_text(json.dumps(works, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "data" / "site.json").write_text(json.dumps(site, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "data" / ".migrirano").write_text(time.strftime("%Y-%m-%d %H:%M") + "\n")
    print(f"Gotovo: {len(works)} radova, {sum(len(w['photos']) for w in works)} fotografija.")


if __name__ == "__main__":
    main()
