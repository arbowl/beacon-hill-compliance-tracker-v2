"""The demo ruleset: uniform terms in every chamber, no exemptions or grace."""

from collections.abc import Sequence
from datetime import date, datetime

from beacon.domain.evaluation import ProvisionalReason as R
from beacon.domain.evaluation import RequirementResult, StepRole
from beacon.domain.evaluation import RequirementStatus as S
from beacon.domain.ids import BillKey
from beacon.domain.observations import ActionType as A
from beacon.domain.observations import DocumentKind as D
from beacon.domain.observations import Observation
from beacon.evaluator.facts import project
from beacon.evaluator.rulesets.demo.notice import HearingNotice
from beacon.evaluator.rulesets.demo.posting import SummaryPosted, VotesPosted
from beacon.evaluator.rulesets.demo.report_out import ReportOutDeadline
from tests.builders import ET, document, history, row, search


def results(
    requirement,
    rows: list[dict],
    as_of: str,
    docs: Sequence[Observation] = (),
    cid: str = "J19",
) -> list[RequirementResult]:
    facts = project(BillKey(194, "H1"), [history("H1", rows), *docs])
    (tenure,) = facts.tenures_for(cid)
    moment = datetime.fromisoformat(as_of).replace(hour=12, tzinfo=ET)
    return [
        requirement.check(o, facts, tenure, moment)
        for o in requirement.obligations(facts, tenure)
    ]


def one(requirement, rows, as_of, docs=(), cid="J19") -> RequirementResult:
    (result,) = results(requirement, rows, as_of, docs, cid)
    return result


def heard(cid: str, announced: str, hearing: str) -> list[dict]:
    return [
        row("2025-02-01", A.REFERRED, cid),
        row(announced, A.HEARING_SCHEDULED, cid, hearing_date=hearing),
    ]


class TestHearingNotice:
    def test_five_days_is_met(self):
        result = one(
            HearingNotice(), heard("J19", "2025-08-01", "2025-08-06"), "2025-09-01"
        )
        assert result.status == S.MET
        assert result.completed_on == date(2025, 8, 1)

    def test_house_rules_is_held_to_it(self):
        rows = heard("H33", "2025-08-01", "2025-08-05")
        result = one(HearingNotice(), rows, "2025-09-01", cid="H33")
        assert result.status == S.UNMET
        assert "4 days' notice, 5 required" in result.detail

    def test_no_exemption_before_any_adoption_date(self):
        rows = heard("J19", "2025-03-01", "2025-03-04")
        assert one(HearingNotice(), rows, "2025-09-01").status == S.UNMET


class TestReportOutDeadline:
    HEARD = heard("J19", "2025-02-20", "2025-03-04")

    def test_within_180_days_of_the_hearing_is_met(self):
        rows = [*self.HEARD, row("2025-08-31", A.REPORTED, "J19")]
        result = one(ReportOutDeadline(), rows, "2025-12-01")
        assert result.status == S.MET
        assert result.due == date(2025, 8, 31)

    def test_a_day_late_is_unmet(self):
        rows = [*self.HEARD, row("2025-09-01", A.REPORTED, "J19")]
        assert one(ReportOutDeadline(), rows, "2025-12-01").status == S.UNMET

    def test_unheard_matter_is_due_on_the_last_day_in_any_chamber(self):
        rows = [row("2025-02-01", A.REFERRED, "S29")]
        result = one(ReportOutDeadline(), rows, "2026-11-20", cid="S29")
        assert (result.status, result.reason) == (S.PROVISIONAL, R.NOT_YET_DUE)
        assert result.due == date(2027, 1, 5)

    def test_extensions_are_not_recognized(self):
        rows = [
            *self.HEARD,
            row("2025-08-20", A.REPORTING_EXTENDED, "J19", new_deadline="2025-12-31"),
        ]
        result = one(ReportOutDeadline(), rows, "2025-12-01")
        assert result.status == S.UNMET
        assert any(s.role == StepRole.EXTENSION_IGNORED for s in result.derivation)


class TestPosting:
    def test_summary_absent_the_day_after_the_hearing_is_unmet(self):
        docs = [
            search("H1", D.SUMMARY, "2025-04-09T02:00"),
            search("H1", D.SUMMARY, "2025-04-10T02:00", found=True),
            document("H1", D.SUMMARY, "2025-04-10T02:00"),
        ]
        rows = heard("J19", "2025-03-20", "2025-04-08")
        assert one(SummaryPosted(), rows, "2025-05-01", docs).status == S.UNMET

    def test_summary_posted_on_the_hearing_day_is_not_shown_late(self):
        docs = [
            search("H1", D.SUMMARY, "2025-04-20T02:00", found=True),
            document(
                "H1", D.SUMMARY, "2025-04-20T02:00", posted_from="2025-04-08T10:00"
            ),
        ]
        rows = heard("J19", "2025-03-20", "2025-04-08")
        assert one(SummaryPosted(), rows, "2025-05-01", docs).status == S.MET

    def test_summary_owed_in_a_house_committee(self):
        rows = heard("H33", "2025-03-20", "2025-04-08")
        assert len(results(SummaryPosted(), rows, "2025-05-01", cid="H33")) == 1

    def test_votes_seen_within_72_hours_are_met(self):
        rows = [
            row("2025-02-01", A.REFERRED, "J19"),
            row("2025-07-22", A.REPORTED, "J19"),
        ]
        docs = [
            search("H1", D.VOTES, "2025-07-24T02:00", found=True),
            document("H1", D.VOTES, "2025-07-24T02:00", vote_date="2025-07-21"),
        ]
        result = one(VotesPosted(), rows, "2025-08-01", docs)
        assert result.status == S.MET
        assert result.due == date(2025, 7, 24)

    def test_votes_owed_by_a_senate_committee_once_it_reports(self):
        rows = [row("2025-02-01", A.REFERRED, "S29")]
        assert results(VotesPosted(), rows, "2025-08-01", cid="S29") == []
        reported = [*rows, row("2025-07-22", A.REPORTED, "S29")]
        assert len(results(VotesPosted(), reported, "2025-08-01", cid="S29")) == 1
