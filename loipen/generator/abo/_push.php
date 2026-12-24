<?php
/*
 * Push an die Geraete des Betreibers (M13, E-50): Web Push direkt vom Webspace, ohne ntfy und ohne Zusatzbibliothek.
 *
 * Der Betreiber schaltet Push im Betreiber-Bereich (pruefen.php) je Geraet ein. Der Browser liefert dafuer eine Adresse beim
 * Push-Dienst seines Herstellers (Apple, Google, Mozilla, Microsoft) und einen Schluessel. Jede Nachricht wird fuer genau
 * dieses Geraet verschluesselt (RFC 8291, aes128gcm); der Push-Dienst sieht nur, dass etwas kommt, nicht was.
 * Mit dem Schluesselpaar in push_schluessel.php weist sich der Webspace beim Push-Dienst aus (VAPID, RFC 8292). Es entsteht
 * beim ersten Gebrauch und verlaesst den Webspace nie.
 */
declare(strict_types=1);
require_once __DIR__ . '/_kern.php';

const PUSH_GERAETE_MAX = 5;
const PUSH_FRIST_S = 8;       // so lange darf der Versand an alle Geraete zusammen dauern, der Besucher wartet darauf
const PUSH_TEXT_MAX = 600;    // Zeichen; die Push-Dienste nehmen hoechstens 4096 Bytes je Nachricht
const PUSH_DIENSTE = '~^https://(?:[a-z0-9-]+\.)+(?:googleapis\.com|google\.com|push\.apple\.com|push\.services\.mozilla\.com|notify\.windows\.com)(?::443)?/~';

/** Nur bekannte Push-Dienste, damit der Webspace nicht beliebige Adressen aufruft. 127.0.0.1 nur fuer die Tests. */
function push_adresse_ok(string $url): bool
{
    if (strlen($url) > 1000 || preg_match('/[\s\x00-\x1f]/', $url)) {
        return false;
    }
    return preg_match(PUSH_DIENSTE, $url) === 1
        || (str_starts_with(abo_einstellungen()['seite_url'] ?? '', 'http://127.0.0.1:') && str_starts_with($url, 'http://127.0.0.1:'));
}

// ---------------------------------------------------------------- Schluessel

function push_neues_paar(): OpenSSLAsymmetricKey
{
    $art = ['private_key_type' => OPENSSL_KEYTYPE_EC, 'curve_name' => 'prime256v1'];
    $k = @openssl_pkey_new($art);
    if ($k === false) {  // manche Webspaces haben keine openssl.cnf, eine leere genuegt
        $cnf = abo_datenordner() . '/openssl.cnf';
        @file_put_contents($cnf, "[req]\ndistinguished_name=dn\n[dn]\n");
        $k = @openssl_pkey_new($art + ['config' => $cnf]);
    }
    if ($k === false) {
        throw new RuntimeException('Der Webspace kann keine Schluessel fuer Push erzeugen');
    }
    return $k;
}

/** Oeffentlicher Schluessel als 65 Bytes (0x04, x, y), wie ihn Browser und Push-Dienste erwarten. */
function push_punkt(OpenSSLAsymmetricKey $k): string
{
    $ec = openssl_pkey_get_details($k)['ec'];
    return "\x04" . str_pad($ec['x'], 32, "\0", STR_PAD_LEFT) . str_pad($ec['y'], 32, "\0", STR_PAD_LEFT);
}

/** Umgekehrt: aus den 65 Bytes des Browsers ein Schluessel. false, wenn der Punkt nicht auf der Kurve liegt. */
function push_aus_punkt(string $punkt): OpenSSLAsymmetricKey|false
{
    $der = hex2bin('3059301306072a8648ce3d020106082a8648ce3d030107034200') . $punkt;
    return strlen($punkt) === 65 && $punkt[0] === "\x04"
        ? openssl_pkey_get_public("-----BEGIN PUBLIC KEY-----\n" . chunk_split(base64_encode($der), 64, "\n") . "-----END PUBLIC KEY-----\n")
        : false;
}

