"""Product pages and the offer banner, driven by JSON files (no product content in the HTML).

products/<slug>.json  one file per bottled product; the same template (templates/product.html) renders every one.
drinks/<id>.json      the long content (benefits, ingredients, FAQs, reviews...) for each café drink in menu.py.
                      Name, price, size and photo stay in menu.py; drink_page() merges the two into the same shape
                      as a product, so café drinks use product.html too.
config/offer.json     the offer banner: text, code, start/end (ISO 8601 with offset) and which products it covers.

Adding a product = adding a JSON file. A broken file fails loudly (ProductError) instead of rendering half a page.
"""
import glob
import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
PRODUCT_DIR = os.path.join(ROOT, "products")
OFFER_FILE = os.path.join(ROOT, "config", "offer.json")
DRINK_DIR = os.path.join(ROOT, "drinks")
IST = timezone(timedelta(hours=5, minutes=30))   # dates without an offset are read as India time
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")  # also stops "../" tricks in the URL

REQUIRED = {"slug": str, "name": str, "pack": str, "tagline": str, "price": int, "image": dict, "benefits": list,
            "ingredients": list, "how_to_serve": list, "faqs": list, "reviews": list}


class ProductError(ValueError):
    pass


def _check(p, path):
    for key, typ in REQUIRED.items():
        if not isinstance(p.get(key), typ):
            raise ProductError(f"{os.path.basename(path)}: '{key}' is missing or not a {typ.__name__}")
    if p["slug"] != os.path.splitext(os.path.basename(path))[0]:
        raise ProductError(f"{os.path.basename(path)}: slug '{p['slug']}' must match the file name")
    if p.get("mrp") is not None and p["mrp"] < p["price"]:
        raise ProductError(f"{p['slug']}: mrp is lower than price")
    for r in p["reviews"]:
        if not 1 <= r.get("stars", 0) <= 5:
            raise ProductError(f"{p['slug']}: review stars must be 1-5")


def _derive(p):
    """Numbers the page shows are computed here, so the JSON can't contradict itself."""
    mrp = p.get("mrp")
    p["discount_pct"] = round((mrp - p["price"]) / mrp * 100) if mrp else 0
    stars = [r["stars"] for r in p["reviews"]]
    p["rating"] = round(sum(stars) / len(stars), 1) if stars else None
    p["rating_count"] = len(stars)
    p["rating_bars"] = [(s, stars.count(s)) for s in range(5, 0, -1)]
    p["reviews"] = sorted(p["reviews"], key=lambda r: r.get("date", ""), reverse=True)
    return p


