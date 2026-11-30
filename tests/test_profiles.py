import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from roguelike.domain.progression import Profile
from roguelike.infrastructure.profiles import ProfileLoadError, ProfileManager, ProfileSaveError


class ProfileStorageTests(unittest.TestCase):
    def test_missing_profile_does_not_create_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "saves"
            manager = ProfileManager(target)
            self.assertEqual(manager.load().to_dict(), Profile().to_dict())
            self.assertFalse(target.exists())

    def test_round_trip_and_previous_version_backup(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = ProfileManager(Path(directory) / "saves", "test")
            profile = Profile(soul=12)
            manager.save(profile)
            self.assertEqual(manager.load().soul, 12)
            profile.soul = 20
            manager.save(profile)
            self.assertEqual(manager.load().soul, 20)
            backup = manager.file_path.with_suffix(".json.bak")
            self.assertEqual(json.loads(backup.read_text(encoding="utf-8"))["soul"], 12)
            self.assertEqual(len(list(manager.save_dir.iterdir())), 2)

    def test_failed_replace_preserves_original_and_cleans_temporary_file(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = ProfileManager(directory)
            manager.save(Profile(soul=12))
            with patch.object(Path, "replace", side_effect=OSError("test failure")):
                with self.assertLogs("roguelike.infrastructure.profiles", level="ERROR"):
                    with self.assertRaises(ProfileSaveError):
                        manager.save(Profile(soul=99))
            self.assertEqual(manager.load().soul, 12)
            self.assertEqual(len(list(manager.save_dir.iterdir())), 2)

    def test_corrupt_file_raises_instead_of_starting_with_empty_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = ProfileManager(directory)
            manager.file_path.write_text("{broken", encoding="utf-8")
            with self.assertLogs("roguelike.infrastructure.profiles", level="ERROR"):
                with self.assertRaises(ProfileLoadError):
                    manager.load()
            self.assertEqual(manager.file_path.read_text(encoding="utf-8"), "{broken")

    def test_slot_cannot_escape_save_directory(self):
        for slot in ("../other", "", "a/b", "a\\b", "a" * 41):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                ProfileManager("saves", slot)

    def test_legacy_import_has_no_ui_or_filesystem_side_effects(self):
        root = str(Path(__file__).resolve().parents[1])
        script = (
            f"import sys; sys.path.insert(0, {root!r}); "
            "import meta; from pathlib import Path; "
            "from roguelike.domain.progression import Profile; "
            "assert meta.Profile is Profile; "
            "assert 'rich' not in sys.modules; "
            "assert not Path('saves').exists()"
        )
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([sys.executable, "-c", script], cwd=directory, check=True)

    def test_backup_failure_is_reported_without_replacing_primary(self):
        with tempfile.TemporaryDirectory() as directory:
            manager = ProfileManager(directory)
            manager.save(Profile(soul=12))
            with patch("roguelike.infrastructure.profiles.shutil.copy2", side_effect=PermissionError):
                with self.assertLogs("roguelike.infrastructure.profiles", level="ERROR"):
                    with self.assertRaises(ProfileSaveError):
                        manager.save(Profile(soul=99))
            self.assertEqual(manager.load().soul, 12)
