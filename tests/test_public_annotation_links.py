"""Check that files linked by the public entry points exist with exact casing."""

from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
GUIDES = ("README.md", "docs/annotation.md")


class PublicGuideLinksTest(unittest.TestCase):
    def test_local_paths_are_tracked(self):
        tracked = {
            path.decode()
            for path in subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).split(b"\0")
            if path
        }
        for guide in GUIDES:
            markdown = (ROOT / guide).read_text(encoding="utf-8")
            for match in re.finditer(r"\[[^\]]+\]\(([^\s)]+)\)", markdown):
                target = urlsplit(match.group(1))
                if target.scheme or target.netloc or not target.path:
                    continue
                path = posixpath.normpath(
                    str(PurePosixPath(guide).parent / unquote(target.path))
                )
                with self.subTest(guide=guide, path=path):
                    self.assertTrue(
                        path in tracked or any(item.startswith(f"{path}/") for item in tracked)
                    )
