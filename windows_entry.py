"""Portable Windows executable entry point (console/QTE enabled)."""
from pathlib import Path
import sys
import traceback

from main import main


def run() -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    # Default saves belong beside the executable, not PyInstaller's temp directory
    # or the unrelated working directory used by a shortcut.
    arguments = sys.argv[1:]
    if not any(value == "--save-dir" or value.startswith("--save-dir=") for value in arguments):
        arguments = ["--save-dir", str(Path(sys.executable).resolve().parent / "saves"), *arguments]
    try:
        result = main(arguments)
    except (KeyboardInterrupt, EOFError):
        result = 0
    except Exception:
        traceback.print_exc()
        result = 1
    # Keep the results visible after double-clicking; scripted/CLI calls can exit.
    if len(sys.argv) == 1 and sys.stdin.isatty():
        try:
            input("\n按 Enter 關閉遊戲視窗…")
        except (KeyboardInterrupt, EOFError):
            pass
    return result


if __name__ == "__main__":
    raise SystemExit(run())
