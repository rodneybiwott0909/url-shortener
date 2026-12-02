import secrets
import sqlite3
import string
from urllib.parse import urlparse

from flask import Flask, g, jsonify, redirect, request

ALPHABET = string.ascii_letters + string.digits
RESERVED = {"api", "health"}


def create_app(db_path: str = "shortener.db") -> Flask:
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path

    def db() -> sqlite3.Connection:
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS links (
                 code TEXT PRIMARY KEY,
                 url TEXT NOT NULL,
                 clicks INTEGER NOT NULL DEFAULT 0,
                 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"""
        )

    def valid_url(url: str) -> bool:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)

    def new_code() -> str:
        while True:
            code = "".join(secrets.choice(ALPHABET) for _ in range(6))
            if not db().execute("SELECT 1 FROM links WHERE code = ?", (code,)).fetchone():
                return code

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.post("/api/shorten")
    def shorten():
        data = request.get_json(silent=True) or {}
        url = str(data.get("url", "")).strip()
        if not valid_url(url):
            return jsonify(error="A valid http(s) url is required"), 400
        code = data.get("code")
        if code is not None:
            if not (3 <= len(code) <= 20 and code.isalnum()) or code.lower() in RESERVED:
                return jsonify(error="code must be 3-20 alphanumeric characters"), 400
            if db().execute("SELECT 1 FROM links WHERE code = ?", (code,)).fetchone():
                return jsonify(error="code already taken"), 409
        else:
            code = new_code()
        db().execute("INSERT INTO links (code, url) VALUES (?, ?)", (code, url))
        db().commit()
        return jsonify(code=code, short_url=request.host_url + code, url=url), 201

    @app.get("/api/stats/<code>")
    def stats(code):
        row = db().execute("SELECT * FROM links WHERE code = ?", (code,)).fetchone()
        if row is None:
            return jsonify(error="not found"), 404
        return jsonify(dict(row))

    @app.get("/<code>")
    def follow(code):
        row = db().execute("SELECT url FROM links WHERE code = ?", (code,)).fetchone()
        if row is None:
            return jsonify(error="not found"), 404
        db().execute("UPDATE links SET clicks = clicks + 1 WHERE code = ?", (code,))
        db().commit()
        return redirect(row["url"], code=302)

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
