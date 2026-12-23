<?php
/*
 * Mitmach-Seite von Loipenblick, Teil auf dem Webspace (E-47). Nur auf der Testseite, hinter einem Passwort.
 *
 * Stefan traegt dort fehlende Pflichtfelder von Hand ein, jeweils mit Quelle (Link oder Freitext). Die Eingaben liegen
 * im Datenordner auf dem Webspace und lassen sich als JSON exportieren (api.php, aktion export). Das Repo uebernimmt
 * sie mit scripts/mithilfe_uebernehmen.py in die Handschicht config/loipenfelder/mithilfe-stefan.yaml.
 *
 * Anmeldung ohne Cookie: Das Passwort ergibt ein signiertes Token (30 Tage), das die Seite im Browser des Handys
 * merkt. Auf dem Webspace liegt nur ein PBKDF2-Wert des Passworts. Dateien im Datenordner beginnen mit
 * "<?php exit; ?>", damit sie auch dann nicht lesbar sind, wenn der Webserver .htaccess nicht beachtet.
 */
declare(strict_types=1);

const M_SPERRE = "<?php exit; ?>\n";
const M_TOKEN_S = 30 * 86400;
const M_LOGIN_VERSUCHE = 5;        // falsche Passwoerter je Anschluss und Stunde
const M_LOGIN_VERSUCHE_ALLE = 30;  // ab so vielen falschen Passwoertern je Stunde nur noch ein Versuch je Anschluss
const M_MAX_EINTRAEGE = 20000;
const M_FELDER = ['schwierigkeit', 'technik', 'rundkurs', 'nachtloipe', 'laenge_km'];
const M_ZUSATZ = ['gpx_url', 'gpx_datei', 'notiz'];   // nur von der Loipenseite der Testversion (Entwicklermodus)
const M_WERTE = [
    'schwierigkeit' => ['leicht', 'mittel', 'schwer'],
    'technik' => ['klassisch', 'skating', 'beides'],
    'rundkurs' => [true, false],
    'nachtloipe' => [true, false],
];

function m_einstellungen(): array
{
    static $e = null;
    if ($e === null) {
        $datei = __DIR__ . '/einstellungen.php';
        $e = is_file($datei) ? require $datei : [];
    }
    return $e;
}

function m_datenordner(): string
{
    $o = m_einstellungen()['datenordner'] ?? '';
    if ($o === '') {
        $o = __DIR__ . '/daten';
    } elseif ($o[0] !== '/') {
        $o = __DIR__ . '/' . $o;
    }
    if (!is_dir($o) && !@mkdir($o, 0700, true) && !is_dir($o)) {
        throw new RuntimeException('Datenordner der Mitmach-Seite fehlt');
    }
    return $o;
}

/** Anschluss fuer die Grenzen: IPv6 nur mit dem Netz (/64), sonst haette ein einziger Anschluss beliebig viele Adressen. */
function m_adresse(): string
{
    $ip = (string) ($_SERVER['REMOTE_ADDR'] ?? '');
    $roh = @inet_pton($ip);
    if ($roh === false || strlen($roh) !== 16 || str_starts_with($roh, str_repeat("\0", 10) . "\xff\xff")) {
        return $ip;
    }
    return inet_ntop(substr($roh, 0, 8) . str_repeat("\0", 8)) . '/64';
}

function m_heute(?int $zeit = null): string
{
    $d = new DateTimeImmutable('@' . ($zeit ?? time()));
    return $d->setTimezone(new DateTimeZone('Europe/Berlin'))->format('Y-m-d');
}

function m_lies(string $datei): ?array
{
    if (!is_file($datei)) {
        return null;
    }
    $roh = (string) file_get_contents($datei);
    if (strncmp($roh, M_SPERRE, strlen(M_SPERRE)) === 0) {
        $roh = substr($roh, strlen(M_SPERRE));
    }
    $d = json_decode($roh, true);
    return is_array($d) ? $d : null;
}

