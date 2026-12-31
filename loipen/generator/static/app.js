/* Loipenblick: statische Seite, liest nur die JSON-Dateien (B7). Kein Server, keine Datenbank. */
(function () {
"use strict";
var WORT = {offen: "Offen", eingeschraenkt: "Eingeschränkt", geschlossen: "Geschlossen", unbekannt: "Unbekannt", nicht_angeboten: "Nicht angeboten"};
function abg(l, f) { var t = l.abgeleitet && l.abgeleitet[f]; return t ? '<span class="fine">' + esc(t) + "</span>" : ""; }
var SYM = {
  offen: '<path d="M20 6 9 17l-5-5"/>',
  eingeschraenkt: '<path d="M12 8v5M12 17h.01"/><circle cx="12" cy="12" r="9"/>',
  geschlossen: '<path d="M18 6 6 18M6 6l12 12"/>',
  unbekannt: '<path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17h.01"/>'
};
/* U50: geschlossen und unbekannt muessen auf Karte und Talprofil unterscheidbar sein, nicht zweimal grau.
   Geschlossen = gedaempftes Rot mit Kreuz (Karte, Stefan 22.12.; Schiefergrau nur im Talprofil), unbekannt = hell mit durchgezogenem Rand und Fragezeichen. */
var FARBE = {offen: "#4ade80", eingeschraenkt: "#fbbf24", geschlossen: "#d9837c", unbekannt: "#eef3f6"};
/* Linienfarben der Strecken: auf hellen und abgedunkelten Kacheln mindestens 3:1 */
var LINIE = {offen: "#22a356", eingeschraenkt: "#d99a06", geschlossen: "#b4534c", unbekannt: "#6b7f8e"};
/* Zeichen im Marker und im Nadelkopf (ohne <circle>, damit nur der Kopf selbst ein Kreis ist) */
var ZEICHEN = {offen: '<path d="M19 7 10 16l-4-4"/>', eingeschraenkt: '<path d="M12 6v7M12 18h.01"/>',
  geschlossen: '<path d="M17 7 7 17M7 7l10 10"/>', unbekannt: '<path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17h.01"/>'};
var ZEICHEN_FARBE = {offen: "#04141f", eingeschraenkt: "#04141f", geschlossen: "#2a0a08", unbekannt: "#3d4b57"};
function zeichenSvg(s, px) { return '<svg viewBox="0 0 24 24" width="' + px + '" height="' + px + '" fill="none" stroke="' + ZEICHEN_FARBE[s] + '" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + ZEICHEN[s] + "</svg>"; }
/* U50 AK 2: kleine Legende zu Karte und Talprofil */
/* Talprofil: geschlossen ist hier (nur hier) Schiefergrau, ohne Zeichen im Kopf und kleiner (Stefan 29.11./21.12.) */
var TAL_FARBE = {geschlossen: "#56626d"};
function talFarbe(s) { return TAL_FARBE[s] || FARBE[s]; }
function legende(tal, filter) {
  /* Issue #98: auf der Karte ist jeder Eintrag ein Schalter (Zustandsfilter); im Talprofil nur Anzeige */
  return '<ul class="legende' + (tal ? " tal" : "") + '" aria-label="Legende">' + ["offen", "eingeschraenkt", "geschlossen", "unbekannt"].filter(function (s) { return !tal || tal[s]; }).map(function (s) {
    var sanft = tal && s === "geschlossen", wort = s === "unbekannt" ? "Keine Angabe" : WORT[s];
    var mk = '<span class="mk' + (sanft ? " sanft" : "") + '" data-s="' + s + '" style="background:' + (tal ? talFarbe(s) : FARBE[s]) + '">' + (tal ? "" : zeichenSvg(s, 14)) + "</span>";
    if (filter) return '<li><button type="button" class="lgb" data-s="' + s + '" aria-pressed="' + (filter[s] !== false) + '" title="' + esc(wort) + ' ein- oder ausblenden">' + mk + '<span class="lbl">' + wort + "</span></button></li>";
    return "<li>" + mk + wort + "</li>"; }).join("") + (filter && filter.punkte != null ? PUNKTE_SCHALTER.replace("%P", String(filter.punkte)) : "") + (filter && filter.webcam != null ? WEBCAM_SCHALTER.replace("%P", String(filter.webcam)) : "") + "</ul>";
}
/* Webcam-Ebene auf der Karte: Schalter im Stil der Legende, nur Kamerasymbol */
var KAM_SVG = '<svg viewBox="0 0 24 24" width="%s" height="%s" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="7" width="13" height="10" rx="2"/><path d="M16 11l5-3v8l-5-3z"/></svg>';
/* U61: Schalter "Punkte": aus = Loipen mit Strecke ohne Punkt, nur die Strecke; Loipen ohne Strecke behalten einen kleinen Punkt */
var PUNKTE_SCHALTER = '<li><button type="button" class="lgb pu" id="pk-schalter" aria-pressed="%P" title="Punkte der Loipen mit Strecke ein- oder ausblenden"><span class="pkmk"><i></i></span><span class="lbl">Punkte</span></button></li>';
var WEBCAM_SCHALTER = '<li><button type="button" class="lgb wc" id="wc-schalter" aria-pressed="%P" title="Webcams ein- oder ausblenden"><span class="wcmk">' + KAM_SVG.replace(/%s/g, "14") + '</span><span class="lbl">Webcams</span></button></li>';
var RANG = {offen: 0, eingeschraenkt: 1, unbekannt: 2, geschlossen: 3};
/* Nadel/Buendel: unbekannt zaehlt nie gegen geschlossen. Offen > eingeschraenkt > geschlossen > nur unbekannt (Stefan 21.12.) */
var RANG_NADEL = {offen: 0, eingeschraenkt: 1, geschlossen: 2, unbekannt: 3};
function besterStatus(liste) { return liste.reduce(function (a, s) { return RANG_NADEL[s] < RANG_NADEL[a] ? s : a; }, "unbekannt"); }
var LAND = {DE: "Deutschland", AT: "Österreich", IT: "Italien", CH: "Schweiz", LI: "Liechtenstein"};
var TAGE = ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"];
var S = {idx: null, regionen: {}, strecken: {}, gebiete: [], ohneGebiete: [], ohneLoipen: [], leere: [], loipen: [], demo: false, ort: null, ortGeraten: false, orte: [], teil: false, filter: {}, kartePos: null, mehr: {}};
var view = document.getElementById("view");

function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); }
function safeUrl(u) { return /^https?:\/\//i.test(u || "") ? u : "#"; }
function zahl(x, n) { return x == null ? "unbekannt" : String(Number(x).toFixed(n == null ? 1 : n)).replace(".", ","); }
function km(x) { return x == null ? "Länge unbekannt" : zahl(x) + " km"; }
/* D19 AK 8: unplausible Offen-Meldungen sind "fraglich" (grau wie unbekannt, eigenes Wort) */
function chip(s, l) { return '<span class="st ' + s + '"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + SYM[s] + "</svg>" + (l && l.ohne_status ? "Ohne Status" : l && l.unplausibel && s === "unbekannt" ? "Fraglich" : WORT[s]) + "</span>"; }
function jetztMs() { return Date.now(); }
/* Sonderloipen (Snowfarming, Opening, Gletscher, nur fuer Gruppen) sind offen, aber nicht "befahrbar fuer alle" */
function offenGemeldet(l) { return l.status === "offen" || l.status === "eingeschraenkt"; }
function befahrbar(l) { return offenGemeldet(l) && !l.sonder; }
function rang(l) { return RANG[l.status] + (l.sonder && offenGemeldet(l) ? 1.5 : 0); }
/* D19, E-23: offensichtliche Fehlmeldung, die Seite zeigt sie geschlossen */
function webcamBadge(l) { return l.webcam_befund ? ' <span class="badge" title="Weißanteil im Bild der Webcam, nur ein Hinweis">' + esc(l.webcam_befund.text) + "</span>" : ""; }
function webcamHinweis(l) {
  var w = l.webcam_befund;
  return w ? '<div class="hinweis glass" id="webcam-befund"><b>' + esc(w.text.charAt(0).toUpperCase() + w.text.slice(1)) + '.</b> <a href="' + esc(w.url) + '">Webcam ansehen</a>' +
    '<details class="werte"><summary>Details</summary><p>Bild der Webcam ' + esc(w.name) + " von heute " + esc(w.zeit) + " Uhr: " + Math.round((w.weiss_anteil || 0) * 100) + " % des Talbodens im Bild sind hell. Das ist nur ein Hinweis, der Zustand der Loipe bleibt.</p></details></div>" : "";
}
function plausiBadge(l) { return l.ohne_meldung ? ' <span class="badge" title="' + esc(l.ohne_meldung.join(". ")) + '">keine Meldung</span>' : l.unplausibel ? ' <span class="badge abw" title="' + esc(l.unplausibel.join(". ")) + '">gemeldet ' + esc(WORT[l.status_laut_quelle].toLowerCase()) + "</span>" : ""; }
function sonderBadge(l) { return l.sonder ? ' <span class="badge sonder" title="' + esc(l.sonder.text) + '">' + esc(l.sonder.kurz) + "</span>" : ""; }
/* Rahmendaten einer Menge Loipen: wie viele km es gibt und wie viele davon offen sind; Unbekanntes wird mitgezaehlt */
function kmZahlen(loipen) {
  var z = {n: 0, offen: 0, sonder: 0, km: 0, mitLaenge: 0, kmOffen: 0, offenOhneLaenge: 0, gespurt: 0, mitGespurt: 0};
  loipen.forEach(function (l) {
    if (l.sonder) { if (offenGemeldet(l)) z.sonder++; return; }  // Sonderloipen zaehlen nicht zum Netz
    if (l.netz) {
      // U43 AK 4: Loipennetz mit "x von y Loipen offen" (Wintersportbericht) zaehlt mit y Loipen ohne Laenge
      z.n += l.netz.alle; z.netz = (z.netz || 0) + l.netz.alle;
      if (l.status !== "unbekannt") { z.offen += l.netz.offen; z.offenOhneLaenge += l.netz.offen; }
      return;
    }
    z.n++;
    if (l.laenge_km != null) { z.km += l.laenge_km; z.mitLaenge++; }
    if (befahrbar(l)) { z.offen++; if (l.laenge_km != null) z.kmOffen += l.laenge_km; else z.offenOhneLaenge++; }
    if (befahrbar(l) && l.gespurt_km != null) { z.gespurt += l.gespurt_km; z.mitGespurt++; }
  });
  return z;
}
function kmKurz(z) {
  return z.offen + " von " + z.n + " Loipen offen" + (z.mitLaenge ? ", " + zahl(z.kmOffen) + " von " + zahl(z.km) + " km" + (z.mitLaenge < z.n ? " (" + (z.n - z.mitLaenge) + " ohne Länge)" : "") : ", Längen unbekannt") +
    (z.sonder ? " · " + z.sonder + " Sonderloipe" + (z.sonder > 1 ? "n" : "") + " offen" : "");
}
/* D16: Gruppe "Land · Bundesland", z. B. "Österreich · Tirol" */
function gruppeName(r) { var l = LAND[r.land] || r.land || ""; return l + (r.bundesland && r.bundesland !== l ? " · " + r.bundesland : ""); }
function alter(iso) {
  if (!iso) return "unbekannt";
  var min = Math.max(0, Math.round((jetztMs() - new Date(iso).getTime()) / 60000));
  if (min < 60) return "vor " + min + " Min.";
  if (min < 48 * 60) return "vor " + Math.round(min / 60) + " Std.";
  return "vor " + Math.round(min / 1440) + " Tagen";
}
function datum(iso) { if (!iso) return "unbekannt"; var d = new Date(iso); return d.toLocaleDateString("de-DE", {day: "2-digit", month: "2-digit", year: "numeric"}) + (iso.length > 10 ? ", " + d.toLocaleTimeString("de-DE", {hour: "2-digit", minute: "2-digit"}) + " Uhr" : ""); }
/* U58: Alter und Herkunft des Zustands, ueberall gleich. Es zaehlt die Zeit der Quelle, nie die Zeit unseres Abrufs:
   frisch = heute oder gestern gemeldet, alt = seit mehr als einem Tag nichts Neues, ohne = die Quelle nennt keine Zeit
   (dann steht da, wann wir zuletzt geprueft haben), keine = die Quelle meldet gar keinen Zustand. */
function tageHer(iso) {
  var d = new Date(iso.length > 10 ? iso : iso + "T12:00:00"), h = new Date(jetztMs());
  return Math.max(0, Math.round((new Date(h.getFullYear(), h.getMonth(), h.getDate(), 12) - new Date(d.getFullYear(), d.getMonth(), d.getDate(), 12)) / 864e5));
}
/* "heute 7:12 Uhr"; Mitternacht heisst, dass die Quelle nur den Tag nennt */
function wannText(iso) {
  var n = tageHer(iso), d = new Date(iso), ohneZeit = iso.length <= 10 || iso.slice(11, 16) === "00:00";
  return (n === 0 ? "heute" : n === 1 ? "gestern" : n > 730 ? "vor über " + Math.floor(n / 365.25) + " Jahren" : n > 365 ? "vor über 1 Jahr" : "vor " + n + " Tagen") + (n > 1 || ohneZeit ? "" : " " + d.getHours() + (d.getMinutes() ? ":" + ("0" + d.getMinutes()).slice(-2) : "") + " Uhr");
}
function herkunft(l) { return String(l.zustand_von || l.quelle.name).replace(/\s*\(.*$/, "").replace(/^Tourismusverband /, "TVB "); }
function meldung(l) {
  var von = herkunft(l), gep = l.abgerufen ? "geprüft " + wannText(l.abgerufen) : "noch nicht geprüft";
  if (l.ohne_zustand || l.ohne_meldung) return {art: "keine", kurz: "keine Meldung", text: "meldet keinen Zustand, " + gep, von: von};
  if (!l.quelle_stand && l.abgerufen && tageHer(l.abgerufen) > 1) return {art: "alt", kurz: wannText(l.abgerufen), text: "seit " + tageHer(l.abgerufen) + " Tagen nicht erreichbar", von: von};
  if (!l.quelle_stand) return {art: "ohne", kurz: "ohne Uhrzeit", text: "nennt keine Uhrzeit, " + gep, von: von};
  var n = tageHer(l.quelle_stand), w = wannText(l.quelle_stand);
  return n <= 1 ? {art: "frisch", kurz: w, text: w + " gemeldet", von: von} : {art: "alt", kurz: w, text: n > 60 ? "seit Monaten nichts Neues" : "seit " + n + " Tagen nichts Neues", von: von};
}
/* Ganzer Satz mit Alter und Quelle, fuer Stellen ohne Schild */
function meldungSatz(l) { var m = meldung(l); return m.art === "ohne" || m.art === "keine" ? m.von + " " + m.text : "Laut " + m.von + " " + m.text; }
/* Neben dem Schild steht das Alter schon da: nur noch die Quelle und, wo es auf unsere Pruefung ankommt, deren Zeit */
function beleg(l) {
  var m = meldung(l);
  return m.art === "keine" ? m.von + " " + m.text : "Laut " + m.von + (m.art === "ohne" && l.abgerufen ? ", geprüft " + wannText(l.abgerufen) : m.art === "alt" && !l.quelle_stand ? ", " + m.text : "");
}
/* Schild: Zustand und Alter der Meldung in einem; alte Meldungen sind gelb, ohne Uhrzeit gestrichelt. Bei "ohne_meldung"
   sagt das Kennzeichen am Namen schon, dass keine Meldung vorliegt. */
function schild(l) {
  var m = meldung(l);
  return '<span class="schild ' + l.status + " m-" + m.art + '" title="' + esc(meldungSatz(l)) + '">' + chip(l.status, l) + (l.ohne_meldung ? "" : "<i>" + esc(m.kurz) + "</i>") + "</span>";
}
window.__LB_meldung = meldung;  // fuer den Test U58
function dist(a, b) {
  if (!a || !b || a.lat == null || b.lat == null) return null;
  var r = Math.PI / 180, dl = (b.lat - a.lat) * r, dn = (b.lon - a.lon) * r;
  var h = Math.sin(dl / 2) * Math.sin(dl / 2) + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dn / 2) * Math.sin(dn / 2);
  return 12742 * Math.asin(Math.sqrt(h));
}
function speicher(k, v) { try { if (v === undefined) return JSON.parse(localStorage.getItem(k)); localStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; } }
function navLink(lat, lon) { return "https://www.google.com/maps/dir/?api=1&destination=" + lat + "," + lon; }
function oevLink(lat, lon) { return "https://www.google.com/maps/dir/?api=1&destination=" + lat + "," + lon + "&travelmode=transit"; }

/* ---------- Daten laden ---------- */
function holeJson(url) {
  return fetch(url).then(function (r) {
    if (!r.ok) throw new Error(url + ": " + r.status);
    if (url === "daten.json") S.ausCache = r.headers.get("X-Loipenblick-Cache") === "1"; // U41: vom Service Worker gespeichert
    return r.json();
  });
}
function mache(gebiete) {
  S.gebiete = []; S.loipen = []; S.leere = []; S.ohneGebiete = []; S.ohneLoipen = [];
  gebiete.forEach(function (g) {
    if (!g.loipen.length && !g.ohne) { S.leere.push(g); return; }  // U51 AK 7: leere Gebiete nirgends zeigen, sie taugen aber als Ort der Suche (Tegernsee)
    /* P103: Loipen ohne Status stehen auf /ohne-status/. Hier zaehlen sie nirgends mit, bleiben aber ueber Suche, Merkliste
       und Link erreichbar. g.loipen behaelt nur Loipen mit Status; ein Gebiet ganz ohne Status steht in S.ohneGebiete */
    if (!g.ohne) {
      g.ohne = g.loipen.filter(function (l) { return l.ohne_status; });
      g.loipen.forEach(function (l, i) { l.gebiet = g; l.platz = i; });
      g.loipen = g.loipen.filter(function (l) { return !l.ohne_status; });
    }
    (g.loipen.length ? S.gebiete : S.ohneGebiete).push(g);
    g.loipen.forEach(function (l) { S.loipen.push(l); });
    g.ohne.forEach(function (l) { S.ohneLoipen.push(l); });
  });
}
function alleLoipen() { return S.loipen.concat(S.ohneLoipen); }
function alleGebiete() { return S.gebiete.concat(S.ohneGebiete); }
function loipeNr(id) { return alleLoipen().filter(function (l) { return String(l.id) === String(id); })[0]; }
function namensZahl(t) { var h = 0; for (var k = 0; k < t.length; k++) h = (h * 31 + t.charCodeAt(k)) % 100003; return h; }
function demoAnwenden() {
  S.loipen.forEach(function (l) {
    if (l.status === "geschlossen" || l.status === "unbekannt") {
      // nicht l.id (haengt von der Datenbank ab) und nicht die Stelle in der Gesamtliste (verschiebt sich mit jeder neuen Region)
      var r = (namensZahl(l.name) + l.platz) % 9;
      if (r < 2) { l.status = "offen"; l.gespurt_km = l.laenge_km; l.veraltet = l.ohne_datum = l.ohne_zustand = false; l.ohne_meldung = null; l.abgerufen = new Date().toISOString(); l.quelle_stand = l.abgerufen; }
      else if (r === 2) { l.status = "eingeschraenkt"; l.veraltet = l.ohne_zustand = false; l.ohne_meldung = null; l.abgerufen = new Date().toISOString(); }
    }
  });
  S.gebiete.forEach(function (g) { g.schnee.schneehoehe_cm = 28; g.schnee.neuschnee_48h_cm = 6; g.schnee.neuschnee_24h_cm = 3; g.schnee.neuschnee_72h_cm = 9; g.schnee.station_name = g.schnee.station_name || "Beispiel"; });
}
/* 22.12.2026: Der erste Aufruf wartete auf alle 84 Regionsdateien (rund 5 s im Mobilfunk). Jetzt kommen zuerst die Regionen
   um den Standort, die Ansicht steht damit, der Rest laedt im Hintergrund nach. */
var NAH_REGIONEN = 6, NAH_REGIONEN_KM = 60, ladung = 0;
/* Diese Ansichten zaehlen oder suchen ueber alles: sie warten auf den vollen Stand */
function brauchtAlles(h) {
  var p = pfad(h) || "/", q = parseQuery(h);
  return /^\/(statistik|meine|abdeckung|loipe|gebiet)(\/|$)/.test(p) || !!(q.region || q.gebiet || q.gemerkt || q.text || q.demo || (q.ort && !ortAusName(q.ort)));
}
function startOrt() { return speicher("ort") || S.idx.standard_ort || null; }
function uebernimm() {
  var alle = [];
  S.idx.regionen.forEach(function (r) { if (S.regionen[r.slug]) alle = alle.concat(S.regionen[r.slug].gebiete); });
  mache(alle);
  if (S.demo) demoAnwenden();
}
/* Eine fehlende Regionsdatei nimmt die uebrigen nicht mit; erst wenn keine einzige kommt, ist es ein Fehler */
function holeRegionen(liste) {
  var fehler = null;
  return Promise.all(liste.map(function (r) { return holeJson(r.datei).then(function (d) {
    d.gebiete.forEach(function (g) { g.region = d.region.slug; g.region_name = d.region.name; });
    return d;
  }).catch(function (e) { fehler = e; return null; }); })).then(function (alle) {
    var da = alle.filter(Boolean);
    if (fehler && !da.length) throw fehler;
    return {regionen: da, fehler: fehler};
  });
}
function laden() {
  var nr = ++ladung;
  return holeJson("daten.json").then(function (idx) {
    S.idx = idx; S.orte = idx.orte || [];
    var h = location.hash, q = parseQuery(h), o = ortAusName(q.ort) || startOrt(), nah = idx.regionen, rest = [];
    if (!brauchtAlles(h) && o && o.lat != null && idx.regionen.length > NAH_REGIONEN) {
      nah = idx.regionen.filter(function (r) { return r.mitte; }).map(function (r) { return {r: r, d: dist(o, {lat: r.mitte[0], lon: r.mitte[1]})}; })
        .sort(function (a, b) { return a.d - b.d; }).filter(function (x, i) { return i < NAH_REGIONEN || x.d <= NAH_REGIONEN_KM; }).map(function (x) { return x.r; });
      rest = idx.regionen.filter(function (r) { return nah.indexOf(r) < 0; });
    }
    return holeRegionen(nah).then(function (erg) {
      if (nr !== ladung) return;
      S.regionen = {}; erg.regionen.forEach(function (d) { S.regionen[d.region.slug] = d; });
      try { if (q.demo === "1") sessionStorage.setItem("demo", "1"); if (q.demo === "0") sessionStorage.removeItem("demo"); S.demo = sessionStorage.getItem("demo") === "1"; } catch (e) { S.demo = q.demo === "1"; }
      if (!idx.testversion) S.demo = false; // Beispielwerte nur auf der Testseite
      S.teil = rest.length > 0; S.restFehler = !!erg.fehler;
      uebernimm();
      var gespeichert = speicher("ort");
      S.ortGeraten = !ortAusName(q.ort) && !gespeichert;
      S.ort = ortAusName(q.ort) || gespeichert || ortAusName(S.idx.standardort) || S.idx.standard_ort || (S.gebiete[0] && {name: S.gebiete[0].name, lat: S.gebiete[0].lat, lon: S.gebiete[0].lon});
      S.rest = rest.length ? holeRegionen(rest).then(function (mehr) {
        if (nr !== ladung) return;
        if (mehr.fehler) S.restFehler = true;
        mehr.regionen.forEach(function (d) { S.regionen[d.region.slug] = d; });
        S.teil = false; uebernimm(); standZeigen(); route(true);
        var s = document.getElementById("q"); if (s && s.value && document.activeElement === s) s.dispatchEvent(new Event("input"));
        if (mehr.fehler) datenFehler(mehr.fehler);
      }).catch(function (e) { if (nr === ladung) { S.teil = false; S.restFehler = true; route(true); datenFehler(e); } }) : null;
      if (erg.fehler) datenFehler(erg.fehler);
    });
  });
}
/* U32: Streckenverlaeufe nur fuer die Regionen laden, die gerade gebraucht werden */
function ladeStrecken(slugs) {
  var offen = S.idx.regionen.filter(function (r) { return slugs.indexOf(r.slug) >= 0 && !S.strecken[r.slug]; });
  return Promise.all(offen.map(function (r) { return holeJson(r.strecken).then(function (s) { S.strecken[r.slug] = s; }); }));
}
function regionenNahe(punkt, km) {
  return S.idx.regionen.filter(function (r) { return r.mitte && punkt && dist(punkt, {lat: r.mitte[0], lon: r.mitte[1]}) <= km; }).map(function (r) { return r.slug; });
}
function ortAusName(n) {
  if (!n) return null;
  var k = n.toLowerCase(), t = null;
  S.orte.forEach(function (o) { if (o.name.toLowerCase() === k) t = o; });
  alleGebiete().forEach(function (g) { if (!t && g.name.toLowerCase() === k && g.lat != null) t = {name: g.name, lat: g.lat, lon: g.lon}; });
  return t;
}

/* ---------- Filter, Sortierung, URL (U2, U3, U4, U16, U24) ---------- */
/* Ein beschaedigter Link (einzelnes "%") darf die Seite nicht leer lassen */
function entschluesseln(t) { try { return decodeURIComponent(t); } catch (e) { return t; } }
function parseQuery(h) {
  var i = h.indexOf("?"), q = {};
  if (i < 0) return q;
  h.slice(i + 1).split("&").forEach(function (p) { var kv = p.split("="); if (kv[0]) q[entschluesseln(kv[0])] = entschluesseln((kv[1] || "").replace(/\+/g, " ")); });
  return q;
}
function pfad(h) { var p = h.replace(/^#/, ""); var i = p.indexOf("?"); return i < 0 ? p : p.slice(0, i); }
function queryStr(q) { var t = []; Object.keys(q).forEach(function (k) { if (q[k] !== "" && q[k] != null) t.push(encodeURIComponent(k) + "=" + encodeURIComponent(q[k])); }); return t.length ? "?" + t.join("&") : ""; }
function ortFuer(q) { return ortAusName(q.ort) || S.ort; }
/* U52: erweiterte Filter. Fehlende Angaben gelten nie als kostenlos oder flach (D8). */
function schwQ(q) { return q.schw || (q.leicht === "1" ? "leicht" : ""); }
function hmWert(l) { var d = l.details; return d && d.hoehenmeter != null ? d.hoehenmeter : null; }
/* Tageskarte in EUR: 0 = kostenlos belegt, null = unbekannt. Loipengebuehr des Gebiets, sonst Merkmal "kostenlos" der Loipe */
function kostenWert(l) {
  var m = l.details && l.details.merkmale, g = l.gebiet && l.gebiet.loipengebuehr;
  if (g && g.eur != null && g.art !== "besucher") return g.eur;  /* M14: der Filter zählt nur, was eine Quelle nennt */
  return m && m.indexOf("kostenlos") >= 0 ? 0 : null;
}
function kostenPasst(l, k) { var e = kostenWert(l), m = k === "frei" ? 0 : parseFloat(String(k).replace(",", ".")); return e != null && !isNaN(m) && e <= m; }
function kostenText(l) { var e = kostenWert(l); return e == null ? null : e === 0 ? "kostenlos" : "Tageskarte " + zahl(e, e % 1 ? 2 : 0) + " €"; }
function hmText(l) { var h = hmWert(l); return h == null ? null : zahl(h, 0) + " Höhenmeter"; }
var SW = {leicht: 0, mittel: 1, schwer: 2};
var SORT = {
  status: function (a, b) { return rang(a) - rang(b); },
  entfernung: function (a, b) { return (a.entf == null) - (b.entf == null) || a.entf - b.entf; },
  gespurt: function (a, b) { return (b.gespurt_km || 0) - (a.gespurt_km || 0); },
  praeparierung: function (a, b) { return (a.ohne_datum - b.ohne_datum) || (b.quelle_stand || "").localeCompare(a.quelle_stand || ""); },  // U30: ohne Datum hinten
  neuschnee: function (a, b) { return neu48(b) - neu48(a); },
  /* neue Schluessel fuer die Tabelle: Stand = Meldung der Quelle, frisch zuerst, ohne Uhrzeit hinten (U58) */
  stand: function (a, b) { return (!a.quelle_stand) - (!b.quelle_stand) || (b.quelle_stand || b.abgerufen || "").localeCompare(a.quelle_stand || a.abgerufen || ""); },
  laenge: function (a, b) { return (a.laenge_km == null) - (b.laenge_km == null) || b.laenge_km - a.laenge_km; },
  name: function (a, b) { return a.name.localeCompare(b.name, "de"); },
  gebiet: function (a, b) { return a.gebiet.name.localeCompare(b.gebiet.name, "de"); },
  schwierigkeit: function (a, b) { return (SW[a.schwierigkeit] == null ? 9 : SW[a.schwierigkeit]) - (SW[b.schwierigkeit] == null ? 9 : SW[b.schwierigkeit]); }
};
function filtere(q) {
  var o = ortFuer(q), max = q.max ? parseFloat(q.max.replace(",", ".")) : null, r = q.r ? parseFloat(q.r) : null, hm = q.hm ? parseFloat(q.hm.replace(",", ".")) : null;
  var liste = S.loipen.filter(function (l) {
    if (q.offen === "1" && !(l.status === "offen" || l.status === "eingeschraenkt")) return false;
    if (q.zustand && (q.zustand === "befahrbar" || q.zustand === "offen" ? !offenGemeldet(l) : l.status !== q.zustand)) return false;
    if (q.technik === "klassisch" && l.technik === "skating") return false;
    if (q.technik === "skating" && l.technik === "klassisch") return false;
    if (schwQ(q) && l.schwierigkeit !== schwQ(q)) return false;
    if (q.kosten && !kostenPasst(l, q.kosten)) return false;
    if (hm != null && !(hmWert(l) != null && hmWert(l) <= hm)) return false;
    if (q.rund === "1" && l.rundkurs !== true) return false;
    if (q.nacht === "1" && l.nachtloipe !== true) return false;
    if (max != null && !(l.laenge_km != null && l.laenge_km <= max)) return false;
    if (q.region && l.gebiet.region !== q.region) return false;
    if (q.gebiet && l.gebiet.slug !== q.gebiet) return false;
    if (q.text && l.name.toLowerCase().indexOf(q.text.toLowerCase()) < 0) return false;
    if (q.gemerkt === "1" && !gemerkt(l.id)) return false;
    return true;
  });
  liste.forEach(function (l) { l.entf = dist(o, l.lat != null ? l : l.gebiet); });
  if (r != null) liste = liste.filter(function (l) { return l.entf != null && l.entf <= r; });
  /* Mehrfachsortierung: q.sort = "status,entfernung,stand"; ein Minus davor dreht die Richtung um */
  var folge = (q.sort || "status").split(",").filter(Boolean);
  liste.sort(function (a, b) {
    for (var k = 0; k < folge.length; k++) {
      var key = folge[k], umgekehrt = key.charAt(0) === "-", fn = SORT[umgekehrt ? key.slice(1) : key];
      if (!fn) continue;
      var c = fn(a, b);
      if (c) return umgekehrt ? -c : c;
    }
    return rang(a) - rang(b) || (a.entf == null) - (b.entf == null) || a.entf - b.entf || a.name.localeCompare(b.name);
  });
  return liste;
}
/* B17: Loipen und Gebiete haben echte Adressen (seiten.py). Der Link traegt die echte Adresse, damit Suchmaschinen,
   "Link kopieren" und Mittelklick sie finden; ein normaler Klick bleibt in der App (data-h = Hash-Route). */
function lk(l) { return (l.pfad ? 'href="' + esc(l.pfad) + '" data-h="#/loipe/' + l.id + '"' : 'href="#/loipe/' + l.id + '"'); }
function gk(g) { return (g.pfad ? 'href="' + esc(g.pfad) + '" data-h="#/gebiet/' + esc(g.slug) + '"' : 'href="#/gebiet/' + esc(g.slug) + '"'); }
document.addEventListener("click", function (e) {
  var a = e.target.closest && e.target.closest("a[data-h]");
  if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  e.preventDefault(); location.hash = a.dataset.h;
});
/* Loipengebuehr: "Details" klappt die Zeile unter dem Kachelraster auf (volle Breite), die Kachel bleibt gleich hoch */
document.addEventListener("click", function (e) {
  var b = e.target.closest && e.target.closest(".gtog");
  if (!b) return;
  var p = document.getElementById(b.getAttribute("aria-controls")), auf = b.getAttribute("aria-expanded") === "true";
  b.setAttribute("aria-expanded", auf ? "false" : "true");
  if (p) p.hidden = auf;
});
/* 23: Filter gelten fuer Liste und Karte gemeinsam; die Reiter oben tragen sie mit. Startseite = neuer Anfang. */
var FILTER_KEYS = ["ort", "offen", "zustand", "technik", "schw", "leicht", "rund", "nacht", "gemerkt", "max", "r", "region", "gebiet", "text", "kosten", "hm"];
function filterMerken(p, q) {
  if (p === "/") S.filter = {};
  else if (p === "/loipen" || p === "/karte") {
    var max = S.filter.max; S.filter = {};
    FILTER_KEYS.forEach(function (k) { if (q[k]) S.filter[k] = q[k]; });
    if (p === "/karte" && max) S.filter.max = max;  // die Karte kennt keine Hoechstlaenge, die Liste danach schon
  }
  ["loipen", "karte"].forEach(function (t) {
    var a = document.querySelector('.tabs a[data-tab="' + t + '"]'), n = Object.assign({}, S.filter);
    if (t === "karte") delete n.max;
    if (a) a.setAttribute("href", "#/" + t + queryStr(n));
  });
}
function go(q, basis) { location.hash = "#" + (basis || "/loipen") + queryStr(q); }

/* ---------- Bausteine ---------- */
function loipeKarte(l, mitGebiet) {
  var teile = [km(l.laenge_km), l.schwierigkeit !== "unbekannt" ? l.schwierigkeit : null, l.technik === "beides" ? "klassisch und Skating" : (l.technik !== "unbekannt" ? l.technik : null), l.nachtloipe ? "Flutlicht" : null, hmText(l), kostenText(l), l.gespurt_km != null && l.gespurt_km > 0 ? "gespurt " + zahl(l.gespurt_km) + " km" : null];
  if (l.entf != null) teile.unshift(zahl(l.entf, 0) + " km entfernt");
  var frisch = l.veraltet ? '<span class="badge">veraltet</span> ' : "";
  /* U30, U58, P16: das Schild nennt das Alter der Meldung, die letzte Zeile die Quelle */
  return '<a class="lp glass' + (l.sonder ? " sonderlp" : "") + '" ' + lk(l) + '><span class="n">' + esc(l.name) + sonderBadge(l) + plausiBadge(l) + (mitGebiet ? '\u2002<span class="fine">' + esc(l.gebiet.name) + "</span>" : "") + '</span><span class="z">' + schild(l) +
    '</span><span class="d">' + esc(teile.filter(Boolean).join(" · ")) + '</span><span class="q">' + frisch + esc(beleg(l)) + (l.quelle_fehler ? " · letzter Abruf fehlgeschlagen" : "") + "</span></a>";
}
// DWD-Quellenhinweis (DWDG § 7): neben dem Messwert steht "Deutscher Wetterdienst", nicht nur die Abkuerzung.
function quelleText(q) { return q ? q.replace(/^DWD /, "Deutscher Wetterdienst, ") : "unbekannt"; }
function neu48(l) { var s = l.gebiet && l.gebiet.schnee; return s && s.neuschnee_48h_cm != null ? s.neuschnee_48h_cm : -1; }
function neuschneeBadge(g) { return g.schnee && g.schnee.neuschnee_48h_cm >= 1 ? ' <span class="badge neu">Neuschnee ' + zahl(g.schnee.neuschnee_48h_cm, 0) + " cm in 48 h</span>" : ""; }
function istWochenende(iso) { var d = new Date(iso + "T12:00:00").getDay(); return d === 0 || d === 6; }
var WX_NAME = {sonne: "Sonnig", wolkig: "Wolkig", bedeckt: "Bedeckt", regen: "Regen", schneeregen: "Schneeregen", schnee: "Schnee", gewitter: "Gewitter"};
var WX_SONNE = '<circle cx="24" cy="24" r="8" fill="#fbbf24" stroke="#f59e0b"/><path d="M24 7v5M24 36v5M7 24h5M36 24h5M12 12l3.5 3.5M32.5 32.5L36 36M12 36l3.5-3.5M32.5 15.5L36 12" stroke="#f59e0b"/>';
var WX_WOLKE = function (f) { return '<path d="M15 36h19a7 7 0 0 0 .6-13.97A10 10 0 0 0 15.4 20.6 7.7 7.7 0 0 0 15 36z" fill="' + f + '" stroke="#7b93a8"/>'; };
var WX_SVG = {
  sonne: WX_SONNE,
  wolkig: '<g transform="translate(-4 -6) scale(.8)">' + WX_SONNE + "</g>" + '<g transform="translate(5 3) scale(.85)">' + WX_WOLKE("#e8f1f8") + "</g>",
  bedeckt: WX_WOLKE("#cfdce8"),
  regen: WX_WOLKE("#cfdce8") + '<path d="M17 40l-2 5M25 40l-2 5M33 40l-2 5" stroke="#2f89d8"/>',
  schneeregen: WX_WOLKE("#cfdce8") + '<path d="M16 41l-1.5 4M34 41l-1.5 4" stroke="#2f89d8"/><circle cx="24" cy="43" r="1.6" fill="#7dd3fc" stroke="none"/>',
  schnee: WX_WOLKE("#e8f1f8") + '<g stroke="none" fill="#38bdf8"><circle cx="17" cy="42" r="2"/><circle cx="25" cy="44" r="2"/><circle cx="33" cy="42" r="2"/></g>',
  gewitter: WX_WOLKE("#b6c6d6") + '<path d="M26 33l-5 8h5l-3 7 8-10h-5l3-5z" fill="#fbbf24" stroke="#f59e0b" stroke-width="1.4"/>'
};
function wxIcon(symbol) {
  if (!symbol || !WX_SVG[symbol]) return "";
  return '<svg class="wxi" viewBox="0 0 48 48" width="40" height="40" fill="none" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" role="img" aria-label="' + WX_NAME[symbol] + '">' + WX_SVG[symbol] + "</svg>";
}
function vorhersageHtml(g) {
  var v = g.vorhersage || [];
  if (!v.length) return '<p class="fine">Noch keine Vorhersage.</p>';
  return '<p class="fine">Vorhersage (keine Messung), Quelle Bright Sky mit Daten des Deutschen Wetterdienstes</p><div class="wx" role="group" aria-label="Vorhersage der nächsten Tage" tabindex="0">' + v.map(function (t) {
    var d = new Date(t.datum + "T12:00:00");
    var info = [];
    if (t.niederschlag_mm != null) info.push(zahl(t.niederschlag_mm) + " mm");
    if (t.sonne_h != null && t.sonne_h >= 0.5) info.push(zahl(t.sonne_h) + "\u00a0h Sonne");
    return '<div class="' + (istWochenende(t.datum) ? "we" : "") + '"><b>' + TAGE[d.getDay()] + " " + d.getDate() + "." + (d.getMonth() + 1) + ".</b>" + wxIcon(t.symbol) +
      (t.symbol ? '<em class="wxn">' + WX_NAME[t.symbol] + "</em>" : "") + "<span>" + (t.tmin == null ? "–" : Math.round(t.tmin)) + " / " + (t.tmax == null ? "–" : Math.round(t.tmax)) + " °C</span><small class=\"fine\">" + info.join(" · ") + "</small></div>";
  }).join("") + "</div>";
}
function schneeHtml(g) {
  var s = g.schnee || {};
  if (s.messtag == null) return '<p class="fine">Noch keine Messwerte für dieses Gebiet.</p>';
  return '<div class="kv"><div class="glass"><small>Schneehöhe</small><b>' + (s.schneehoehe_cm == null ? "unbekannt" : zahl(s.schneehoehe_cm, 0) + " cm") + "</b></div>" +
    ["24", "48", "72"].map(function (h) { var x = s["neuschnee_" + h + "h_cm"]; return '<div class="glass"><small>Neuschnee ' + h + " h</small><b>" + (x == null ? "unbekannt" : zahl(x, 0) + " cm") + "</b></div>"; }).join("") +
    '</div><p class="fine">Gemessen am ' + esc(datum(s.messtag)) + " an der Station " + esc(s.station_name || s.station_id || "unbekannt") + ", Quelle " + esc(quelleText(s.quelle)) + ".</p>";
}
function nahesterOrt() { return S.ort; }

/* ---------- Talprofil ---------- */
/* Talprofil-Beschriftung (U33): je Name eine Position, die keinen anderen Namen und keinen Nadelkopf
   ueberdeckt. Eingabe [{name, x, kopf}] (kopf = Mitte des Nadelkopfs), Ausgabe [{x, y, hoch, box}]. */
/* Stecknadel (Stefan 09.12.: wichtiges Designelement): Kopf 44 px ueber dem Grat, senkrechter Stiel darunter; keine Verbindungslinien */
var KOPF_ABSTAND = 44;
var ZEICHEN_PX = 7.4, ZEILE_PX = 17;
/* Textbreite echt messen (Schrift des Geraets), sonst schaetzen: geschaetzte Breiten passten nicht zu
   jeder Schrift, auf manchen Systemen ragte ein Name dann in eine Nachbarnadel (U33). */
var messer = null;
function textBreite(t) {
  try {
    if (!messer) {
      messer = document.createElement("canvas").getContext("2d");
      messer.font = "700 13px " + getComputedStyle(document.body).fontFamily;
    }
    var w = messer.measureText(t).width;
    if (w > 0) return Math.max(w, t.length * ZEICHEN_PX) + 8;
  } catch (e) { /* ohne Canvas schaetzen */ }
  return t.length * ZEICHEN_PX + 8;
}
/* Letzte Stufe fuer enge Stellen: ein Wort, das allein noch ein Ort ist ("St. Englmar", nicht "Sankt") */
function kurzwort(n) { return (/^(?:(?:Sankt|St\.|Bad|Markt)\s+)?[^\s,(-]+/.exec(n) || [n])[0].replace(/^Sankt /, "St. "); }
function beschriftung(punkte) {
  var boxen = [], koepfe = punkte.map(function (p) { var r = p.r || 11; return {l: p.x - r, r: p.x + r, o: p.kopf - r, u: p.kopf + (p.stiel || KOPF_ABSTAND)}; });
  function frei(b, eigen) {
    return boxen.every(function (a) { return b.r <= a.l || b.l >= a.r || b.u <= a.o || b.o >= a.u; }) &&
      koepfe.every(function (k, j) { return j === eigen || b.r <= k.l || b.l >= k.r || b.u <= k.o || b.o >= k.u; });
  }
  /* Der gewaehlte Ort zuerst, dann Nadeln mit tiefem Kopf: sie haben unten am wenigsten Platz */
  var reihe = punkte.map(function (p, i) { return i; }).sort(function (a, b) { return !!punkte[b].an - !!punkte[a].an || punkte[b].kopf - punkte[a].kopf || punkte[a].x - punkte[b].x; });
  /* Ein langer Name darf auf zwei Zeilen umbrechen, damit er schmal genug bleibt, um ohne Linie zu seiner Nadel zu gehoeren */
  function varianten(name) {
    var v = [[name]], m = name.length / 2, best = -1;
    for (var k = 0; k < name.length; k++) if ((name[k] === " " || (name[k] === "-" && k < name.length - 1)) && (best < 0 || Math.abs(k - m) < Math.abs(best - m))) best = k;
    if (best > 0) v.push(name[best] === "-" ? [name.slice(0, best + 1), name.slice(best + 1)] : [name.slice(0, best), name.slice(best + 1)]);
    var kurz = name.replace(/\s*\(.*$/, "");  /* Klammerzusatz weglassen, der volle Name steht im Tooltip */
    if (kurz && kurz !== name) { v.push([kurz]); var w2 = varianten(kurz); if (w2.length > 1) v.push(w2[1]); }
    var ersteswort = kurzwort(kurz);
    if (ersteswort && ersteswort !== kurz) v.push([ersteswort]);
    return v;
  }
  var aus = [];
  reihe.forEach(function (i) {
    var p = punkte[i], wahl = null;
    /* Keine Linien im Talprofil (Stefan 08.12.): der Name steht ueber der eigenen Nadel so hoch wie noetig;
       er rutscht nie zur Seite und wird bei Bedarf gekuerzt, damit er ohne Verbindungslinie eindeutig zu ihr gehoert. */
    /* Ohne Linie gehoert ein Name nur dann zu seiner Nadel, wenn deren Kopf in seiner Breite liegt, nichts anderes
       dazwischen steht und der Abstand klein ist (Tester 08.12.: Namen weit ueber Nachbarnadeln wirkten falsch). */
    function eigene(bx) {
      var k0 = koepfe[i], mx = (k0.l + k0.r) / 2;
      if (mx < bx.l || mx > bx.r || k0.o - bx.u > 40) return false;
      /* der eigene Kopf muss der naechste sein: am Handy steht ein hoher Nachbar sonst dichter am Namen */
      var bmx = (bx.l + bx.r) / 2, bmy = (bx.o + bx.u) / 2;
      function weg(p) { return Math.hypot(p.x - bmx, p.kopf - bmy); }
      if (punkte.some(function (p, j) { return j !== i && weg(p) <= weg(punkte[i]); })) return false;
      /* kein fremder Kopf in der Breite des Namens zwischen Name und eigenem Kopf, und keiner direkt darueber
         (sonst liest sich der Name als Beschriftung des darueberliegenden Kopfs) */
      return koepfe.every(function (k, j) { var x = (k.l + k.r) / 2; return j === i || x < bx.l - 6 || x > bx.r + 6 || k.u < bx.o - 34 || punkte[j].kopf >= p.kopf; });
    }
    varianten(p.name).forEach(function (zeilen) {
      if (wahl) return;
      var w = Math.max.apply(null, zeilen.map(textBreite)) * (p.schrift || 1), h = zeilen.length * ZEILE_PX, y0 = p.kopf - (p.r || 11) - 7;
      var x = Math.max(w / 2 + 2, Math.min(TALW - w / 2 - 2, p.x));
      [0].forEach(function (seite) {
        for (var y = y0; y - h + ZEILE_PX >= 10 && !wahl; y -= 6) {
          var xx = Math.max(w / 2 + 2, Math.min(TALW - w / 2 - 2, x + seite * w * 0.3));
          var bx = {l: xx - w / 2, r: xx + w / 2, o: y - h + 4, u: y + 4};
          if (Math.abs(xx - p.x) <= 40 && frei(bx, i) && eigene(bx)) wahl = {x: xx, y: y, box: bx, zeilen: zeilen};
        }
      });
    });
    if (!wahl) {  // Notloesung: das erste Wort direkt ueber dem Kopf
      var kurz = [kurzwort(p.name)], w1 = textBreite(kurz[0]) * (p.schrift || 1), x1 = Math.max(w1 / 2 + 2, Math.min(TALW - w1 / 2 - 2, p.x)), y1 = p.kopf - (p.r || 11) - 7;
      wahl = {x: x1, y: y1, box: {l: x1 - w1 / 2, r: x1 + w1 / 2, o: y1 - ZEILE_PX + 4, u: y1 + 4}, zeilen: kurz};
    }
    wahl.hoch = true;
    boxen.push(wahl.box); aus[i] = wahl;
  });
  return aus;
}
window.__LB_nadel = besterStatus;  // fuer den Test U50
window.__beschriftung = beschriftung;  // fuer den Kollisionstest
window.__LB_befahrbar = function () { return S.loipen.filter(befahrbar).length; };  // fuer den Test U44
/* U54: Das Tal wird in der Breite des Containers gezeichnet (1:1), statt eine feste Grafik zu vergroessern. So bleiben
   Schrift und Koepfe auf jedem Bildschirm gleich gross, bei viel Platz kommen mehr Gebiete dazu. Am Handy ist es breiter
   als der Bildschirm und laesst sich seitlich wischen (Stefan 23.12. abends), die Seite selbst nicht. */
var TALW = 900, TALB = 900, TALH = 350, RAND = 60, TAL_SCHRITT = 84;  /* TALB: sichtbare Breite, TALW: gezeichnete Breite */
function talBreite(schmal) {
  var cs = view && getComputedStyle(view), w = view ? Math.min(view.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight), 1400) - 2 : 0;
  TALW = TALB = Math.max(280, Math.min(1400, w || 900)); TALH = schmal ? 272 : 350; RAND = schmal ? 36 : 90;
}
function talAnzahl(schmal) { return schmal ? 12 : Math.max(8, Math.min(12, Math.round(TALW / 115))); }
function gebietStatus(g) { return besterStatus(g.loipen.map(function (l) { return l.status; })); }
/* Handy: Wischstand halten, solange dieselben Orte im Tal stehen; sonst steht der gewaehlte Ort in der Mitte */
function talWischen(zeig, wahl) {
  var sc = view.querySelector(".sky .scr"), max = sc ? sc.scrollWidth - sc.clientWidth : 0;
  if (max <= 1) return;
  var key = zeig.map(function (g) { return g.slug; }).sort().join(), kopf = wahl && sc.querySelector('a[data-ort="' + wahl.slug + '"] .kopf');
  sc.scrollLeft = S.talWisch && S.talWisch.key === key ? S.talWisch.x : kopf ? +kopf.getAttribute("cx") - sc.clientWidth / 2 : max / 2;
  S.talWisch = {key: key, x: sc.scrollLeft};
  sc.addEventListener("scroll", function () { S.talWisch = {key: key, x: sc.scrollLeft}; }, {passive: true});
}
/* Himmel ueber dem Tal (Stefan 23.12. abends): am PC zeigt er das Wetter von heute am Ort der Ueberschrift (Sonne, Wolken,
   Schnee, Regen aus der Vorhersage), am Handy bleibt er ruhig ohne Sonne und Wolken. Sanfte Huegel, keine Gipfel. Er steht beim
   Wischen still. Im dunklen Modus stehen dort Mond und Sterne, das schaltet app.css um. frei = Breite der Ueberschrift. */
function wolke(x, y, s, o) { return '<path class="h-wo" opacity="' + o + '" transform="translate(' + x.toFixed(1) + " " + y.toFixed(1) + ") scale(" + s + ')" d="M8 30h86a15 15 0 0 0 1-30 13 13 0 0 0-11-2A24 24 0 0 0 40-12 19 19 0 0 0 20 4 13 13 0 0 0 8 30z"/>'; }
function himmel(H, schmal, wx, frei, relief) {
  var W = TALB, q = schmal ? .62 : 1, sx = W * (schmal ? .88 : .8), sy = H - (schmal ? 175 : 245), mr = 16, z = 77, sterne = "", oben = "";
  var klar = wx === "sonne" || wx === "wolkig", trueb = !schmal && !!wx && !klar;
  function zufall() { z = (z * 16807) % 2147483647; return z / 2147483647; }  /* fester Startwert: der Himmel sieht immer gleich aus */
  /* Punkte im Himmel, aber nicht hinter der Schrift */
  function streuen(n, tief, f) { var t = ""; for (var i = 0; i < n; i++) { var x = zufall() * W, y = zufall() * H * tief, k = zufall(); if (y > 118 || x > frei + 40) t += f(x, y, k); } return t; }
  if (!schmal) {
    if (klar || !wx) sterne = '<g class="h-nacht" fill="#fff">' + streuen(W / 14, .5, function (x, y, k) { return '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + (.5 + k * .9).toFixed(1) + '" opacity="' + (.3 + .6 * k).toFixed(1) + '"/>'; }) + "</g>";
    if (klar) oben += '<circle class="h-tag h-sonne" cx="' + sx + '" cy="' + sy + '" r="19"/><path class="h-nacht" fill="#f4f1e4" d="M' + (sx + mr * .3) + " " + (sy - mr) + "a" + mr + " " + mr + " 0 1 0 " + mr * .8 + " " + mr * 1.5 + "a" + mr * .85 + " " + mr * .85 + " 0 0 1 " + -mr * .8 + " " + -mr * 1.5 + 'z"/>';
    var wolken = wx === "wolkig" ? [[.5, 290, .7, .8], [.63, 234, 1.05, .95], [.86, 259, 1.15, .9]] : trueb ? [[.47, 296, .9, .75], [.58, 246, 1.2, .9], [.7, 290, 1.35, .95], [.8, 236, 1.1, .9], [.89, 284, 1.25, .95]] : [];
    wolken.forEach(function (w) { if (W * w[0] > frei + 40) oben += wolke(W * w[0], H - w[1], w[2], w[3]); });
    if (/schnee/.test(wx || "")) oben += '<g class="h-flocken">' + streuen(W / 16, .6, function (x, y, k) { return '<circle cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="' + (1.2 + k * 1.6).toFixed(1) + '"/>'; }) + "</g>";
    if (/regen|gewitter/.test(wx || "")) oben += '<path class="h-regen" d="' + streuen(W / 16, .6, function (x, y) { return "M" + x.toFixed(1) + " " + y.toFixed(1) + "l-3 11"; }) + '"/>';
  }
  function verlauf(id, farbe) { return '<linearGradient id="' + id + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--' + farbe + ')"/><stop offset="1" stop-color="var(--h-dunst)"/></linearGradient>'; }
  /* Drei Huegelketten, jede bleibt unter der dahinter (weiches Maximum) */
  function unter(vorher, y) { return Math.log(Math.exp(vorher / 9) + Math.exp(y / 9)) * 9; }
  /* Je bergiger die Gegend (Hoehenspanne im Umkreis, relief_m), desto hoeher und steiler die hinteren Ketten: Schwarzwald und
     Alpenvorland bleiben Huegel, Achensee und Schweiz werden Berge mit runden Kuppen, keine Zacken (Stefan 23.12.) */
  var berg = Math.max(0, Math.min(1, ((relief == null ? 500 : relief) - 450) / 1100)), flach = Math.min(1, .45 + (relief == null ? 500 : relief) / 900);
  /* Bergkette aus einzelnen Gipfeln mit runder Kuppe; Hoehe 0 bis 1 ueber dem Tal, dazwischen weiche Sattel */
  function berge(abstand, start) {
    var g = [], n = start;
    function wert() { n = (n * 16807) % 2147483647; return n / 2147483647; }
    for (var m = -abstand * wert(); m < W / q + abstand; m += abstand * (.6 + .7 * wert())) g.push([m, .38 + .62 * wert(), abstand * (.62 + .3 * wert())]);
    return function (x) { return Math.log(g.reduce(function (z, k) { var d = (x - k[0]) / k[2]; return z + Math.exp(14 * (k[1] - Math.sqrt(d * d + .009) * .95)); }, 1)) / 14; };
  }
  var hinten = berge(210, 90125), vorn = berge(150, 2112);
  function kette(welle, gipfel) { return (1 - berg) * flach * welle + berg * gipfel; }
  function a(x) { x /= q; return H * (.55 + .1 * berg) - H * kette(.075 * Math.sin(x / 210 + 2.2) + .035 * Math.sin(x / 97 + .4), .34 * hinten(x)); }
  function b(x) { var u = x / q; return unter(a(x) + 16 * (1 - .6 * berg), H * (.68 + .06 * berg) - H * kette(.07 * Math.sin(u / 165 + .3) + .03 * Math.sin(u / 71 + 1.1), .2 * vorn(u))); }
  function c(x) { var u = x / q; return unter(b(x) + 14, H * .79 - H * flach * (.055 * Math.sin(u / 140 + 4.1) + .02 * Math.sin(u / 59))); }
  function huegel(id, f) { var d = "M0 " + H; for (var x = 0; x <= W + 6; x += 6) d += "L" + x + " " + f(x).toFixed(1); return '<path fill="url(#' + id + ')" d="' + d + "V" + H + 'z"/>'; }
  return '<svg class="himmel' + (trueb ? " trueb" : "") + '" data-relief="' + (relief == null ? "" : Math.round(relief)) + '" data-wetter="' + esc(schmal ? "" : wx || "") + '" aria-hidden="true" preserveAspectRatio="none" viewBox="0 0 ' + W + " " + H + '"><defs><linearGradient id="h-luft" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--h-1)"/><stop offset=".34" stop-color="var(--h-2)"/><stop offset=".66" stop-color="var(--h-3)"/></linearGradient>' +
    verlauf("h-a", "h-hu1") + verlauf("h-b", "h-hu2") + verlauf("h-c", "h-hu3") + '<radialGradient id="h-sch"><stop offset="0" stop-color="var(--h-schein)" stop-opacity=".95"/><stop offset=".2" stop-color="var(--h-schein)" stop-opacity=".6"/><stop offset="1" stop-color="var(--h-schein)" stop-opacity="0"/></radialGradient></defs>' +
    '<rect width="' + W + '" height="' + H + '" fill="url(#h-luft)"/>' + sterne + '<circle cx="' + sx + '" cy="' + sy + '" r="' + (schmal ? 95 : 170) + '" fill="url(#h-sch)"' + (trueb ? ' opacity=".5"' : "") + "/>" +
    huegel("h-a", a) + huegel("h-b", b) + huegel("h-c", c) + oben + "</svg>";
}
/* Ueberschrift im Himmel: Datum, Ort und wie viele Loipen dort gehen. Ohne gewaehlten Ort fragt sie danach. */
function talKopf(g, o, e, schmal) {
  var tag = new Date().toLocaleDateString("de-DE", {weekday: schmal ? "short" : "long", day: "numeric", month: "long"});
  if (!g) return '<p class="eyebrow">' + esc(tag) + (o ? ' · <span class="nw">' + esc(ortKurz(o.name)) + "</span>" : "") + "</p><h1>Wo willst du laufen?</h1>";
  var l = e.l, d = dist(o, g), name = g.name.replace(/\s*\(.*$/, "");
  var marke = !l && !S.ortGeraten ? "Heute keine offene Loipe" : !l || l.gebiet !== g ? "" : l.entf != null && l.entf > NAH_KM ? (schmal ? "Nächster offener Ort" : "Nächster Ort mit offener Loipe") : l.status === "eingeschraenkt" ? "Heute nur eingeschränkt" : "Bester Ort heute";
  return '<p class="eyebrow">' + esc(tag) + (marke ? ' · <span class="marke">' + marke + "</span>" : "") + "</p>" +
    "<h1" + (name.length > 22 ? ' class="lang"' : "") + '><a id="ort-link" ' + gk(g) + ">" + esc(name) + "</a></h1>" +
    '<p class="lage"><b>' + g.loipen.filter(befahrbar).length + " von " + g.loipen.length + "</b> " + (g.loipen.length === 1 ? "Loipe" : "Loipen") + " befahrbar" + (d != null ? ' · <span class="nw">' + zahl(d, 0) + " km entfernt</span>" : "") + "</p>";
}
/* Platz der Ueberschrift: laeuft sie ueber drei Zeilen, wird der Himmel hoeher, damit sie nicht in die Ortsnamen geraet;
   die Breite haelt am PC Wolken und Flocken von der Schrift fern. */
function talPlatz(kopf, schmal) {
  var t = document.createElement("div"); t.className = "sky"; t.style.cssText = "visibility:hidden;width:" + TALB + "px";
  t.innerHTML = '<div class="talk">' + kopf + "</div>"; view.appendChild(t);
  var h = t.firstChild.offsetHeight, m = document.createRange(), breit = 0;
  t.querySelectorAll(".talk > *").forEach(function (x) { m.selectNodeContents(x); breit = Math.max(breit, m.getBoundingClientRect().width); });
  t.remove();
  return {mehr: Math.max(0, h - (schmal ? 80 : 100)), breit: breit + 22};
}
/* Ruhiges Tal (Stefan 23.12.): Orte mit offener Loipe und der gewaehlte Ort sind gross und fett, alle anderen kleine Punkte
   mit leiserem Namen. Der gewaehlte Ort traegt einen kleinen hellen Schein und einen weissen Punkt, keinen grossen Kreis.
   Jeder Kopf ist ein Schalter und zeigt darunter die Angaben zu seinem Ort. */
function talprofil(gebiete, wahl, schmal) {
  var sorted = gebiete.filter(function (g) { return g.lon != null; }).sort(function (a, b) { return a.lon - b.lon; });
  if (!sorted.length) return "";
  var s = "", n = sorted.length, H = TALH, stielAuf = schmal ? 34 : KOPF_ABSTAND, fuss = H - (schmal ? 32 : 46), hub = schmal ? 40 : 60;
  /* Die Nadeln stehen nach Laengengrad von West nach Ost; der Grat verlaeuft durch die echten Hoehen der Orte. */
  var hs = sorted.map(function (g) { return g.hoehe_m; }).filter(function (h) { return h != null; });
  var hmin = hs.length ? Math.min.apply(null, hs) : 0, hmax = hs.length ? Math.max.apply(null, hs) : 1, hspan = Math.max(hmax - hmin, 200);
  var px = sorted.map(function (g, i) { return n === 1 ? TALW / 2 : RAND + i * ((TALW - 2 * RAND) / (n - 1)); });
  var py = sorted.map(function (g) { return fuss - hub * ((g.hoehe_m == null ? (hmin + hmax) / 2 : g.hoehe_m) - hmin) / hspan; });
  function grat(x) {
    if (x <= px[0]) return py[0] + (px[0] - x) * .12;
    if (x >= px[n - 1]) return py[n - 1] + (x - px[n - 1]) * .12;
    var i = 0; while (x > px[i + 1]) i++;
    var t = (x - px[i]) / (px[i + 1] - px[i]);
    return py[i] + (py[i + 1] - py[i]) * (1 - Math.cos(t * Math.PI)) / 2;
  }
  function flaeche(f) { var d = "M0 " + H; for (var x = 0; x < TALW; x += 5) d += "L" + x + " " + f(x).toFixed(1); return d + "L" + TALW + " " + f(TALW).toFixed(1) + "V" + H + "Z"; }
  s += '<defs><linearGradient id="rg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--ridge1)"/><stop offset="1" stop-color="var(--ridge2)"/></linearGradient><radialGradient id="s-ho"><stop offset=".3" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>' +
    '<path class="s-ridge" d="' + flaeche(grat) + '"/><path class="s-wehe" d="' + flaeche(function (x) { return Math.max(grat(x) + 14, H - (schmal ? 16 : 24) - 7 * Math.sin(x / 130 + 1) - 4 * Math.sin(x / 51)); }) + '"/>';
  /* Namen so tief wie moeglich direkt ueber der Nadel, ohne Ueberlappung und ohne Verbindungslinie (U33, Stefan 08.12.) */
  var punkte = sorted.map(function (g, i) {
    var st = gebietStatus(g), auf = st === "offen" || st === "eingeschraenkt", an = !!wahl && g.slug === wahl.slug, stiel = auf || an ? stielAuf : 24;
    return {name: g.name.replace(/\s*\(.*$/, ""), x: px[i], kopf: py[i] - stiel, stiel: stiel, r: auf ? 11 : an ? 9 : 6, st: st, an: an, auf: auf, schrift: an ? 1.17 : auf ? 1 : .88};
  });
  var lage = beschriftung(punkte);
  sorted.forEach(function (g, i) {
    var p = punkte[i], b = lage[i], kr = p.auf ? 10 : p.an ? 8 : 5.5, titel = esc(g.name) + (g.hoehe_m == null ? "" : " (" + g.hoehe_m + " m)") + ": " + (p.st === "unbekannt" ? "Keine Angabe" : WORT[p.st]);
    s += '<a href="' + esc(g.pfad || "#/gebiet/" + g.slug) + '" role="button" aria-pressed="' + p.an + '" aria-label="' + titel + '" data-ort="' + esc(g.slug) + '"><title>' + titel + "</title>" +
      '<rect class="s-tipp" x="' + (p.x - 22) + '" y="' + (p.kopf - 22) + '" width="44" height="' + Math.max(44, p.stiel + 30) + '"/>' +
      '<line class="s-l" x1="' + p.x + '" y1="' + py[i] + '" x2="' + p.x + '" y2="' + (p.kopf + kr) + '" stroke-width="1.5"/>' +
      (p.an ? '<circle class="s-an" cx="' + p.x + '" cy="' + p.kopf + '" r="30" fill="url(#s-ho)"/>' : "") +
      /* Stefan 29.11.: im Talprofil keine Zeichen in den Koepfen, nur Farbe, Groesse und Rand */
      '<circle class="kopf" data-s="' + p.st + '" cx="' + p.x + '" cy="' + p.kopf + '" r="' + kr + '" fill="' + talFarbe(p.st) + '" stroke="' + (p.st === "unbekannt" ? "#3d4b57" : "var(--ink)") + '" stroke-width="' + (p.auf || p.an ? 2 : 1.2) + '"/>' +
      (p.an ? '<circle class="s-mitte" cx="' + p.x + '" cy="' + p.kopf + '" r="3.6"/>' : "") +
      '<text class="s-t' + (p.an ? " wahl" : p.auf ? "" : " leise") + '" x="' + b.x + '" y="' + b.y + '" text-anchor="middle">' + b.zeilen.map(function (z, k) { return '<tspan x="' + b.x + '" dy="' + (k ? ZEILE_PX : -(b.zeilen.length - 1) * ZEILE_PX) + '">' + esc(z) + (k < b.zeilen.length - 1 ? " " : "") + "</tspan>"; }).join("") + "</text></a>";
  });
  return '<svg viewBox="0 0 ' + TALW + " " + H + '" style="min-width:' + (schmal ? TALW + "px" : "0") + '" role="group" aria-label="Talprofil: die Loipengebiete von West nach Ost, die Höhe der Nadeln folgt der Höhe der Orte. Ein Ort zeigt darunter seine Angaben.">' + s + "</svg>";
}

var NAH_KM = 50;
/* Die wichtigsten Angaben fuer die Entscheidung heute: grosser Wert, darunter wofuer er steht */
function fakt(wert, wort, id, titel) { return '<div' + (id ? ' id="' + id + '"' : "") + (titel ? ' title="' + esc(titel) + '"' : "") + "><b>" + wert + "</b><small>" + esc(wort) + "</small></div>"; }
/* U48: Schneehoehe mit dem Namen der Messstation des Gebiets. Fehlt die Messung, steht das da, statt den Wert eines
   anderen Gebiets zu zeigen. Aeltere Messungen tragen ihr Datum. */
function schneeFakt(g) {
  var s = g.schnee || {};
  if (s.schneehoehe_cm == null) return fakt("–", "Schnee: keine Messung", "ort-schnee");
  var st = s.station_name || s.station_id, kurz = String(st || g.name).replace(/\s*\(.*$/, ""), neu = s.neuschnee_48h_cm >= 1 ? zahl(s.neuschnee_48h_cm, 0) + " cm neu, " : "";
  return fakt(zahl(s.schneehoehe_cm, 0) + " cm", "Schnee, " + neu + kurz + (s.messtag && s.messtag < heuteIso() ? " (" + datum(s.messtag).slice(0, 6) + ")" : ""), "ort-schnee",
    "Gemessen am " + datum(s.messtag) + (st ? " an der Station " + st : "") + (neu ? ", Neuschnee der letzten 48 Stunden" : ""));
}
function wetterAm(g, tage) {
  var d = new Date(); d.setDate(d.getDate() + tage);
  var iso = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
  return (g && g.vorhersage || []).filter(function (v) { return v.datum === iso; })[0];
}
function wetterFakt(g, tage) {
  var w = wetterAm(g, tage);
  if (!w || w.tmax == null) return "";
  return fakt(wxIcon(w.symbol) + "<span>" + Math.round(w.tmax) + " °C</span>", (tage ? "morgen" : "heute") + (w.symbol ? ", " + WX_NAME[w.symbol] : ""));
}

/* ---------- Seiten ---------- */
/* Roh-Kuerzel aus OSM (z. B. "SC3a") taugen nicht als Name in der Ueberschrift: ein Name braucht ein Wort mit 4 Buchstaben. */
function lesName(n) { return String(n || "").replace(/\s*\([^)]*\)/g, "").replace(/^[A-Z]{1,3}\d+[a-z]?[\s–-]+/, "").trim(); }
function nameOk(n) { return /[A-Za-zÄÖÜäöüß]{4,}/.test(n || ""); }
/* Kurzform fuer Eyebrow und Kopfzeile: ohne Klammerzusatz und ohne "Mein Standort · ". */
function ortKurz(n, mitPraefix) { n = String(n || "").replace(/\s*\([^)]*\)\s*$/, ""); return mitPraefix ? n : n.replace(/^Mein Standort · /, ""); }
/* U59 "Wohin heute?": alles zaehlt als km Anfahrt (Luftlinie). Jeder fehlende km bis EMPF_LAENGE kostet 7 (eine 1-km-Uebungsrunde
   ist keine Fahrt wert, unbekannte Laenge zaehlt wie 3 km), jeder cm Neuschnee der letzten 48 Stunden spart 1 bis hoechstens 15.
   Alte Meldungen kosten 15, ab einer Woche 40; ist unser Abruf veraltet, 30. */
var EMPF_LAENGE = 6, WAHL_KM = 100;
function aufwand(l) {
  var n = l.quelle_stand ? tageHer(l.quelle_stand) : 0;
  return (l.entf == null ? 1e6 : l.entf) + 7 * Math.max(0, EMPF_LAENGE - (l.laenge_km == null ? 3 : l.laenge_km)) - Math.min(Math.max(neu48(l), 0), 15) + (n > 7 ? 40 : n > 1 ? 15 : 0) + (l.veraltet ? 30 : 0);
}
/* offen gemeldet ohne Uhrzeit und an der Station kaum Schnee */
function schwachBelegt(l) { var s = l.gebiet.schnee || {}; return !l.quelle_stand && s.schneehoehe_cm != null && s.schneehoehe_cm < 5; }
/* Beste Loipe je Gebiet, die beste zuerst. Eingeschraenkte und schwach belegte kommen nur hinein, wenn es sonst im Umkreis
   von WAHL_KM keine drei Gebiete gibt. */
function wohinWahl(o, loipen) {
  function gebiete(liste) { var g = {}; liste.forEach(function (l) { if (l.entf != null && l.entf <= WAHL_KM) g[l.gebiet.slug] = 1; }); return Object.keys(g).length; }
  var alle = loipen.filter(befahrbar), offen, fest, da = {};
  alle.forEach(function (l) { l.entf = dist(o, l.lat != null ? l : l.gebiet); });
  offen = alle.filter(function (l) { return l.status === "offen"; });
  fest = offen.filter(function (l) { return !schwachBelegt(l); });
  function stufe(l) { return l.status !== "offen" ? 25 : schwachBelegt(l) ? 20 : 0; }
  var liste = (gebiete(fest) >= 3 ? fest : gebiete(offen) >= 3 ? offen : alle).sort(function (a, b) { return aufwand(a) + stufe(a) - aufwand(b) - stufe(b) || a.id - b.id; });
  /* U34 AK 2: vorn steht eine eingeschraenkte nur, wenn im Umkreis von NAH_KM nichts offen ist */
  var erste = liste[0] && liste[0].status !== "offen" && liste.filter(function (l) { return l.status === "offen" && l.entf != null && l.entf <= NAH_KM; })[0];
  if (erste) liste = [erste].concat(liste);
  return liste.filter(function (l) { var k = l.gebiet.slug; if (da[k]) return false; da[k] = 1; return true; });
}
/* l = beste Loipe, drei = sie und die besten Loipen zweier weiterer Orte, moeglichst hoechstens 30 km weiter weg */
function empfehlung(o, offene) {
  var k = wohinWahl(o, offene), a = k[0], rest = k.slice(1), nahe = rest.filter(function (l) { return l.entf != null && l.entf <= a.entf + 30; });
  return {l: a, drei: a ? [a].concat((nahe.length > 1 ? nahe : rest.filter(function (l) { return l.entf != null && l.entf <= WAHL_KM; })).slice(0, 2)) : []};
}
window.__LB_wohin = function (o) { return wohinWahl(o || S.ort, S.loipen); };  // fuer den Test U59
/* Startseite, Entwurf C (Stefan 23.12.): unter dem Tal stehen die Angaben zu einem Ort. Vorgewaehlt ist der Ort der
   Empfehlung, ein Tippen auf einen Kopf im Tal waehlt einen anderen. */
function leseName(l) { return nameOk(lesName(l.name)) ? lesName(l.name) : l.name; }
/* U59: Vergleichswerte eines Orts. Laenge = laengste Loipe, die dort gerade offen (oder nur eingeschraenkt) ist. */
function ortWerte(l) {
  var g = l.gebiet, s = g.schnee || {}, d = dist(S.ort, g), km = g.loipen.filter(function (x) { return befahrbar(x) && (l.status !== "offen" || x.status === "offen") && x.laenge_km != null; }).map(function (x) { return x.laenge_km; });
  return {km: d == null ? l.entf : d, lang: km.length ? Math.max.apply(null, km) : null, neu: s.neuschnee_48h_cm, schnee: s.schneehoehe_cm};
}
function kurzZahl(x) { return zahl(x, x % 1 ? 1 : 0); }
function ortName(g) { return g.name.replace(/\s*\(.*$/, ""); }
/* Warum dieser Ort eine gute Wahl ist, verglichen mit dem besten */
function wohinGrund(l, a) {
  if (l === a) return l.entf != null && l.entf > NAH_KM ? "Nächster offener Ort" : "Bester Ort heute";
  var x = ortWerte(l), y = ortWerte(a);
  if (l.status !== "offen") return "Eingeschränkt";
  if (x.neu != null && y.neu != null && x.neu - y.neu >= 3) return "Mehr Neuschnee";
  if (x.schnee != null && y.schnee != null && x.schnee - y.schnee >= 5) return "Mehr Schnee";
  if (y.km - x.km >= 2) return "Näher dran";
  if (x.lang != null && y.lang != null && x.lang - y.lang >= 1) return "Längere Loipe";
  return meldung(l).art === "frisch" && meldung(a).art !== "frisch" ? "Frischer gemeldet" : "Auch gut";
}
/* Kurze Angaben mit Punkt dazwischen; bricht die Zeile um, bleibt kein Punkt am Zeilenende stehen (.pkt in app.css) */
function punkte(teile) { return '<span class="pkt"><span>' + teile.map(function (t) { return '<span class="nw">' + esc(t) + "</span>"; }).join(" ") + "</span></span>"; }
/* Umschalter unter dem Tal (Stefan 24.12., Entwurf 1): waehlt denselben Ort wie ein Tippen im Tal */
function wohinHtml(drei, wahl) {
  if (drei.length < 2) return "";
  return '<div class="wohin" role="group" aria-label="Wohin heute?">' + drei.map(function (l) {
    var w = ortWerte(l);
    return '<button type="button" data-ort="' + esc(l.gebiet.slug) + '" aria-pressed="' + (l.gebiet === wahl) + '"><em>' + wohinGrund(l, drei[0]) + "</em><b>" + esc(ortName(l.gebiet)) + "</b><small>" +
      punkte([zahl(w.km, 0) + " km entfernt", w.lang == null ? null : "Loipe bis " + kurzZahl(w.lang) + " km", w.schnee == null ? null : zahl(w.schnee, 0) + " cm Schnee" + (w.neu >= 1 ? ", " + zahl(w.neu, 0) + " neu" : "")].filter(Boolean)) + "</small></button>";
  }).join("") + "</div>";
}
/* Vergleich der Orte unter dem Wetter (Stefan 24.12., aus Entwurf 3). Hervorgehoben ist ein Wert nur, wenn er allein vorn liegt. */
function vergleichHtml(drei) {
  if (drei.length < 2) return "";
  var w = drei.map(ortWerte);
  function reihe(titel, k, einheit, hoch, stellen) {
    var da = w.map(function (x) { return x[k] == null ? null : +x[k].toFixed(stellen); }), zahlen = da.filter(function (x) { return x != null; });
    var best = zahlen.length > 1 ? Math[hoch ? "max" : "min"].apply(null, zahlen) : null;
    if (zahlen.filter(function (x) { return x === best; }).length !== 1) best = null;
    return '<tr><th scope="row">' + titel + "</th>" + da.map(function (x) { return x == null ? "<td>–</td>" : "<td" + (x === best ? ' class="best"' : "") + ">" + kurzZahl(x) + " " + einheit + "</td>"; }).join("") + "</tr>";
  }
  return '<section class="vgl" id="vergleich"><h2 class="sec">' + (drei.length === 3 ? "Die drei besten Orte im Vergleich" : "Die zwei besten Orte im Vergleich") + '</h2><table style="--n:' + drei.length + '"><thead><tr><td></td>' +
    drei.map(function (l) { return '<th scope="col"><a ' + gk(l.gebiet) + ">" + esc(ortName(l.gebiet)) + "</a></th>"; }).join("") + "</tr></thead><tbody>" +
    reihe("Entfernung", "km", "km", false, 0) + reihe("Neuschnee in 48 Std.", "neu", "cm", true, 0) + reihe("Schneehöhe", "schnee", "cm", true, 0) + reihe("Längste offene Loipe", "lang", "km", true, 1) +
    '<tr><th scope="row">Gemeldet</th>' + drei.map(function (l) { var m = meldung(l); return '<td><span class="mt m-' + m.art + '">' + esc(m.kurz) + "</span></td>"; }).join("") + "</tr></tbody></table></section>";
}
function ortPanel(g, e, zahlLink) {
  var l = e.l;
  var offen = g.loipen.filter(offenGemeldet).sort(function (x, y) { return (y === l) - (x === l) || rang(x) - rang(y) || (y.laenge_km || 0) - (x.laenge_km || 0); });
  /* U58: je Quelle ein Satz; ohne offene Loipe gibt es kein Schild, dann nennt der Satz auch das Alter */
  var letzte = g.loipen.filter(function (x) { return x.abgerufen; }).sort(function (x, y) { return SORT.stand(x, y); })[0];
  var saetze = (offen.length ? offen.slice(0, 3).map(beleg) : letzte ? [meldungSatz(letzte)] : []).filter(function (t, i, alle) { return alle.indexOf(t) === i; });
  return '<section class="ortp" id="ortpanel" data-ort="' + esc(g.slug) + '" aria-live="polite">' +
    '<div class="fakten4">' + (g.hoehe_m == null ? "" : fakt(zahl(g.hoehe_m, 0) + " m", "Höhe")) + schneeFakt(g) + wetterFakt(g, 0) + wetterFakt(g, 1) + "</div>" +
    (offen.length ? '<div class="ortl">' + offen.slice(0, 3).map(function (x) {
      return "<a " + (x === l ? 'id="reco-link" ' : "") + lk(x) + '><span class="n"><b>' + esc(leseName(x)) + "</b>" + sonderBadge(x) + "</span>" + schild(x) + "<small>" +
        punkte([x.gespurt_km > 0 ? zahl(x.gespurt_km) + " km gespurt" : x.laenge_km != null ? zahl(x.laenge_km) + " km lang" : null, {klassisch: "Klassisch", skating: "Skating", beides: "Klassisch und Skating"}[x.technik], x.schwierigkeit !== "unbekannt" ? x.schwierigkeit : null].filter(Boolean)) + "</small></a>";
    }).join("") + "</div>" : '<p class="ortzu">Hier ist gerade keine Loipe offen.' + (l ? ' <button type="button" class="link" data-ort="' + esc(l.gebiet.slug) + '">' + (l.entf != null && l.entf > NAH_KM ? "Nächster offener Ort" : "Bester Ort heute") + ": " + esc(l.gebiet.name) + "</button>" : S.ortGeraten ? "" : S.teil ? " Auch in der Umgebung ist nichts offen, wir laden noch die weiter entfernten Gebiete." : " Auch alle anderen Quellen melden die Loipen als geschlossen oder ohne Angabe. Wir prüfen in der Saison dreimal täglich.") + "</p>") +
    (saetze.length ? '<p class="lage">' + esc(saetze.join(". ")) + ".</p>" : "") +
    '<div class="facts"><a class="btn prim" ' + gk(g) + ">Zum Ort</a>" + (S.ortGeraten ? "" : zahlLink) + "</div></section>";
}
/* 12: ohne gewaehlten Ort nichts als "deine Naehe" ausgeben, sondern fragen. Das Geraet wird erst nach dem Tippen gefragt. */
function ortFrageHtml(o, zahlLink, mitTitel) {
  return '<section class="ortp">' + (mitTitel ? "<h2>Wo willst du laufen?</h2>" : "") + '<p class="lage">Dann zeigen wir dir die beste offene Loipe in deiner Umgebung.' + (o ? " Bis dahin siehst du oben die Gegend um " + esc(ortKurz(o.name)) + "." : "") + '</p><div class="facts" id="ortfrage">' +
    (gpsMoeglich() ? '<button type="button" class="btn prim" id="of-gps">Mein Standort</button>' : "") + '<button type="button" class="btn' + (gpsMoeglich() ? "" : " prim") + '" id="of-ort">Ort oder PLZ eingeben</button>' + zahlLink + '</div><p class="fine" id="of-info" role="status"></p></section>';
}
var GPS_TEXT = {unsicher: "Der Browser gibt den Standort nur auf sicheren Seiten (https) frei. Suche deinen Ort einfach unten.",
  verweigert: "Der Standort wurde nicht freigegeben. Du kannst ihn in den Browser-Einstellungen erlauben oder einen Ort suchen.",
  fehlt: "Dein Gerät kann den Standort nicht bestimmen. Suche deinen Ort.",
  fehler: "Der Standort ließ sich gerade nicht bestimmen. Suche deinen Ort."};
function ortFrageBinden() {
  var g = document.getElementById("of-gps"), b = document.getElementById("of-ort"), info = document.getElementById("of-info");
  if (b) b.addEventListener("click", function () { ortDialog(b); });
  if (g) g.addEventListener("click", function () {
    info.textContent = "Standort wird bestimmt …";
    gpsHolen(function (p) { setzeOrt(p); route(); }, function (grund) { info.textContent = GPS_TEXT[grund]; });
  });
}
function seiteHeute(q) {
  var o = S.ort, nah = S.gebiete.slice().sort(function (a, b) { return (dist(o, a) == null) - (dist(o, b) == null) || dist(o, a) - dist(o, b); });
  /* Gebiete, die nur aus OpenStreetMap stammen (Slug "osm-...", P47: Lage ohne Status), nehmen im Talprofil keinen
     Platz weg, solange es genug andere Gebiete gibt. */
  var ohneOsm = nah.filter(function (g) { return g.slug.indexOf("osm-") !== 0; });
  var schmal = window.matchMedia && window.matchMedia("(max-width:600px)").matches, maxK;
  talBreite(schmal); maxK = talAnzahl(schmal);
  var zeig = (ohneOsm.length >= maxK ? ohneOsm : nah).slice(0, maxK);
  var offene = S.loipen.filter(befahrbar), e = S.ortGeraten ? {} : empfehlung(o, offene), kz = S.idx.kennzahlen;
  /* Die drei Orte von "Wohin heute?" stehen immer im Tal, auch wenn sie weiter weg liegen */
  var drei = e.drei || [], dreiG = drei.map(function (l) { return l.gebiet; });
  dreiG.forEach(function (g) {
    if (zeig.indexOf(g) >= 0) return;
    for (var i = zeig.length - 1; i >= 0; i--) if (dreiG.indexOf(zeig[i]) < 0) { zeig[i] = g; return; }
  });
  if (schmal) TALW = Math.max(TALW, 2 * RAND + (zeig.length - 1) * TAL_SCHRITT);
  /* Die Wahl gilt, solange der Ausgangsort derselbe bleibt */
  var ortKey = o ? o.lat + "," + o.lon : "", gewaehlt = S.talWahl && S.talWahl.key === ortKey ? zeig.filter(function (g) { return g.slug === S.talWahl.slug; })[0] : null;
  var wahl = gewaehlt || (e.l && e.l.gebiet) || (S.ortGeraten ? null : zeig[0]) || null;
  var anzahl = S.teil ? kz.befahrbar : offene.length;
  var zahlLink = '<a class="btn" id="k-offen" href="#/loipen?offen=1&amp;sort=entfernung"><span>' + (anzahl == null ? "Alle" : "<b>" + anzahl + "</b>") + (anzahl == null ? " befahrbaren Loipen" : " befahrbare Loipen") + "</span></a>";
  var sonder = S.teil ? kz.sonder_offen : S.loipen.filter(function (l) { return l.sonder && offenGemeldet(l); }).length;  /* U44 AK 2 */
  /* Wie bergig: Mittel aus dem naechsten Ort und dem mittleren aller gezeigten Orte. Tippen auf einen Ort aendert die Berge nicht. */
  var hs = zeig.map(function (g) { return g.relief_m; }).filter(function (r) { return r != null; }), nahR = zeig[0] && zeig[0].relief_m;
  var relief = hs.length ? hs.sort(function (a, b) { return a - b; })[Math.floor(hs.length / 2)] : null;
  if (nahR != null) relief = (relief + nahR) / 2;
  var oben = talKopf(wahl, o, e, schmal), platz = talPlatz(oben, schmal), wx = wetterAm(wahl || zeig[0], 0); TALH += platz.mehr;
  var h = '<div class="heute">' + (S.demo ? '<p class="demo">Vorschau mit Beispielwerten, keine echten Daten.</p>' : "") +
    '<section class="sky">' + himmel(TALH, schmal, wx && wx.symbol, platz.breit, relief) + '<div class="scr">' + talprofil(zeig, wahl, schmal) + '</div><div class="talk" aria-live="polite">' + oben + "</div></section>" +
    legende(zeig.reduce(function (z, g) { z[gebietStatus(g)] = 1; return z; }, {})) +
    wohinHtml(drei, wahl) + (wahl ? ortPanel(wahl, e, zahlLink) : "") + (S.ortGeraten ? ortFrageHtml(o, zahlLink, !!wahl) : "") + meineKurz();
  var wetterOrt = wahl || nah[0];
  if (wetterOrt && wetterOrt.vorhersage.length) h += '<h2 class="sec">Ausblick für ' + esc(wetterOrt.name) + "</h2>" + vorhersageHtml(wetterOrt);
  h += vergleichHtml(drei);
  /* 15: Karten nur fuer Gebiete, in denen heute etwas geht, darin nur die befahrbaren Loipen; der Rest steht darunter in einer Zeile */
  var auf = [], zu = [];
  zeig.forEach(function (g) { (g.loipen.some(offenGemeldet) ? auf : zu).push(g); });
  if (schmal) zu = zu.filter(function (g) { return nah.indexOf(g) < 5; });  /* am Handy bleibt die Liste kurz, das Tal zeigt mehr */
  function kopf(g) { var d = dist(o, g); return '<a class="gk" ' + gk(g) + "><h3>" + esc(g.name) + neuschneeBadge(g) + "</h3><p>" + (d != null ? zahl(d, 0) + " km entfernt · " : "") + esc(kmKurz(kmZahlen(g.loipen))) + "</p></a>"; }
  h += '<h2 class="sec">' + (S.ortGeraten ? "Gebiete rund um " + esc(ortKurz(o && o.name)) : "Gebiete in deiner Nähe") + "</h2>" +
    (auf.length ? '<div class="cards">' + auf.map(function (g) {
      var offen = g.loipen.filter(offenGemeldet).sort(function (a, b) { return rang(a) - rang(b); }), best = offen.slice(0, 3);
      return '<div class="gc glass">' + kopf(g) +
        best.map(function (l) { return '<a class="r" ' + lk(l) + "><span>" + esc(l.name) + sonderBadge(l) + "</span>" + chip(l.status, l) + "</a>"; }).join("") +
        '<a class="mehr fine" ' + gk(g) + ">" + (offen.length > best.length ? offen.length - best.length + " weitere befahrbar, alle " : "alle ") + g.loipen.length + " Loipen</a></div>";
    }).join("") + "</div>" : "") +
    (zu.length ? (auf.length ? '<h3 class="s-titel">Hier ist gerade nichts offen</h3>' : '<p class="fine">In diesen Gebieten ist gerade nichts offen.</p>') + '<div class="cards zuliste">' + zu.map(function (g) { return '<div class="gc zu glass">' + kopf(g) + "</div>"; }).join("") + "</div>" : "") +
    '<p><a class="btn" href="#/loipen">Alle ' + kz.loipen + " Loipen ansehen</a></p>" + (sonder ? '<p class="fine" id="k-sonder">Dazu ' + sonder + " offene Sonderloipe" + (sonder > 1 ? "n" : "") + " (Snowfarming, Opening, Gletscher oder nur für Gruppen), nicht mitgezählt.</p>" : "") + "</div>";
  if (S.still && h === S.heuteHtml && view.querySelector(".heute")) return;  /* nachgeladene Regionen aendern hier nichts */
  S.heuteHtml = h; view.innerHTML = h;
  talWischen(zeig, wahl);
  ortFrageBinden();
  function waehle(slug, imUmschalter) {
    S.talWahl = {key: ortKey, slug: slug}; S.heuteHtml = null; seiteHeute(q);
    var neu = view.querySelector((imUmschalter ? ".wohin button" : ".sky a") + '[data-ort="' + slug + '"]'); if (neu) neu.focus({preventScroll: true});
  }
  view.querySelectorAll(".sky a[data-ort], .ortzu [data-ort], .wohin [data-ort]").forEach(function (b) {
    b.addEventListener("click", function (ev) { if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return; ev.preventDefault(); waehle(b.dataset.ort, !!b.closest(".wohin")); });
    if (b.tagName !== "BUTTON") b.addEventListener("keydown", function (ev) { if (ev.key === " ") { ev.preventDefault(); waehle(b.dataset.ort); } });
  });
}

function filterLeiste(q, basis, ohneSort, ohneMax) {
  var qq = Object.assign({}, q); qq.leicht = schwQ(q) === "leicht" ? "1" : "";
  function tog(k, v, text, kl) { var an = qq[k] === v; return '<button type="button" class="tog' + (kl || "") + '" data-k="' + k + '" data-v="' + (an ? "" : v) + '" aria-pressed="' + an + '">' + text + "</button>"; }
  var regs = wahlGruppen().map(function (gr) { return '<optgroup label="' + esc(gr.name) + '">' + gr.regionen.map(function (r) { return '<option value="' + esc(r.slug) + '"' + (q.region === r.slug ? " selected" : "") + ">" + esc(r.name) + "</option>"; }).join("") + "</optgroup>"; }).join("");
  var fr = '<label class="vh" for="f-r">Umkreis</label><select id="f-r"><option value="">Umkreis: alle</option>' + [5, 10, 15, 20, 25, 30, 40, 50, 75, 100, 150].map(function (r) { return '<option value="' + r + '"' + (q.r == r ? " selected" : "") + ">bis " + r + " km</option>"; }).join("") + "</select>";
  var nurOffen = tog("offen", "1", "Nur offene"), handy = modus() === "schmal", n = aktiveFilter(q) - (q.offen ? 1 : 0) - (q.r ? 1 : 0);
  /* 8: am Handy eine Zeile, der Rest klappt auf; der Zustand bleibt beim Neuzeichnen erhalten */
  var kopf = handy ? '<div class="filter fzeile" role="group" aria-label="Filter">' + nurOffen + fr + '<button type="button" class="tog" id="f-mehr" aria-expanded="' + !!S.filterOffen + '" aria-controls="f-panel">Filter' + (n > 0 ? " (" + n + ")" : "") + '</button></div><div id="f-panel"' + (S.filterOffen ? "" : " hidden") + ">" : "";
  return kopf + '<div class="filter" role="group" aria-label="' + (handy ? "Weitere Filter" : "Filter") + '">' + tog("gemerkt", "1", STERN + "<span>Gemerkte</span>", " fstern") + (handy ? "" : nurOffen) + tog("technik", "klassisch", "Klassisch") + tog("technik", "skating", "Skating") + tog("leicht", "1", "Leicht") + tog("rund", "1", "Rundkurs") + tog("nacht", "1", "Nachtloipe") +
    (ohneMax ? "" : '<label class="vh" for="f-max">Höchstlänge in km</label><input id="f-max" type="number" inputmode="decimal" min="0" step="0.5" placeholder="max. km" value="' + esc(q.max || "") + '">') +
    (handy ? "" : fr) +
    '<label class="vh" for="f-reg">Region</label><select id="f-reg"><option value="">Alle Regionen</option>' + regs + "</select>" +
    (ohneSort ? "" : '<label class="vh" for="f-sort">Sortierung</label><select id="f-sort">' + [["region", "Land und Region"], ["status", "Status"], ["entfernung", "Entfernung"], ["gespurt", "Gespurte km"], ["praeparierung", "Letzte Präparierung"], ["neuschnee", "Neuschnee 48 h"]].map(function (s) { return '<option value="' + s[0] + '"' + ((q.sort || "region") === s[0] ? " selected" : "") + ">Sortiert nach " + s[1] + "</option>"; }).join("") + "</select>") +
    '<button type="button" class="btn" id="teilen">Teilen</button>' + (aktiveFilter(q) ? '<a class="fine rueck" href="#' + basis + '">Filter zurücksetzen</a>' : "") + "</div>" + erweitertFilter(q) + (handy ? "</div>" : "");
}
/* U52: eingeklappt, damit die Leiste ruhig bleibt; offen, wenn einer der Filter aktiv ist */
function erweitertFilter(q) {
  var offen = !!(q.kosten || q.hm || q.schw || S.erwOffen), n = S.loipen.length, nk = 0, nh = 0;
  S.loipen.forEach(function (l) { if (kostenWert(l) != null) nk++; if (hmWert(l) != null) nh++; });
  function tog(k, v, text) { var an = q[k] === v; return '<button type="button" class="tog" data-k="' + k + '" data-v="' + (an ? "" : v) + '" aria-pressed="' + an + '">' + text + "</button>"; }
  function opt(w, t, a) { return '<option value="' + w + '"' + (a === w ? " selected" : "") + ">" + t + "</option>"; }
  return '<details class="erweitert" id="erweitert"' + (offen ? " open" : "") + '><summary>Erweiterte Filter</summary><div class="filter">' +
    tog("kosten", "frei", "Nur kostenlose") +
    '<label class="fl" for="f-kosten">Preis bis <input id="f-kosten" type="number" inputmode="decimal" min="0" step="0.5" placeholder="z. B. 7" value="' + esc(q.kosten && q.kosten !== "frei" ? q.kosten : "") + '"> € pro Tag</label>' +
    '<label class="fl" for="f-hm">Höhenmeter bis <input id="f-hm" type="number" inputmode="numeric" min="0" step="10" placeholder="z. B. 150" value="' + esc(q.hm || "") + '"> m</label>' +
    '<label class="vh" for="f-schw">Schwierigkeit</label><select id="f-schw">' + opt("", "Schwierigkeit: alle", schwQ(q)) + opt("leicht", "leicht", schwQ(q)) + opt("mittel", "mittel", schwQ(q)) + opt("schwer", "schwer", schwQ(q)) + "</select></div>" +
    '<p class="fine">Loipen ohne Angabe bleiben bei „Kosten“ und „Höhenmeter“ ausgeblendet. Angaben gibt es zu den Kosten für ' + nk + " von " + n + " Loipen, zu den Höhenmetern für " + nh + " von " + n + ".</p></details>";
}
function gruppen() {
  var g = [], akt = null;
  S.idx.regionen.forEach(function (r) { var n = gruppeName(r); if (!akt || akt.name !== n) { akt = {name: n, regionen: []}; g.push(akt); } akt.regionen.push(r); });
  return g;
}
/* P103: Regionen nur mit Loipen ohne Status stehen nicht zur Auswahl, die Liste waere dort leer */
function wahlGruppen() {
  return gruppen().map(function (gr) { return {name: gr.name, regionen: gr.regionen.filter(function (r) { return !r.nur_ohne_status; })}; }).filter(function (gr) { return gr.regionen.length; });
}
function filterBinden(q, basis) {
  var fm = document.getElementById("f-mehr");
  if (fm) fm.addEventListener("click", function () { S.filterOffen = !S.filterOffen; fm.setAttribute("aria-expanded", String(S.filterOffen)); document.getElementById("f-panel").hidden = !S.filterOffen; });
  view.querySelectorAll(".tog[data-k]").forEach(function (b) { b.addEventListener("click", function () {
    var n = Object.assign({}, q); n[b.dataset.k] = b.dataset.v;
    if (b.dataset.k === "leicht") { delete n.schw; if (!b.dataset.v) delete n.leicht; }  // U52: Schalter und Auswahl "Schwierigkeit" sind ein Zustand
    go(n, basis);
  }); });
  function sel(id, k) { var e = document.getElementById(id); if (e) e.addEventListener("change", function () { var n = Object.assign({}, q); n[k] = e.value; go(n, basis); }); }
  sel("f-max", "max"); sel("f-kosten", "kosten"); sel("f-hm", "hm"); sel("f-r", "r");
  var ew = document.getElementById("erweitert");
  if (ew) ew.addEventListener("toggle", function () { S.erwOffen = ew.open; });
  var fs = document.getElementById("f-schw");
  if (fs) fs.addEventListener("change", function () { var n = Object.assign({}, q); delete n.leicht; n.schw = fs.value; go(n, basis); }); sel("f-reg", "region"); sel("f-sort", "sort");
  var t = document.getElementById("teilen");
  if (t) t.addEventListener("click", function () {
    var url = location.href;
    if (navigator.share) navigator.share({title: "Loipenblick", url: url}).catch(function () {});
    else if (navigator.clipboard) navigator.clipboard.writeText(url).then(function () { t.textContent = "Link kopiert"; });
  });
}
var ANSICHTEN = {liste: "Liste", tabelle: "Tabelle", gebiete: "Gebiete", heute: "Heute fahrbar"};
/* breit (ab 1400 px): Tabelle zuerst, keine Kachelliste; mittel (980 bis 1399 px): alle vier, Liste zuerst; schmal (Handy): nur die Liste mit Kacheln */
function modus() {
  var m = window.matchMedia;
  if (!m) return "mittel";
  return m("(min-width:1400px)").matches ? "breit" : m("(min-width:980px)").matches ? "mittel" : "schmal";
}
function ansichtTabs(q, v, erlaubt) {
  return '<nav class="ansicht" aria-label="Ansicht der Loipen">' + erlaubt.map(function (a) {
    var n = Object.assign({}, q); n.v = a; delete n.g;
    return '<a href="#/loipen' + esc(queryStr(n)) + '"' + (a === v ? ' aria-current="page"' : "") + ">" + ANSICHTEN[a] + "</a>";
  }).join("") + "</nav>";
}
function aktiveFilter(q) { return ["offen", "zustand", "technik", "schw", "leicht", "rund", "nacht", "gemerkt", "max", "r", "region", "gebiet", "text", "kosten", "hm"].filter(function (k) { return q[k]; }).length; }
function seiteListe(q) {
  var m = modus(), erlaubt = m === "breit" ? ["tabelle", "gebiete", "heute"] : m === "mittel" ? ["liste", "tabelle", "gebiete", "heute"] : ["liste"];
  var v = erlaubt.indexOf(q.v) >= 0 ? q.v : m === "breit" ? "tabelle" : "liste";
  if (!q.sort) q.sort = v === "tabelle" ? "status,entfernung,stand" : "entfernung";  // U51 AK 1: nah zuerst, nicht Baden-Wuerttemberg
  var o = ortFuer(q), liste = filtere(q);
  var filterKopf = v === "liste" ? filterLeiste(q, "/loipen", false)
    : v === "tabelle" ? spaltenFilter(q) + erweitertFilter(q)
    : '<details class="fkomp"' + (aktiveFilter(q) ? " open" : "") + "><summary>Filter" + (aktiveFilter(q) ? " (" + aktiveFilter(q) + " aktiv)" : "") + "</summary>" + filterLeiste(q, "/loipen", true) + "</details>";
  var h = (S.demo ? '<p class="demo">Vorschau mit Beispielwerten, keine echten Daten.</p>' : "") + "<h1>Loipen" + (q.r ? " im Umkreis von " + esc(q.r) + " km um " + esc(o ? o.name : "") : "") + '</h1><p class="fine">' + (S.teil ? "Loipen in der Nähe, weitere werden geladen …" : liste.length + " von " + S.loipen.length + " Loipen" + (S.restFehler ? " (ein Teil der Gebiete ließ sich nicht laden)" : "") + (S.idx.kennzahlen.ohne_status ? ', dazu <a href="ohne-status/">' + S.idx.kennzahlen.ohne_status + " ohne Status</a>" : "")) + (o ? ", Entfernung von " + esc(o.name) + (S.ortGeraten && !q.ort ? ' <button type="button" class="link" id="ort-aendern">Ort wählen</button>' : "") : "") + "</p>" +
    (erlaubt.length > 1 ? ansichtTabs(q, v, erlaubt) : "") + filterKopf;
  if (v === "liste" && q.sort === "region") {  // in der Reihenfolge der Ueberschriften, damit "Mehr" immer unten anfuegt
    var folge = {}; gruppen().forEach(function (gr) { gr.regionen.forEach(function (r) { folge[r.slug] = Object.keys(folge).length; }); });
    liste = liste.map(function (l, i) { return [l, i]; }).sort(function (a, b) { return folge[a[0].gebiet.region] - folge[b[0].gebiet.region] || a[1] - b[1]; }).map(function (x) { return x[0]; });
  }
  /* 7: Liste und Tabelle zeigen zuerst einen Teil; wie viel offen ist, merkt sich die Adresse (Zurueck fuehrt an dieselbe Stelle) */
  var schritt = v === "tabelle" ? 100 : 50, zeigt = S.mehr[location.hash] || schritt, teil = v === "tabelle" || v === "liste" ? liste.slice(0, zeigt) : liste;
  if (v === "tabelle") h += tabelleHtml(teil, q);
  else if (!liste.length) h += '<p class="leer glass">Keine Loipe passt zu diesen Filtern. Lockere einen Filter oder vergrößere den Umkreis.</p>';
  else if (v === "gebiete") h += gebieteHtml(liste, q);
  else if (v === "heute") h += heuteHtml(liste, zeigt);
  else h += (q.sort || "region") === "region" ? listeGruppiert(teil, liste) : '<div class="lg">' + teil.map(function (l) { return loipeKarte(l, true); }).join("") + "</div>";
  var spalten = v === "heute" ? ["offen", "eingeschraenkt"].map(function (s) { return liste.filter(function (l) { return !l.sonder && l.status === s; }).length; }) : [];
  if (teil.length < liste.length || Math.max.apply(null, spalten.concat(0)) > zeigt) h += '<p class="mehrz"><button type="button" class="btn" id="mehr">Mehr anzeigen</button> <span class="fine">' + (v === "heute" ? "je Spalte die nächsten " + zeigt : teil.length + " von " + liste.length + " Loipen") + "</span></p>";
  view.innerHTML = h; filterBinden(q, "/loipen");
  var oa = document.getElementById("ort-aendern"); if (oa) oa.addEventListener("click", function () { ortDialog(oa); });
  var mehr = document.getElementById("mehr");
  if (mehr) mehr.addEventListener("click", function () {
    S.mehr[location.hash] = zeigt + schritt; seiteListe(q);
    var neu = view.querySelectorAll(v === "tabelle" ? ".ltab tbody th a" : v === "heute" ? ".hsp:first-child .bz .nm" : "a.lp")[v === "heute" ? zeigt : teil.length];
    if (neu) neu.focus({preventScroll: true});
  });
  if (v === "tabelle") tabelleBinden(q);
  if (v === "gebiete") view.querySelectorAll("[data-g]").forEach(function (b) { b.addEventListener("click", function () { var n = Object.assign({}, q); n.g = b.dataset.g; go(n, "/loipen"); }); });
}
function regsOptionen(q) {
  return wahlGruppen().map(function (gr) { return '<optgroup label="' + esc(gr.name) + '">' + gr.regionen.map(function (r) { return '<option value="' + esc(r.slug) + '"' + (q.region === r.slug ? " selected" : "") + ">" + esc(r.name) + "</option>"; }).join("") + "</optgroup>"; }).join("");
}
function weitereFilter(q) {
  function tog(k, v, text) { var an = q[k] === v; return '<button type="button" class="tog" data-k="' + k + '" data-v="' + (an ? "" : v) + '" aria-pressed="' + an + '">' + text + "</button>"; }
  var regs = wahlGruppen().map(function (gr) { return '<optgroup label="' + esc(gr.name) + '">' + gr.regionen.map(function (r) { return '<option value="' + esc(r.slug) + '"' + (q.region === r.slug ? " selected" : "") + ">" + esc(r.name) + "</option>"; }).join("") + "</optgroup>"; }).join("");
  return '<div class="filter wf" role="group" aria-label="Weitere Filter">' + tog("rund", "1", "Rundkurs") +
    '<label class="vh" for="f-reg">Region</label><select id="f-reg"><option value="">Alle Regionen</option>' + regs + "</select>" +
    '<button type="button" class="btn" id="teilen">Teilen</button>' + (aktiveFilter(q) ? '<a class="fine" href="#/loipen?v=tabelle">Filter zurücksetzen</a>' : "") + "</div>" + erweitertFilter(q);
}
function spaltenFilter(q) {
  function feld(label, inhalt) { return '<label class="ff"><span>' + label + "</span>" + inhalt + "</label>"; }
  function sel(k, label, opts, cur) { return '<select data-fk="' + k + '">' + opts.map(function (o) { return '<option value="' + esc(o[0]) + '"' + (String(cur || "") === o[0] ? " selected" : "") + ">" + esc(o[1]) + "</option>"; }).join("") + "</select>"; }
  function zahlF(k, ph) { return '<input type="number" inputmode="decimal" min="0" step="1" data-fk="' + k + '" placeholder="' + ph + '" value="' + esc(q[k] || "") + '">'; }
  var gebiete = S.gebiete.slice().sort(function (a, b) { return a.name.localeCompare(b.name, "de"); }).map(function (g) { return [g.slug, g.name]; });
  var zustand = q.zustand === "offen" ? "befahrbar" : q.zustand || (q.offen === "1" ? "befahrbar" : "");  // alte Links mit zustand=offen
  return '<div class="fbar" role="group" aria-label="Filter">' +
    '<button type="button" class="tog fstern" data-k="gemerkt" data-v="' + (q.gemerkt === "1" ? "" : "1") + '" aria-pressed="' + (q.gemerkt === "1") + '">' + STERN + "<span>Gemerkte</span></button>" +
    feld("Zustand", sel("zustand", "Zustand", [["", "Alle"], ["befahrbar", "Befahrbar"], ["eingeschraenkt", "Eingeschränkt"], ["geschlossen", "Geschlossen"], ["unbekannt", "Fraglich oder keine Meldung"]], zustand)) +
    feld("Loipe", '<input type="search" data-fk="text" placeholder="Name suchen" value="' + esc(q.text || "") + '">') +
    feld("Gebiet", sel("gebiet", "Gebiet", [["", "Alle Gebiete"]].concat(gebiete), q.gebiet)) +
    feld("Entfernung bis", zahlF("r", "km")) + feld("Länge bis", zahlF("max", "km")) +
    feld("Schwierigkeit", sel("schw", "Schwierigkeit", [["", "Alle"], ["leicht", "leicht"], ["mittel", "mittel"], ["schwer", "schwer"]], schwQ(q))) +
    feld("Technik", sel("technik", "Technik", [["", "Alle"], ["klassisch", "klassisch"], ["skating", "Skating"]], q.technik)) +
    feld("Spur", sel("nacht", "Spur", [["", "Alle"], ["1", "Flutlicht"]], q.nacht)) +
    feld("Region", '<select id="f-reg"><option value="">Alle Regionen</option>' + regsOptionen(q) + "</select>") +
    '<button type="button" class="tog fstern" data-k="rund" data-v="' + (q.rund === "1" ? "" : "1") + '" aria-pressed="' + (q.rund === "1") + '"><span>Rundkurs</span></button>' +
    '<button type="button" class="btn" id="teilen">Teilen</button>' + (aktiveFilter(q) ? '<a class="fine" href="#/loipen?v=tabelle">Zurücksetzen</a>' : "") + "</div>";
}

/* ---------- Ansichten Tabelle, Gebiete, Heute fahrbar (U55) ---------- */
var SORT_NAMEN = [["status", "Zustand"], ["entfernung", "Entfernung"], ["stand", "Stand (frisch zuerst)"], ["laenge", "Länge"], ["schwierigkeit", "Schwierigkeit"], ["gebiet", "Gebiet"], ["name", "Name"], ["neuschnee", "Neuschnee 48 h"]];
function sortierFolge(q) {
  var f = (q.sort || "").split(",").filter(Boolean);
  function opt(i) {
    var cur = (f[i] || "").replace(/^-/, ""), um = (f[i] || "").charAt(0) === "-";
    return '<span class="sf"><label class="vh" for="sf' + i + '">' + (i ? "Dann nach" : "Sortieren nach") + '</label><select id="sf' + i + '" data-sf="' + i + '"><option value="">' + (i ? "dann nach …" : "Sortieren nach …") + "</option>" +
      SORT_NAMEN.map(function (n) { return '<option value="' + n[0] + '"' + (cur === n[0] ? " selected" : "") + ">" + n[1] + "</option>"; }).join("") + "</select>" +
      '<button type="button" class="tog" data-sr="' + i + '" aria-pressed="' + um + '" aria-label="Richtung umkehren"' + (cur ? "" : " disabled") + '>' + (um ? "↓" : "↑") + "</button></span>";
  }
  return '<div class="sfolge" role="group" aria-label="Sortierfolge">' + opt(0) + opt(1) + opt(2) + "</div>";
}
function tabelleBinden(q) {
  function schreibe(f) { var n = Object.assign({}, q); n.sort = f.filter(Boolean).join(","); if (!n.sort) delete n.sort; go(n, "/loipen"); }
  var f = (q.sort || "").split(",").filter(Boolean);
  view.querySelectorAll("[data-fk]").forEach(function (e) { e.addEventListener("change", function () {
    var n = Object.assign({}, q), k = e.dataset.fk;
    if (k === "schw") delete n.leicht;
    if (k === "zustand") delete n.offen;
    n[k] = e.value; go(n, "/loipen");
  }); });
  view.querySelectorAll("[data-sf]").forEach(function (e) { e.addEventListener("change", function () {
    var g = [f[0] || "", f[1] || "", f[2] || ""], i = +e.dataset.sf;
    g[i] = e.value ? ((g[i].charAt(0) === "-" ? "-" : "") + e.value) : "";
    schreibe(g.filter(function (x, k) { return x || k > i; }).filter(Boolean));
  }); });
  view.querySelectorAll("[data-sr]").forEach(function (b) { b.addEventListener("click", function () {
    var i = +b.dataset.sr, g = f.slice(); g[i] = g[i].charAt(0) === "-" ? g[i].slice(1) : "-" + g[i]; schreibe(g);
  }); });
  /* Klick auf eine Spaltenueberschrift: ist sie schon das erste Kriterium, kippt die Richtung; sonst wird sie zum ersten, die anderen folgen (bis zu drei) */
  view.querySelectorAll("th[data-s]").forEach(function (th) {
    function tu() {
      var k = th.dataset.s, rest = f.filter(function (x) { return x.replace(/^-/, "") !== k; });
      var erste = f[0] && f[0].replace(/^-/, "") === k ? (f[0].charAt(0) === "-" ? k : "-" + k) : (f.filter(function (x) { return x.replace(/^-/, "") === k; })[0] || k);
      schreibe([erste].concat(rest).slice(0, 3));
    }
    th.addEventListener("click", tu);  /* der Knopf im Kopf loest per Tastatur denselben Klick aus */
  });
}
function tabelleHtml(liste, q, schlank) {
  var leer = liste.length ? "" : '<p class="leer glass">Keine Loipe passt zu diesen Filtern. Lockere einen Filter oder vergrößere den Umkreis.</p>';
  var f = (q.sort || "").split(",").filter(Boolean);
  var sp = [["status", "Zustand"], ["name", "Loipe"], ["gebiet", "Gebiet"], ["entfernung", "Entf.", "r"], ["laenge", "Länge", "r"], ["schwierigkeit", "Schwierigkeit"], [null, "Technik"], [null, "Spur"], ["stand", "Stand"], [null, "Merken"]];
  /* schlank (Gebietsseite): ohne Gebiet und Entfernung, die gelten fuers ganze Gebiet; am Handy nur das Wichtigste */
  if (schlank) sp = sp.filter(function (c) { return c[0] !== "gebiet" && c[0] !== "entfernung"; });
  return leer + '<div class="tabw glass" role="region" aria-label="Tabelle der Loipen" tabindex="0"><table class="ltab' + (schlank ? " gltab" : "") + '"><thead><tr>' + sp.map(function (c) {
    var pos = -1; f.forEach(function (x, i) { if (c[0] && x.replace(/^-/, "") === c[0]) pos = i; });
    var um = pos >= 0 && f[pos].charAt(0) === "-";
    var pf = c[0] ? (pos >= 0 ? " " + (um ? "↓" : "↑") + (f.length > 1 ? '<sup class="rg">' + (pos + 1) + "</sup>" : "") : ' <span class="pf">↕</span>') : "";
    return '<th scope="col" class="' + (c[2] || "") + (schlank && ["Schwierigkeit", "Technik", "Spur", "Stand"].indexOf(c[1]) >= 0 ? " c-opt" : "") + '"' + (c[0] ? ' data-s="' + c[0] + '" aria-sort="' + (pos >= 0 ? (um ? "descending" : "ascending") : "none") + '"' : "") + ">" + (c[0] ? '<button type="button" class="ths">' + c[1] + pf + "</button>" : c[1]) + "</th>";
  }).join("") + "</tr></thead><tbody>" + liste.map(function (l) {
    var spur = l.nachtloipe ? "Flutlicht" : l.gespurt_km != null ? zahl(l.gespurt_km) + " km gespurt" : "–";
    var co = schlank ? ' class="c-opt"' : "";
    return "<tr><td>" + chip(l.status, l) + (schlank && !l.ohne_meldung ? '<small class="mt nurschmal m-' + meldung(l).art + '">' + esc(meldung(l).kurz) + "</small>" : "") + '</td><th scope="row" class="nm"><a ' + lk(l) + ">" + esc(l.name) + "</a>" + sonderBadge(l) + plausiBadge(l) + "</th>" +
      (schlank ? "" : '<td class="geb">' + esc(l.gebiet.name) + '</td><td class="r">' + (l.entf != null ? zahl(l.entf, 0) + " km" : "–") + "</td>") +
      '<td class="r">' + (l.laenge_km != null ? zahl(l.laenge_km) + " km" : "–") + "</td><td" + co + ">" +
      (l.schwierigkeit !== "unbekannt" ? esc(l.schwierigkeit) : "–") + "</td><td class=\"tec" + (schlank ? " c-opt" : "") + "\">" + (l.technik === "beides" ? "klassisch + Skating" : l.technik !== "unbekannt" ? {klassisch: "klassisch", skating: "Skating"}[l.technik] || esc(l.technik) : "–") + "</td><td" + co + ">" + spur + "</td><td" + co + '><span class="mt m-' + meldung(l).art + '" title="' + esc(meldungSatz(l)) + '">' + esc(schlank ? meldungSatz(l) : meldung(l).kurz) + "</span>" + "</td><td>" + merkStern(l) + "</td></tr>";
  }).join("") + "</tbody></table></div>";
}
/* kleiner Stern fuer Tabellen und Zeilen: nutzt dieselbe Merkliste wie "Meine Loipen" */
function merkStern(l) {
  var an = gemerkt(l.id);
  return '<button type="button" class="stern' + (an ? " an" : "") + '" data-merken="' + esc(l.id) + '" aria-pressed="' + an + '" aria-label="' + (an ? "Nicht mehr merken: " : "Merken: ") + esc(l.name) + '">' + STERN + "</button>";
}
function zeileHtml(l) {
  var teile = [km(l.laenge_km), l.schwierigkeit !== "unbekannt" ? l.schwierigkeit : null, l.technik === "beides" ? "klassisch und Skating" : (l.technik !== "unbekannt" ? l.technik : null), l.nachtloipe ? "Flutlicht" : null, l.gespurt_km != null ? zahl(l.gespurt_km) + " km gespurt" : null, beleg(l)];
  return '<div class="bz"><span class="bar ' + l.status + '"></span><div class="bz-t"><a class="nm" ' + lk(l) + ">" + esc(l.name) + "</a>" + sonderBadge(l) + plausiBadge(l) + '<span class="fine">' + esc(teile.filter(Boolean).join(" · ")) + "</span></div>" +
    (l.entf != null ? '<span class="fine ent">' + zahl(l.entf, 0) + " km</span>" : "<span></span>") + schild(l) + merkStern(l) + "</div>";
}
function gebieteHtml(liste, q) {
  var je = {}, folge = [];
  liste.forEach(function (l) { var g = l.gebiet.slug; if (!je[g]) { je[g] = {g: l.gebiet, l: [], min: null}; folge.push(g); } je[g].l.push(l); if (l.entf != null && (je[g].min == null || l.entf < je[g].min)) je[g].min = l.entf; });
  folge.sort(function (a, b) { return (je[a].min == null) - (je[b].min == null) || je[a].min - je[b].min || je[a].g.name.localeCompare(je[b].g.name, "de"); });
  var cur = je[q.g] ? q.g : folge[0], gi = je[cur];
  var nav = folge.map(function (k) { var e = je[k], off = e.l.filter(befahrbar).length;
    return '<button type="button" data-g="' + esc(k) + '"' + (k === cur ? ' aria-current="true"' : "") + "><span>" + esc(e.g.name) + '</span><span class="z">' + off + "/" + e.l.length + "</span></button>"; }).join("");
  return '<div class="gseite"><div class="gnav glass" role="group" aria-label="Gebiete"><h2 class="vh">Gebiete</h2>' + nav + '</div><div class="ginhalt"><div class="gkopf"><h2><a ' + gk(gi.g) + ">" + esc(gi.g.name) + "</a></h2><span class=\"fine\">" +
    (gi.min != null ? zahl(gi.min, 0) + " km entfernt · " : "") + gi.l.length + " Loipen</span></div><div class=\"glass bzl\">" + gi.l.map(zeileHtml).join("") + "</div></div></div>";
}
/* 22: nur was heute geht; Geschlossenes und Loipen ohne Meldung stehen in der Tabelle */
function heuteHtml(liste, zeigt) {
  var nah = liste.filter(offenGemeldet).sort(SORT.entfernung), sonder = nah.filter(function (l) { return l.sonder; }).length;
  function von(s) { return nah.filter(function (l) { return !l.sonder && l.status === s; }); }
  function spalte(titel, arr) {
    return '<section class="hsp"><h2><span>' + titel + "</span><span>" + arr.length + '</span></h2><div class="glass bzl">' + (arr.length ? arr.slice(0, zeigt).map(zeileHtml).join("") : '<p class="fine leer-sp">Keine.</p>') + "</div></section>";
  }
  return '<div class="hspalten">' + spalte("Heute fahrbar", von("offen")) + spalte("Eingeschränkt", von("eingeschraenkt")) + "</div>" +
    '<p class="fine">Geschlossene Loipen und Loipen ohne Meldung stehen in der Tabelle' + (sonder ? ", ebenso " + sonder + " offene Sonderloipe" + (sonder > 1 ? "n" : "") : "") + ".</p>";
}
/* D16 AK 2: Liste nach Land/Bundesland und Region, innerhalb der Region nach Status */
function listeGruppiert(liste, alle) {
  var je = {}, ganz = {};
  alle.forEach(function (l) { ganz[l.gebiet.region] = (ganz[l.gebiet.region] || 0) + 1; });
  liste.forEach(function (l) { (je[l.gebiet.region] = je[l.gebiet.region] || []).push(l); });
  return gruppen().map(function (gr) {
    var teile = gr.regionen.filter(function (r) { return je[r.slug]; }).map(function (r) {
      var z = kmZahlen(S.loipen.filter(function (l) { return l.gebiet.region === r.slug; }));
      return '<section class="rg" data-region="' + esc(r.slug) + '"><h3 class="reg">' + esc(r.name) + ' <span class="fine">' + ganz[r.slug] + " Loipen</span></h3>" +
        '<p class="fine rahmen">Region gesamt: ' + esc(kmKurz(z)) + "</p><div class=\"lg\">" + je[r.slug].map(function (l) { return loipeKarte(l, true); }).join("") + "</div></section>";
    });
    return teile.length ? '<h2 class="sec land">' + esc(gr.name) + "</h2>" + teile.join("") : "";
  }).join("");
}

/* Rahmendaten des Gebiets: Loipen und km gesamt, davon offen; was die Quellen nicht nennen, steht als unbekannt da */
function rahmenHtml(z, g, ohneStatus) {
  if (ohneStatus) return '<div class="kv" id="rahmen"><div class="glass"><small>Loipen</small><b>' + z.n + '</b></div><div class="glass"><small>Länge</small><b>' + (z.mitLaenge ? zahl(z.km) + " km" : "unbekannt") + "</b></div>" + gebuehrKachel(g) + "</div>";
  return '<div class="kv" id="rahmen"><div class="glass"><small>Loipen offen</small><b>' + z.offen + " von " + z.n + "</b></div>" +
    '<div class="glass"><small>km offen</small><b>' + (z.mitLaenge ? zahl(z.kmOffen) + " von " + zahl(z.km) + " km" : "unbekannt") + "</b>" + (z.offenOhneLaenge ? '<span class="fine">+ ' + z.offenOhneLaenge + " offene ohne Längenangabe</span>" : "") + "</div>" +
    '<div class="glass"><small>Gespurt laut Quelle</small><b>' + (z.mitGespurt ? zahl(z.gespurt) + " km" : z.offen ? "keine Angabe" : "0 km") + "</b></div>" +
    '<div class="glass"><small>Länge bekannt</small><b>' + z.mitLaenge + " von " + z.n + " Loipen</b></div>" + (g ? gebuehrKachel(g) : "") + "</div>" +
    (z.netz ? '<p class="fine" id="nurgezaehlt">' + z.netz + " Loipe" + (z.netz > 1 ? "n" : "") + " kennt die Quelle nur als Zahl im Bericht („x von y Loipen offen“), ohne Namen und Länge.</p>" : "") +
    (z.sonder ? '<p class="fine">Dazu ' + z.sonder + " offene Sonderloipe" + (z.sonder > 1 ? "n" : "") + " (Snowfarming, Opening, Gletscher oder nur für Gruppen), nicht mitgezählt.</p>" : "");
}
function anreiseGebiet(g) {
  var alle = g.loipen.concat(g.ohne);
  var a = "", hs = g.haltestellen || [], vl = g.verleih || [], pl = g.parkplaetze || [];
  a += pl.length ? pl.map(function (p) { return zeile("park", p.name, "Gebühr: " + (p.gebuehr_text || (p.gebuehr_eur_tag != null ? zahl(p.gebuehr_eur_tag, 2) + " € pro Tag" : "unbekannt")) + (p.geschaetzt ? " · Lage ungefähr (Loipenstart)" : ""), knopf(navLink(p.lat, p.lon), "Navigation", "nav")); }).join("") :
    (alle.some(function (l) { return l.parken && l.parken.length; }) ? zeile("park", "Parkplätze", "bei den einzelnen Loipen") : (g.parken_gebiet ? "" : zeile("park", "Parkplätze", "noch nicht erfasst")));
  a += parkenGebietHtml(g);
  if (g.grenzinfo) a += zeile("vig", "Vignette", g.grenzinfo, "", ' id="vignette"');
  var einzeln = !pl.length && alle.some(function (l) { return l.parken && l.parken.length; });
  var k = einzeln ? "Parkplätze: bei den einzelnen Loipen" : pl.length ? parkName(pl[0]) : g.parken_gebiet && g.parken_gebiet.text ? "Parken: " + g.parken_gebiet.text : "Parkplatz: noch nicht erfasst";
  return anreiseBereich({auto: a, autoAnz: pl.length || (g.parken_gebiet && g.parken_gebiet.text ? 1 : 0), oev: hs.length ? hs.map(haltestelleHtml).join("") : zeile("bus", "Haltestelle", "keine bekannt"), oevAnz: hs.length,
    ausr: vl.length ? vl.map(verleihHtml).join("") : zeile("ski", "Skiverleih", "keiner bekannt"), ausrAnz: vl.length, kurzAuto: k, kurzOev: kurzOev(hs)});
}
function hundeBlock(g) { var h = hundeBeleuchtungHtml(g); return h ? '<ul class="plain" id="gebietsinfo">' + h + "</ul>" : ""; }
/* Loipen im Gebiet als Tabelle mit Filter-Knopf (Stefan 20.12.2026): dieselben Filter wie in der Tabellenansicht, erst nach Klick sichtbar; Zustand bleibt auf der Seite */
/* Die Loipen stehen vor Schnee und Anreise (Stefan 27.12.2026). Damit das bei grossen Gebieten nicht nach unten rutscht, stehen
   dort zuerst nur die ersten (befahrbare oben); wer alle geoeffnet hat, findet sie nach dem Zurueckgehen wieder so vor. */
function glTeil(g, liste, max) { return S.glAlle === g.slug || liste.length <= max + 2 ? liste : liste.slice(0, max); }
function glMehr(teil, liste) { return teil.length < liste.length ? '<p class="mehrz"><button type="button" class="btn" id="gl-alle">Alle ' + liste.length + " Loipen zeigen</button></p>" : ""; }
function glMehrBinden(g, box, ab, neu) {
  var b = document.getElementById("gl-alle");
  if (b) b.addEventListener("click", function () { S.glAlle = g.slug; neu(); var a = box.querySelectorAll('a[data-h^="#/loipe/"]')[ab]; if (a) a.focus({preventScroll: true}); });
}
function gebietLoipenInit(g) {
  S.gl = {gebiet: g.slug, sort: "status,name"}; S.glOffen = false;
  /* Handy und schmale Fenster: wie bisher die Kacheln (Stefan 20.12.2026); die Tabelle mit Filter-Knopf gibt es ab 980 px */
  if (modus() === "schmal") {
    var box = document.getElementById("gloipen");
    if (!box) return;
    g.loipen.forEach(function (l) { l.entf = dist(S.ort, l.lat != null ? l : g); });
    var liste = filtere(S.gl), teil = glTeil(g, liste, 8);
    box.innerHTML = '<div class="lg">' + teil.map(function (l) { return loipeKarte(l, false); }).join("") + "</div>" + glMehr(teil, liste);
    glMehrBinden(g, box, teil.length, function () { gebietLoipenInit(g); });
    return;
  }
  gebietLoipenZeichne(g);
}
function gebietLoipenZeichne(g) {
  var box = document.getElementById("gloipen");
  if (!box) return;
  var q = S.gl, liste = filtere(q), teil = glTeil(g, liste, 15);
  var n = ["zustand", "technik", "schw", "nacht", "rund", "gemerkt", "max", "kosten", "hm", "text"].filter(function (k) { return q[k]; }).length;
  function sel(k, opts, cur) { return '<select data-gk="' + k + '">' + opts.map(function (o) { return '<option value="' + esc(o[0]) + '"' + (String(cur || "") === o[0] ? " selected" : "") + ">" + esc(o[1]) + "</option>"; }).join("") + "</select>"; }
  function feld(label, inh) { return '<label class="ff"><span>' + label + "</span>" + inh + "</label>"; }
  function zf(k, ph, step) { return '<input type="number" inputmode="decimal" min="0" step="' + step + '" data-gk="' + k + '" placeholder="' + ph + '" value="' + esc(q[k] || "") + '">'; }
  function tog(k, text, stern) { return '<button type="button" class="tog fstern" data-gt="' + k + '" aria-pressed="' + (q[k] === "1") + '">' + (stern ? STERN : "") + "<span>" + text + "</span></button>"; }
  var bar = !S.glOffen ? "" : '<div class="fbar" role="group" aria-label="Filter">' +
    feld("Zustand", sel("zustand", [["", "Alle"], ["befahrbar", "Befahrbar"], ["eingeschraenkt", "Eingeschränkt"], ["geschlossen", "Geschlossen"], ["unbekannt", "Fraglich oder keine Meldung"]], q.zustand)) +
    feld("Loipe", '<input type="search" data-gk="text" placeholder="Name suchen" value="' + esc(q.text || "") + '">') +
    feld("Länge bis", zf("max", "km", "1")) +
    feld("Schwierigkeit", sel("schw", [["", "Alle"], ["leicht", "leicht"], ["mittel", "mittel"], ["schwer", "schwer"]], q.schw)) +
    feld("Technik", sel("technik", [["", "Alle"], ["klassisch", "klassisch"], ["skating", "Skating"]], q.technik)) +
    feld("Spur", sel("nacht", [["", "Alle"], ["1", "Flutlicht"]], q.nacht)) +
    feld("Preis bis", zf("kosten", "€ pro Tag", "0.5")) + feld("Höhenmeter bis", zf("hm", "m", "10")) +
    tog("rund", "Rundkurs", false) + tog("gemerkt", "Nur gemerkte", true) + "</div>";
  box.innerHTML = '<div class="glkopf"><button type="button" class="btn" id="gl-filter" aria-expanded="' + !!S.glOffen + '" aria-controls="gloipen-filter">Filter' + (n ? " (" + n + " aktiv)" : "") + "</button>" +
    '<span class="fine">' + liste.length + " von " + g.loipen.length + " Loipen</span>" + (n ? '<button type="button" class="fine linkb" id="gl-weg">Zurücksetzen</button>' : "") + "</div>" +
    (bar ? '<div id="gloipen-filter">' + bar + "</div>" : "") +
    (liste.length ? "" : '<p class="leer glass">Keine Loipe passt zu diesen Filtern.</p>') + (liste.length || n ? tabelleHtml(teil, q, true) : "") + glMehr(teil, liste);
  glMehrBinden(g, box, teil.length, function () { gebietLoipenZeichne(g); });
  document.getElementById("gl-filter").addEventListener("click", function () { S.glOffen = !S.glOffen; gebietLoipenZeichne(g); });
  var weg = document.getElementById("gl-weg");
  if (weg) weg.addEventListener("click", function () { S.gl = {gebiet: g.slug, sort: q.sort}; gebietLoipenZeichne(g); });
  box.querySelectorAll("[data-gk]").forEach(function (e) { e.addEventListener("change", function () { if (e.value) S.gl[e.dataset.gk] = e.value; else delete S.gl[e.dataset.gk]; gebietLoipenZeichne(g); }); });
  box.querySelectorAll("[data-gt]").forEach(function (b) { b.addEventListener("click", function () { if (S.gl[b.dataset.gt] === "1") delete S.gl[b.dataset.gt]; else S.gl[b.dataset.gt] = "1"; gebietLoipenZeichne(g); }); });
  box.querySelectorAll("th[data-s]").forEach(function (th) {
    function tu() {
      var f = (q.sort || "").split(",").filter(Boolean), k = th.dataset.s;
      var erste = f[0] && f[0].replace(/^-/, "") === k ? (f[0].charAt(0) === "-" ? k : "-" + k) : k;
      S.gl.sort = [erste].concat(f.filter(function (x) { return x.replace(/^-/, "") !== k; })).slice(0, 3).join(","); gebietLoipenZeichne(g);
    }
    th.addEventListener("click", tu);  /* der Knopf im Kopf loest per Tastatur denselben Klick aus */
  });
}
function seiteGebiet(slug) {
  var g = alleGebiete().filter(function (x) { return x.slug === slug; })[0];
  if (!g) { view.innerHTML = '<p class="leer glass">Dieses Gebiet gibt es nicht. <a href="#/loipen">Zur Liste</a></p>'; return; }
  var alle = g.loipen.concat(g.ohne), nurOhne = !g.loipen.length;  // P103: Gebiet ganz ohne Status
  var z = kmZahlen(alle), gesamt = z.km, ohneLaenge = z.n - z.mitLaenge;
  var andere = Object.keys(g.namen || {}).map(function (k) { return g.namen[k]; }).filter(function (n) { return n && n !== g.name; });
  var h = "<h1>" + esc(g.name) + neuschneeBadge(g) + "</h1>" + (andere.length ? '<p class="fine">auch: ' + esc(andere.join(", ")) + "</p>" : "") +
    '<p class="fine">' + esc([g.region_name, gruppeName(g)].filter(Boolean).join(" · ")) + " · " + alle.length + (alle.length === 1 ? " Loipe" : " Loipen") + (gesamt > 0 ? ", zusammen " + zahl(gesamt) + " km" + (ohneLaenge ? " (Länge von " + ohneLaenge + " Loipe" + (ohneLaenge > 1 ? "n" : "") + " unbekannt)" : "") : ", Länge noch unbekannt") + " · <a href=\"" + esc(safeUrl(g.tourist_url)) + '" rel="noopener">' + (/^https:\/\/www\.openstreetmap\.org\//.test(g.tourist_url || "") ? "Karte bei OpenStreetMap" : "Touristeninformation") + "</a></p>" +
    (g.nur_test ? '<p class="hinweis glass" id="nur-test"><b>Nur in der Testversion, nicht öffentlich.</b> ' + esc(g.nur_test) + "</p>" : "") +
    rahmenHtml(kmZahlen(nurOhne ? g.ohne : g.loipen), g, nurOhne) + lmPlatz("g:" + g.slug) +
    (/^osm-/.test(g.slug) ? '<p class="fine" id="osm-herkunft">Das Loipennetz stammt aus OpenStreetMap, nicht vom Betreiber.</p>' : "") +
    (nurOhne ? '<p class="hinweis glass" id="ohne-status">Die Quelle für dieses Gebiet meldet keinen Loipenzustand, nur Lage und Länge. Den aktuellen Zustand kennt die Touristeninformation vor Ort. <a href="ohne-status/">Alle Loipen ohne Status</a></p>' : '<h2 class="sec">Loipen</h2><div id="gloipen"></div>') +
    '<h2 class="sec">Schnee</h2>' + schneeHtml(g) + '<p class="fine"><a href="#/statistik?gebiet=' + esc(g.slug) + '">Saisonstatistik für ' + esc(g.name) + "</a></p>" + '<h2 class="sec">Vorhersage</h2>' + vorhersageHtml(g) +
    anreiseGebiet(g) + hundeBlock(g) + standHand(g) + webcamsHtml(g) +
    (g.ohne.length ? '<h2 class="sec">Loipen ohne Status</h2><div class="lg" id="gohne">' + g.ohne.map(function (l) { return loipeKarte(l, false); }).join("") + "</div>" : "") +
    (!nurOhne && (S.idx.abo || S.idx.push) ? '<h2 class="sec">Auf dem Laufenden bleiben</h2>' + aboFormular("g:" + g.slug, "eine Loipe im Gebiet " + g.name) + pushBlock([], g) : "");
  view.innerHTML = h;
  if (!nurOhne) gebietLoipenInit(g);
  lmLaden();
}

/* ---------- Leaflet-Karten (Grundkarte OpenStreetMap) ---------- */
var KARTEN = [];
function kartenAbbauen() { KARTEN.forEach(function (m) { try { m.remove(); } catch (e) {} }); KARTEN = []; window.__map = null; KARTE_STANDORT = null; }
/* U56: Der gesetzte Standort (Geraet oder gewaehlter Ort) als Punkt auf der Karte; ohne Standort keiner. Kein Rot, keine Statusfarbe. */
var KARTE_STANDORT = null;
function standortGesetzt(q) {
  var o = q && q.ort ? ortAusName(q.ort) : (S.ort && S.ort.art ? S.ort : null);
  return o && o.lat != null && o.lon != null ? o : null;
}
function grundkarte(el, opts) {
  var m = L.map(el, Object.assign({zoomControl: true, attributionControl: true, scrollWheelZoom: true, maxZoom: 18}, opts || {}));
  KARTEN.push(m); window.__map = m;
  var k = S.idx.kacheln || {url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png", attribution: "© OpenStreetMap-Mitwirkende"};
  L.tileLayer(k.url, {maxZoom: 18, attribution: k.attribution}).addTo(m);
  return m;
}
/* Leaflet macht das aeussere Element schon zum Knopf (role, tabindex); innen steht deshalb nur noch der Name dazu */
function punktIcon(status, titel) {
  /* U50 AK 3: Tippflaeche 44 px (mit Handschuhen), sichtbar 28 px */
  return L.divIcon({className: "mkw", iconSize: [44, 44], iconAnchor: [22, 22],
    html: '<span class="mk" data-s="' + status + '" style="background:' + FARBE[status] + '">' + zeichenSvg(status, 16) + '</span><span class="vh">' + esc(titel) + "</span>"});
}
/* U61: kleiner Punkt fuer Loipen ohne Strecke, wenn die Punkte ausgeblendet sind (Tippflaeche bleibt 44 px) */
function punktIconKlein(status, titel) {
  return L.divIcon({className: "mkw", iconSize: [44, 44], iconAnchor: [22, 22],
    html: '<span class="mk klein" data-s="' + status + '" style="background:' + FARBE[status] + '"></span><span class="vh">' + esc(titel) + "</span>"});
}
/* 25: Buendel als Ring mit den Anteilen der Zustaende; die Mitte ist neutral, damit eine offene von 40 Loipen nicht alles gruen faerbt */
function buendelIcon(stati) {
  var n = stati.length, z = {}, ab = 0, teile = [];
  stati.forEach(function (s) { z[s] = (z[s] || 0) + 1; });
  ["offen", "eingeschraenkt", "geschlossen", "unbekannt"].forEach(function (s) {
    if (!z[s]) return;
    /* jeder vorhandene Zustand bleibt sichtbar: mindestens 8 % der Torte */
    teile.push({s: s, a: Math.max(z[s] / n, .08)});
  });
  var summe = teile.reduce(function (a, t) { return a + t.a; }, 0);
  var torte = teile.map(function (t) { var von = ab; ab += t.a / summe * 100; return (t.s === "unbekannt" ? "#cbd6de" : FARBE[t.s]) + " " + von.toFixed(1) + "% " + ab.toFixed(1) + "%"; }).join(",");
  var auf = (z.offen || 0) + (z.eingeschraenkt || 0);
  /* volle Torte wie bei Skitourenguru (Stefan 23.12.); Buendel ohne befahrbare Loipe sind kleiner, damit die offenen herausstechen */
  return L.divIcon({className: "mkw", iconSize: [44, 44], iconAnchor: [22, 22],
    html: '<span class="mkc' + (auf ? "" : " zu") + '" data-s="' + besterStatus(stati) + '" style="background:conic-gradient(' + torte + ')"><b>' + n + '</b></span><span class="vh">Loipen, davon ' + (z.offen || 0) + " offen" + (z.eingeschraenkt ? " und " + z.eingeschraenkt + " eingeschränkt" : "") + (auf ? "" : ", keine befahrbar") + ", hineinzoomen</span>"});
}
function miniKarte(l) {
  var reg = l.gebiet.region, pts = ((S.strecken[reg] || {})[String(l.id)] || []);
  if (!pts.length && l.lat == null) return '<p class="fine glass" style="padding:12px 14px">Für diese Loipe ist noch keine Position bekannt.</p>';
  /* U36 AK 2: ohne Streckenverlauf steht der Grund dabei */
  var grund = pts.length ? streckeHerkunft(l) : '<p class="fine" id="ohne-strecke">Nur Startpunkt, kein Streckenverlauf' + (l.strecke_hinweis ? ": " + esc(l.strecke_hinweis) : ".") + "</p>";
  return '<div id="minimap" class="minimap" role="region" aria-label="Karte der Loipe"></div>' + grund;
}
function mithilfeLoipe(l) {
  var tok = ""; try { tok = localStorage.getItem("mithilfe_token") || ""; } catch (e) {}
  if (!S.idx.mithilfe || !tok) return;  /* nur wer unter mithilfe/ angemeldet ist, sieht das Fenster (Stefan 11.12.) */
  var box = document.createElement("div"); box.id = "mithilfe-loipe";
  view.appendChild(box);
  var fertig = function () { if (window.MithilfeLoipe) window.MithilfeLoipe(box, l); };
  if (window.MithilfeLoipe) { fertig(); return; }
  var sc = document.createElement("script"); sc.src = "mithilfe/loipe.js"; sc.onload = fertig; document.head.appendChild(sc);
}
function miniKarteZeichnen(l) {
  var el = document.getElementById("minimap"); if (!el) return;
  var reg = l.gebiet.region, pts = ((S.strecken[reg] || {})[String(l.id)] || []);
  var m = grundkarte(el, {scrollWheelZoom: false}), gruppe = [];
  if (pts.length > 1) gruppe.push(L.polyline(pts, {color: LINIE[l.status], weight: 6, opacity: .95}).addTo(m));
  var start = pts.length ? (Array.isArray(pts[0][0]) ? pts[0][0] : pts[0]) : [l.lat, l.lon];
  gruppe.push(L.marker(start, {icon: punktIcon(l.status, l.name + ", Start")}).addTo(m));
  (l.parken || []).forEach(function (p) {
    gruppe.push(L.marker([p.lat, p.lon], {icon: L.divIcon({className: "", iconSize: [24, 24], iconAnchor: [12, 12], html: '<span class="pk" title="' + esc(p.name) + '">P</span>'})}).addTo(m).bindTooltip(p.name));
  });
  var gr = L.featureGroup(gruppe), b = gr.getBounds();
  function passend() {
    if (KARTEN.indexOf(m) < 0) return;
    m.invalidateSize(); m.fitBounds(b, {maxZoom: 15, padding: [30, 30]});
  }
  setTimeout(passend, 0);
}
/* P40 AK 3: Herkunft eines Streckenverlaufs, der nicht von der Quelle der Loipe stammt */
function streckeHerkunft(l) {
  if (l.strecke_von === "OpenStreetMap") return '<p class="fine" id="strecke-osm">Streckenverlauf aus <a href="' + esc(safeUrl(l.strecke_osm && l.strecke_osm.url)) + '" rel="noopener">OpenStreetMap</a>' + (l.strecke_osm && l.strecke_osm.name ? " („" + esc(l.strecke_osm.name) + "“)" : "") + ', zugeordnet über Name und Lage, nicht von ' + esc(l.quelle.name) + ' bestätigt. © <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap-Mitwirkende</a>, ODbL.</p>';
  if (l.strecke_von) return '<p class="fine" id="strecke-von">Streckenverlauf laut ' + esc(l.strecke_von) + ".</p>";
  return "";
}
/* U49: Zusatzangaben einer Loipe (D21): Hoehe, Dauer, Merkmale als Text-Etiketten, Einstiege, Herkunft */
var MERKMAL = {einkehr: "Einkehr", familientauglich: "familientauglich", hoehenloipe: "Höhenloipe", bergbahn: "mit Bergbahn erreichbar",
  schneesicher: "schneesicher", hundeloipe: "Hunde erlaubt", kunstschnee: "Kunstschnee", nachtloipe: "Nachtloipe", kostenlos: "kostenlos"};
/* D28: Herkunft einer Angabe, die nicht aus der Loipenquelle stammt (Hand, OSM, berechnet) */
function keineAngabe(l, feld) {
  var k = l.keine_angabe && l.keine_angabe[feld];
  return k ? '<span class="fine">Quelle nennt keine Angabe, geprüft am ' + esc(datum(k.geprueft_am)) + "</span>" : "";
}
function kernVon(l, feld) {
  var v = l.kern_von && l.kern_von[feld];
  if (!v && l.keine_angabe && l.keine_angabe[feld]) return keineAngabe(l, feld);
  return v && (v.hinweis || HERKUNFT[v.herkunft]) ? '<span class="fine">' + esc(v.hinweis || HERKUNFT[v.herkunft]) + "</span>" : "";
}
var HERKUNFT = {quelle: "laut Quelle", hand: "von Hand recherchiert", osm: "laut OpenStreetMap", berechnet: "aus dem Höhenmodell berechnet", besucher: "Angabe eines Besuchers"};
function dauerText(min) { return min >= 60 ? Math.floor(min / 60) + " h " + (min % 60 ? (min % 60) + " min" : "") : min + " min"; }
function herkunftText(d, felder) {
  var gesehen = {}, teile = [];
  felder.forEach(function (f) {
    var h = (d.herkunft || {})[f];
    if (!h) return;
    var k = (HERKUNFT[h.herkunft] || h.herkunft) + (h.geprueft_am ? ", Stand " + datum(h.geprueft_am) : "");
    if (!gesehen[k]) { gesehen[k] = 1; teile.push(h.url ? '<a href="' + esc(safeUrl(h.url)) + '" rel="noopener">' + esc(k) + "</a>" : esc(k)); }
  });
  return teile.length ? '<p class="fine" id="details-herkunft">Angaben ' + teile.join("; ") + ".</p>" : "";
}
function detailsHtml(l) {
  var d = l.details || {}, kv = [];
  if (d.hoehenmeter != null) kv.push(["Höhenmeter", zahl(d.hoehenmeter, 0) + " m"]);
  if (d.hoechster_punkt_m != null) kv.push(["Höchster Punkt", zahl(d.hoechster_punkt_m, 0) + " m"]);
  if (d.tiefster_punkt_m != null) kv.push(["Tiefster Punkt", zahl(d.tiefster_punkt_m, 0) + " m"]);
  if (d.dauer_min) kv.push(["Dauer", dauerText(d.dauer_min)]);
  if (d.kondition) kv.push(["Kondition", d.kondition + " von 6"]);
  if (d.technik_note) kv.push(["Technik", d.technik_note + " von 6"]);
  var m = d.merkmale || [];
  if (!kv.length && !m.length && !(d.einstiege || []).length && !d.loipengebiet) return "";
  var h = '<h2 class="sec">Strecke und Merkmale</h2>';
  if (kv.length) h += '<div class="kv" id="details">' + kv.map(function (x) { return '<div class="glass"><small>' + esc(x[0]) + "</small><b>" + esc(x[1]) + "</b></div>"; }).join("") + "</div>";
  if (m.length || d.hund_erlaubt === false) h += '<p class="merkmale" id="merkmale">' + m.map(function (x) { return '<span class="tag">' + esc(MERKMAL[x] || x) + "</span>"; }).join("") +
    (d.hund_erlaubt === false ? '<span class="tag tag-nein">keine Hunde</span>' : "") + "</p>";
  if (d.loipengebiet) h += '<p class="fine">Loipengebiet: ' + esc(d.loipengebiet) + "</p>";
  if ((d.einstiege || []).length) h += '<ul class="plain" id="einstiege">' + d.einstiege.map(function (e) {
    return '<li class="glass"><span><b>Weiterer Einstieg</b><br><span class="fine">' + esc([e.ort, e.detail].filter(Boolean).join(", ")) + "</span></span>" + (e.lat != null ? '<a class="btn" href="' + esc(navLink(e.lat, e.lon)) + '" rel="noopener">Navigation</a>' : "") + "</li>"; }).join("") + "</ul>";
  return h + herkunftText(d, ["hoehenmeter", "hoechster_punkt_m", "tiefster_punkt_m", "dauer_min", "kondition", "technik_note", "merkmale"]);
}
/* Anreise-Bereich (Konzept A Desktop / D Handy, Stefan 20.12.2026): Auto und Bus/Bahn getrennt, Ausruestung eigener Block */
var IK = {
  auto: '<path d="M5 16l1.6-5.2A2 2 0 0 1 8.5 9.4h7a2 2 0 0 1 1.9 1.4L19 16"/><rect x="3" y="16" width="18" height="4" rx="1.5"/><circle cx="7.5" cy="18" r=".6"/><circle cx="16.5" cy="18" r=".6"/>',
  bus: '<rect x="4" y="4" width="16" height="13" rx="2.5"/><path d="M4 11h16M7 20v-3M17 20v-3"/><circle cx="8" cy="14" r=".6"/><circle cx="16" cy="14" r=".6"/>',
  park: '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M10 16V8h3a2.5 2.5 0 0 1 0 5h-3"/>',
  ski: '<path d="M4 19l15-6M5 15l15-6"/><circle cx="16.5" cy="5" r="1.4"/>',
  schule: '<path d="M3 9l9-4 9 4-9 4-9-4z"/><path d="M7 11.5V16c3 2 7 2 10 0v-4.5"/>',
  nav: '<path d="M12 3l7 17-7-4-7 4z"/>',
  fahrplan: '<rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M9 8h6M9 12h6M9 16h3"/>',
  web: '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c3 3.4 3 13.6 0 17M12 3.5c-3 3.4-3 13.6 0 17"/>',
  vig: '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M8 9h8M8 12h8M8 15h4"/>'
};
function ik(n) { return '<svg class="ik" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + IK[n] + "</svg>"; }
function knopf(href, text, icon) { return '<a class="btn" href="' + esc(href) + '" rel="noopener">' + ik(icon) + text + "</a>"; }
function zeile(icon, titel, sub, knoepfe, attr, mehr) {
  return "<li class=\"glass zeile\"" + (attr || "") + '><span class="chip">' + ik(icon) + '</span><span class="t"><b>' + esc(titel) + "</b>" + (sub ? '<span class="fine">' + esc(sub) + "</span>" : "") + (mehr || "") + "</span>" +
    (knoepfe ? '<span class="bt">' + knoepfe + "</span>" : "") + "</li>";
}
/* U49, D24: Haltestellen mit Fussweg, Skiverleih mit Fahrzeit, Webcams nur als Link */
function haltestelleHtml(s) {
  return zeile("bus", s.name, "Haltestelle (" + (s.art || "ÖPNV") + ")" + (s.fuss_min != null ? " · " + s.fuss_min + " min zu Fuß zur Loipe" : "") + (s.herkunft === "osm" ? " · laut OpenStreetMap" : ""),
    knopf(oevLink(s.lat, s.lon), "Fahrplan", "fahrplan"));
}
function verleihHtml(v) {
  var teile = [];
  if (v.fuss_min != null) teile.push(v.fuss_min + " min zu Fuß");
  if (v.auto_min != null) teile.push(v.auto_min + " min mit dem Auto");
  if (v.verleih_bestaetigt === false) teile.push("Skigeschäft, Verleih nicht bestätigt");
  if (v.herkunft === "osm") teile.push("laut OpenStreetMap");
  /* Website und Navigation, wenn beides bekannt ist (Stefan 20.12.2026) */
  return zeile(/schule/i.test(v.name) ? "schule" : "ski", v.name, "Skiverleih" + (teile.length ? " · " + teile.join(" · ") : ""),
    (v.url ? knopf(safeUrl(v.url), /openstreetmap\.org\//.test(v.url) ? "OpenStreetMap" : "Website", "web") : "") + (v.lat != null ? knopf(navLink(v.lat, v.lon), "Navigation", "nav") : ""));
}
/* D26: Parkinfo fuer das ganze Gebiet ohne festen Parkplatz (z. B. Parkticket fuer das Tal), nur wenn bekannt */
function parkenGebietHtml(g) {
  var pg = g.parken_gebiet;
  if (!pg || !pg.text) return "";
  return zeile("park", "Parken im Gebiet", pg.text, pg.url ? knopf(safeUrl(pg.url), "Quelle", "web") : "", ' id="parken-gebiet"');
}
/* Eine Gruppe: Symbol, Titel, Anzahl; am Handy zum Aufklappen, am Desktop immer offen */
function agruppe(id, icon, titel, anz, zeilen, offen) {
  return '<details class="agruppe glass" id="' + id + '"' + (offen ? " open" : "") + "><summary>" + ik(icon) + "<span>" + titel + '</span><span class="z">' + (anz || "") + '</span></summary><ul class="plain">' + zeilen + "</ul></details>";
}
var BREIT = window.matchMedia ? window.matchMedia("(min-width:760px)") : null;
if (BREIT && BREIT.addEventListener) BREIT.addEventListener("change", function () {
  if (BREIT.matches) Array.prototype.forEach.call(document.querySelectorAll("details.agruppe"), function (d) { d.open = true; });
});
/* o: {auto, autoAnz, oev, oevAnz, ausr, ausrAnz, kurzAuto, kurzOev}; Handy-Kurzzeile oben, Ausruestung als eigener Block */
function anreiseBereich(o) {
  var breit = BREIT && BREIT.matches;
  var kurz = '<p class="fakten glass">' + '<span>' + ik("park") + esc(o.kurzAuto) + "</span>" + '<span>' + ik("bus") + esc(o.kurzOev) + "</span></p>";
  return '<h2 class="sec">Anreise</h2><div id="anreise" class="anreise">' + kurz + '<div class="agr">' +
    agruppe("anreise-auto", "auto", "Mit dem Auto", o.autoAnz, o.auto, true) + agruppe("anreise-oev", "bus", "Mit Bus und Bahn", o.oevAnz, o.oev, breit) + "</div></div>" +
    (o.ausr ? '<div id="ausruestung">' + agruppe("ausruestung-liste", "ski", "Ausrüstung und Skischule", o.ausrAnz, o.ausr, breit) + "</div>" : "");
}
/* D25: Hunderegel und beleuchtete Loipen je Gebiet, nur wenn bekannt */
function hundeBeleuchtungHtml(g) {
  var h = "";
  if (g.hunde) h += '<li class="glass" id="hunde"><span>Hunde auf den Loipen</span><b>' + esc(g.hunde.text || (g.hunde.erlaubt ? "erlaubt" : "nicht erlaubt")) + "</b></li>";
  (g.beleuchtet || []).forEach(function (b) {
    h += '<li class="glass beleuchtet"><span><b>' + esc(b.name) + '</b><br><span class="fine">beleuchtet' + (b.zeiten ? " · " + esc(b.zeiten) : "") + "</span></span>" +
      (b.url ? '<a class="btn" href="' + esc(safeUrl(b.url)) + '" rel="noopener">Quelle</a>' : "") + "</li>";
  });
  return h;
}
function webcamsHtml(g) {
  if (!(g.webcams || []).length) return "";
  return '<h2 class="sec">Webcams</h2><ul class="plain" id="webcams">' + g.webcams.map(function (w) {
    return '<li class="glass"><span>' + esc(w.name) + '</span><a class="btn" href="' + esc(safeUrl(w.url)) + '" rel="noopener">Ansehen</a></li>'; }).join("") + "</ul>";
}
function standHand(g) {
  /* B32 AK 3: Handangaben, die laenger als eine Saison nicht geprueft sind, zeigen ihren Stand */
  if (!g.hand_geprueft_am) return "";
  var d = new Date(g.hand_geprueft_am), jetzt = new Date();
  var saison = d.getMonth() >= 6 ? d.getFullYear() : d.getFullYear() - 1;
  var aktuell = jetzt.getMonth() >= 6 ? jetzt.getFullYear() : jetzt.getFullYear() - 1;
  return saison < aktuell ? '<p class="fine">Gebühr, Parkplätze und Webcams: Stand Winter ' + saison + "/" + String(saison + 1).slice(2) + ".</p>" : "";
}
/* Toilette am Parkplatz (OpenStreetMap): nur belegte Angaben, Gebuehr nur wenn bekannt */
function toiletteText(t) {
  var w = ["Toilette " + (t.entfernung_m <= 20 ? "am Parkplatz" : t.entfernung_m + " m entfernt")];
  if (t.nur_gaeste) w.push("nur für Gäste");
  else if (t.gebuehr === false) w.push("kostenlos");
  else if (t.gebuehr === true) w.push("kostenpflichtig");
  if (t.rollstuhl === "yes") w.push("rollstuhlgerecht");
  return w.join(", ") + " (laut OpenStreetMap)";
}
function parkName(x) { return /^parkplatz/i.test(x.name) ? x.name : "Parkplatz " + x.name; }
/* Loipengebuehr: Kachel zeigt nur ja, nein oder unbekannt (eur 0 = nein, eur > 0 = ja, null = unbekannt, D8), der Langtext steht hinter "Details" */
function gebuehrInfo(g) {
  var f = g.loipengebuehr || {}, e = f.eur;
  return {wort: f.wort || (e == null ? "unbekannt" : e === 0 ? "nein" : "ja"),
    kurz: f.kurz ? f.kurz : e == null ? "" : e === 0 ? "kostenlos" : zahl(e, e % 1 ? 2 : 0) + " € pro Tag",
    text: f.text || "", url: f.url || "", geprueft: f.geprueft_am || "", paesse: g.langlaufpaesse || []};
}
/* D29: Langlaufpaesse, die in mehreren Gebieten gelten, mit Link zur Quelle des Anbieters */
function paesseHtml(p) {
  if (!p.length) return "";
  return '<p><b>Langlaufpass</b></p><div id="langlaufpass">' + p.map(function (x) {
    return '<p class="pass"><b>' + esc(x.name) + "</b>: " + esc(x.gilt) + (x.preis ? " · " + esc(x.preis) : "") + ' <a href="' + esc(safeUrl(x.url)) + '" rel="noopener">Quelle</a> <span class="fine">geprüft am ' + esc(datum(x.geprueft_am)) + "</span></p>";
  }).join("") + "</div>";
}
function gebuehrDetails(i) {
  if (!i.text && !i.url && !i.paesse.length) return "";
  return paesseHtml(i.paesse) + (i.text ? "<p>" + esc(i.text) + "</p>" : "") + (i.url ? '<a href="' + esc(safeUrl(i.url)) + '" rel="noopener">Quelle der Angabe</a>' : "") + (i.geprueft ? ' <span class="fine">geprüft am ' + esc(datum(i.geprueft)) + "</span>" : "");
}
/* Kachel: nur ja/nein/unbekannt plus Betrag; Langtext in eigener Zeile (grid-column 1/-1) */
function gebuehrKachel(g, l) {
  var i = gebuehrInfo(g), d = gebuehrDetails(i);
  return '<div class="glass" id="gebuehr"><small>Loipengebühr</small><b>' + esc(i.wort) + "</b>" + (i.kurz ? '<span class="fine">' + esc(i.kurz) + "</span>" : "") + (i.paesse.length ? '<span class="fine">Langlaufpass: ' + esc(i.paesse.map(function (x) { return x.name; }).join(", ")) + "</span>" : "") + wissenLink(l, "loipengebuehr") +
    (d ? '<button type="button" class="dt gtog" aria-expanded="false" aria-controls="gpane">Details</button>' : "") + "</div>" +
    (d ? '<div class="glass gpane" id="gpane" hidden>' + d + "</div>" : "");
}
function kurzOev(hs) { return hs.length ? "Bus: " + hs.slice(0, 2).map(function (h) { return h.name; }).join(", ") : "Haltestelle: keine bekannt"; }
/* P39: Parkplaetze an der Loipe; ohne Parkplatz die Navigation zum Startpunkt */
function anreiseHtml(l) {
  var p = l.parken || [], g = l.gebiet, a = "";
  a += p.map(function (x) {
    var teile = ["Gebühr: " + (x.gebuehr_text || (x.gebuehr_eur_tag != null ? zahl(x.gebuehr_eur_tag, 2) + " € pro Tag" : (l.keine_angabe && l.keine_angabe.parkgebuehr ? "Quelle nennt keine Gebühr, geprüft am " + datum(l.keine_angabe.parkgebuehr.geprueft_am) : "unbekannt")))];
    if (x.entfernung_m != null) teile.push(x.entfernung_m < 50 ? "am Loipenstart" : (x.entfernung_m < 1000 ? Math.round(x.entfernung_m) + " m" : zahl(x.entfernung_m / 1000) + " km") + " vom Loipenstart");
    if (x.geschaetzt) teile.push("Lage ungefähr (Loipenstart)");
    if (x.im_gebiet) teile.push("im Gebiet" + (x.fuss_min != null ? ", " + x.fuss_min + " min zu Fuß zu den Loipen" : ""));
    if (x.quelle === "OpenStreetMap") teile.push("laut OpenStreetMap, nicht von der Loipenquelle bestätigt");
    if (x.toilette) teile.push(toiletteText(x.toilette));
    return zeile("park", x.name, teile.join(" · "), knopf(navLink(x.lat, x.lon), "Navigation", "nav"), "", x.frage ? wissenLink(l, "parkgebuehr", x.frage) : "");
  }).join("");
  if (!p.length) a += zeile("park", "Parkplatz", "noch keiner bekannt") +
    (l.lat != null ? zeile("nav", "Start der Loipe", "", knopf(navLink(l.lat, l.lon), "Navigation", "nav")) : "");
  a += parkenGebietHtml(g);
  if (g.grenzinfo) a += zeile("vig", "Vignette", g.grenzinfo, "", ' id="vignette"');
  var hs = (g.haltestellen || []).slice(0, 2), vl = (g.verleih || []).slice(0, 2);
  var k = p.length ? parkName(p[0]) + (p[0].entfernung_m != null ? ", " + (p[0].entfernung_m < 50 ? "am Start" : p[0].entfernung_m < 1000 ? Math.round(p[0].entfernung_m) + " m" : zahl(p[0].entfernung_m / 1000) + " km") : "") : "Parkplatz: noch keiner bekannt";
  return anreiseBereich({auto: a, autoAnz: p.length || (l.lat != null ? 1 : 0), oev: hs.length ? hs.map(haltestelleHtml).join("") : zeile("bus", "Haltestelle", "keine bekannt"), oevAnz: hs.length,
    ausr: vl.map(verleihHtml).join(""), ausrAnz: vl.length, kurzAuto: k, kurzOev: kurzOev(hs)}) + standHand(g);
}
function seiteLoipe(id) {
  var l = loipeNr(id);
  if (!l) { view.innerHTML = '<p class="leer glass">Diese Loipe gibt es nicht. <a href="#/loipen">Zur Liste</a></p>'; return; }
  /* Die Seite steht sofort; der Streckenverlauf kommt nach. Frueher wartete die ganze Seite auf die
     Streckendatei: fehlte sie (veralteter Datenstand) oder ging etwas schief, blieb die Liste stehen und
     der Klick auf die Loipe schien wirkungslos (13.11.2026). */
  var reg = l.gebiet.region, hash = location.hash;
  zeichneLoipe(l);
  if (!S.strecken[reg]) ladeStrecken([reg]).then(function () {
    if (location.hash !== hash) return;
    if ((S.strecken[reg] || {})[String(l.id)]) { kartenAbbauen(); zeichneLoipe(l); }
  }).catch(datenFehler);
}
/* 17: von wann ist der Zustand und wer sagt das, gleich unter dem Zustand statt ganz unten */
function tagUhr(iso) {
  var d = new Date(iso.length > 10 ? iso : iso + "T12:00:00"), h = new Date(), g = new Date(h.getTime() - 864e5);
  var tag = d.toDateString() === h.toDateString() ? "heute" : d.toDateString() === g.toDateString() ? "gestern" : d.toLocaleDateString("de-DE", {day: "2-digit", month: "2-digit", year: "numeric"});
  return tag + (iso.length > 10 ? " " + d.toLocaleTimeString("de-DE", {hour: "2-digit", minute: "2-digit"}) : "");
}
function standZeile(l) {
  /* zustand_von: der Zustand kommt aus der Zweitquelle, dann nennt die Zeile auch diese */
  var von = (l.zustand_von && (l.auch_bei || []).filter(function (a) { return a.quelle === l.zustand_von; })[0]) || {quelle: l.quelle.name, url: l.quelle.url};
  var q = '<a href="' + esc(safeUrl(von.url)) + '" rel="noopener">' + esc(von.quelle) + "</a>";
  var t = l.ohne_zustand ? q + " meldet keinen Zustand" : l.quelle_stand ? "Stand " + esc(tagUhr(l.quelle_stand)) + ", " + q + (meldung(l).art === "alt" ? ', <b class="mt m-alt">' + esc(meldung(l).text) + "</b>" : "") :
    (l.abgerufen ? "Geprüft " + esc(tagUhr(l.abgerufen)) : "Noch nicht geprüft") + ", " + q + " nennt keinen Zeitpunkt";
  var ab = (l.auch_bei || []).filter(function (a) { return a.status && a.status !== l.status && a.status !== "unbekannt"; }).map(function (a) { return esc(a.quelle) + " meldet dagegen " + esc(WORT[a.status].toLowerCase()); });
  if (l.nicht_im_bericht) ab.push("Im Bericht von " + esc(l.nicht_im_bericht) + " fehlt diese Loipe");
  return '<p class="standz" id="stand-zeile">' + [t].concat(ab).join(". ") + ".</p>";
}
/* Leiste unter Karte und Kalender: links die Saison (statistik.js), rechts Schnee und Wetter kurz; die ganze Vorhersage
   steht beim Gebiet. Gleich breite Felder, die Haelften fluchten mit Karte und Kalender (Stefan 23.12., Entwurf C) */
function feldHtml(name, wert, zusatz) { return "<div><small>" + name + "</small>" + wert + "<small>" + (zusatz || "") + "</small></div>"; }
function wetterFelder(g) {
  var s = g.schnee || {}, f = [], ort = "";
  if (s.schneehoehe_cm != null) {
    f.push(feldHtml("Schneehöhe", "<b>" + zahl(s.schneehoehe_cm, 0) + " cm</b>", s.neuschnee_48h_cm != null ? zahl(s.neuschnee_48h_cm, 0) + " cm neu" : ""));
    ort = '<p class="fine">Schnee gemessen in ' + esc((s.station_name || s.station_id || g.name) + " am " + datum(s.messtag).slice(0, 6)) + (s.neuschnee_48h_cm != null ? " Neuschnee der letzten 48 Stunden." : "") + "</p>";
  }
  (g.vorhersage || []).filter(function (t) { return t.datum >= heuteIso(); }).slice(0, f.length ? 3 : 4).forEach(function (t) {
    f.push(feldHtml(t.datum === heuteIso() ? "Heute" : tagText(t.datum), t.symbol ? wxIcon(t.symbol) : "<b>–</b>", (t.tmin == null ? "–" : Math.round(t.tmin)) + " / " + (t.tmax == null ? "–" : Math.round(t.tmax)) + " °C"));
  });
  if (!f.length) return "";
  return '<section id="wetter-kurz"><h2>Schnee und Wetter <a ' + gk(g) + ' aria-label="Schnee und Vorhersage in ' + esc(g.name) + '">Vorhersage</a></h2><div class="felder">' + f.join("") + "</div>" + ort + "</section>";
}
function tagText(iso) { var d = new Date(iso + "T12:00:00"); return TAGE[d.getDay()] + " " + d.getDate() + "." + (d.getMonth() + 1) + "."; }
function leisteHtml(l) {
  var g = l.gebiet;
  return '<div class="leiste"><section><h2>Saisonstatistik <a href="#/statistik?gebiet=' + esc(g.slug) + '" aria-label="Statistik für ' + esc(g.name) + '">Ganzes Gebiet</a></h2><div id="saison"><p class="fine">Lädt …</p></div></section>' + wetterFelder(g) + "</div>";
}
/* Wie oft befahrbar (offen oder eingeschraenkt, wie in der Saisonstatistik); Tage ohne Angabe zaehlen nicht mit */
function histKopf(hist) {
  var mit = hist.filter(function (t) { return t.status && t.status !== "unbekannt"; });
  var bef = mit.filter(function (t) { return t.status !== "geschlossen"; }).length;
  return mit.length ? "An " + bef + " von " + mit.length + (mit.length === hist.length ? " Tagen" : " Tagen mit Angabe") + " befahrbar" : "Letzte " + hist.length + " Tage: keine Angabe";
}
function heuteIso() { var d = new Date(); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
function histText(hist) {
  var z = {}; hist.forEach(function (t) { var k = t.status ? WORT[t.status].toLowerCase() : "ohne Daten"; z[k] = (z[k] || 0) + 1; });
  return Object.keys(z).map(function (k) { return z[k] + " Tage " + k; }).join(", ");
}
function zeichneLoipe(l) {
  (function () {
    var g = l.gebiet;
    /* Kalender: je Zeile sieben Tage, jede Spalte ein Wochentag, unten rechts heute (Stefan 23.12.) */
    var ZEI = {offen: "✓", eingeschraenkt: "!", geschlossen: "✕", unbekannt: "?"};
    var hist = l.historie.slice(0, 7).map(function (t) { return "<em>" + TAGE[new Date(t.tag + "T12:00:00").getDay()] + "</em>"; }).join("") + l.historie.map(function (t, i) {
      var d = new Date(t.tag + "T12:00:00");
      return '<span data-s="' + (t.status || "keine") + '"' + (i === l.historie.length - 1 ? ' class="heut"' : "") + ' title="' + esc(datum(t.tag).slice(0, 6) + ": " + (t.status ? WORT[t.status] : "keine Daten")) + '"><small>' + d.getDate() + "." + (d.getMonth() + 1) + ".</small><i>" + (t.status ? ZEI[t.status] : "·") + "</i></span>";
    }).join("");
    var histLeg = ["offen", "eingeschraenkt", "geschlossen", "unbekannt", ""].filter(function (s) { return l.historie.some(function (t) { return (t.status || "") === s; }); }).map(function (s) { return "<span>" + (s ? ZEI[s] + " " + WORT[s] : "· Keine Daten") + "</span>"; }).join("");
    view.innerHTML = '<p><a ' + gk(g) + '>← ' + esc(g.name) + "</a></p><div class=\"titel\"><h1>" + esc(l.name) + "</h1>" + merkKnopf(l) + "</div><p>" + chip(l.status, l) + sonderBadge(l) + plausiBadge(l) + webcamBadge(l) + (l.veraltet ? ' <span class="badge">veraltet</span>' : "") + (l.quelle_fehler ? ' <span class="badge">letzter Abruf fehlgeschlagen</span>' : "") + "</p>" + standZeile(l) +
      (l.unplausibel ? '<p class="hinweis glass" id="unplausibel"><b>' + esc(l.zustand_von || l.quelle.name) + " meldet diese Loipe " + esc(WORT[l.status_laut_quelle].toLowerCase()) + ", das ist aber " + (l.status === "geschlossen" ? "unplausibel" : "fraglich") + ".</b> " + esc(l.unplausibel.join(". ")) + ". Wir zeigen sie deshalb " + (l.status === "geschlossen" ? "geschlossen" : "als fraglich") + ", bis die Quelle es belegt.</p>" : "") +
      (l.ohne_meldung ? '<p class="hinweis glass" id="ohne-meldung"><b>' + esc(l.quelle.name) + " meldet für diese Loipe keinen Zustand.</b> " + esc(l.ohne_meldung.join(". ")) + '. Wir zeigen sie deshalb geschlossen, bis die Quelle sie offen meldet. <a href="hinweise.html#zustand">So entsteht der Zustand</a></p>' : "") +
      webcamHinweis(l) +
      (l.sonder ? '<p class="hinweis glass" id="sonder"><b>Sonderloipe: ' + esc(l.sonder.kurz) + ".</b> " + esc(l.sonder.text) + (offenGemeldet(l) ? " Sie zählt deshalb nicht zu den befahrbaren Loipen des Gebiets." : "") + "</p>" : "") +
      '<div class="kv k8"><div class="glass"><small>Länge</small><b>' + km(l.laenge_km) + "</b>" + (l.laenge_von ? '<span class="fine">laut ' + esc(l.laenge_von) + "</span>" : "") + abg(l, "laenge_km") + kernVon(l, "laenge_km") + wissenLink(l, "laenge_km") + '</div><div class="glass"><small>Gespurt</small><b>' + (l.gespurt_km != null ? zahl(l.gespurt_km) + " km" : l.gespurt_geschaetzt_km != null ? zahl(l.gespurt_geschaetzt_km) + " km" : "keine Angabe der Quelle") + '</b>' + abg(l, "gespurt_km") + '</div><div class="glass"><small>Klassisch</small><b>' + (l.status_klassisch ? WORT[l.status_klassisch] : "keine Angabe") + '</b>' + abg(l, "status_klassisch") + technikVomBesucher(l) + wissenLink(l, "technik") + '</div><div class="glass"><small>Skating</small><b>' + (l.status_skating ? WORT[l.status_skating] : "keine Angabe") + '</b>' + abg(l, "status_skating") + '</div><div class="glass"><small>Schwierigkeit</small><b>' + esc(l.schwierigkeit === "unbekannt" ? (l.loipennetz ? "Netz aus mehreren Loipen" : "keine Angabe") : l.schwierigkeit) + '</b>' + abg(l, "schwierigkeit") + kernVon(l, "schwierigkeit") + wissenLink(l, "schwierigkeit") + '</div><div class="glass"><small>Rundkurs</small><b>' + (l.rundkurs == null ? (l.loipennetz ? "Netz aus mehreren Loipen" : "keine Angabe") : l.rundkurs ? "ja" : "nein") + '</b>' + abg(l, "rundkurs") + kernVon(l, "rundkurs") + wissenLink(l, "rundkurs") + '</div><div class="glass"><small>Flutlicht</small><b>' + (l.nachtloipe == null ? "keine Angabe" : l.nachtloipe ? "ja" : "nein") + "</b>" + abg(l, "nachtloipe") + kernVon(l, "nachtloipe") + wissenLink(l, "nachtloipe") + '</div>' + gebuehrKachel(g, l) + "</div>" +
      (l.nur_test ? '<p class="hinweis glass" id="nur-test"><b>Nur in der Testversion, nicht öffentlich.</b> ' + esc(l.nur_test) + "</p>" : "") +
      ((l.hinweis || l.sperrgrund) ? '<p class="hinweis glass" id="betreiber-hinweis"><b>' + esc(l.hinweis_titel || "Hinweis des Betreibers") + ':</b> ' + esc([l.sperrgrund ? "gesperrt wegen " + l.sperrgrund : "", l.hinweis || ""].filter(Boolean).join(". ")) + "</p>" : "") +
      lmPlatz("l:" + l.id, l.status) + detailsHtml(l) + '<div class="kartehist"><div>' + miniKarte(l) + '</div><div class="verlauf"><h2 class="sec">' + histKopf(l.historie) + '</h2><div class="hist" role="img" aria-label="Status der letzten ' + l.historie.length + ' Tage: ' + esc(histText(l.historie)) + '">' + hist + '</div><p class="histleg" aria-hidden="true">' + histLeg + '</p></div></div>' + leisteHtml(l) +
      anreiseHtml(l) + webcamsHtml(l.gebiet) +
      '<h2 class="sec">Quelle und Stand</h2><ul class="plain"><li class="glass"><span>Quelle</span><a href="' + esc(safeUrl(l.quelle.url)) + '" rel="noopener">' + esc(l.quelle.name) + "</a></li><li class=\"glass\"><span>Stand laut Quelle</span><b>" + esc(l.ohne_zustand ? "Quelle meldet keinen Zustand" : l.quelle_stand ? datum(l.quelle_stand) : l.ohne_datum ? "Quelle nennt nur den Status, kein Präparierdatum" : "nicht angegeben") + '</b></li><li class="glass"><span>Zuletzt von uns geprüft</span><b>' + esc(l.abgerufen ? datum(l.abgerufen) + " (" + alter(l.abgerufen) + ")" : "noch nie") + "</b></li>" +
      (l.auch_bei && l.auch_bei.length ? '<li class="glass"><span>Auch gemeldet von</span><span>' + l.auch_bei.map(function (a) {
        /* D18: weicht die verdeckte Quelle ab, steht ihr Status dabei; es zaehlt die oben gezeigte, genauere Quelle */
        var ab = a.status && a.status !== l.status && a.status !== "unbekannt";
        return '<a href="' + esc(safeUrl(a.url)) + '" rel="noopener">' + esc(a.quelle) + "</a>" + (ab ? ' <span class="badge abw">meldet ' + esc(WORT[a.status]) + ", abweichend</span>" : a.quelle === l.zustand_von ? " (Zustand von hier)" : "");
      }).join(", ") + "</span></li>" : "") +
      /* P22 AK 3: Gebiet mit eigenem Loipenbericht, der diese Loipe nicht nennt */
      (l.nicht_im_bericht ? '<li class="glass" id="nicht-im-bericht"><span>Loipenbericht vor Ort</span><span>' + esc(l.nicht_im_bericht) +
        " führt diese Loipe nicht" + (l.status_laut_quelle ? '. <span class="badge abw">' + esc(l.quelle.name) + " meldet " + esc(WORT[l.status_laut_quelle]) + ", unbestätigt</span>" : "") +
        "</span></li>" : "") + "</ul>" +
      /* P103: zu einer Loipe ohne Status kaeme nie eine Nachricht, melden kann man trotzdem */
      (S.idx.abo || S.idx.push ? (l.ohne_status ? "" : '<h2 class="sec">Auf dem Laufenden bleiben</h2>' + aboFormular("l:" + l.id, "diese Loipe") + pushBlock([l], g)) + meldeFormular(l) : "") +
      (l.pfad ? '<p class="fine" id="teilen-adresse-zeile"><a class="fine" id="teilen-adresse" href="' + esc(l.pfad) + '">Link zu dieser Loipe</a></p>' : "");
    miniKarteZeichnen(l);
    lmLaden();
    mithilfeLoipe(l);  /* E-47: Entwicklermodus, nur Testseite und nur mit Anmeldung auf mithilfe/ */
    if (LB.saisonLoipe) LB.saisonLoipe(l, document.getElementById("saison"));  /* U19 */
  })();
}

/* ---------- Karte (U1) ---------- */
/* Wie weit ein Element unten von der festen Tab-Leiste (Handy) verdeckt ist, in Pixeln */
function unterTabs(el) {
  var t = document.querySelector(".tabs");
  if (!el || !t || getComputedStyle(t).position !== "fixed") return 0;
  return el.getBoundingClientRect().bottom - t.getBoundingClientRect().top;
}
/* Die Karte endet am Handy ueber der Tab-Leiste. Kopfzeile und Testhinweis sind je nach Schrift verschieden hoch, deshalb
   messen statt schaetzen; aufgeklappte Filter zaehlen nicht mit, sonst bliebe die Karte nach dem Zuklappen klein. */
function karteEinpassen() {
  var k = document.getElementById("mapw"), f = document.getElementById("f-panel");
  if (k) k.style.setProperty("--karte-oben", Math.round(k.getBoundingClientRect().top + window.scrollY - (f ? f.offsetHeight : 0)) + "px");
}
window.addEventListener("resize", karteEinpassen);
/* Issue #98: Zustandsfilter der Karte; bleibt beim Wechsel der Ansicht erhalten, ein Neuladen setzt ihn zurueck */
var KARTE_FILTER = {offen: true, eingeschraenkt: true, geschlossen: true, unbekannt: true, webcam: speicher("karte_webcam") === true, punkte: speicher("karte_punkte") !== false};
function seiteKarte(q) {
  q = Object.assign({}, q); delete q.max;  // Die Karte hat keine Höchstlänge; der Umkreis deckt das ab
  (function () {
    var alle = filtere(q), liste = alle.filter(function (l) { return l.lat != null; }), ohne = alle.length - liste.length;
    view.innerHTML = (S.demo ? '<p class="demo">Vorschau mit Beispielwerten, keine echten Daten.</p>' : "") + '<h1 class="vh">Karte der Loipen</h1>' + filterLeiste(q, "/karte", true, true) + '<div class="mapw" id="mapw"><div id="map" role="region" aria-label="Karte der Loipen"></div>' + legende(false, KARTE_FILTER) + '<div class="sel glass" id="sel" hidden></div><p class="punkte-hinweis" id="punkte-hinweis" hidden></p></div>' +
      /* Issue #97 AK 4: der Weg zu den Loipen ohne Standort bleibt, auch wenn der Hinweis zu ist */
      (ohne ? '<p class="fine ohne-standort" id="ohne-standort"><a href="#/loipen' + esc(queryStr(q)) + '">' + ohne + " Loipen ohne Standort nur in der Liste</a></p>" : "");
    filterBinden(q, "/karte");
    karteEinpassen();
    var m = grundkarte(document.getElementById("map"));
    var ids = {}; liste.forEach(function (l) { ids[l.id] = l; });
    var sel = document.getElementById("sel"), gewaehlt = null, fokusZiel = null;
    var marker = [], linien = [], gpxIds = {};
    /* U61: Punkte aus -> nur Loipen ohne Strecke behalten ihren (kleinen) Punkt */
    function markerSichtbar(x) { return KARTE_FILTER[x.l.status] !== false && (KARTE_FILTER.punkte !== false || !gpxIds[String(x.l.id)]); }
    function punktIcons() {
      marker.forEach(function (x) {
        var klein = KARTE_FILTER.punkte === false && !gpxIds[String(x.l.id)], ic = klein ? x.icKlein : x.icNormal;
        if (x.mk.options.icon !== ic) x.mk.setIcon(ic);
      });
    }
    function hinweisNeu() {
      var h = document.getElementById("punkte-hinweis"); if (!h) return;
      var n = 0, offen = 0;
      if (KARTE_FILTER.punkte === false && !alleAus() && m._loaded) {
        var b = m.getBounds();
        marker.forEach(function (x) { if (markerSichtbar(x) && !gpxIds[String(x.l.id)] && b.contains([x.l.lat, x.l.lon])) { n++; if (x.l.status === "offen" || x.l.status === "eingeschraenkt") offen++; } });
      }
      h.hidden = !n;
      if (n) h.textContent = (n === 1 ? "1 Loipe ohne Strecke bleibt" : n + " Loipen ohne Strecke bleiben") + " als kleiner Punkt" + (offen ? " (" + offen + " offen)" : "");
    }
    function zuKnopf(wert, label) { return '<button type="button" class="zu" data-zu="' + wert + '" aria-label="' + label + '"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>'; }
    function alleAus() { return ["offen", "eingeschraenkt", "geschlossen", "unbekannt"].every(function (s) { return KARTE_FILTER[s] === false; }); }
    /* Ein Feld unten: leere Karte, Loipenauswahl oder Hinweis (Issues #97, #98, #99) */
    function zeigeSel() {
      if (alleAus()) {
        sel.innerHTML = '<span class="fine">Alle Zustände ausgeblendet.</span> <button type="button" class="btn" data-zu="alle">Alle einblenden</button>';
      } else if (gewaehlt) {
        var l = gewaehlt;
        sel.innerHTML = zuKnopf("auswahl", "Auswahl schließen") + '<b>' + esc(l.name) + '</b><div class="fine">' + esc(l.gebiet.name) + " · " + esc([km(l.laenge_km), l.schwierigkeit !== "unbekannt" ? l.schwierigkeit : null, hmText(l), kostenText(l)].filter(Boolean).join(" · ")) + '</div><div style="margin:8px 0">' + schild(l) + '<div class="fine">' + esc(beleg(l)) + '</div></div><a class="btn prim" ' + lk(l) + '>Details</a>';
      } else if (speicher("karte_hinweis_zu") !== true) {
        sel.innerHTML = zuKnopf("hinweis", "Hinweis schließen") + '<span class="fine">Tippe auf einen Marker oder eine Strecke. ' + liste.length + " Loipen mit Standort.</span>";
      } else { sel.innerHTML = ""; sel.hidden = true; return; }
      sel.hidden = false;
      /* Am Handy liegt das Auswahlfeld sonst unter der Tab-Leiste: der Tipp auf den Marker schien nichts zu tun */
      if (gewaehlt && unterTabs(sel) > 0 && sel.scrollIntoView) sel.scrollIntoView({block: "nearest"});
    }
    function waehle(l, ziel) { gewaehlt = l; S.karteWahl = l.id; fokusZiel = ziel || null; zeigeSel(); }
    function schliesseAuswahl() {
      if (!gewaehlt) return false;
      gewaehlt = null; S.karteWahl = null; zeigeSel();
      var f = fokusZiel && document.body.contains(fokusZiel) ? fokusZiel : m.getContainer();
      try { f.focus({preventScroll: true}); } catch (e) {}
      return true;
    }
    sel.addEventListener("click", function (e) {
      var b = e.target.closest("[data-zu]"); if (!b) return;
      if (b.dataset.zu === "hinweis") { speicher("karte_hinweis_zu", true); zeigeSel(); m.getContainer().focus({preventScroll: true}); }
      else if (b.dataset.zu === "auswahl") schliesseAuswahl();
      else { ["offen", "eingeschraenkt", "geschlossen", "unbekannt"].forEach(function (z) { KARTE_FILTER[z] = true; }); filterAnwenden(); }
    });
    /* Escape schliesst die Auswahl; nur ein Handler, auch nach mehrfachem Aufbau der Seite */
    if (window.__karteEsc) document.removeEventListener("keydown", window.__karteEsc);
    window.__karteEsc = function (e) { if (e.key === "Escape" && document.getElementById("sel") === sel && gewaehlt) { e.preventDefault(); schliesseAuswahl(); } };
    document.addEventListener("keydown", window.__karteEsc);
    m.on("click", function () { schliesseAuswahl(); });  /* freie Karte; Marker und Bedienelemente erreichen das nicht */
    /* Issue #98: Marker und Strecken nach den aktiven Zustaenden der Legende */
    function filterAnwenden() {
      punktIcons();
      cluster.clearLayers();
      cluster.addLayers(marker.filter(function (x) { return markerSichtbar(x); }).map(function (x) { return x.mk; }));
      linien.forEach(function (x) {
        var an = KARTE_FILTER[x.l.status] !== false;
        if (an && !m.hasLayer(x.pl)) x.pl.addTo(m); else if (!an && m.hasLayer(x.pl)) m.removeLayer(x.pl);
      });
      document.querySelectorAll(".mapw .legende .lgb:not(.wc):not(.pu)").forEach(function (b) { b.setAttribute("aria-pressed", String(KARTE_FILTER[b.dataset.s] !== false)); });
      if (gewaehlt && KARTE_FILTER[gewaehlt.status] === false) gewaehlt = null;
      zeigeSel();
      hinweisNeu();
    }
    document.querySelector(".mapw .legende").addEventListener("click", function (e) {
      var b = e.target.closest(".lgb"); if (!b) return;
      if (b.classList.contains("pu")) { KARTE_FILTER.punkte = KARTE_FILTER.punkte === false; speicher("karte_punkte", KARTE_FILTER.punkte); b.setAttribute("aria-pressed", String(KARTE_FILTER.punkte)); filterAnwenden(); return; }
      if (b.classList.contains("wc")) { KARTE_FILTER.webcam = KARTE_FILTER.webcam !== true; speicher("karte_webcam", KARTE_FILTER.webcam); webcamEbene(); return; }
      KARTE_FILTER[b.dataset.s] = KARTE_FILTER[b.dataset.s] === false;
      filterAnwenden();
    });
    // Strecken; geschlossene dezent, offene kraeftig. U32 AK 2: nur fuer die gewaehlte Region laden,
    // ohne Wahl fuer die Regionen um den Ort und spaeter fuer die, in die hineingezoomt wird
    var gezeichnet = {};
    function zeichne(slug) {
      if (gezeichnet[slug] || KARTEN.indexOf(m) < 0) return;
      gezeichnet[slug] = true;
      var st = S.strecken[slug] || {};
      Object.keys(st).forEach(function (id) {
        var l = ids[id]; if (!l || st[id].length < 2) return;
        var pl = L.polyline(st[id], {color: LINIE[l.status], weight: l.status === "geschlossen" || l.status === "unbekannt" ? 4 : 6, opacity: l.status === "geschlossen" ? .85 : 1}).on("click", function (e) { L.DomEvent.stopPropagation(e); waehle(l, null); });
        linien.push({pl: pl, l: l}); gpxIds[String(id)] = 1;
        if (KARTE_FILTER[l.status] !== false) pl.addTo(m);
      });
      if (KARTE_FILTER.punkte === false) filterAnwenden();
    }
    function streckenFuer(slugs) { ladeStrecken(slugs).then(function () { slugs.forEach(zeichne); }).catch(function () {}); }
    var gebietWahl = q.gebiet && alleGebiete().filter(function (g) { return g.slug === q.gebiet; })[0];
    // P21: ohne Wahl die Strecken aller Regionen, die welche haben (sonst blieben sie ausserhalb von 40 km unsichtbar)
    var mitStrecken = S.idx.regionen.filter(function (r) { return r.strecken_anzahl > 0; }).map(function (r) { return r.slug; });
    var start = q.region ? [q.region] : gebietWahl ? [gebietWahl.region] : (S.idx.regionen.some(function (r) { return "strecken_anzahl" in r; }) ? mitStrecken : regionenNahe(ortFuer(q), 40));
    streckenFuer(start);
    if (!q.region && !q.gebiet) m.on("moveend", function () {
      if (m.getZoom() < 10) return;
      var b = m.getBounds().pad(.5);
      streckenFuer(S.idx.regionen.filter(function (r) { return r.mitte && b.contains(r.mitte); }).map(function (r) { return r.slug; }));
    });
    // Marker; nahe beieinander liegende werden gebuendelt, Farbe des Buendels = bester Status darin
    var cluster = L.markerClusterGroup({
      showCoverageOnHover: false, animate: false, maxClusterRadius: 44, spiderfyOnMaxZoom: true,
      iconCreateFunction: function (c) {
        return buendelIcon(c.getAllChildMarkers().map(function (mk) { return mk.options.status; }));
      }
    });
    liste.forEach(function (l) {
      var mk = L.marker([l.lat, l.lon], {icon: punktIcon(l.status, l.name + ", " + WORT[l.status]), status: l.status, title: l.name});
      mk.on("click", function () { waehle(l, mk.getElement()); });
      mk.on("keypress", function (e) { if (e.originalEvent && e.originalEvent.key === "Enter") waehle(l, mk.getElement()); });
      marker.push({mk: mk, l: l, icNormal: mk.options.icon, icKlein: punktIconKlein(l.status, l.name + ", " + WORT[l.status])});
    });
    cluster.addLayers(marker.filter(function (x) { return markerSichtbar(x); }).map(function (x) { return x.mk; }));
    m.addLayer(cluster);
    m.on("moveend", hinweisNeu); punktIcons(); hinweisNeu();
    /* Webcam-Ebene: ein Kamerasymbol je Gebiet (die Kameras haben keine eigenen Koordinaten, es gilt die Gebietsmitte); nur Links, keine Bilder */
    var wcGruppe = L.markerClusterGroup({showCoverageOnHover: false, animate: false, maxClusterRadius: 50, spiderfyOnMaxZoom: true, clusterPane: "webcam",
      iconCreateFunction: function (c) {
        var ch = c.getAllChildMarkers(), n = ch.reduce(function (a, x) { return a + (x.options.anzahl || 1); }, 0);
        return L.divIcon({className: "mkw", iconSize: [44, 44], iconAnchor: [22, 22],
          html: '<span class="wcm gross">' + KAM_SVG.replace(/%s/g, "16") + "<em>" + n + '</em></span><span class="vh"> Webcams in ' + ch.length + " Gebieten, hineinzoomen</span>"});
      }});
    m.createPane("webcam"); m.getPane("webcam").style.zIndex = 590;  /* unter den Loipenmarkern (600): Loipen bleiben antippbar */
    alleGebiete().forEach(function (g) {
      var ws = (g.webcams || []).filter(function (w) { return w && w.url; });
      if (!ws.length || g.lat == null || g.lon == null) return;
      var titel = g.name + ": " + (ws.length === 1 ? ws[0].name : ws.length + " Webcams");
      var mk = L.marker([g.lat, g.lon], {pane: "webcam", title: titel, anzahl: ws.length, icon: L.divIcon({className: "mkw", iconSize: [44, 44], iconAnchor: [-6, 36],
        html: '<span class="wcm">' + KAM_SVG.replace(/%s/g, "16") + (ws.length > 1 ? '<em aria-hidden="true">' + ws.length + "</em>" : "") + '</span><span class="vh">' + esc("Webcam" + (ws.length > 1 ? "s" : "") + ": " + titel) + "</span>"})});
      if (ws.length === 1) {
        var auf = function () { window.open(safeUrl(ws[0].url), "_blank", "noopener"); };
        mk.on("click", auf); mk.on("keypress", function (e) { if (e.originalEvent && e.originalEvent.key === "Enter") auf(); });
      }
      else mk.bindPopup('<b>' + esc(g.name) + '</b><ul class="wcl">' + ws.map(function (w) { return '<li><a href="' + esc(safeUrl(w.url)) + '" target="_blank" rel="noopener">' + esc(w.name) + " ↗</a></li>"; }).join("") + "</ul>", {className: "wcpop", maxWidth: 280});
      wcGruppe.addLayer(mk);
    });
    function webcamEbene() {
      var an = KARTE_FILTER.webcam === true;
      if (an && !m.hasLayer(wcGruppe)) wcGruppe.addTo(m); else if (!an && m.hasLayer(wcGruppe)) m.removeLayer(wcGruppe);
      var b = document.getElementById("wc-schalter"); if (b) b.setAttribute("aria-pressed", String(an));
    }
    webcamEbene();
    if (S.still && S.karteWahl != null && ids[S.karteWahl]) gewaehlt = ids[S.karteWahl]; else S.karteWahl = null;
    zeigeSel();
    /* U56: Standortpunkt in eigener Ebene ueber den Loipen, aber ohne Mausfang (die Marker darunter bleiben antippbar) */
    var standortMk = null, umkreisKreis = null;
    m.createPane("standort"); m.getPane("standort").style.zIndex = 640; m.getPane("standort").style.pointerEvents = "none";
    function standortAktualisieren() {
      if (standortMk) { m.removeLayer(standortMk); standortMk = null; }
      if (umkreisKreis) { m.removeLayer(umkreisKreis); umkreisKreis = null; }
      var o = standortGesetzt(q); if (!o) return;
      /* Umkreis nicht auf "alle": echter Kreis mit dem Radius in km um den Standort, ohne Mausfang */
      var rk = q.r ? parseFloat(q.r) : null;
      if (rk > 0 && !m._loaded) m.setView([o.lat, o.lon], 9);  // der Kreis braucht eine Ansicht, um seinen Radius umzurechnen
      if (rk > 0) umkreisKreis = L.circle([o.lat, o.lon], {pane: "standort", interactive: false, radius: rk * 1000, color: "#1b5fd6", weight: 2.5, opacity: .9, fillColor: "#1b5fd6", fillOpacity: .07}).addTo(m);
      var text = o.art === "gps" ? "Dein Standort" : o.name;
      standortMk = L.marker([o.lat, o.lon], {pane: "standort", interactive: false, keyboard: false, icon: L.divIcon({className: "sto", iconSize: [24, 24], iconAnchor: [12, 12],
        html: '<span class="sto-p" role="img" aria-label="' + esc("Dein Standort: " + o.name) + '"></span><span class="sto-t" aria-hidden="true">' + esc(text) + "</span>"})}).addTo(m);
    }
    KARTE_STANDORT = standortAktualisieren;
    standortAktualisieren();
    /* Mit Standort: Standort und die naechsten Loipen (bis 25 km, hoechstens 40) zeigen; ohne nahe Loipen alle wie bisher */
    function standortAusschnitt() {
      var o = standortGesetzt(q); if (!o || q.gebiet || q.region) return null;
      if (umkreisKreis) return umkreisKreis.getBounds();
      var nah = liste.map(function (l) { return {l: l, d: dist(o, l)}; }).filter(function (x) { return x.d != null && x.d <= 25; })
        .sort(function (a, b) { return a.d - b.d; }).slice(0, 40).map(function (x) { return [x.l.lat, x.l.lon]; });
      return L.latLngBounds(nah.concat([[o.lat, o.lon]]));
    }
    function unteresFeld() {
      return sel.hidden ? 0 : sel.offsetHeight + 46;
    }
    function passend(mitStandort) {
      m.invalidateSize();
      /* Marker nicht unter dem Auswahlfeld unten verstecken: dort waeren sie nicht anklickbar */
      var mapEl = document.getElementById("map");
      var unten = Math.min(mapEl.offsetHeight * .6, unteresFeld() + Math.max(0, unterTabs(mapEl)));
      var opt = {paddingTopLeft: [28, 28], paddingBottomRight: [28, unten], maxZoom: 13};
      var sb = mitStandort === true ? standortAusschnitt() : null;
      if (sb) m.fitBounds(sb, Object.assign({}, opt, {maxZoom: 14}));
      else if (liste.length) m.fitBounds(L.latLngBounds(liste.map(function (l) { return [l.lat, l.lon]; })), opt);
      else m.setView([47.7, 11.9], 9);
    }
    /* 24: Ausschnitt merken, solange Filter und Ort gleich bleiben; Zurueck von einer Loipe fuehrt an dieselbe Stelle */
    var o0 = standortGesetzt(q), schluessel = queryStr(q) + "|" + (o0 ? o0.lat + "," + o0.lon : ""), alt = S.kartePos, bewegt = false;
    ["pointerdown", "wheel", "keydown"].forEach(function (n) { m.getContainer().addEventListener(n, function () { bewegt = true; }, {passive: true}); });
    setTimeout(function () {
      if (KARTEN.indexOf(m) < 0) return;
      if (alt && alt.k === schluessel && (alt.bewegt || !alt.teil)) { m.invalidateSize(); m.setView(alt.c, alt.z, {animate: false}); bewegt = alt.bewegt; }
      else passend(true);
      function merken() { S.kartePos = {k: schluessel, c: m.getCenter(), z: m.getZoom(), bewegt: bewegt, teil: S.teil}; }
      merken(); m.on("moveend", merken);
    }, 0);
    var Alles = L.Control.extend({onAdd: function () { var b = L.DomUtil.create("button", "alles leaflet-bar"); b.type = "button"; b.setAttribute("aria-label", "Alles zeigen"); b.textContent = "⌖"; L.DomEvent.disableClickPropagation(b); b.onclick = function () { passend(false); }; return b; }});
    new Alles({position: "topright"}).addTo(m);
  })();
}

/* ---------- Abdeckung (P13 AK 2) ---------- */
function seiteAbdeckung() {
  var je = {};
  S.gebiete.forEach(function (g) { if (g.loipen.some(function (l) { return l.status === "offen" || l.status === "eingeschraenkt"; })) je[g.region] = (je[g.region] || 0) + 1; });
  var zeilen = {};
  (S.idx.abdeckung || []).forEach(function (a) { zeilen[a.region] = a; });
  /* 33: je Region zwei einfache Saetze statt fuenf Zahlenspalten (Stefan 23.12.) */
  var h = '<h1>Abdeckung</h1><p class="fine">Hier siehst du, aus welchen Gebieten wir wissen, ob die Loipen offen sind. Von den übrigen Gebieten kennen wir meist nur Lage und Länge der Loipen.</p>';
  gruppen().forEach(function (gr) {
    h += '<h2 class="sec">' + esc(gr.name) + '</h2><ul class="abd">' + gr.regionen.map(function (r) {
      var a = zeilen[r.name] || {}, n = a.angebunden || 0, auf = je[r.slug] || 0, mehr = r.gebiete > 1;
      var satz = !n ? (mehr ? "Keines der " + r.gebiete + " Gebiete meldet" : "Das Gebiet meldet nicht") + ", ob die Loipen offen sind."
        : (!mehr ? "Das Gebiet meldet" : n === r.gebiete ? (n === 2 ? "Beide" : "Alle " + n) + " Gebiete melden" : n + " von " + r.gebiete + " Gebieten " + (n === 1 ? "meldet" : "melden")) + ", ob die Loipen offen sind. " +
          (!mehr ? (auf ? "Heute ist dort etwas offen." : "Heute ist dort nichts offen.") : auf ? "Heute ist in " + auf + (auf === 1 ? " Gebiet" : " Gebieten") + " etwas offen." : "Heute ist nirgends etwas offen.");
      return '<li><a href="#/loipen?region=' + esc(r.slug) + '">' + esc(r.name) + "</a><span>" + satz + "</span></li>";
    }).join("") + "</ul>";
  });
  h += '<h2 class="sec">Quellen</h2><ul class="plain">' + S.idx.quellen.map(function (x) {
    return '<li class="glass"><span><b>' + esc(x.name) + '</b><br><span class="fine">' + (x.anzahl == null ? "noch kein Lauf" : x.anzahl + " Loipen") + " · letzter Lauf " + esc(datum(x.letzter_lauf)) + "</span></span><b>" + esc({ok: "in Ordnung", warnung: "mit Warnung", fehler: "Fehler"}[x.status] || "noch nicht gelaufen") + "</b></li>";
  }).join("") + "</ul>";
  view.innerHTML = h;
}

/* ---------- Suche (U21) und Ort (U4, U35) ---------- */
/* Ein Ort ist {name, lat, lon, art}; art "gps" = vom Geraet bestimmt, "ort" = gewaehlt oder gesucht. */
function setzeOrt(o) { S.ort = o; S.ortGeraten = false; speicher("ort", o); beschrifteOrt(); if (KARTE_STANDORT) KARTE_STANDORT(); }
function nahName(lat, lon) {
  var p = {lat: lat, lon: lon}, best = null, bd = 1e9;
  S.orte.concat(alleGebiete()).forEach(function (o) { var d = dist(p, o); if (d != null && d < bd) { bd = d; best = o; } });
  return best && bd < 25 ? best.name : null;
}
function gpsOrt(pos) {
  var lat = Math.round(pos.coords.latitude * 1000) / 1000, lon = Math.round(pos.coords.longitude * 1000) / 1000, n = nahName(lat, lon);
  return {name: n ? "Mein Standort · bei " + n : "Mein Standort", lat: lat, lon: lon, art: "gps"};
}
/* Standort per Geraet geht nur auf https oder localhost; auf http://<NAS-IP> sperrt der Browser ihn. */
function gpsMoeglich() { return !!(navigator.geolocation && window.isSecureContext); }
function gpsHolen(ok, fehler) {
  if (!gpsMoeglich()) { fehler(window.isSecureContext === false ? "unsicher" : "fehlt"); return; }
  navigator.geolocation.getCurrentPosition(function (p) { ok(gpsOrt(p)); }, function (e) { fehler(e && e.code === 1 ? "verweigert" : "fehler"); },
    {enableHighAccuracy: false, timeout: 10000, maximumAge: 15 * 60000});
}
/* Beim Oeffnen: nur ein gespeicherter GPS-Standort wird still aufgefrischt. Gefragt wird erst nach einem Tippen (Startseite oder Ortswahl). */
function gpsBeimStart(q) {
  if (q.ort || !gpsMoeglich()) return;
  var gespeichert = speicher("ort");
  if (!gespeichert || gespeichert.art !== "gps") return;
  gpsHolen(function (o) { var alt = S.ort; setzeOrt(o); if (!alt || dist(alt, o) > 1) route(); }, function () {});
}
var GEO_URL = "https://photon.komoot.io/api/";
function ortSucheOnline(text) {
  var url = GEO_URL + "?q=" + encodeURIComponent(text) + "&lang=de&limit=8&bbox=5.8,45.8,17.2,55.1&osm_tag=place";
  return holeJson(url).then(function (r) {
    return (r.features || []).map(function (f) {
      var pr = f.properties || {}, c = (f.geometry || {}).coordinates || [];
      var zusatz = [pr.postcode, pr.county || pr.state, pr.countrycode].filter(Boolean).join(", ");
      return c.length === 2 ? {name: pr.name, zusatz: zusatz, lat: Math.round(c[1] * 1000) / 1000, lon: Math.round(c[0] * 1000) / 1000, art: "ort"} : null;
    }).filter(function (o) { return o && o.name; });
  });
}
function beschrifteOrt() {
  var b = document.getElementById("ort"), t = S.ort && !S.ortGeraten ? ortKurz(S.ort.name, true) : "Ort wählen", pre = "Mein Standort · ", m = t.indexOf(pre) === 0 || t === "Mein Standort";
  b.textContent = "";
  var pin = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  pin.setAttribute("viewBox", "0 0 24 24"); pin.setAttribute("aria-hidden", "true"); pin.setAttribute("class", "ort-pin");
  pin.innerHTML = '<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>';
  b.appendChild(pin);
  function sp(k, x) { var e = document.createElement("span"); e.className = k; e.textContent = x; b.appendChild(e); return e; }
  if (m) { sp("ort-kurz", "Standort"); sp("ort-voll", t); }  /* Handy: nur "Standort", Desktop: voller Text */
  else sp("ort-name", t);
  b.appendChild(document.createTextNode(" ▾"));
  b.setAttribute("aria-label", "Standort: " + (S.ort && !S.ortGeraten ? S.ort.name : "keiner") + ", ändern");
  ortPasst();
}
/* Handy: Name bleibt einzeilig: erst Schrift schrumpfen (bis 12 px), dann Wörter hinten weglassen, ohne Auslassungspunkte. */
function ortPasst() {
  var b = document.getElementById("ort"); if (!b) return;
  var n = b.querySelector(".ort-name"); b.style.fontSize = "";
  if (n) { if (n.dataset.voll == null) n.dataset.voll = n.textContent; n.textContent = n.dataset.voll; }
  if (!window.matchMedia("(max-width:979px)").matches) return;
  var px = parseFloat(getComputedStyle(b).fontSize);
  while (b.scrollWidth > b.clientWidth && px > 12) { px -= 0.5; b.style.fontSize = px + "px"; }
  if (!n) return;
  var w = n.dataset.voll.replace(/^bei /, "").match(/[^\s-]+[\s-]*/g) || [""];
  function zeige() { n.textContent = w.join("").replace(/[\s-]+$/, ""); }
  zeige();
  while (b.scrollWidth > b.clientWidth && w.length > 1) { w.pop(); zeige(); }
  var s = n.textContent;
  while (b.scrollWidth > b.clientWidth && s.length > 3) { s = s.slice(0, -1); n.textContent = s; }
}
window.addEventListener("resize", ortPasst);
if (document.fonts && document.fonts.ready) document.fonts.ready.then(ortPasst);
function sucheBinden() {
  var q = document.getElementById("q"), ul = document.getElementById("vorschlaege"), aktiv = -1, items = [];
  function zu() { ul.hidden = true; q.setAttribute("aria-expanded", "false"); aktiv = -1; }
  function zeige() {
    var t = q.value.trim().toLowerCase();
    if (t.length < 3) { zu(); return; }
    /* Jede Art bekommt ihren Anteil, damit viele passende Loipen Gebiete und Orte nicht verdraengen */
    var geb = [], lps = [], orte = [];
    alleGebiete().forEach(function (g) { if (g.name.toLowerCase().indexOf(t) >= 0) geb.push({art: "Gebiet", name: g.name, ziel: "#/gebiet/" + g.slug}); });
    alleLoipen().forEach(function (l) { if (l.name.toLowerCase().indexOf(t) >= 0 && lps.length < 12) lps.push({art: "Loipe", name: l.name, extra: l.gebiet.name, ziel: "#/loipe/" + l.id}); });
    S.orte.forEach(function (o) { if (o.name.toLowerCase().indexOf(t) >= 0) orte.push({art: "Ort", name: o.name, ziel: "#/loipen?ort=" + encodeURIComponent(o.name) + "&sort=entfernung", ort: o}); });
    /* 5: Gebiete ohne eigene Loipe (z. B. Tegernsee) sind trotzdem Orte, um die herum man suchen will */
    S.leere.forEach(function (g) { if (g.lat != null && g.name.toLowerCase().indexOf(t) >= 0 && !orte.some(function (o) { return o.name === g.name; })) orte.push({art: "Ort", name: g.name, ziel: "#/loipen?sort=entfernung", ort: {name: g.name, lat: g.lat, lon: g.lon, art: "ort"}}); });
    geb = geb.slice(0, 4); orte = orte.slice(0, 4);
    items = geb.concat(lps.slice(0, 12 - geb.length - orte.length), orte);
    liste(items.length ? "" : "Nichts gefunden");
  }
  /* Der letzte Eintrag sucht online, aber nur nach Klick oder Enter (Einwilligung, siehe Datenschutz) */
  function liste(hinweis, ohneOnline) {
    var wort = q.value.trim();
    if (!ohneOnline) items = items.concat([{art: "online", name: "Ort „" + wort + "“ suchen", online: wort}]);
    ul.innerHTML = (hinweis ? '<li role="option" aria-disabled="true">' + esc(hinweis) + "</li>" : "") + (items.length ? items.map(function (it, i) { return '<li role="option" id="v' + i + '" data-i="' + i + '"><span>' + esc(it.name) + (it.extra ? ' <small>' + esc(it.extra) + "</small>" : "") + "</span><small>" + it.art + "</small></li>"; }).join("") : "");
    ul.hidden = false; q.setAttribute("aria-expanded", "true"); aktiv = -1;
    ul.style.top = window.innerWidth <= 600 ? Math.round(q.getBoundingClientRect().bottom + 6) + "px" : "";  // am Handy unter dem Feld (U51 AK 2)
  }
  function online(wort) {
    items = []; liste("Suche läuft …", true);
    ortSucheOnline(wort).then(function (r) {
      if (q.value.trim() !== wort) return;
      items = r.map(function (o) { return {art: "Ort", name: o.name, extra: o.zusatz, ziel: "#/loipen?sort=entfernung", ort: o}; });
      liste(items.length ? "" : "Kein Ort gefunden", true);
    }, function () { if (q.value.trim() === wort) { items = []; liste("Ortssuche gerade nicht erreichbar"); } });
  }
  function wahl(i) {
    var it = items[i]; if (!it) return;
    if (it.online) { online(it.online); return; }
    zu(); q.value = "";
    if (it.ort) setzeOrt(it.ort);
    if (location.hash === it.ziel) route(); else location.hash = it.ziel;
  }
  q.addEventListener("input", zeige);
  window.addEventListener("hashchange", zu);  // Vorschlaege bleiben nicht beim Ansichtswechsel offen
  q.addEventListener("keydown", function (e) {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); aktiv = Math.max(0, Math.min(items.length - 1, aktiv + (e.key === "ArrowDown" ? 1 : -1))); ul.querySelectorAll("li[data-i]").forEach(function (li, i) { li.setAttribute("aria-selected", i === aktiv); if (i === aktiv) li.scrollIntoView({block: "nearest"}); }); q.setAttribute("aria-activedescendant", "v" + aktiv); }
    else if (e.key === "Enter") { e.preventDefault(); wahl(aktiv >= 0 ? aktiv : 0); }
    else if (e.key === "Escape") zu();
  });
  ul.addEventListener("mousedown", function (e) { var li = e.target.closest("li[data-i]"); if (li) { e.preventDefault(); wahl(+li.dataset.i); } });
  q.addEventListener("blur", function () { setTimeout(zu, 120); });
}
function ortDialog(von) {
  var ausloeser = von && von.nodeType === 1 ? von : document.getElementById("ort");
  /* 30: nach dem Schliessen steht der Fokus wieder dort, wo er war */
  function schliessen() { d.hidden = true; var z = document.body.contains(ausloeser) ? ausloeser : document.getElementById("ort"); z.focus({preventScroll: true}); }
  var d = document.getElementById("ortwahl");
  var optionen = S.orte.concat(alleGebiete().filter(function (g) { return g.lat != null; }).map(function (g) { return {name: g.name, lat: g.lat, lon: g.lon, zusatz: g.region_name}; }));
  var gesehen = {}; optionen = optionen.filter(function (o) { if (gesehen[o.name]) return false; gesehen[o.name] = 1; return true; }).sort(function (a, b) { return a.name.localeCompare(b.name, "de"); });
  var treffer = [];
  var gpsText = gpsMoeglich() ? "Mein Standort verwenden" : "Mein Standort (nur über https)";
  d.innerHTML = '<div class="box"><h2 style="margin-top:0">Standort wählen</h2>' +
    '<button type="button" class="o gps" id="geo"' + (gpsMoeglich() ? "" : ' aria-describedby="geo-info"') + '><span>' + gpsText + '</span><span aria-hidden="true">⌖</span></button>' +
    '<p class="fine" id="geo-info" role="status">' + (gpsMoeglich() ? "" : "Der Browser gibt den Standort nur auf sicheren Seiten (https) frei. Suche deinen Ort einfach unten.") + "</p>" +
    '<form id="ortsuche" class="ortsuche" role="search"><label class="vh" for="ortq">Ort oder Postleitzahl</label><input id="ortq" type="search" autocomplete="off" placeholder="Ort oder PLZ, z. B. Holzkirchen"><button type="submit" class="btn">Suchen</button></form>' +
    '<div id="ortliste" role="listbox" aria-label="Orte"></div><p><button type="button" class="btn" id="zu">Schließen</button></p></div>';
  d.hidden = false;
  var ein = d.querySelector("#ortq"), liste = d.querySelector("#ortliste"), info = d.querySelector("#geo-info");
  function zeichne(online, hinweis) {
    var t = ein.value.trim().toLowerCase();
    var lokal = optionen.filter(function (o) { return !t || o.name.toLowerCase().indexOf(t) >= 0; });
    treffer = lokal.concat(online || []);
    liste.innerHTML = (hinweis ? '<p class="fine">' + esc(hinweis) + "</p>" : "") + (treffer.length ? treffer.map(function (o, i) {
      return '<button type="button" class="o" role="option" data-i="' + i + '"><span>' + esc(o.name) + (o.zusatz ? ' <small class="fine">' + esc(o.zusatz) + "</small>" : "") + "</span>" + (i >= lokal.length ? '<small class="fine">Online</small>' : "") + "</button>";
    }).join("") : '<p class="fine">Kein bekannter Ort. Mit „Suchen“ wird online gesucht.</p>');
    liste.querySelectorAll("button.o[data-i]").forEach(function (b) { b.onclick = function () { var o = treffer[+b.dataset.i]; setzeOrt({name: o.name, lat: o.lat, lon: o.lon, art: "ort"}); route(); schliessen(); }; });
  }
  zeichne();
  ein.addEventListener("input", function () { zeichne(); });
  d.querySelector("#ortsuche").onsubmit = function (e) {
    e.preventDefault();
    var t = ein.value.trim();
    if (t.length < 2) return;
    zeichne([], "Suche läuft …");
    ortSucheOnline(t).then(function (r) { zeichne(r, r.length ? "" : "Online nichts gefunden."); }, function () { zeichne([], "Online-Suche gerade nicht erreichbar, nur bekannte Orte."); });
  };
  ein.focus();
  d.querySelector("#zu").onclick = schliessen;
  d.onclick = function (e) { if (e.target === d) schliessen(); };
  d.onkeydown = function (e) { if (e.key === "Escape") schliessen(); };
  d.querySelector("#geo").onclick = function () {
    info.textContent = "Standort wird bestimmt …";
    gpsHolen(function (o) { setzeOrt(o); route(); schliessen(); }, function (grund) {
      info.textContent = GPS_TEXT[grund];
    });
  };
}

/* ---------- E-Mail-Abo und Meldungen (E-18, N5, N9) ---------- */
/* Die Formulare schicken an abo/*.php auf dem Webspace. Ohne Abo-Konfiguration (S.idx.abo) gibt es sie nicht. */
/* ---------- U7: Merkliste "Meine Loipen" (nur im Browser) ---------- */
var ABO_MAX = 20; /* wie ABO_MAX_ZIELE in abo/_kern.php */
var STERN = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/></svg>';
/* U57: Zusammengelegte Loipen (Dubletten) laufen auf die fuehrende Nummer um, damit nichts still verschwindet. */
var eigen = Object.prototype.hasOwnProperty;
function merkAufgeloest(id) {
  var e = S.idx && S.idx.ersetzt, n = 0;
  id = String(id);
  while (e && eigen.call(e, id) && n++ < 5) id = String(e[id]);  /* auch Ketten, aber ohne Endlosschleife */
  return id;
}
function merkliste() {
  var roh = speicher("merkliste");
  if (!Array.isArray(roh)) return [];
  var m = [];
  roh.forEach(function (x) { var id = merkAufgeloest(x); if (m.indexOf(id) < 0) m.push(id); });
  if (m.join(",") !== roh.map(String).join(",")) speicher("merkliste", m);
  return m;
}
function gemerkt(id) { return merkliste().indexOf(String(id)) >= 0; }
function merke(id, an) {
  var m = merkliste().filter(function (x) { return x !== String(id); });
  if (an) m.push(String(id));
  speicher("merkliste", m);
  if (an) dauerhaftSpeichern();
}
/* U57 AK 1: Browser bitten, die Merkliste nicht bei Speicherknappheit zu loeschen (Chrome, Edge, Firefox). */
function dauerhaftSpeichern() {
  try { if (navigator.storage && navigator.storage.persist) navigator.storage.persisted().then(function (ja) { if (!ja) return navigator.storage.persist(); }).catch(function () {}); } catch (e) {}
}
/* U57: Merkliste als Link. Er enthaelt nur die Loipen-Nummern; der Teil nach "#" geht nicht an den Server. */
var MERK_ID = /^[0-9]{1,12}$/;  /* Loipen-IDs sind Zahlen; schliesst auch "constructor" u. a. aus */
function merkIds(text) {
  var ids = [];
  String(text || "").split(",").forEach(function (x) { x = x.trim(); if (MERK_ID.test(x)) { x = merkAufgeloest(x); if (ids.indexOf(x) < 0) ids.push(x); } });
  return ids.slice(0, 500);
}
function merkLink(ids) { return location.origin + location.pathname + "#/meine?l=" + ids.join(","); }
function merkFehlend() { var da = Object.create(null); alleLoipen().forEach(function (l) { da[String(l.id)] = 1; }); return merkliste().filter(function (id) { return !da[id]; }); }
function merkKnopf(l) {
  var an = gemerkt(l.id);
  return '<button type="button" class="btn merken' + (an ? " an" : "") + '" data-merken="' + esc(l.id) + '" aria-pressed="' + an + '">' + STERN + "<span>" + (an ? "Gemerkt" : "Merken") + "</span></button>";
}
function meineLoipen() {
  var ids = merkliste();
  return ids.map(loipeNr).filter(Boolean);
}
function meineKurz() {
  var m = meineLoipen();
  if (!m.length) return "";
  return '<section class="meine glass" id="meine-kurz"><div class="kopf"><h2>Meine Loipen</h2><a class="fine" href="#/meine">Alle ' + m.length + " ansehen und benachrichtigen</a></div>" +
    m.slice(0, 6).map(function (l) { return '<a class="r" ' + lk(l) + '><span>' + esc(l.name) + '\u2002<span class="fine">' + esc(l.gebiet.name) + "</span></span>" + chip(l.status, l) + "</a>"; }).join("") + "</section>";
}
function seiteMeine(q) {
  q = q || {};
  if (q.l !== undefined && merkImport(q.l)) return;
  var m = meineLoipen(), fehlend = merkFehlend();
  var h = "<h1>Meine Loipen</h1>";
  if (S.merkHinweis) { h += '<p class="hinweis glass" id="meine-import-fertig">' + esc(S.merkHinweis) + "</p>"; S.merkHinweis = ""; }
  if (fehlend.length) h += '<p class="hinweis glass" id="meine-fehlen">' + (fehlend.length === 1 ? "Eine gemerkte Loipe gibt" : fehlend.length + " gemerkte Loipen gibt") +
    ' es in den aktuellen Daten nicht mehr, zum Beispiel weil die Quelle sie nicht mehr meldet. <button type="button" class="btn" id="meine-fehlen-weg">Aus der Liste entfernen</button></p>';
  if (!m.length) {
    view.innerHTML = h + '<p class="leer glass" id="meine-leer">Noch keine Loipe gemerkt. Öffne eine Loipe und tippe auf <b>Merken</b>. Die Liste bleibt in diesem Browser gespeichert, ohne Konto. Danach kannst du sie hier als Link sichern und auf andere Geräte mitnehmen.</p><p><a class="btn" href="#/loipen">Zur Liste aller Loipen</a></p>';
    merkFehlendKnopf();
    return;
  }
  h += '<p class="fine">Gespeichert nur in diesem Browser. ' + m.length + (m.length === 1 ? " Loipe" : " Loipen") + ".</p>" +
    '<div class="list" id="meine-liste">' + m.map(function (l) {
      return '<div class="mz">' + loipeKarte(l, true) + '<button type="button" class="btn weg" data-merken="' + esc(l.id) + '" aria-pressed="true" aria-label="' + esc(l.name) + ' nicht mehr merken">Entfernen</button></div>';
    }).join("") + "</div>";
  h += sichernBlock(m.map(function (l) { return String(l.id); }));
  if (S.idx.abo || S.idx.push) {
    h += '<h2 class="sec">Benachrichtigen, wenn sich etwas tut</h2>';
    if (S.idx.abo) h += aboFormular(m.map(function (l) { return "l:" + l.id; }), m.length === 1 ? "diese Loipe" : "eine deiner " + Math.min(m.length, ABO_MAX) + " Loipen") +
      (m.length > ABO_MAX ? '<p class="fine">Ein E-Mail-Abo umfasst höchstens ' + ABO_MAX + " Loipen, hier die ersten " + ABO_MAX + ".</p>" : "") +
      '<p class="fine" id="meine-abo-link">Jede Abo-Mail enthält den Link zu deinen Loipen. So holst du die Liste auch aus dem Postfach auf ein anderes Gerät.</p>';
    if (S.idx.push) h += pushBlock(m, null);
  }
  view.innerHTML = h;
  merkFehlendKnopf();
  sichernKnoepfe(m.map(function (l) { return String(l.id); }));
}
function merkFehlendKnopf() {
  var b = document.getElementById("meine-fehlen-weg");
  if (b) b.onclick = function () { var weg = merkFehlend(); speicher("merkliste", merkliste().filter(function (id) { return weg.indexOf(id) < 0; })); route(); };
}
/* U57 AK 3-5: Sichern als Link, Kopieren oder Teilen, Hinweis bei Aenderung seit dem letzten Sichern */
function sichernBlock(ids) {
  var link = merkLink(ids), alt = speicher("merkliste_gesichert");
  return '<section class="glass sichern" id="meine-sichern"><h2>Liste sichern oder aufs andere Gerät</h2>' +
    '<p class="fine">Der Link enthält nur die Nummern deiner Loipen, gespeichert wird nichts. Leg ihn als Lesezeichen ab oder schick ihn dir selbst. Wer den Link hat, sieht deine Liste.</p>' +
    (typeof alt === "string" && alt !== ids.join(",") ? '<p class="fine geaendert" id="meine-geaendert">Deine Liste hat sich seit dem letzten Sichern geändert. Sichere den neuen Link, sonst fehlen im alten Lesezeichen Loipen.</p>' : "") +
    (istIos() && !alsApp() ? '<p class="fine" id="meine-ios">Auf dem iPhone löscht Safari die Liste, wenn du die Seite 7 Tage nicht öffnest. Installiere Loipenblick als App oder sichere die Liste hier.</p>' : "") +
    '<input class="merklink" id="meine-link" readonly value="' + esc(link) + '" aria-label="Link zu deiner Merkliste">' +
    '<p class="knoepfe"><button type="button" class="btn prim" id="meine-kopieren">Link kopieren</button>' +
    (navigator.share ? '<button type="button" class="btn" id="meine-teilen">Teilen</button>' : "") + "</p></section>";
}
function sichernKnoepfe(ids) {
  var feld = document.getElementById("meine-link"), k = document.getElementById("meine-kopieren"), t = document.getElementById("meine-teilen");
  if (!feld) return;
  var gesichert = function () { speicher("merkliste_gesichert", ids.join(",")); var g = document.getElementById("meine-geaendert"); if (g) g.remove(); };
  feld.onfocus = function () { feld.select(); };
  k.onclick = function () {
    var fertig = function () { k.textContent = "Kopiert"; gesichert(); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(feld.value).then(fertig, function () { feld.select(); });
    else { feld.select(); try { if (document.execCommand("copy")) fertig(); } catch (e) {} }
  };
  if (t) t.onclick = function () { navigator.share({title: "Meine Loipen – Loipenblick", url: feld.value}).then(gesichert, function () {}); };
}
/* U57 AK 6: Ein Merklisten-Link fuehrt zusammen und fragt vorher; er ueberschreibt nie still. */
function merkImport(text) {
  var ids = merkIds(text), da = Object.create(null);
  alleLoipen().forEach(function (l) { da[String(l.id)] = l; });
  var bekannt = ids.filter(function (id) { return da[id]; }), meine = merkliste();
  var neu = bekannt.filter(function (id) { return meine.indexOf(id) < 0; }), weg = ids.length - bekannt.length;
  if (!neu.length) {
    S.merkHinweis = bekannt.length ? "Alle Loipen aus dem Link sind schon auf deiner Liste." : "Der Link enthält keine Loipe, die es in den aktuellen Daten gibt.";
    location.replace("#/meine");
    return true;
  }
  view.innerHTML = "<h1>Meine Loipen</h1>" + '<section class="glass import" id="meine-import"><h2>Loipen aus einem Link übernehmen</h2>' +
    "<p>Der Link enthält " + (bekannt.length === 1 ? "eine Loipe" : bekannt.length + " Loipen") + ", " + (neu.length === bekannt.length ? (neu.length === 1 ? "sie ist" : "alle sind") : neu.length === 1 ? "eine davon ist" : neu.length + " davon sind") + " noch nicht auf deiner Liste." +
    (weg ? " " + (weg === 1 ? "Eine weitere gibt" : weg + " weitere gibt") + " es nicht mehr." : "") + "</p>" +
    '<ul class="importliste">' + neu.map(function (id) { var l = da[id]; return "<li>" + esc(l.name) + '\u2002<span class="fine">' + esc(l.gebiet.name) + "</span></li>"; }).join("") + "</ul>" +
    '<p class="knoepfe"><button type="button" class="btn prim" id="import-ja">Zu meiner Liste hinzufügen</button><a class="btn" href="#/meine" id="import-nein">Nicht übernehmen</a></p>' +
    (meine.length ? '<p class="fine">Deine ' + (meine.length === 1 ? "gemerkte Loipe bleibt" : meine.length + " gemerkten Loipen bleiben") + " erhalten.</p>" : "") + "</section>";
  document.getElementById("import-nein").onclick = function (ev) { ev.preventDefault(); location.replace("#/meine"); };
  document.getElementById("import-ja").onclick = function () {
    speicher("merkliste", merkliste().concat(neu));
    dauerhaftSpeichern();
    S.merkHinweis = (neu.length === 1 ? "Eine Loipe" : neu.length + " Loipen") + " aus dem Link hinzugefügt.";
    location.replace("#/meine");
  };
  return true;
}

/* ---------- N10: Push ohne Konto ueber ntfy-Themen ---------- */
function themaLoipe(l) { return S.idx.push.praefix + "-l" + l.id; }
function themaGebiet(g) { return (S.idx.push.praefix + "-g-" + String(g.slug).replace(/[^A-Za-z0-9_-]/g, "-")).slice(0, 64); }
function themaLink(t) { return safeUrl(S.idx.push.server) + "/" + encodeURIComponent(t); }
function themaZeile(t, text) {
  return '<li class="glass thema"><span><b>' + esc(text) + '</b><code>' + esc(t) + '</code></span><span class="knoepfe"><a class="btn prim" href="' + esc(themaLink(t)) + '" rel="noopener" target="_blank">In ntfy abonnieren</a><button type="button" class="btn" data-kopieren="' + esc(t) + '">Thema kopieren</button></span></li>';
}
function pushBlock(loipen, gebiet) {
  if (!S.idx.push) return "";
  var zeilen = loipen.map(function (l) { return themaZeile(themaLoipe(l), loipen.length === 1 && gebiet ? "Diese Loipe" : l.name); }).join("") +
    (gebiet ? themaZeile(themaGebiet(gebiet), "Alle Loipen in " + gebiet.name) : "");
  return '<details class="glass formular" id="push"><summary>Per Push aufs Handy, ohne Konto</summary><div class="inhalt">' +
    '<p class="fine">Installiere die kostenlose App <b>ntfy</b> (Android oder iPhone) und abonniere das Thema. Du bekommst eine Nachricht, wenn eine Loipe öffnet, frisch gespurt wird oder schließt, höchstens eine je Aktualisierung. In der App: Plus antippen, Thema einfügen, fertig.</p>' +
    '<ul class="plain themen">' + zeilen + "</ul>" +
    '<p class="fine">Erst der Link oder die App verbindet dich mit ntfy; die Seite selbst lädt nichts von dort. Abmelden: Thema in der App löschen. Siehe <a href="datenschutz.html">Datenschutzerklärung</a>.</p></div></details>';
}
function merkenBinden() {
  view.addEventListener("click", function (ev) {
    var t = ev.target.closest ? ev.target.closest("button[data-merken],button[data-kopieren]") : null;
    if (!t) return;
    if (t.dataset.kopieren) {
      var fertig = function () { t.textContent = "Kopiert"; };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t.dataset.kopieren).then(fertig, function () {});
      else { var r = document.createRange(); r.selectNodeContents(t.parentNode.parentNode.querySelector("code")); var sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); }
      return;
    }
    var id = t.dataset.merken, an = !gemerkt(id);
    merke(id, an);
    if (pfad(location.hash) === "/meine") { route(); return; }
    t.classList.toggle("an", an); t.setAttribute("aria-pressed", String(an));
    var sp = t.querySelector("span"); if (sp) sp.textContent = an ? "Gemerkt" : "Merken";
    if (t.classList.contains("stern")) t.setAttribute("aria-label", (an ? "Nicht mehr merken: " : "Merken: ") + (t.getAttribute("aria-label") || "").replace(/^[^:]*: /, ""));
  });
}

var HONIG = '<label class="vh" aria-hidden="true">Webseite <input name="webseite" tabindex="-1" autocomplete="off"></label>';
function aboFormular(ziel, was) {
  if (!S.idx.abo) return "";
  var ziele = [].concat(ziel).slice(0, ABO_MAX);
  var art = function (wert, text, an) { return '<label class="wahl"><input type="checkbox" name="ereignis[]" value="' + wert + '"' + (an ? " checked" : "") + "> " + text + "</label>"; };
  return '<details class="glass formular" id="abo"><summary>Per E-Mail benachrichtigen</summary>' +
    '<form method="post" action="abo/anmelden.php" data-formular="abo">' + ziele.map(function (z) { return '<input type="hidden" name="ziel[]" value="' + esc(z) + '">'; }).join("") +
    '<p class="fine">Wir schicken dir eine Mail, wenn ' + esc(was) + ":</p>" +
    '<div class="wahlen">' + art("oeffnet", "öffnet", true) + art("frisch_gespurt", "frisch gespurt wird", true) + art("schliesst", "schließt", false) + "</div>" +
    '<label class="feld">E-Mail-Adresse<input type="email" name="email" required autocomplete="email" maxlength="254" placeholder="du@beispiel.de"></label>' + HONIG +
    '<label class="wahl einw"><input type="checkbox" name="einwilligung" value="ja" required> <span>Ich möchte diese Benachrichtigungen per E-Mail. Ich bekomme zuerst eine Mail zum Bestätigen und kann mich mit dem Link in jeder Mail wieder abmelden. Details in der <a href="datenschutz.html">Datenschutzerklärung</a>.</span></label>' +
    '<button class="btn prim" type="submit">Abo anfragen</button><p class="antwort" role="status" aria-live="polite"></p></form></details>';
}
function meldeFormular(l) {
  if (!S.idx.abo) return "";
  var art = function (wert, text) { return '<label class="wahl"><input type="radio" name="art" value="' + wert + '" required> ' + text + "</label>"; };
  return '<details class="glass formular" id="melden"><summary>Angabe falsch? Melden</summary>' +
    '<form method="post" action="abo/melden.php" data-formular="melden"><input type="hidden" name="ziel" value="l:' + esc(l.id) + '">' +
    '<p class="fine">Der Status kommt von ' + esc(l.quelle.name) + '. Deine Meldung geht an uns, wir prüfen sie und fragen bei Bedarf die Quelle. Der angezeigte Status ändert sich dadurch nicht sofort.</p>' +
    '<div class="wahlen">' + art("geschlossen", "Loipe ist in Wirklichkeit geschlossen") + art("offen", "Loipe ist in Wirklichkeit offen") + art("nicht_gespurt", "Loipe ist nicht gespurt") + art("daten", "Länge, Lage oder andere Angaben stimmen nicht") + art("sonstiges", "Sonstiges") + "</div>" +
    '<label class="feld">Was ist dir aufgefallen? (freiwillig)<textarea name="text" maxlength="500" rows="3" placeholder="z. B. seit gestern wegen Forstarbeiten gesperrt"></textarea></label>' +
    '<label class="feld">E-Mail für Rückfragen (freiwillig)<input type="email" name="email" autocomplete="email" maxlength="254"></label>' + HONIG +
    '<p class="fine">Mit dem Absenden gehen Loipe, Auswahl, Text und, falls angegeben, deine Adresse an den Betreiber. Siehe <a href="datenschutz.html">Datenschutzerklärung</a>.</p>' +
    '<button class="btn prim" type="submit">Meldung senden</button><p class="antwort" role="status" aria-live="polite"></p></form></details>';
}
function formulareBinden() {
  view.addEventListener("submit", function (ev) {
    var f = ev.target;
    if (!f.dataset || !f.dataset.formular || !window.fetch) return; // ohne fetch: normales Absenden, PHP zeigt eine Seite
    ev.preventDefault();
    var knopf = f.querySelector("button[type=submit]"), antwort = f.querySelector(".antwort");
    if (f.elements.dauer) f.elements.dauer.value = String(Date.now() - Number(f.dataset.start || 0));
    knopf.disabled = true; antwort.textContent = "Wird gesendet …"; antwort.className = "antwort";
    fetch(f.action, {method: "POST", body: new FormData(f), headers: {Accept: "application/json"}})
      .then(function (r) { return r.json(); })
      .then(function (d) {
        antwort.innerHTML = "<b>" + esc(d.titel) + "</b> " + esc(d.text);
        antwort.className = "antwort " + (d.ok ? "gut" : "schlecht");
        if (d.ok) f.querySelectorAll("input:not([type=hidden]),textarea,button").forEach(function (x) { x.disabled = true; });
        if (d.ok && d.meldung && f.dataset.formular === "langlauf") lmNeu(d.meldung);  /* M3 AK 1 */
        else if (!d.ok) knopf.disabled = false;
      })
      .catch(function () { antwort.textContent = "Das hat nicht geklappt. Bitte später noch einmal versuchen."; antwort.className = "antwort schlecht"; knopf.disabled = false; });
  });
  /* M2 AK 2: die Zeitsperre zaehlt ab dem Aufklappen des Meldeformulars */
  view.addEventListener("toggle", function (ev) {
    var f = ev.target.open && ev.target.querySelector && ev.target.querySelector("form[data-formular=langlauf]");
    if (f) f.dataset.start = String(Date.now());
  }, true);
  /* M1 AK 7: bei Mehrfachauswahl ist "required" nur so lange gesetzt, bis eine Auswahl getroffen ist */
  view.addEventListener("change", function (ev) {
    var g = ev.target.closest && ev.target.closest("fieldset[data-mehrfach]");
    if (!g) return;
    var boxen = g.querySelectorAll("input[type=checkbox]"), keine = !g.querySelector("input:checked");
    boxen.forEach(function (b) { b.required = keine; });
  });
  view.addEventListener("input", function (ev) {
    var t = ev.target, z = t.form && t.tagName === "TEXTAREA" && t.form.querySelector(".zaehl");
    if (z) z.textContent = (t.maxLength - t.value.length) + " Zeichen übrig";
  });
}

/* ---------- E-51: "Weißt du das?" (M14) ----------
   Ein kleiner Link nur dort, wo ein Wert fehlt; die Frage geht erst nach dem Antippen auf. Wonach gefragt wird, legt der
   Datenstand fest (l.fragen, Parkplatz x.frage). Auf die Seite kommt eine Antwort erst, wenn der Betreiber sie bestaetigt. */
var WISSEN = {
  schwierigkeit: ["Wie schwer ist die Loipe?", [["leicht", "leicht"], ["mittel", "mittel"], ["schwer", "schwer"]]],
  technik: ["Was wird hier gespurt?", [["klassisch", "klassisch"], ["skating", "Skating"], ["beides", "beides"]]],
  rundkurs: ["Führt die Loipe im Kreis zurück zum Start?", [["ja", "ja"], ["nein", "nein"]]],
  nachtloipe: ["Ist die Loipe abends beleuchtet?", [["ja", "ja"], ["nein", "nein"]]],
  laenge_km: ["Wie lang ist die Loipe?", []],
  parkgebuehr: ["Was kostet der Parkplatz am Tag?", [["kostenlos", "nichts"], ["kostet", "kostet etwas"]]],
  loipengebuehr: ["Was kostet die Loipe am Tag?", [["kostenlos", "nichts"], ["kostet", "kostet etwas"]]]
};
/* Ohne Zustand zeigen die Kacheln Klassisch und Skating die Technik nicht: dann steht die Angabe des Besuchers hier */
function technikVomBesucher(l) {
  var v = l.kern_von && l.kern_von.technik;
  if (!v || v.herkunft !== "besucher" || l.status_klassisch) return "";
  return '<span class="fine">Gespurt wird ' + (l.technik === "beides" ? "klassisch und Skating" : l.technik === "skating" ? "Skating" : "klassisch") + ". " + HERKUNFT.besucher + "</span>";
}
function wissenLink(l, feld, ort) {
  if (!l || !ort && !(l.fragen && l.fragen.indexOf(feld) >= 0)) return "";
  return '<button type="button" class="link wissen" data-wissen="' + feld + '" data-loipe="' + esc(l.id) + '" data-ort="' + esc(ort || "") + '" aria-expanded="false">Weißt du das?</button>';
}
function wissenForm(l, feld, ort) {
  /* OpenStreetMap sagt schon "kostenpflichtig": dann fehlt nur der Betrag */
  var nurBetrag = feld === "parkgebuehr" && (l.parken || []).some(function (x) { return x.frage === ort && x.frage_betrag; });
  var w = nurBetrag ? [WISSEN[feld][0], []] : WISSEN[feld], zahlFeld = nurBetrag || feld === "laenge_km" || w[1].length === 2 && w[1][1][0] === "kostet";
  var einheit = feld === "laenge_km" ? "km" : (/^(CH|LI)$/.test(l.gebiet.land) ? "CHF" : "€") + " pro Tag";
  return '<form method="post" action="abo/angabe.php" data-formular="wissen" data-start="' + Date.now() + '"><input type="hidden" name="ziel" value="l:' + esc(l.id) + '"><input type="hidden" name="feld" value="' + feld +
    '"><input type="hidden" name="ort" value="' + esc(ort) + '"><input type="hidden" name="dauer" value="0">' +
    (nurBetrag ? '<input type="hidden" name="wert" value="kostet">' : "") +
    '<fieldset class="lm-seg"><legend>' + w[0] + "</legend>" + w[1].map(function (x) { return '<label><input type="radio" name="wert" value="' + x[0] + '" required><span>' + x[1] + "</span></label>"; }).join("") +
    (zahlFeld ? '<label class="betrag' + (w[1].length ? "" : " immer") + '"><input type="text" inputmode="decimal" name="betrag"' + (w[1].length ? "" : " required") + ' maxlength="6" autocomplete="off" aria-label="' + (feld === "laenge_km" ? "Länge" : "Betrag, wenn du ihn weißt") + '"> ' + einheit + "</label>" : "") + "</fieldset>" + HONIG +
    '<p class="fine">Ohne Name. Wir schauen drüber, bevor es hier steht. <a href="datenschutz.html#wissen">Datenschutz</a></p>' +
    '<button class="btn" type="submit">Senden</button><p class="antwort" role="status" aria-live="polite"></p></form>';
}
document.addEventListener("click", function (e) {
  var b = e.target.closest && e.target.closest("[data-wissen]");
  if (!b) return;
  var war = b.getAttribute("aria-expanded") === "true", alt = document.getElementById("wissen");
  if (alt) alt.remove();
  document.querySelectorAll("[data-wissen][aria-expanded=true]").forEach(function (x) { x.setAttribute("aria-expanded", "false"); });
  var l = loipeNr(b.dataset.loipe);
  if (war || !l) return;
  var zeileEl = b.closest(".zeile"), box = document.createElement(zeileEl ? "li" : "div");
  box.id = "wissen"; box.className = "glass wissenbox";
  box.innerHTML = wissenForm(l, b.dataset.wissen, b.dataset.ort);
  if (zeileEl) zeileEl.after(box);
  else {  /* unter die Reihe, in der die Kachel steht, damit Frage und Kachel beisammen bleiben */
    var k = b.closest(".glass"), n = k;
    while (n.nextElementSibling && n.nextElementSibling.offsetTop === k.offsetTop) n = n.nextElementSibling;
    n.after(box);
  }
  b.setAttribute("aria-expanded", "true");
  box.querySelector("input:not([type=hidden])").focus({preventScroll: true});
  box.scrollIntoView({block: "nearest"});
});

/* ---------- E-46: Meldungen von Langlaeufern (M1, M3, M4, M6) ----------
   Die Meldungen kommen direkt vom eigenen Webspace (abo/meldungen.php), nicht aus dem statischen Datenstand,
   damit eine neue Meldung sofort sichtbar ist. Sie aendern nie den Status (M4). Liste und Formular sind
   eingeklappt (Stefan, 05.12.2026): zu sehen ist nur eine Zeile mit Anzahl und letzter Meldung. */
var LM = {
  wann: [["jetzt", "gerade eben"], ["heute", "heute früher"], ["gestern", "gestern"]],
  spur: [["frisch", "frisch gespurt"], ["aelter", "gespurt, älter"], ["keine", "nicht gespurt"]],
  schnee: [["griffig", "griffig"], ["pulvrig", "pulvrig"], ["eisig", "eisig"], ["sulzig", "sulzig"], ["abgefahren", "abgefahren"], ["steine", "Steine/Erde"]],
  technik: [["klassisch", "klassisch"], ["skating", "Skating"], ["beides", "klassisch und Skating"]],
  gruende: [["falsch", "Stimmt nicht"], ["person", "Nennt eine Person"], ["beleidigung", "Beleidigend"], ["werbung", "Werbung oder Spam"], ["sonstiges", "Sonstiges"]],
  icon: {
    griffig: '<path d="M3 15h18M6 12l2-4M11 12l2-4M16 12l2-4"/>',
    pulvrig: '<circle cx="7" cy="8" r="1.4"/><circle cx="13" cy="6" r="1.4"/><circle cx="17" cy="11" r="1.4"/><circle cx="9" cy="13" r="1.4"/><path d="M3 18h18"/>',
    eisig: '<path d="M3 16h18M5 16l4-6 3 3 3-5 4 8"/>',
    sulzig: '<path d="M3 15c3-2 5 2 9 0s6-2 9 0M3 19c3-2 5 2 9 0s6-2 9 0"/>',
    abgefahren: '<path d="M3 17h18M5 13h4M11 13h3M16 13h3"/>',
    steine: '<path d="M3 18h18"/><ellipse cx="8" cy="15" rx="3" ry="2"/><ellipse cx="15" cy="15.5" rx="2.4" ry="1.5"/>'
  },
  ziel: null, liste: [], stunden: 168, vorab: false, status: ""
};
function lmWort(art, wert) { var t = LM[art].filter(function (x) { return x[0] === wert; })[0]; return t ? t[1] : ""; }
/* M1 AK 7: Spur und Schnee koennen mehrere Werte haben, gespeichert kommagetrennt ("frisch,keine") */
function lmWerte(wert) { return String(wert || "").split(",").filter(Boolean); }
function lmWorte(art, wert, trenner) { return lmWerte(wert).map(function (w) { return lmWort(art, w); }).filter(Boolean).join(trenner || " + "); }
function lmIcon(w, gr) { return '<svg viewBox="0 0 24 24" width="' + gr + '" height="' + gr + '" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (LM.icon[w] || "") + "</svg>"; }
function lmTag(iso) {
  var d = Math.floor((jetztMs() - new Date(iso).getTime()) / 86400000);
  return d <= 1 ? "gestern" : "vor " + d + " Tagen";
}
function lmUhr(iso) { return new Date(iso).toLocaleTimeString("de-DE", {hour: "2-digit", minute: "2-digit"}); }
function lmPlatz(ziel, status) { return S.idx.meldungen ? '<div id="lm" data-ziel="' + esc(ziel) + '"' + (status ? ' data-status="' + esc(status) + '"' : "") + "></div>" : ""; }
function lmLaden() {
  var el = document.getElementById("lm");
  if (!el || !window.fetch) return;
  var ziel = el.dataset.ziel;
  LM.ziel = ziel; LM.liste = []; LM.status = el.dataset.status || "";
  fetch("abo/meldungen.php?ziel=" + encodeURIComponent(ziel), {headers: {Accept: "application/json"}})
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(function (d) {
      if (LM.ziel !== ziel || document.getElementById("lm") !== el) return;
      LM.liste = d.meldungen || []; LM.stunden = d.stunden || 168; LM.vorab = !!d.vorab;
      el.innerHTML = lmListeHtml() + lmFormular(ziel);
    })
    .catch(function () { /* M3 AK 6: Webspace nicht erreichbar oder Ziel unbekannt, dann fehlt der Bereich still */ });
}
function lmListeHtml() {
  var l = LM.liste, n = l.length;
  if (!n) return "";  /* M3 AK 5: ohne Meldung nur der Knopf */
  var gebiet = LM.ziel.indexOf("g:") === 0;
  var items = l.map(function (m) {
    var wo = gebiet ? (m.name || "") : m.ziel.indexOf("g:") === 0 ? "zum ganzen Gebiet" : "";
    var neu = jetztMs() - new Date(m.zeit).getTime() < 86400000;
    return '<li data-id="' + esc(m.id) + '"' + (neu ? ' class="lm-frisch"' : "") + '><div class="lm-uhr">' + esc(lmUhr(m.zeit)) + "<small>" + esc(neu ? alter(m.zeit) : lmTag(m.zeit)) + "</small></div><div>" +
      (neu ? '<p class="lm-neu">Frisch, letzte 24 Stunden</p>' : "") +
      (wo ? '<p class="lm-wo">' + esc(wo) + "</p>" : "") +
      '<div class="lm-tags">' + lmWerte(m.spur).map(function (w) { return '<span class="lm-tag s">' + esc(lmWort("spur", w)) + "</span>"; }).join("") +
      lmWerte(m.schnee).map(function (w) { return '<span class="lm-tag">' + lmIcon(w, 16) + esc(lmWort("schnee", w)) + "</span>"; }).join("") +
      (m.technik ? '<span class="lm-tag">' + esc(lmWort("technik", m.technik)) + "</span>" : "") +
      (m.wann !== "jetzt" ? '<span class="lm-tag w">war ' + esc(lmWort("wann", m.wann)) + " dort</span>" : "") + "</div>" +
      (m.text ? '<p class="lm-tx">' + esc(m.text) + "</p>" : m.text_offen ? '<p class="fine">Ein Text dazu wird noch geprüft.</p>' : "") + lmBeanstanden(m) + "</div></li>";
  }).join("");
  return '<details class="glass formular lm" id="lm-liste"><summary><span><span class="lm-titel">Von Langläufern gemeldet, nicht geprüft</span>' +
    '<span class="lm-kurz">' + n + (n === 1 ? " Meldung" : " Meldungen") + " · zuletzt " + esc(lmUhr(l[0].zeit) + " Uhr: " + lmWorte("spur", l[0].spur) + ", " + lmWorte("schnee", l[0].schnee)) + "</span></span></summary>" +
    '<div class="inhalt"><p class="fine">Eigene Beobachtungen von Besuchern, ' + lmDauer() + ' sichtbar, frische Meldungen (letzte 24 Stunden) sind hervorgehoben. Der Status oben kommt weiter nur von der Quelle.</p><ol class="lm-zeit">' + items + "</ol></div></details>";
}
function lmDauer() { return LM.stunden % 24 === 0 ? (LM.stunden / 24 === 1 ? "1 Tag" : LM.stunden / 24 + " Tage") : LM.stunden + " Stunden"; }
function lmBeanstanden(m) {
  return '<details class="lm-bean"><summary>beanstanden</summary><form method="post" action="abo/beanstanden.php" data-formular="beanstanden">' +
    '<input type="hidden" name="id" value="' + esc(m.id) + '"><p class="fine">Was verstößt gegen die <a href="hinweise.html#regeln-meldungen">Regeln</a>?</p>' +
    '<div class="wahlen">' + LM.gruende.map(function (g) { return '<label class="wahl"><input type="radio" name="grund" value="' + g[0] + '" required> ' + esc(g[1]) + "</label>"; }).join("") + "</div>" +
    '<label class="feld">Begründung (freiwillig)<textarea name="text" maxlength="200" rows="2"></textarea></label>' + HONIG +
    '<button class="btn" type="submit">Beanstandung senden</button><p class="antwort" role="status" aria-live="polite"></p></form></details>';
}
function lmFormular(ziel) {
  var seg = function (name, titel, werte, frei, mehrfach) {
    /* Mehrfachauswahl: Haekchen statt Punkt, mindestens eines Pflicht (M1 AK 7) */
    return '<fieldset class="lm-seg' + (mehrfach ? " lm-multi" : "") + '"' + (mehrfach ? ' data-mehrfach="1"' : "") + "><legend>" + titel + (mehrfach ? ' <small class="fine">(mehrere möglich)</small>' : "") + "</legend>" +
      werte.map(function (w) { return '<label><input type="' + (mehrfach ? "checkbox" : "radio") + '" name="' + name + (mehrfach ? "[]" : "") + '" value="' + w[0] + '"' + (frei ? "" : " required") + "><span>" + esc(w[1]) + "</span></label>"; }).join("") + "</fieldset>";
  };
  return '<details class="glass formular" id="lm-melden"><summary>Ich war heute da: Zustand melden</summary>' +
    (LM.status && LM.status !== "offen" && LM.status !== "eingeschraenkt" ? '<p class="fine">Die Quelle meldet diese Loipe als „' + esc(WORT[LM.status] || LM.status).toLowerCase() + '“. Warst du dort und es sieht anders aus, melde es trotzdem. Der Status oben ändert sich dadurch nicht, deine Meldung steht aber sichtbar dabei.</p>' : "") +
    '<form method="post" action="abo/meldung.php" data-formular="langlauf" data-start="' + Date.now() + '"><input type="hidden" name="ziel" value="' + esc(ziel) + '"><input type="hidden" name="dauer" value="0">' +
    seg("wann", "Wann warst du da?", LM.wann) + seg("spur", "Spur", LM.spur, false, true) + seg("technik", "Technik (freiwillig)", LM.technik, true) +
    '<fieldset class="lm-kach lm-multi" data-mehrfach="1"><legend>Schnee <small class="fine">(mehrere möglich)</small></legend>' + LM.schnee.map(function (w) { return '<label><input type="checkbox" name="schnee[]" value="' + w[0] + '" required>' + lmIcon(w[0], 22) + "<span>" + esc(w[1]) + "</span></label>"; }).join("") + "</fieldset>" +
    '<label class="feld">Was noch? (freiwillig)<textarea name="text" maxlength="200" rows="2" placeholder="z. B. oben Neuschnee, Abfahrt nach der Brücke eisig"></textarea><span class="fine zaehl">200 Zeichen übrig</span></label>' + HONIG +
    '<div class="lm-regeln"><label class="wahl einw"><input type="checkbox" name="regeln" value="1" required> <span>Ich halte die Regeln ein.</span></label>' +
    '<p class="fine">Nur was du selbst gesehen hast. Keine Namen oder Kennzeichen, keine Werbung und keine Links, nichts Beleidigendes. <a href="hinweise.html#regeln-meldungen">Alle Regeln</a></p></div>' +
    '<p class="fine">Ohne Name und Mailadresse. Deine Meldung ist sofort für alle sichtbar, ' + lmDauer() + " lang." + (LM.vorab ? " Ein Text erscheint erst, nachdem wir ihn geprüft haben." : "") + ' <a href="datenschutz.html#langlaeufer-meldungen">Datenschutz</a></p>' +
    '<button class="btn prim" type="submit">Meldung senden</button><p class="antwort" role="status" aria-live="polite"></p></form></details>';
}
function lmNeu(m) {
  var el = document.getElementById("lm");
  if (!el) return;
  LM.liste.unshift(m);
  var box = document.createElement("div");
  box.innerHTML = lmListeHtml();
  var liste = box.firstChild, alt = document.getElementById("lm-liste");
  liste.open = true;
  if (alt) alt.replaceWith(liste); else el.insertBefore(liste, el.firstChild);
}
/* Schnittstelle fuer weitere Seiten-Skripte (statistik.js), damit app.js klein bleibt */
var LB = window.LB = {S: S, view: view, esc: esc, zahl: zahl, holeJson: holeJson, gruppen: gruppen, queryStr: queryStr, seiten: {}, mache: mache, empfehlung: empfehlung, feldHtml: feldHtml};

/* ---------- U41: Offline-Hinweis ---------- */
function netzZeigen() {
  var el = document.getElementById("netz");
  if (!el || !S.idx) return;
  var offline = navigator.onLine === false;
  if (!offline && !S.ausCache) { el.hidden = true; return; }
  el.innerHTML = '<div class="wrap"><b>' + (offline ? "Offline." : "Keine Verbindung zum Server.") + "</b> Du siehst den gespeicherten Stand vom " +
    esc(datum(S.idx.erzeugt)) + (offline ? "." : '. <button type="button" class="link" id="netz-neu">Neu laden</button>') + "</div>";
  el.hidden = false;
  var neu = document.getElementById("netz-neu");
  if (neu) neu.addEventListener("click", function () { location.reload(); });
}
function netzBinden() {
  window.addEventListener("offline", netzZeigen);
  window.addEventListener("online", function () {
    // wieder Netz: frische Daten holen, wenn bisher der gespeicherte Stand zu sehen war
    if (S.ausCache) holeJson("daten.json").then(function (idx) { if (idx.erzeugt !== S.idx.erzeugt) location.reload(); else { S.ausCache = false; netzZeigen(); } }).catch(netzZeigen);
    else netzZeigen();
  });
  netzZeigen();
}

/* ---------- U40: Als App installieren ---------- */
var installAngebot = null;
function alsApp() { return (window.matchMedia && matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true; }
function istIos() { return /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1); }
var TEILEN = '<svg class="teilen" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12M7 8l5-5 5 5"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/></svg>';
/* Besucher-Auswertung 26.12.: Die meisten kommen vom Handy und zum ersten Mal; der Hinweis steht darum unter der Heute-Ansicht
   und nicht davor, sonst fuellt er den ersten Bildschirm. Ueber den Knopf in der Fusszeile (ausKnopf) steht er oben. */
function installHinweis(ausKnopf) {
  if (alsApp()) return "";
  if (!ausKnopf && (speicher("app_hinweis_aus") || 0) > Date.now()) return "";
  var text, knopf = "";
  if (installAngebot) {
    text = "Loipenblick als App auf den Startbildschirm legen: startet schneller und zeigt offline den letzten Stand.";
    knopf = '<button type="button" class="btn prim" id="app-install">Installieren</button>';
  } else if (istIos()) {
    text = "Als App auf den Home-Bildschirm: unten in Safari auf <b>Teilen</b> " + TEILEN + " tippen, dann <b>„Zum Home-Bildschirm“</b>.";
  } else if (ausKnopf) {
    text = "Im Browser-Menü (drei Punkte) auf <b>„App installieren“</b> oder <b>„Zum Startbildschirm hinzufügen“</b> tippen.";
  } else return "";
  return '<aside class="app-hinweis glass" id="app-hinweis" aria-label="Als App installieren"><p>' + text + "</p><div class=\"knoepfe\">" + knopf +
    '<button type="button" class="btn" id="app-spaeter">Nicht jetzt</button></div></aside>';
}
function installBinden() {
  var fk = document.getElementById("app-knopf");
  var zeigeKnopf = function () { if (fk) fk.hidden = alsApp() || !(installAngebot || istIos()); };
  window.addEventListener("beforeinstallprompt", function (ev) {
    ev.preventDefault(); installAngebot = ev; zeigeKnopf();
    if (!document.getElementById("app-hinweis") && (pfad(location.hash) || "/") === "/") { var h = installHinweis(false); if (h) view.insertAdjacentHTML("beforeend", h); }
  });
  window.addEventListener("appinstalled", function () { installAngebot = null; zeigeKnopf(); var h = document.getElementById("app-hinweis"); if (h) h.remove(); });
  if (fk) fk.addEventListener("click", function () {
    var alt = document.getElementById("app-hinweis"); if (alt) alt.remove();
    view.insertAdjacentHTML("afterbegin", installHinweis(true)); window.scrollTo(0, 0);
  });
  view.addEventListener("click", function (ev) {
    var t = ev.target.closest ? ev.target.closest("button") : null;
    if (!t) return;
    if (t.id === "app-spaeter") { speicher("app_hinweis_aus", Date.now() + 30 * 864e5); document.getElementById("app-hinweis").remove(); }
    if (t.id === "app-install" && installAngebot) {
      installAngebot.prompt();
      installAngebot.userChoice.then(function () { installAngebot = null; zeigeKnopf(); var h = document.getElementById("app-hinweis"); if (h) h.remove(); });
    }
  });
  zeigeKnopf();
}

/* ---------- Routing ---------- */
/* Ein Fehler in einer Ansicht darf nicht still bleiben: sonst sieht ein Klick so aus, als passiere nichts */
function ansichtFehler(e) {
  if (window.console) console.error(e);
  view.innerHTML = '<p class="leer glass" id="ansicht-fehler">Diese Ansicht ließ sich nicht anzeigen (' + esc(e && e.message || e) + '). <button type="button" class="btn" id="neu-laden">Daten neu laden</button></p>';
  document.getElementById("neu-laden").addEventListener("click", function () { neuLaden(); });
}
/* Datenstand frisch halten: Die Seite bleibt am Handy oft stundenlang offen. Der Worker loescht bei jedem
   Lauf die Dateien des vorigen Stands; eine alte Seite fand dann ihre Streckendatei nicht mehr. */
var letztePruefung = Date.now();
function neuLaden() {
  S.strecken = {}; S.regionen = {};
  return laden().then(function () { standZeigen(); route(); }).catch(ansichtFehler);
}
function auffrischen() {
  letztePruefung = Date.now();
  return fetch("daten.json", {cache: "no-store"}).then(function (r) { return r.ok ? r.json() : null; }).then(function (idx) {
    if (idx && S.idx && idx.erzeugt !== S.idx.erzeugt) return neuLaden();
  }).catch(function () { /* offline: beim alten Stand bleiben */ });
}
function datenFehler(e) {
  if (window.console) console.warn("Daten nicht ladbar, prüfe neuen Stand", e);
  auffrischen();
}
function standZeigen() {
  spendenZeigen();
  /* 16: Zahlen fuer Neugierige stehen in der Fusszeile statt als Kacheln auf der Startseite (U51 AK 6: nur Quellen "ok") */
  var ok = S.idx.quellen.filter(function (x) { return x.status === "ok"; }).length, z = document.getElementById("zahlen");
  if (z) z.innerHTML = '<a href="#/loipen">' + S.idx.kennzahlen.loipen + ' Loipen im Blick</a> <a href="#/abdeckung">' + ok + " von " + S.idx.quellen.length + " Quellen in Ordnung</a>";
  document.getElementById("stand").textContent = "Stand der Daten: " + datum(S.idx.erzeugt) + " · Wetter: Deutscher Wetterdienst, Bright Sky, GeoSphere Austria" + (S.idx.image ? " · Version " + S.idx.image : "");
}
/* U46: Spendenlink nur, wenn das NAS eine Adresse liefert. Per DOM gebaut, nie als HTML-Text; nur https. */
function spendenZeigen() {
  var p = document.getElementById("spenden"), kopf = document.getElementById("spenden-kopf"), sp = S.idx && S.idx.spenden;
  var gueltig = !!(sp && typeof sp.url === "string" && sp.url.indexOf("https://") === 0);
  if (kopf) kopf.hidden = !gueltig; // Herz oben fuehrt zur Erklaerung auf der Hinweise-Seite, nicht direkt zum Anbieter
  if (!p) return;
  p.textContent = "";
  if (!gueltig) { p.hidden = true; return; }
  var a = document.createElement("a");
  a.href = sp.url;
  a.rel = "noopener noreferrer";
  a.textContent = "über " + sp.anbieter + " unterstützen";
  p.append("Loipenblick ist kostenlos und ohne Werbung. Wer mag, kann es ", a, ".");
  p.hidden = false;
}
/* M12: Weg zum Betreiber-Bereich. Fuer alle nur ein Link im Fuss; wer sich dort angemeldet hat, sieht oben eine Zeile mit den
   offenen Meldungen und den Besuchern von heute. Fuer andere Besucher geht keine Anfrage hinaus. */
function betreiberZeigen() {
  document.getElementById("betreiber").hidden = !S.idx.betreiber;
  var a = document.getElementById("betreiber-zeile"), token = "";
  try { token = localStorage.getItem("loipenblick-meldungen") || ""; } catch (e) {}
  if (!S.idx.betreiber || !token) { a.hidden = true; return; }
  if (!a.textContent) a.textContent = "Betreiber-Bereich";
  a.hidden = false;
  var f = new FormData(); f.append("aktion", "kurz"); f.append("token", token);
  fetch("abo/pruefen.php", {method: "POST", body: f, cache: "no-store"}).then(function (r) { return r.json(); }).then(function (d) {
    if (!d.ok) return;
    a.textContent = (d.offen ? d.offen + (d.offen === 1 ? " neue Meldung" : " neue Meldungen") : "Keine neuen Meldungen") +
      (d.besucher === null ? "" : ", heute " + Number(d.besucher).toLocaleString("de-DE") + " Besucher");
  }).catch(function () { /* offline: der Link bleibt */ });
}
/* B13: Seitenaufruf an den Besucherzaehler melden, ohne Cookie und ohne etwas zu speichern. Nur wenn der
   Webspace zaehlt (daten.json "zaehler"), nicht in der Beispielansicht, nicht fuer automatische Browser und
   nicht in Browsern, die die Auswertung ausgenommen hat. Filter und Sortierung zaehlen nicht als neuer Aufruf. */
var gezaehlt = null, eingestiegen = false;
function zaehlen(p) {
  if (!S.idx || !S.idx.zaehler || S.demo || p === gezaehlt || navigator.webdriver || !navigator.sendBeacon) return;
  zeitMelden(); ZEIT = null;
  gezaehlt = p;
  if (nichtZaehlen()) return;
  var seite = p === "/" ? "heute" : p.indexOf("/gebiet/") === 0 ? "gebiet" : p.indexOf("/loipe/") === 0 ? "loipe" : p.replace(/^\//, "");
  if (["heute", "karte", "loipen", "gebiet", "loipe", "statistik", "abdeckung", "meine"].indexOf(seite) < 0) seite = "sonst";
  var was = {s: seite};
  if (seite === "gebiet") was.g = entschluesseln(p.slice(8));
  if (seite === "loipe") was.l = entschluesseln(p.slice(7));
  var d = zaehlerDaten(was);
  if (!eingestiegen) {  /* nur beim ersten Aufruf je Seitenladen: woher (nur der Name der Seite) und welches Geraet */
    eingestiegen = true;
    var r = "", intern = false;
    try { var u = new URL(document.referrer); if (u.host === location.host) intern = true; else r = u.protocol.indexOf("http") === 0 ? u.hostname : "app"; } catch (e) {}
    if (!intern) d.append("e", "1"), d.append("r", r), d.append("d", alsApp() ? "app" : /ipad|tablet/i.test(navigator.userAgent) || (/android/i.test(navigator.userAgent) && !/mobile/i.test(navigator.userAgent)) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1) ? "tablet" : /mobi|iphone|android/i.test(navigator.userAgent) ? "handy" : "pc");
  }
  try { navigator.sendBeacon("zaehler/z.php", d); } catch (e) {}
  ZEIT = {was: was, ms: 0, summe: 0, seit: document.hidden ? null : performance.now(), neu: true};
}
function nichtZaehlen() { try { return localStorage.getItem("loipen_nicht_zaehlen") === "1"; } catch (e) { return false; } }
function zaehlerDaten(was) { var d = new FormData(); Object.keys(was).forEach(function (k) { d.append(k, was[k]); }); return d; }
/* B13 AK 9: wie lange die gezaehlte Ansicht zu sehen war. Die Zeit laeuft nur, solange das Fenster sichtbar ist, und endet zwei
   Minuten nach der letzten Eingabe. Gemeldet werden nur Sekunden, beim Wechsel der Ansicht und wenn die Seite verdeckt oder
   verlassen wird. Kommt sie wieder hervor, folgt eine weitere Meldung ohne "n", damit die Ansicht nur einmal zaehlt. */
var ZEIT = null, ZEIT_PAUSE = 120000, ZEIT_MAX = 900000;
function zeitTakt() {
  if (!ZEIT || ZEIT.seit === null) return;
  var jetzt = performance.now(), ms = Math.max(0, Math.min(jetzt - ZEIT.seit, ZEIT_PAUSE, ZEIT_MAX - ZEIT.summe));
  ZEIT.ms += ms; ZEIT.summe += ms; ZEIT.seit = jetzt;
}
function zeitMelden() {
  zeitTakt();
  if (!ZEIT || ZEIT.seit === null) return;
  ZEIT.seit = null;
  var s = Math.floor(ZEIT.ms / 1000);
  if ((!s && !ZEIT.neu) || nichtZaehlen()) return;
  var d = zaehlerDaten(ZEIT.was);
  d.append("t", s);
  if (ZEIT.neu) d.append("n", "1");
  ZEIT.ms -= s * 1000; ZEIT.neu = false;
  try { navigator.sendBeacon("zaehler/z.php", d); } catch (e) {}
}
function zeitWeiter() { if (document.hidden) zeitMelden(); else if (ZEIT && ZEIT.seit === null) ZEIT.seit = performance.now(); }
document.addEventListener("visibilitychange", zeitWeiter);
window.addEventListener("pageshow", zeitWeiter);
window.addEventListener("pagehide", zeitMelden);  /* Safari meldet beim Verlassen nicht immer visibilitychange */
["pointerdown", "pointermove", "keydown", "scroll"].forEach(function (e) { window.addEventListener(e, zeitTakt, {passive: true, capture: true}); });
var letzterPfad = null;
/* 30: Beim Neuzeichnen (Filter, nachgeladene Regionen) behaelt dasselbe Bedienelement den Fokus */
function fokusMerken() {
  var a = document.activeElement;
  if (!a || a === view || !view.contains(a)) return null;
  if (a.id) return "#" + CSS.escape(a.id);
  var th = a.closest("th[data-s]"); if (th) return 'th[data-s="' + th.dataset.s + '"] button';
  var k = ["k", "fk", "gk", "i"].filter(function (x) { return a.dataset[x] != null; })[0];
  if (k) return a.tagName.toLowerCase() + "[data-" + k + '="' + CSS.escape(a.dataset[k]) + '"]' + (a.dataset.v && a.textContent ? "|" + a.textContent.trim() : "");
  return a.getAttribute("href") ? 'a[href="' + CSS.escape(a.getAttribute("href")) + '"]' : null;
}
function fokusZurueck(wahl) {
  var t = wahl.split("|"), els; try { els = Array.prototype.slice.call(view.querySelectorAll(t[0])); } catch (e) { return; }
  var z = t[1] ? els.filter(function (e) { return e.textContent.trim() === t[1]; })[0] || els[0] : els[0];
  if (z) z.focus({preventScroll: true});
}
/* 7: Position je Adresse; ein schon besuchter Eintrag im Verlauf traegt eine Marke, daran ist "Zurueck" zu erkennen */
var POS = {}, aktHash = null;
try { history.scrollRestoration = "manual"; } catch (e) {}
window.addEventListener("scroll", function () { if (aktHash != null && aktHash === location.hash) POS[aktHash] = window.scrollY; }, {passive: true});
/* still: nachgeladene Regionen, die Ansicht bleibt fuer den Nutzer dieselbe */
function nahDa(p) {
  var t = p.split("/"), id = entschluesseln(t[2] || "");
  return t[1] === "loipe" ? !!loipeNr(id) : t[1] === "gebiet" ? alleGebiete().some(function (g) { return g.slug === id; }) : false;
}
function route(still) {
  still = still === true && !S.warten;
  var tippt = document.activeElement;
  if (still && tippt && view.contains(tippt) && /^(INPUT|SELECT|TEXTAREA)$/.test(tippt.tagName)) { tippt.addEventListener("blur", function () { setTimeout(function () { route(true); }, 0); }, {once: true}); return; }
  var q = parseQuery(location.hash), p = pfad(location.hash) || "/";
  if (still && /^\/(loipe|gebiet)\//.test(p)) return;
  var tab = p.indexOf("/karte") === 0 ? "karte" : p === "/statistik" || p === "/abdeckung" ? "entdecken" : p.indexOf("/loipen") === 0 || p === "/meine" || p.indexOf("/loipe/") === 0 || p.indexOf("/gebiet/") === 0 ? "loipen" : "heute";
  document.querySelectorAll(".tabs a").forEach(function (a) { if (a.dataset.tab === tab) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
  if (q.demo && S.idx.testversion && (q.demo === "1") !== S.demo) { location.reload(); return; }
  filterMerken(p, q);
  var bleibt = p === letzterPfad, fokus = fokusMerken(), y = window.scrollY, zurueck = !!(history.state && history.state.besucht);
  kartenAbbauen();
  S.warten = S.teil && brauchtAlles(location.hash) && !nahDa(p);
  if (S.warten) { aktHash = null; view.textContent = ""; window.scrollTo(0, 0); return; }
  S.still = still; view.classList.toggle("still", still);
  view.dataset.r = (+view.dataset.r || 0) + 1; // Zaehler: Tests warten damit auf das Neuzeichnen
  try {
    if (p === "/karte") seiteKarte(q);
    else if (p === "/loipen") seiteListe(q);
    else if (p === "/abdeckung") seiteAbdeckung();
    else if (p === "/meine") seiteMeine(q);
    else if (LB.seiten[p]) LB.seiten[p](q);  /* z. B. /statistik aus statistik.js */
    else if (p.indexOf("/gebiet/") === 0) seiteGebiet(entschluesseln(p.slice(8)));
    else if (p.indexOf("/loipe/") === 0) seiteLoipe(entschluesseln(p.slice(7)));
    else seiteHeute(q);
  } catch (e) { ansichtFehler(e); }
  if (p === "/" && (installAngebot || istIos()) && !alsApp() && !document.getElementById("app-hinweis")) { var ih = installHinweis(false); if (ih) view.insertAdjacentHTML("beforeend", ih); }
  /* Wechsel zu einer anderen Ansicht (auch zur Loipenansicht) beginnt oben, damit man die Daten sieht;
     nur ein erneutes Zeichnen derselben Loipe oder Karte behaelt die Position. */
  var neueLoipe = p.indexOf("/loipe/") === 0 && p !== letzterPfad;
  var erste = letzterPfad == null;
  letzterPfad = p;
  if (still) window.scrollTo(0, y);
  else if (zurueck) window.scrollTo(0, POS[location.hash] || 0);
  else if (neueLoipe || (p.indexOf("/loipe/") !== 0 && p !== "/karte")) window.scrollTo(0, 0);
  if (bleibt && fokus) fokusZurueck(fokus);
  else if (!erste && !bleibt && document.activeElement === document.body) view.focus({preventScroll: true});
  S.still = false; aktHash = location.hash;
  try { history.replaceState({besucht: 1}, ""); } catch (e) {}
  titelSetzen(p);
  zaehlen(p);
}
/* Wechselt das Fenster zwischen schmal, mittel und breit, zeichnet die Loipenseite neu */
if (window.matchMedia) ["(min-width:1400px)", "(min-width:980px)"].forEach(function (m) {
  var mq = window.matchMedia(m);
  if (mq.addEventListener) mq.addEventListener("change", function () { if (/^\/(loipen|karte)$/.test(pfad(location.hash))) route(); });
});
/* Links auf fremde Seiten (Touristeninfo, Quellen, Webcams ...) oeffnen in neuem Tab; unsere Seite bleibt offen. */
function externeLinks(wurzel) {
  (wurzel.querySelectorAll ? wurzel.querySelectorAll('a[href^="http"]') : []).forEach(function (a) {
    var h; try { h = new URL(a.href); } catch (e) { return; }
    if (h.origin === location.origin) return;
    a.target = "_blank"; a.rel = "noopener noreferrer";
  });
}
function externeLinksBeobachten() {
  externeLinks(document);
  new MutationObserver(function (m) { m.forEach(function (r) { r.addedNodes.forEach(function (n) { if (n.nodeType === 1) { if (n.matches && n.matches('a[href^="http"]')) externeLinks({querySelectorAll: function () { return [n]; }}); externeLinks(n); } }); }); })
    .observe(document.body, {childList: true, subtree: true});
}
var TITEL_BASIS = document.title;
function titelSetzen(p) {  // Tab- und Lesezeichentitel nennt die Ansicht
  var h = p !== "/" && view.querySelector("h1"), t = h && h.childNodes[0] ? h.childNodes[0].textContent.trim() : "";
  document.title = t ? t + " – Loipenblick" : TITEL_BASIS;
}

function start() {
  laden().then(function () {
    standZeigen();
    beschrifteOrt(); sucheBinden();
    document.getElementById("ort").addEventListener("click", function () { ortDialog(); });
    document.querySelector(".skip").addEventListener("click", function (e) { e.preventDefault(); view.focus(); view.scrollIntoView(); });  // 29: "#view" waere sonst eine Ansicht
    var dk = document.getElementById("demo-knopf");
    dk.hidden = !S.demo; /* Einstieg nur noch per ?demo=1; der Knopf erscheint nur, um die Beispielansicht zu beenden */
    dk.textContent = "Beispielansicht beenden";
    dk.addEventListener("click", function () { try { if (S.demo) sessionStorage.removeItem("demo"); else sessionStorage.setItem("demo", "1"); } catch (e) {} location.reload(); });
    externeLinksBeobachten();
    window.addEventListener("hashchange", route);
    document.addEventListener("visibilitychange", function () { if (!document.hidden && Date.now() - letztePruefung > 10 * 60000) { auffrischen(); betreiberZeigen(); } });
    formulareBinden(); merkenBinden();
    installBinden(); netzBinden(); betreiberZeigen();
    route();
    gpsBeimStart(parseQuery(location.hash));
    /* Suchfeld der statischen Seiten (/<gebiet>/<loipe>/): "./?suche=Text" fuellt das Feld und zeigt die Vorschlaege */
    var such = /[?&]suche=([^&#]*)/.exec(location.search);
    if (such) { var qf = document.getElementById("q"); qf.value = entschluesseln(such[1].replace(/\+/g, " ")); qf.dispatchEvent(new Event("input")); qf.focus(); }
    if ("serviceWorker" in navigator && location.protocol.indexOf("http") === 0) navigator.serviceWorker.register("sw.js").catch(function () {});
  }).catch(function (e) {
    view.innerHTML = '<p class="leer glass">Die Daten konnten nicht geladen werden (' + esc(e.message) + "). Bitte später noch einmal versuchen.</p>";
  });
}
/* U54: Tal neu zeichnen, wenn sich die Fensterbreite deutlich aendert (nur Startseite) */
var talLetzt = window.innerWidth, talZeit = 0;
window.addEventListener("resize", function () {
  clearTimeout(talZeit);
  talZeit = setTimeout(function () {
    if (!view.querySelector(".sky") || Math.abs(window.innerWidth - talLetzt) < 60) return;
    talLetzt = window.innerWidth; route();
  }, 250);
});
start();
})();
