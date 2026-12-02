"""Čistá databáze MySQL pro kontroly s parametrem `db` (`php.http`, `php.function`).

`db` = `{"schema": "sql/maturita.sql", "database": "maturita", "user": "maturita",
"password": "maturita", "config": "includes/db.php"}`. Před každou kontrolou se schéma z repa žáka
nahraje klientem `mysql` jako správce serveru — soubor sám databázi smaže a znovu založí, takže
každá kontrola začíná ze stejných dat. `config` (jen `php.http`) je soubor aplikace, do kterého se
zapíše `return ['dsn' => …, 'uzivatel' => …, 'heslo' => …];` (tvar z přednášky PHP a databáze).

Server: `OA_MYSQL_HOST` (`localhost`), `OA_MYSQL_PORT` (`3306`), `OA_MYSQL_USER` (`root`),
`OA_MYSQL_PASSWORD` (`root`) — výchozí hodnoty odpovídají MySQL na GitHub runneru, kde je služba
vypnutá a při první kontrole se spustí (`sudo systemctl start mysql.service`)."""
from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

_started = False


class DbError(Exception):
    """Databázi nejde připravit — chyba prostředí, nebo vadný soubor schématu."""


def _server() -> dict[str, str]:
    return {
        "host": os.environ.get("OA_MYSQL_HOST", "localhost"),
        "port": os.environ.get("OA_MYSQL_PORT", "3306"),
        "user": os.environ.get("OA_MYSQL_USER", "root"),
        "password": os.environ.get("OA_MYSQL_PASSWORD", "root"),
    }


def _client(database: str | None = None) -> tuple[list[str], dict[str, str]]:
    exe = shutil.which("mysql") or shutil.which("mariadb")
    if exe is None:
        raise DbError("Na stroji s kontrolou chybí klient MySQL — chyba prostředí, ne vaše; dejte vědět učiteli.")
    s = _server()
    cmd = [exe, "--default-character-set=utf8mb4", f"--host={s['host']}", f"--port={s['port']}", f"--user={s['user']}"]
    env = {**os.environ}
    if s["password"]:
        env["MYSQL_PWD"] = s["password"]  # heslo mimo příkazovou řádku, klient pak nevaruje
    else:
        env.pop("MYSQL_PWD", None)
    if database:
        cmd.append(database)
    return cmd, env


def _run(sql: str, database: str | None = None, timeout: float = 30) -> subprocess.CompletedProcess[str]:
    cmd, env = _client(database)
    return subprocess.run(cmd + ["--batch", "--raw", "--skip-column-names"], input=sql, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=env, timeout=timeout)


def _ensure_server() -> None:
    global _started
    if _started:
        return
    if _run("SELECT 1;").returncode != 0 and os.environ.get("GITHUB_ACTIONS") == "true":
        subprocess.run(["sudo", "systemctl", "start", "mysql.service"], capture_output=True, timeout=120)
        deadline = time.monotonic() + 60
        while _run("SELECT 1;").returncode != 0 and time.monotonic() < deadline:
            time.sleep(1)
    probe = _run("SELECT 1;")
    if probe.returncode != 0:
        first = (probe.stderr.strip().splitlines() or ["neznámá chyba"])[0]
        raise DbError(f"Databázový server pro kontrolu neběží (`{first}`) — chyba prostředí, ne vaše; dejte vědět učiteli.")
    _started = True


def prepare(repo_root: Path, spec: dict[str, Any]) -> dict[str, str]:
    """Nahraje schéma a vrátí konfiguraci aplikace (`dsn`, `uzivatel`, `heslo`)."""
    schema = repo_root / str(spec.get("schema", ""))
    if not spec.get("schema") or not schema.is_file():
        raise DbError(f"Chybí soubor se schématem databáze `{spec.get('schema')}` — vraťte ho ze zadání.")
    _ensure_server()
    load = _run(schema.read_text(encoding="utf-8-sig"), timeout=60)
    if load.returncode != 0:
        first = (load.stderr.strip().splitlines() or ["neznámá chyba"])[0]
        raise DbError(f"Soubor `{spec['schema']}` nejde nahrát do databáze (`{first}`) — vraťte ho ze zadání.")
    s = _server()
    port = "" if s["host"] == "localhost" else f";port={s['port']}"  # localhost = socket, port se ignoruje
    return {
        "dsn": f"mysql:host={s['host']}{port};dbname={spec['database']};charset=utf8mb4",
        "uzivatel": str(spec["user"]),
        "heslo": str(spec["password"]),
    }


def write_config(root: Path, spec: dict[str, Any], config: dict[str, str]) -> None:
    """Zapíše konfiguraci do souboru aplikace (`config`), který žák nemá v repu (je v `.gitignore`)."""
    if not spec.get("config"):
        return
    target = root / str(spec["config"])
    target.parent.mkdir(parents=True, exist_ok=True)
    items = "".join(f"    '{k}' => '{v.replace(chr(92), chr(92) * 2).replace(chr(39), chr(92) + chr(39))}',\n"
                    for k, v in config.items())
    target.write_text(f"<?php\n// zapsala automatická kontrola\nreturn [\n{items}];\n", encoding="utf-8")


def query(spec: dict[str, Any], sql: str) -> list[list[str]]:
    """Řádky výsledku jako seznam textů (`NULL` jako `None`), dotaz běží jako správce serveru."""
    res = _run(sql, database=str(spec["database"]))
    if res.returncode != 0:
        first = (res.stderr.strip().splitlines() or ["neznámá chyba"])[0]
        raise DbError(f"Kontrolní dotaz `{sql}` skončil chybou `{first}` — je tabulka v databázi?")
    rows = [line.split("\t") for line in res.stdout.splitlines()]
    return [[None if v == "NULL" else v for v in row] for row in rows]