function m_schreibe(string $datei, array $daten): void
{
    $tmp = $datei . '.tmp' . bin2hex(random_bytes(4));
    $inhalt = json_encode($daten, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_FORCE_OBJECT | JSON_THROW_ON_ERROR);
    // Erst wenn alles geschrieben ist, die alte Datei ersetzen: Bei voller Platte bleibt der alte Stand
    $ok = @file_put_contents($tmp, M_SPERRE . $inhalt) === strlen(M_SPERRE) + strlen($inhalt);
    @chmod($tmp, 0600);
    if (!$ok || !@rename($tmp, $datei)) {
        @unlink($tmp);
        throw new RuntimeException('Schreiben nicht moeglich: ' . basename($datei));
    }
}

function m_gesperrt(callable $f)
{
    $sperre = fopen(m_datenordner() . '/.sperre', 'c');
    if ($sperre === false) {
        throw new RuntimeException('Sperre nicht moeglich');
    }
    try {
        flock($sperre, LOCK_EX);
        return $f();
    } finally {
        flock($sperre, LOCK_UN);
        fclose($sperre);
    }
}

// ---------------------------------------------------------------- Anmeldung

function m_passwort_ok(string $passwort): bool
{
    $e = m_einstellungen();
    if (($e['passwort_pbkdf2'] ?? '') === '' || $passwort === '') {
        return false;
    }
    $ist = hash_pbkdf2('sha256', $passwort, (string) $e['passwort_salz'], (int) $e['passwort_runden']);
    return hash_equals((string) $e['passwort_pbkdf2'], $ist);
}

function m_token(?int $zeit = null): string
{
    $bis = ($zeit ?? time()) + M_TOKEN_S;
    return $bis . '.' . hash_hmac('sha256', 'mithilfe:' . $bis, (string) (m_einstellungen()['passwort_pbkdf2'] ?? ''));
}

function m_token_ok(string $token, ?int $zeit = null): bool
{
    if (!preg_match('/^(\d{9,12})\.([0-9a-f]{64})$/', $token, $m)) {
        return false;
    }
    $key = (string) (m_einstellungen()['passwort_pbkdf2'] ?? '');
    if ($key === '' || (int) $m[1] < ($zeit ?? time())) {
        return false;
    }
    return hash_equals(hash_hmac('sha256', 'mithilfe:' . $m[1], $key), $m[2]);
}

/** Zaehlt falsche Passwoerter je Stunde; mit $zaehlen = true wird ein Fehlversuch verbucht. */
function m_login_erlaubt(string $ip, bool $zaehlen = false): bool
{
    return m_gesperrt(function () use ($ip, $zaehlen) {
        $datei = m_datenordner() . '/login.php';
        $d = m_lies($datei) ?? [];
        $stunde = (string) intdiv(time(), 3600);
        if (($d['stunde'] ?? '') !== $stunde) {
            $d = ['stunde' => $stunde, 'ip' => [], 'alle' => 0];
        }
        $k = substr(hash_hmac('sha256', $ip, (string) (m_einstellungen()['passwort_pbkdf2'] ?? '')), 0, 16);
        if ($zaehlen) {
            $d['ip'][$k] = ($d['ip'][$k] ?? 0) + 1;
            $d['alle'] = ($d['alle'] ?? 0) + 1;
            m_schreibe($datei, $d);
        }
        // Ist die gemeinsame Grenze erreicht, hat jeder Anschluss nur noch einen Versuch. Ganz gesperrt wird nicht,
        // sonst koennte ein Fremder den Betreiber mit falschen Passwoertern aussperren
        return ($d['ip'][$k] ?? 0) < (($d['alle'] ?? 0) < M_LOGIN_VERSUCHE_ALLE ? M_LOGIN_VERSUCHE : 1);
    });
}

// ---------------------------------------------------------------- offene Felder und Eintraege

/** Die Liste der offenen Felder, vom NAS erzeugt (offen.php): {"stand": ..., "gebiete": [Karten in Reihenfolge]}. */
function m_offen(): array
{
    static $o = null;
    if ($o === null) {
        $datei = __DIR__ . '/offen.php';
        $o = is_file($datei) ? require $datei : ['stand' => null, 'gebiete' => []];
        $o['nach_slug'] = [];
        foreach ($o['gebiete'] as $k) {
            $o['nach_slug'][$k['slug']] = $k;
        }
    }
    return $o;
}

