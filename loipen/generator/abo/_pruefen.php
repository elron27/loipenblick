<?php
/*
 * Betreiber-Bereich: Anmeldung, alle Meldungen von Besuchern (M11, E-49) und die Zahlen des Besucherzaehlers (M12, E-50).
 * Push an seine Geraete steht in _push.php (M13).
 *
 * Drei Arten:
 *   langlauf  Meldungen "Ich war heute da" (oeffentlich, _meldungen.php)
 *   hinweis   "Angabe falsch? Melden" (nur fuer den Betreiber, hinweise_besucher.php im Datenordner)
 *   angabe    "Weißt du das?" bei einem fehlenden Wert (M14, angabe.php): erscheint erst, wenn der Betreiber sie behaelt
 *
 * Anmeldung ohne Cookie: Das Passwort ergibt ein signiertes Token (30 Tage), das die Seite im Browser des Betreibers
 * merkt und bei jeder Anfrage im POST-Rumpf mitschickt. Auf dem Webspace liegt nur ein PBKDF2-Wert des Passworts;
 * signiert wird mit dem Geheimnis des Webspace. Ein neues Passwort macht alte Token ungueltig.
 */
declare(strict_types=1);
require_once __DIR__ . '/_meldungen.php';
require_once __DIR__ . '/_push.php';

const PRUEFEN_TOKEN_S = 30 * 86400;
const PRUEFEN_VERSUCHE = 8;         // Anmeldungen je Anschluss und Stunde
const PRUEFEN_VERSUCHE_ALLE = 60;   // ab so vielen Anmeldungen je Stunde nur noch ein Versuch je Anschluss
const PRUEFEN_LISTE_MAX = 500;
const HINWEIS_TAGE = 30;
const HINWEIS_MAX = 1000;

function pruefen_eingerichtet(): bool
{
    return meldungen_aktiv() && (abo_einstellungen()['pruefen_pbkdf2'] ?? '') !== '';
}

function pruefen_versuch_erlaubt(): bool
{
    // Erst der Anschluss: So verbraucht ein einzelner hoechstens 8 der 60 gemeinsamen Versuche
    return abo_limit('pruefen', abo_adresse(), PRUEFEN_VERSUCHE, 3600)
        && (abo_limit('pruefen_alle', '', PRUEFEN_VERSUCHE_ALLE, 3600) || abo_limit('pruefen_knapp', abo_adresse(), 1, 3600));
}

function pruefen_passwort_ok(string $passwort): bool
{
    $e = abo_einstellungen();
    if (($e['pruefen_pbkdf2'] ?? '') === '' || $passwort === '' || strlen($passwort) > 500) {
        return false;
    }
    return hash_equals($e['pruefen_pbkdf2'], hash_pbkdf2('sha256', $passwort, $e['pruefen_salz'], (int)$e['pruefen_runden']));
}

function pruefen_signatur(string $bis): string
{
    return abo_hmac('pruefen', $bis . '|' . abo_einstellungen()['pruefen_pbkdf2']);
}

function pruefen_token(): string
{
    $bis = (string)(time() + PRUEFEN_TOKEN_S);
    return $bis . '.' . pruefen_signatur($bis);
}

function pruefen_token_ok(string $token): bool
{
    return preg_match('/^(\d{9,12})\.([0-9a-f]{64})$/D', $token, $t) === 1
        && (int)$t[1] >= time() && hash_equals(pruefen_signatur($t[1]), $t[2]);
}

// ---------------------------------------------------------------- Hinweise "Angabe falsch?"

/** Wie meldungen_bearbeiten, fuer Hinweise und Angaben: nach 30 Tagen oder 24 h nach dem Loeschen weg. */
function hinweise_bearbeiten(callable $aendern, string $datei = 'hinweise_besucher'): mixed
{
    return abo_datei($datei, function (array $zeilen) use ($aendern) {
        $liste = [];
        foreach ($zeilen as $z) {
            $h = json_decode($z, true);
            if (is_array($h) && ($h['t'] ?? 0) > time() - HINWEIS_TAGE * 86400
                && (empty($h['weg']) || $h['weg'] >= time() - MELDUNG_PAPIERKORB_S)) {
                $liste[] = $h;
            }
        }
        [$neu, $ergebnis] = $aendern($liste);
        $neu = array_slice($neu ?? $liste, -HINWEIS_MAX);
        $json = array_map(fn($h) => json_encode($h, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES), $neu);
        return [$json === $zeilen ? null : $json, $ergebnis];
    });
}

