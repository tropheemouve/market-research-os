import re
import subprocess
import sys
from pathlib import Path

import pytest

from mros import registry

SOURCES = Path(__file__).resolve().parents[1] / "docs" / "sources"


def _count_numbered_tasks(path, heading_re):
    """Count top-level numbered items under each '**Задания**' block, keyed by heading id."""
    counts, current, in_tasks = {}, None, False
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(heading_re, line)
        if m:
            current, in_tasks = m.group(1), False
            counts.setdefault(current, 0)
            continue
        if line.startswith("## ") and current is not None and heading_re.startswith("^## "):
            current, in_tasks = None, False
            continue
        if current is None:
            continue
        if line.strip() == "**Задания**":
            in_tasks = True
            continue
        if in_tasks and line.startswith("**"):
            in_tasks = False
        if in_tasks and re.match(r"^\d+\. ", line):
            counts[current] += 1
    return counts


@pytest.fixture(scope="module")
def reg():
    registry.load.cache_clear()
    return registry.load()


def test_registry_files_validate_against_schema():
    assert registry.validate_raw(registry.load_raw()) == []


def test_exact_stage_ids(reg):
    marketing = [s["id"] for s in reg.stages.values() if s["track"] == "marketing"]
    discovery = [s["id"] for s in reg.stages.values() if s["track"] == "discovery"]
    assert marketing == registry.MARKETING_IDS
    assert discovery == registry.DISCOVERY_IDS


def test_exact_phase_and_gate_ids(reg):
    assert [p["id"] for p in reg.phases()] == registry.PHASE_IDS
    assert [p["gate"]["id"] for p in reg.phases()] == registry.GATE_IDS


def test_counts(reg):
    assert registry.counts(reg) == {
        "marketing": 15, "discovery": 8, "e2e_phases": 9, "gates": 9,
        "scorecard_criteria": 10, "evidence_levels": 5,
    }


def test_marketing_task_coverage_matches_source_doc(reg):
    doc = _count_numbered_tasks(SOURCES / "marketing-research-chain.md", r"^### ([A-D]\d+)\. ")
    assert len(doc) == 15
    for short_id, n_tasks in doc.items():
        stage = reg.stage(f"M-{short_id}")
        assert len(stage["tasks"]) == n_tasks, f"M-{short_id}: registry {len(stage['tasks'])} != doc {n_tasks}"


def test_e2e_task_coverage_matches_source_doc(reg):
    doc = _count_numbered_tasks(SOURCES / "end-to-end-research.md", r"^## Фаза (\d)\. ")
    assert len(doc) == 9
    for num, n_tasks in doc.items():
        phase = reg.phase(f"F{num}")
        assert len(phase["tasks"]) == n_tasks, f"F{num}: registry {len(phase['tasks'])} != doc {n_tasks}"


def test_discovery_stages_match_basic_theory_titles(reg):
    text = (SOURCES / "basic-theory.md").read_text(encoding="utf-8")
    for sid in registry.DISCOVERY_IDS:
        title = reg.stage(sid)["title_ru"].split(" (")[0]
        assert title in text, f"{sid} title '{title}' not found in basic-theory.md"


def test_scorecard_weights_sum_to_100(reg):
    assert sum(c["weight"] for c in reg.scorecard["criteria"]) == 100


def test_scorecard_thresholds_and_stop_rules(reg):
    t = reg.scorecard["thresholds"]
    assert t["go"]["min"] == 70 and t["conditional_or_pivot"] == {"min": 50, "max": 69} and t["kill"]["max"] == 49
    assert {r["id"] for r in reg.scorecard["stop_rules"]} == {
        "no_demand_after_f5", "blocking_regulation", "economics_unfixable"}
    criteria = {c["id"] for c in reg.scorecard["criteria"]}
    assert all(r["criterion"] in criteria for r in reg.scorecard["stop_rules"])


def test_all_stage_references_resolve(reg):
    known = set(reg.stages)
    for s in reg.stages.values():
        assert set(s["inputs_from"]) <= known, s["id"]
    for ph in reg.phases():
        assert set(ph["stages"]) <= known, ph["id"]
    tracks = reg.tracks["tracks"]
    assert {s for b in tracks["marketing"]["blocks"] for s in b["stages"]} == set(registry.MARKETING_IDS)
    assert tracks["discovery"]["stages"] == registry.DISCOVERY_IDS


