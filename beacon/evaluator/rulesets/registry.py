"""Every ruleset the tracker can evaluate under, by id."""

from collections.abc import Mapping
from types import MappingProxyType

from beacon.evaluator.rulesets.base import Ruleset
from beacon.evaluator.rulesets.demo.ruleset import RULESET as DEMO
from beacon.evaluator.rulesets.s194.ruleset import RULESET as S194

RULESETS: Mapping[str, Ruleset] = MappingProxyType(
    {r.ruleset_id: r for r in (S194, DEMO)}
)


class UnknownRuleset(ValueError):
    """No ruleset is registered under the id."""


def get(ruleset_id: str) -> Ruleset:
    """The ruleset registered under ruleset_id. Raises UnknownRuleset."""
    try:
        return RULESETS[ruleset_id]
    except KeyError:
        known = ", ".join(sorted(RULESETS))
        raise UnknownRuleset(
            f"Unknown ruleset {ruleset_id!r}; known: {known}"
        ) from None
