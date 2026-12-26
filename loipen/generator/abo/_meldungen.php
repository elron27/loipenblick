<?php
/*
 * Langlaeufer-Meldungen zum Loipenzustand (E-46, M1-M10).
 *
 * Besucher melden mit festen Knoepfen (wann, Spur, Schnee) und optional bis 200 Zeichen Text.
 * Die Meldung ist samt Text sofort sichtbar (M3), Stefan moderiert nachtraeglich ueber einen Push mit
 * signiertem Loeschlink (M5) oder in der Uebersicht pruefen.php (M11). Meldungen aendern nie den Status der Loipe (M4).
 *
 * Gespeichert wird in einer Datei im Datenordner (wie die Warteschlange, mit Sperre und
 * "<?php exit; ?>"-Kopf). Nach meldungen_stunden (Standard 168 = 7 Tage) loescht der Webspace die Meldung
 * samt Text (M7). Ans NAS gehen nur die festen Felder, nie der Text (M8).
 */
declare(strict_types=1);
require_once __DIR__ . '/_kern.php';

const MELDUNG_WANN = ['jetzt' => 'gerade eben', 'heute' => 'heute früher', 'gestern' => 'gestern'];
const MELDUNG_SPUR = ['frisch' => 'frisch gespurt', 'aelter' => 'gespurt, älter', 'keine' => 'nicht gespurt'];
const MELDUNG_SCHNEE = [
    'griffig' => 'griffig', 'pulvrig' => 'pulvrig', 'eisig' => 'eisig',
    'sulzig' => 'sulzig', 'abgefahren' => 'abgefahren', 'steine' => 'Steine/Erde',
];
const MELDUNG_MEHRFACH_MAX = 6;  // Spur und Schnee: mehrere Werte moeglich (M1 AK 7), gespeichert kommagetrennt in fester Reihenfolge
const MELDUNG_TECHNIK = ['klassisch' => 'klassisch', 'skating' => 'Skating', 'beides' => 'klassisch und Skating'];
const MELDUNG_GRUENDE = [
    'falsch' => 'Stimmt nicht / Falschmeldung', 'person' => 'Nennt eine Person oder persönliche Daten',
    'beleidigung' => 'Beleidigend oder hetzerisch', 'werbung' => 'Werbung oder Spam', 'sonstiges' => 'Sonstiges',
];
const MELDUNG_TEXT_MAX = 200;
const MELDUNG_MIN_DAUER_MS = 3000;     // schneller abgeschickt = Bot (M2 AK 2)
const MELDUNG_LIMIT_IP = 3;            // Meldungen je Anschluss und Stunde (M2 AK 3)
const BEANSTANDUNG_LIMIT_IP = 5;       // Beanstandungen je Anschluss und Stunde (M6 AK 4)
const BEANSTANDUNG_AUSBLENDEN = 2;     // ab so vielen verschiedenen Anschluessen ausgeblendet (M6 AK 3)
const MELDUNG_PAPIERKORB_S = 86400;    // in der Uebersicht geloescht: so lange zurueckholbar, dann endgueltig weg (M11 AK 4)
const MELDUNG_MAX_GESPEICHERT = 5000;  // Schutz gegen volle Platte, aelteste fallen weg

/** Woerter, die eine Meldung ablehnen (M2 AK 4). Klein geschrieben, als Wortanfang geprueft. */
const MELDUNG_SPERRWOERTER = [
    'arschloch', 'wichser', 'hurensohn', 'fotze', 'missgeburt', 'spast', 'schlampe', 'nazi', 'neger',
    'kanake', 'schwuchtel', 'idiot', 'vollidiot', 'depp', 'trottel', 'scheiss', 'scheiß', 'fick',
    'casino', 'viagra', 'cialis', 'crypto', 'krypto', 'bitcoin', 'porn', 'kredit', 'gewinnspiel',
    'whatsapp', 'telegram', 'instagram', 'onlyfans',
];

/**
 * Mehrfachauswahl (M1 AK 7): nimmt ein Feld "spur[]" oder einen kommagetrennten Text und gibt die erlaubten Werte in
 * der Reihenfolge von $erlaubt als "a,b" zurueck. Null, wenn nichts oder etwas Unbekanntes gewaehlt ist.
 * Eine einzelne Auswahl aus aelteren Meldungen ("frisch") bleibt gueltig.
 */
