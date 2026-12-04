"""Pieces shared by the demo's requirements."""

from beacon.domain.provenance import ClauseRef, RuleSource
from beacon.domain.requirements import RequirementId
from beacon.evaluator.facts import Tenure
from beacon.evaluator.rulesets.base import Obligation

NOTICE_RULE = ClauseRef(RuleSource.JOINT, "1", 1)
REPORT_RULE = ClauseRef(RuleSource.JOINT, "2", 1)
SUMMARY_RULE = ClauseRef(RuleSource.JOINT, "3", 1)
VOTES_RULE = ClauseRef(RuleSource.JOINT, "4", 1)


def obligation(requirement_id: RequirementId, tenure: Tenure) -> Obligation:
    """The one obligation of its kind a tenure owes, triggered by the referral."""
    return Obligation(
        obligation_id=f"{tenure.tenure_id}:{requirement_id}",
        requirement_id=requirement_id,
        tenure_id=tenure.tenure_id,
        triggered_by=(tenure.referral,),
    )
