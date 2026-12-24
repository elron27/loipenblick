<?php
/*
 * Meldung beanstanden (M6, Melde- und Abhilfeverfahren nach DSA Art. 16). Nur POST.
 *
 * Jede Beanstandung geht sofort als Push und Mail an den Betreiber, mit Loesch- und Freigabelink.
 * Ab zwei Beanstandungen von verschiedenen Anschluessen ist die Meldung ausgeblendet, bis der Betreiber
 * sie entfernt oder wieder freigibt. Der Anschluss wird nur als Hash mit Tagesschluessel gemerkt.
 */
declare(strict_types=1);
require __DIR__ . '/_meldungen.php';

if (!meldungen_aktiv()) {
    abo_antwort(404, 'Nicht eingeschaltet', 'Meldungen sind auf dieser Seite nicht eingeschaltet.');
}
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Allow: POST');
    abo_antwort(405, 'Nur über das Formular', 'Bitte nutze „beanstanden“ unter der Meldung.');
}
$danke = ['Danke für den Hinweis', 'Wir sehen uns die Meldung an und entfernen sie, wenn sie gegen die Regeln verstößt.'];
if (trim((string)($_POST['webseite'] ?? '')) !== '') {
    abo_antwort(200, ...$danke);
}
$id = (string)($_POST['id'] ?? '');
$grund = (string)($_POST['grund'] ?? '');
if (!preg_match('/^[a-f0-9]{16}$/', $id) || !isset(MELDUNG_GRUENDE[$grund])) {
    abo_antwort(400, 'Bitte Grund wählen', 'Bitte wähle aus, was an der Meldung nicht stimmt.');
}
$text = mb_substr(meldung_text_saeubern((string)($_POST['text'] ?? '')), 0, MELDUNG_TEXT_MAX);
if (!abo_limit('beanstanden', gmdate('Y-m-d') . abo_adresse(), BEANSTANDUNG_LIMIT_IP, 3600)) {
    abo_antwort(429, 'Zu viele Hinweise', 'Bitte versuche es in einer Stunde noch einmal.');
}
$anschluss = meldung_anschluss();
$m = meldungen_bearbeiten(function (array $liste) use ($id, $anschluss, $grund) {
    foreach ($liste as $i => $m) {
        if ($m['id'] === $id && empty($m['weg'])) {
            $schon = array_filter($m['b'], fn($b) => ($b['a'] ?? '') === $anschluss);
            if (!$schon) {
                $liste[$i]['b'][] = ['a' => $anschluss, 't' => time()];
                $liste[$i]['gruende'][] = $grund;
                unset($liste[$i]['geprueft'], $liste[$i]['vor']);  // Stefan bekommt sie wieder vorgelegt (M11 AK 3)
                // Ausgeblendet bis zur Pruefung, auch wenn sie vorher freigegeben war
                if (count(array_unique(array_map(fn($b) => $b['a'], $liste[$i]['b']))) >= BEANSTANDUNG_AUSBLENDEN) {
                    $liste[$i]['frei'] = false;
                    $liste[$i]['zu'] = true;  // bleibt, auch wenn die Anschluss-Hashes nach 24 h geloescht sind
                }
            }
            return [$liste, $liste[$i]];
        }
    }
    return [null, null];
});
if ($m === null) {
    abo_antwort(200, 'Schon weg', 'Diese Meldung gibt es nicht mehr.');
}
$anzahl = count(array_unique(array_map(fn($b) => $b['a'], $m['b'])));
$seite = abo_einstellungen()['seitenname'] ?? 'Loipenblick';
$inhalt = "Beanstandung: " . MELDUNG_GRUENDE[$grund] . ($text !== '' ? "\nBegründung: „{$text}“" : '')
    . "\n\nMeldung: " . meldung_beschreibung($m)
    . "\n\nBeanstandungen bisher: {$anzahl}" . ($anzahl >= BEANSTANDUNG_AUSBLENDEN ? ' – die Meldung ist jetzt ausgeblendet.' : '');
$loeschen = meldung_moderationslink('loeschen', $id);
$freigeben = meldung_moderationslink('freigeben', $id);
meldung_push("{$seite}: Meldung beanstandet", $inhalt, [['Entfernen', $loeschen], ['Behalten', $freigeben]], $id);
meldung_mail_betreiber("{$seite}: Meldung beanstandet", $inhalt . "\n\nEntfernen: {$loeschen}\nBehalten und wieder zeigen: {$freigeben}\n");
abo_antwort(200, ...$danke);
