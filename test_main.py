#!/usr/bin/env python3
"""Tests for the standard-library news-image generator."""

from __future__ import annotations

import ast
import hashlib
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import main


class NewsImageTests(unittest.TestCase):
    def test_png_dimensions_size_and_determinism(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first.png"
            second = Path(tmp) / "second.png"
            main.render_entry(str(first))
            main.render_entry(str(second))

            first_bytes = first.read_bytes()
            second_bytes = second.read_bytes()

        self.assertEqual(first_bytes[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", first_bytes[16:24])
        self.assertEqual((width, height), (1024, 1024))
        self.assertLessEqual(len(first_bytes), 1024 * 1024)
        self.assertEqual(hashlib.sha256(first_bytes).hexdigest(), hashlib.sha256(second_bytes).hexdigest())
        self.assertEqual(first_bytes, second_bytes)

    def test_default_output_path(self) -> None:
        self.assertEqual(main.DEFAULT_OUTPUT, "/output/entry.png")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "entry.png"
            with patch.object(main, "DEFAULT_OUTPUT", str(target)):
                main.main()
            self.assertTrue(target.exists())
            self.assertLessEqual(target.stat().st_size, 1024 * 1024)

    def test_only_standard_library_imports(self) -> None:
        tree = ast.parse(Path(main.__file__).read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertLessEqual(imported, {"__future__", "math", "os", "struct", "zlib"})


if __name__ == "__main__":
    unittest.main()
