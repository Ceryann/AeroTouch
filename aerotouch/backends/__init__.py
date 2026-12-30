"""Abstraksi injeksi input OS (PRD §10.7). Port macOS = implementasi InputBackend baru."""
from __future__ import annotations

import logging
import sys
from abc import ABC, abstractmethod

log = logging.getLogger(__name__)


class InputBackend(ABC):
    injects_input = True  # False = tidak menyentuh OS (guard input fisik tidak perlu aktif)

    @abstractmethod
    def screen_size(self) -> tuple[int, int]: ...
    @abstractmethod
    def move(self, x: int, y: int) -> None: ...
    @abstractmethod
    def button(self, button: str, down: bool) -> None:
        """Tekan (down=True) atau lepas (down=False) tombol 'left' / 'right'."""
    @abstractmethod
    def scroll(self, notches: float) -> None:
        """notches > 0 = scroll naik. 1.0 = satu 'klik' roda mouse."""

    @abstractmethod
    def tap_key(self, name: str) -> None:
        """Tekan lalu lepas satu tombol navigasi: left, right, up, down, pageup, pagedown, home, end, esc."""

    @abstractmethod
    def ctrl(self, down: bool) -> None:
        """Tekan/lepas tombol Ctrl (dipakai zoom)."""

    def zoom(self, notches: float) -> None:
        """Ctrl + scroll. notches > 0 = zoom in."""
        self.ctrl(True)
        try:
            self.scroll(notches)
        finally:
            self.ctrl(False)

    def physical_cursor_moved(self, tol: int) -> bool:
        """True bila kursor tidak berada di tempat terakhir kita menaruhnya (mouse asli digeser)."""
        return False

    def click(self, button: str = "left") -> None:
        self.button(button, True)
        self.button(button, False)

    def close(self) -> None:
        pass


class DryRunBackend(InputBackend):
    """Tidak menyentuh OS: hanya mencatat. Aman untuk uji pertama & untuk non-Windows."""

    injects_input = False

    def __init__(self, size: tuple[int, int] = (1920, 1080)):
        self._size = size
        self.calls: list[tuple] = []

    def screen_size(self): return self._size
    def move(self, x, y): self.calls.append(("move", x, y))
    def button(self, button, down):
        self.calls.append(("down" if down else "up", button))
    def click(self, button="left"):
        self.calls.append(("click", button)); log.info("[dry-run] CLICK %s", button)
    def scroll(self, notches):
        self.calls.append(("scroll", notches)); log.debug("[dry-run] scroll %.2f", notches)
    def ctrl(self, down): self.calls.append(("ctrl", down))
    def tap_key(self, name): self.calls.append(("key", name)); log.info("[dry-run] KEY %s", name)
    def zoom(self, notches):
        self.calls.append(("zoom", notches)); log.debug("[dry-run] zoom %.2f", notches)


def get_backend(name: str = "auto", monitor: int = 0) -> InputBackend:
    if name == "dry-run":
        return DryRunBackend()
    if name in ("auto", "windows"):
        if sys.platform == "win32":
            from .windows import WindowsBackend
            return WindowsBackend(monitor)
        if name == "windows":
            raise RuntimeError("Backend 'windows' hanya untuk Windows.")
    if name in ("auto", "macos"):
        if sys.platform == "darwin":
            from .macos import MacOSBackend
            return MacOSBackend()
        if name == "macos":
            raise RuntimeError("Backend 'macos' hanya untuk macOS.")
        log.warning("Bukan Windows/macOS: memakai backend dry-run.")
        return DryRunBackend()
    raise ValueError(f"Backend tidak dikenal: {name}")
