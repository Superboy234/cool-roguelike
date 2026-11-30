"""Scoped RNG for nested QTEs, preserving direct demo defaults."""
from contextvars import ContextVar
from functools import wraps
import random

_current = ContextVar("qte_random", default=None)


def qte_rng():
    return _current.get() or random


def with_qte_rng(function):
    @wraps(function)
    def wrapped(*args, rng=None, **kwargs):
        token = _current.set(rng if rng is not None else _current.get())
        try:
            return function(*args, **kwargs)
        finally:
            _current.reset(token)
    return wrapped
