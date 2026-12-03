"""Varianty v checks.json: každý žák dostane pevnou variantu podle názvu repa."""
import hashlib
import json
from datetime import datetime, timezone

import pytest

from oa_autograding.checks import base
from oa_autograding.checks.base import CheckResult
from oa_autograding.cli import main as cli_main
from oa_autograding.grade import grade
from oa_autograding.render import GradeEnv, render_release_body
from oa_autograding.result import build_result
from oa_autograding.runner import main as runner_main
from oa_autograding.spec import SpecError, VariantError, parse_spec, resolve_variant

SALT = "test-salt"
T0 = datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc)
IDS = ["A", "B", "C", "D"]


@pytest.fixture(autouse=True)
def fake_types(monkeypatch):
    monkeypatch.setattr(base, "_REGISTRY", {})
    base.register("t.ok", needs_file=False)(lambda c, p: CheckResult(True))
    base.register("t.ko", needs_file=False)(lambda c, p: CheckResult(False, "ne"))
    for key in ("OA_VARIANT", "GITHUB_REPOSITORY"):
        monkeypatch.delenv(key, raising=False)


def data(ok=True):
    """Blok na variantu (A–D) s různým max. skóre a společný nebodovaný blok."""
    tasks = [
        {"id": f"var-{v.lower()}", "name": f"Varianta {v}", "prefix": v, "variant": v, "checks": [
            {"id": str(i), "description": f"{v}{i}", "type": "t.ok" if ok else "t.ko", "points": n}
            for i in range(1, 3)]}
        for n, v in enumerate(IDS, start=1)
    ]
    tasks.append({"id": "spolecne", "name": "Společné", "prefix": "Z", "checks": [
        {"id": "z", "description": "Společný", "type": "t.ok", "points": 0}]})
    return {"schema": "oa-autograding/checks/v1", "title": "Písemka", "variants": {"ids": IDS, "salt": SALT},
            "tasks": tasks}


def expected(repo: str) -> str:
    return IDS[int(hashlib.sha256((SALT + repo.lower()).encode()).hexdigest(), 16) % len(IDS)]


@pytest.mark.parametrize("repo, variant", [
    ("trida-pisemka-zak1", "C"), ("Trida-Pisemka-Zak1", "C"), ("trida-pisemka-zak4", "B"), ("trida-pisemka-zak5", "A"),
])
def test_pick_by_hash(repo, variant):
    spec = parse_spec(data())
    assert expected(repo) == variant  # pevné hodnoty: výpočet se nesmí změnit (varianta.py v šabloně)
    assert spec.variants.pick(repo) == variant
    assert resolve_variant(spec, {"GITHUB_REPOSITORY": f"oa-pva/{repo}"}) == variant


def test_grade_only_own_and_common_blocks(repo):
    spec = parse_spec(data())
    rep = grade(spec, repo.root, "B")
    assert [t.task.id for t in rep.tasks] == ["var-b", "spolecne"]
    assert (rep.score, rep.max_score, rep.passed) == (4, 4, True)
    body = render_release_body(rep, GradeEnv("abc1234", None, None, T0))
    assert body.startswith("Varianta: B\n\n**Automatická kontrola: 4 z 4 bodů**")
    assert "Varianta A" not in body and "### Varianta B" in body


def test_grade_failed_variant(repo):
    rep = grade(parse_spec(data(ok=False)), repo.root, "D")
    assert (rep.score, rep.max_score, rep.passed) == (0, 8, False)
    assert rep.failed_labels == ["D1", "D2"]
    r = build_result(rep, {}, T0)
    assert "variant" not in r  # classroom50/result/v1 nepovoluje další klíče v kořeni
    assert [t["test-name"] for t in r["tests"]] == ["D1 D1", "D2 D2", "Z1 Společný"]


def test_grade_requires_variant(repo):
    with pytest.raises(VariantError):
        grade(parse_spec(data()), repo.root)


def test_without_variants_unchanged(repo):
    d = data()
    del d["variants"]
    for t in d["tasks"]:
        t.pop("variant", None)
    spec = parse_spec(d)
    assert resolve_variant(spec, {"OA_VARIANT": "X"}) is None
    rep = grade(spec, repo.root)
    assert rep.variant is None and rep.max_score == spec.max_points == 20
    assert render_release_body(rep, GradeEnv("abc1234", None, None, T0)).startswith("**Automatická")