/** Alle Loipen und Gebiete (ziele.php): {"loipen": {id: [quelle_key, source_key, name, gebiet, region]}, "gebiete": {slug: region}}. */
function m_ziele(): array
{
    static $z = null;
    if ($z === null) {
        $datei = __DIR__ . '/ziele.php';
        $z = is_file($datei) ? require $datei : ['loipen' => [], 'gebiete' => []];
    }
    return $z;
}

function m_eintraege(): array
{
    $datei = m_datenordner() . '/eintraege.php';
    $alle = m_lies($datei);
    if ($alle === null && is_file($datei)) {   // nie mit leerem Stand weiterarbeiten, sonst ginge der alte verloren
        throw new RuntimeException('eintraege.php nicht lesbar');
    }
    return $alle ?? [];
}

function m_gpx_datei(string $id): string
{
    return m_datenordner() . '/gpx-' . preg_replace('/[^0-9a-f]/', '', $id) . '.php';
}

/** Eintrag mit Dateiinhalt fuer den Export. Aeltere Eintraege tragen den Inhalt noch selbst. */
function m_mit_datei(string $id, array $e): array
{
    if (($e['feld'] ?? '') === 'gpx_datei' && is_array($e['wert'] ?? null) && !isset($e['wert']['daten'])) {
        $e['wert']['daten'] = m_lies(m_gpx_datei($id))['daten'] ?? '';
    }
    return $e;
}

function m_kopf(int $code): void
{
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    header('X-Robots-Tag: noindex, nofollow');
}

