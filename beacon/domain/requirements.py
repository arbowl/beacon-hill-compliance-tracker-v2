"""Requirement identifiers shared by every ruleset, and how to name them.

A requirement keeps its identifier across rulesets wherever the duty is the same
in kind, however its terms differ, so outcomes compare between rulesets.
"""

from dataclasses import dataclass
from enum import StrEnum


class RequirementId(StrEnum):
    """A kind of duty a ruleset can impose on a committee tenure."""

    TENURE_OBSERVED = "tenure_observed"
    """Not a duty: the engine's marker for a bill with no observed tenure."""
    REPORT_OUT_DEADLINE = "report_out_deadline"
    HEARING_NOTICE = "hearing_notice"
    SUMMARY_POSTED = "summary_posted"
    VOTES_POSTED = "votes_posted"


@dataclass(frozen=True)
class RequirementText:
    """Plain-language names for a requirement.

    title names it; met completes "The committee ..." when it was satisfied.
    """

    title: str
    met: str


REQUIREMENT_TEXT: dict[RequirementId, RequirementText] = {
    RequirementId.TENURE_OBSERVED: RequirementText(
        "Bill record found", "has a usable record"
    ),
    RequirementId.REPORT_OUT_DEADLINE: RequirementText(
        "Reported out by the deadline", "reported on time"
    ),
    RequirementId.HEARING_NOTICE: RequirementText(
        "Hearing announced with enough notice", "announced its hearing in time"
    ),
    RequirementId.SUMMARY_POSTED: RequirementText(
        "Plain-language summary posted", "posted a summary"
    ),
    RequirementId.VOTES_POSTED: RequirementText(
        "Committee votes posted", "posted its votes"
    ),
}
