"""Checkout: price a cart on the server and save orders.

The cart lives in the browser (localStorage), so anything it says about prices or names is ignored here:
only the item ids and quantities are used, and every price comes from our own data:
  - café menu items      -> menu.py
  - product pages         -> products/<slug>.json (catalog.py)
  - beans + instant coffee -> kb-017 (they have no product page yet)

Rules match the knowledge base: shipping free above ₹499 else ₹49 (kb-014), cash on delivery +₹30 (kb-014),
first-order code from config/offer.json, once per customer (kb-019), one code per order (kb-020).
Orders are stored in data/users.db next to the accounts. Payment is not connected: orders are cash on delivery.
"""
import json
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime

import catalog
import menu as cafe_menu
from accounts import USERS_DB

FREE_SHIPPING_ABOVE, SHIPPING_FEE, COD_FEE = 499, 49, 30
MAX_QTY = 20
EXTRA = {   # kb-017
    "arabica-beans": {"name": "Arabica Coffee Beans, 250 g", "price": 399, "img": "img/products/arabica-beans.jpg"},
    "instant-coffee": {"name": "Instant Coffee, 100 g jar", "price": 249, "img": "img/products/instant-coffee.jpg"},
}


def price_list():
    items = {m["id"]: {"name": m["name"], "price": m["price"], "img": m["img"]} for m in cafe_menu.MENU}
    for p in catalog.all_products():
        items[p["slug"]] = {"name": f"{p['name'].replace('Daily Brew ', '')}, {p['pack']}", "price": p["price"], "img": p["image"]["src"]}
    items.update(EXTRA)
    return items


def _conn():
    conn = sqlite3.connect(USERS_DB)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS orders (
                        id TEXT PRIMARY KEY,
                        email TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        lines TEXT NOT NULL,          -- JSON: [{id, name, price, qty, total}]
                        subtotal INTEGER NOT NULL,
                        discount INTEGER NOT NULL,
                        code TEXT NOT NULL DEFAULT '',
                        shipping INTEGER NOT NULL,
                        cod_fee INTEGER NOT NULL,
                        total INTEGER NOT NULL,
                        address TEXT NOT NULL         -- JSON snapshot of the address used
                    )""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_orders_email ON orders(email, created_at)")
    return conn


def order_count(email):
    with closing(_conn()) as conn:
        return conn.execute("SELECT COUNT(*) FROM orders WHERE email = ?", (email,)).fetchone()[0]


def quote(raw_items, email, code=""):
    """raw_items: [{"id": ..., "qty": ...}] from the browser. Returns a dict with lines, totals and messages."""
    prices, lines, dropped = price_list(), [], []
    for it in raw_items if isinstance(raw_items, list) else []:
        if not isinstance(it, dict):
            continue
        pid = str(it.get("id", ""))
        try:
            qty = int(it.get("qty", 0))
        except (TypeError, ValueError):
            qty = 0
        if pid not in prices or qty < 1:
            dropped.append(pid)
            continue
        qty = min(qty, MAX_QTY)
        p = prices[pid]
        if any(l["id"] == pid for l in lines):          # same item twice: merge
            l = next(l for l in lines if l["id"] == pid)
            l["qty"] = min(l["qty"] + qty, MAX_QTY); l["total"] = l["qty"] * l["price"]
            continue
        lines.append({"id": pid, "name": p["name"], "price": p["price"], "qty": qty, "total": p["price"] * qty, "img": p["img"]})

    subtotal = sum(l["total"] for l in lines)
    code = (code or "").strip().upper()
    discount, code_msg, code_ok = 0, "", False
    if code:
        offer = catalog.active_offer()
        if not offer or code != (offer.get("code") or "").upper():
            code_msg = "That code isn't valid right now."
        elif subtotal < offer.get("min_order", 0):
            code_msg = f"{code} needs an order of ₹{offer['min_order']} or more."
        elif order_count(email) > 0:
            code_msg = f"{code} is for your first order only."
        else:
            discount = round(subtotal * offer.get("percent_off", 0) / 100)
            code_ok, code_msg = True, f"{code} applied: {offer.get('percent_off')}% off."
    shipping = 0 if not lines or subtotal > FREE_SHIPPING_ABOVE else SHIPPING_FEE
    total = subtotal - discount + shipping + (COD_FEE if lines else 0)
    return {"lines": lines, "dropped": dropped, "subtotal": subtotal, "code": code if code_ok else "", "code_msg": code_msg,
            "code_ok": code_ok, "discount": discount, "shipping": shipping, "cod_fee": COD_FEE if lines else 0, "total": total,
            "free_shipping_above": FREE_SHIPPING_ABOVE}


def place(email, raw_items, code, user_row):
    """Returns (order_id, error). Re-prices everything; the browser's numbers are never trusted."""
    q = quote(raw_items, email, code)
    if not q["lines"]:
        return None, "Your cart is empty."
    if (code or "").strip() and not q["code_ok"]:
        return None, q["code_msg"]
    if not user_row["addr_line1"]:
        return None, "Please add a delivery address first."
    if not user_row["phone"]:
        return None, "Please add a mobile number so the courier can reach you."
    address = {k: user_row[k] for k in ("name", "phone", "addr_line1", "addr_line2", "city", "state", "pincode")}
    oid = "DBW" + datetime.now().strftime("%y%m%d") + secrets.token_hex(2).upper()
    with closing(_conn()) as conn, conn:
        conn.execute("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (oid, email, datetime.now().isoformat(timespec="seconds"), json.dumps(q["lines"]), q["subtotal"],
                      q["discount"], q["code"], q["shipping"], q["cod_fee"], q["total"], json.dumps(address)))
    return oid, None


def get(order_id, email):
    """An order, only if it belongs to this customer."""
    with closing(_conn()) as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = ? AND email = ?", (order_id, email)).fetchone()
    if not row:
        return None
    o = dict(row)
    o["lines"], o["address"] = json.loads(o["lines"]), json.loads(o["address"])
    return o
