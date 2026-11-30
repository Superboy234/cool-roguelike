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
        print("PASS: EXE-only startup, UTF-8, default saves beside EXE, reload, custom slot/path; no Python on PATH")
        print("SHA256", hashlib.sha256(source.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