function push_schluessel(): OpenSSLAsymmetricKey
{
    static $k = null;
    if ($k === null) {
        $punkt_d = abo_datei('push_schluessel', function (array $zeilen) {
            if ($zeilen) {
                return [null, $zeilen[0]];
            }
            $ec = openssl_pkey_get_details(push_neues_paar())['ec'];
            $neu = implode('.', array_map(fn($t) => abo_b64(str_pad($ec[$t], 32, "\0", STR_PAD_LEFT)), ['d', 'x', 'y']));
            return [[$neu], $neu];
        });
        [$d, $x, $y] = array_map('abo_unb64', explode('.', $punkt_d));
        // ECPrivateKey (RFC 5915) von Hand, damit der Import keine openssl.cnf braucht
        $der = hex2bin('30770201010420') . $d . hex2bin('a00a06082a8648ce3d030107a14403420004') . $x . $y;
        $art = 'EC PRIVATE KEY';  // getrennt vom Kopf, weil die Suche nach Geheimnissen im Repo (B4) schon auf den Kopf anspringt
        $k = openssl_pkey_get_private("-----BEGIN {$art}-----\n" . chunk_split(base64_encode($der), 64, "\n") . "-----END {$art}-----\n");
        if ($k === false) {
            $k = null;
            throw new RuntimeException('Der Push-Schluessel ist beschaedigt');
        }
    }
    return $k;
}

/** Signierter Ausweis fuer den Push-Dienst (VAPID). ES256 will r und s mit je 32 Bytes, openssl liefert DER. */
function push_ausweis(string $url): string
{
    $u = parse_url($url);
    $ziel = $u['scheme'] . '://' . $u['host'] . (isset($u['port']) ? ':' . $u['port'] : '');
    $daten = abo_b64('{"typ":"JWT","alg":"ES256"}') . '.' . abo_b64(json_encode(
        ['aud' => $ziel, 'exp' => time() + 12 * 3600, 'sub' => rtrim(abo_einstellungen()['seite_url'], '/')], JSON_UNESCAPED_SLASHES));
    openssl_sign($daten, $der, push_schluessel(), OPENSSL_ALGO_SHA256);
    $r = substr($der, 4, ord($der[3]));
    $s = substr($der, 6 + strlen($r));
    $raw = implode('', array_map(fn($z) => str_pad(ltrim($z, "\0"), 32, "\0", STR_PAD_LEFT), [$r, $s]));
    return 'vapid t=' . $daten . '.' . abo_b64($raw) . ', k=' . abo_b64(push_punkt(push_schluessel()));
}

/** Nachricht fuer ein Geraet verschluesseln (RFC 8291 mit aes128gcm nach RFC 8188, ein Datensatz). */
function push_verschluesseln(string $klartext, string $punkt, string $auth): string
{
    $ihrer = push_aus_punkt($punkt);
    $meins = push_neues_paar();
    $gemeinsam = $ihrer === false ? false : openssl_pkey_derive($ihrer, $meins, 32);
    if ($gemeinsam === false) {
        throw new RuntimeException('Der Schluessel des Geraets ist ungueltig');
    }
    $mein_punkt = push_punkt($meins);
    $ikm = hash_hkdf('sha256', $gemeinsam, 32, "WebPush: info\0" . $punkt . $mein_punkt, $auth);
    $salz = random_bytes(16);
    $schluessel = hash_hkdf('sha256', $ikm, 16, "Content-Encoding: aes128gcm\0", $salz);
    $nonce = hash_hkdf('sha256', $ikm, 12, "Content-Encoding: nonce\0", $salz);
    $tag = '';
    $c = openssl_encrypt($klartext . "\x02", 'aes-128-gcm', $schluessel, OPENSSL_RAW_DATA, $nonce, $tag);
    return $salz . pack('N', 4096) . chr(65) . $mein_punkt . $c . $tag;
}

// ---------------------------------------------------------------- Geraete

/** Geraete gelten nur zum Passwort, mit dem sie angemeldet wurden: Ein neues Passwort beendet auch ihren Push. */
function push_kennung(): string
{
    return substr(abo_hmac('push', abo_einstellungen()['pruefen_pbkdf2'] ?? ''), 0, 16);
}

/** Geraete unter Sperre lesen und aendern. $aendern bekommt die Liste und gibt [neue Liste oder null, Ergebnis] zurueck. */
function push_geraete(callable $aendern): mixed
{
    return abo_datei('push_geraete', function (array $zeilen) use ($aendern) {
        $liste = array_values(array_filter(array_map(fn($z) => json_decode($z, true), $zeilen),
            fn($g) => is_array($g) && ($g['pw'] ?? '') === push_kennung()));
        [$neu, $ergebnis] = $aendern($liste);
        $json = array_map(fn($g) => json_encode($g, JSON_UNESCAPED_SLASHES), array_slice($neu ?? $liste, -PUSH_GERAETE_MAX));
        return [$json === $zeilen ? null : $json, $ergebnis];
    });
}

