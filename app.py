"""Daily Brew portal: Brew Buddy (Part B) + product page template with an offer banner (Part A).

    python app.py        ->  http://localhost:5000
"""
import json
import os
from datetime import datetime, timedelta

from dotenv import load_dotenv
from flask import (Flask, abort, flash, get_flashed_messages, jsonify, redirect, render_template, request,
                   send_file, session, url_for)

import accounts
import catalog
import orders
import menu as cafe_menu
from brewbuddy import report

load_dotenv(override=True)  # .env wins, so edits apply on the next (re)start

app = Flask(__name__)
# Sessions need a secret. Set FLASK_SECRET_KEY in .env to keep people signed in across restarts.
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)
app.permanent_session_lifetime = timedelta(days=14)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"   # forms only accept posts from this site
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024   # profile photo uploads

# Sign-in: anyone can create an account (accounts.py). The site is open for browsing (home, menu, shop,
# products, results, Brew Buddy, cart). Only checkout, orders and the profile need a signed-in session.

@app.context_processor
def chat_questions():
    """Suggested questions in the chat widget: the eval questions, one per line."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval", "questions.txt")
    try:
        with open(path, encoding="utf-8") as f:
            return {"chat_questions": [line.strip() for line in f if line.strip()]}
    except OSError:
        return {"chat_questions": []}


@app.route("/")
def home():
    summary, _ = report.build()
    return render_template("home.html", summary=summary)


def _offer_for(slug=None):
    """The live offer banner (config/offer.json). ?preview=YYYY-MM-DD shows the page as it would look that day."""
    preview, now = request.args.get("preview", ""), None
    if preview:
        try:
            now = datetime.fromisoformat(preview).replace(hour=12, tzinfo=catalog.IST)
        except ValueError:
            preview = ""
    return catalog.active_offer(now=now, slug=slug), preview


@app.route("/shop")
def shop():
    if request.args.get("item"):                       # old /menu?item=<id> links
        return redirect(url_for("product", slug=request.args["item"]))
    offer, preview = _offer_for()
    products = catalog.all_products()
    ratings = {p["slug"]: (p["rating"], p["rating_count"]) for p in products}
    for m in cafe_menu.MENU:
        d = catalog.drink_page(m, cafe_menu.CATEGORIES)
        ratings[m["id"]] = (d["rating"], d["rating_count"])
    return render_template("shop.html", products=products, offer=offer, preview=preview, ratings=ratings,
                           categories=cafe_menu.CATEGORIES, items=cafe_menu.MENU)


@app.route("/product/<slug>")
def product(slug):
    """Bottled products (products/<slug>.json) and café drinks (menu.py ids) share this URL and page layout."""
    drink = next((m for m in cafe_menu.MENU if m["id"] == slug), None)
    if drink:
        p = catalog.drink_page(drink, cafe_menu.CATEGORIES)
        offer, preview = _offer_for()
        others = [{"slug": m["id"], "name": m["name"], "pack": m["size"], "price": m["price"], "image": {"src": m["img"]}}
                  for m in cafe_menu.MENU if m["cat"] == drink["cat"] and m["id"] != slug][:4]
        return render_template("product.html", p=p, offer=offer, preview=preview, others=others)
    p = catalog.load_product(slug)
    if p is None:
        abort(404)
    offer, preview = _offer_for(slug)
    others = [o for o in catalog.all_products() if o["slug"] != slug]
    return render_template("product.html", p=p, offer=offer, preview=preview, others=others)


@app.route("/menu")
def menu():
    """The café menu is part of /shop now; old links (and ?q= / ?item=) still work."""
    return redirect(url_for("shop", **request.args))


@app.route("/contact")
def contact():
    return render_template("contact.html")


# ---------------- Sign-in ----------------

LOGIN_REQUIRED = {"checkout", "order", "api_quote", "profile", "profile_photo", "avatar"}


@app.before_request
def require_login():
    if request.endpoint not in LOGIN_REQUIRED or session.get("user"):
        return None
    if request.path.startswith("/api/") or request.endpoint == "profile_photo":
        return jsonify(error="Please sign in first."), 401
    nxt = request.full_path.rstrip("?") if request.method == "GET" else None
    return redirect(url_for("login", next=nxt) if nxt else url_for("login"))


def _safe_next(target):
    """Only allow redirects to paths on this site (no //evil.com or absolute URLs)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("home")


def _start_session(user, remember, greet):
    session.clear()
    session.permanent = remember
    session["user"] = user
    session["greet"] = greet          # shown once by base.html, then dropped


def _auth_page(mode, error=None, form=None):
    next_path = request.form.get("next") if request.method == "POST" else request.args.get("next")
    return render_template("login.html", mode=mode, error=error, form=form or {}, next=next_path or "")


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user") and request.method == "GET":
        return redirect(_safe_next(request.args.get("next")))
    if request.method == "POST":
        user, error = accounts.authenticate(request.form.get("email"), request.form.get("password"))
        if user:
            _start_session(user, bool(request.form.get("remember")), "back")
            return redirect(_safe_next(request.form.get("next")))
        return _auth_page("login", error, {"email": accounts.normalize_email(request.form.get("email"))})
    return _auth_page("signup" if request.args.get("mode") == "signup" else "login")


@app.route("/signup", methods=["POST"])
def signup():
    user, error = accounts.create(request.form.get("name"), request.form.get("email"), request.form.get("password"))
    if user:
        _start_session(user, True, "new")
        return redirect(_safe_next(request.form.get("next")))
    return _auth_page("signup", error, {"name": request.form.get("name", ""), "email": accounts.normalize_email(request.form.get("email"))})


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))