def test_returns_point_backwards(reg):
    returns = {p["id"]: p["returns"]["to"] for p in reg.phases() if "returns" in p}
    assert returns == {"F2": "F1", "F5": "F4"}


def test_validation_catches_broken_reference():
    raw = registry.load_raw()
    raw["tracks"]["tracks"]["e2e"]["phases"][1]["stages"].append("M-Z9")
    problems = registry.validate_raw(raw)
    assert problems, "a reference to an unknown stage must be reported"


def test_validation_catches_bad_weights():
    raw = registry.load_raw()
    raw["scorecard"]["criteria"][0]["weight"] += 1
    assert any("weights sum" in p for p in registry.validate_raw(raw))


def test_show_is_compact_and_mentions_tam(reg):
    lines = registry.show_lines(reg, "M-B5")
    assert len(lines) <= 120
    assert any("TAM" in line for line in lines)


def test_cli_validate_prints_counts():
    out = subprocess.run([sys.executable, "-m", "mros.cli", "registry", "validate"],
                         capture_output=True, text=True, check=True).stdout.strip()
    assert out == "marketing=15 discovery=8 e2e_phases=9 gates=9 scorecard_criteria=10 evidence_levels=5"


PUBLIC_FIELDS = ("public_name_ru", "tagline_ru", "icon", "about_ru", "benefit_ru", "deliverables_ru", "practices",
                 "human_ru")


def test_every_phase_has_a_plain_language_identity(reg):
    names = []
    for ph in reg.phases():
        for field in PUBLIC_FIELDS:
            assert ph.get(field), (ph["id"], field)
        assert len(ph["about_ru"]) >= 120, ph["id"]
        assert len(ph["deliverables_ru"]) >= 3 and len(ph["practices"]) >= 3, ph["id"]
        assert all(p["name"] and p["what_ru"] for p in ph["practices"]), ph["id"]
        assert ph["gate"]["public_name_ru"] and ph["gate"]["question_ru"], ph["id"]
        names.append(ph["public_name_ru"])
    assert len(set(names)) == 9 and names[2] == "Говорим с людьми"


def test_validation_requires_public_name():
    raw = registry.load_raw()
    del raw["tracks"]["tracks"]["e2e"]["phases"][3]["public_name_ru"]
    assert any("public_name_ru" in p for p in registry.validate_raw(raw))


def test_validate_command_fails_without_public_name(tmp_path, monkeypatch, run):
    import shutil

    from mros import paths

    root = tmp_path / "home"
    shutil.copytree(paths.plugin_root() / "methodology", root / "methodology")
    tracks = root / "methodology" / "registry" / "tracks.yaml"
    text = tracks.read_text(encoding="utf-8")
    start = text.index("      - id: F3\n")
    cut = text.index("        public_name_ru:", start)
    end = text.index("\n", cut) + 1
    tracks.write_text(text[:cut] + text[end:], encoding="utf-8")
    monkeypatch.setenv("MROS_HOME", str(root))
    registry.load.cache_clear()
    registry._schema.cache_clear()
    code, out, _ = run("registry", "validate")
    registry.load.cache_clear()
    registry._schema.cache_clear()
    assert code == 1 and "public_name_ru" in out


def test_explain_prints_plain_russian(run):
    code, out, _ = run("explain", "F2")
    assert code == 0
    for piece in ("Говорим с людьми (F2)", "О чём:", "Зачем:", "Что получите:", "Практики:", "Mom Test",
                  "Что делаете вы:", "Контрольная точка 2 (G2)"):
        assert piece in out, piece


def test_explain_all_json_lists_nine(run):
    import json

    code, out, _ = run("explain", "all", "--json")
    items = json.loads(out)
    assert code == 0 and len(items) == 9 and [i["id"] for i in items] == registry.PHASE_IDS
    code, out, _ = run("explain")
    assert out.count("Этап ") >= 9 and "Принимаем решение (F8)" in out


def test_public_name_falls_back_for_stages(reg):
    assert registry.public_name("F1", reg) == "Изучаем рынок по открытым источникам"
    assert registry.public_name("G3", reg) == "Контрольная точка 3"
    assert registry.public_name("M-B5", reg) == reg.stage("M-B5")["title_ru"]
