"""Atomic JSON storage for suspended mid-run checkpoints, separate from profiles."""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import tempfile
from pathlib import Path

from roguelike.application.session import RunSnapshot

logger = logging.getLogger(__name__)

_SLOT_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,40}")


class RunCheckpointLoadError(OSError):
    """Existing checkpoint could not be read; never overwrite it silently."""


class RunCheckpointSaveError(OSError):
    """Checkpoint could not be persisted; callers may retry safely."""


class RunCheckpointManager:
    def __init__(self, save_dir: str | Path = "saves", slot: str = "default"):
        if not _SLOT_PATTERN.fullmatch(slot):
            raise ValueError("存檔名稱限 1–40 個英文字母、數字、底線或連字號")
        self.save_dir = Path(save_dir)
        self.slot = slot
        self.file_path = self.save_dir / f"run_{slot}.json"
        self.backup_path = self.file_path.with_suffix(".json.bak")

    def exists(self) -> bool:
        return self.file_path.exists()

    def load(self) -> RunSnapshot | None:
        if not self.file_path.exists():
            return None
        try:
            with self.file_path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
            return RunSnapshot.from_dict(data)
        except Exception as error:
            logger.error("讀取遠征檢查點失敗: %s", error)
            raise RunCheckpointLoadError(f"無法讀取遠征檢查點 {self.file_path}；原檔已保留") from error

    def save(self, snapshot: RunSnapshot) -> None:
        temp_path = None
        try:
            self.save_dir.mkdir(parents=True, exist_ok=True)
            if self.file_path.exists():
                shutil.copy2(self.file_path, self.backup_path)
            descriptor, temp_path = tempfile.mkstemp(dir=self.save_dir, text=True)
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                json.dump(snapshot.to_dict(), handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            Path(temp_path).replace(self.file_path)
        except Exception as error:
            logger.error("保存遠征檢查點失敗: %s", error)
            raise RunCheckpointSaveError(f"無法儲存遠征檢查點 {self.file_path}") from error
        finally:
            if temp_path is not None and Path(temp_path).exists():
                Path(temp_path).unlink()

    def clear(self) -> None:
        for path in (self.file_path, self.backup_path):
            try:
                if path.exists():
                    path.unlink()
            except OSError as error:
                logger.warning("清理遠征檢查點檔案失敗 (%s): %s", path, error)
