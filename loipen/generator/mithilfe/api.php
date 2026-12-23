<?php
/*
 * Schnittstelle der Mitmach-Seite (E-47). Nur POST mit JSON, jede Aktion ausser "anmelden" braucht das Token.
 *
 *   anmelden {passwort}            -> {token}
 *   liste                          -> {stand, gebiete: [...], eintraege}
 *   gebiet {slug}                  -> {karte, eintraege}
 *   speichern {eintraege: [...]}   -> {gespeichert, fehler: [...]}
 *   loeschen {id}                  -> {geloescht}
 *   export                         -> {eintraege: [...]}   (fuer scripts/mithilfe_uebernehmen.py)
 *   ziele                          -> {loipen: {id: [quelle_key, source_key, name, gebiet, region]}, gebiete}   (fuer scripts/gpx_liste_uebernehmen.py)
 */
declare(strict_types=1);
require __DIR__ . '/_kern.php';

set_exception_handler(function (Throwable $e): void {
    error_log('Loipenblick-Mithilfe: ' . $e->getMessage());
    m_antwort(500, ['fehler' => 'Speichern oder Lesen auf dem Webspace nicht möglich. Es wurde nichts geändert.']);
});

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    m_antwort(405, ['fehler' => 'nur POST']);
}
if (($_SERVER['HTTP_SEC_FETCH_SITE'] ?? 'same-origin') === 'cross-site') {
    m_antwort(403, ['fehler' => 'nicht erlaubt']);
}
if (strlen((string) file_get_contents('php://input')) > 2500000) {
    m_antwort(413, ['fehler' => 'zu gross']);
}
$in = json_decode((string) file_get_contents('php://input'), true);
if (!is_array($in)) {
    m_antwort(400, ['fehler' => 'kein JSON']);
}
if (($in['aktion'] ?? '') !== 'anmelden' && (m_einstellungen()['passwort_pbkdf2'] ?? '') === '') {
    m_antwort(503, ['fehler' => 'Die Mitmach-Seite ist nicht eingerichtet (LOIPEN_MITHILFE_PASSWORT fehlt).']);
}

switch ($in['aktion'] ?? '') {
    case 'anmelden':
        $ip = m_adresse();
        if (!m_login_erlaubt($ip)) {
            m_antwort(429, ['fehler' => 'Zu viele falsche Versuche. Bitte in einer Stunde noch einmal.']);
        }
        if (!m_passwort_ok((string) ($in['passwort'] ?? ''))) {
            m_login_erlaubt($ip, true);
            sleep(1);
            m_antwort(403, ['fehler' => 'Das Passwort stimmt nicht.']);
        }
        m_antwort(200, ['token' => m_token()]);
}

if (!m_token_ok((string) ($in['token'] ?? ''))) {
    m_antwort(401, ['fehler' => 'Anmeldung abgelaufen']);
}

