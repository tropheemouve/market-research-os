import json
from pathlib import Path

from mros import calc

FIX = Path(__file__).parent / "fixtures" / "calc"


def run_fixture(name, **overrides):
    data = json.loads((FIX / f"{name}.json").read_text(encoding="utf-8"))
    data.update(overrides)
    return calc.run(name, data, base_dir=FIX)


def run(name, data):
    return calc.run(name, data, base_dir=FIX)
