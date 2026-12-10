import pytest

from oa_autograding.checks import base
from oa_autograding.checks.base import CheckContext
import oa_autograding.checks  # noqa: F401


def check(repo, type_name, src, **params):
    repo.write("r.py", src)
    return base.get(type_name).fn(CheckContext.for_file(repo.root, "r.py"), params)


def test_eval_type_strict(repo):
    src = 'data = [{"obrat": "5"}]\n'
    res = check(repo, "py.eval", src, expr='data[0]["obrat"]', expected=5)
    assert not res.passed and "'5' (str)" in res.reason and "5 (int)" in res.reason
    assert check(repo, "py.eval", 'x = 5.0\n', expr="x", expected=5).passed
    assert not check(repo, "py.eval", 'x = 1\n', expr="x", expected=True).passed


def test_eval_survives_crash_later_in_program(repo):
    src = 'data = [1, "2"]\nprint(sum(data))\n'
    res = check(repo, "py.eval", src, expr="data[1]", expected=2)
    assert not res.passed and "TypeError" in res.reason and "řádek 2" in res.reason
    assert check(repo, "py.eval", src, expr="data[0]", expected=1).passed


def test_eval_input_and_syntax_error(repo):
    assert check(repo, "py.eval", 'x = 3\ny = input()\n', expr="x", expected=3).passed
    res = check(repo, "py.eval", "x = (\n", expr="x", expected=3)
    assert not res.passed and "syntaktickou" in res.reason


def test_eval_timeout(repo):
    res = check(repo, "py.eval", "while True: pass\n", expr="1", expected=1, timeout=1)
    assert not res.passed and "neskončil" in res.reason


CASES = [{"args": [{"a": 1, "b": 2}], "expected": 3}, {"args": [{"a": 1}], "expected": 1}]


def test_function_found_by_behaviour(repo):
    src = "def jina(x):\n    return 0\n\ndef soucet(d):\n    return d['a'] + d.get('b', 0)\n"
    res = check(repo, "py.function", src, cases=CASES)
    assert res.passed and "soucet" in res.details


def test_function_kwargs_from_dict(repo):
    src = "def soucet(a, b=0):\n    print('ladim')\n    return a + b\n"
    assert check(repo, "py.function", src, cases=CASES).passed


def test_function_reports_nearest(repo):
    src = "def soucet(d):\n    return str(d['a'] + d['b'])\n"
    res = check(repo, "py.function", src, cases=CASES)
    assert not res.passed and "'3' (str)" in res.reason and "3 (int)" in res.reason


def test_function_none_or_error(repo):
    assert "není žádná funkce" in check(repo, "py.function", "x = 1\n", cases=CASES).reason
    res = check(repo, "py.function", "def soucet(d):\n    return d['a'] + d['b']\n", cases=CASES)
    assert not res.passed and "KeyError" in res.reason


def test_function_does_not_mutate_between_cases(repo):
    src = "def f(d):\n    d['a'] += 1\n    return d['a']\n"
    cases = [{"args": [{"a": 1}], "expected": 2}, {"args": [{"a": 1}], "expected": 2}]
    assert check(repo, "py.function", src, cases=cases).passed


@pytest.mark.parametrize("construct, yes, no", [
    ("for", "for x in y: pass", "while 0: pass"),
    ("fstring", 'print(f"{x}")', 'print("x")'),
    ("dict-lookup", 'b = {"a": 3, "b": 2}', 'z = {"nazev": "A", "obrat": 5}'),
    ("in-collection", 'x in ("CZ", "SK")', "x in y"),
    ("dict-get-default", 'd.get("k", False)', 'd.get("k")'),
    ("default-param", "def f(x=False): pass", "def f(x): pass"),
    ("sort-key", "sorted(s, key=len, reverse=True)", "sorted(s)"),
])
def test_uses(repo, construct, yes, no):
    assert check(repo, "py.uses", yes + "\n", any_of=[construct]).passed
    res = check(repo, "py.uses", no + "\n", any_of=[construct])
    assert not res.passed and "V kódu není" in res.reason


