"""Fast checks for the launcher and transcript outputs. No model download needed."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.reader import build
from scripts.render import render

ROOT = Path(__file__).resolve().parents[1]


class LocalTranscribeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_help_and_invalid_paths_skip_setup(self):
        cache = self.folder / "cache"
        for args, status, message in [
            (["--help"], 0, "--speakers"),
            (["--out", "notes", "missing.wav"], 2, "File not found"),
            (
                ["--out", "notes", "--speakers", "0", "a.wav"],
                2,
                "positive speaker count",
            ),
        ]:
            result = subprocess.run(
                [sys.executable, str(ROOT / "run.py"), *args],
                cwd=self.folder,
                env={**os.environ, "LOCAL_TRANSCRIBE_HOME": str(cache)},
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, status)
            self.assertIn(message, result.stdout + result.stderr)
            self.assertFalse(cache.exists())

    def test_labels_and_safe_reader_output(self):
        source = self.folder / "Design review.wav"
        words = [[0, 1, "Hello.", 1], [2, 3, " </script><em>Hi</em>", 1]]
        voices = [[0, 1, 0], [2, 3, 1]]
        names = {source.stem: {"0": "Maya", "1": "Leo"}}
        turns = render(source, self.folder, words, voices, names)
        self.assertEqual([t["speaker"] for t in turns], ["Maya", "Leo"])
        self.assertEqual(
            json.loads(source.with_suffix(".json").read_text("utf8")), turns
        )
        self.assertIn("[00:00:02] Leo", source.with_suffix(".txt").read_text("utf8"))
        build(self.folder, [source])
        page = (self.folder / "Listen.html").read_text("utf8")
        self.assertIn(source.as_uri(), page)
        self.assertNotIn("</script><em>", page)
        self.assertNotIn("/*MEETINGS*/", page)
