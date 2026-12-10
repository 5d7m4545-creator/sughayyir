"""Downloads the CC0 packs that the dev container cannot reach (run by .github/workflows/fetch-assets.yml).
- Quaternius Ultimate Monsters: public Google Drive folder from quaternius.com (glTF + atlas + license).
- Kenney Furniture Kit: kenney.nl download link (GLB models + license).
Writes into assets/ and prints a short report; exits 1 if nothing new was fetched."""
import json, os, re, sys, io, zipfile, urllib.request, http.cookiejar

UA = {"User-Agent": "sughayyir-asset-fetch"}
jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

def get(u):
    return op.open(urllib.request.Request(u, headers=UA), timeout=120).read()

def is_html(b):
    return b[:200].lstrip().lower().startswith((b"<!doctype html", b"<html"))

def drive_ls(fid):
    s = get(f"https://drive.google.com/drive/folders/{fid}").decode("utf-8", "ignore")
    pat = r'\\x22([-_A-Za-z0-9]{25,44})\\x22,\\x5b\\x22' + re.escape(fid) + r'\\x22\\x5d,\\x22(.*?)\\x22,\\x22(.*?)\\x22'
    return [(m.group(1), m.group(2), m.group(3).replace('\\/', '/')) for m in re.finditer(pat, s)]

def drive_walk(fid, path, flt, dest, stats):
    for i, n, t in drive_ls(fid):
        p = f"{path}/{n}"
        if t.endswith("folder"):
            drive_walk(i, p, flt, dest, stats)
        elif re.search(flt, p):
            b = get(f"https://drive.usercontent.google.com/download?id={i}&export=download&confirm=t")
            if is_html(b):
                stats["fail"] += 1; print("  refused:", p); continue
            fp = os.path.join(dest, p.lstrip("/")); os.makedirs(os.path.dirname(fp), exist_ok=True)
            open(fp, "wb").write(b); stats["ok"] += 1; print("  ok:", p, len(b))

def quaternius():
    print("Quaternius Ultimate Monsters")
    stats = {"ok": 0, "fail": 0}
    try:
        drive_walk("18m4KpzpEzhC9wl7jzr6dUc0N8Jozr79C", "", r"(/glTF/|^/License\.txt|^/Preview\.jpg)",
                   "assets/quaternius_ultimate_monsters", stats)
    except Exception as e:
        print("  error:", e)
    print("  ->", stats); return stats["ok"]

def kenney():
    print("Kenney Furniture Kit")
    try:
        page = get("https://kenney.nl/assets/furniture-kit").decode("utf-8", "ignore")
        did = re.search(r"data-download-id='([0-9a-f]+)'", page).group(1)
        url = json.loads(get("https://kenney.nl/download-link/" + did)).get("url")
        z = zipfile.ZipFile(io.BytesIO(get(url)))
        n = 0
        for name in z.namelist():
            if re.search(r"(Models/GLB format/.*\.glb|License\.txt|Preview\.png)$", name):
                fp = os.path.join("assets/kenney_furniture_kit", os.path.basename(name))
                os.makedirs(os.path.dirname(fp), exist_ok=True); open(fp, "wb").write(z.read(name)); n += 1
        print("  ->", n, "files"); return n
    except Exception as e:
        print("  error:", e); return 0

total = quaternius() + kenney()
sys.exit(0 if total > 0 else 1)
