"""Evaluates one session's stored records under two rulesets and reports how the
outcomes differ.

Each bill is projected once and evaluated under both rulesets at one moment, so
the two sides rest on identical facts. Nothing is written to the store.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
from uuid import UUID, uuid4

from beacon.adapters.sqlite_store import SqliteStore
from beacon.config import Settings
from beacon.evaluator.clauses import ClauseIndex
from beacon.evaluator.diff import Outcome, TenureDiff, compare
from beacon.evaluator.engine import evaluate, no_requirements
from beacon.evaluator.rulesets import registry
from beacon.evaluator.rulesets.base import Ruleset
from beacon.orchestrator.runner import resolve_scope
from beacon.orchestrator.stages import bill_projector
from beacon.ports.clock import Clock
from beacon.reporters.diff_report import DiffInput, DiffRun, RulesetRef, write_diff

DIFFS = "diffs"


class DiffError(ValueError):
    """A comparison that cannot be made."""


@dataclass(frozen=True)
class DiffRequest:
    """Two rulesets to compare, over which committees, as of when (now if None)."""

    base: str
    candidate: str
    committees: tuple[str, ...] = ()
    as_of: datetime | None = None


def _ref(ruleset: Ruleset) -> RulesetRef:
    return RulesetRef(ruleset.ruleset_id, ruleset.version, ruleset.publishable)


def _rulesets(settings: Settings, request: DiffRequest) -> tuple[Ruleset, Ruleset]:
    if request.base == request.candidate:
        raise DiffError(f"Compare {request.base} with a different ruleset")
    pair = registry.get(request.base), registry.get(request.candidate)
    for ruleset in pair:
        ruleset.require_session(settings.session)
    return pair


def _committee_diffs(
    store: SqliteStore,
    settings: Settings,
    committee_id: str,
    rulesets: Sequence[Ruleset],
    clauses: Sequence[ClauseIndex],
    moment: datetime,
    run_id: UUID,
) -> list[TenureDiff]:
    project_bill = bill_projector(store, settings.session, committee_id, moment)
    sides: list[list[Outcome]] = [[] for _ in rulesets]
    for bill in store.inventory.bills_for(settings.session, committee_id):
        facts = project_bill(bill)
        for side, ruleset, index in zip(sides, rulesets, clauses, strict=True):
            side.extend(evaluate(facts, committee_id, ruleset, index, moment, run_id))
            side.extend(no_requirements(facts, committee_id, ruleset, moment, run_id))
    return compare(*sides)


def run_diff(settings: Settings, request: DiffRequest, clock: Clock) -> list[Path]:
    """Compare the rulesets over the committees' stored records; returns the
    files written under reports/<session>/diffs/<base>..<candidate>/.

    Raises DiffError for a ruleset compared with itself, UnknownRuleset, or
    SessionNotCovered when a ruleset does not cover the configured session.
    """
    rulesets = _rulesets(settings, request)
    clauses = [r.load_clauses(settings.rules_dir) for r in rulesets]
    moment = request.as_of or clock.now()
    diff_id = uuid4()
    store = SqliteStore(settings.db_path)
    try:
        committees = resolve_scope(
            request.committees or settings.committees,
            lambda: [
                c.committee_id for c in store.inventory.committees(settings.session)
            ],
        )
        diffs: list[TenureDiff] = []
        names: dict[str, str] = {}
        for committee_id in committees:
            diffs += _committee_diffs(
                store, settings, committee_id, rulesets, clauses, moment, diff_id
            )
            record = store.inventory.committee(settings.session, committee_id)
            names[committee_id] = record.name if record else committee_id
    finally:
        store.close()
    base, candidate = rulesets
    run = DiffRun(
        diff_id=diff_id,
        session=settings.session,
        base=_ref(base),
        candidate=_ref(candidate),
        as_of=moment,
        committees=committees,
        code_version=version("beacon"),
        settings_fingerprint=settings.fingerprint(),
    )
    out_dir = (
        settings.report_dir
        / str(settings.session)
        / DIFFS
        / f"{base.ruleset_id}..{candidate.ruleset_id}"
    )
    return write_diff(DiffInput(run, diffs, names), out_dir)