/** Die Kontaktadresse steht nur in der Mail an den Betreiber, hier nur, dass es eine gibt. */
function hinweis_merken(string $ziel, string $art, string $text, bool $kontakt): void
{
    $h = ['id' => bin2hex(random_bytes(8)), 'ziel' => $ziel, 't' => time(), 'art' => $art, 'text' => $text, 'kontakt' => $kontakt];
    hinweise_bearbeiten(function (array $liste) use ($h) {
        $liste[] = $h;
        return [$liste, null];
    });
}

// ---------------------------------------------------------------- Angaben "Weißt du das?" (M14)

const ANGABE_AUSWAHL = [
    'schwierigkeit' => ['leicht' => 'leicht', 'mittel' => 'mittel', 'schwer' => 'schwer'],
    'technik' => ['klassisch' => 'klassisch', 'skating' => 'Skating', 'beides' => 'klassisch und Skating'],
    'rundkurs' => ['ja' => 'ja', 'nein' => 'nein'],
    'nachtloipe' => ['ja' => 'ja', 'nein' => 'nein'],
];
const ANGABE_NAMEN = [
    'schwierigkeit' => 'Schwierigkeit', 'technik' => 'Technik', 'rundkurs' => 'Rundkurs', 'nachtloipe' => 'Flutlicht',
    'laenge_km' => 'Länge', 'parkgebuehr' => 'Parkgebühr', 'loipengebuehr' => 'Loipengebühr im ganzen Gebiet',
];

/** Wonach die Seite fragt: "l:12|parkgebuehr|47.63210,11.70120" -> "€|Parkplatz Kreuth", erzeugt vom NAS. */
function angabe_luecken(): array
{
    static $l = null;
    return $l ??= is_file(__DIR__ . '/luecken.php') ? require __DIR__ . '/luecken.php' : [];
}

/** "Parkgebühr: 5 € pro Tag" */
function angabe_text(array $a): string
{
    $w = $a['wert'];
    if (isset(ANGABE_AUSWAHL[$a['feld']])) {
        $w = ANGABE_AUSWAHL[$a['feld']][$w] ?? $w;
    } elseif ($w === 'kostet') {
        $w = 'kostet etwas, Betrag unbekannt';
    } elseif ($w !== 'kostenlos') {
        $w = str_replace('.', ',', $a['feld'] === 'laenge_km' ? rtrim(rtrim($w, '0'), '.') . ' km'
            : preg_replace('/\.00$/', '', $w) . ' ' . $a['einheit'] . ' pro Tag');
    }
    return ANGABE_NAMEN[$a['feld']] . ': ' . $w;
}

/** Was das NAS von einer Angabe bekommt, wenn der Betreiber sie bestaetigt oder das zuruecknimmt. */
function angabe_ans_nas(array $a, bool $bestaetigt): void
{
    abo_warteschlange_anhaengen($bestaetigt
        ? ['typ' => 'angabe_bestaetigt', 'zeit' => gmdate('c')] + array_intersect_key($a, array_flip(['id', 'ziel', 'gebiet', 'feld', 'ort', 'wert']))
        : ['typ' => 'angabe_zurueck', 'id' => $a['id'], 'zeit' => gmdate('c')]);
}

// ---------------------------------------------------------------- Liste und Entscheidung

/** Eintrag fuer die Uebersicht. Der Anschluss-Hash geht auch an den Betreiber nicht hinaus. */
function pruefen_eintrag(string $sorte, array $m): array
{
    $e = [
        'sorte' => $sorte, 'id' => $m['id'], 'ziel' => $m['ziel'], 'name' => abo_ziele()[$m['ziel']] ?? 'Loipe nicht mehr auf der Seite',
        'zeit' => gmdate('c', (int)$m['t']), 'text' => (string)($m['text'] ?? ''), 'geprueft' => !empty($m['geprueft']),
        'geloescht' => !empty($m['weg']), 'zurueck' => isset($m['vor']),
    ];
    if ($sorte === 'hinweis') {
        return $e + ['was' => MELDE_ARTEN[$m['art']] ?? '', 'kontakt' => !empty($m['kontakt'])];
    }
    if ($sorte === 'angabe') {
        return $e + ['was' => angabe_text($m), 'ort' => $m['ort_name'], 'mal' => $m['mal']];
    }
    return $e + [
        'wann' => MELDUNG_WANN[$m['wann']] ?? '', 'spur' => meldung_woerter((string)$m['spur'], MELDUNG_SPUR, ' + '),
        'schnee' => meldung_woerter((string)$m['schnee'], MELDUNG_SCHNEE, ' + '), 'technik' => MELDUNG_TECHNIK[$m['technik'] ?? ''] ?? '',
        'sichtbar' => meldung_sichtbar($m), 'text_wartet' => ($m['text'] ?? '') !== '' && !meldung_text_frei($m) && empty($m['zu']),
        'gruende' => array_values(array_map(fn($g) => MELDUNG_GRUENDE[$g] ?? 'Sonstiges', $m['gruende'] ?? [])),
    ];
}

