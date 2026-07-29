#!/usr/bin/env python3
"""Tests for candidate publication validation."""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import validate_candidate


class ReviewedBinaryTests(unittest.TestCase):
    def create_binary(self, root: Path, content: bytes = b"\x00binary") -> Path:
        path = root / "assets" / "image.docker.tar"
        path.parent.mkdir(parents=True)
        path.write_bytes(content)
        return path

    def test_matching_reviewed_binary_is_approved(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "example-skill"
            path = self.create_binary(root)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            reviewed = {"example-skill/assets/image.docker.tar": digest}

            with patch.dict(validate_candidate.REVIEWED_BINARY_SHA256, reviewed, clear=True):
                self.assertTrue(validate_candidate.reviewed_binary_status(root, path))

    def test_changed_reviewed_binary_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "example-skill"
            path = self.create_binary(root)
            reviewed = {"example-skill/assets/image.docker.tar": "0" * 64}

            with patch.dict(validate_candidate.REVIEWED_BINARY_SHA256, reviewed, clear=True):
                self.assertFalse(validate_candidate.reviewed_binary_status(root, path))

    def test_unreviewed_binary_requires_manual_review(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "example-skill"
            path = self.create_binary(root)

            with patch.dict(validate_candidate.REVIEWED_BINARY_SHA256, {}, clear=True):
                self.assertIsNone(validate_candidate.reviewed_binary_status(root, path))


if __name__ == "__main__":
    unittest.main()
