"""Swapping the configured ruleset over the same data keeps outputs apart."""

import json
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from beacon.adapters.blobs import FileBlobStore
from beacon.adapters.clock import FixedClock
from beacon.adapters.fetchers import FixtureFetcher
from beacon.adapters.site_push import PushError
from beacon.adapters.sqlite_store import SqliteStore
from beacon.config import Settings
from beacon.orchestrator import runner
from beacon.orchestrator.diff import DiffError, DiffRequest, run_diff
from beacon.orchestrator.runner import RunRequest
from beacon.orchestrator.stages import Context
from beacon.reporters.site_bundle import BUNDLE_SUFFIX
from tests.conftest import RULES_ROOT
from tests.orchestrator.test_pipeline import AS_OF, BASE, fixture_pages


def _settings(data_dir: Path, ruleset: str) -> Settings:
    return Settings(
        data_dir=data_dir,
        base_url=BASE,
        committees=("J19",),
        ruleset=ruleset,
        rules_dir=RULES_ROOT,
    )


def _execute(settings: Settings, plan: str) -> list[Path]:
    clock = FixedClock(AS_OF)
    store = SqliteStore(settings.db_path)
    ctx = Context(
        settings=settings,
        store=store,
        blobs=FileBlobStore(settings.blob_dir),
        fetcher=FixtureFetcher(clock, fixture_pages()),
        clock=clock,
        clauses=settings.rules.load_clauses(settings.rules_dir),
    )
    try:
        return runner.execute(ctx, RunRequest(plan=plan))
    finally:
        store.close()


@dataclass(frozen=True)
class Switched:
    """One data directory run under s194, then re-evaluated under demo."""

    root: Path
    written: dict[str, list[Path]]


@pytest.fixture(scope="module")
def switched(tmp_path_factory: pytest.TempPathFactory) -> Switched:
    root = tmp_path_factory.mktemp("switch")
    s194 = _execute(_settings(root, "s194"), "mvp")
    demo = _execute(_settings(root, "demo"), "offline")
    return Switched(root, {"s194": s194, "demo": demo})


def test_each_ruleset_reports_under_its_own_folder(switched: Switched):
    for ruleset, written in switched.written.items():
        folder = switched.root / "reports" / "194" / ruleset
        assert written
        assert all(p.is_relative_to(folder) for p in written)


def test_only_the_publishable_ruleset_writes_site_bundles(switched: Switched):
    assert any(p.name.endswith(BUNDLE_SUFFIX) for p in switched.written["s194"])
    assert not any(p.name.endswith(BUNDLE_SUFFIX) for p in switched.written["demo"])


def test_both_runs_are_kept(switched: Switched):
    store = SqliteStore(switched.root / "beacon.db")
    try:
        runs = {
            r: store.evaluations.latest_run(194, "J19", r) for r in ("s194", "demo")
        }
    finally:
        store.close()
    assert None not in runs.values()
    assert runs["s194"] != runs["demo"]


def test_push_refuses_an_unpublishable_ruleset(tmp_path: Path):
    def unreachable(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"pushed to {request.url}")

    client = httpx.Client(transport=httpx.MockTransport(unreachable))
    with pytest.raises(PushError, match="demo is not publishable"):
        runner.push(_settings(tmp_path, "demo"), client)


@pytest.mark.parametrize(
    ("ruleset", "session", "message"),
    [("s195", 194, "Unknown ruleset 's195'"), ("s194", 195, "not 195")],
)
def test_settings_refuse_a_ruleset_that_cannot_apply(ruleset, session, message):
    with pytest.raises(ValidationError, match=message):
        Settings(ruleset=ruleset, session=session)


def test_diff_matches_the_pipeline_and_leaves_the_store_alone(switched: Switched):
    settings = _settings(switched.root, "s194")
    store = SqliteStore(settings.db_path)
    try:
        runs_before = len(store.runs.recent(1000))
        stored = store.evaluations.latest_run(194, "J19", "s194")
        assert stored is not None
        labels = {e.tenure_id: e.label.value for e in store.evaluations.for_run(stored)}
    finally:
        store.close()
    written = run_diff(settings, DiffRequest("s194", "demo"), FixedClock(AS_OF))
    folder = switched.root / "reports" / "194" / "diffs" / "s194..demo"
    assert sorted(p.name for p in written) == ["diff.html", "diff.json"]
    assert all(p.is_relative_to(folder) for p in written)
    document = json.loads(written[0].read_text(encoding="utf-8"))
    assert (document["base"]["id"], document["candidate"]["id"]) == ("s194", "demo")
    evaluated = {
        t["tenure_id"]: t["base"]
        for t in document["tenures"]
        if t["base"] != "Owes nothing"
    }
    assert evaluated == labels
    store = SqliteStore(settings.db_path)
    try:
        assert len(store.runs.recent(1000)) == runs_before
    finally:
        store.close()


def test_diff_refuses_a_ruleset_against_itself(tmp_path: Path):
    with pytest.raises(DiffError, match="different ruleset"):
        run_diff(
            _settings(tmp_path, "s194"), DiffRequest("s194", "s194"), FixedClock(AS_OF)
        )
