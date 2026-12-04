"""Demo hearing notice: 5 days in every chamber, without exemptions (Demo Rule 1)."""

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
from beacon.evaluator.facts import BillFacts, Hearing, Tenure
from beacon.evaluator.rulesets.base import Obligation
from beacon.evaluator.rulesets.demo.common import NOTICE_RULE, obligation

REQUIRED = timedelta(days=5)


@dataclass(frozen=True)
class _Judged:
    hearing_date: date
    announced_on: date | None

    @property
    def due(self) -> date:
        return self.hearing_date - REQUIRED

    @property
    def days(self) -> int:
        assert self.announced_on is not None
        return (self.hearing_date - self.announced_on).days

    def describe(self) -> str:
        return (
            f"Announced {self.announced_on} for the {self.hearing_date} hearing: "
            f"{self.days} days' notice, 5 required"
        )


def _judged(hearing: Hearing) -> _Judged:
    notice = hearing.notice
    return _Judged(hearing.hearing_date, notice.announced_on if notice else None)


@dataclass(frozen=True)
class HearingNotice:
    """Each hearing announced at least 5 days ahead, judged on the announcement
    that set its date."""

    requirement_id: RequirementId = RequirementId.HEARING_NOTICE
    clauses: tuple[ClauseRef, ...] = (NOTICE_RULE,)

    def awaits(self, facts: BillFacts, tenure: Tenure) -> bool:
        """Owed only for a hearing, which a committee need not hold."""
        return False

    def obligations(self, facts: BillFacts, tenure: Tenure) -> list[Obligation]:
        """One per tenure with a hearing, in any chamber."""
        return [obligation(self.requirement_id, tenure)] if tenure.hearings() else []

    def check(
        self, obligation: Obligation, facts: BillFacts, tenure: Tenure, as_of: datetime
    ) -> RequirementResult:
        """Unmet for any hearing announced late, or unannounced once its notice
        was due; Provisional while an unannounced hearing's notice is not yet due."""
        today = local_date(as_of)
        hearings = tenure.hearings()
        judged = [_judged(h) for h in hearings]
        steps = []
        for j in judged:
            if j.announced_on is None:
                steps.append(
                    DerivationStep(
                        description=f"No announcement found for the {j.hearing_date} "
                        "hearing",
                        value=j.due,
                        clause=NOTICE_RULE,
                        role=StepRole.BASE_DUE,
                    )
                )
            else:
                steps.append(
                    DerivationStep(
                        description=j.describe(),
                        value=j.announced_on,
                        clause=NOTICE_RULE,
                        role=StepRole.TRIGGER,
                    )
                )
        unannounced = [j for j in judged if j.announced_on is None]
        overdue = [j for j in unannounced if today >= j.due]
        pending = [j for j in unannounced if today < j.due]
        announced = sorted(
            (j for j in judged if j.announced_on is not None), key=lambda j: j.days
        )
        late = [j for j in announced if j.days < REQUIRED.days]
        status, reason = RequirementStatus.MET, None
        resolves_on: date | None = None
        completed_on: date | None = None
        if overdue:
            status, due = RequirementStatus.UNMET, overdue[0].due
            detail = f"No announcement found for the {overdue[0].hearing_date} hearing"
        elif late:
            status, due = RequirementStatus.UNMET, late[0].due
            completed_on = late[0].announced_on
            detail = late[0].describe()
        elif pending:
            status, reason = (
                RequirementStatus.PROVISIONAL,
                ProvisionalReason.NOT_YET_DUE,
            )
            due = resolves_on = pending[0].due
            detail = f"No announcement yet for the {pending[0].hearing_date} hearing"
        else:
            due = announced[0].due
            completed_on = announced[0].announced_on
            detail = f"Notice given: {announced[0].describe()}"
        evidence = [tenure.referral, *(n.evidence for h in hearings for n in h.notices)]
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
