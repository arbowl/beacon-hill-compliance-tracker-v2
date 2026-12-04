"""Compares one set of facts evaluated under two rulesets.

Tenures pair by committee and tenure id, which come from the facts alone;
requirements pair by id, of which a tenure has at most one per ruleset.
"""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from beacon.domain.evaluation import (
    ComplianceLabel,
    NoRequirements,
    RequirementResult,
    TenureEvaluation,
)
from beacon.domain.ids import BillKey
from beacon.domain.requirements import RequirementId

Outcome = TenureEvaluation | NoRequirements


class Standing(StrEnum):
    """Where a tenure stands under one ruleset."""

    COMPLIANT = ComplianceLabel.COMPLIANT.value
    NON_COMPLIANT = ComplianceLabel.NON_COMPLIANT.value
    PROVISIONAL = ComplianceLabel.PROVISIONAL.value
    OWES_NOTHING = "Owes nothing"
    ABSENT = "Not evaluated"


def standing(outcome: Outcome | None) -> Standing:
    """A tenure's label, or why it has none."""
    if outcome is None:
        return Standing.ABSENT
    if isinstance(outcome, NoRequirements):
        return Standing.OWES_NOTHING
    return Standing(outcome.label.value)


class RequirementChange(StrEnum):
    """How one requirement's outcome differs between the rulesets."""

    ADDED = "added"
    """Owed only under the candidate."""
    REMOVED = "removed"
    """Owed only under the base."""
    STATUS = "status"
    """Owed under both, with a different status or provisional reason."""
    DUE = "due"
    """Same status under both, each stating a different due date."""
    SAME = "same"

    @property
    def outcome_changed(self) -> bool:
        """Whether the requirement's outcome differs, not just its deadline."""
        return self in (
            RequirementChange.ADDED,
            RequirementChange.REMOVED,
            RequirementChange.STATUS,
        )


@dataclass(frozen=True)
class RequirementDiff:
    """One requirement of a tenure under each ruleset; None where not owed."""

    requirement_id: RequirementId
    base: RequirementResult | None
    candidate: RequirementResult | None

    @property
    def change(self) -> RequirementChange:
        if self.base is None:
            return RequirementChange.ADDED
        if self.candidate is None:
            return RequirementChange.REMOVED
        before, after = self.base, self.candidate
        if (before.status, before.reason) != (after.status, after.reason):
            return RequirementChange.STATUS
        if None not in (before.due, after.due) and before.due != after.due:
            return RequirementChange.DUE
        return RequirementChange.SAME


@dataclass(frozen=True)
class TenureDiff:
    """One tenure under each ruleset."""

    bill: BillKey
    committee_id: str
    tenure_id: str
    base: Outcome | None
    candidate: Outcome | None
    requirements: tuple[RequirementDiff, ...]

    @property
    def base_standing(self) -> Standing:
        return standing(self.base)

    @property
    def candidate_standing(self) -> Standing:
        return standing(self.candidate)

    @property
    def changed(self) -> bool:
        """Whether the standing or any requirement's outcome differs; a moved
        deadline alone is not a change."""
        return self.base_standing != self.candidate_standing or any(
            r.change.outcome_changed for r in self.requirements
        )


def _keyed(outcomes: Iterable[Outcome], side: str) -> dict[tuple[str, str], Outcome]:
    keyed: dict[tuple[str, str], Outcome] = {}
    for o in outcomes:
        key = (o.committee_id, o.tenure_id)
        if key in keyed:
            raise ValueError(f"{side}: tenure {o.tenure_id} appears twice")
        keyed[key] = o
    return keyed


def _results(outcome: Outcome | None) -> dict[RequirementId, RequirementResult]:
    if not isinstance(outcome, TenureEvaluation):
        return {}
    results = {r.requirement_id: r for r in outcome.results}
    if len(results) != len(outcome.results):
        raise ValueError(f"{outcome.tenure_id}: a requirement appears twice")
    return results


def compare(base: Iterable[Outcome], candidate: Iterable[Outcome]) -> list[TenureDiff]:
    """Every tenure in either set, paired, in committee and tenure order.

    Raises ValueError if a tenure or a tenure's requirement repeats in one set.
    """
    before, after = _keyed(base, "base"), _keyed(candidate, "candidate")
    diffs = []
    for key in sorted(before.keys() | after.keys()):
        b, c = before.get(key), after.get(key)
        either = b if b is not None else c
        assert either is not None
        rb, rc = _results(b), _results(c)
        order = [*rb, *(r for r in rc if r not in rb)]
        diffs.append(
            TenureDiff(
                bill=either.bill,
                committee_id=key[0],
                tenure_id=key[1],
                base=b,
                candidate=c,
                requirements=tuple(
                    RequirementDiff(r, rb.get(r), rc.get(r)) for r in order
                ),
            )
        )
    return diffs


@dataclass(frozen=True)
class DiffSummary:
    """Counts over a comparison: standings moved, and requirement changes."""

    tenures: int
    changed: int
    transitions: Counter[tuple[Standing, Standing]]
    requirements: Counter[tuple[RequirementId, RequirementChange]]


def summarize(diffs: Iterable[TenureDiff]) -> DiffSummary:
    """Totals for a comparison."""
    diffs = list(diffs)
    return DiffSummary(
        tenures=len(diffs),
        changed=sum(d.changed for d in diffs),
        transitions=Counter((d.base_standing, d.candidate_standing) for d in diffs),
        requirements=Counter(
            (r.requirement_id, r.change) for d in diffs for r in d.requirements
        ),
    )
