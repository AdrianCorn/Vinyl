"""Fetch a Discogs collection, keep the vinyl, write site/index.html."""
import json, os, re, sys, time, urllib.request
from pathlib import Path

USER = "AdrianCorn"
HERE = Path(__file__).parent

def clean(name):  # Discogs adds "(2)" etc. to duplicate artist names
    return re.sub(r" \(\d+\)$", "", name)

def fetch(token, path, key):
    url = f"https://api.discogs.com/users/{USER}/{path}?per_page=100"
    items = []
    while url:
        req = urllib.request.Request(url, headers={
            "User-Agent": "VinylSite/1.0",
            "Authorization": f"Discogs token={token}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        items += data[key]
        url = data["pagination"].get("urls", {}).get("next")
        time.sleep(1.1)  # stay under the rate limit
    return items

def vinyl(items):
    out = []
    for it in items:
        b = it["basic_information"]
        fmt = [f for f in b.get("formats", []) if f.get("name") == "Vinyl"]
        if not fmt:
            continue
        out.append({
            "id": b["id"],
            "title": b["title"],
            "artist": ", ".join(clean(a["name"]) for a in b.get("artists", [])),
            "year": b.get("year") or 0,
            "cover": b.get("cover_image") or b.get("thumb") or "",
            "genres": b.get("genres", []),
            "format": ", ".join(fmt[0].get("descriptions", [])),
            "label": (b.get("labels") or [{}])[0].get("name", ""),
            "added": it.get("date_added", ""),
        })
    return out

def render(records):
    blob = json.dumps(records).replace("<", "\\u003c")
    page = (HERE / "template.html").read_text(encoding="utf-8").replace("__DATA__", blob)
    (HERE / "site").mkdir(exist_ok=True)
    (HERE / "site" / "index.html").write_text(page, encoding="utf-8")
    (HERE / "site" / "filament.html").write_bytes((HERE / "filament.html").read_bytes())

if __name__ == "__main__":
    token = os.environ.get("DISCOGS_TOKEN")
    if not token:
        sys.exit("DISCOGS_TOKEN is not set")
    records = vinyl(fetch(token, "collection/folders/0/releases", "releases"))
    wants = vinyl(fetch(token, "wants", "wants"))
    for w in wants:
        w["want"] = True
    render(records + wants)
    print(f"Built site with {len(records)} records and {len(wants)} wanted")
