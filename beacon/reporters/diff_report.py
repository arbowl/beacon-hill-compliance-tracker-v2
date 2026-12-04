"""The ruleset comparison as JSON and as a standalone HTML page."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from html import escape
from importlib.resources import files
from pathlib import Path
from typing import Any
from uuid import UUID

from beacon.domain.evaluation import RequirementResult, RequirementStatus
from beacon.domain.requirements import REQUIREMENT_TEXT, RequirementId
from beacon.evaluator.diff import (
    RequirementChange,
    RequirementDiff,
    Standing,
    TenureDiff,
    summarize,
)

_STATIC = files("beacon.reporters.static")
_STATUS_CLASS = {
    RequirementStatus.MET: "met",
    RequirementStatus.UNMET: "unmet",
    RequirementStatus.PROVISIONAL: "waiting",
}
_CHANGE_TEXT = {
    RequirementChange.ADDED: "Owed only under {candidate}",
    RequirementChange.REMOVED: "Owed only under {base}",
    RequirementChange.STATUS: "Outcome changes",
    RequirementChange.DUE: "Same outcome, different deadline",
    RequirementChange.SAME: "Unchanged",
}


@dataclass(frozen=True)
class RulesetRef:
    """A ruleset as compared: id, version, and whether it was ever adopted."""

    ruleset_id: str
    version: str
    publishable: bool


@dataclass(frozen=True)
class DiffRun:
    """What was compared, when, and by which code and settings."""

    diff_id: UUID
    session: int
    base: RulesetRef
    candidate: RulesetRef
    as_of: datetime
    committees: tuple[str, ...]
    code_version: str
    settings_fingerprint: str


@dataclass(frozen=True)
class DiffInput:
    """A comparison and the committee names to show it with."""

    run: DiffRun
    diffs: Sequence[TenureDiff]
    committee_names: Mapping[str, str]


def _result_json(
    result: RequirementResult | None, explained: bool
) -> dict[str, Any] | None:
    """The outcome, with its derivation when explained. Evidence and clause
    hashes are left to each ruleset's own evaluation reports."""
    if result is None:
        return None
    fields = {"status", "reason", "detail", "due", "completed_on"}
    if explained:
        fields.add("derivation")
    return result.model_dump(mode="json", include=fields)


def _document(report: DiffInput) -> dict[str, Any]:
    run, summary = report.run, summarize(report.diffs)
    return {
        "diff_id": str(run.diff_id),
        "session": run.session,
        "as_of": run.as_of.isoformat(),
        "code_version": run.code_version,
        "settings_fingerprint": run.settings_fingerprint,
        "base": {"id": run.base.ruleset_id, "version": run.base.version},
        "candidate": {"id": run.candidate.ruleset_id, "version": run.candidate.version},
        "committees": list(run.committees),
        "summary": {
            "tenures": summary.tenures,
            "changed": summary.changed,
            "transitions": [
                {"base": b.value, "candidate": c.value, "count": n}
                for (b, c), n in sorted(summary.transitions.items())
            ],
            "requirements": [
                {"requirement_id": r.value, "change": ch.value, "count": n}
                for (r, ch), n in sorted(summary.requirements.items())
            ],
        },
        "tenures": [
            {
                "bill_id": d.bill.bill_id,
                "committee_id": d.committee_id,
                "tenure_id": d.tenure_id,
                "base": d.base_standing.value,
                "candidate": d.candidate_standing.value,
                "changed": d.changed,
                "requirements": [
                    {
                        "requirement_id": r.requirement_id.value,
                        "change": r.change.value,
                        "base": _result_json(r.base, r.change.outcome_changed),
                        "candidate": _result_json(
                            r.candidate, r.change.outcome_changed
                        ),
                    }
                    for r in d.requirements
                ],
            }
            for d in report.diffs
        ],
    }


def _long(moment: datetime) -> str:
    return f"{moment:%B} {moment.day}, {moment.year}"


def _title(requirement_id: RequirementId) -> str:
    return escape(REQUIREMENT_TEXT[requirement_id].title)


def _change_text(change: RequirementChange, run: DiffRun) -> str:
    return _CHANGE_TEXT[change].format(
        base=run.base.ruleset_id, candidate=run.candidate.ruleset_id
    )


def _side(result: RequirementResult | None, ruleset: str) -> str:
    if result is None:
        return (
            f'<div class="req"><div class="head">{escape(ruleset)}</div>'
            "<p>Not owed.</p></div>"
        )
    steps = "".join(
        f"<li>{escape(s.description)}"
        + (f' <span class="cite">({escape(str(s.clause))})</span>' if s.clause else "")
        + "</li>"
        for s in result.derivation
    )
    due = f" Due {result.due}." if result.due else ""
    reason = f" ({result.reason.value.replace('_', ' ')})" if result.reason else ""
    return (
        f'<div class="req {_STATUS_CLASS[result.status]}">'
        f'<div class="head">{escape(ruleset)}: <span class="verdict">'
        f"{result.status.value}{escape(reason)}</span></div>"
        f"<p>{escape(result.detail)}.{escape(due)}</p>"
        f'<details><summary>How it was worked out</summary><ol class="steps">{steps}'
        "</ol></details></div>"
    )


