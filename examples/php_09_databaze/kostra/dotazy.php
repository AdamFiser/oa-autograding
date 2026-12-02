<?php
declare(strict_types=1);

$config = require __DIR__ . '/includes/config.php';
require_once __DIR__ . '/includes/formular.php';

// --- ÚKOL 1: načtěte knihovnu includes/databaze.php a připojte se k databázi ---

$pageTitle = 'Dotazy';
$activePage = 'dotazy';

// Typy dotazu: hodnota v databázi => popis (stejně jako v contact.php).
$typy = [
    'tema' => 'Výběr tématu',
    'konzultace' => 'Konzultace',
    'odevzdani' => 'Odevzdání práce',
];

// --- ÚKOL 5: načtěte počet dotazů a dotazy od nejnovějšího ---
// --- ÚKOL 7 (bonus): stránkování po 5 dotazech ---

include __DIR__ . '/templates/header.php';
?>

    <div class="mb-8 rounded-2xl border border-gray-200 bg-white p-8 text-center shadow-sm">
      <h1 class="mb-3 text-2xl font-semibold text-gray-800">Dotazy</h1>
      <p class="text-gray-500">Dotazy odeslané přes kontaktní formulář.</p>
      <!-- ÚKOL 5: sem vypište počet dotazů: Celkem dotazů: 7 -->
    </div>

    <div class="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      <!-- ÚKOL 5: seznam dotazů od nejnovějšího (jméno, e-mail, typ, datum a zpráva) -->
      <p class="text-sm text-gray-500">Zatím žádné dotazy.</p>
      <!-- ÚKOL 7 (bonus): odkazy Předchozí strana a Další strana -->
    </div>

<?php include __DIR__ . '/templates/footer.php'; ?>
