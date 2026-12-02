# URL Shortener API

A URL shortening service built with Flask and SQLite.

## Run
```bash
pip install -r requirements.txt
python app.py                       # http://localhost:5000
python -m unittest discover tests
```

## API
```bash
# create (random or custom code)
curl -X POST localhost:5000/api/shorten -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/very/long/path","code":"demo"}'

curl -i localhost:5000/demo          # 302 redirect, counts the click
curl localhost:5000/api/stats/demo   # {"clicks": 1, ...}
```

## Highlights
- Only `http`/`https` URLs accepted (blocks `javascript:` links)
- Cryptographically random codes via `secrets`, collision-checked
- Custom codes with validation, reserved words and 409 on conflict
- Parameterised SQL everywhere (no injection), app factory pattern for tests
- Next steps: rate limiting, expiry dates, Docker, PostgreSQL
