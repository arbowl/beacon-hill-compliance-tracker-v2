"""Pairing and classifying outcomes of one set of facts under two rulesets."""

from dataclasses import replace
from datetime import date, datetime
from uuid import UUID

import pytest

from beacon.domain.evaluation import (
    ComplianceLabel,
    NoRequirements,
    ProvisionalReason,
    RequirementResult,
    RequirementStatus,
    TenureEvaluation,
)
from beacon.domain.ids import BillKey
from beacon.domain.observations import ActionType as A
from beacon.domain.requirements import RequirementId as R
from beacon.evaluator.clauses import ClauseIndex
from beacon.evaluator.diff import RequirementChange, Standing, compare, summarize
from beacon.evaluator.engine import evaluate, no_requirements
from beacon.evaluator.facts import project
from beacon.evaluator.rulesets.s194.ruleset import RULESET as S194
from tests.builders import ET, history, row

AS_OF = datetime(2026, 11, 20, 12, tzinfo=ET)
RUN = UUID(int=1)
BILL = BillKey(194, "H1")
TENURE = "194/H1:J19:2025-02-01"


def result(
    requirement: R, status: RequirementStatus, due: date | None = None
) -> RequirementResult:
    provisional = status == RequirementStatus.PROVISIONAL
    return RequirementResult(
        requirement_id=requirement,
        obligation_id=f"{TENURE}:{requirement}",
        status=status,
        reason=ProvisionalReason.NOT_YET_DUE if provisional else None,
        detail="d",
        due=due,
    )


def evaluation(
    ruleset: str, label: ComplianceLabel, *results: RequirementResult
) -> TenureEvaluation:
    return TenureEvaluation(
        evaluation_id=UUID(int=2),
        run_id=RUN,
        bill=BILL,
        committee_id="J19",
        tenure_id=TENURE,
        ruleset_id=ruleset,
        ruleset_version="1",
        as_of=AS_OF,
        label=label,
        results=results,
        input_fingerprint="f",
    )


def owes_nothing(ruleset: str) -> NoRequirements:
    return NoRequirements(
        run_id=RUN,
        bill=BILL,
        committee_id="J19",
        tenure_id=TENURE,
        referred_on=date(2025, 2, 1),
        ruleset_id=ruleset,
        ruleset_version="1",
        as_of=AS_OF,
    )


MET, UNMET = RequirementStatus.MET, RequirementStatus.UNMET
OK, BAD = ComplianceLabel.COMPLIANT, ComplianceLabel.NON_COMPLIANT


def test_status_change_moves_the_standing():
    (d,) = compare(
        [evaluation("a", OK, result(R.HEARING_NOTICE, MET))],
        [evaluation("b", BAD, result(R.HEARING_NOTICE, UNMET))],
    )
    assert (d.base_standing, d.candidate_standing) == (
        Standing.COMPLIANT,
        Standing.NON_COMPLIANT,
    )
    assert d.requirements[0].change == RequirementChange.STATUS
    assert d.changed


def test_moved_deadline_alone_is_not_a_change():
    (d,) = compare(
        [evaluation("a", OK, result(R.VOTES_POSTED, MET, date(2025, 3, 1)))],
        [evaluation("b", OK, result(R.VOTES_POSTED, MET, date(2025, 3, 2)))],
    )
    assert d.requirements[0].change == RequirementChange.DUE
    assert not d.changed


def test_unstated_deadline_is_not_a_moved_one():
    (d,) = compare(
        [evaluation("a", OK, result(R.HEARING_NOTICE, MET))],
        [evaluation("b", OK, result(R.HEARING_NOTICE, MET, date(2025, 3, 2)))],
    )
    assert d.requirements[0].change == RequirementChange.SAME


def test_requirements_owed_under_one_ruleset_only():
    (d,) = compare(
        [evaluation("a", OK, result(R.HEARING_NOTICE, MET))],
        [evaluation("b", OK, result(R.VOTES_POSTED, MET))],
    )
    changes = {r.requirement_id: r.change for r in d.requirements}
    assert changes == {
        R.HEARING_NOTICE: RequirementChange.REMOVED,
        R.VOTES_POSTED: RequirementChange.ADDED,
    }


def test_owing_nothing_is_a_standing():
    (d,) = compare(
        [owes_nothing("a")], [evaluation("b", BAD, result(R.VOTES_POSTED, UNMET))]
    )
    assert d.base_standing == Standing.OWES_NOTHING
    assert d.requirements[0].change == RequirementChange.ADDED


def test_tenure_on_one_side_only_is_absent_on_the_other():
    (d,) = compare([], [owes_nothing("b")])
    assert d.base_standing == Standing.ABSENT


def test_repeated_tenure_is_refused():
    with pytest.raises(ValueError, match="appears twice"):
        compare([owes_nothing("a"), owes_nothing("a")], [])


def test_summary_counts_transitions_and_requirement_changes():
    diffs = compare(
        [evaluation("a", OK, result(R.HEARING_NOTICE, MET))],
        [evaluation("b", BAD, result(R.HEARING_NOTICE, UNMET))],
    )
    summary = summarize(diffs)
    assert (summary.tenures, summary.changed) == (1, 1)
    assert summary.transitions[(Standing.COMPLIANT, Standing.NON_COMPLIANT)] == 1
    assert summary.requirements[(R.HEARING_NOTICE, RequirementChange.STATUS)] == 1


@pytest.mark.parametrize(
    "rows",
    [
        [row("2025-02-01", A.REFERRED, "J19")],
        [
            row("2025-02-01", A.REFERRED, "J19"),
            row("2025-02-01", A.HEARING_SCHEDULED, "J19", hearing_date="2025-03-04"),
            row("2025-07-01", A.REPORTED, "J19"),
        ],
    ],
)
def test_a_ruleset_against_its_own_copy_changes_nothing(
    rows, clause_index: ClauseIndex
):
    copy = replace(S194, ruleset_id="s194-copy")
    facts = project(BILL, [history("H1", rows)])
    sides = [
        [
            *evaluate(facts, "J19", r, clause_index, AS_OF, RUN),
            *no_requirements(facts, "J19", r, AS_OF, RUN),
        ]
        for r in (S194, copy)
    ]
    diffs = compare(*sides)
    assert diffs
    assert not any(d.changed for d in diffs)
    assert all(
        r.change == RequirementChange.SAME for d in diffs for r in d.requirements
    )
