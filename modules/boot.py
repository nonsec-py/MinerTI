"""Secure tunnel boot animation for the research console.

Simulates a TLS/AES channel negotiation with a short matrix rain,
typed status lines, a progress bar and a final ``DATA ESTABLISHED``
banner. Everything is cosmetic: no real network or cryptographic
operation is performed. All displayed values are random synthetic data.
"""

from __future__ import annotations

import os
import random
import sys
import time
from typing import Final

from config import (
    APP_NAME,
    BOOT_ANIMATION_ENABLED,
    BOOT_MATRIX_SECONDS,
    BOOT_SPEED,
    VERSION,
)

# ---------------------------------------------------------------------------
# ANSI styling
# ---------------------------------------------------------------------------
_RESET: Final[str] = "\033[0m"
_RED: Final[str] = "\033[31m"
_RED_BOLD: Final[str] = "\033[31;1m"
_RED_DIM: Final[str] = "\033[31;2m"
_WHITE: Final[str] = "\033[37m"
_WHITE_BOLD: Final[str] = "\033[37;1m"
_WHITE_DIM: Final[str] = "\033[37;2m"
_BG_BLACK: Final[str] = "\033[40m"

_MATRIX_CHARS: Final[str] = "01#$%&@ABCDEF0123456789<>/\\|+*=~:;^"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _enable_vt() -> None:
    """Enable ANSI virtual terminal processing on Windows consoles."""
    if os.name != "nt":
        return
    try:
        import ctypes

        handle = ctypes.windll.kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            ctypes.windll.kernel32.SetConsoleMode(
                handle, mode.value | 0x0001 | 0x0002 | 0x0004)
    except Exception:  # noqa: BLE001 - cosmetic only
        pass


def enable_vt() -> None:
    """Public helper to enable ANSI colors on the current console."""
    _enable_vt()


def _typewrite(text: str, delay: float) -> None:
    """Print ``text`` character by character."""
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)


def _random_tunnel() -> str:
    """Random tunnel identifier like ``123.120234``."""
    return f"{random.randint(100, 999)}.{random.randint(100000, 999999)}"


def _random_ip() -> str:
    """Random exit-node IPv4."""
    return ".".join(str(random.randint(1, 254)) for _ in range(4))


def _random_hex(size: int = 16) -> str:
    """Random hex digest."""
    return "".join(random.choice("0123456789ABCDEF") for _ in range(size))


def _matrix_rain(seconds: float) -> None:
    """Short matrix-style rain effect."""
    try:
        cols = os.get_terminal_size().columns
        rows = min(os.get_terminal_size().lines, 30)
    except OSError:
        cols, rows = 80, 24
    drops = [random.randrange(rows) for _ in range(cols)]
    sys.stdout.write(f"{_BG_BLACK}\033[2J\033[?25l")
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for x in range(cols):
            y = drops[x]
            if 0 <= y < rows:
                ch = random.choice(_MATRIX_CHARS)
                sys.stdout.write(
                    f"\033[{y + 1};{x + 1}H{_RED_BOLD}{ch}{_RESET}")
            for trail, color in ((1, _RED), (2, _RED_DIM), (3, _RED_DIM)):
                ty = y - trail
                if 0 <= ty < rows:
                    sys.stdout.write(
                        f"\033[{ty + 1};{x + 1}H{color}"
                        f"{random.choice(_MATRIX_CHARS)}{_RESET}")
            ty = y - 6
            if 0 <= ty < rows:
                sys.stdout.write(f"\033[{ty + 1};{x + 1}H {_RESET}")
            drops[x] = (y + 1) % rows
        sys.stdout.flush()
        time.sleep(0.03)
    sys.stdout.write("\033[2J\033[H\033[?25h")


def _banner() -> None:
    """Draw the ASCII title banner."""
    width = 70
    print(f"{_WHITE}{'=' * width}{_RESET}")
    title = f"{APP_NAME}  ::  SECURE MINING TERMINAL  v{VERSION}"
    pad = (width - len(title)) // 2
    print(f"{_WHITE_BOLD}{' ' * pad}{title}{' ' * (width - pad - len(title))}"
          f"{_RESET}")
    sub = "[ ANONYMOUS SESSION MODE :: ENCRYPTION LAYER ]"
    pad = (width - len(sub)) // 2
    print(f"{_WHITE}{' ' * pad}{sub}{' ' * (width - pad - len(sub))}{_RESET}")
    print(f"{_WHITE}{'=' * width}{_RESET}\n")


def _status_lines(tunnel: str, speed: float) -> None:
    """Typed boot log lines."""
    latency = random.randint(18, 99)
    relays = random.randint(2, 5)
    payload = random.randint(128, 4096)
    session_id = _random_hex(8)
    lines: list[tuple[str, str, str]] = [
        ("INIT", "Initializing secure channel...", _WHITE_DIM),
        ("NET", f"Negotiating tunnel {tunnel} :: encrypted", _WHITE),
        ("NET", f"Handshake complete :: latency {latency}ms", _WHITE),
        ("CRYPT", "AES-256-GCM session key generated", _WHITE_BOLD),
        ("CRYPT", "RSA-4096 key exchange verified", _WHITE_BOLD),
        ("ENC", f"Payload sealed :: {payload} bytes :: authenticated", _WHITE),
        ("ENC", f"Cipher stream :: 0x{_random_hex()}", _WHITE_DIM),
        ("NET", f"Routing through {relays} anonymous relays", _WHITE),
        ("NET", f"Exit node {_random_ip()} :: circuit active", _WHITE),
        ("DNS", "Secure resolver online :: 1.1.1.1", _WHITE_DIM),
        ("AUTH", "Anonymous session granted :: identity masked", _WHITE_BOLD),
        ("AUTH", f"Session token :: {session_id}", _WHITE_DIM),
        ("STATUS", f"Channel {tunnel} :: ENCRYPTION ACTIVE", _RED_BOLD),
    ]
    for tag, text, color in lines:
        prefix = f"  {_WHITE_DIM}[{_RED}{tag}{_WHITE_DIM}] {color}"
        _typewrite(prefix + text + _RESET + "\n", 0.004 * speed)


def _progress_bar(label: str, width: int = 38, delay: float = 0.03) -> None:
    """Animated progress bar on a single line."""
    prefix = f"  {_WHITE_DIM}[{_RED}STATUS{_WHITE_DIM}] {_WHITE}{label} {_RED_DIM}["
    suffix = f"{_RED_DIM}]{_RED} OK{_RESET}"
    for i in range(width + 1):
        filled = "=" * i
        empty = " " * (width - i)
        sys.stdout.write(f"\r{prefix}{filled}{empty}{suffix}")
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write("\n")


def boot_sequence() -> None:
    """Play the secure tunnel boot animation."""
    if not BOOT_ANIMATION_ENABLED:
        return
    if not sys.stdout.isatty():
        return
    speed = max(0.1, BOOT_SPEED)
    _enable_vt()
    _matrix_rain(BOOT_MATRIX_SECONDS * speed)
    tunnel = _random_tunnel()
    _banner()
    _status_lines(tunnel, speed)
    _progress_bar("Finalizing handshake",
                  delay=0.025 * speed)
    _progress_bar("Applying encryption layer",
                  delay=0.025 * speed)
    print(f"\n{_RED_BOLD}  >> DATA ESTABLISHED :: SECURE CHANNEL ACTIVE"
          f" :: TUNNEL {tunnel} <<{_RESET}")
    print(f"{_WHITE}  Welcome, operator. Masked session online.{_RESET}\n")
    time.sleep(1.4 * speed)
