"""Contracts every ruleset implements."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol

from beacon.domain.evaluation import ComplianceLabel, RequirementResult
from beacon.domain.evidence import EvidenceRef
from beacon.domain.provenance import ClauseRef
from beacon.domain.requirements import RequirementId
from beacon.evaluator.clauses import ClauseIndex
from beacon.evaluator.facts import BillFacts, Tenure


@dataclass(frozen=True)
class Obligation:
    """A duty a requirement imposes on one tenure."""

    obligation_id: str
    requirement_id: RequirementId
    tenure_id: str
    triggered_by: tuple[EvidenceRef, ...]


class Requirement(Protocol):
    """One requirement within a ruleset."""

    @property
    def requirement_id(self) -> RequirementId: ...

    @property
    def clauses(self) -> tuple[ClauseRef, ...]: ...

    def obligations(self, facts: BillFacts, tenure: Tenure) -> list[Obligation]: ...

    def check(
        self, obligation: Obligation, facts: BillFacts, tenure: Tenure, as_of: datetime
    ) -> RequirementResult: ...

    def awaits(self, facts: BillFacts, tenure: Tenure) -> bool:
        """Whether a tenure owing nothing yet will owe this once its committee
        acts in the ordinary course (reports). Optional actions, like holding a
        hearing, do not count."""
        ...


class SessionNotCovered(ValueError):
    """A ruleset was asked to evaluate a session it does not cover."""


@dataclass(frozen=True)
class Ruleset:
    """A versioned set of requirements and how they roll up.

    sessions are the General Courts whose records it may evaluate, which for a
    proposal includes past ones it is projected onto. rules_text names its folder
    of verbatim rules under the rules directory. Only a publishable ruleset's
    results may leave this machine.
    """

    ruleset_id: str
    version: str
    sessions: frozenset[int]
    rules_text: str
    publishable: bool
    requirements: tuple[Requirement, ...]
    roll_up: Callable[[Sequence[RequirementResult]], ComplianceLabel]

    def __post_init__(self) -> None:
        ids = [r.requirement_id for r in self.requirements]
        if len(ids) != len(set(ids)):
            raise ValueError(f"{self.ruleset_id}: a requirement appears twice")
        if RequirementId.TENURE_OBSERVED in ids:
            raise ValueError(f"{self.ruleset_id}: tenure_observed is the engine's")

    def require_session(self, session: int) -> None:
        """Raises SessionNotCovered unless the ruleset covers the session."""
        if session not in self.sessions:
            covered = ", ".join(str(s) for s in sorted(self.sessions))
            raise SessionNotCovered(
                f"Ruleset {self.ruleset_id} covers session {covered}, not {session}"
            )

    def load_clauses(self, rules_dir: Path) -> ClauseIndex:
        """This ruleset's rule text, from rules_dir/<rules_text>. Raises
        FileNotFoundError if that folder is missing."""
        folder = rules_dir / self.rules_text
        if not folder.is_dir():
            raise FileNotFoundError(f"No rule text for {self.ruleset_id} at {folder}")
        return ClauseIndex.load(folder)