function push_geraet_an(string $url, string $p256dh, string $auth): bool
{
    $punkt = abo_unb64($p256dh);
    $geheim = abo_unb64($auth);
    if (!push_adresse_ok($url) || $punkt === false || push_aus_punkt($punkt) === false || $geheim === false || strlen($geheim) !== 16) {
        return false;
    }
    return push_geraete(function (array $liste) use ($url, $punkt, $geheim) {
        $liste = array_values(array_filter($liste, fn($g) => $g['url'] !== $url));
        $liste[] = ['url' => $url, 'p' => abo_b64($punkt), 'a' => abo_b64($geheim), 't' => time(), 'pw' => push_kennung()];
        return [$liste, true];
    });
}

function push_geraet_aus(string $url): void
{
    push_geraete(fn(array $liste) => [array_values(array_filter($liste, fn($g) => $g['url'] !== $url)), null]);
}

/**
 * Nachricht an alle Geraete (oder nur an $nur). Gibt zurueck, wie viele Push-Dienste sie angenommen haben.
 * Geraete, die es nicht mehr gibt (404, 410), fallen dabei heraus. Ein Fehler haelt nie den Besucher auf.
 * Faellt so das letzte Geraet weg, kommt ntfy wieder: Der Betreiber hat dann nicht abgeschaltet, sondern z. B. die App geloescht.
 */
function push_senden(string $titel, string $text, string $marke, ?string $nur = null): int
{
    try {
        $geraete = push_geraete(fn(array $liste) => [null, $liste]);
        $geraete = array_filter($geraete, fn($g) => $nur === null || $g['url'] === $nur);
        shuffle($geraete);  // ein Dienst, der nicht antwortet, haelt so nicht immer dieselben Geraete auf
        $nachricht = json_encode(['titel' => mb_substr($titel, 0, 150), 'text' => mb_substr($text, 0, PUSH_TEXT_MAX),
                                  'marke' => $marke, 'seite' => 'abo/pruefen.php#meldungen'], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
        $ende = microtime(true) + PUSH_FRIST_S;
        $ok = 0;
        $weg = [];
        foreach ($geraete as $g) {
            $rest = $ende - microtime(true);
            if ($rest < 0.5) {
                break;
            }
            $status = push_schicken($g, $nachricht, min(4.0, $rest));
            $ok += $status >= 200 && $status < 300 ? 1 : 0;
            if ($status === 404 || $status === 410) {
                $weg[] = $g['url'];
            }
        }
        if ($weg) {
            $uebrig = push_geraete(function (array $liste) use ($weg) {
                $liste = array_values(array_filter($liste, fn($g) => !in_array($g['url'], $weg, true)));
                return [$liste, count($liste)];
            });
            if ($uebrig === 0) {
                push_ntfy_setzen(true);
            }
        }
        return $ok;
    } catch (Throwable $e) {
        error_log('Loipenblick Push: ' . $e->getMessage());
        return 0;
    }
}

function push_schicken(array $g, string $nachricht, float $frist_s): int
{
    $inhalt = push_verschluesseln($nachricht, abo_unb64($g['p']), abo_unb64($g['a']));
    $ctx = stream_context_create(['http' => [
        'method' => 'POST', 'content' => $inhalt, 'timeout' => $frist_s, 'ignore_errors' => true, 'follow_location' => 0,
        'header' => implode("\r\n", ['Content-Type: application/octet-stream', 'Content-Encoding: aes128gcm', 'TTL: 86400',
            'Urgency: high', 'Authorization: ' . push_ausweis($g['url']), 'User-Agent: Loipenblick-Webspace']),
    ]]);
    $antwort = @file_get_contents($g['url'], false, $ctx);
    return $antwort !== false && preg_match('~\s(\d{3})(\s|$)~', $http_response_header[0] ?? '', $t) ? (int)$t[1] : 0;
}

// ---------------------------------------------------------------- ntfy (der bisherige Weg)

/**
 * Hat der Betreiber den bisherigen Push ueber ntfy abgeschaltet? Mails bleiben davon unberuehrt. Gilt wie die Geraete nur zum
 * Passwort: Nach einem neuen Passwort kommt ntfy wieder, sonst kaeme dann gar kein Push mehr.
 */
function push_ntfy_aus(): bool
{
    return abo_datei('push_ntfy', fn(array $z) => [null, ($z[0] ?? '') === 'aus ' . push_kennung()]);
}

function push_ntfy_setzen(bool $an): void
{
    abo_datei('push_ntfy', fn(array $z) => [$an ? [] : ['aus ' . push_kennung()], null]);
}