function meldung_mehrfach(mixed $roh, array $erlaubt): ?string
{
    $werte = is_array($roh) ? $roh : explode(',', (string)$roh);
    $werte = array_values(array_unique(array_map(fn($w) => is_string($w) ? trim($w) : '', $werte)));
    if ($werte === [] || count($werte) > count($erlaubt)) {
        return null;
    }
    foreach ($werte as $w) {
        if (!isset($erlaubt[$w])) {
            return null;
        }
    }
    return implode(',', array_filter(array_keys($erlaubt), fn($k) => in_array($k, $werte, true)));
}

/** Klartext zu einem gespeicherten Wert ("frisch,aelter" -> "frisch gespurt, gespurt, älter"). */
function meldung_woerter(string $wert, array $namen, string $trenner = ', '): string
{
    $teile = array_map(fn($k) => $namen[$k] ?? '?', array_filter(explode(',', $wert), fn($k) => $k !== ''));
    return $teile === [] ? '?' : implode($trenner, $teile);
}

function meldungen_aktiv(): bool
{
    return (abo_einstellungen()['meldungen_aktiv'] ?? '') === '1';
}

function meldungen_stunden(): int
{
    $h = (int)(abo_einstellungen()['meldungen_stunden'] ?? 168);
    return $h > 0 ? min($h, 24 * 14) : 168;
}

/** Freitext erst nach Freigabe zeigen (Notbremse, Standard aus). Die Auswahlfelder sind immer sofort sichtbar. */
function meldungen_vorab(): bool
{
    return (abo_einstellungen()['meldungen_vorab'] ?? '0') === '1';
}

/** Ziel -> Gebiet (z. B. "l:12" -> "kreuth", "g:kreuth" -> "kreuth"), erzeugt vom NAS. */
function meldungen_gebiete(): array
{
    static $g = null;
    if ($g === null) {
        $datei = __DIR__ . '/meldeziele.php';
        $g = is_file($datei) ? require $datei : [];
    }
    return $g;
}

/**
 * Prueft den Freitext (M2 AK 4). Gibt null zurueck, wenn er in Ordnung ist, sonst den Grund.
 * Links, Mailadressen und Telefonnummern sind nicht erlaubt; sie sind der Weg fuer Spam und
 * fuer persoenliche Daten Dritter (EuGH C-492/23).
 */
function meldung_text_pruefen(string $text): ?string
{
    if ($text === '') {
        return null;
    }
    $klein = mb_strtolower($text);
    if (preg_match('~[\p{L}\d._%+-]+\s*(@|\(at\)|\[at\])\s*[\p{L}\d.-]+\.[a-z]{2,}~iu', $text)) {
        return 'Mailadressen sind in Meldungen nicht erlaubt.';
    }
    if (preg_match('~https?://|www\.|\b[\p{L}\d-]+\.(de|com|at|ch|it|net|org|info|eu|io|ly|me|li|shop|xyz)\b~iu', $text)) {
        return 'Links und Webadressen sind in Meldungen nicht erlaubt.';
    }
    // Telefonnummer: mindestens 7 Ziffern am Stueck, nur durch Leerzeichen, /, -, ( ) oder + getrennt.
    // Punkte trennen, damit ein Datum wie 05.12.2026 keine Nummer ist.
    foreach (preg_split('~[^\d+/\s()-]+~u', $text) ?: [] as $stueck) {
        if (preg_match_all('~\d~', $stueck) >= 7) {
            return 'Telefonnummern sind in Meldungen nicht erlaubt.';
        }
    }
    foreach (MELDUNG_SPERRWOERTER as $wort) {
        if (preg_match('~(^|[^\p{L}])' . preg_quote($wort, '~') . '~u', $klein)) {
            return 'Die Meldung enthält ein Wort, das wir nicht veröffentlichen.';
        }
    }
    return null;
}

/** Freitext saeubern: Steuerzeichen raus, Zeilenumbrueche zu Leerzeichen, Laenge begrenzen. */
function meldung_text_saeubern(string $roh): string
{
    $t = str_replace(["\r", "\n", "\t"], ' ', $roh);
    $t = preg_replace('/\p{C}/u', '', $t) ?? '';
    $t = trim(preg_replace('/\s{2,}/u', ' ', $t) ?? '');
    return $t;
}

/** Anschluss als Hash mit Tagesschluessel: am naechsten Tag nicht mehr zuzuordnen (M2 AK 3, M7 AK 2). */
function meldung_anschluss(): string
{
    return substr(abo_hmac('anschluss', gmdate('Y-m-d') . '|' . abo_adresse()), 0, 24);
}

/**
 * Alle Meldungen unter Sperre lesen und aendern. Abgelaufene Meldungen und alte Anschluss-Hashes
 * werden dabei immer entfernt (M7). $aendern bekommt die Liste und gibt [neue Liste, Ergebnis] zurueck;
 * eine neue Liste null heisst: nur aufraeumen.
 */
