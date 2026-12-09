"""Slaže podatke iz content/ (gdje ih uređuje Pages CMS) u data/ (što čita stranica).

content/works/*.json        -> radovi u "Works"
content/other-works/*.json  -> radovi u "Other works"
content/books/*.json        -> radovi u "Books"
content/about.json          -> About
content/references.json     -> References

Radovi se slažu po polju "order" (manji broj prije), pa po naslovu.
"""
import json
import sys
from pathlib import Path

SECTIONS = [("work", "content/works"), ("other", "content/other-works"), ("book", "content/books")]


def read(path: Path, default):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except Exception as exc:
        print(f"UPOZORENJE: ne mogu pročitati {path}: {exc}", file=sys.stderr)
        return default
    return data if isinstance(data, type(default)) else default


def number(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 1e9  # bez broja -> na kraj


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    works = []
    for section, folder in SECTIONS:
        entries = []
        for f in sorted((root / folder).glob("*.json")):
            e = read(f, {})
            if not str(e.get("title") or "").strip():
                print(f"preskačem {f}: nema naslova")
                continue
            e["section"] = section
            e["photos"] = [p for p in (e.get("photos") or []) if p]
            entries.append(e)
        entries.sort(key=lambda e: (number(e.get("order")), str(e.get("title")).lower()))
        works += entries
        print(f"{folder}: {len(entries)}")

    about = read(root / "content/about.json", {})
    refs = read(root / "content/references.json", {})
    site = {
        "name": about.get("name") or "Davor Konjikušić",
        "portrait": about.get("portrait") or "",
        "email": about.get("email") or "",
        "about": about.get("sections") or [],
        "references": refs.get("sections") or [],
    }

    out = root / "data"
    out.mkdir(exist_ok=True)
    (out / "works.json").write_text(json.dumps(works, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "site.json").write_text(json.dumps(site, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ukupno radova: {len(works)}")


if __name__ == "__main__":
    main()
