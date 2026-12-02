import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app


class ShortenerTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.client = create_app(self.path).test_client()

    def tearDown(self):
        os.remove(self.path)

    def shorten(self, **body):
        return self.client.post("/api/shorten", json=body)

    def test_shorten_and_redirect(self):
        res = self.shorten(url="https://example.com/page")
        self.assertEqual(res.status_code, 201)
        code = res.get_json()["code"]
        follow = self.client.get(f"/{code}")
        self.assertEqual(follow.status_code, 302)
        self.assertEqual(follow.headers["Location"], "https://example.com/page")

    def test_click_counter(self):
        code = self.shorten(url="https://example.com").get_json()["code"]
        self.client.get(f"/{code}")
        self.client.get(f"/{code}")
        self.assertEqual(self.client.get(f"/api/stats/{code}").get_json()["clicks"], 2)

    def test_rejects_bad_urls(self):
        for bad in ["", "not a url", "javascript:alert(1)", "ftp://x.com"]:
            self.assertEqual(self.shorten(url=bad).status_code, 400, bad)

    def test_custom_code_and_conflict(self):
        self.assertEqual(self.shorten(url="https://a.com", code="mylink").status_code, 201)
        self.assertEqual(self.shorten(url="https://b.com", code="mylink").status_code, 409)
        self.assertEqual(self.shorten(url="https://b.com", code="api").status_code, 400)

    def test_unknown_code(self):
        self.assertEqual(self.client.get("/nope123").status_code, 404)


if __name__ == "__main__":
    unittest.main()
