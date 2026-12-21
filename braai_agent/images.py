"""Finds free, commercial-use braai photos. Falls back to generated fire artwork."""
import io
import json
import math
import os
import random
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter

UA = {"User-Agent": "best-braai-social-agent/1.0"}
TIMEOUT = 30


# Only real charcoal/briquette braai scenes: meat on the coals, braai stands, people braaing,
# braai parties, preparing meat. Every photo/clip's description must match.
BRAAI_WORDS = ("barbecue", "barbeque", "bbq", "braai", "grill", "charcoal", "coals", "embers", "skewer",
               "kebab", "sosatie", "boerewors", "sausage", "steak", "meat", "chops", "ribs")
# One of these must be among the main tags: the braai or its coals is the subject, not just "fire".
FIRE_WORDS = ("barbecue", "barbeque", "bbq", "braai", "grill", "charcoal", "coal", "ember")
BLOCKED_WORDS = (
    # not a charcoal braai
    "gas", "propane", "electric", "stove", "kitchen", "oven", "pan", "frying", "fried", "wok", "skillet",
    "pot", "soup", "broth", "stew", "hotpot", "noodle", "ramen", "sushi", "korean", "japanese", "chinese",
    "hibachi", "teppanyaki", "raclette", "fondue", "pizza", "microwave", "toaster", "indoor", "table grill",
    "restaurant kitchen", "contact grill", "panini", "griddle", "waffle", "pancake", "dumpling", "tofu",
    "cake", "cookie", "coffee", "tea", "cocktail", "wine", "raw fish", "cutting board only",
    # not a real scene
    "toy", "figure", "figurine", "sculpture", "doll", "frog", "lego", "statue", "illustration", "vector",
    "cartoon", "drawing", "clipart", "clip art", "3d", "render", "icon", "logo", "pattern", "texture",
    "isolated", "white background", "transparent", "cutout", "mockup",
    # takeaway food, not a braai
    "takeaway", "take-away", "tray", "paper", "fast food", "fastfood", "burger king", "drive",
    # cars ("grille" is not a grill)
    "grille", "car", "cars", "auto", "automobile", "vehicle", "mercedes", "truck", "jeep", "motorcycle",
    "bumper", "headlight",
    # fantasy / art / disasters, not a braai
    "fantasy", "dress", "bride", "wedding", "manipulation", "composing", "composite", "surreal", "magic",
    "dragon", "phoenix", "witch", "angel", "demon", "model", "fashion", "digital", "artwork", "painting",
    "wildfire", "forest fire", "house fire", "disaster", "explosion", "war", "apocalypse", "hell",
    # animals / unrelated
    "dog", "cat", "pet", "zoo", "bird", "horse", "insect",
)


def _words(text):
    return {w.strip(" .,;:!?()").lower() for w in text.replace(",", " ").split()}


def is_braai(text, people=False):
    """True when a photo/clip description looks like a real charcoal braai scene.

    The braai must be the main subject: for tag lists (most relevant first) one of the
    first 5 tags has to be about the braai/grill/fire.
    """
    t = " " + text.lower() + " "
    words = _words(text)
    for bad in BLOCKED_WORDS:
        if (" " in bad and bad in t) or bad in words:
            return False
    main = text.lower()
    if "," in text:
        main = ", ".join(x.strip() for x in text.lower().split(",")[:5])
    main_words = _words(main)
    if not any(w.startswith(f) for w in main_words for f in FIRE_WORDS):
        return False
    if people:
        return True
    return any(w.startswith(b) for w in words for b in BRAAI_WORDS)


def _pexels(query, key, category=None):
    r = requests.get("https://api.pexels.com/v1/search", timeout=TIMEOUT,
                     headers={"Authorization": key, **UA},
                     params={"query": query, "per_page": 40, "orientation": "portrait"})
    r.raise_for_status()
    return [{"id": f"pexels-{p['id']}", "url": p["src"]["large2x"], "text": p.get("alt") or "",
             "credit": f"Photo by {p['photographer']} on Pexels"} for p in r.json().get("photos", [])]