# ---------------- Profile ----------------

def _me():
    row = accounts.get(session["user"]["email"])
    if row is None:                      # account was deleted while signed in
        session.clear()
        abort(redirect(url_for("login")))
    return row


def _refresh_session(row):
    session["user"] = accounts.session_user(row)


@app.route("/profile", methods=["GET", "POST"])
def profile():
    me = _me()
    errors, form = {}, {}
    if request.method == "POST":
        section, f = request.form.get("section"), request.form
        if section == "details":
            row, err = accounts.update_details(me["email"], f.get("name"), f.get("phone"))
        elif section == "address":
            row, err = accounts.update_address(me["email"], f.get("addr_line1"), f.get("addr_line2"),
                                               f.get("city"), f.get("state"), f.get("pincode"))
        elif section == "password":
            err = accounts.change_password(me["email"], f.get("current"), f.get("new"), f.get("confirm"))
            row = me
        elif section == "remove_photo":
            row, err = accounts.remove_photo(me["email"]), None
        else:
            abort(400)
        if not err:
            _refresh_session(row)
            flash({"details": "Your details are saved.", "address": "Your address is saved.",
                   "password": "Your password is changed.", "remove_photo": "Your photo is removed."}[section])
            return redirect(url_for("profile") + ("#" + section if section != "remove_photo" else ""))
        errors[section] = err
        form = {k: v for k, v in f.items() if k not in ("current", "new", "confirm")}
    return render_template("profile.html", me=me, errors=errors, form=form, states=accounts.STATES,
                           since=datetime.fromisoformat(me["created_at"]).strftime("%B %Y"),
                           notice=(get_flashed_messages() or [None])[0])


@app.route("/profile/photo", methods=["POST"])
def profile_photo():
    upload = request.files.get("photo")
    row, err = accounts.set_photo(session["user"]["email"], upload.read() if upload else b"")
    if err:
        return jsonify(error=err), 400
    _refresh_session(row)
    return jsonify(url=url_for("avatar", v=session["user"]["photo"]))


@app.route("/avatar")
def avatar():
    """The signed-in user's own photo (never anyone else's)."""
    found = accounts.photo_path(accounts.get(session["user"]["email"]))
    if not found:
        abort(404)
    resp = send_file(os.path.abspath(found[0]), mimetype=found[1], max_age=0)
    resp.headers["Cache-Control"] = "private, max-age=31536000"   # the URL changes (?v=) whenever the photo does
    return resp


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="That photo is too large. Please use one under 3 MB."), 413


# ---------------- Part B: Brew Buddy ----------------

@app.route("/chat")
def chat():
    # The chat now lives in the floating widget (bottom-right) on every page.
    return redirect(url_for("home", chat="open"))


@app.route("/api/ask", methods=["POST"])
def ask():
    data = request.get_json(force=True)
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify(error="Please type a question."), 400
    try:
        if data.get("version") == "baseline":
            import run_eval  # baseline + cost bookkeeping live there
            result = run_eval.baseline_answer(question)
        else:
            from brewbuddy import assistant
            result = assistant.answer(question)
    except Exception as e:  # e.g. missing API key, provider error
        return jsonify(error=str(e)), 500
    return jsonify(result)


# ---------------- Checkout (sign-in needed) ----------------

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    """GET: the page (the cart itself is read from localStorage by static/checkout.js and priced via /api/quote).
    POST action=address saves the delivery address; action=place places the order."""
    me = _me()
    error, form = None, {}
    if request.method == "POST":
        action, f = request.form.get("action"), request.form
        if action == "address":
            row, error = (None, "Please add a mobile number so the courier can reach you.") if not (f.get("phone") or "").strip() \
                else accounts.update_details(me["email"], me["name"], f.get("phone"))
            if not error:
                row, error = accounts.update_address(me["email"], f.get("addr_line1"), f.get("addr_line2"),
                                                     f.get("city"), f.get("state"), f.get("pincode"))
            if not error:
                if not row["addr_line1"]:
                    error = "Please fill in your delivery address."
                else:
                    _refresh_session(row)
                    return redirect(url_for("checkout"))
            form = dict(f)
        elif action == "place":
            try:
                items = json.loads(f.get("items") or "[]")
            except ValueError:
                items = []
            oid, error = orders.place(me["email"], items, f.get("code"), me)
            if oid:
                return redirect(url_for("order", order_id=oid, placed=1))
        else:
            abort(400)
    return render_template("checkout.html", me=me, error=error, form=form, states=accounts.STATES,
                           offer=catalog.active_offer(), first_order=orders.order_count(me["email"]) == 0)


@app.route("/api/quote", methods=["POST"])
def api_quote():
    data = request.get_json(force=True, silent=True) or {}
    return jsonify(orders.quote(data.get("items"), session["user"]["email"], data.get("code")))


@app.route("/order/<order_id>")
def order(order_id):
    o = orders.get(order_id, session["user"]["email"])
    if o is None:
        abort(404)
    return render_template("order.html", o=o, placed=bool(request.args.get("placed")))


@app.route("/results")
def results():
    summary, per_q = report.build()
    return render_template("results.html", summary=summary, per_q=per_q)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
