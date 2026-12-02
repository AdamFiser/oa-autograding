"""Kontroly s databází (`db`): na GitHub runneru se MySQL spustí sama, lokálně je potřeba
běžící server a proměnné `OA_MYSQL_HOST`, `OA_MYSQL_PORT`, `OA_MYSQL_USER`, `OA_MYSQL_PASSWORD`."""
import shutil

import pytest

from oa_autograding.checks import _mysql, base
from oa_autograding.checks.base import CheckContext
from oa_autograding.checks.php import _diff
import oa_autograding.checks  # noqa: F401

SCHEMA = """DROP DATABASE IF EXISTS oa_test;
CREATE DATABASE oa_test CHARACTER SET utf8mb4 COLLATE utf8mb4_czech_ci;
USE oa_test;
CREATE TABLE zpravy (id INT AUTO_INCREMENT PRIMARY KEY, text VARCHAR(50) NOT NULL, kdo VARCHAR(20) NULL);
INSERT INTO zpravy (text) VALUES ('první'), ('druhá');
CREATE USER IF NOT EXISTS 'oa_test'@'localhost' IDENTIFIED BY 'oa_heslo';
GRANT SELECT, INSERT, UPDATE, DELETE ON oa_test.* TO 'oa_test'@'localhost';
"""
DB = {"schema": "sql/test.sql", "database": "oa_test", "user": "oa_test", "password": "oa_heslo", "config": "inc/db.php"}

PAGE = """<?php
declare(strict_types=1);
$c = require __DIR__ . '/inc/db.php';
$db = new PDO($c['dsn'], $c['uzivatel'], $c['heslo'], [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION]);
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $db->prepare('INSERT INTO zpravy (text) VALUES (?)')->execute([$_POST['text'] ?? '']);
    header('Location: index.php', true, 303);
    exit;
}
echo 'Zpráv: ' . $db->query('SELECT COUNT(*) FROM zpravy')->fetchColumn();
"""

LIB = """<?php
declare(strict_types=1);
function pripoj(array $c, bool $emulace): PDO {
    return new PDO($c['dsn'], $c['uzivatel'], $c['heslo'], [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC, PDO::ATTR_EMULATE_PREPARES => $emulace]);
}
function proved(PDO $db, string $sql, array $p = []): PDOStatement {
    $s = $db->prepare($sql);
    $s->execute($p);
    return $s;
}
function radek(PDO $db, string $sql, array $p = []): ?array {
    $r = proved($db, $sql, $p)->fetch();
    return $r === false ? null : $r;
}
"""

needs_php = pytest.mark.skipif(shutil.which("php") is None, reason="PHP není nainstalované")


@pytest.fixture(scope="module")
def mysql():
    try:
        _mysql._ensure_server()
    except _mysql.DbError as e:
        pytest.skip(str(e))


def http(repo, **params):
    return base.get("php.http").fn(CheckContext(repo_root=repo.root, file=None), params)


def fn(repo, rel, **params):
    return base.get("php.function").fn(CheckContext.for_file(repo.root, rel), params)


@needs_php
def test_http_fresh_database_and_expect(repo, mysql):
    repo.write("sql/test.sql", SCHEMA)
    repo.write("index.php", PAGE)
    steps = [{"path": "index.php", "expect": {"contains": ["Zpráv: 2"]}},
             {"method": "POST", "path": "index.php", "form": {"text": "O'Brien <b>"}, "expect": {"status": 303}}]
    expect = [{"sql": "SELECT text, kdo FROM zpravy ORDER BY id", "expected": [["první", None], ["druhá", None], ["O'Brien <b>", None]]}]
    ok = http(repo, steps=steps, db=DB, db_expect=expect)
    assert ok.passed, ok.reason
    # každá kontrola začíná ze schématu, vložený řádek z minula tam není
    again = http(repo, steps=steps[:1], db=DB)
    assert again.passed, again.reason
    assert not (repo.root / "inc" / "db.php").exists(), "konfigurace se píše jen do kopie repa"
    bad = http(repo, steps=steps, db=DB, db_expect=[{"sql": "SELECT COUNT(*) FROM zpravy", "expected": [[2]], "label": "počet zpráv"}])
    assert not bad.passed and "počet zpráv" in bad.reason and "'3'" in bad.reason