function meldungen_bearbeiten(callable $aendern): mixed
{
    $grenze = time() - meldungen_stunden() * 3600;
    $tag = time() - 86400;
    return abo_datei('langlauf_meldungen', function (array $zeilen) use ($aendern, $grenze, $tag) {
        $liste = [];
        foreach ($zeilen as $z) {
            $m = json_decode($z, true);
            if (!is_array($m) || ($m['t'] ?? 0) < $grenze) {
                continue;
            }
            if (!empty($m['weg']) && $m['weg'] < time() - MELDUNG_PAPIERKORB_S) {
                continue;
            }
            $m['b'] = array_values(array_filter($m['b'] ?? [], fn($b) => ($b['t'] ?? 0) > $tag));
            if (isset($m['vor']['b'])) {
                $m['vor']['b'] = array_values(array_filter($m['vor']['b'], fn($b) => ($b['t'] ?? 0) > $tag));
            }
            unset($m['a']);  // Anschluss-Hash aus aelteren Fassungen, wird nicht gebraucht (M7 AK 2)
            $liste[] = $m;
        }
        $vorher = count($zeilen);
        [$neu, $ergebnis] = $aendern($liste);
        $neu = $neu ?? $liste;
        if (count($neu) > MELDUNG_MAX_GESPEICHERT) {
            $neu = array_slice($neu, -MELDUNG_MAX_GESPEICHERT);
        }
        $json = array_map(fn($m) => json_encode($m, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), $neu);
        return [$json === $zeilen && $vorher === count($neu) ? null : $json, $ergebnis];
    });
}

/** Ist die Meldung fuer Besucher sichtbar? */
function meldung_sichtbar(array $m): bool
{
    if (!empty($m['weg']) || !empty($m['zu'])) {  // zu: nach Beanstandungen ausgeblendet, bis der Betreiber freigibt
        return false;
    }
    $anschluesse = array_unique(array_map(fn($b) => $b['a'] ?? '', $m['b'] ?? []));
    return count($anschluesse) < BEANSTANDUNG_AUSBLENDEN || !empty($m['frei']);
}

/**
 * Darf der Freitext erscheinen? "frei" ist true nach einer Freigabe durch den Betreiber und "auto", wenn die Meldung
 * ohne Freigabe hinausging. Mit der Notbremse (meldungen_vorab) warten auch die "auto"-Texte. Umgekehrt erscheinen
 * Texte, die beim Abschalten der Notbremse noch warteten, nicht von selbst.
 */
function meldung_text_frei(array $m): bool
{
    $frei = $m['frei'] ?? false;
    return $frei === 'auto' ? !meldungen_vorab() : (bool)$frei;
}

/** Oeffentliche Form einer Meldung, ohne Anschluss und Beanstandungen. */
function meldung_oeffentlich(array $m): array
{
    $text = (string)($m['text'] ?? '');
    $gezeigt = $text !== '' && meldung_text_frei($m);
    return [
        'id' => $m['id'], 'ziel' => $m['ziel'], 'zeit' => gmdate('c', (int)$m['t']),
        'wann' => $m['wann'], 'spur' => $m['spur'], 'schnee' => $m['schnee'], 'technik' => $m['technik'] ?? '',
        'text' => $gezeigt ? $text : '', 'text_offen' => $text !== '' && !$gezeigt,  // Freitext erst nach Pruefung
    ];
}

/** Signierter Moderationslink (M5 AK 2): gilt nur fuer diese Aktion und diese Meldung. */
function meldung_moderationslink(string $aktion, string $id): string
{
    $sig = substr(abo_hmac('moderation', $aktion . '|' . $id), 0, 32);
    return abo_link('moderation.php', ['a' => $aktion, 'id' => $id, 's' => $sig]);
}

function meldung_moderation_gueltig(string $aktion, string $id, string $sig): bool
{
    if (!in_array($aktion, ['loeschen', 'freigeben'], true) || !preg_match('/^[a-f0-9]{16}$/', $id)) {
        return false;
    }
    return hash_equals(substr(abo_hmac('moderation', $aktion . '|' . $id), 0, 32), $sig);
}

/** Adresse der Uebersicht zum Durchgehen (M11), leer ohne Passwort. */
function meldungen_uebersicht(): string
{
    $e = abo_einstellungen();
    return ($e['pruefen_pbkdf2'] ?? '') === '' ? '' : rtrim($e['seite_url'] ?? '', '/') . '/abo/pruefen.php';
}

