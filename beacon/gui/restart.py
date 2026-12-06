"""Replaces the control center's process with a fresh one running the current code."""

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Protocol

CHECK_TIMEOUT_SECONDS = 120.0
DETAIL_LINES = 20

# Imports every beacon module, then loads the config, in a separate interpreter:
# what the new process would do first, without risking this one.
_CHECK = """
import importlib, pkgutil, sys
import beacon
for module in pkgutil.walk_packages(beacon.__path__, "beacon."):
    importlib.import_module(module.name)
if len(sys.argv) > 1:
    from pathlib import Path
    from beacon.config import load_settings
    load_settings(Path(sys.argv[1]))
"""

_log = logging.getLogger(__name__)


class Restarter(Protocol):
    """Checks that the code on disk loads, and restarts onto it."""

    def check(self) -> str | None:
        """None if a fresh process would start, otherwise why it would not."""
        ...

    def restart(self) -> None:
        """Replace this process; returns only if that failed."""
        ...


class ProcessRestarter:
    """Re-executes the command line this process was started with."""

    def __init__(self, config: Path | None = None) -> None:
        self._config = config

    def check(self) -> str | None:
        command = [sys.executable, "-P", "-c", _CHECK]
        if self._config is not None:
            command.append(str(self._config))
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=CHECK_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return f"Loading the code took longer than {CHECK_TIMEOUT_SECONDS:.0f}s"
        if result.returncode == 0:
            return None
        lines = (result.stderr or result.stdout).strip().splitlines()
        return "\n".join(lines[-DETAIL_LINES:]) or f"Exit status {result.returncode}"

    def restart(self) -> None:
        _log.warning("Restarting: %s", " ".join(sys.orig_argv))
        logging.shutdown()
        sys.stdout.flush()
        sys.stderr.flush()
        os.execv(sys.executable, sys.orig_argv)
