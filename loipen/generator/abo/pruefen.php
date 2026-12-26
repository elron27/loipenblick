<?php
/*
 * Betreiber-Bereich, nur mit Passwort (LOIPEN_MELDUNGEN_PASSWORT, sonst LOIPEN_ZAEHLER_PASSWORT): alle Meldungen (M11, E-49),
 * Besucherzaehler (M12) und Push an seine Geraete (M13, E-50). Aus der App ueber den Link in der Fusszeile erreichbar.
 *
 *   GET                                               -> leere Seite, pruefen.js fragt nach dem Passwort
 *   POST aktion=anmelden&passwort=..                  -> {"ok", "token"}
 *   POST aktion=liste&token=..                        -> {"ok", "offen", "gesamt", "meldungen"}
 *   POST aktion=behalten|loeschen|zurueck&sorte&id&token -> {"ok", "meldung"}; behalten auch mit gesehen=<Beanstandungen>
 *   POST aktion=kurz|besucher&monat&zeitraum=heute|gestern|7tage|monat|gesamt (sonst monat) -> Zahlen fuer die App und den Besucherzaehler
 *   POST aktion=push|push_an|push_aus|push_test|push_ntfy -> Push an dieses Geraet (url, p, a) bzw. ueber ntfy (an=0|1)
 *
 * Das Token steht im POST-Rumpf, nicht in einem Cookie: Eine fremde Seite kann so nichts ausloesen.
 */
declare(strict_types=1);
require __DIR__ . '/_pruefen.php';

/** Push fuer das Geraet, von dem die Anfrage kommt. Antwortet immer mit dem neuen Stand. */
function pruefen_push(string $aktion): never
{
    $url = (string)($_POST['url'] ?? '');
    try {
        if ($aktion === 'push_an' && !push_geraet_an($url, (string)($_POST['p'] ?? ''), (string)($_POST['a'] ?? ''))) {
            meldung_json(400, ['ok' => false, 'text' => 'Diesen Browser kennt der Webspace nicht als Push-Empfänger.']);
        }
        if ($aktion === 'push_aus') {
            push_geraet_aus($url);
        }
        if ($aktion === 'push_test' && push_senden((abo_einstellungen()['seitenname'] ?? 'Loipenblick') . ': Test',
                'So kommen neue Meldungen an.', 'test', $url) === 0) {
            meldung_json(502, ['ok' => false, 'text' => 'Der Push-Dienst hat die Testnachricht nicht angenommen. Schalte Push einmal aus und wieder ein.']);
        }
        if ($aktion === 'push_ntfy') {
            push_ntfy_setzen(($_POST['an'] ?? '') === '1');
        }
        $geraete = push_geraete(fn(array $liste) => [null, $liste]);
        meldung_json(200, [
            'ok' => true, 'schluessel' => abo_b64(push_punkt(push_schluessel())), 'geraete' => count($geraete),
            'an' => in_array($url, array_column($geraete, 'url'), true),
            'ntfy' => (abo_einstellungen()['meldungen_ntfy'] ?? '') === '' ? null : !push_ntfy_aus(),
        ]);
    } catch (Throwable $e) {
        error_log('Loipenblick Push: ' . $e->getMessage());
        meldung_json(500, ['ok' => false, 'text' => 'Der Webspace kann gerade keinen Push einrichten.']);
    }
}

if (!pruefen_eingerichtet()) {
    abo_antwort(404, 'Nicht eingerichtet', 'Diese Seite ist nicht eingeschaltet.');
}
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $aktion = (string)($_POST['aktion'] ?? '');
    if ($aktion === 'anmelden') {
        if (!pruefen_versuch_erlaubt()) {
            meldung_json(429, ['ok' => false, 'text' => 'Zu viele Versuche. Bitte in einer Stunde noch einmal.']);
        }
        if (!pruefen_passwort_ok((string)($_POST['passwort'] ?? ''))) {
            sleep(1);
            meldung_json(403, ['ok' => false, 'text' => 'Das Passwort stimmt nicht.']);
        }
        meldung_json(200, ['ok' => true, 'token' => pruefen_token()]);
    }
    if (!pruefen_token_ok((string)($_POST['token'] ?? ''))) {
        meldung_json(401, ['ok' => false, 'text' => 'Bitte melde dich an.']);
    }
    if ($aktion === 'liste') {
        meldung_json(200, ['ok' => true] + pruefen_liste());
    }
    if ($aktion === 'kurz') {
        meldung_json(200, ['ok' => true] + pruefen_kurz());
    }
    if ($aktion === 'besucher') {
        if (!besucher_da()) {
            meldung_json(404, ['ok' => false, 'text' => 'Der Besucherzähler ist auf dieser Seite nicht eingeschaltet.']);
        }
        meldung_json(200, ['ok' => true] + besucher_monat((string)($_POST['monat'] ?? ''), (string)($_POST['zeitraum'] ?? 'monat'), ($_POST['alle'] ?? '') === '1'));
    }
    if (str_starts_with($aktion, 'push')) {
        pruefen_push($aktion);
    }
    $sorte = (string)($_POST['sorte'] ?? '');
    $id = (string)($_POST['id'] ?? '');
    if (!in_array($aktion, ['behalten', 'loeschen', 'zurueck'], true) || !in_array($sorte, ['langlauf', 'hinweis', 'angabe'], true)
        || !preg_match('/^[a-f0-9]{16}$/D', $id)) {
        meldung_json(400, ['ok' => false, 'text' => 'Unbekannte Anfrage.']);
    }
    $m = pruefen_ausfuehren($sorte, $id, $aktion, (int)($_POST['gesehen'] ?? 0));
    if ($m === false) {
        meldung_json(409, ['ok' => false, 'text' => 'Die Meldung wurde inzwischen beanstandet. Bitte schau sie dir noch einmal an.']);
    }
    if ($m === null) {
        meldung_json(410, ['ok' => false, 'text' => $aktion === 'zurueck'
            ? 'Das lässt sich nicht mehr zurücknehmen.' : 'Diese Meldung gibt es nicht mehr.']);
    }
    meldung_json(200, ['ok' => true, 'meldung' => $m]);
}
header('Content-Type: text/html; charset=utf-8');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex, nofollow');
header('Referrer-Policy: no-referrer');
header("Content-Security-Policy: default-src 'none'; img-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'");
?>
<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<title>Betreiber-Bereich · <?= abo_h(abo_einstellungen()['seitenname'] ?? 'Loipenblick') ?></title>
<link rel="icon" href="../icon-192.png" type="image/png">
<link rel="stylesheet" href="../app.css">
<link rel="stylesheet" href="pruefen.css">
</head>
<body class="pruefen">
<header class="top">
  <div class="wrap in">
    <a class="logo" href="../#/" aria-label="Loipenblick, Startseite"><i aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M3 18c4-9 6-9 9-3s6 3 9-8"/></svg></i><span>Loipenblick</span></a>
    <button type="button" class="btn" id="abmelden" hidden>Abmelden</button>
  </div>
  <nav class="wrap bereiche" id="bereiche" aria-label="Betreiber-Bereich" hidden>
    <a href="#meldungen">Meldungen</a>
    <a href="#besucher">Besucher</a>
    <a href="#push">Push</a>
  </nav>
</header>
<main id="view" class="wrap">
<noscript><p class="hinweis glass">Diese Seite braucht JavaScript.</p></noscript>
</main>
<p class="vh" id="ansage" role="status" aria-live="polite"></p>
<script src="pruefen.js"></script>
</body>
</html>