def test_resolve_precedence():
    spec = parse_spec(data())
    env = {"GITHUB_REPOSITORY": "oa-pva/trida-pisemka-zak1", "OA_VARIANT": "D"}
    assert resolve_variant(spec, env) == "D"
    assert resolve_variant(spec, env, repo_name="trida-pisemka-zak4") == "B"
    assert resolve_variant(spec, env, variant="A", repo_name="trida-pisemka-zak4") == "A"
    assert resolve_variant(spec, {}, repo_name="oa-pva/trida-pisemka-zak5") == "A"


@pytest.mark.parametrize("kwargs", [{}, {"env": {"GITHUB_REPOSITORY": ""}}, {"env": {"OA_VARIANT": "X"}},
                                    {"variant": "E"}])
def test_resolve_errors(kwargs):
    spec = parse_spec(data())
    with pytest.raises(VariantError):
        resolve_variant(spec, kwargs.pop("env", {}), **kwargs)


@pytest.mark.parametrize("mutate, msg", [
    (lambda d: d.update(variants=["A"]), "variants"),
    (lambda d: d["variants"].update(ids=[]), "variants.ids"),
    (lambda d: d["variants"].update(ids="A"), "variants.ids"),
    (lambda d: d["variants"].update(ids=["A", 1]), "variants.ids"),
    (lambda d: d["variants"].update(ids=["A", "A"]), "duplicit"),
    (lambda d: d["variants"].pop("salt"), "salt"),
    (lambda d: d["variants"].update(salt=5), "salt"),
    (lambda d: d["tasks"][0].update(variant="X"), "není ve variants.ids"),
    (lambda d: d["tasks"][0].update(variant=1), "variant"),
    (lambda d: d.pop("variants"), "vyžaduje v kořeni variants"),
])
def test_invalid(mutate, msg):
    d = data()
    mutate(d)
    with pytest.raises(SpecError, match=msg):
        parse_spec(d)


def write_spec(tmp_path, ok=True):
    p = tmp_path / "checks.json"
    p.write_text(json.dumps(data(ok)), encoding="utf-8")
    return p


def test_cli_variant_and_repo_name(repo, tmp_path, capsys):
    spec = str(write_spec(tmp_path, ok=False))
    assert cli_main(["check", "--spec", spec, "--repo", str(repo.root), "--variant", "C"]) == 1
    out = capsys.readouterr().out
    assert out.startswith("Varianta: C") and "0 z 6 bodů" in out
    assert cli_main(["check", "--spec", spec, "--repo", str(repo.root), "--repo-name", "trida-pisemka-zak5"]) == 1
    assert capsys.readouterr().out.startswith("Varianta: A")


def test_cli_env(repo, tmp_path, capsys, monkeypatch):
    spec = str(write_spec(tmp_path))
    monkeypatch.setenv("GITHUB_REPOSITORY", "oa-pva/trida-pisemka-zak4")
    assert cli_main(["check", "--spec", spec, "--repo", str(repo.root)]) == 0
    assert capsys.readouterr().out.startswith("Varianta: B")
    monkeypatch.setenv("OA_VARIANT", "D")
    assert cli_main(["check", "--spec", spec, "--repo", str(repo.root)]) == 0
    assert capsys.readouterr().out.startswith("Varianta: D")


def test_cli_missing_repo_exit_2(repo, tmp_path, capsys):
    assert cli_main(["check", "--spec", str(write_spec(tmp_path)), "--repo", str(repo.root)]) == 2
    assert "nejde určit variantu" in capsys.readouterr().err


def test_runner_variant(repo, tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    write_spec(bundle)
    root = tmp_path / "zak"
    root.mkdir()
    assert runner_main(bundle, root, {"GITHUB_REPOSITORY": "oa-pva/trida-pisemka-zak4", "GITHUB_SHA": "a1b2c3d"}) == 0
    result = json.loads((root / "result.json").read_text(encoding="utf-8"))
    assert (result["score"], result["max-score"]) == (4, 4) and "variant" not in result
    assert (root / "release-body.md").read_text(encoding="utf-8").startswith("Varianta: B\n")


def test_runner_missing_repo_exit_2(tmp_path, capsys):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    write_spec(bundle)
    assert runner_main(bundle, tmp_path, {}) == 2
    assert "GITHUB_REPOSITORY" in capsys.readouterr().err
    assert not (tmp_path / "result.json").exists()
