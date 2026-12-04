"""A fictional ruleset that exercises ruleset swapping and the diff report.

Its rules (rules/demo) were never adopted by anyone; its results are never
published. It projects onto the 194th General Court's records.
"""

from beacon.domain.evaluation import default_roll_up
from beacon.evaluator.rulesets.base import Ruleset
from beacon.evaluator.rulesets.demo.notice import HearingNotice
from beacon.evaluator.rulesets.demo.posting import SummaryPosted, VotesPosted
from beacon.evaluator.rulesets.demo.report_out import ReportOutDeadline

RULESET = Ruleset(
    ruleset_id="demo",
    version="1",
    sessions=frozenset({194}),
    rules_text="demo",
    publishable=False,
    requirements=(
        ReportOutDeadline(),
        HearingNotice(),
        SummaryPosted(),
        VotesPosted(),
    ),
    roll_up=default_roll_up,
)