def _requirement(r: RequirementDiff, run: DiffRun) -> str:
    return (
        f"<h4>{_title(r.requirement_id)}: {escape(_change_text(r.change, run))}</h4>"
        '<div class="pair">'
        f"{_side(r.base, run.base.ruleset_id)}"
        f"{_side(r.candidate, run.candidate.ruleset_id)}</div>"
    )


def _tenure(d: TenureDiff, run: DiffRun, names: Mapping[str, str]) -> str:
    moved = f"{d.base_standing.value} to {d.candidate_standing.value}"
    bill = f"{d.bill.bill_id[0]}.{d.bill.bill_id[1:]}"
    committee = names.get(d.committee_id, d.committee_id)
    search = escape(f"{d.bill.bill_id} {d.committee_id} {committee}".lower())
    changed = "".join(
        _requirement(r, run) for r in d.requirements if r.change.outcome_changed
    )
    return (
        f'<article class="bill" data-label="{escape(moved)}" data-search="{search}">'
        f"<h3>{escape(bill)}, {escape(committee)}</h3>"
        f'<div><span class="status {d.candidate_standing.value}">{escape(moved)}'
        f'</span></div><div class="cite">Tenure {escape(d.tenure_id)}</div>'
        f"{changed}</article>"
    )


def _projection_note(ref: RulesetRef) -> str:
    if ref.publishable:
        return ""
    return (
        f'<p class="warn">{escape(ref.ruleset_id)} is not an adopted ruleset: its '
        "results show how these records would fare under it.</p>"
    )


def _html(report: DiffInput) -> str:
    run, summary = report.run, summarize(report.diffs)
    base, candidate = run.base, run.candidate
    standings = [s for s in Standing if any(s in pair for pair in summary.transitions)]
    matrix = (
        "<tr><th></th>"
        + "".join(f"<th>{s.value}</th>" for s in standings)
        + "</tr>"
        + "".join(
            f"<tr><th>{b.value}</th>"
            + "".join(
                f"<td>{summary.transitions[(b, c)] or ''}</td>" for c in standings
            )
            + "</tr>"
            for b in standings
        )
    )
    kinds = list(RequirementChange)
    ids = sorted({r for r, _ in summary.requirements})
    by_requirement = (
        "<tr><th>Requirement</th>"
        + "".join(f"<th>{escape(_change_text(k, run))}</th>" for k in kinds)
        + "</tr>"
        + "".join(
            f"<tr><td>{_title(r)}</td>"
            + "".join(f"<td>{summary.requirements[(r, k)] or ''}</td>" for k in kinds)
            + "</tr>"
            for r in ids
        )
    )
    changed = [d for d in report.diffs if d.changed]
    moves = sorted(
        {f"{d.base_standing.value} to {d.candidate_standing.value}" for d in changed}
    )
    options = "".join(f"<option>{escape(m)}</option>" for m in moves)
    body = "".join(_tenure(d, run, report.committee_names) for d in changed)
    title = (
        f"{base.ruleset_id} v{base.version} vs "
        f"{candidate.ruleset_id} v{candidate.version}"
    )
    css = _STATIC.joinpath("audit.css").read_text(encoding="utf-8")
    script = _STATIC.joinpath("audit.js").read_text(encoding="utf-8")
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Ruleset comparison: {escape(title)}</title><style>{css}"
        ".pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}"
        ".pair .req{margin:0}h4{margin:14px 0 6px;font-size:15px}"
        "</style></head><body>"
        f'<div class="wrap"><header><div class="kicker">Ruleset comparison</div>'
        f"<h1>{escape(title)}</h1>"
        f'<div class="meta">Session {run.session}. As of {escape(_long(run.as_of))}. '
        f"{len(run.committees)} committees. Comparison {escape(str(run.diff_id))}, "
        f"code {escape(run.code_version)}.</div>"
        f"{_projection_note(base)}{_projection_note(candidate)}</header>"
        f'<div class="counts"><div class="count"><div class="n">{summary.tenures}'
        f'</div>Referrals compared</div><div class="count"><div class="n">'
        f"{summary.changed}</div>Outcome changed</div></div>"
        f'<h2>Where referrals land</h2><p class="meta">Rows: standing under '
        f"{escape(base.ruleset_id)}. Columns: standing under "
        f"{escape(candidate.ruleset_id)}.</p>"
        f'<table class="rules">{matrix}</table>'
        "<h2>Requirement by requirement</h2>"
        f'<table class="rules">{by_requirement}</table>'
        "<h2>Every changed referral</h2>"
        '<div class="controls"><input id="q" type="search" '
        'placeholder="Search bill or committee" aria-label="Search">'
        '<select id="s" aria-label="Change"><option value="">All changes</option>'
        f'{options}</select><span id="shown" class="meta"></span></div>'
        f"{body}<footer>Both rulesets were applied to the same records at the same "
        "moment. A referral is changed when its standing or any requirement's "
        "outcome differs; a moved deadline alone is counted above but not listed. "
        "Every referral is in diff.json."
        f"</footer></div><script>{script}</script></body></html>"
    )


def write_diff(report: DiffInput, out_dir: Path) -> list[Path]:
    """Writes <as-of date>/diff.json and diff.html under out_dir."""
    folder = out_dir / report.run.as_of.date().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    data, page = folder / "diff.json", folder / "diff.html"
    data.write_text(json.dumps(_document(report), indent=2), encoding="utf-8")
    page.write_text(_html(report), encoding="utf-8")
    return [data, page]
