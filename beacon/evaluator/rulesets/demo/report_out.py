"""Demo report-out deadline: 180 days after the first hearing (Demo Rule 2)."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from beacon.domain.evaluation import (
    DerivationStep,
    ProvisionalReason,
    RequirementResult,
    RequirementStatus,
    StepRole,
)
from beacon.domain.local_time import local_date
from beacon.domain.provenance import ClauseRef
from beacon.domain.requirements import RequirementId
from beacon.evaluator.calendar import SessionCalendar
from beacon.evaluator.facts import BillFacts, Tenure
from beacon.evaluator.rulesets.base import Obligation
from beacon.evaluator.rulesets.demo.common import REPORT_RULE, obligation

REPORT_WINDOW = timedelta(days=180)


@dataclass(frozen=True)
class ReportOutDeadline:
    """Every committee reports within 180 days of the first hearing, or by the
    last day of the General Court for a matter not heard. No extensions."""

    requirement_id: RequirementId = RequirementId.REPORT_OUT_DEADLINE
    clauses: tuple[ClauseRef, ...] = (REPORT_RULE,)

    def awaits(self, facts: BillFacts, tenure: Tenure) -> bool:
        """Every tenure owes a report from referral; nothing waits."""
        return False

    def obligations(self, facts: BillFacts, tenure: Tenure) -> list[Obligation]:
        """One per tenure, in any chamber."""
        return [obligation(self.requirement_id, tenure)]

    def check(
        self, obligation: Obligation, facts: BillFacts, tenure: Tenure, as_of: datetime
    ) -> RequirementResult:
        """Compare the tenure's report or discharge against its deadline."""
        today = local_date(as_of)
        end = SessionCalendar(facts.bill.session).last_day()
        held = [d for d in tenure.hearing_dates() if d <= today]
        evidence = [tenure.referral]
        if held:
            due = held[0] + REPORT_WINDOW
            evidence += [n.evidence for n in tenure.hearing_notices]
            steps = [
                DerivationStep(
                    description="Heard", value=held[0], role=StepRole.TRIGGER
                ),
                DerivationStep(
                    description="Final report due 180 days after the first hearing",
                    value=due,
                    clause=REPORT_RULE,
                    role=StepRole.BASE_DUE,
                ),
            ]
        else:
            due = end.value
            steps = [
                DerivationStep(
                    description="Referred",
                    value=tenure.referred_on,
                    role=StepRole.TRIGGER,
                ),
                DerivationStep(
                    description=f"No hearing held as of {today}: final report due by "
                    f"the {end.description}",
                    value=due,
                    clause=REPORT_RULE,
                    role=StepRole.BASE_DUE,
                ),
            ]
        if due > end.value:
            due = end.value
            steps.append(
                DerivationStep(
                    description=f"Capped at the {end.description}",
                    value=due,
                    role=StepRole.CAP,
                )
            )
        steps.extend(
            DerivationStep(
                description=f"Extension recorded {e.granted_on} not recognized: the "
                "demo rules allow none",
                value=e.until,
                clause=REPORT_RULE,
                role=StepRole.EXTENSION_IGNORED,
            )
            for e in tenure.extensions
        )
        status, reason = RequirementStatus.UNMET, None
        resolves_on: date | None = None
        completed_on: date | None = None
        if (report := tenure.report) is not None:
            evidence.append(report.evidence)
            completed_on = report.reported_on
            if report.reported_on <= due:
                status = RequirementStatus.MET
                detail = f"Reported on {report.reported_on}, on or before {due}"
            else:
                late = (report.reported_on - due).days
                detail = f"Reported on {report.reported_on}, {late} days after {due}"
        elif tenure.discharged_on is not None:
            completed_on = tenure.discharged_on
            if tenure.discharged_on <= due:
                status = RequirementStatus.MET
                detail = f"Discharged on {tenure.discharged_on}, on or before {due}"
            else:
                detail = f"Discharged on {tenure.discharged_on}, after {due}"
        elif today <= due:
            status, reason = (
                RequirementStatus.PROVISIONAL,
                ProvisionalReason.NOT_YET_DUE,
            )
            resolves_on = due
            detail = f"Not yet reported; due {due}"
        else:
            detail = f"Not reported by {due}"
        return RequirementResult(
            requirement_id=self.requirement_id,
            obligation_id=obligation.obligation_id,
            status=status,
            reason=reason,
            detail=detail,
            due=due,
            resolves_on=resolves_on,
            completed_on=completed_on,
            derivation=tuple(steps),
            evidence=tuple(dict.fromkeys(evidence)),
        )
