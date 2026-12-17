from pathlib import Path

KITS = Path(__file__).resolve().parents[1] / "plugins" / "market-research-os" / "methodology" / "templates" / "kits"
EXPECTED = ["research-charter.md", "hypothesis-test-card.md", "learning-card.md", "gate-review.md",
            "interview-guide-problem.md", "interview-guide-expert.md", "screener.md", "survey-ua.md",
            "concept-card.md", "landing-smoke-test.md", "recruiting-plan.md", "field-data-dropbox.md",
            "mystery-shopping.md"]


def read(name):
    return (KITS / name).read_text(encoding="utf-8")


def test_all_kits_exist():
    assert len(EXPECTED) >= 12
    for name in EXPECTED:
        assert (KITS / name).exists(), name


def test_templates_keep_the_methodology_fields():
    assert "Мы правы, если" in read("hypothesis-test-card.md")
    assert "Поэтому мы" in read("learning-card.md")
    assert "Порог из Ф0" in read("gate-review.md")
    charter = read("research-charter.md")
    assert "Kill-критерии" in charter and "Тип входа (Ансофф)" in charter


def test_problem_interview_has_no_hypothetical_buying_question():
    guide = read("interview-guide-problem.md").lower()
    assert "купили бы" not in guide and "would you buy" not in guide
    assert "последний раз" in guide
