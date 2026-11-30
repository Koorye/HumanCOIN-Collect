"""Multi-frequency dataset packer backend.

The packer used to ship as the separate ``mf_lerobot`` package.  It now lives
as ``humancoin`` in https://github.com/FlagOpen/HumanCOIN, so the collection
scripts prefer that package and keep accepting ``mf_lerobot`` for existing
stations.
"""
from __future__ import annotations

import sys
from types import ModuleType
from typing import Any


def load_backend() -> tuple[Any, ModuleType, str]:
    """Return ``(DatasetClass, utils module, package name)``.

    ``humancoin`` is the current package; ``mf_lerobot`` is the legacy name and
    is still supported so an older packing machine keeps working.  If a caller
    already imported ``mf_lerobot`` (an old process or a test double), honour it
    instead of silently switching backends.
    """
    if "mf_lerobot" in sys.modules:
        from mf_lerobot import MultiFrequencyLeRobotDataset
        from mf_lerobot import utils
        return MultiFrequencyLeRobotDataset, utils, "mf_lerobot"

    try:
        from humancoin import HumanCOINDataset
        from humancoin import utils
        return HumanCOINDataset, utils, "humancoin"
    except ImportError:
        from mf_lerobot import MultiFrequencyLeRobotDataset
        from mf_lerobot import utils
        return MultiFrequencyLeRobotDataset, utils, "mf_lerobot"
