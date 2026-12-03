"""Small, dependency-free key pool with rotation and cooldown.

The studio can hold more than one free-tier key for a provider. This module
collects keys from ordinary environment variables, rotates them across calls,
and cools down a key after a rate-limit so the next scene does not pay the same
failure again.

Supported environment shapes for a base name such as ``GEMINI_API_KEY``:

* ``GEMINI_API_KEY`` (one key, or a comma/newline separated list)
* ``GEMINI_API_KEYS`` (a comma/newline separated list)
* ``GEMINI_API_KEY_1`` .. ``GEMINI_API_KEY_25``

Keys are never logged by this module.
"""
from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass

DEFAULT_COOLDOWN_SECONDS = 90.0
_MAX_SUFFIXED_KEYS = 25

_RATE_LIMIT_STATUSES = {402, 408, 425, 429, 500, 502, 503, 504}
_INVALID_KEY_STATUSES = {401, 403}


def split_keys(raw: str) -> list[str]:
    """Split a comma, semicolon or newline separated key list."""
    if not raw:
        return []
    normalized = raw.replace(";", ",").replace("\n", ",")
    return [part.strip() for part in normalized.split(",") if part.strip()]


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def keys_from_env(*names: str, limit: int = _MAX_SUFFIXED_KEYS) -> list[str]:
    """Collect every key configured for one or more environment base names."""
    values: list[str] = []
    for name in names:
        for env_name in (name, f"{name}S", f"{name}_KEYS"):
            values.extend(split_keys(os.environ.get(env_name, "")))
        for index in range(1, max(1, limit) + 1):
            values.extend(split_keys(os.environ.get(f"{name}_{index}", "")))
    return _dedupe(values)


def mask_key(key: str) -> str:
    """A safe label for logs and diagnostics."""
    if not key:
        return "(empty)"
    if len(key) <= 8:
        return key[:2] + "***"
    return f"{key[:4]}…{key[-4:]}"


@dataclass
class _KeyState:
    value: str
    cooldown_until: float = 0.0
    disabled: bool = False
    failures: int = 0
    successes: int = 0


class KeyPool:
    """Round-robin key pool with per-key cooldown.

    ``clock`` is injectable so tests can advance time without sleeping.
    A key disabled by an authentication failure stays disabled for the life of
    the pool; a rate-limited key becomes available again after the cooldown.
    """

    def __init__(
        self,
        keys: list[str] | tuple[str, ...],
        *,
        cooldown_seconds: float = DEFAULT_COOLDOWN_SECONDS,
        clock=time.monotonic,
    ) -> None:
        self._states = [_KeyState(value=key) for key in _dedupe(list(keys))]
        self._cooldown_seconds = max(1.0, float(cooldown_seconds))
        self._clock = clock
        self._cursor = 0
        self._lock = threading.Lock()

    def __bool__(self) -> bool:
        return bool(self._states)

    def __len__(self) -> int:
        return len(self._states)

    def all_keys(self) -> list[str]:
        with self._lock:
            return [state.value for state in self._states if not state.disabled]

    def candidates(self) -> list[str]:
        """Return currently usable keys, starting from the rotating cursor."""
        with self._lock:
            if not self._states:
                return []
            now = self._clock()
            start = self._cursor % len(self._states)
            self._cursor = (self._cursor + 1) % len(self._states)
            ordered = self._states[start:] + self._states[:start]
            return [
                state.value
                for state in ordered
                if not state.disabled and state.cooldown_until <= now
            ]

    def mark_success(self, key: str) -> None:
        with self._lock:
            for state in self._states:
                if state.value == key:
                    state.cooldown_until = 0.0
                    state.successes += 1
                    return

    def mark_failure(self, key: str, status: int | None = None) -> None:
        with self._lock:
            for state in self._states:
                if state.value != key:
                    continue
                state.failures += 1
                if status in _INVALID_KEY_STATUSES:
                    state.disabled = True
                    return
                if status is None or status in _RATE_LIMIT_STATUSES:
                    state.cooldown_until = self._clock() + self._cooldown_seconds
                return

    def snapshot(self) -> list[dict[str, object]]:
        """Diagnostics without exposing full key material."""
        now = self._clock()
        with self._lock:
            return [
                {
                    "key": mask_key(state.value),
                    "available": not state.disabled and state.cooldown_until <= now,
                    "disabled": state.disabled,
                    "cooling_down": state.cooldown_until > now,
                    "failures": state.failures,
                    "successes": state.successes,
                }
                for state in self._states
            ]
