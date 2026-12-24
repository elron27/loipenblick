<?php
/*
 * Nimmt einen Seitenaufruf von der App entgegen (navigator.sendBeacon) und zaehlt ihn (B13). Mit "t" ist es
 * die Zeit in Sekunden, die eine schon gezaehlte Ansicht zu sehen war (n=1: erste Meldung dieser Ansicht).
 * Antwortet immer mit 204 ohne Inhalt; setzt keine Cookies.
 */
declare(strict_types=1);
require __DIR__ . '/_kern.php';

header('Cache-Control: no-store');
http_response_code(204);
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    exit;
}
// Nur Aufrufe von der eigenen Seite (Browser schicken Sec-Fetch-Site mit)
$herkunft = $_SERVER['HTTP_SEC_FETCH_SITE'] ?? 'same-origin';
if ($herkunft !== 'same-origin') {
    exit;
}
$ansicht = [substr((string) ($_POST['s'] ?? ''), 0, 20), substr((string) ($_POST['g'] ?? ''), 0, 80), substr((string) ($_POST['l'] ?? ''), 0, 12)];
$ua = (string) ($_SERVER['HTTP_USER_AGENT'] ?? '');
try {
    if (isset($_POST['t'])) {
        if (is_string($_POST['t']) && preg_match('/^\d{1,5}$/D', $_POST['t'])) {
            z_dauer(...$ansicht, sekunden: (int) $_POST['t'], neu: ($_POST['n'] ?? '') === '1', ip: z_adresse(), ua: $ua);
        }
        exit;
    }
    z_zaehle(
        ...$ansicht,
        ip: z_adresse(),
        ua: $ua,
        zeit: null,
        einstieg: ($_POST['e'] ?? '') === '1'
            ? ['herkunft' => substr((string) ($_POST['r'] ?? ''), 0, 100), 'geraet' => substr((string) ($_POST['d'] ?? ''), 0, 10)]
            : null
    );
} catch (Throwable $e) {
    error_log('Loipenblick-Zaehler: ' . $e->getMessage());
}