def _pixabay(query, key, category=None):
    params = {"key": key, "q": query, "image_type": "photo", "per_page": 200,
              "safesearch": "true", "min_width": 1080}
    if category:
        params["category"] = category
    r = requests.get("https://pixabay.com/api/", timeout=TIMEOUT, headers=UA, params=params)
    r.raise_for_status()
    return [{"id": f"pixabay-{h['id']}", "url": h["largeImageURL"], "text": h.get("tags", ""),
             "credit": f"Image by {h['user']} on Pixabay"} for h in r.json().get("hits", [])]


def _openverse(query, _key=None, category=None):
    r = requests.get("https://api.openverse.org/v1/images/", timeout=TIMEOUT, headers=UA,
                     params={"q": query, "license_type": "commercial", "page_size": 40,
                             "mature": "false", "size": "large"})
    r.raise_for_status()
    return [{"id": f"openverse-{x['id']}", "url": x["url"],
             "text": " ".join([x.get("title") or ""] + [t.get("name", "") for t in x.get("tags") or []]),
             "credit": f"\"{x.get('title') or 'Photo'}\" by {x.get('creator') or 'unknown'} "
                       f"({(x.get('license') or '').upper()} {x.get('license_version') or ''})".strip()}
            for x in r.json().get("results", [])]


def _sources():
    out = []
    if os.getenv("PEXELS_API_KEY"):
        out.append(("pexels", _pexels, os.environ["PEXELS_API_KEY"]))
    if os.getenv("PIXABAY_API_KEY"):
        out.append(("pixabay", _pixabay, os.environ["PIXABAY_API_KEY"]))
    out.append(("openverse", _openverse, None))
    return out


def _download(url):
    r = requests.get(url, timeout=60, headers=UA)
    r.raise_for_status()
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    if min(img.size) < 700:
        raise ValueError("image too small")
    return img


def _load_used(history_path):
    return set(json.loads(history_path.read_text())) if history_path.exists() else set()


def fetch_images(queries, count, history_path: Path, seed: int):
    """Returns `count` (PIL.Image, credit) pairs, never reusing a photo from history."""
    used = _load_used(history_path)
    rng = random.Random(seed)
    results = []
    for name, fn, key in _sources():
        for q in queries:
            if len(results) >= count:
                break
            # "people:" searches must show people at a braai, not just food.
            people = q.startswith("people:")
            q = q.removeprefix("people:")
            try:
                found = fn(q, key, "people" if people else None)
            except Exception as e:  # noqa: BLE001 - any source failure just moves on
                print(f"  [{name}] search '{q}' failed: {e}")
                continue
            candidates = [c for c in found if c["id"] not in used and is_braai(c["text"], people)]
            print(f"  [{name}] '{q}': {len(candidates)}/{len(found)} pass the braai check")
            rng.shuffle(candidates)
            for c in candidates[:6]:
                try:
                    results.append((_download(c["url"]), c["credit"]))
                    used.add(c["id"])
                    print(f"  [{name}] {q!r} -> {c['id']} ({c['text'][:80]})")
                    break
                except Exception as e:  # noqa: BLE001
                    print(f"  [{name}] download failed: {e}")
        if len(results) >= count:
            break

    while len(results) < count:
        print("  no photo found, generating fire artwork instead")
        results.append((generate_fire_art(seed + len(results)), ""))

    history_path.write_text(json.dumps(sorted(used)))
    return results


VIDEO_QUERIES = ["barbecue", "grilling meat", "bbq grill", "barbecue party", "grilling sausages",
                 "charcoal grill", "barbecue fire", "grilling steak", "barbecue friends", "grill skewers",
                 "barbecue meat", "grill coals"]


def _pixabay_videos(query, key):
    r = requests.get("https://pixabay.com/api/videos/", timeout=TIMEOUT, headers=UA,
                     params={"key": key, "q": query, "per_page": 100, "safesearch": "true"})
    r.raise_for_status()
    out = []
    for h in r.json().get("hits", []):
        vids = h.get("videos", {})
        pick = None
        for size in ("large", "medium"):
            v = vids.get(size) or {}
            if v.get("url") and v.get("height", 0) >= 1080 and v.get("size", 0) < 80_000_000:
                pick = v
                break
        if not pick or h.get("duration", 0) < 5:
            continue
        out.append({"id": f"pixabay-video-{h['id']}", "url": pick["url"], "text": h.get("tags", ""),
                    "duration": h["duration"], "credit": f"Video by {h['user']} on Pixabay"})
    return out


