<?php
/*
 * Neue Langlaeufer-Meldung (M1, M2, M5). Nur POST aus dem Formular der Loipen- oder Gebietsseite.
 *
 * Pflicht: ziel, wann, spur, schnee (Spur und Schnee je eine oder mehrere Auswahlen: spur[]=frisch&spur[]=keine) und das Haekchen "Ich halte die Regeln ein" (regeln=1). Freiwillig: technik
 * und text (bis 200 Zeichen). Keine Namen, keine Adressen.
 * Bots (verstecktes Feld "webseite" oder schneller als 3 s) bekommen "Danke", gespeichert wird nichts.
 * Die Meldung ist samt Text sofort sichtbar; nur bei Vorab-Freigabe wartet der Text (M9 AK 2).
 */
declare(strict_types=1);
require __DIR__ . '/_meldungen.php';

if (!meldungen_aktiv()) {
    abo_antwort(404, 'Nicht eingeschaltet', 'Meldungen sind auf dieser Seite nicht eingeschaltet.');
}
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Allow: POST');
    abo_antwort(405, 'Nur über das Formular', 'Bitte melde über den Knopf „Ich war heute da“ bei der Loipe.');
}
$danke_titel = 'Danke für deine Meldung';
$danke_text = meldungen_vorab()
    ? 'Deine Angaben sind jetzt sichtbar. Ein Text erscheint, sobald wir ihn geprüft haben.'
    : 'Sie ist jetzt für alle sichtbar.';
$dauer = (int)($_POST['dauer'] ?? 0);
if (trim((string)($_POST['webseite'] ?? '')) !== '' || $dauer < MELDUNG_MIN_DAUER_MS) {
    abo_antwort(200, $danke_titel, $danke_text);  // M2 AK 2: Bot, nichts speichern
}

$ziel = (string)($_POST['ziel'] ?? '');
$gebiete = meldungen_gebiete();
if (!isset(abo_ziele()[$ziel], $gebiete[$ziel])) {
    abo_antwort(400, 'Loipe unbekannt', 'Diese Loipe oder dieses Gebiet kennen wir nicht.');
}
$wann = (string)($_POST['wann'] ?? '');
$spur = meldung_mehrfach($_POST['spur'] ?? '', MELDUNG_SPUR);   // M1 AK 7: ein oder mehrere Werte
$schnee = meldung_mehrfach($_POST['schnee'] ?? '', MELDUNG_SCHNEE);
if (!isset(MELDUNG_WANN[$wann]) || $spur === null || $schnee === null) {
    abo_antwort(400, 'Bitte alles auswählen', 'Bitte wähle aus, wann du da warst, wie die Spur und wie der Schnee war (mehrere sind möglich).');
}
$technik = (string)($_POST['technik'] ?? '');
if ($technik !== '' && !isset(MELDUNG_TECHNIK[$technik])) {
    abo_antwort(400, 'Technik unbekannt', 'Bitte wähle klassisch, Skating oder beides.');
}
if (($_POST['regeln'] ?? '') !== '1') {  // M2 AK 6
    abo_antwort(400, 'Bitte bestätige die Regeln', 'Setz das Häkchen bei „Ich halte die Regeln ein“. Fehlt es im Formular, lade die Seite neu.');
}
$text = meldung_text_saeubern((string)($_POST['text'] ?? ''));
if (mb_strlen($text) > MELDUNG_TEXT_MAX) {
    abo_antwort(400, 'Text zu lang', 'Bitte höchstens ' . MELDUNG_TEXT_MAX . ' Zeichen.');
}
$grund = meldung_text_pruefen($text);
if ($grund !== null) {
    abo_antwort(400, 'So können wir das nicht zeigen', $grund . ' Bitte nur beschreiben, wie die Loipe war.');
}
if (!abo_limit('meldung', gmdate('Y-m-d') . abo_adresse(), MELDUNG_LIMIT_IP, 3600)) {
    abo_antwort(429, 'Zu viele Meldungen', 'Bitte versuche es in einer Stunde noch einmal.');
}

$m = [
    'id' => bin2hex(random_bytes(8)), 'ziel' => $ziel, 'gebiet' => $gebiete[$ziel], 't' => time(),
    'wann' => $wann, 'spur' => $spur, 'schnee' => $schnee, 'technik' => $technik, 'text' => $text,
    'b' => [], 'frei' => meldungen_vorab() ? false : 'auto',
];
meldungen_bearbeiten(function (array $liste) use ($m) {
    $liste[] = $m;
    return [$liste, null];
});

// M5: Push mit Loeschlink sofort vom Webspace; bei Vorab-Freigabe zusaetzlich ein Freigabe-Knopf
$knoepfe = [['Entfernen', meldung_moderationslink('loeschen', $m['id'])]];
$text_pruefen = meldungen_vorab() && $text !== '';
if ($text_pruefen) {
    array_unshift($knoepfe, ['Text freigeben', meldung_moderationslink('freigeben', $m['id'])]);
}
$titel = (abo_einstellungen()['seitenname'] ?? 'Loipenblick') . ': neue Langläufer-Meldung';
$beschreibung = meldung_beschreibung($m);
$gepusht = meldung_push($titel, $beschreibung . ($text_pruefen ? "\nText wartet auf Freigabe." : "\nIst schon sichtbar."), $knoepfe, $m['id']);

// Freitext: zusaetzlich Mail mit beiden Links, damit nichts an einem verpassten Push haengt
$gemailt = false;
if ($text_pruefen) {
    $gemailt = abo_mail((string)(abo_einstellungen()['meldungen_an'] ?? ''), 'Meldung mit Text prüfen: ' . (abo_ziele()[$ziel] ?? $ziel),
        $beschreibung . "\n\nText freigeben:\n" . $knoepfe[0][1] . "\n\nMeldung entfernen:\n" . $knoepfe[1][1] . "\n");
}

// M8: Ans NAS nur die festen Felder. Ging der Push nicht durch, meldet das NAS sie mit dem Link (M5 AK 4).
$eintrag = ['typ' => 'langlauf_meldung', 'id' => $m['id'], 'ziel' => $ziel, 'gebiet' => $m['gebiet'],
            'zeit' => gmdate('c', $m['t']), 'wann' => $wann, 'spur' => $spur, 'schnee' => $schnee,
            'mit_text' => $text !== ''];
if (!$gepusht && !$gemailt) {
    $eintrag['name'] = abo_ziele()[$ziel];
    $eintrag['loeschlink'] = $knoepfe[count($knoepfe) - 1][1];
    if ($text_pruefen) {
        $eintrag['freigabelink'] = $knoepfe[0][1];
    }
}
abo_warteschlange_anhaengen($eintrag);

if (abo_will_json()) {
    http_response_code(200);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    echo json_encode(['ok' => true, 'titel' => $danke_titel, 'text' => $danke_text,
                      'meldung' => meldung_oeffentlich($m)], JSON_UNESCAPED_UNICODE);
    exit;
}
abo_antwort(200, $danke_titel, $danke_text);
