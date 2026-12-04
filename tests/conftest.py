"""Shared fixtures."""

from pathlib import Path

import pytest

from beacon.evaluator.clauses import ClauseIndex

RULES_ROOT = Path(__file__).resolve().parents[1] / "rules"
RULES_DIR = RULES_ROOT / "s194"


@pytest.fixture(scope="session")
def clause_index() -> ClauseIndex:
    return ClauseIndex.load(RULES_DIR)
