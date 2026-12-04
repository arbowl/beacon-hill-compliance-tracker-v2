"""Every registered ruleset against its own rule text and the shared vocabulary.

Clauses are addressed by paragraph number, so an edit to a ruleset's rule text
that renumbers paragraphs would cite the wrong text without failing. Each cited
clause is pinned to a prefix of its text hash: a deliberate change to the text
updates the pin after checking every reference still points where it should.
"""

import ast
from pathlib import Path

import pytest

from beacon.domain.requirements import REQUIREMENT_TEXT, RequirementId
from beacon.evaluator import rulesets
from beacon.evaluator.rulesets import registry
from beacon.evaluator.rulesets.base import Ruleset
from tests.conftest import RULES_ROOT

PINNED: dict[str, dict[str, str]] = {
    "s194": {
        "Joint Rule 10 para 1": "5a55eca5fd3b88da",
        "Joint Rule 10 para 2": "2849da790ca25d26",
        "House Rule 27 para 2": "acded00d612f3ec0",
        "House Rule 27 para 3": "aad07f1f39cc6d73",
        "Joint Rule 30 para 1": "e8bca26341d05762",
        "Joint Rule 1D para 4": "f40b0a39c05ba50a",
        "Senate Rule 12 para 2": "fe000420986eb625",
        "House Rule 17A para 15": "12ae89fc9a2f9cb1",
        "House Rule 7B para 1": "704b4142b4c68338",
        "Joint Rule 1C para 3": "0a60f466faae2173",
        "Joint Rule 1D para 14": "6091bb83b34819ae",
        "House Rule 17B para 1": "6fcbd5b3bb18ba7d",
    },
    "demo": {
        "Joint Rule 1 para 1": "2a11583f7b75bc7d",
        "Joint Rule 2 para 1": "56bb3edd5052ef28",
        "Joint Rule 3 para 1": "7487a03b52f2d8ce",
        "Joint Rule 4 para 1": "ed198b1d4145a8ce",
    },
}
PACKAGES = Path(rulesets.__file__).parent


@pytest.mark.parametrize(
    "ruleset", registry.RULESETS.values(), ids=lambda r: r.ruleset_id
)
def test_cited_clauses_match_pinned_text(ruleset: Ruleset):
    index = ruleset.load_clauses(RULES_ROOT)
    cited = {str(c): c for r in ruleset.requirements for c in r.clauses}
    assert set(cited) == set(PINNED[ruleset.ruleset_id])
    hashes = {name: index.get(ref).text_hash[:16] for name, ref in cited.items()}
    assert hashes == PINNED[ruleset.ruleset_id]


def test_registry_keys_are_ruleset_ids():
    assert all(k == r.ruleset_id for k, r in registry.RULESETS.items())


def test_unknown_ruleset_names_the_known_ones():
    with pytest.raises(registry.UnknownRuleset, match=r"known: demo, s194"):
        registry.get("s999")


def test_every_requirement_is_named():
    assert set(REQUIREMENT_TEXT) == set(RequirementId)


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        n.module
        for n in ast.walk(tree)
        if isinstance(n, ast.ImportFrom) and n.module is not None
    } | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}


@pytest.mark.parametrize(
    "package",
    sorted(p.name for p in PACKAGES.iterdir() if (p / "__init__.py").exists()),
)
def test_rulesets_import_no_other_ruleset(package: str):
    others = {
        f"beacon.evaluator.rulesets.{p.name}"
        for p in PACKAGES.iterdir()
        if (p / "__init__.py").exists() and p.name != package
    }
    for path in (PACKAGES / package).glob("*.py"):
        leaked = {m for m in _imports(path) if m.startswith(tuple(others))}
        assert not leaked, f"{path.name} imports {leaked}"