def load_product(slug):
    """Returns the product dict, or None if there is no such product."""
    if not SLUG.match(slug or ""):
        return None
    path = os.path.join(PRODUCT_DIR, slug + ".json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    _check(p, path)
    return _derive(p)


def all_products():
    return [load_product(os.path.splitext(os.path.basename(f))[0]) for f in sorted(glob.glob(os.path.join(PRODUCT_DIR, "*.json")))]


DRINK_REQUIRED = {"id": str, "benefits": list, "ingredients": list, "how_to_serve": list, "faqs": list, "reviews": list}
DIET = {"veg": "Vegetarian", "vegan": "Vegan", "nonveg": "Non-vegetarian"}


def _drink_file(drink_id):
    """menu ids may contain accents ("menu-café-latte"); the file name is the plain-ASCII version."""
    return os.path.join(DRINK_DIR, unicodedata.normalize("NFKD", drink_id).encode("ascii", "ignore").decode() + ".json")


def drink_page(m, categories):
    """A café drink (an entry of menu.MENU) as a product dict for product.html."""
    path = _drink_file(m["id"])
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    for key, typ in DRINK_REQUIRED.items():
        if not isinstance(d.get(key), typ):
            raise ProductError(f"{os.path.basename(path)}: '{key}' is missing or not a {typ.__name__}")
    if d["id"] != m["id"]:
        raise ProductError(f"{os.path.basename(path)}: id '{d['id']}' does not match menu id '{m['id']}'")
    for r in d["reviews"]:
        if not 1 <= r.get("stars", 0) <= 5:
            raise ProductError(f"{d['id']}: review stars must be 1-5")
    cat = next(c for c in categories if c["id"] == m["cat"])
    chips = [DIET[m["diet"]], "Contains caffeine" if m["caffeine"] else "Caffeine-free", f"{m['size']} serving"]
    if m["diet"] == "vegan":
        chips.append("Dairy-free")
    standard = [{"label": "Category", "value": cat["name"]}, {"label": "Serving", "value": m["size"]},
                {"label": "Diet", "value": DIET[m["diet"]]}]
    p = {**d, "slug": m["id"], "name": m["name"], "pack": f"{cat['name']} · {m['size']}", "tagline": m["desc"],
         "price": m["price"], "mrp": None, "image": {"src": m["img"], "alt": m["name"], "focus": "center"},
         "highlights": chips, "facts": standard + d.get("facts", []), "about": m["details"],
         "badge": "Popular" if "popular" in m["tags"] else ("New" if "new" in m["tags"] else ""),
         "crumb": {"name": cat["name"], "cat": cat["id"]}}
    return _derive(p)


def _parse(ts):
    d = datetime.fromisoformat(ts)
    return d if d.tzinfo else d.replace(tzinfo=IST)


def active_offer(now=None, slug=None):
    """The offer from config/offer.json if it is enabled, `now` is inside [start, end] and it covers `slug`; else None."""
    try:
        with open(OFFER_FILE, encoding="utf-8") as f:
            o = json.load(f)
    except (OSError, ValueError):
        return None   # no banner is better than a broken page
    if not o.get("enabled"):
        return None
    start, end = _parse(o["start"]), _parse(o["end"])
    now = now or datetime.now(IST)
    if not start <= now <= end:
        return None
    covered = o.get("products", ["*"])
    if slug and "*" not in covered and slug not in covered:
        return None
    return {**o, "start_dt": start, "end_dt": end}


def check_all():
    """python catalog.py  ->  validates every product file and the offer config; exits 1 on any problem."""
    problems = []
    for f in sorted(glob.glob(os.path.join(PRODUCT_DIR, "*.json"))):
        try:
            p = load_product(os.path.splitext(os.path.basename(f))[0])
            if p is None:
                problems.append(f"{os.path.basename(f)}: file name is not a valid slug")
            else:
                print(f"ok  {p['slug']}: ₹{p['price']}, {len(p['benefits'])} benefits, {len(p['faqs'])} FAQs, {p['rating_count']} reviews")
        except (ProductError, ValueError) as e:
            problems.append(str(e))
    try:
        with open(OFFER_FILE, encoding="utf-8") as fh:
            o = json.load(fh)
        start, end = _parse(o["start"]), _parse(o["end"])
        if end <= start:
            problems.append("offer.json: end is not after start")
        live = active_offer() is not None
        print(f"ok  offer '{o.get('id')}': {start:%d %b %Y %H:%M} to {end:%d %b %Y %H:%M} (UTC{start:%z}), "
              f"{'LIVE now' if live else 'not live now'}{'' if o.get('enabled') else ', disabled'}")
    except (OSError, ValueError, KeyError) as e:
        problems.append(f"offer.json: {e}")
    import menu   # café drinks: every menu item needs a drinks/<id>.json, and nothing extra may sit there
    expected = {os.path.basename(_drink_file(m["id"])) for m in menu.MENU}
    for f in sorted(set(os.listdir(DRINK_DIR)) - expected):
        problems.append(f"drinks/{f}: no menu item with this id")
    for m in menu.MENU:
        try:
            d = drink_page(m, menu.CATEGORIES)
            print(f"ok  {m['id']}: ₹{d['price']}, {len(d['benefits'])} benefits, {len(d['faqs'])} FAQs, {d['rating_count']} reviews")
        except (OSError, ProductError, ValueError) as e:
            problems.append(f"{m['id']}: {e}")
    for prob in problems:
        print("ERR", prob)
    return not problems


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")   # ₹ on Windows consoles
    sys.exit(0 if check_all() else 1)
