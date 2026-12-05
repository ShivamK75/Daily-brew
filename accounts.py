"""User accounts for the sign-in page.

Anyone can create an account with a name, a valid email address and a password.
Accounts live in their own SQLite file (data/users.db).
Passwords are stored only as salted hashes (werkzeug, which ships with Flask).

Profile: phone, one delivery address and an optional photo. Photos are saved as
data/avatars/<hash of email>.<ext> (git-ignored) and served only to their owner by app.py.
"""
import hashlib
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

USERS_DB = "data/users.db"
MIN_PASSWORD = 8
# Practical email check: something@domain.tld, no spaces. (We can't prove the inbox exists
# without sending a verification email, so this only checks the address is well-formed.)
PROFILE_COLUMNS = ("phone", "addr_line1", "addr_line2", "city", "state", "pincode")
AVATAR_DIR = "data/avatars"
MAX_PHOTO_BYTES = 3 * 1024 * 1024
PHOTO_TYPES = {b"\xff\xd8\xff": "jpg", b"\x89PNG\r\n\x1a\n": "png"}   # checked by file signature, not by name
STATES = ["Andaman and Nicobar Islands", "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chandigarh",
          "Chhattisgarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Goa", "Gujarat", "Haryana",
          "Himachal Pradesh", "Jammu and Kashmir", "Jharkhand", "Karnataka", "Kerala", "Ladakh", "Lakshadweep",
          "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Puducherry",
          "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand",
          "West Bengal"]
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


def _conn():
    os.makedirs(os.path.dirname(USERS_DB), exist_ok=True)
    conn = sqlite3.connect(USERS_DB)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS users (
               email TEXT PRIMARY KEY,
               name TEXT NOT NULL,
               password_hash TEXT NOT NULL,
               created_at TEXT NOT NULL
           )"""
    )
    have = {r["name"] for r in conn.execute("PRAGMA table_info(users)")}
    for col in PROFILE_COLUMNS + ("photo",):          # added after the first release
        if col not in have:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
    return conn


def normalize_email(email):
    return (email or "").strip().lower()


def valid_email(email):
    return bool(EMAIL_RE.match(email)) and len(email) <= 254


def create(name, email, password):
    """Returns (user, error). user is {"name", "email"} on success."""
    name = " ".join((name or "").split())
    email = normalize_email(email)
    if not name:
        return None, "Please tell us your name."
    if len(name) > 60:
        return None, "That name is a bit long. Keep it under 60 characters."
    if not valid_email(email):
        return None, "Please enter a valid email address, like you@gmail.com."
    if len(password or "") < MIN_PASSWORD:
        return None, f"Use at least {MIN_PASSWORD} characters for your password."
    with closing(_conn()) as conn, conn:
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            return None, "There's already an account with this email. Sign in instead."
        conn.execute(
            "INSERT INTO users (email, name, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (email, name, generate_password_hash(password), datetime.now().isoformat(timespec="seconds")),
        )
    return {"name": name, "email": email, "photo": ""}, None


def authenticate(email, password):
    """Returns (user, error)."""
    email = normalize_email(email)
    if not valid_email(email):
        return None, "Please enter a valid email address."
    with closing(_conn()) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    # Same message whether the email is unknown or the password is wrong.
    if not row or not check_password_hash(row["password_hash"], password or ""):
        return None, "That email and password don't match. New here? Create an account."
    return session_user(row), None


# ---------------- profile ----------------

def _clean(value, limit):
    return " ".join((value or "").split())[:limit]


def session_user(row):
    """What the header needs: name, email, and a photo version (for cache-busting) or ''."""
    return {"name": row["name"], "email": row["email"], "photo": row["photo"].split(":")[1] if row["photo"] else ""}


def get(email):
    with closing(_conn()) as conn:
        return conn.execute("SELECT * FROM users WHERE email = ?", (normalize_email(email),)).fetchone()


def update_details(email, name, phone):
    """Returns (row, error)."""
    name = _clean(name, 100)
    if not name:
        return None, "Please tell us your name."
    if len(name) > 60:
        return None, "That name is a bit long. Keep it under 60 characters."
    digits = re.sub(r"[\s-]", "", phone or "")
    if digits.startswith("+91"):
        digits = digits[3:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if digits and not re.fullmatch(r"[6-9]\d{9}", digits):
        return None, "Please enter a 10-digit Indian mobile number, like 98765 43210."
    with closing(_conn()) as conn, conn:
        conn.execute("UPDATE users SET name = ?, phone = ? WHERE email = ?", (name, digits, email))
    return get(email), None


def update_address(email, line1, line2, city, state, pincode):
    """Returns (row, error). Leaving every field empty removes the address."""
    line1, line2, city = _clean(line1, 120), _clean(line2, 120), _clean(city, 60)
    state, pincode = (state or "").strip(), re.sub(r"\s", "", pincode or "")
    if any((line1, line2, city, state, pincode)):
        if not line1:
            return None, "Please add your house or flat number and street."
        if not city:
            return None, "Please add your city."
        if state not in STATES:
            return None, "Please pick your state."
        if not re.fullmatch(r"[1-9]\d{5}", pincode):
            return None, "Please enter a 6-digit PIN code."
    with closing(_conn()) as conn, conn:
        conn.execute("UPDATE users SET addr_line1 = ?, addr_line2 = ?, city = ?, state = ?, pincode = ? WHERE email = ?",
                     (line1, line2, city, state, pincode, email))
    return get(email), None


def change_password(email, current, new, confirm):
    """Returns error or None."""
    row = get(email)
    if not row or not check_password_hash(row["password_hash"], current or ""):
        return "Your current password isn't right."
    if len(new or "") < MIN_PASSWORD:
        return f"Use at least {MIN_PASSWORD} characters for your new password."
    if new != confirm:
        return "The two new passwords don't match."
    if new == current:
        return "That's the same as your current password."
    with closing(_conn()) as conn, conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE email = ?", (generate_password_hash(new), email))
    return None


def _photo_base(email):
    return os.path.join(AVATAR_DIR, hashlib.sha256(email.encode()).hexdigest()[:24])


def photo_path(row):
    """(path, mimetype) of the user's photo, or None."""
    if not row or not row["photo"]:
        return None
    ext = row["photo"].split(":")[0]
    path = _photo_base(row["email"]) + "." + ext
    return (path, "image/jpeg" if ext == "jpg" else "image/png") if os.path.exists(path) else None


def set_photo(email, data):
    """Saves a JPEG or PNG (the page sends a 400x400 JPEG). Returns (row, error)."""
    if not data:
        return None, "Please choose a photo."
    if len(data) > MAX_PHOTO_BYTES:
        return None, "That photo is too large. Please use one under 3 MB."
    ext = next((e for sig, e in PHOTO_TYPES.items() if data.startswith(sig)), None)
    if not ext:
        return None, "Please use a JPG or PNG photo."
    os.makedirs(AVATAR_DIR, exist_ok=True)
    remove_photo(email)
    with open(_photo_base(email) + "." + ext, "wb") as f:
        f.write(data)
    version = datetime.now().strftime("%Y%m%d%H%M%S%f")
    with closing(_conn()) as conn, conn:
        conn.execute("UPDATE users SET photo = ? WHERE email = ?", (f"{ext}:{version}", email))
    return get(email), None


def remove_photo(email):
    for ext in PHOTO_TYPES.values():
        try:
            os.remove(_photo_base(email) + "." + ext)
        except FileNotFoundError:
            pass
    with closing(_conn()) as conn, conn:
        conn.execute("UPDATE users SET photo = '' WHERE email = ?", (email,))
    return get(email)