/** Offene zuerst, dann die neuesten. */
function pruefen_liste(): array
{
    $alle = array_merge(
        array_map(fn($m) => pruefen_eintrag('langlauf', $m), meldungen_bearbeiten(fn(array $l) => [null, $l])),
        array_map(fn($h) => pruefen_eintrag('hinweis', $h), hinweise_bearbeiten(fn(array $l) => [null, $l])),
        array_map(fn($a) => pruefen_eintrag('angabe', $a), hinweise_bearbeiten(fn(array $l) => [null, $l], 'angaben_besucher')),
    );
    $offen = fn(array $e): bool => !$e['geprueft'] && !$e['geloescht'];
    usort($alle, fn($a, $b) => [$offen($b), $b['zeit']] <=> [$offen($a), $a['zeit']]);
    return [
        'stunden' => meldungen_stunden(), 'hinweis_tage' => HINWEIS_TAGE, 'gesamt' => count($alle),
        'offen' => count(array_filter($alle, $offen)), 'meldungen' => array_slice($alle, 0, PRUEFEN_LISTE_MAX),
    ];
}

/** Felder, die eine Entscheidung aendert. Ihr Stand davor steht in "vor", bis die naechste Entscheidung faellt. */
const PRUEFEN_FELDER = ['frei', 'zu', 'b', 'gruende', 'geprueft', 'weg'];

function pruefen_entscheiden(array $m, string $aktion): ?array
{
    if ($aktion === 'zurueck') {
        if (!isset($m['vor'])) {
            return null;
        }
        $vor = $m['vor'];
        $m = array_diff_key($m, array_flip(PRUEFEN_FELDER), ['vor' => 1]);
        return $m + $vor;
    }
    if ($aktion === 'behalten' ? (!empty($m['geprueft']) && empty($m['weg']) && empty($m['zu'])) : !empty($m['weg'])) {
        return $m;  // schon so entschieden, z. B. eine wiederholte Anfrage
    }
    $m['vor'] = array_intersect_key($m, array_flip(PRUEFEN_FELDER));
    if ($aktion === 'loeschen') {
        $m['weg'] = time();
        return $m;
    }
    unset($m['weg'], $m['zu'], $m['gruende']);
    return array_merge($m, ['frei' => true, 'b' => [], 'geprueft' => time()]);
}

/**
 * Fuehrt behalten, loeschen oder zurueck aus. Gibt den neuen Eintrag zurueck, null wenn es ihn nicht (mehr) gibt.
 * $gesehen: so viele Beanstandungen zeigte die Karte. Sind es inzwischen mehr, gilt "behalten" nicht (false).
 */
function pruefen_ausfuehren(string $sorte, string $id, string $aktion, int $gesehen = 0): array|false|null
{
    $f = function (array $liste) use ($id, $aktion, $gesehen) {
        foreach ($liste as $i => $m) {
            if ($m['id'] === $id) {
                if ($aktion === 'behalten' && count($m['gruende'] ?? []) > $gesehen) {
                    return [null, false];
                }
                $neu = pruefen_entscheiden($m, $aktion);
                if ($neu === null) {
                    return [null, null];
                }
                $liste[$i] = $neu;
                return [$liste, [$m, $neu]];
            }
        }
        return [null, null];
    };
    $ergebnis = match ($sorte) {
        'hinweis' => hinweise_bearbeiten($f),
        'angabe' => hinweise_bearbeiten($f, 'angaben_besucher'),
        default => meldungen_bearbeiten($f),
    };
    if (!is_array($ergebnis)) {
        return $ergebnis;
    }
    [$alt, $neu] = $ergebnis;
    if ($sorte === 'langlauf' && empty($alt['weg']) !== empty($neu['weg'])) {  // M8 AK 3: zaehlt am NAS nicht mehr bzw. wieder
        abo_warteschlange_anhaengen(['typ' => empty($neu['weg']) ? 'langlauf_meldung_zurueck' : 'langlauf_meldung_entfernt',
                                     'id' => $id, 'zeit' => gmdate('c')]);
    }
    $gilt = fn(array $a): bool => !empty($a['geprueft']) && empty($a['weg']);
    if ($sorte === 'angabe' && $gilt($alt) !== $gilt($neu)) {
        angabe_ans_nas($neu, $gilt($neu));
    }
    return pruefen_eintrag($sorte, $neu);
}