def test_uses_invalid_param(repo):
    assert "checks.json" in check(repo, "py.uses", "x = 1\n", any_of=["zzz"]).reason


def test_file_contains(repo):
    src = "x = 1  # OPRAVA: typ\ny = 2  #oprava: překlep\n"
    assert check(repo, "file.contains", src, text="# OPRAVA:", min_count=2).passed
    res = check(repo, "file.contains", src, text="# OPRAVA:", min_count=5)
    assert not res.passed and "2 řádcích" in res.reason


def test_relative_repo_root(repo, monkeypatch):
    repo.write("r.py", "x = 5\n")
    monkeypatch.chdir(repo.root.parent)
    rel = repo.root.relative_to(repo.root.parent)
    res = base.get("py.eval").fn(CheckContext.for_file(rel, "r.py"), {"expr": "x", "expected": 5})
    assert res.passed, res.reason


def test_function_stdout(repo):
    src = "def pozdrav(n):\n    for _ in range(n):\n        print('Ahoj')\n"
    cases = [{"args": [2], "expected": None, "stdout": "Ahoj\nAhoj\n"}, {"args": [0], "expected": None, "stdout": ""}]
    assert check(repo, "py.function", src, cases=cases, name="pozdrav").passed
    res = check(repo, "py.function", "def pozdrav(n):\n    print('Ahoj')\n", cases=cases, name="pozdrav")
    assert not res.passed and "vypsala 'Ahoj\\n'," in res.reason and "'Ahoj\\nAhoj\\n'" in res.reason


def test_function_args_after(repo):
    cases = [{"args": [["a"], "b"], "expected": None, "args_after": [["a", "b"], "b"]}]
    src = "def pridej(s, x):\n    if x not in s:\n        s.append(x)\n"
    assert check(repo, "py.function", src, cases=cases).passed
    res = check(repo, "py.function", "def pridej(s, x):\n    s = s + [x]\n", cases=cases)
    assert not res.passed and "argumenty po zavolání" in res.reason and "[['a'], 'b']" in res.reason


def test_function_cases_share_default_value(repo):
    # Případy běží za sebou nad stejnou funkcí, takže past s měnitelnou výchozí hodnotou se projeví.
    cases = [{"args": ["a"], "expected": ["a"]}, {"args": ["b"], "expected": ["b"]}]
    assert not check(repo, "py.function", "def f(x, s=[]):\n    s.append(x)\n    return s\n", cases=cases).passed
    ok = "def f(x, s=None):\n    if s is None:\n        s = []\n    s.append(x)\n    return s\n"
    assert check(repo, "py.function", ok, cases=cases).passed


def test_signature_annotations(repo):
    ok = "def f(a: int, b: str = 'x') -> int:\n    return a\n\ndef g() -> None:\n    pass\n"
    assert check(repo, "py.signature", ok).passed
    res = check(repo, "py.signature", ok + "\ndef h(a, b: int):\n    return a\n")
    assert not res.passed and "`h` (řádek 7)" in res.reason and "`a`" in res.reason and "-> …" in res.reason
    assert "žádná funkce" in check(repo, "py.signature", "x = 1\n").reason


def test_signature_named_docstring(repo):
    src = 'def f(n):\n    """Vrátí n."""\n    return n\n\ndef g(n):\n    return n\n'
    assert check(repo, "py.signature", src, name="f", annotations=False, docstring=True).passed
    res = check(repo, "py.signature", src, name="g", annotations=False, docstring=True)
    assert not res.passed and "docstring" in res.reason
    assert "není funkce `zz`" in check(repo, "py.signature", src, name="zz").reason
    assert not check(repo, "py.signature", "def f(:\n").passed


def test_uses_module_docstring(repo):
    assert check(repo, "py.uses", '"""Výpočty cen."""\nx = 1\n', any_of=["module-docstring"]).passed
    assert not check(repo, "py.uses", "# Výpočty cen\nx = 1\n", any_of=["module-docstring"]).passed


