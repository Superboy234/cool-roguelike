"""Verify the EXE alone, outside the checkout and without Python on PATH."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile


def main():
    source = Path(sys.argv[1] if len(sys.argv) > 1 else "artifacts/windows/CoolRoguelike.exe").resolve()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        app = root / "portable"
        cwd = root / "unrelated-working-directory"
        app.mkdir()
        cwd.mkdir()
        executable = Path(shutil.copy2(source, app))
        environment = dict(os.environ)
        environment["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
        for name in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
            environment.pop(name, None)
        def run(arguments, text=None):
            result = subprocess.run([str(executable), *arguments], input=text, text=True,
                                    encoding="utf-8", errors="strict", capture_output=True,
                                    cwd=cwd, env=environment, timeout=60)
            assert result.returncode == 0, result.stdout + result.stderr
            return result.stdout
        assert "--save-dir" in run(["--help"])
        output = run([], "\n42\n測試者\n1\nq\ny\n")
        assert "進度已儲存" in output
        profile = app / "saves/profile_default.json"
        assert json.loads(profile.read_text(encoding="utf-8"))["stats"]["total_runs"] == 1
        assert not (cwd / "saves").exists()
        output = run([], "q\n")
        assert "1" in output
        custom = root / "custom-saves"
        run(["--seed", "42", "--slot", "custom", "--save-dir", str(custom)], "\n測試者\n1\nq\ny\n")
        assert json.loads((custom / "profile_custom.json").read_text(encoding="utf-8"))["stats"]["total_runs"] == 1
        # Verify mid-run suspend checkpoint -> restart EXE -> resume -> M->I inventory -> retreat settlement.
        suspended = run(["--seed", "42", "--slot", "resume_test"], "\n續玩者\n1\ns\ny\n")
        assert "遠征已暫存" in suspended
        ckpt = app / "saves/run_resume_test.json"
        assert ckpt.exists()
        assert not (app / "saves/profile_resume_test.json").exists()
        resumed = run(["--slot", "resume_test"], "\nm\ni\n\n\nq\ny\n")
        assert "偵測到未完成的遠征檢查點" in resumed
        assert "物品欄與裝備管理" in resumed
        assert "進度已儲存" in resumed
        assert not ckpt.exists()
        resume_profile = json.loads((app / "saves/profile_resume_test.json").read_text(encoding="utf-8"))
        assert resume_profile["stats"]["total_runs"] == 1
        assert resume_profile["stats"]["total_retreats"] == 1
        print("PASS: EXE-only startup, UTF-8, default saves beside EXE, reload, custom slot/path, checkpoint suspend/resume & inventory; no Python on PATH")
        print("SHA256", hashlib.sha256(source.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