def fetch_clips(count, history_path: Path, seed: int, out_dir: Path):
    """Downloads up to `count` short braai video clips. Returns [(path, credit)]."""
    key = os.getenv("PIXABAY_API_KEY")
    if not key:
        return []
    used = _load_used(history_path)
    rng = random.Random(seed)
    queries = list(VIDEO_QUERIES)
    rng.shuffle(queries)
    clips = []
    for q in queries:
        if len(clips) >= count:
            break
        try:
            found = _pixabay_videos(q, key)
        except Exception as e:  # noqa: BLE001
            print(f"  [pixabay video] search '{q}' failed: {e}")
            continue
        candidates = [c for c in found if c["id"] not in used and is_braai(c["text"])]
        print(f"  [pixabay video] '{q}': {len(candidates)}/{len(found)} pass the braai check")
        rng.shuffle(candidates)
        for c in candidates[:3]:
            try:
                path = out_dir / f"clip_{len(clips) + 1}.mp4"
                r = requests.get(c["url"], timeout=120, headers=UA)
                r.raise_for_status()
                path.write_bytes(r.content)
                clips.append((path, c["credit"]))
                used.add(c["id"])
                print(f"  [pixabay video] {q!r} -> {c['id']} ({c['text'][:80]})")
                break
            except Exception as e:  # noqa: BLE001
                print(f"  [pixabay video] download failed: {e}")
    history_path.write_text(json.dumps(sorted(used)))
    return clips


def generate_fire_art(seed: int, size=(1080, 1920)) -> Image.Image:
    """Procedural glowing coals & flames, used when no photo can be fetched."""
    rng = random.Random(seed)
    w, h = size
    img = Image.new("RGB", size, (12, 8, 6))
    glow = Image.new("RGB", size, (0, 0, 0))
    g = ImageDraw.Draw(glow)
    # Warm glow from the bottom
    for i in range(60):
        r = int(h * 0.9 * (1 - i / 60))
        c = (int(200 * i / 60) + 30, int(70 * i / 60), int(10 * i / 60))
        g.ellipse([w / 2 - r * 1.2, h - r * 0.6, w / 2 + r * 1.2, h + r * 0.6], fill=c)
    glow = glow.filter(ImageFilter.GaussianBlur(60))
    img = Image.blend(img, glow, 0.9)
    d = ImageDraw.Draw(img)
    # Coals
    for _ in range(140):
        x, y = rng.uniform(0, w), rng.uniform(h * 0.78, h)
        r = rng.uniform(25, 70)
        heat = rng.random()
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6],
                  fill=(int(60 + 195 * heat), int(20 + 110 * heat ** 2), int(10 * heat)))
    # Flames
    flames = Image.new("RGBA", size, (0, 0, 0, 0))
    f = ImageDraw.Draw(flames)
    for _ in range(26):
        x0 = rng.uniform(w * 0.05, w * 0.95)
        height = rng.uniform(h * 0.15, h * 0.45)
        width = rng.uniform(50, 130)
        pts = []
        for t in range(0, 41):
            tt = t / 40
            yy = h * 0.85 - height * tt
            ww = width * math.sin(math.pi * (1 - tt) ** 0.7) * (1 - tt * 0.3)
            pts.append((x0 + ww + 25 * math.sin(tt * 6 + x0), yy))
        for t in range(40, -1, -1):
            tt = t / 40
            yy = h * 0.85 - height * tt
            ww = width * math.sin(math.pi * (1 - tt) ** 0.7) * (1 - tt * 0.3)
            pts.append((x0 - ww + 25 * math.sin(tt * 6 + x0), yy))
        col = rng.choice([(255, 120, 20, 110), (255, 170, 40, 100), (255, 80, 10, 120)])
        f.polygon(pts, fill=col)
    flames = flames.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img.convert("RGBA"), flames)
    d = ImageDraw.Draw(img)
    # Sparks
    for _ in range(220):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.8)
        r = rng.uniform(1, 4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, rng.randint(150, 230), 80, rng.randint(80, 230)))
    return img.convert("RGB")