function m_antwort(int $code, array $daten): never
{
    m_kopf($code);
    echo json_encode($daten, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    exit;
}

/** Eintrag ohne Dateiinhalt (fuer Listen; der Export liefert die Datei mit). */
function m_ohne_datei(array $e): array
{
    if (($e['feld'] ?? '') === 'gpx_datei' && is_array($e['wert'] ?? null)) {
        unset($e['wert']['daten']);
    }
    return $e;
}

/** Prueft eine Eingabe der Seite und macht daraus einen Eintrag; Fehler als Text. Gleiche Regeln wie loipen/mithilfe.py. */
function m_eintrag_aus(array $e, array $karte): array
{
    $ziele = m_ziele();
    $art = (string) ($e['art'] ?? '');
    $feld = (string) ($e['feld'] ?? '');
    $wert = $e['wert'] ?? null;
    $quelle = trim((string) ($e['quelle'] ?? ''));
    if (mb_strlen($quelle) < 3 || mb_strlen($quelle) > 500) {
        return [null, 'Quelle fehlt (Link oder Freitext, mindestens 3 Zeichen)'];
    }
    $url = preg_match('#^https?://[^\s<>"\']{4,480}$#i', $quelle) ? $quelle : null;
    $eintrag = ['art' => $art, 'gebiet' => $karte['slug'], 'region' => $karte['region'], 'feld' => $feld,
        'quelle' => $quelle, 'quelle_url' => $url, 'geprueft_am' => m_heute(), 'erfasst' => gmdate('c')];
    if ($art === 'parkplatz') {
        $w = is_array($wert) ? $wert : [];
        $name = trim((string) ($w['name'] ?? ''));
        if ($name === '' || mb_strlen($name) > 120) {
            return [null, 'Parkplatz braucht einen Namen'];
        }
        $text = trim((string) ($w['gebuehr_text'] ?? ''));
        $eur = $w['gebuehr_eur_tag'] ?? null;
        if ($eur !== null && (!is_numeric($eur) || $eur < 0 || $eur > 100)) {
            return [null, 'Gebühr pro Tag unplausibel'];
        }
        if ($text === '' && $eur === null) {
            return [null, 'Parkplatz ' . $name . ': Gebühr oder „kostenlos“ angeben'];
        }
        $p = ['name' => $name, 'gebuehr_text' => mb_substr($text, 0, 200), 'gebuehr_eur_tag' => $eur === null ? null : (float) $eur];
        if (isset($w['lat']) && $w['lat'] !== '' && $w['lat'] !== null) {
            $lat = (float) $w['lat'];
            $lon = (float) ($w['lon'] ?? 0);
            if ($lat < 45 || $lat > 56 || $lon < 5 || $lon > 18) {
                return [null, 'Koordinate liegt nicht im deutschsprachigen Raum'];
            }
            $p['lat'] = round($lat, 6);
            $p['lon'] = round($lon, 6);
        }
        $eintrag['feld'] = 'parkplatz';
        $eintrag['wert'] = $p;
        $eintrag['schluessel'] = 'p|' . $karte['slug'] . '|' . mb_strtolower($name);
        return [$eintrag, null];
    }
    if ($art === 'loipe' && in_array($feld, M_ZUSATZ, true)) {
        if ($feld === 'gpx_datei') {
            $w = is_array($wert) ? $wert : [];
            $roh = base64_decode((string) ($w['daten'] ?? ''), true);
            if ($roh === false || $roh === '' || strlen($roh) > 1500000 || stripos(substr($roh, 0, 4000), '<gpx') === false) {
                return [null, 'Keine gültige GPX-Datei (bis 1,5 MB, muss <gpx> enthalten)'];
            }
            $name = preg_replace('/[^A-Za-z0-9._ -]/', '_', basename((string) ($w['name'] ?? 'strecke.gpx')));
            $lid = (int) ($e['loipe_id'] ?? 0);
            $z = $ziele['loipen'][$lid] ?? null;
            if ($z === null || $z[3] !== $karte['slug']) {
                return [null, 'Loipe unbekannt'];
            }
            $eintrag['wert'] = ['name' => mb_substr($name, 0, 100), 'daten' => base64_encode($roh), 'bytes' => strlen($roh)];
            $eintrag += ['loipe_id' => $lid, 'loipe_name' => $z[2], 'quelle_key' => $z[0], 'source_key' => $z[1]];
            $eintrag['schluessel'] = 'l|' . $lid . '|gpx_datei';
            return [$eintrag, null];
        }
        $text = trim((string) $wert);
        if ($feld === 'gpx_url' && !preg_match('#^https?://[^\s<>"\']{4,480}$#i', $text)) {
            return [null, 'GPX-Link muss eine https-Adresse sein'];
        }
        if ($feld === 'notiz' && (mb_strlen($text) < 3 || mb_strlen($text) > 500)) {
            return [null, 'Notiz: 3 bis 500 Zeichen'];
        }
        $lid = (int) ($e['loipe_id'] ?? 0);
        $z = $ziele['loipen'][$lid] ?? null;
        if ($z === null || $z[3] !== $karte['slug']) {
            return [null, 'Loipe unbekannt'];
        }
        $eintrag['wert'] = $text;
        $eintrag += ['loipe_id' => $lid, 'loipe_name' => $z[2], 'quelle_key' => $z[0], 'source_key' => $z[1]];
        $eintrag['schluessel'] = 'l|' . $lid . '|' . $feld . ($feld === 'notiz' ? '|' . substr(sha1(mb_strtolower($text)), 0, 8) : '');
        return [$eintrag, null];
    }
    if (!in_array($art, ['loipe', 'gebiet'], true) || !in_array($feld, M_FELDER, true)) {
        return [null, 'Unbekannte Eingabe'];
    }
    if ($wert === 'keine_angabe') {
        if ($url === null) {
            return [null, '„Quelle nennt nichts“ braucht einen Link als Quelle'];
        }
    } elseif ($feld === 'laenge_km') {
        if ($art !== 'loipe' || !is_numeric($wert) || $wert < 0.1 || $wert > 200) {
            return [null, 'Länge unplausibel (0,1 bis 200 km, nur je Loipe)'];
        }
        $wert = round((float) $wert, 2);
    } elseif (!in_array($wert, M_WERTE[$feld], true)) {
        return [null, 'Wert für ' . $feld . ' nicht erlaubt'];
    }
    $eintrag['wert'] = $wert;
    if ($art === 'loipe') {
        $lid = (int) ($e['loipe_id'] ?? 0);
        $z = $ziele['loipen'][$lid] ?? null;
        if ($z === null || $z[3] !== $karte['slug']) {
            return [null, 'Loipe unbekannt'];
        }
        $eintrag += ['loipe_id' => $lid, 'loipe_name' => $z[2], 'quelle_key' => $z[0], 'source_key' => $z[1]];
        $eintrag['schluessel'] = 'l|' . $lid . '|' . $feld;
    } else {
        $eintrag['schluessel'] = 'g|' . $karte['slug'] . '|' . $feld;
    }
    return [$eintrag, null];
}
