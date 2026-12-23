<?php
/*
 * Uebersicht des Betreibers ueber alle Meldungen (M11, E-49), nur mit Passwort (LOIPEN_MELDUNGEN_PASSWORT).
 *
 *   GET                                               -> leere Seite, pruefen.js fragt nach dem Passwort
 *   POST aktion=anmelden&passwort=..                  -> {"ok", "token"}
 *   POST aktion=liste&token=..                        -> {"ok", "offen", "gesamt", "meldungen"}
 *   POST aktion=behalten|loeschen|zurueck&sorte&id&token -> {"ok", "meldung"}; behalten auch mit gesehen=<Beanstandungen>
 *
 * Das Token steht im POST-Rumpf, nicht in einem Cookie: Eine fremde Seite kann so nichts ausloesen.
 */
declare(strict_types=1);
require __DIR__ . '/_pruefen.php';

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
    $sorte = (string)($_POST['sorte'] ?? '');
    $id = (string)($_POST['id'] ?? '');
    if (!in_array($aktion, ['behalten', 'loeschen', 'zurueck'], true) || !in_array($sorte, ['langlauf', 'hinweis'], true)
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
<title>Meldungen durchgehen · <?= abo_h(abo_einstellungen()['seitenname'] ?? 'Loipenblick') ?></title>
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
</header>
<main id="view" class="wrap">
<noscript><p class="hinweis glass">Diese Seite braucht JavaScript.</p></noscript>
</main>
<p class="vh" id="ansage" role="status" aria-live="polite"></p>
<script src="pruefen.js"></script>
</body>
</html>