switch ($in['aktion'] ?? '') {
    case 'liste':
        $offen = m_offen();
        $alle = m_eintraege();
        $je = [];
        foreach ($alle as $e) {
            $je[$e['gebiet']] = ($je[$e['gebiet']] ?? 0) + 1;
        }
        $g = [];
        foreach ($offen['gebiete'] as $k) {
            $g[] = ['slug' => $k['slug'], 'name' => $k['name'], 'region_name' => $k['region_name'], 'land' => $k['land'],
                'loipen' => count($k['loipen']), 'anzahl' => $k['anzahl'], 'parkplaetze' => count($k['parkplaetze']),
                'ohne_parkplatz' => $k['ohne_parkplatz'], 'eingetragen' => $je[$k['slug']] ?? 0];
        }
        m_antwort(200, ['stand' => $offen['stand'], 'gebiete' => $g, 'eintraege' => count($alle)]);

    case 'gebiet':
        $slug = (string) ($in['slug'] ?? '');
        $karte = m_offen()['nach_slug'][$slug] ?? null;
        $eigene = array_values(array_filter(m_eintraege(), fn($e) => ($e['gebiet'] ?? '') === $slug));
        if ($karte === null && !$eigene) {
            m_antwort(404, ['fehler' => 'Gebiet unbekannt oder nichts mehr offen']);
        }
        m_antwort(200, ['karte' => $karte, 'eintraege' => array_map('m_ohne_datei', $eigene)]);

    case 'speichern':
        $liste = $in['eintraege'] ?? null;
        if (!is_array($liste) || !$liste || count($liste) > 300) {
            m_antwort(400, ['fehler' => 'keine Eingaben']);
        }
        $neu = [];
        $fehler = [];
        foreach ($liste as $roh) {
            $slug = is_array($roh) ? (string) ($roh['gebiet'] ?? '') : '';
            // Jedes Gebiet der Seite ist erlaubt (Entwicklermodus auf der Loipenseite), nicht nur die mit offenen Feldern
            $region = m_ziele()['gebiete'][$slug] ?? (m_offen()['nach_slug'][$slug]['region'] ?? null);
            if ($region === null) {
                $fehler[] = 'Gebiet ' . $slug . ' unbekannt';
                continue;
            }
            $karte = ['slug' => $slug, 'region' => $region];
            [$e, $f] = m_eintrag_aus($roh, $karte);
            if ($f !== null) {
                $fehler[] = $f;
            } else {
                $neu[] = $e;
            }
        }
        if ($fehler) {   // alles oder nichts, damit Stefan nach der Korrektur nicht doppelt eintraegt
            m_antwort(422, ['gespeichert' => 0, 'fehler' => $fehler]);
        }
        $n = m_gesperrt(function () use ($neu) {
            $alle = m_eintraege();
            $weg = [];
            $gpx = [];   // GPX-Inhalte liegen je in einer eigenen Datei, sonst passt die Sammeldatei nicht mehr in den Speicher
            foreach ($neu as $e) {
                foreach ($alle as $id => $alt) {   // derselbe Wert wird ersetzt, nicht verdoppelt
                    if (($alt['schluessel'] ?? '') === $e['schluessel']) {
                        unset($alle[$id], $gpx[$id]);
                        $weg[] = (string) $id;
                    }
                }
                $e['id'] = bin2hex(random_bytes(6));
                if ($e['feld'] === 'gpx_datei') {
                    $gpx[$e['id']] = $e['wert']['daten'];
                }
                $alle[$e['id']] = m_ohne_datei($e);
            }
            if (count($alle) > M_MAX_EINTRAEGE) {
                m_antwort(507, ['fehler' => 'zu viele Eintraege, bitte exportieren und aufraeumen']);
            }
            try {
                foreach ($gpx as $id => $daten) {
                    m_schreibe(m_gpx_datei((string) $id), ['daten' => $daten]);
                }
                m_schreibe(m_datenordner() . '/eintraege.php', $alle);
            } catch (Throwable $f) {
                array_map(fn($id) => @unlink(m_gpx_datei((string) $id)), array_keys($gpx));
                throw $f;
            }
            array_map(fn($id) => @unlink(m_gpx_datei($id)), $weg);   // erst jetzt verweist nichts mehr darauf
            return count($neu);
        });
        m_antwort(200, ['gespeichert' => $n, 'fehler' => []]);

    case 'loipe':   // Eingaben zu einer Loipe und den Parkplaetzen ihres Gebiets (Entwicklermodus auf der Loipenseite)
        $lid = (int) ($in['id'] ?? 0);
        $z = m_ziele()['loipen'][$lid] ?? null;
        if ($z === null) {
            m_antwort(404, ['fehler' => 'Loipe unbekannt']);
        }
        $eigene = array_values(array_filter(m_eintraege(), fn($e) => ($e['loipe_id'] ?? 0) === $lid
            || (($e['art'] ?? '') === 'parkplatz' && ($e['gebiet'] ?? '') === $z[3])));
        m_antwort(200, ['loipe' => ['id' => $lid, 'name' => $z[2], 'gebiet' => $z[3]], 'eintraege' => array_map('m_ohne_datei', $eigene)]);

    case 'loeschen':
        $id = (string) ($in['id'] ?? '');
        $weg = m_gesperrt(function () use ($id) {
            $alle = m_eintraege();
            if (!isset($alle[$id])) {
                return 0;
            }
            unset($alle[$id]);
            m_schreibe(m_datenordner() . '/eintraege.php', $alle);
            @unlink(m_gpx_datei($id));
            return 1;
        });
        m_antwort(200, ['geloescht' => $weg]);

    case 'ziele':
        // {"loipen": {id: [quelle_key, source_key, name, gebiet, region]}, ...} fuer scripts/gpx_liste_uebernehmen.py
        m_antwort(200, m_ziele());

    case 'export':
        // Eintrag fuer Eintrag ausgeben, damit nie alle GPX-Dateien zugleich im Speicher liegen
        $alle = m_eintraege();
        m_kopf(200);
        echo '{"version":1,"exportiert":' . json_encode(gmdate('c')) . ',"eintraege":[';
        $komma = '';
        foreach ($alle as $id => $e) {
            echo $komma, json_encode(m_mit_datei((string) $id, $e), JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
            $komma = ',';
        }
        echo ']}';
        exit;
}
m_antwort(400, ['fehler' => 'unbekannte Aktion']);
