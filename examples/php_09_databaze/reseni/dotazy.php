<?php
declare(strict_types=1);

$config = require __DIR__ . '/includes/config.php';
require_once __DIR__ . '/includes/formular.php';
require_once __DIR__ . '/includes/databaze.php';

$db = pripojDatabazi(require __DIR__ . '/includes/db.php');

$pageTitle = 'Dotazy';
$activePage = 'dotazy';

// Typy dotazu: hodnota v databázi => popis (stejně jako v contact.php).
$typy = [
    'tema' => 'Výběr tématu',
    'konzultace' => 'Konzultace',
    'odevzdani' => 'Odevzdání práce',
];

$naStranu = 5;
$strana = nactiCislo($_GET, 'strana', 1, 1000) ?? 1;

$pocet = vyberHodnotu($db, 'SELECT COUNT(*) FROM messages');
$dotazy = vyberRadky($db,
    "SELECT name, email, type, message, DATE_FORMAT(created_at, '%e. %c. %Y %H:%i') AS created
     FROM messages ORDER BY created_at DESC, id DESC LIMIT :limit OFFSET :offset",
    ['limit' => $naStranu, 'offset' => ($strana - 1) * $naStranu]
);

include __DIR__ . '/templates/header.php';
?>

    <div class="mb-8 rounded-2xl border border-gray-200 bg-white p-8 text-center shadow-sm">
      <h1 class="mb-3 text-2xl font-semibold text-gray-800">Dotazy</h1>
      <p class="text-gray-500">Dotazy odeslané přes kontaktní formulář.</p>
      <p class="mt-3 text-sm text-gray-400">Celkem dotazů: <?php echo $pocet; ?></p>
    </div>

    <div class="rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      <?php if ($dotazy === []) { ?>
        <p class="text-sm text-gray-500">Zatím žádné dotazy.</p>
      <?php } ?>
      <?php foreach ($dotazy as $dotaz) { ?>
        <article class="border-b border-gray-100 py-3 text-sm last:border-0">
          <p class="font-medium text-gray-800">
            <?php echo escapuj($dotaz['name']); ?>
            <span class="font-normal text-gray-500">(<?php echo escapuj($dotaz['email']); ?>)</span>
          </p>
          <p class="text-xs text-gray-400"><?php echo escapuj($typy[$dotaz['type']] ?? $dotaz['type']); ?> · <?php echo $dotaz['created']; ?></p>
          <p class="mt-1 text-gray-600"><?php echo escapuj($dotaz['message']); ?></p>
        </article>
      <?php } ?>
      <div class="mt-4 flex justify-between text-sm">
        <?php if ($strana > 1) { ?>
          <a href="dotazy.php?strana=<?php echo $strana - 1; ?>" class="text-brand-600 hover:underline">Předchozí strana</a>
        <?php } ?>
        <?php if ($strana * $naStranu < $pocet) { ?>
          <a href="dotazy.php?strana=<?php echo $strana + 1; ?>" class="ml-auto text-brand-600 hover:underline">Další strana</a>
        <?php } ?>
      </div>
    </div>

<?php include __DIR__ . '/templates/footer.php'; ?>