// ---------------------------------------------------------------- Besucherzaehler (M12)

/** Laedt den Besucherzaehler, wenn es ihn auf dieser Seite gibt. */
function besucher_da(): bool
{
    $kern = __DIR__ . '/../zaehler/_kern.php';
    if (!is_file($kern) || !is_file(__DIR__ . '/../zaehler/einstellungen.php')) {
        return false;
    }
    require_once $kern;
    return true;
}

/** Zahlen eines Monats, dieselben wie auf zaehler/auswertung.php. Ohne Monat der neueste. */
function besucher_monat(string $monat, string $zeitraum = 'monat', bool $alle = false): array
{
    $monate = z_monate();
    if (!in_array($monat, $monate, true)) {
        $monat = $monate[0] ?? substr(z_heute(), 0, 7);
    }
    $gesamt = null;
    if ($zeitraum === 'gesamt') {  // M12 AK 8: alles seit Zaehlbeginn; aufbewahrt wird jeder Tag (Monatsdateien werden nie geloescht)
        $tage = [];
        $gesamt = ['verlauf' => [], 'seit' => '', 'herkunft_ab' => '', 'dauer_ab' => ''];
        foreach (array_reverse($monate) as $m) {
            $summe = [0, 0, 0];
            foreach (z_monat($m) as $tag => $t) {
                $tage[$tag] = $t;
                $summe = [$summe[0] + ($t['besucher'] ?? 0), $summe[1] + ($t['aufrufe'] ?? 0), $summe[2] + 1];
                $gesamt['seit'] = $gesamt['seit'] ?: $tag;
                if (!empty($t['einstiege'])) { $gesamt['herkunft_ab'] = $gesamt['herkunft_ab'] ?: $tag; }
                if (!empty($t['dauer'])) { $gesamt['dauer_ab'] = $gesamt['dauer_ab'] ?: $tag; }
            }
            $gesamt['verlauf'][] = [$m, ...$summe];
        }
        ksort($tage);
    } elseif (in_array($zeitraum, ['heute', 'gestern', '7tage'], true)) {  // M12 AK 6: Zeitraum statt Monat, ueber die Monatsgrenze hinweg
        $von = z_heute(strtotime(['heute' => 'today', 'gestern' => 'yesterday', '7tage' => '-6 days'][$zeitraum] . ' 12:00 Europe/Berlin'));
        $bis = $zeitraum === 'gestern' ? $von : z_heute();
        $tage = [];
        foreach (array_unique([substr($von, 0, 7), substr($bis, 0, 7)]) as $m) {
            foreach (z_monat($m) as $tag => $t) {
                if ($tag >= $von && $tag <= $bis) {
                    $tage[$tag] = $t;
                }
            }
        }
        ksort($tage);
    } else {
        $zeitraum = 'monat';
        $tage = z_monat($monat);
    }
    $s = z_auswerten($tage);
    $listen = [];
    foreach (['herkunft' => 15, 'geraete' => 10, 'gebiete' => 10, 'loipen' => 10, 'seiten' => 20] as $feld => $max) {
        $listen[$feld] = [];
        $g = z_gruppiert($feld, $s[$feld], $s['dauer'][$feld] ?? null);
        foreach (array_slice($g, 0, $alle ? null : $max, true) as $name => $w) {
            $listen[$feld][] = [(string)$name, $w['n'], ...(isset($s['dauer'][$feld]) ? [z_schnitt($w['d'] ?? null)] : [])];
        }
    }
    $heute = z_monat(substr(z_heute(), 0, 7))[z_heute()] ?? [];
    return ($gesamt ?? []) + [
        'zeitraum' => $zeitraum, 'monat' => $monat, 'monate' => $monate ?: [$monat], 'heute' => [$heute['besucher'] ?? 0, $heute['aufrufe'] ?? 0],
        'besucher' => $s['besucher'], 'aufrufe' => $s['aufrufe'], 'dauer' => z_schnitt($s['dauer']['alle']), 'listen' => $listen,
        'tage' => array_map(fn($tag, $t) => [$tag, $t['besucher'] ?? 0, $t['aufrufe'] ?? 0], array_keys($tage), $tage),
    ];
}

/** Zwei Zahlen fuer die Zeile auf der Startseite der App: offene Meldungen und Besucher heute (null = kein Zaehler). */
function pruefen_kurz(): array
{
    return ['offen' => pruefen_liste()['offen'], 'besucher' => besucher_da() ? besucher_monat('')['heute'][0] : null];
}
