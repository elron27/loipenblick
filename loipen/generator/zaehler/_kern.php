<?php
/*
 * Besucherzaehler von Loipenblick, Teil auf dem Webspace (B13, E-42).
 *
 * Zaehlt Seitenaufrufe und Besucher pro Tag, Seite, Gebiet und Loipe, ohne Cookies und ohne etwas
 * im Browser zu speichern. Gespeichert werden nur Summen pro Tag, auch bei der Verweildauer: Sekunden und Zahl
 * der gemessenen Ansichten je Seite, Gebiet und Loipe, nie wer wie lange da war.
 *
 * Besucher: Aus IP-Adresse und Browserkennung entsteht ein Pruefwert mit einem Zufallssalz, das
 * jeden Tag neu gewuerfelt und am naechsten Tag mit allen Pruefwerten verworfen wird. Die IP-Adresse
 * selbst wird nie gespeichert. Ein Besucher, der an zwei Tagen kommt, zaehlt zweimal; Besuche an
 * verschiedenen Tagen lassen sich nicht verbinden.
 *
 * Dateien im Datenordner beginnen mit "<?php exit; ?>", damit sie auch dann nicht lesbar sind,
 * wenn der Webserver .htaccess nicht beachtet.
 */
declare(strict_types=1);

const Z_SPERRE = "<?php exit; ?>\n";
const Z_SEITEN = ['heute', 'karte', 'loipen', 'gebiet', 'loipe', 'statistik', 'abdeckung', 'meine', 'sonst'];
const Z_MAX_BESUCHER_TAG = 100000;   // Obergrenze der Pruefwerte pro Tag (Schutz vor Flut)
const Z_MAX_BESUCHER_ANSCHLUSS = 50; // verschiedene Browser je Internetanschluss und Tag (Familie, Hotel, Mobilfunk)
const Z_MAX_AUFRUFE_ANSCHLUSS = 2000; // Aufrufe je Internetanschluss und Tag
const Z_MAX_DAUER_ANSCHLUSS = 1000;  // Zeitmeldungen je Internetanschluss und Tag
const Z_MAX_DAUER_S = 900;           // so viele Sekunden zaehlen je Meldung hoechstens (die App misst je Ansicht nicht laenger)
const Z_BOTS = '/bot|crawl|spider|slurp|curl|wget|python|httpx|aiohttp|java\/|go-http|okhttp|libwww|headless|'
    . 'phantom|selenium|playwright|puppeteer|lighthouse|pagespeed|gtmetrix|pingdom|uptime|monitor|statuscake|'
    . 'preview|facebookexternalhit|whatsapp|telegram|discord|slack|embedly|scan|check|feed|fetch/i';
const Z_GERAETE = ['handy', 'tablet', 'pc', 'app'];
const Z_MAX_HERKUNFT_TAG = 200;      // verschiedene Herkunftsseiten pro Tag, der Rest zaehlt als "andere"
// Bekannte Herkunft zusammenfassen: Muster auf den Namen der Seite -> Anzeige
const Z_HERKUNFT_GRUPPEN = [
    '/(^|\.)google\.[a-z.]+$/' => 'Google', '/(^|\.)bing\.com$/' => 'Bing', '/(^|\.)duckduckgo\.com$/' => 'DuckDuckGo',
    '/(^|\.)ecosia\.org$/' => 'Ecosia', '/(^|\.)(yahoo|search\.yahoo)\.[a-z.]+$/' => 'Yahoo', '/(^|\.)qwant\.com$/' => 'Qwant',
    '/(^|\.)startpage\.com$/' => 'Startpage', '/(^|\.)(facebook\.com|fb\.com|fb\.me)$/' => 'Facebook',
    '/(^|\.)instagram\.com$/' => 'Instagram', '/(^|\.)(t\.co|twitter\.com|x\.com)$/' => 'X (Twitter)',
    '/(^|\.)reddit\.com$/' => 'Reddit', '/(^|\.)(whatsapp\.com|wa\.me)$/' => 'WhatsApp',
    '/(^|\.)(chatgpt\.com|openai\.com)$/' => 'ChatGPT', '/(^|\.)perplexity\.ai$/' => 'Perplexity',
    '/(^|\.)bergfex\.[a-z]+$/' => 'bergfex',
];
const Z_LOGIN_VERSUCHE = 5;          // Anmeldungen je Anschluss und Stunde
const Z_LOGIN_VERSUCHE_ALLE = 30;    // ab so vielen Anmeldungen je Stunde nur noch ein Versuch je Anschluss
const Z_SITZUNG_S = 3600;            // so lange gilt die Anmeldung auf der Auswertungsseite