def test_uses_main_guard(repo):
    ok = 'def main() -> None:\n    pass\n\nif __name__ == "__main__":\n    main()\n'
    assert check(repo, "py.uses", ok, any_of=["main-guard"]).passed
    assert check(repo, "py.uses", ok.replace('__name__ == "__main__"', '"__main__" == __name__'),
                 any_of=["main-guard"]).passed
    assert not check(repo, "py.uses", ok.replace('"__main__"', '"main"'), any_of=["main-guard"]).passed
    assert not check(repo, "py.uses", ok.replace("    main()", "    main"), any_of=["main-guard"]).passed
    assert not check(repo, "py.uses", "def main() -> None:\n    pass\n\nmain()\n", any_of=["main-guard"]).passed


@pytest.mark.parametrize("src, params, ok", [
    ("import math\n", {"module": "math"}, True),
    ("import math as m\n", {"module": "math"}, True),
    ("from math import ceil\n", {"module": "math"}, False),
    ("import statistics as stat\n", {"module": "statistics", "alias": "stat"}, True),
    ("import statistics\n", {"module": "statistics", "alias": "stat"}, False),
    ("from random import choice, randint\n", {"module": "random", "names": ["choice"]}, True),
    ("import random\n", {"module": "random", "names": ["choice"]}, False),
    ("from math import sqrt as odmocnina\n", {"module": "math", "names": ["sqrt"], "alias": "odmocnina"}, True),
    ("from math import sqrt\n", {"module": "math", "names": ["sqrt"], "alias": "odmocnina"}, False),
    ("from obchod.doprava import cenaDopravy\n", {"module": "obchod.doprava", "names": ["cenaDopravy"]}, True),
    ("import math\nfrom os import *\n", {"module": "math"}, False),
])
def test_imports(repo, src, params, ok):
    assert check(repo, "py.imports", src, **params).passed is ok


def test_imports_messages(repo):
    assert "from os import *" in check(repo, "py.imports", "from os import *\n", module="os").reason
    assert "`import statistics as stat`" in check(repo, "py.imports", "x = 1\n", module="statistics", alias="stat").reason
    assert "checks.json" in check(repo, "py.imports", "x = 1\n").reason


def test_function_raises(repo):
    cases = [{"args": [5], "expected": 5}, {"args": [-1], "raises": "ValueError"}]
    src = "def over(x):\n    if x < 0:\n        raise ValueError('záporné')\n    return x\n"
    assert check(repo, "py.function", src, cases=cases).passed
    # Projde i potomek očekávané výjimky.
    sub = "class Chyba(ValueError):\n    pass\n\ndef over(x):\n    if x < 0:\n        raise Chyba()\n    return x\n"
    assert check(repo, "py.function", sub, cases=cases, name="over").passed
    res = check(repo, "py.function", "def over(x):\n    return x\n", cases=cases)
    assert not res.passed and "vrátila -1 (int)" in res.reason and "výjimka `ValueError`" in res.reason
    res = check(repo, "py.function", "def over(x):\n    if x < 0:\n        raise TypeError('x')\n    return x\n", cases=cases)
    assert not res.passed and "skončila chybou TypeError: x" in res.reason


def test_function_stdin(repo):
    cases = [{"args": ["Číslo: "], "stdin": "abc\n12.5\n10\n", "expected": 10}, {"args": ["Číslo: "], "stdin": "-7\n", "expected": -7}]
    src = ("def nacti(vyzva):\n    while True:\n        try:\n            return int(input(vyzva))\n"
           "        except ValueError:\n            print('Znovu')\n")
    assert check(repo, "py.function", src, cases=cases).passed
    res = check(repo, "py.function", "def nacti(vyzva):\n    input(vyzva)\n    return int(input(vyzva))\n", cases=cases)
    assert not res.passed and "uživatel zadal ['abc', '12.5', '10']" in res.reason
    res = check(repo, "py.function", "def nacti(vyzva):\n    while True:\n        x = input(vyzva)\n        if x == '0':\n            return 0\n", cases=cases)
    assert not res.passed and "EOFError" in res.reason and "chtěla víc vstupů" in res.reason
