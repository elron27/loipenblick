<?php
/*
 * Meldung entfernen oder freigeben (M5, M6, M9 AK 2), nur ueber den signierten Link aus Push oder Mail.
 *
 *   GET  ?a=loeschen|freigeben&id=..&s=..  -> Seite mit einem Knopf (Linkvorschau und Virenscanner
 *                                            loesen so nichts aus, M5 AK 3)
 *   POST dieselben Werte                   -> fuehrt die Aktion aus
 *
 * Entfernen loescht die Meldung samt Text sofort und meldet dem NAS, dass sie nicht mehr zaehlt (M8 AK 3).
 * Freigeben zeigt sie (wieder) und setzt die Beanstandungen zurueck.
 */
declare(strict_types=1);
require __DIR__ . '/_meldungen.php';

$q = $_SERVER['REQUEST_METHOD'] === 'POST' ? $_POST : $_GET;
$aktion = (string)($q['a'] ?? '');
$id = (string)($q['id'] ?? '');
$sig = (string)($q['s'] ?? '');
if (!meldung_moderation_gueltig($aktion, $id, $sig)) {
    sleep(1);
    abo_antwort(403, 'Link ungültig', 'Dieser Link ist ungültig oder wurde verändert.');
}
$wort = $aktion === 'loeschen' ? 'entfernen' : 'freigeben';

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    $m = meldungen_bearbeiten(function (array $liste) use ($id) {
        foreach ($liste as $m) {
            if ($m['id'] === $id && empty($m['weg'])) {
                return [null, $m];
            }
        }
        return [null, null];
    });
    if ($m === null) {
        abo_antwort(200, 'Schon weg', 'Diese Meldung gibt es nicht mehr (entfernt oder abgelaufen).');
    }
    $formular = '<div class="feld">' . nl2br(abo_h(meldung_beschreibung($m))) . '</div>'
        . '<form method="post"><input type="hidden" name="a" value="' . abo_h($aktion) . '">'
        . '<input type="hidden" name="id" value="' . abo_h($id) . '"><input type="hidden" name="s" value="' . abo_h($sig) . '">'
        . '<button type="submit">Meldung ' . abo_h($wort) . '</button></form>';
    abo_antwort(200, ($aktion === 'loeschen' ? 'Meldung entfernen?' : 'Text freigeben?'), $aktion === 'loeschen'
        ? 'Die Meldung verschwindet sofort für alle Besucher.'
        : 'Der Text wird für alle Besucher sichtbar, Beanstandungen werden zurückgesetzt.', $formular);
}

$gefunden = meldungen_bearbeiten(function (array $liste) use ($id, $aktion) {
    foreach ($liste as $i => $m) {
        if ($m['id'] !== $id || !empty($m['weg'])) {
            continue;
        }
        if ($aktion === 'loeschen') {
            array_splice($liste, $i, 1);
        } else {
            $liste[$i]['frei'] = true;
            unset($liste[$i]['zu'], $liste[$i]['gruende'], $liste[$i]['vor']);
            $liste[$i]['b'] = [];
            $liste[$i]['geprueft'] = time();  // in der Uebersicht nicht noch einmal vorlegen (M11)
        }
        return [$liste, true];
    }
    return [null, false];
});
if (!$gefunden) {
    abo_antwort(200, 'Schon weg', 'Diese Meldung gibt es nicht mehr (entfernt oder abgelaufen).');
}
if ($aktion === 'loeschen') {
    abo_warteschlange_anhaengen(['typ' => 'langlauf_meldung_entfernt', 'id' => $id, 'zeit' => gmdate('c')]);
    abo_antwort(200, 'Meldung entfernt', 'Sie ist für niemanden mehr sichtbar.');
}
abo_antwort(200, 'Text freigegeben', 'Er ist jetzt für alle sichtbar.');