function z_einstellungen(): array
{
    static $e = null;
    if ($e === null) {
        $datei = __DIR__ . '/einstellungen.php';
        $e = is_file($datei) ? require $datei : [];
    }
    return $e;
}

function z_ziele(): array
{
    static $z = null;
    if ($z === null) {
        $datei = __DIR__ . '/ziele.php';
        $z = is_file($datei) ? require $datei : ['gebiete' => [], 'loipen' => []];
    }
    return $z;
}

function z_datenordner(): string
{
    $o = z_einstellungen()['datenordner'] ?? '';
    if ($o === '') {
        $o = __DIR__ . '/daten';
    } elseif ($o[0] !== '/') {
        $o = __DIR__ . '/' . $o;
    }
    if (!is_dir($o) && !@mkdir($o, 0700, true) && !is_dir($o)) {
        throw new RuntimeException('Datenordner des Zaehlers fehlt');
    }
    return $o;
}

/** Anschluss fuer die Grenzen: IPv6 nur mit dem Netz (/64), sonst haette ein einziger Anschluss beliebig viele Adressen. */
function z_adresse(): string
{
    $ip = (string) ($_SERVER['REMOTE_ADDR'] ?? '');
    $roh = @inet_pton($ip);
    if ($roh === false || strlen($roh) !== 16 || str_starts_with($roh, str_repeat("\0", 10) . "\xff\xff")) {
        return $ip;
    }
    return inet_ntop(substr($roh, 0, 8) . str_repeat("\0", 8)) . '/64';
}

function z_heute(?int $zeit = null): string
{
    $d = new DateTimeImmutable('@' . ($zeit ?? time()));
    return $d->setTimezone(new DateTimeZone('Europe/Berlin'))->format('Y-m-d');
}

/** JSON aus einer gesperrten Datei lesen. */
function z_lies(string $datei): ?array
{
    if (!is_file($datei)) {
        return null;
    }
    $roh = (string) file_get_contents($datei);
    if (strncmp($roh, Z_SPERRE, strlen(Z_SPERRE)) === 0) {
        $roh = substr($roh, strlen(Z_SPERRE));
    }
    $d = json_decode($roh, true);
    return is_array($d) ? $d : null;
}

/** JSON in eine gesperrte Datei schreiben, per Umbenennen, damit nie eine halbe Datei entsteht. */
function z_schreibe(string $datei, array $daten): void
{
    $tmp = $datei . '.tmp' . bin2hex(random_bytes(4));
    $inhalt = json_encode($daten, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_FORCE_OBJECT | JSON_THROW_ON_ERROR);
    // Erst wenn alles geschrieben ist, die alte Datei ersetzen: Bei voller Platte bleibt der alte Stand
    $ok = @file_put_contents($tmp, Z_SPERRE . $inhalt) === strlen(Z_SPERRE) + strlen($inhalt);
    @chmod($tmp, 0600);
    if (!$ok || !@rename($tmp, $datei)) {
        @unlink($tmp);
        throw new RuntimeException('Schreiben nicht moeglich: ' . basename($datei));
    }
}

