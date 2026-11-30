import ast
import io
import unittest
from pathlib import Path
from unittest.mock import patch

from rich.console import Console

import meta
from roguelike.domain.progression import Profile
from roguelike.ui.meta_shop import MetaShop


class MetaShopTests(unittest.TestCase):
    def run_shop(self, profile, answers):
        output = io.StringIO()
        with patch("roguelike.ui.meta_shop.console", Console(file=output, width=100)):
            with patch("builtins.input", side_effect=answers):
                with patch("roguelike.ui.meta_shop.time.sleep"):
                    meta.open_meta_shop(profile)
        return output.getvalue()

    def test_legacy_class_import_and_purchase_flow(self):
        self.assertIs(meta.MetaShop, MetaShop)
        profile = Profile(soul=10)
        output = self.run_shop(profile, ["1", "0"])
        self.assertEqual(profile.soul, 0)
        self.assertEqual(profile.perm_max_hp, 5)
        self.assertIn("成功購買", output)

    def test_unaffordable_purchase_changes_nothing(self):
        profile = Profile()
        before = profile.to_dict()
        self.run_shop(profile, ["1", "0"])
        self.assertEqual(profile.to_dict(), before)

    def test_domain_has_no_ui_storage_or_legacy_imports(self):
        root = Path(__file__).resolve().parents[1] / "roguelike" / "domain"
        forbidden = {"rich", "meta", "main", "jobs", "player"}
        for path in root.glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = []
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                for name in names:
                    self.assertNotIn(name.split(".")[0], forbidden, str(path))
                    self.assertFalse(name.startswith(("roguelike.ui", "roguelike.infrastructure")), str(path))
