"""Structure check: required report sections, task coverage table, divergence discussion, chart data files."""

from __future__ import annotations

import re

import yaml

from . import Context


def section(text: str, heading: str) -> str | None:
    m = re.search(rf"^{re.escape(heading)}(?=\s|$).*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def has_heading(text: str, heading: str) -> bool:
    return re.search(rf"^{re.escape(heading)}(?=\s|$)", text, re.M) is not None


def coverage_rows(block: str) -> dict[int, str]:
    rows: dict[int, str] = {}
    for line in block.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0].isdigit():
            rows[int(cells[0])] = cells[2].split()[0] if cells[2] else ""
    return rows


def check(ctx: Context) -> None:
    spec = ctx.structure
    for unit in ctx.units:
        text = ctx.doc(unit, "report.md")
        loc = f"stages/{unit}/report.md"
        if text is None:
            if ctx.unit_status(unit) in ("GATE_PENDING", "DONE"):
                ctx.error("structure", "MISSING_REPORT", loc, f"{unit} is {ctx.unit_status(unit)} but has no report")
            continue
        for heading in spec["required_sections"] + spec.get("extra_sections", {}).get(unit, []):
            if not has_heading(text, heading):
                ctx.error("structure", "MISSING_SECTION", loc, f"required section «{heading}» is missing")
        block = section(text, spec["coverage_section"])
        tasks = ctx.tasks(unit)
        if block is not None:
            rows = coverage_rows(block)
            for i, task in enumerate(tasks, 1):
                if i not in rows:
                    ctx.error("structure", "TASK_NOT_COVERED", loc, f"task {i} has no coverage row: {task[:70]}")
                elif rows[i] not in spec["coverage_statuses"]:
                    ctx.error("structure", "BAD_COVERAGE_STATUS", loc,
                              f"task {i} status «{rows[i]}» not in {spec['coverage_statuses']}")
        for calc in ctx.unit_calcs(unit, "triangulate"):
            flag = (calc["result"] or {}).get("flag")
            if flag in ("CHECK", "DIVERGENT") and not has_heading(text, spec["divergence_section"]):
                ctx.error("structure", "DIVERGENCE_NOT_DISCUSSED", loc,
                          f"{calc['calc_id']} triangulation is {flag}; add «{spec['divergence_section']}»")
        for m in re.finditer(r"```chart\s*\n(.*?)```", text, re.S):
            try:
                spec_chart = yaml.safe_load(m.group(1)) or {}
            except yaml.YAMLError as exc:
                ctx.error("structure", "BAD_CHART_DIRECTIVE", loc, f"chart block is not YAML: {exc}")
                continue
            data = spec_chart.get("data") if isinstance(spec_chart, dict) else None
            if isinstance(data, str) and not (ctx.ws.stage_dir(unit) / data).exists():
                ctx.error("structure", "CHART_DATA_MISSING", loc, f"chart data file {data} not found")


def check_summary(ctx: Context) -> None:
    """stages/<unit>/summary.json feeds the artifact header: schema-valid and every ref resolves."""
    import json

    from .. import schemas

    for unit in ctx.units:
        path = ctx.ws.stage_dir(unit) / "summary.json"
        loc = f"stages/{unit}/summary.json"
        if not path.exists():
            if ctx.unit_status(unit) in ("GATE_PENDING", "DONE") and ctx.doc(unit, "report.md") is not None:
                ctx.warn("structure", "SUMMARY_MISSING", loc,
                         f"{unit} has a report but no summary.json; the artifact falls back to «Вывод»")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            ctx.error("structure", "SUMMARY_INVALID", loc, f"not JSON: {exc.msg}")
            continue
        errs = schemas.errors(data, "phase-summary")
        if errs:
            ctx.error("structure", "SUMMARY_INVALID", loc, errs[0])
            continue
        for item in data["headline_numbers"]:
            ref = item["ref"]
            known = ctx.claims if ref.startswith("C") else ctx.calcs
            if ref not in known or (ref.startswith("C") and known[ref]["status"] != "active"):
                ctx.error("structure", "SUMMARY_REF_UNRESOLVED", loc, f"{ref} is not an active claim or a calc")
