"""Nonblocking Enter input with scoped terminal state and injectable backends."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
import os
import sys
import time


class QTEInputUnavailable(OSError):
    pass


class WindowsInput:
    def __init__(self, keyboard=None, clock=time.perf_counter):
        if keyboard is None:
            import msvcrt
            keyboard = msvcrt
        self.keyboard = keyboard
        self.clock = clock
        self._extended = False
        self._last_cr = False

    def read_enter(self):
        # Consume unrelated keys, but return one event at a time for button mash.
        for _ in range(256):
            if not self.keyboard.kbhit():
                return None
            char = self.keyboard.getwch()
            if self._extended:
                self._extended = False
                continue
            if char in ("\x00", "\xe0"):
                self._extended = True
                continue
            if char == "\x03":
                raise KeyboardInterrupt
            if char == "\n" and self._last_cr:
                self._last_cr = False
                continue
            self._last_cr = char == "\r"
            if char in ("\r", "\n"):
                return self.clock()
        return None

    def clear(self):
        for _ in range(4096):
            if not self.keyboard.kbhit():
                break
            if self.keyboard.getwch() == "\x03":
                raise KeyboardInterrupt
        self._extended = self._last_cr = False


class PosixInput:
    def __init__(self, stream, clock=time.perf_counter):
        self.fd = stream.fileno()
        self.clock = clock

    def read_enter(self):
        import select
        if not select.select([self.fd], [], [], 0)[0]:
            return None
        char = os.read(self.fd, 1)
        if not char:
            raise EOFError("QTE terminal closed")
        if char == b"\x03":
            raise KeyboardInterrupt
        return self.clock() if char in (b"\r", b"\n") else None

    def clear(self):
        import termios
        termios.tcflush(self.fd, termios.TCIFLUSH)


_active = ContextVar("qte_input", default=None)


@contextmanager
def windows_console_mode(stream):
    """Deliver Ctrl+C as a key during QTE, then restore the exact console mode."""
    import ctypes
    from ctypes import wintypes
    import msvcrt

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.GetConsoleMode.restype = wintypes.BOOL
    kernel.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.SetConsoleMode.restype = wintypes.BOOL
    handle = msvcrt.get_osfhandle(stream.fileno())
    original = wintypes.DWORD()
    if not kernel.GetConsoleMode(handle, ctypes.byref(original)):
        raise ctypes.WinError(ctypes.get_last_error())
    # ENABLE_PROCESSED_INPUT | ENABLE_LINE_INPUT | ENABLE_ECHO_INPUT
    if not kernel.SetConsoleMode(handle, original.value & ~0x0007):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        if not kernel.SetConsoleMode(handle, original.value):
            raise ctypes.WinError(ctypes.get_last_error())


@contextmanager
def use_input(backend):
    """Override input for deterministic tests; nested QTEs share the backend."""
    token = _active.set(backend)
    try:
        yield backend
    finally:
        _active.reset(token)


@contextmanager
def input_session():
    active = _active.get()
    if active is not None:
        yield active
        return
    if not sys.stdin.isatty():
        raise QTEInputUnavailable("QTE 需要互動終端；請在 Windows Terminal 或 PowerShell 直接執行遊戲。")
    if os.name == "nt":
        with windows_console_mode(sys.stdin), use_input(WindowsInput()) as backend:
            yield backend
    else:
        import termios
        import tty
        saved = termios.tcgetattr(sys.stdin.fileno())
        try:
            tty.setcbreak(sys.stdin.fileno())
            with use_input(PosixInput(sys.stdin)) as backend:
                yield backend
        finally:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, saved)


def read_enter():
    with input_session() as backend:
        return backend.read_enter()


def clear_stdin():
    with input_session() as backend:
        backend.clear()


def qte_session(function):
    @wraps(function)
    def wrapped(*args, **kwargs):
        with input_session():
            try:
                return function(*args, **kwargs)
            finally:
                sys.stdout.write("\033[0m\033[?25h")
                sys.stdout.flush()
    return wrapped
