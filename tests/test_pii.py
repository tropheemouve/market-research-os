import json

from mros import schemas
from mros.checks import pii
from test_checks import check
from test_ingest import TRANSCRIPT, _ws


def test_find_masks_phone_email_and_profiles():
    text = "Звоните +7 (912) 345-67-89 или 8 912 345 67 89\nпочта ivan.petrov@mail.ru\nt.me/ivan_p"
    kinds = [k for _, k, _ in pii.find(text)]
    assert kinds.count("phone") == 2 and "email" in kinds and "profile" in kinds
    assert all("345-67" not in m for _, _, m in pii.find(text))


def test_codes_and_numbers_are_not_pii():
    assert pii.find("Респондент R01 потратил 600 000 ₽ в 2025 году, 12 интервью, 3,5 млн м²") == []


def test_ingest_refuses_pii_and_writes_nothing(run, tmp_path):
    ws = _ws(run, tmp_path)
    f = tmp_path / "t.md"
    f.write_text(TRANSCRIPT + "\nМой телефон +7 912 345-67-89, пишите ivan@mail.ru\n", encoding="utf-8")
    code, _, err = run("ingest", ws, "interview", f, "--segment", "owners", "--date", "2026-12-01",
                       "--respondent", "R01")
    assert code != 0 and "PII_DETECTED" in err and "345-67" not in err
    assert not list((ws / "field" / "interviews").glob("I*.md"))
    assert (ws / "evidence" / "sources.jsonl").read_text(encoding="utf-8") == ""


def test_allow_pii_ingests_and_check_warns(run, tmp_path):
    ws = _ws(run, tmp_path)
    f = tmp_path / "t.md"
    f.write_text(TRANSCRIPT + "\nпочта ivan@mail.ru\n", encoding="utf-8")
    code, _, err = run("ingest", ws, "interview", f, "--segment", "owners", "--date", "2026-12-01",
                       "--respondent", "R01", "--allow-pii")
    assert code == 0, err
    code, out = check(ws, "--only", "pii")
    assert code == 0 and "WARNING PII_DETECTED" in out and "field/interviews/I001.md" in out


def test_learning_card_contract():
    card = {"hypothesis_id": "H07", "believed": "владельцы оставят заявку", "observed": "31 заявка из 1200",
            "metrics": {"Заявки": 31}, "evidence_level": 3, "what_we_learned_ru": "спрос есть",
            "decision_ru": "продолжаем: порог выполнен", "next_action_ru": "тест цены"}
    assert schemas.errors(card, "learning-card") == []
    missing = {k: v for k, v in card.items() if k != "decision_ru"}
    assert any("decision_ru" in e for e in schemas.errors(missing, "learning-card"))


def test_demo_learning_cards_validate():
    from pathlib import Path

    for path in sorted((Path(__file__).resolve().parents[1] / "examples" / "demo-synthetic" / "field"
                        / "experiments").glob("E*.json")):
        assert schemas.errors(json.loads(path.read_text(encoding="utf-8")), "learning-card") == [], path.name
