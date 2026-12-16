import argparse
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import publish


class PageMetadataTests(unittest.TestCase):
    def test_extracts_social_metadata_and_resolves_links(self):
        source = "https://games.example/play"
        page = """<!doctype html><html lang="en">
          <head>
            <title>Fallback title</title>
            <meta property="og:title" content="Game &amp; Hub">
            <meta property="og:description" content="A short game description.">
            <meta property="og:site_name" content="Game Hub">
            <meta name="author" content="Studio">
            <meta name="keywords" content="arcade, puzzle; co-op">
            <link rel="canonical" href="/games/one">
            <link rel="icon" href="/favicon.ico">
          </head>
        </html>"""

        result = publish.parse_page_metadata(source, page)

        self.assertEqual(result["title"], "Game & Hub")
        self.assertEqual(result["description"], "A short game description.")
        self.assertEqual(result["siteName"], "Game Hub")
        self.assertEqual(result["author"], "Studio")
        self.assertEqual(result["language"], "en")
        self.assertEqual(result["keywords"], ["arcade", "puzzle", "co-op"])
        self.assertEqual(result["canonicalUrl"], "https://games.example/games/one")
        self.assertEqual(result["iconUrl"], "https://games.example/favicon.ico")

    def test_falls_back_to_title_and_first_heading(self):
        self.assertEqual(
            publish.parse_page_metadata("https://example.test/", "<title>Page title</title>")["title"],
            "Page title",
        )
        self.assertEqual(
            publish.parse_page_metadata("https://example.test/", "<h1>Heading</h1><h1>Ignored</h1>")["title"],
            "Heading",
        )

    def test_rejects_private_and_credentialed_targets(self):
        for url in (
            "http://127.0.0.1/",
            "http://10.0.0.2/",
            "http://example.com:443/",
            "https://example.com:80/",
            "https://user:pass@example.com/",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                publish.validate_public_target(url)

    def test_enrichment_replaces_generated_but_preserves_curated_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "list.txt").write_text(
                "https://one.example/?id=1\nhttps://two.example/?id=2\n", encoding="utf-8"
            )
            (root / "metadata.json").write_text(json.dumps({
                "schemaVersion": 1,
                "entries": [
                    {"id": "site-1", "url": "https://one.example/?id=1", "title": "Site 1", "tags": ["imported"]},
                    {"id": "site-2", "url": "https://two.example/?id=2", "title": "Curated", "description": "Manual copy"},
                ],
            }), encoding="utf-8")
            fetched = {
                "https://one.example/?id=1": ("https://one.example/?id=1", {
                    "title": "One game", "description": "Fetched copy", "keywords": ["arcade"],
                    "siteName": "One",
                }),
                "https://two.example/?id=2": ("https://two.example/?id=2", {
                    "title": "New title", "description": "New copy",
                }),
            }
            args = argparse.Namespace(data_dir=directory, start=0, limit=2, delay=0, timeout=8, overwrite=False)

            with patch.object(publish, "fetch_page_metadata", side_effect=lambda url, timeout: fetched[url]), \
                 patch.object(publish.time, "sleep"):
                publish.enrich(args)

            entries = json.loads((root / "metadata.json").read_text(encoding="utf-8"))["entries"]
            self.assertEqual(entries[0]["title"], "One game")
            self.assertEqual(entries[0]["description"], "Fetched copy")
            self.assertEqual(entries[0]["tags"], ["imported", "arcade"])
            self.assertEqual(entries[0]["siteName"], "One")
            self.assertIn("metadataFetchedAt", entries[0])
            self.assertEqual(entries[1]["title"], "Curated")
            self.assertEqual(entries[1]["description"], "Manual copy")


if __name__ == "__main__":
    unittest.main()
