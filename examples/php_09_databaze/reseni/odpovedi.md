# Odpovědi — PHP 09: Databáze

## ÚKOL 3 — podvržené hledání

Aplikace ukáže `Nalezeno: 0` a žádnou chybu. Hledaný text jde do databáze jako parametr `?`, takže se hledá doslova název obsahující `' OR '1'='1`. Kdyby se hodnota vlepila do SQL, uvozovka by ukončila řetězec, podmínka `'1'='1'` by platila vždy a dotaz by vrátil všechna témata.

## ÚKOL 4 — jak je zpráva uložená

V tabulce je zpráva přesně tak, jak ji uživatel napsal: `<b>ahoj</b>`. Escapuje se až při výpisu do HTML, protože data se mohou vypisovat i jinam (e-mail, export, API) a v databázi mají zůstat v původní podobě; escapování při ukládání by je poškodilo (`&lt;b&gt;` a po dalším escapování `&amp;lt;`).
