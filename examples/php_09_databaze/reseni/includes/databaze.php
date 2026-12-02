<?php
declare(strict_types=1);

// Knihovna pro práci s databází (přednáška PHP a databáze).
// Funkce nic nevypisují, jen vrací hodnotu.

function pripojDatabazi(array $config): PDO {
    return new PDO($config['dsn'], $config['uzivatel'], $config['heslo'], [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,        // chyba = výjimka
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,   // řádek = asociativní pole
        PDO::ATTR_EMULATE_PREPARES => false,                // dotaz připraví databáze
    ]);
}

// prepare + execute: vrátí objekt s výsledkem
function proved(PDO $db, string $sql, array $parametry = []): PDOStatement {
    $dotaz = $db->prepare($sql);
    $dotaz->execute($parametry);
    return $dotaz;
}

function vyberRadky(PDO $db, string $sql, array $parametry = []): array {
    return proved($db, $sql, $parametry)->fetchAll();
}

function vyberRadek(PDO $db, string $sql, array $parametry = []): ?array {
    $radek = proved($db, $sql, $parametry)->fetch();
    return $radek === false ? null : $radek;          // null = nenalezeno
}

function vyberHodnotu(PDO $db, string $sql, array $parametry = []): mixed {
    return proved($db, $sql, $parametry)->fetchColumn();
}
