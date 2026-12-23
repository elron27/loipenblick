<?php
/*
 * Sichtbare Langlaeufer-Meldungen als JSON (M3). Die Seite holt sie beim Oeffnen einer Loipe oder
 * eines Gebiets direkt vom Webspace, weil die statische Seite nur zu den Laufzeiten neu entsteht.
 *
 *   GET ?ziel=l:<id>   -> Meldungen dieser Loipe und Meldungen zum ganzen Gebiet
 *   GET ?ziel=g:<slug> -> alle Meldungen im Gebiet
 *
 * Nur Meldungen der letzten meldungen_stunden, ohne Anschluss-Hash und Beanstandungen.
 * Eine Minute zwischenspeicherbar; abgelaufene Meldungen werden dabei geloescht (M7 AK 1).
 */
declare(strict_types=1);
require __DIR__ . '/_meldungen.php';

if (!meldungen_aktiv()) {
    meldung_json(404, ['fehler' => 'aus', 'meldungen' => []]);
}
$ziel = (string)($_GET['ziel'] ?? '');
$gebiete = meldungen_gebiete();
if (!isset($gebiete[$ziel])) {
    meldung_json(400, ['fehler' => 'Ziel unbekannt', 'meldungen' => []]);
}
$gebiet = $gebiete[$ziel];
$alle = meldungen_bearbeiten(fn(array $liste) => [null, $liste]);
$namen = abo_ziele();
$treffer = [];
foreach (array_reverse($alle) as $m) {
    if (!meldung_sichtbar($m)) {
        continue;
    }
    $passt = str_starts_with($ziel, 'g:') ? ($m['gebiet'] ?? '') === $gebiet : ($m['ziel'] === $ziel || $m['ziel'] === 'g:' . $gebiet);
    if ($passt) {
        $o = meldung_oeffentlich($m);
        $o['name'] = $namen[$m['ziel']] ?? '';
        $treffer[] = $o;
    }
}
meldung_json(200, ['stunden' => meldungen_stunden(), 'vorab' => meldungen_vorab(), 'meldungen' => $treffer], 60);