/** Fuehrt $f unter einer exklusiven Sperre aus, damit gleichzeitige Aufrufe nichts verlieren. */
function z_gesperrt(callable $f)
{
    $sperre = fopen(z_datenordner() . '/.sperre', 'c');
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

/** Herkunft eines Einstiegs: nur der Name der Seite, bekannte Dienste zusammengefasst. Leer = direkt. */
function z_herkunft(string $host): string
{
    $host = strtolower(trim($host));
    if ($host === '') {
        return 'direkt';
    }
    if ($host === 'app') {
        return 'App oder Mailprogramm';
    }
    if (!preg_match('/^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/', $host) || strlen($host) > 80) {
        return 'andere';
    }
    $host = preg_replace('/^(www|m|l|lm)\./', '', $host);
    foreach (Z_HERKUNFT_GRUPPEN as $muster => $name) {
        if (preg_match($muster, $host)) {
            return $name;
        }
    }
    return $host;
}

function z_ist_bot(string $ua): bool
{
    return $ua === '' || strlen($ua) > 512 || preg_match(Z_BOTS, $ua) === 1;
}

/** Pruefwert des Besuchers fuer heute. Das Salz wechselt taeglich, alte Pruefwerte verfallen. */
function z_tagesdaten(string $heute): array
{
    $datei = z_datenordner() . '/heute.php';
    $d = z_lies($datei);
    if (!$d || ($d['tag'] ?? '') !== $heute) {
        $d = ['tag' => $heute, 'salz' => bin2hex(random_bytes(32)), 'besucher' => []];
    }
    return $d;
}

/** Nur bekannte Gebiete und Loipen; eine Loipenseite zaehlt auch fuer ihr Gebiet. */
function z_ziel(string $gebiet, string $loipe): array
{
    $ziele = z_ziele();
    $gebiet = isset($ziele['gebiete'][$gebiet]) ? $gebiet : '';
    $loipe = isset($ziele['loipen'][$loipe]) ? $loipe : '';
    if ($loipe !== '' && $gebiet === '') {
        $gebiet = (string) ($ziele['loipen'][$loipe][1] ?? '');
    }
    return [$gebiet, $loipe];
}

/**
 * Einen Aufruf zaehlen. $seite ist eine der Z_SEITEN, $gebiet ein Gebiets-Slug, $loipe eine Loipen-ID.
 * Unbekannte Werte werden verworfen, damit niemand beliebige Eintraege erzeugen kann.
 * Gibt true zurueck, wenn gezaehlt wurde.
 */
function z_zaehle(string $seite, string $gebiet, string $loipe, string $ip, string $ua, ?int $zeit = null,
                  ?array $einstieg = null): bool
{
    if (z_ist_bot($ua) || !in_array($seite, Z_SEITEN, true)) {
        return false;
    }
    [$gebiet, $loipe] = z_ziel($gebiet, $loipe);
    $heute = z_heute($zeit);
    // Einstieg (erster Aufruf je Seitenladen): Herkunft und Geraet, siehe app.js
    $herkunft = $einstieg !== null ? z_herkunft((string) ($einstieg['herkunft'] ?? '')) : '';
    $geraet = $einstieg !== null && in_array($einstieg['geraet'] ?? '', Z_GERAETE, true) ? $einstieg['geraet'] : '';
    return z_gesperrt(function () use ($seite, $gebiet, $loipe, $ip, $ua, $heute, $einstieg, $herkunft, $geraet) {
        $ordner = z_datenordner();
        $tag = z_tagesdaten($heute);
        $pruefwert = substr(hash_hmac('sha256', $ip . '|' . $ua, hex2bin($tag['salz'])), 0, 16);
        // Grenze je Anschluss, damit ein Einzelner die Zahlen nicht beliebig hochtreiben kann
        $a = substr(hash_hmac('sha256', $ip, hex2bin($tag['salz'])), 0, 16);
        [$aufrufe, $browser] = $tag['anschluss'][$a] ?? [0, 0];
        if ($aufrufe >= Z_MAX_AUFRUFE_ANSCHLUSS) {
            return false;
        }
        $neu = !isset($tag['besucher'][$pruefwert]);
        if ($neu) {
            if ($browser >= Z_MAX_BESUCHER_ANSCHLUSS || count($tag['besucher']) >= Z_MAX_BESUCHER_TAG) {
                return false;
            }
            $tag['besucher'][$pruefwert] = 1;
            $browser++;
        }
        $tag['anschluss'][$a] = [$aufrufe + 1, $browser];
        z_schreibe($ordner . '/heute.php', $tag);

        $monat = $ordner . '/monat-' . substr($heute, 0, 7) . '.php';
        $m = z_lies($monat) ?? [];
        $t = $m[$heute] ?? ['aufrufe' => 0, 'besucher' => 0, 'seiten' => [], 'gebiete' => [], 'loipen' => []];
        $t['aufrufe']++;
        if ($neu) {
            $t['besucher']++;
        }
        $t['seiten'][$seite] = ($t['seiten'][$seite] ?? 0) + 1;
        if ($gebiet !== '') {
            $t['gebiete'][$gebiet] = ($t['gebiete'][$gebiet] ?? 0) + 1;
        }
        if ($loipe !== '') {
            $t['loipen'][$loipe] = ($t['loipen'][$loipe] ?? 0) + 1;
        }
        if ($einstieg !== null) {
            $t['einstiege'] = ($t['einstiege'] ?? 0) + 1;
            $t['herkunft'] ??= [];
            if (!isset($t['herkunft'][$herkunft]) && count($t['herkunft']) >= Z_MAX_HERKUNFT_TAG) {
                $herkunft = 'andere';
            }
            $t['herkunft'][$herkunft] = ($t['herkunft'][$herkunft] ?? 0) + 1;
            if ($geraet !== '') {
                $t['geraete'][$geraet] = ($t['geraete'][$geraet] ?? 0) + 1;
            }
        }
        $m[$heute] = $t;
        ksort($m);
        z_schreibe($monat, $m);
        return true;
    });
}

/**
 * Verweildauer einer Ansicht zu den Summen des Tages zaehlen (B13 AK 9). $neu: erste Meldung dieser Ansicht; war die Seite
 * zwischendurch verdeckt, folgen weitere Meldungen ohne $neu. Nur wer heute schon als Besucher zaehlt, kann Zeit beitragen.
 * Je Anschluss wird nur die Zahl der Meldungen gemerkt (bis zum naechsten Tag), nie eine Zeit.
 */
function z_dauer(string $seite, string $gebiet, string $loipe, int $sekunden, bool $neu, string $ip, string $ua, ?int $zeit = null): bool
{
    if (z_ist_bot($ua) || !in_array($seite, Z_SEITEN, true) || $sekunden < 0) {
        return false;
    }
    $sekunden = min($sekunden, Z_MAX_DAUER_S);
    [$gebiet, $loipe] = z_ziel($gebiet, $loipe);
    $heute = z_heute($zeit);
    return z_gesperrt(function () use ($seite, $gebiet, $loipe, $sekunden, $neu, $ip, $ua, $heute) {
        $tag = z_tagesdaten($heute);
        $a = substr(hash_hmac('sha256', $ip, hex2bin($tag['salz'])), 0, 16);
        $meldungen = $tag['dauer'][$a] ?? 0;
        if (!isset($tag['besucher'][substr(hash_hmac('sha256', $ip . '|' . $ua, hex2bin($tag['salz'])), 0, 16)])
            || $meldungen >= Z_MAX_DAUER_ANSCHLUSS) {
            return false;
        }
        $monat = z_datenordner() . '/monat-' . substr($heute, 0, 7) . '.php';
        $m = z_lies($monat) ?? [];
        if (!isset($m[$heute])) {
            return false;
        }
        $tag['dauer'][$a] = $meldungen + 1;
        z_schreibe(z_datenordner() . '/heute.php', $tag);
        foreach (['seiten' => $seite, 'gebiete' => $gebiet, 'loipen' => $loipe] as $feld => $k) {
            if ($k !== '') {
                [$s, $n] = $m[$heute]['dauer'][$feld][$k] ?? [0, 0];
                $n += $neu ? 1 : 0;
                // Nie mehr als 15 Minuten je gemessener Ansicht: So hebt keine Folgemeldung (auch keine nach Mitternacht) den Schnitt darueber
                $m[$heute]['dauer'][$feld][$k] = [min($s + $sekunden, $n * Z_MAX_DAUER_S), $n];
            }
        }
        z_schreibe($monat, $m);
        return true;
    });
}

/** Alle Monate mit Daten, neueste zuerst. */
function z_monate(): array
{
    $monate = [];
    foreach (glob(z_datenordner() . '/monat-*.php') ?: [] as $f) {
        if (preg_match('/monat-(\d{4}-\d{2})\.php$/', $f, $treffer)) {
            $monate[] = $treffer[1];
        }
    }
    rsort($monate);
    return $monate;
}

function z_monat(string $monat): array
{
    if (!preg_match('/^\d{4}-\d{2}$/', $monat)) {
        return [];
    }
    return z_lies(z_datenordner() . '/monat-' . $monat . '.php') ?? [];
}

/** Summen eines Monats: Aufrufe, Besucher (Summe der Tagesbesucher), Ranglisten und Verweildauer als [Sekunden, Ansichten]. */
function z_auswerten(array $tage): array
{
    $felder = ['seiten', 'gebiete', 'loipen', 'herkunft', 'geraete'];
    $s = ['aufrufe' => 0, 'besucher' => 0, 'einstiege' => 0, 'tage' => count($tage),
        'dauer' => ['seiten' => [], 'gebiete' => [], 'loipen' => [], 'alle' => [0, 0]]] + array_fill_keys($felder, []);
    foreach ($tage as $t) {
        $s['aufrufe'] += $t['aufrufe'] ?? 0;
        $s['besucher'] += $t['besucher'] ?? 0;
        $s['einstiege'] += $t['einstiege'] ?? 0;
        foreach ($felder as $feld) {
            foreach ($t[$feld] ?? [] as $k => $n) {
                $s[$feld][$k] = ($s[$feld][$k] ?? 0) + $n;
            }
        }
        foreach ($t['dauer'] ?? [] as $feld => $werte) {
            foreach ($werte as $k => [$sek, $n]) {
                [$s0, $n0] = $s['dauer'][$feld][$k] ?? [0, 0];
                $s['dauer'][$feld][$k] = [$s0 + $sek, $n0 + $n];
                if ($feld === 'seiten') {  // jede Ansicht hat genau eine Seite
                    $s['dauer']['alle'][0] += $sek;
                    $s['dauer']['alle'][1] += $n;
                }
            }
        }
    }
    foreach ($felder as $feld) {
        arsort($s[$feld]);
    }
    return $s;
}

/** Durchschnittliche Sekunden aus [Sekunden, Ansichten], null = nichts gemessen. */
function z_schnitt(?array $d): ?int
{
    return $d && $d[1] > 0 ? (int) round($d[0] / $d[1]) : null;
}

/** 85 Sekunden als "1:25 min". */
function z_zeit(?int $s): string
{
    return $s === null ? '–' : sprintf('%d:%02d min', intdiv($s, 60), $s % 60);
}

/** Anzeigename eines Eintrags der Ranglisten. */
function z_name(string $feld, string $k): string
{
    $z = z_ziele();
    $loipe = $z['loipen'][$k] ?? null;
    return match ($feld) {
        'gebiete' => (string) ($z['gebiete'][$k] ?? $k),
        'loipen' => $loipe ? $loipe[0] . ' (' . ($z['gebiete'][$loipe[1]] ?? $loipe[1]) . ')' : 'Loipe nicht mehr im Bestand',
        'geraete' => ['handy' => 'Handy', 'tablet' => 'Tablet', 'pc' => 'PC oder Laptop', 'app' => 'Als App installiert'][$k] ?? $k,
        'seiten' => ['heute' => 'Heute', 'karte' => 'Karte', 'loipen' => 'Loipenliste', 'gebiet' => 'Gebietsseiten',
            'loipe' => 'Loipenseiten', 'statistik' => 'Statistik', 'abdeckung' => 'Abdeckung', 'meine' => 'Meine Loipen',
            'sonst' => 'Sonstige'][$k] ?? $k,
        default => $k,
    };
}

/**
 * Ranglisten nach Anzeigename zusammenfassen: Zwei Gebiete mit gleichem Namen (z. B. Holzkirchen aus zwei Quellen) und
 * Loipen, die es nicht mehr gibt, stehen sonst mehrfach in der Liste. Ergebnis: Name => ['n' => Aufrufe, 'd' => [Sekunden, Ansichten]],
 * absteigend nach Aufrufen.
 */
function z_gruppiert(string $feld, array $werte, ?array $dauer = null): array
{
    $aus = [];
    foreach ($werte as $k => $n) {
        $name = z_name($feld, (string) $k);
        $aus[$name]['n'] = ($aus[$name]['n'] ?? 0) + $n;
        if ($dauer !== null && isset($dauer[$k])) {
            $d = $aus[$name]['d'] ?? [0, 0];
            $aus[$name]['d'] = [$d[0] + $dauer[$k][0], $d[1] + $dauer[$k][1]];
        }
    }
    uasort($aus, fn($a, $b) => $b['n'] <=> $a['n']);
    return $aus;
}

/* ---------- Anmeldung fuer die Auswertung ---------- */

function z_geheimnis(): string
{
    $datei = z_datenordner() . '/geheimnis.php';
    if (!is_file($datei)) {
        $f = @fopen($datei, 'x');
        if ($f !== false) {
            fwrite($f, Z_SPERRE . bin2hex(random_bytes(32)) . "\n");
            fclose($f);
            @chmod($datei, 0600);
        }
    }
    $zeilen = file($datei, FILE_IGNORE_NEW_LINES) ?: [];
    $g = hex2bin(trim($zeilen[1] ?? ''));
    if ($g === false || strlen($g) !== 32) {
        throw new RuntimeException('Geheimnis des Zaehlers beschaedigt');
    }
    return $g;
}

function z_passwort_ok(string $passwort): bool
{
    $e = z_einstellungen();
    if (($e['passwort_pbkdf2'] ?? '') === '' || $passwort === '') {
        return false;
    }
    $h = hash_pbkdf2('sha256', $passwort, (string) $e['passwort_salz'], (int) $e['passwort_runden'], 64);
    return hash_equals((string) $e['passwort_pbkdf2'], $h);
}

/** Anmeldungen begrenzen. true = noch erlaubt. $zaehlen = true traegt den Versuch gleich ein, vor der Pruefung des Passworts. */
function z_login_erlaubt(string $ip, bool $zaehlen = false, ?int $zeit = null): bool
{
    $stunde = intdiv($zeit ?? time(), 3600);
    return z_gesperrt(function () use ($ip, $zaehlen, $stunde) {
        $datei = z_datenordner() . '/login.php';
        $d = z_lies($datei);
        if (!$d || ($d['stunde'] ?? 0) !== $stunde) {
            $d = ['stunde' => $stunde, 'alle' => 0, 'je' => []];
        }
        $k = substr(hash_hmac('sha256', $ip, z_geheimnis()), 0, 16);
        // Ist die gemeinsame Grenze erreicht, hat jeder Anschluss nur noch einen Versuch. Ganz gesperrt wird nicht,
        // sonst koennte ein Fremder den Betreiber mit falschen Passwoertern aussperren
        $je = $d['je'][$k] ?? 0;
        $ok = $je < ($d['alle'] < Z_LOGIN_VERSUCHE_ALLE ? Z_LOGIN_VERSUCHE : 1);
        if ($zaehlen && $ok) {
            $d['alle']++;
            $d['je'][$k] = ($d['je'][$k] ?? 0) + 1;
            z_schreibe($datei, $d);
        }
        return $ok;
    });
}

/** Signierte Anmeldung fuer eine Stunde, steckt nur im Formular (kein Cookie). */
function z_sitzung(?int $zeit = null): string
{
    $bis = ($zeit ?? time()) + Z_SITZUNG_S;
    return $bis . '.' . hash_hmac('sha256', 'auswertung:' . $bis, z_geheimnis());
}

function z_sitzung_ok(string $s, ?int $zeit = null): bool
{
    $teile = explode('.', $s, 2);
    if (count($teile) !== 2 || !ctype_digit($teile[0]) || (int) $teile[0] < ($zeit ?? time())) {
        return false;
    }
    return hash_equals(hash_hmac('sha256', 'auswertung:' . $teile[0], z_geheimnis()), $teile[1]);
}

function z_h($s): string
{
    return htmlspecialchars((string) $s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}
