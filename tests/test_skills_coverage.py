import re
from pathlib import Path

import pytest
import yaml

from mros import cli, registry

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "plugins" / "market-research-os" / "skills"
EXPECTED = ["research-protocol", "web-research", "market-definition-and-macro", "industry-analysis", "market-sizing",
            "competitive-analysis", "customer-discovery", "survey-design", "segmentation-and-targeting",
            "pricing-research", "positioning-and-concepts", "experiments-and-validation", "channels-and-gtm",
            "forecasting-and-economics", "decision-and-reporting"]


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    return yaml.safe_load(text.split("---", 2)[1])


def subcommands() -> set[str]:
    parser = cli.build_parser()
    action = next(a for a in parser._actions if a.dest == "command")
    return set(action.choices)


def test_all_fifteen_skills_exist():
    for name in EXPECTED:
        assert (SKILLS / name / "SKILL.md").exists(), name


def test_every_stage_is_served_by_a_skill():
    registry.load.cache_clear()
    stage_ids = set(registry.load().stages)
    assert len(stage_ids) == 23
    covered = set()
    for name in EXPECTED:
        covered |= set(frontmatter(SKILLS / name / "SKILL.md")["metadata"]["stages"])
    assert stage_ids <= covered, sorted(stage_ids - covered)


@pytest.mark.parametrize("name", EXPECTED)
def test_skill_mentions_only_existing_mros_commands(name):
    known = subcommands()
    texts = [(SKILLS / name / "SKILL.md").read_text(encoding="utf-8")]
    texts += [p.read_text(encoding="utf-8") for p in (SKILLS / name).glob("references/*.md")]
    for text in texts:
        for sub in re.findall(r"\bmros\s+([a-z][a-z-]*)", text):
            assert sub in known, f"{name}: 'mros {sub}' is not a CLI command"
