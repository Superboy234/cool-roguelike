"""JSON profile storage; construction and reads do not create directories."""
from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
import re
from pathlib import Path
from typing import Optional
from roguelike.domain.progression import Profile

logger = logging.getLogger(__name__)


class ProfileLoadError(OSError):
    """Existing profile could not be read; do not overwrite it with a new one."""


class ProfileSaveError(OSError):
    """Profile could not be persisted; callers may retry the same snapshot."""


class ProfileManager:
    def __init__(self, save_dir: str | Path = "saves", slot: str = "default"):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slot):
            raise ValueError("存檔名稱限 1–40 個英文字母、數字、底線或連字號")
        self.save_dir = Path(save_dir)
        self.file_path = self.save_dir / f"profile_{slot}.json"
        self._current_profile: Optional[Profile] = None

    def load(self) -> Profile:
        if not self.file_path.exists():
            self._current_profile = Profile()
            return self._current_profile
        try:
            with self.file_path.open("r", encoding="utf-8") as handle:
                self._current_profile = Profile.from_dict(json.load(handle))
        except Exception as error:
            logger.error("讀取存檔失敗: %s", error)
            raise ProfileLoadError(f"無法讀取 {self.file_path}；原檔已保留") from error
        return self._current_profile

    def save(self, profile: Profile) -> None:
        temp_path = None
        try:
            self.save_dir.mkdir(parents=True, exist_ok=True)
            if self.file_path.exists():
                shutil.copy2(self.file_path, self.file_path.with_suffix(".json.bak"))
            descriptor, temp_path = tempfile.mkstemp(dir=self.save_dir, text=True)
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                json.dump(profile.to_dict(), handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            Path(temp_path).replace(self.file_path)
            self._current_profile = profile
        except Exception as error:
            logger.error("保存存檔失敗: %s", error)
            raise ProfileSaveError(f"無法儲存 {self.file_path}") from error
        finally:
            if temp_path is not None and Path(temp_path).exists():
                Path(temp_path).unlink()

