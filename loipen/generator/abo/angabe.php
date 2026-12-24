<?php
/*
 * "Weißt du das?": ein Besucher ergaenzt einen fehlenden Wert einer Loipe (M14, E-51). Nur POST aus der Loipenseite.
 *
 * Feste Auswahl oder eine Zahl, kein freier Text, kein Name, keine Adresse. Angenommen wird nur, wonach die Seite fragt
 * (luecken.php). Die Angabe liegt bis zu 30 Tage im Betreiber-Bereich; auf die Seite kommt sie erst, wenn er sie behaelt.
 */
declare(strict_types=1);
require __DIR__ . '/_pruefen.php';

const ANGABE_LIMIT_IP = 15;          // Angaben je Anschluss und Stunde
const ANGABE_LIMIT_ALLE = 300;       // insgesamt am Tag
const ANGABE_MIN_DAUER_MS = 1000;    // Auswahl und Senden sind zwei Tipper, deshalb kuerzer als bei den Meldungen

if (!pruefen_eingerichtet()) {
    abo_antwort(404, 'Nicht eingeschaltet', 'Angaben sind auf dieser Seite nicht eingeschaltet.');
}
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Allow: POST');
    abo_antwort(405, 'Nur über die Loipenseite', 'Bitte tippe bei der Loipe auf „Weißt du das?“.');
}
$danke_titel = 'Danke dir!';
$danke_text = 'Wir schauen kurz drüber, dann steht es hier.';
if (trim((string)($_POST['webseite'] ?? '')) !== '' || (int)($_POST['dauer'] ?? 0) < ANGABE_MIN_DAUER_MS) {
    abo_antwort(200, $danke_titel, $danke_text);  // Bot, nichts speichern
}

$ziel = (string)($_POST['ziel'] ?? '');
$feld = (string)($_POST['feld'] ?? '');
$ort = (string)($_POST['ort'] ?? '');
$luecke = angabe_luecken()["$ziel|$feld|$ort"] ?? null;
if ($luecke === null || !isset(ANGABE_NAMEN[$feld], abo_ziele()[$ziel], meldungen_gebiete()[$ziel])) {
    abo_antwort(400, 'Schon beantwortet', 'Danach fragt die Seite nicht mehr. Lade sie bitte neu.');
}
[$einheit, $ort_name] = explode('|', $luecke, 2);

/** Zahl mit Komma oder Punkt, groesser 0 und hoechstens $max, als "5.00"; sonst null. */
$zahl = function (string $roh, float $max): ?string {
    $roh = str_replace(',', '.', trim($roh));
    if (!preg_match('/^\d{1,3}(\.\d{1,2})?$/D', $roh) || (float)$roh <= 0 || (float)$roh > $max) {
        return null;
    }
    return number_format((float)$roh, 2, '.', '');
};
$wert = (string)($_POST['wert'] ?? '');
$betrag = (string)($_POST['betrag'] ?? '');
if (isset(ANGABE_AUSWAHL[$feld])) {
    $wert = isset(ANGABE_AUSWAHL[$feld][$wert]) ? $wert : null;
} elseif ($feld === 'laenge_km') {
    $wert = $zahl($betrag, 150);
} elseif ($wert === 'kostet' && trim($betrag) !== '') {
    $wert = $zahl($betrag, 100);
} elseif (!in_array($wert, ['kostenlos', 'kostet'], true)) {
    $wert = null;
}
if ($wert === null) {
    abo_antwort(400, 'Bitte prüfen', $feld === 'laenge_km' ? 'Bitte gib die Länge in Kilometern an, z. B. 7,5.'
        : ($betrag !== '' ? 'Bitte gib den Betrag als Zahl an, z. B. 5 oder 3,50.' : 'Bitte wähle eine Antwort aus.'));
}
if (!abo_limit('angabe', abo_adresse(), ANGABE_LIMIT_IP, 3600) || !abo_limit('angabe_alle', '', ANGABE_LIMIT_ALLE, 86400)) {
    abo_antwort(429, 'Gerade zu viele Angaben', 'Bitte versuche es später noch einmal.');
}

$a = ['id' => bin2hex(random_bytes(8)), 'ziel' => $ziel, 'gebiet' => meldungen_gebiete()[$ziel], 't' => time(), 'feld' => $feld,
      'ort' => $ort, 'ort_name' => $ort_name, 'einheit' => $einheit, 'wert' => $wert, 'mal' => 1];
$neu = hinweise_bearbeiten(function (array $liste) use ($a) {
    foreach ($liste as $i => $b) {  // dieselbe Antwort noch einmal: eine Karte, nicht zwei
        if (empty($b['geprueft']) && empty($b['weg']) && [$b['ziel'], $b['feld'], $b['ort'], $b['wert']] === [$a['ziel'], $a['feld'], $a['ort'], $a['wert']]) {
            $liste[$i]['mal']++;
            return [$liste, false];
        }
    }
    $liste[] = $a;
    return [$liste, true];
}, 'angaben_besucher');
if ($neu) {  // eine gemeinsame Marke: mehrere Angaben ersetzen sich auf dem Geraet, statt sich zu stapeln
    push_senden((abo_einstellungen()['seitenname'] ?? 'Loipenblick') . ': neue Angabe',
        abo_ziele()[$ziel] . ($ort_name !== '' ? ", $ort_name" : '') . "\n" . angabe_text($a), 'angabe');
}
abo_antwort(200, $danke_titel, $danke_text);
