# oa-autograding

Kontroly cvičení pro [classroom50](https://github.com/foundation50/classroom50)
s českou zpětnou vazbou pro žáky. Na cvičení se píše jediný soubor
`checks.json`; hodnocení běží v runneru classroom50 a výsledek se objeví jako
komentář ve Feedback PR žáka (body po blocích i celkem, očíslované požadavky,
nápověda, historie odevzdání).

## Jak to funguje

1. Žák pushne. Shim `oa.yaml` v jeho repu zavolá runner classroom50.
2. Runner stáhne balík `TRIDA/autograders/SLUG/` (tento `autograder.py` +
   `checks.json`) a spustí ho. Knihovna zapíše `result.json`
   (`classroom50/result/v1`) a `release-body.md` (česky).
3. Runner publikuje Release a stav commitu.
4. Job `feedback` ze shimu vloží/přepíše komentář ve Feedback PR
   (composite akce `feedback-comment`).

## `checks.json`

```json
{
  "schema": "oa-autograding/checks/v1",
  "title": "Cvičení 10: Markdown",
  "docs": "https://oa-scm-syllabus.github.io/scm_prednasky/10_markdown/",
  "tasks": [
    {
      "id": "ukol-a", "name": "Úkol A", "prefix": "A", "file": "project_readme.md",
      "checks": [
        {"id": "headings", "description": "Nadpisy: H1 a další úroveň", "type": "md.headings",
         "levels_any_of": [2, 3], "points": 1, "hint": "Nadpis první úrovně je `# Název`."}
      ]
    }
  ]
}
```

- `tasks` = bloky s vlastním součtem bodů; `prefix` dává číslování `A1, A2…`.
- `points` (výchozí 1) je váha požadavku, `0` = nebodovaný (jen informativní) požadavek; `hint` je pevná nápověda, kontrola
  k ní přidá konkrétní důvod; `docs` je kotva/URL připojená k `docs` z hlavičky.
- `file` bloku je výchozí soubor kontrol, kontrola ho může přepsat.

Typy kontrol: `python -m oa_autograding types`. Parametry každého typu jsou
v docstringu modulu `oa_autograding/checks/*.py`.

### Varianty (písemka)

Každý žák dostane náhodnou, ale pevnou variantu podle názvu svého repa.
Hodnotí se jen bloky jeho varianty a bloky bez `variant` (společné pro všechny);
bloky ostatních variant se nezapočítají ani do maxima.

```json
{
  "schema": "oa-autograding/checks/v1",
  "title": "Písemka",
  "variants": {"ids": ["A", "B", "C", "D"], "salt": "nahodny-retezec"},
  "tasks": [
    {"id": "var-a", "name": "Varianta A", "prefix": "A", "variant": "A", "file": "varianta_a.py", "checks": ["…"]},
    {"id": "var-b", "name": "Varianta B", "prefix": "B", "variant": "B", "file": "varianta_b.py", "checks": ["…"]},
    {"id": "spolecne", "name": "Společný blok", "prefix": "Z", "checks": ["…"]}
  ]
}
```

- Varianta = `ids[int(sha256(salt + repo.lower()).hexdigest(), 16) % len(ids)]`, kde
  `repo` je název repa bez vlastníka. Stejný výpočet dělá `varianta.py` v šabloně
  žáka — vzorec ani `salt` po zveřejnění neměnit.
- Název repa se bere z `GITHUB_REPOSITORY`. Přednost (od nejvyšší): `oa-check check
  --variant X`, `--repo-name NAZEV`, proměnná `OA_VARIANT=X`, `GITHUB_REPOSITORY`.
- Nejde-li variantu určit (chybí název repa, neznámé id), skončí hodnocení
  exit 2 jako chyba infrastruktury, ne nula bodů.
- Release body začíná řádkem `Varianta: X`. Do `result.json` se varianta
  nezapisuje (`classroom50/result/v1` další klíče v kořeni nepovoluje).

## Lokální ověření

```bash
pip install git+https://github.com/adamfiser/oa-autograding@2026.12.2
oa-check check --spec checks.json --repo cesta/k/repu
```
Exit 0 = vše splněno, 1 = něco nesplněno, 2 = neplatný `checks.json` nebo nejde
určit variantu (u cvičení s `variants` přidej `--variant X` nebo `--repo-name NAZEV`).

## Postup pro tvořitele zadání (vzoru cvičení)

Tahle sekce je pro toho, kdo píše nové cvičení (šablonu/vzor) a chce k němu
`checks.json` — ne pro provoz už zavedeného cvičení (tam viz
`oa-ccdev:classroom50-provoz`).

1. **Připrav si dvě verze zadání vedle sebe:** kostru (co dostane žák,
   bez řešení) a vzorové řešení (kostra + splněné požadavky). Bez obou nejde
   `checks.json` ověřit — kostra musí u dotčených požadavků selhat, řešení musí
   dát plný počet bodů. Repo `examples/` v tomhle projektu je vzor téhle
   struktury:
   ```
   examples/scm_10_markdown/
     kostra/           # co dostane žák
     reseni/           # vzorové řešení
     checks.json       # kontroly k tomuto cvičení
   ```
2. **Rozepiš požadavky, které se mají hodnotit,** do `tasks[].checks[]` (viz
   formát výše). Jeden pedagogický požadavek = jedna kontrola: `id` (stabilní,
   používá se v historii), `description` (žákovi, co se kontroluje),
   `points`, `type` a parametry typu, `hint` (pevná nápověda, doplní se
   konkrétním důvodem selhání). Typ vybírej z existujících:
   ```bash
   python -m oa_autograding types
   ```
   Parametry každého typu jsou v docstringu modulu `oa_autograding/checks/*.py`.
   Chybí-li vhodný typ, nepiš `run` s regexem nad Markdownem/kódem žáka —
   přidej nový typ do knihovny (viz „Vývoj" níž) a požádej o nový tag.
3. **Ověř `checks.json` proti oběma verzím:**
   ```bash
   oa-check check --spec checks.json --repo examples/scm_10_markdown/kostra
   oa-check check --spec checks.json --repo examples/scm_10_markdown/reseni
   ```
   Kostra musí u dotčených požadavků skončit nesplněním (exit 1), řešení musí
   dát plný počet bodů (exit 0). Tohle je ten „test" k `checks.json` — žádný
   jiný testovací soubor psát netřeba.
4. **Kam `checks.json` uložit:** `checks.json` (spolu s kostrou/řešením jako
   lokálním důkazem) drž ve svém pracovním repu — do repa se šablonou pro
   žáky (`kostra/`) nepatří, žák ho nemá vidět. Finální umístění je bundle
   v `classroom50`: `TRIDA/autograders/SLUG/checks.json`, viz „Nasazení do
   classroom50" níž — tam ho nasazuje ten, kdo cvičení zavádí do classroom50
   (skill `oa-ccdev:cviceni-autograding`).

### Cvičení, kde se nekontroluje Markdown, ale spouští program žáka

Typy `md.*` čtou statický obsah souboru. Kde se má kontrolovat výstup
spuštěného programu (PHP, Python, …), použij typ `run`
(`oa_autograding/checks/run.py`) — spustí `cmd` v kořeni repa a porovná
`stdout` (`comparison`: `included`/`exact`/`regex`) nebo `exit_code`. Žádný
nový typ kontroly na to psát netřeba.

Příklad — `examples/php_01_promenne/checks.json` (kostra i řešení ve stejném
adresáři, ověřené `oa-check` proti oběma):

```json
{
  "id": "hello", "description": "Vypíše „Ahoj, světe!“", "type": "run",
  "cmd": "php 1_pozdrav.php", "expected": "Ahoj, světe!", "comparison": "included"
}
```

- Víc úkolů v jednom souboru = víc checků se stejným `cmd` (výstup je
  kumulativní) — `expected` u každého musí být substring/regex jedinečný pro
  daný úkol.
- Přesný formát (např. tabulátor, ne mezery) ověříš přes
  `"comparison": "regex"`, např. `"expected": "\\t"`.
- Úkoly typu „napište odpověď do komentáře“ (otevřená otázka, žádný
  kontrolovatelný výstup) `run` nepokryje — necháš bez automatické kontroly,
  hodnotí učitel ručně.
- Runner classroom50 běží na `ubuntu-latest` — PHP i Python tam jsou
  předinstalované, `cmd` nic navíc instalovat nemusí.

### PHP stránka kombinovaná s HTML

Když žák píše PHP přímo do HTML stránky (`index.php` se zadáním v HTML
komentářích), `run` nestačí: surový výstup obsahuje i komentáře se zadáním
a „Očekávaným výstupem“, takže by kontrola prošla už na kostře. Typ
`php.page` (`oa_autograding/checks/php.py`) stránku z `file` vykreslí přes
PHP CLI, **HTML komentáře z výstupu odstraní** a teprve pak porovná.

| Parametr | Význam |
|---|---|
| `expected`, `comparison` | text (`included`, výchozí) nebo `regex`; bez `expected` stačí, že se stránka vykreslí |
| `query` | slovník pro `$_GET`, např. `{"hledat": "  auto  "}` — simuluje `index.php?hledat=…` |
| `no_warnings` | `true` = neprojde stránka, ve které PHP hlásí chybu, varování, upozornění nebo deprecated |
| `source_contains` | seznam textů, které musí být v kódu stránky mimo komentáře (mezery se neporovnávají), např. `["getGreeting("]` — u refaktoringu, kdy kostra už správný výstup dává |
| `timeout` | limit v sekundách (výchozí `10`) |

Chyby PHP jdou mimo výstup stránky (na stderr), takže varování samo nerozbije
porovnání obsahu — hlídá ho samostatný požadavek s `no_warnings`. Stránka,
která skončí fatální chybou nebo chybou syntaxe, neprojde nikdy a žák dostane
první řádek chyby.

Příklad — `examples/php_02_vystup_html/checks.json` (šablona
`oa-pva4-Syllabus/PHP_02_VystupHtml`, 37 požadavků ve dvou blocích
`index.php` / `aboutme.php`; kostra dá 1 bod, řešení 37).
Projekt rozdělený do více souborů (`include`/`require`, šablony v `templates/`)
ukazuje `examples/php_06_include_require/checks.json` (šablona
`oa-pva4-Syllabus/PHP_06_prikazy_include_require`, 35 požadavků v pěti blocích;
kontroly s vlastním `file` míří na `includes/` a `templates/`, kostra dá 3 body,
řešení 35). Na něj navazují `examples/php_04_podminky` (30 požadavků; větve
podmínek se testují přes `query`, např. `{"hour": "4"}`, kostra dá 1 bod) a
`examples/php_05_cykly_pole` (32 požadavků; výstup cyklů přes `php.page`,
použité konstrukce přes `file.contains` / `file.no-marker`, kostra dá 2 body)
— šablony `oa-pva4-Syllabus/PHP_04_Podminky` a `PHP_05_Cykly_Pole`.

### PHP funkce

Typ `php.function` (`oa_autograding/checks/php.py`) načte soubor z `file`
(výstup souboru zahodí), zavolá funkci `name` z kódu se `strict_types`
a výsledek porovná **včetně typu** (`"8"` ≠ `8`; int a float se smí zaměnit).
Žák dostane konkrétní volání: „`getDaysWord(5)` vrátila "dní", očekáváno "dny".“

| Parametr | Význam |
|---|---|
| `name` | název funkce (povinné) |
| `cases` | `[{"args": [...], "expected": …, "label": "…"}]`; `label` nahradí ve zprávě dlouhé argumenty (pole) popisem |
| `typed` | `true` = každý parametr i návratová hodnota musí mít datový typ |
| `calls_itself` | `true` = funkce musí volat sama sebe (rekurze) |
| `timeout` | limit v sekundách (výchozí `10`) |

Funkce, která při volání cokoli vypíše (`echo` místo `return`), neprojde nikdy.
Chybí-li funkce, nebo soubor nejde načíst (chyba syntaxe, dvakrát definovaná
funkce), žák dostane první řádek chyby.

Příklad — `examples/php_07_funkce/checks.json` (šablona
`oa-pva4-Syllabus/PHP_07_Funkce`, 29 požadavků; funkce přes `php.function`,
že stránky dávají stejný výstup a počítají ho funkcí, přes `php.page`
se `source_contains`; kostra dá 0 bodů, řešení 29).

### PHP formuláře: požadavky přes HTTP

Formulář odeslaný metodou POST, session, CSRF token, přesměrování ani nahrání
souboru `php.page` nepokryje — ten stránku jen vykreslí s `$_GET`. Typ
`php.http` (`oa_autograding/checks/php_http.py`) spustí nad **kopií** repa
vestavěný server PHP (`php -S`) a projde kroky jako prohlížeč: cookies
(session) drží mezi kroky, přesměrování nenásleduje, z odpovědi odstraní HTML
komentáře. Chyba PHP (`Fatal error`, nezachycená výjimka) shodí krok vždy.

| Parametr | Význam |
|---|---|
| `steps` | seznam kroků (povinné), viz níže |
| `files` | po posledním kroku: `[{"glob": "uploads/*.png", "min": 1}, {"glob": "uploads/*.php", "max": 0}]` |
| `timeout` | celkový limit v sekundách (výchozí `20`) |

| Klíč kroku | Význam |
|---|---|
| `method`, `path` | `GET` (výchozí) nebo `POST`; cesta smí obsahovat `?…` |
| `query` | slovník do adresy; seznam = opakovaný klíč, pole PHP pište `"znamka[]": ["1", "2"]` |
| `form` | pole formuláře (seznam = opakovaný klíč, `"jmeno[]": "x"` podvrhne pole) |
| `files` | `{"foto": {"fixture": "png", "filename": "foto.jpg", "content_type": "image/jpeg"}}` — fixtures `png`, `png-3mb`, `php`, `text`; formulář jde jako `multipart/form-data` |
| `csrf` | název skrytého pole — hodnota se převezme z předchozí odpovědi; když tam pole není (úkol ještě není hotový), nepošle se |
| `label` | popis kroku pro žáka („Odeslání prázdného formuláře“), jinak `` `POST contact.php` `` |
| `expect` | `status`, `location` (část hlavičky `Location`), `contains`, `not_contains`, `regex` (vzor nebo seznam), `no_warnings` |

Server běží s `display_errors=1`, `output_buffering=4096` (jako vývojové
`php.ini`) a limity uploadu 8 MB / POST 16 MB, aby kontrola velikosti v kódu
žáka dostala i soubor nad 2 MB.

Příklad — `examples/php_08_formulare/checks.json` (šablona
`oa-pva4-Syllabus/PHP_08_Formulare`, 34 požadavků; knihovna `formular.php`
přes `php.function`, vyhledávání, kontaktní formulář s PRG a CSRF a upload
fotky přes `php.http`; kostra dá 0 bodů, řešení 34).

### PHP s databází MySQL

Kontroly `php.http` a `php.function` s parametrem `db` dostanou před každým
spuštěním **čistou databázi**: schéma z repa žáka se nahraje klientem `mysql`
jako správce serveru (soubor sám databázi smaže a založí, takže každá kontrola
začíná ze stejných dat). `php.http` navíc zapíše do kopie repa konfiguraci
aplikace — soubor `config`, který žák v repu nemá (je v `.gitignore`).

```json
"db": {"schema": "sql/maturita.sql", "database": "maturita", "user": "maturita",
       "password": "maturita", "config": "includes/db.php"}
```

| Kde | Parametr | Význam |
|---|---|---|
| `php.http` | `db_expect` | po posledním kroku `[{"sql": "SELECT COUNT(*) FROM messages", "expected": [["8"]], "label": "počet dotazů"}]` — řádky jako seznamy textů, `null` = `NULL` |
| `php.function` | argument `"$db"` / `"$dbconfig"` | nahradí se připojením PDO (výjimky, `FETCH_ASSOC`, bez emulace), resp. polem `['dsn', 'uzivatel', 'heslo']` |
| `php.function` | vrácené `PDO` / `PDOStatement` | porovná se jako `{"PDO": {"ATTR_ERRMODE", "ATTR_DEFAULT_FETCH_MODE", "ATTR_EMULATE_PREPARES"}}` / `{"PDOStatement": {"queryString", "rowCount"}}` |

Server: proměnné `OA_MYSQL_HOST` (`localhost`), `OA_MYSQL_PORT` (`3306`),
`OA_MYSQL_USER` (`root`), `OA_MYSQL_PASSWORD` (`root`). Výchozí hodnoty sedí
na MySQL předinstalovanou na GitHub runneru — tam se vypnutá služba při první
kontrole spustí sama (`sudo systemctl start mysql.service`). Lokálně je potřeba
běžící server a proměnné nastavit; testy s databází se bez něj přeskočí.

Příklad — `examples/php_09_databaze/checks.json` (šablona
`oa-pva4-Syllabus/PHP_09_Databaze`, 23 požadavků; knihovna `databaze.php`
přes `php.function` s `$db`, témata, vyhledávání přes `LIKE ?`, ukládání
dotazů ověřené `db_expect`, výpis a stránkování přes `php.http`; kostra dá
0 bodů, řešení 23).

### Program v Pythonu: datové typy, funkce, techniky

U Pythonu jde hodnotit víc než výstup. Typy `py.*` (`oa_autograding/checks/python.py`)
pracují nad souborem z `file`:

| Typ | Co ověří | Parametry |
|---|---|---|
| `py.eval` | hodnotu výrazu **včetně typu** (`"5"` ≠ `5`, `True` ≠ `1`; int/float zaměnitelné) | `expr`, `expected`, `timeout` |
| `py.function` | že některá funkce ze souboru vrátí pro všechny vstupy očekávané hodnoty (název se neurčuje — hledá se chováním; slovník se zkusí předat i jako `f(**slovnik)`); případ může navíc chtít přesný výpis funkce (`stdout`) a stav pozičních argumentů po zavolání (`args_after`, pro funkce měnící předaný seznam), vstup pro `input()` ve funkci (`stdin`) a místo `expected` vyvolanou výjimku (`raises`, název třídy, projde i potomek). Případy běží za sebou nad toutéž funkcí, takže se projeví i past s měnitelnou výchozí hodnotou | `cases: [{"args": [...], "expected": …, "stdout": "…", "args_after": [...], "stdin": "…", "raises": "ValueError"}]`, `name`, `timeout` |
| `py.signature` | statickou analýzou, že funkce `name` (bez něj všechny funkce v souboru, aspoň jedna) mají typové anotace u všech parametrů i návratový typ, případně docstring | `name`, `annotations` (`true`), `docstring` (`false`) |
| `py.uses` | statickou analýzou (AST), že kód používá aspoň jednu z konstrukcí | `any_of`: `for`, `while`, `def`, `fstring`, `comprehension`, `dict-lookup`, `in-collection`, `dict-get-default`, `default-param`, `sort-key`, `module-docstring`, `main-guard` |
| `py.imports` | statickou analýzou importů: `import module`, s `alias` `import module as alias`, s `names` `from module import …` (s `alias` i alias jména); `from … import *` kdekoli v souboru kontrolu shodí | `module` (povinné), `names`, `alias` |
| `file.contains` | že text (bez ohledu na mezery a velikost písmen) je aspoň na `min_count` řádcích — např. komentáře `# OPRAVA:`; texty z `absent` nesmí být na žádném řádku | `text`, `min_count`, `absent` |

`py.eval` a `py.function` vykonají program v podprocesu po příkazech nejvyšší
úrovně: spadne-li výpis nad neopravenými daty, data a funkce se ohodnotí dál
a žák dostane k důvodu i řádek pádu. Výstup programu se zahazuje, `input()`
dostane prázdný vstup.

Příklad — `examples/py_co_umim_z_pva1/checks.json` (šablona
`oa-pva2-Syllabus/Py_CoUmimzPVA1`, 23 požadavků v blocích data / funkce /
výstupy / techniky; kostra dá 1 bod, řešení 23).
Datové struktury pokrývají `examples/py_03_list` (25 požadavků v pěti
souborech), `examples/py_04_tuple` (14, včetně `run` se `stdin`)
a `examples/py_05_dict` (13) — šablony `oa-pva2-Syllabus/Py_03_DatoveStruktury_List`,
`…_Tuple` a `…_Dictionary`; kostra dá 0 bodů, řešení plný počet.
Funkce pokrývají `examples/py_09_funkce` (šablona `oa-pva2-Syllabus/Py_09_Funkce`, 14 požadavků
za 15 bodů včetně výpisu funkce, změny předaného seznamu a anotací) a
`examples/py_10_funkce_pokrocile` (`…/Py_10_Funkce_pokrocile`, 25 požadavků za 28 bodů v pěti
souborech, mezi nimi past s měnitelnou výchozí hodnotou a rodné číslo); kostra dá 0 bodů, řešení plný počet.
Moduly pokrývá `examples/py_09_moduly` (šablona `oa-pva2-Syllabus/Py_09_Moduly`, 25 bodovaných
požadavků za 26 bodů: vlastní modul s funkcí `main()` a main guardem, balíček, standardní knihovna a importy přes `py.imports`);
kostra dá 0 bodů, řešení plný počet.

### Prostředí bez AI (nebodovaný blok)

Šablony v `OA-PVA2-Syllabus`, `OA-PVA4-Syllabus` a `oa-scm-syllabus` obsahují
`.noai` (vypíná JetBrains AI Assistant a Junie) a `.vscode/settings.json`
(vypíná Copilot, chat a inline návrhy). Nově registrované cvičení k nim přidá
nebodovaný blok — body nemění, žák jen vidí stav. Do cvičení, která žáci už
přijali, ho nepřidávej: jejich repa soubory nemají.

```json
{
  "id": "prostredi-bez-ai",
  "name": "Prostředí bez AI (nebodováno)",
  "prefix": "Z",
  "checks": [
    {"id": "noai", "description": "V kořeni repozitáře je soubor `.noai`",
     "type": "file.exists", "file": ".noai", "points": 0,
     "hint": "Soubor `.noai` je součástí zadání, nemažte ho."},
    {"id": "vscode-settings", "description": "`.vscode/settings.json` je beze změny",
     "type": "file.sha256", "file": ".vscode/settings.json",
     "sha256": "4d1132992b696deeb490f0d54f2ac4fb57b02bfeb65d7894a9b39462a4d07573", "points": 0,
     "hint": "Nastavení editoru je součástí zadání, neupravujte ho."},
    {"id": "bez-ai-souboru", "description": "V repozitáři nejsou konfigurační soubory AI asistentů",
     "type": "file.absent", "points": 0,
     "paths": ["CLAUDE.md", ".claude", "GEMINI.md", ".gemini", "AGENTS.md", ".cursor", ".cursorrules",
               ".windsurfrules", ".github/copilot-instructions.md", ".continue", ".clinerules"],
     "hint": "Cvičení se vypracovává bez AI asistentů."}
  ]
}
```

| Typ | Co ověří | Parametry |
|---|---|---|
| `file.sha256` | soubor z `file` je bajtově shodný s originálem | `sha256` |
| `file.absent` | žádná z cest (soubor ani adresář) v repozitáři není | `paths` |

Hash platí pro `settings.json` se společným obsahem všech šablon (LF). Změní-li
se obsah souboru, přepočítej ho: `git show HEAD:.vscode/settings.json | sha256sum`.

## Vývoj

```bash
pip install -e ".[dev]"
pytest
```
Verze se pinuje tagem v CalVer `RRRR.M.N` (první vydání v září 2026 = `2026.9.0`,
druhé v září `2026.9.1`, první v říjnu `2026.10.0`); starší `v1-rc` zůstává
pro běžící cvičení. Změna kontroly u běžícího cvičení
= nový tag, zvýšení `VERSION` ve stubu, regrade.

## Nasazení do classroom50

Postup ověřený 2026-09-07 na pilotu `oa-pva` / `pva2-1sk-ctvrtek-2026-2027` /
`10-markdown` (šablona `oa-scm-syllabus/scm_10_markdown`).

**Předpoklady:** org s plánem Team/Enterprise (Pages na privátním repu
`classroom50`; na plánu Free padá `Publish Pages` s HTTP 422), token `gh` se
scopes `admin:org, read:org, repo, workflow` (`gh auth refresh -h github.com -s
admin:org,read:org,repo,workflow`; nikdy `gh teacher login` — nahrazuje token),
rozšíření `gh teacher` a `gh student`, šablona označená jako template.

1. **Shim a bundle** — v klonu `ORG/classroom50`:
   ```bash
   sed 's/{{ORG}}/ORG/g' templates/shim.yaml > TRIDA/autograders/oa.yaml
   mkdir -p TRIDA/autograders/SLUG
   cp templates/autograder.py TRIDA/autograders/SLUG/
   cp cesta/k/checks.json    TRIDA/autograders/SLUG/
   python -m oa_autograding check --spec TRIDA/autograders/SLUG/checks.json --repo vzorove-reseni
   git add TRIDA/autograders && git commit -m "feat(TRIDA): shim oa a autograder pro SLUG" && git push
   ```
   Ne přes PowerShell 5.1 (`Get-Content`/`Set-Content` rozbijí UTF-8 a přidají BOM).
   Workflow `Publish Pages` doběhne do ~30 s; ověř
   `curl -sI https://ORG.github.io/classroom50/TRIDA/autograders/oa.yaml` a
   `…/autograders/SLUG.tar.gz` → 200 (v pilotu do 1 min od pushe).
2. **Registrace** (zamknuté, dokud není ověřeno):
   ```bash
   gh teacher assignment add ORG TRIDA SLUG --name "Název" --description "…" \
     --template OWNER/SABLONA --autograder oa --locked
   gh teacher autograder list ORG TRIDA        # očekávej oa.yaml + SLUG/
   ```
   `--autograder oa` vyžaduje, aby `TRIDA/autograders/oa.yaml` už bylo v repu.
3. **Šablona** nesmí obsahovat `.github/` — shim vzniká při přijetí a `.github/`
   šablony se přepisuje při každém `gh student submit`. Změnu šablony mergni
   **před** zkouškou přijetí (accept kopíruje `main` šablony).
4. **Zkouška naostro** pod vlastním účtem (musí být v rosteru třídy):
   ```bash
   gh teacher assignment lock ORG TRIDA SLUG --unlock   # odemknutí = klíč locked zmizí
   gh student accept ORG TRIDA SLUG                     # repo ORG/TRIDA-SLUG-login + Feedback PR
   gh teacher assignment lock ORG TRIDA SLUG
   ```
   Pushni kostru (má selhat) a vzorové řešení (má projít); po každém pushi do
   ~1 min: workflow `Autograde` (joby `grade/*` a `feedback`), Release
   `submit/<čas>-<sha7>`, stavy `classroom50/autograde` a
   `classroom50/feedback-pr`, jeden přepisovaný komentář ve Feedback PR:
   ```bash
   gh api repos/ORG/REPO/issues/1/comments --jq '.[] | select(.body | contains("oa-autograding")) | .body'
   ```
   Dva pushe rychle za sebou: první běh `cancelled`, komentář patří poslednímu commitu.
5. **Další třída se stejným cvičením:** `gh teacher assignment reuse` (stejná org)
   a zkopírovat `TRIDA/autograders/oa.yaml` + `SLUG/` do adresáře druhé třídy.
