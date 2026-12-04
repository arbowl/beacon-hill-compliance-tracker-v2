"""Demo posting rules: summaries before the hearing (Demo Rule 3), votes within
72 hours (Demo Rule 4), in every chamber.

A document first seen after its deadline is presumed timely, since searches run
only now and then; it is Unmet once a search or the document itself shows it
was not yet public when lateness became provable. There is no grace period, but
hearings carry no time of day, so a summary is provably late only once its
hearing day has passed.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from beacon.domain.evaluation import (
    DerivationStep,
    ProvisionalReason,
    RequirementResult,
    RequirementStatus,
    StepRole,
)
from beacon.domain.local_time import LEGISLATURE_TZ, local_date
from beacon.domain.observations import DocumentKind
from beacon.domain.provenance import ClauseRef
from beacon.domain.requirements import RequirementId
from beacon.evaluator.facts import BillFacts, DocumentEvidence, Tenure
from beacon.evaluator.rulesets.base import Obligation
from beacon.evaluator.rulesets.demo.common import SUMMARY_RULE, VOTES_RULE, obligation

VOTE_WINDOW = timedelta(hours=72)


def _end_of(day: date) -> datetime:
    return datetime.combine(day, time(23, 59, 59), LEGISLATURE_TZ)


def _judge(
    obligation: Obligation,
    due: datetime,
    late_after: datetime,
    steps: tuple[DerivationStep, ...],
    evidence: DocumentEvidence | None,
    as_of: datetime,
    label: str,
) -> RequirementResult:
    status = RequirementStatus.UNMET
    reason: ProvisionalReason | None = None
    resolves_on: date | None = None
    completed_on: date | None = None
    if evidence is None or (
        evidence.first_seen_at is None and evidence.absent_before is None
    ):
        status = RequirementStatus.PROVISIONAL
        if as_of <= late_after:
            reason, resolves_on = ProvisionalReason.NOT_YET_DUE, local_date(late_after)
            detail = f"No search for the {label} yet; due {local_date(due)}"
        else:
            reason = ProvisionalReason.MISSING_DATA
            detail = f"No complete search for the {label} has been recorded"
    elif evidence.first_seen_at is not None:
        completed_on = local_date(evidence.first_seen_at)
        bounds = [b for b in (evidence.absent_before, evidence.public_from) if b]
        shown = max(bounds, default=None)
        if shown is not None and shown > late_after:
            detail = (
                f"The {label} was not public until {local_date(shown)}, after the "
                f"{local_date(due)} deadline"
            )
        else:
            status = RequirementStatus.MET
            detail = f"The {label} was first seen {completed_on}; not shown to be late"
    elif evidence.absent_before is not None and evidence.absent_before > late_after:
        detail = f"No {label} found as of {local_date(evidence.absent_before)}"
    elif as_of <= late_after:
        status, reason = RequirementStatus.PROVISIONAL, ProvisionalReason.NOT_YET_DUE
        resolves_on = local_date(late_after)
        detail = f"No {label} found yet; due {local_date(due)}"
    else:
        status, reason = RequirementStatus.PROVISIONAL, ProvisionalReason.MISSING_DATA
        detail = f"No complete search for the {label} since the deadline"
    return RequirementResult(
        requirement_id=obligation.requirement_id,
        obligation_id=obligation.obligation_id,
        status=status,
        reason=reason,
        detail=detail,
        due=local_date(due),
        resolves_on=resolves_on,
        completed_on=completed_on,
        derivation=steps,
        evidence=(*obligation.triggered_by, *(evidence.evidence if evidence else ())),
    )


@dataclass(frozen=True)
class VotesPosted:
    """Every committee posts its votes within 72 hours."""

    requirement_id: RequirementId = RequirementId.VOTES_POSTED
    clauses: tuple[ClauseRef, ...] = (VOTES_RULE,)

    def obligations(self, facts: BillFacts, tenure: Tenure) -> list[Obligation]:
        """Owed once the committee voted: a vote record, or any report."""
        evidence = facts.document(DocumentKind.VOTES, tenure.committee_id)
        voted = evidence is not None and evidence.vote_date is not None
        if voted or tenure.report is not None:
            return [obligation(self.requirement_id, tenure)]
        return []

    def awaits(self, facts: BillFacts, tenure: Tenure) -> bool:
        """An open tenure owes a vote record once the committee reports."""
        return tenure.report is None and tenure.discharged_on is None

    def check(
        self, obligation: Obligation, facts: BillFacts, tenure: Tenure, as_of: datetime
    ) -> RequirementResult:
        """Judge the vote record's posting against the vote (or report) date."""
        evidence = facts.document(DocumentKind.VOTES, tenure.committee_id)
        if evidence is not None and evidence.vote_date is not None:
            voted_on, basis = evidence.vote_date, "Vote taken"
        else:
            assert tenure.report is not None
            voted_on, basis = tenure.report.reported_on, "Vote date unknown; reported"
        due = _end_of(voted_on) + VOTE_WINDOW
        steps = (
            DerivationStep(description=basis, value=voted_on, role=StepRole.TRIGGER),
            DerivationStep(
                description="Roll call record due on the website within 72 hours",
                value=local_date(due),
                clause=VOTES_RULE,
                role=StepRole.BASE_DUE,
            ),
            DerivationStep(
                description="Demo policy: Unmet as soon as posting is shown to be "
                "late; no grace period",
                role=StepRole.TOLERANCE,
            ),
        )
        return _judge(obligation, due, due, steps, evidence, as_of, "vote record")


@dataclass(frozen=True)
class SummaryPosted:
    """Every committee posts a plain-language summary before the hearing."""

    requirement_id: RequirementId = RequirementId.SUMMARY_POSTED
    clauses: tuple[ClauseRef, ...] = (SUMMARY_RULE,)

    def awaits(self, facts: BillFacts, tenure: Tenure) -> bool:
        """Owed only for a hearing, which a committee need not hold."""
        return False

    def obligations(self, facts: BillFacts, tenure: Tenure) -> list[Obligation]:
        """Owed for every bill scheduled for hearing, in any chamber."""
        return [obligation(self.requirement_id, tenure)] if tenure.hearings() else []

    def check(
        self, obligation: Obligation, facts: BillFacts, tenure: Tenure, as_of: datetime
    ) -> RequirementResult:
        """Judge the summary's posting against the start of the first hearing day."""
        hearing = tenure.hearing_dates()[0]
        due = datetime.combine(hearing, time.min, LEGISLATURE_TZ)
        steps = (
            DerivationStep(description="Hearing", value=hearing, role=StepRole.TRIGGER),
            DerivationStep(
                description="Plain-language summary due on the website before the "
                "hearing",
                value=hearing,
                clause=SUMMARY_RULE,
                role=StepRole.BASE_DUE,
            ),
            DerivationStep(
                description="Hearings carry no time of day: Unmet only when the "
                "summary was not public until after the hearing day",
                value=hearing,
                role=StepRole.TOLERANCE,
            ),
        )
        evidence = facts.document(DocumentKind.SUMMARY, tenure.committee_id)
        return _judge(
            obligation, due, _end_of(hearing), steps, evidence, as_of, "summary"
        )