@needs_php
def test_http_missing_schema(repo, mysql):
    repo.write("index.php", PAGE)
    res = http(repo, steps=[{"path": "index.php"}], db=DB)
    assert not res.passed and "sql/test.sql" in res.reason


@needs_php
def test_function_markers_and_objects(repo, mysql):
    repo.write("sql/test.sql", SCHEMA)
    repo.write("lib.php", LIB)
    pdo = {"PDO": {"ATTR_ERRMODE": "ERRMODE_EXCEPTION", "ATTR_DEFAULT_FETCH_MODE": "FETCH_ASSOC", "ATTR_EMULATE_PREPARES": False}}
    ok = fn(repo, "lib.php", name="pripoj", db=DB, cases=[{"args": ["$dbconfig", False], "expected": pdo}])
    assert ok.passed, ok.reason
    bad = fn(repo, "lib.php", name="pripoj", db=DB, cases=[{"args": ["$dbconfig", True], "expected": pdo}])
    assert not bad.passed and "`PDO.ATTR_EMULATE_PREPARES` hodnotu true" in bad.reason and "pripoj($dbconfig, true)" in bad.reason
    stmt = {"PDOStatement": {"queryString": "SELECT id FROM zpravy WHERE id > ?", "rowCount": 1}}
    assert fn(repo, "lib.php", name="proved", db=DB, cases=[{"args": ["$db", "SELECT id FROM zpravy WHERE id > ?", [1]], "expected": stmt}]).passed
    res = fn(repo, "lib.php", name="radek", db=DB, cases=[
        {"args": ["$db", "SELECT id, text, kdo FROM zpravy WHERE id = ?", [2]], "expected": {"id": 2, "text": "druhá", "kdo": None}},
        {"args": ["$db", "SELECT id FROM zpravy WHERE id = ?", [9]], "expected": None},
    ])
    assert res.passed, res.reason


@needs_php
def test_http_slow_database_start_does_not_eat_timeout(repo, monkeypatch):
    # na runneru první kontrola čeká na start MySQL; limit kroků se počítá až potom
    import time

    def slow_prepare(root, spec):
        time.sleep(1.5)
        return {"dsn": "mysql:host=localhost;dbname=x", "uzivatel": "u", "heslo": "h"}

    monkeypatch.setattr(_mysql, "prepare", slow_prepare)
    repo.write("index.php", "<?php $c = require __DIR__ . '/inc/db.php'; echo 'dsn=' . $c['dsn'];")
    res = http(repo, steps=[{"path": "index.php", "expect": {"contains": ["dsn=mysql:host=localhost"]}}], db=DB, timeout=1)
    assert res.passed, res.reason


def test_diff_finds_first_difference():
    assert _diff({"a": [1, {"b": 2}]}, {"a": [1, {"b": 3}]}) == ("a.1.b", 2, 3)
    assert _diff({"a": 1}, {"a": 1, "b": 2}) == ("b", "(chybí)", 2)
    assert _diff([1], [1, 2]) == ("", [1], [1, 2])
    assert _diff({"x": 1}, {"x": 1.0}) is None


def test_file_contains_absent(repo):
    repo.write("index.php", "<?php\n$r = vyberRadky($db, 'SELECT * FROM t WHERE x LIKE ?', [$h]);\n// $f = filterTopics($t, $h);\n")
    ctx = CheckContext.for_file(repo.root, "index.php")
    check = base.get("file.contains").fn
    assert check(ctx, {"text": "like"}).passed
    res = check(ctx, {"text": "LIKE", "absent": ["filterTopics("]})
    assert not res.passed and "řádku 3" in res.reason
