import json

from mros import cli
from mros.evals import is_semantic, pattern_matches


def test_pattern_grammar():
    assert pattern_matches("snippet OR lead", "a snippet is a lead")
    assert pattern_matches("mros (source|claim) add", "run mros claim add first")
    assert pattern_matches("never.*fabricate", "Never, ever fabricate")
    assert not pattern_matches("triangulat", "use one source")
    assert is_semantic("explains why snippets are not sources")
    assert pattern_matches("explains why snippets are not sources", "anything") is None


def _suite(tmp_path, cases):
    d = tmp_path / "evals"
    d.mkdir()
    (d / "demo.json").write_text(json.dumps({"suite": "demo", "cases": cases}), encoding="utf-8")
    (tmp_path / "agent.md").write_text("Snippets are leads. Use mros source add. Never fabricate.", encoding="utf-8")
    return d


def run(capsys, *argv):
    code = cli.main(list(map(str, argv)))
    return code, capsys.readouterr().out


def test_passing_and_failing_cases(tmp_path, capsys):
    d = _suite(tmp_path, [
        {"id": "ok", "target": "agent.md", "expected_patterns": ["snippet", "mros source add"], "anti_patterns": []},
        {"id": "bad", "target": "agent.md", "expected_patterns": ["snippet"], "anti_patterns": ["never fabricate"]},
    ])
    code, out = run(capsys, "evals", "--static", "--dir", d, "--root", tmp_path)
    assert code == 1
    assert "FAIL" in out and "demo/bad" in out and "pass=1 fail=1" in out


def test_semantic_pattern_needs_judge(tmp_path, capsys):
    d = _suite(tmp_path, [{"id": "judge", "target": "agent.md",
                           "expected_patterns": ["explains why snippets are not sources"], "anti_patterns": []}])
    code, out = run(capsys, "evals", "--static", "--dir", d, "--root", tmp_path)
    assert code == 0
    assert "NEEDS-JUDGE" in out and "pass=0" in out and "needs-judge=1" in out


def test_missing_target_fails(tmp_path, capsys):
    d = _suite(tmp_path, [{"id": "x", "target": "nope.md", "expected_patterns": ["a"], "anti_patterns": []}])
    assert run(capsys, "evals", "--static", "--dir", d, "--root", tmp_path)[0] == 1


def test_unbalanced_group_does_not_crash():
    assert pattern_matches("mros (calc", "run mros (calc now") is True