/** Kurztext einer Meldung fuer Push und Mail. Der Text ist Besucher-Eingabe und wird nur angezeigt. */
function meldung_beschreibung(array $m): string
{
    $name = abo_ziele()[$m['ziel']] ?? $m['ziel'];
    return $name . ': ' . meldung_woerter((string)$m['spur'], MELDUNG_SPUR, ' + ') . ', ' . meldung_woerter((string)$m['schnee'], MELDUNG_SCHNEE, ' + ')
        . (($m['technik'] ?? '') !== '' ? ', ' . (MELDUNG_TECHNIK[$m['technik']] ?? '') : '') . ' (' . (MELDUNG_WANN[$m['wann']] ?? '?') . ')' . (($m['text'] ?? '') !== '' ? "\n„" . $m['text'] . '“' : '');
}

/** Gibt es den Betreiber-Bereich (M11, M13)? Dann laedt der Aufruf auch den Push an seine Geraete. */
function betreiber_push_da(): bool
{
    if (!meldungen_aktiv() || meldungen_uebersicht() === '' || !is_file(__DIR__ . '/_push.php')) {
        return false;
    }
    require_once __DIR__ . '/_push.php';
    return true;
}

/**
 * Push direkt vom Webspace (M5 AK 1): an die Geraete, auf denen der Betreiber ihn eingeschaltet hat (M13), und an sein
 * ntfy-Thema, solange er das nicht abgeschaltet hat. Gibt true zurueck, wenn die Nachricht angekommen oder auf keinem Weg
 * gewuenscht ist. Sonst meldet das NAS beim naechsten Lauf (M5 AK 4), auch wenn nur noch die Geraete gewuenscht waren.
 */
function meldung_push(string $titel, string $text, array $knoepfe, string $marke): bool
{
    if (betreiber_push_da()) {
        $geraete = push_geraete(fn(array $liste) => [null, count($liste)]);
        $app = push_senden($titel, $text, $marke) > 0;
        return push_ntfy_aus() ? $app || $geraete === 0 : meldung_ntfy($titel, $text, $knoepfe) || $app;
    }
    return meldung_ntfy($titel, $text, $knoepfe);
}

function meldung_ntfy(string $titel, string $text, array $knoepfe): bool
{
    $url = (string)(abo_einstellungen()['meldungen_ntfy'] ?? '');
    if (!preg_match('~^(https://|http://127\.0\.0\.1[:/])~', $url)) {  // 127.0.0.1 nur fuer die Tests
        return false;
    }
    if (meldungen_uebersicht() !== '') {
        $knoepfe[] = ['Alle ansehen', meldungen_uebersicht()];  // ntfy zeigt hoechstens drei Knoepfe
    }
    $aktionen = implode('; ', array_map(fn($k) => 'view, ' . str_replace([',', ';'], ' ', $k[0]) . ', ' . $k[1] . ', clear=true', $knoepfe));
    $kopf = [
        'Content-Type: text/plain; charset=utf-8',
        'Title: =?UTF-8?B?' . base64_encode($titel) . '?=',
        'Tags: speech_balloon',
        'User-Agent: Loipenblick-Webspace',
    ];
    if ($aktionen !== '') {
        $kopf[] = 'Actions: ' . $aktionen;
    }
    $token = (string)(abo_einstellungen()['meldungen_ntfy_token'] ?? '');
    if ($token !== '') {
        $kopf[] = 'Authorization: Bearer ' . $token;
    }
    $ctx = stream_context_create(['http' => [
        'method' => 'POST', 'header' => implode("\r\n", $kopf), 'content' => $text,
        'timeout' => 5, 'ignore_errors' => true,
    ]]);
    $antwort = @file_get_contents($url, false, $ctx);
    $status = isset($http_response_header[0]) && preg_match('~\s(\d{3})\s~', $http_response_header[0], $t) ? (int)$t[1] : 0;
    return $antwort !== false && $status >= 200 && $status < 300;
}

/** Mail an den Betreiber, z. B. bei Beanstandungen (M6 AK 2). */
function meldung_mail_betreiber(string $betreff, string $text): void
{
    $an = (string)(abo_einstellungen()['meldungen_an'] ?? '');
    if ($an !== '') {
        abo_mail($an, $betreff, $text);
    }
}

/** Antwort ohne HTML-Seite, nur JSON (fuer meldungen.php). */
function meldung_json(int $code, array $daten, int $cache_s = 0): never
{
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    header('X-Robots-Tag: noindex');
    header($cache_s > 0 ? "Cache-Control: public, max-age={$cache_s}" : 'Cache-Control: no-store');
    echo json_encode($daten, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}
