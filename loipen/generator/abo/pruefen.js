/* Betreiber-Bereich (E-49, E-50) mit drei Ansichten: Meldungen (M11), Besucher (M12) und Push an dieses Geraet (M13).
   Meldungen: Liste und Stapel zum Durchgehen.
   Nach links wischen loescht, nach rechts behaelt, "Zurück" nimmt die letzten Entscheidungen Schritt fuer Schritt zurueck.
   Am Rechner dasselbe mit Knoepfen oder den Pfeiltasten. Texte von Besuchern kommen nur ueber textContent in die Seite. */
(function () {
  "use strict";
  var MERK = "loipenblick-meldungen", PUSH = "loipenblick-push", NICHT_ZAEHLEN = "loipen_nicht_zaehlen", WEIT = 90;
  var view = document.getElementById("view"), ansage = document.getElementById("ansage"), raus = document.getElementById("abmelden"), bereiche = document.getElementById("bereiche");
  var S = {token: lies(), alle: [], verlauf: [], filter: "alle", tage: 7, hinweisTage: 30, fehler: "", kette: Promise.resolve(), belegt: false, wartend: 0, veraltet: false, ladeFehler: "",
    monat: "", zahlen: null, push: null, pushFehler: ""};
  var FILTER = [["alle", "Alle"], ["langlauf", "Von Langläufern"], ["hinweis", "Angabe falsch"], ["angabe", "Weißt du das?"], ["geloescht", "Gelöscht"]];
  var ICON = {
    loeschen: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13", behalten: "M5 12.5l4.5 4.5L19 7.5", zurueck: "M9 7L4 12l5 5M4 12h10a5 5 0 0 1 5 5v1"
  };

  function hole(k) { try { return localStorage.getItem(k) || ""; } catch (e) { return ""; } }
  function setze(k, w) { try { if (w) localStorage.setItem(k, w); else localStorage.removeItem(k); } catch (e) { /* nur fuer diesen Besuch */ } }
  function lies() { return hole(MERK); }
  function merke(t) { S.token = t; setze(MERK, t); }

  /* el("p", {class: "x"}, "Text" oder Kinder): alles Fremde wird Text, nie HTML */
  function el(name, werte, inhalt) {
    var e = document.createElement(name);
    Object.keys(werte || {}).forEach(function (k) {
      if (k === "onclick") e.addEventListener("click", werte[k]);
      else if (werte[k] === true) e.setAttribute(k, "");
      else if (werte[k] !== false && werte[k] != null) e.setAttribute(k, werte[k]);
    });
    (Array.isArray(inhalt) ? inhalt : [inhalt]).forEach(function (x) {
      if (x != null && x !== false) e.appendChild(typeof x === "object" ? x : document.createTextNode(x));
    });
    return e;
  }
  function icon(art) {
    var s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", ICON[art]); s.appendChild(p);
    return s;
  }
  function sende(daten) {
    var f = new FormData();
    Object.keys(daten).forEach(function (k) { f.append(k, daten[k]); });
    if (S.token) f.append("token", S.token);
    return fetch("pruefen.php", {method: "POST", body: f, headers: {Accept: "application/json"}, cache: "no-store"}).then(function (r) {
      return r.json().catch(function () { return {ok: false, text: "Der Webspace antwortet gerade nicht richtig."}; }).then(function (d) { d.status = r.status; return d; });
    }, function () { return {ok: false, status: 0, text: "Keine Verbindung zum Webspace."}; });
  }

  function offen(m) { return !m.geprueft && !m.geloescht; }
  function stapel() {  /* beanstandete zuerst, dann die neuesten */
    return S.alle.filter(offen).sort(function (a, b) {
      return ((b.gruende || []).length > 0) - ((a.gruende || []).length > 0) || (a.zeit < b.zeit ? 1 : a.zeit > b.zeit ? -1 : 0);
    });
  }
  function zeit(iso) {
    var d = new Date(iso), min = Math.max(0, Math.round((Date.now() - d) / 60000));
    var uhr = d.toLocaleTimeString("de-DE", {hour: "2-digit", minute: "2-digit"}) + " Uhr";
    if (min < 60) return "vor " + min + " Min.";
    if (d.toDateString() === new Date().toDateString()) return "heute, " + uhr;
    return d.toLocaleDateString("de-DE", {weekday: "short", day: "numeric", month: "numeric"}) + ", " + uhr;
  }
  function marken(m) {
    var t = m.sorte === "hinweis" ? [m.was] : m.sorte === "angabe" ? [m.was, m.ort, m.mal > 1 && m.mal + "-mal genannt"] : [m.spur, m.schnee, m.technik, m.wann === "gerade eben" ? "" : "war " + m.wann + " dort"];
    return el("div", {class: "marken"}, t.filter(Boolean).map(function (x) { return el("span", {class: "marke"}, x); }));
  }
  function stand(m) {
    if (m.geloescht) return ["weg", "gelöscht"];
    if (m.sorte === "langlauf" && !m.sichtbar) return ["warn", "beanstandet, ausgeblendet"];
    if (m.geprueft) return ["gut", "behalten"];
    return ["neu", "neu"];
  }
  function name(m) {
    return m.ziel.indexOf("l:") === 0 ? el("a", {href: "../#/loipe/" + encodeURIComponent(m.ziel.slice(2)), target: "_blank", rel: "noopener", draggable: "false"}, m.name) : m.name;
  }
  function lage(m) {
    if (m.sorte === "hinweis") return "Hinweis „Angabe falsch?“, nur für dich sichtbar." + (m.kontakt ? " Eine Adresse für Rückfragen steht in der Mail." : "");
    if (m.sorte === "angabe") return "Antwort auf „Weißt du das?“. Behalten zeigt den Wert nach dem nächsten Lauf des NAS auf der Seite.";
    if (!m.sichtbar) return "Zurzeit für Besucher ausgeblendet. Behalten zeigt sie wieder.";
    return m.text_wartet ? "Auswahl sichtbar, der Text wartet auf dich. Behalten zeigt ihn." : "Für alle Besucher sichtbar.";
  }
  function warnung(m) {
    var g = m.gruende || [];
    return g.length ? el("p", {class: "warnzeile"}, (g.length === 1 ? "Einmal" : g.length + "-mal") + " beanstandet: " + g.filter(function (x, i) { return g.indexOf(x) === i; }).join(", ")) : null;
  }

  /* ---------- Entscheiden ---------- */
  function finde(m) { return S.alle.filter(function (x) { return x.id === m.id; })[0]; }
  function ersetze(neu) { S.alle = S.alle.map(function (x) { return x.id === neu.id ? neu : x; }); }
  function kopie(m, werte) { var k = {}; Object.keys(m).forEach(function (s) { k[s] = m[s]; }); Object.keys(werte).forEach(function (s) { k[s] = werte[s]; }); return k; }

  /* Die Seite zeigt das Ergebnis sofort, die Anfragen gehen der Reihe nach hinaus. Klappt eine nicht, wird neu geladen. */
  function entscheide(m, aktion) {
    var anfrage = {aktion: aktion, sorte: m.sorte, id: m.id, gesehen: (m.gruende || []).length};
    S.fehler = "";
    S.wartend++;
    if (aktion === "zurueck") {
      S.verlauf = S.verlauf.filter(function (x) { return x.id !== m.id; });
      ersetze(kopie(m.davor || m, {davor: null}));
    } else {
      S.verlauf = S.verlauf.filter(function (x) { return x.id !== m.id; }).concat([{id: m.id}]);
      ersetze(kopie(m, aktion === "loeschen" ? {geloescht: true, sichtbar: false, davor: m}
        : {geprueft: true, geloescht: false, sichtbar: true, text_wartet: false, gruende: [], davor: m}));
    }
    ansage.textContent = m.name + (aktion === "loeschen" ? ": gelöscht" : aktion === "behalten" ? ": behalten" : ": zurückgeholt");
    zeichne();
    S.kette = S.kette.then(function () { return sende(anfrage); }).then(function (d) {
      S.wartend--;
      if (d.ok) {  /* nach frischem Laden kennt die Seite den Stand davor nicht, dann gilt der des Webspace */
        if (aktion === "zurueck" && !m.davor) { ersetze(d.meldung); zeichne(); }
        return S.veraltet ? lade() : null;
      }
      if (d.status === 401) { merke(""); anmeldung("Bitte melde dich neu an."); return; }
      S.verlauf = S.verlauf.filter(function (x) { return x.id !== m.id; });
      return lade(d.text);
    });
  }
  function zurueck() {
    var letzte = S.verlauf[S.verlauf.length - 1], m = letzte && finde(letzte);
    if (m && !S.belegt) entscheide(m, "zurueck");
  }
  /* Karte fliegt hinaus, danach zaehlt die Entscheidung */
  function wirf(aktion) {
    var m = stapel()[0], k = document.getElementById("karte");
    if (!m || !k || S.belegt) return;
    S.belegt = true;
    k.classList.remove("zurueckfedern");
    k.classList.add("fliegt");
    k.querySelector(".stempel." + aktion).style.opacity = 1;
    k.style.transform = "translateX(" + (aktion === "loeschen" ? "-" : "") + "110%) rotate(" + (aktion === "loeschen" ? -14 : 14) + "deg)";
    setTimeout(function () { S.belegt = false; entscheide(m, aktion); }, matchMedia("(prefers-reduced-motion:reduce)").matches ? 0 : 200);
  }
  function wischbar(k) {
    var x0 = null, y0 = 0, dx = 0, zieht = false;
    function los() { x0 = null; zieht = false; k.classList.remove("zieht"); }
    function heim() { los(); k.classList.add("zurueckfedern"); k.style.transform = ""; stempeln(0); }
    function stempeln(w) {
      k.querySelector(".stempel.behalten").style.opacity = Math.max(0, Math.min(1, w / WEIT));
      k.querySelector(".stempel.loeschen").style.opacity = Math.max(0, Math.min(1, -w / WEIT));
    }
    k.addEventListener("pointerdown", function (e) {
      if (S.belegt || !e.isPrimary || e.button > 0) return;
      x0 = e.clientX; y0 = e.clientY; dx = 0; k.classList.remove("zurueckfedern");
    });
    k.addEventListener("pointermove", function (e) {
      if (x0 === null || !e.isPrimary) return;
      dx = e.clientX - x0;
      if (!zieht && Math.abs(dx) > 8 && Math.abs(dx) > Math.abs(e.clientY - y0)) { zieht = true; k.setPointerCapture(e.pointerId); k.classList.add("zieht"); }
      if (zieht) { k.style.transform = "translateX(" + dx + "px) rotate(" + dx / 24 + "deg)"; stempeln(dx); }
    });
    k.addEventListener("pointerup", function () {
      if (x0 === null) return;
      var war = zieht, weit = dx;
      if (war && Math.abs(weit) >= WEIT) { los(); wirf(weit < 0 ? "loeschen" : "behalten"); } else heim();
      if (war) k.dataset.gezogen = "1";
      setTimeout(function () { delete k.dataset.gezogen; }, 0);
    });
    k.addEventListener("pointercancel", heim);
    k.addEventListener("click", function (e) { if (k.dataset.gezogen) e.preventDefault(); }, true);  /* Ziehen am Link oeffnet ihn nicht */
    k.addEventListener("dragstart", function (e) { e.preventDefault(); });
  }

  /* ---------- Zeichnen ---------- */
  function karte(m, vorn) {
    var k = el("article", {class: "karte" + (vorn ? "" : " hinten"), id: vorn ? "karte" : null, "data-id": m.id, "aria-hidden": vorn ? null : "true"}, [
      el("p", {class: "wann"}, zeit(m.zeit)),
      el("h3", {}, vorn ? name(m) : m.name),
      marken(m), warnung(m),
      el("p", {class: m.text ? "worte" : "worte fine"}, m.text || (m.sorte === "angabe" ? "" : "Ohne Text.")),
      el("p", {class: "unten"}, lage(m)),
      vorn && el("span", {class: "stempel behalten", "aria-hidden": "true"}, "Behalten"),
      vorn && el("span", {class: "stempel loeschen", "aria-hidden": "true"}, "Löschen")
    ]);
    if (vorn) wischbar(k);
    return k;
  }
  function knopf(aktion, text, tut, werte) {
    var w = {type: "button", class: "btn " + aktion, onclick: tut};
    Object.keys(werte || {}).forEach(function (k) { w[k] = werte[k]; });
    return el("button", w, [icon(aktion), el("span", {}, text)]);
  }
  function stapelTeil(offene) {
    return el("section", {class: "stapelteil", "aria-label": "Durchgehen"}, [
      el("div", {class: "stapel"}, offene.length
        ? [offene[1] && karte(offene[1], false), karte(offene[0], true)]
        : el("div", {class: "glass fertig"}, [el("b", {}, "Alles durchgesehen"), el("p", {class: "fine"}, "Neue Meldungen kommen als Push und stehen dann hier.")])),
      el("div", {class: "tasten"}, [
        knopf("loeschen", "Löschen", function () { wirf("loeschen"); }, {disabled: !offene.length}),
        knopf("zurueck", "Zurück", zurueck, {disabled: !S.verlauf.length}),
        knopf("behalten", "Behalten", function () { wirf("behalten"); }, {disabled: !offene.length})
      ]),
      el("p", {class: "fehlertext", role: "alert"}, S.fehler),
      el("p", {class: "fine nurwischen"}, "Nach links wischen löscht, nach rechts behält."),
      el("p", {class: "fine nurtasten"}, ["Tasten: ", el("kbd", {}, "←"), " löschen, ", el("kbd", {}, "→"), " behalten, ", el("kbd", {}, "Z"), " zurück."])
    ]);
  }
  function zeile(m) {
    var s = stand(m);
    return el("li", {"data-id": m.id, class: m.geloescht ? "geloescht" : null}, [
      el("div", {class: "zeilen-inhalt"}, [
        el("p", {class: "wer"}, name(m)), el("p", {class: "wann"}, zeit(m.zeit)),
        m.text && el("p", {class: "worte"}, m.text), warnung(m),
        el("div", {class: "marken"}, [el("span", {class: "marke " + s[0]}, s[1])].concat([].slice.call(marken(m).children)))
      ]),
      el("div", {class: "tun"}, m.geloescht
        ? el("button", {type: "button", class: "btn", onclick: function () { entscheide(m, "behalten"); }, "aria-label": "Zurückholen: " + m.name}, "Zurückholen")
        : [offen(m) && el("button", {type: "button", class: "btn", onclick: function () { entscheide(m, "behalten"); }, "aria-label": "Behalten: " + m.name}, "Behalten"),
           el("button", {type: "button", class: "btn", onclick: function () { entscheide(m, "loeschen"); }, "aria-label": "Löschen: " + m.name}, "Löschen")])
    ]);
  }
  function passt(m) { return S.filter === "geloescht" ? m.geloescht : S.filter === "alle" || m.sorte === S.filter; }
  function listenTeil() {
    var l = S.alle.filter(passt).sort(function (a, b) { return a.zeit < b.zeit ? 1 : a.zeit > b.zeit ? -1 : 0; });
    return el("section", {"aria-label": "Alle Meldungen"}, [
      el("h2", {}, "Alle Meldungen"),
      el("div", {class: "auswahl"}, FILTER.map(function (f) {
        var n = f[0] === "geloescht" ? S.alle.filter(function (m) { return m.geloescht; }).length : f[0] === "alle" ? S.alle.length : S.alle.filter(function (m) { return m.sorte === f[0]; }).length;
        return el("button", {type: "button", class: "btn", "data-filter": f[0], "aria-pressed": String(S.filter === f[0]), onclick: function () { S.filter = f[0]; zeichne(); }}, f[1] + " " + n);
      })),
      l.length ? el("ul", {class: "zeilen"}, l.map(zeile)) : el("p", {class: "fine"}, "Hier steht gerade nichts."),
      el("p", {class: "fine"}, "Langläufer-Meldungen verschwinden nach " + S.tage + " von selbst, Hinweise und Antworten nach " + S.hinweisTage + " Tagen. Gelöschtes lässt sich 24 Stunden lang zurückholen.")
    ]);
  }
  function ansicht() { var h = location.hash.slice(1); return h === "besucher" || h === "push" ? h : "meldungen"; }
  function zeichne() {
    var a = ansicht();
    raus.hidden = bereiche.hidden = false;
    [].forEach.call(bereiche.children, function (l) { if (l.hash === "#" + a) l.setAttribute("aria-current", "page"); else l.removeAttribute("aria-current"); });
    if (a === "besucher") view.replaceChildren.apply(view, besucherTeil().filter(Boolean));
    else if (a === "push") view.replaceChildren.apply(view, pushTeil());
    else zeichneMeldungen();
  }
  function zeichneMeldungen() {
    var aktiv = document.activeElement, fokus = aktiv && aktiv.dataset && aktiv.dataset.filter, offene = stapel();
    var reihe = aktiv && aktiv.closest && aktiv.closest(".zeilen li");
    var taste = aktiv && aktiv.closest && aktiv.closest(".tasten") && aktiv.className;
    view.replaceChildren(
      el("div", {class: "kopf"}, [el("h1", {}, "Meldungen"), el("p", {id: "anzahl"}, offene.length ? offene.length + " noch durchzusehen, " + S.alle.length + " insgesamt" : S.alle.length + " insgesamt")]),
      el("div", {class: "spalten"}, [stapelTeil(offene), listenTeil()]));
    var ziel = fokus ? view.querySelector('[data-filter="' + fokus + '"]') : reihe ? view.querySelector('.zeilen [data-id="' + reihe.dataset.id + '"] button') : taste ? view.querySelector(".tasten ." + taste.split(" ").pop()) : null;
    if (ziel) ziel.focus({preventScroll: true});
  }
  /* Eine Liste gilt nur, wenn keine Entscheidung unterwegs ist: Sonst kaeme eine geloeschte Meldung aus dem alten Stand
     zurueck in den Stapel. Dann laedt die letzte wartende Entscheidung neu (S.veraltet). */
  function lade(fehler) {
    S.ladeFehler = fehler || S.ladeFehler;
    S.veraltet = true;
    if (S.wartend) return Promise.resolve();
    return sende({aktion: "liste"}).then(function (d) {
      if (d.status === 401) { merke(""); anmeldung(""); return; }
      if (S.wartend) return;
      S.veraltet = false; fehler = S.ladeFehler; S.ladeFehler = "";
      if (!d.ok) { S.fehler = d.text; } else {
        S.alle = d.meldungen; S.fehler = fehler || "";
        S.tage = d.stunden % 24 ? d.stunden + " Stunden" : d.stunden / 24 + (d.stunden === 24 ? " Tag" : " Tagen"); S.hinweisTage = d.hinweis_tage;
      }
      zeichne();
    });
  }
  function anmeldung(text) {
    var feld = el("input", {type: "password", name: "passwort", autocomplete: "current-password", required: true});
    var antwort = el("p", {class: "fehlertext", role: "alert"}, text), knopfRein = el("button", {class: "btn prim", type: "submit"}, "Anmelden");
    var f = el("form", {class: "glass anmelden"}, [el("h1", {}, "Betreiber-Bereich"), el("label", {class: "feld"}, ["Passwort", feld]), knopfRein, antwort]);
    S.alle = []; S.verlauf = []; S.zahlen = null; S.push = null; raus.hidden = bereiche.hidden = true;
    f.addEventListener("submit", function (e) {
      e.preventDefault(); knopfRein.disabled = true; antwort.textContent = "";
      sende({aktion: "anmelden", passwort: feld.value}).then(function (d) {
        if (d.ok) { merke(d.token); setze(NICHT_ZAEHLEN, "1"); return los(); }  /* eigene Besuche zaehlen nicht mit (B13) */
        knopfRein.disabled = false; antwort.textContent = d.text; feld.select();
      });
    });
    view.replaceChildren(f); feld.focus();
  }

  /* ---------- Besucher (M12) ---------- */
  function n(x) { return x.toLocaleString("de-DE"); }
  function dauer(s) { return s === null || s === undefined ? "–" : Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") + " min"; }
  function kachel(w, text) { return el("div", {class: "stat glass"}, [el("b", {}, typeof w === "string" ? w : n(w)), el("span", {}, text)]); }
  function monatsname(m) { return new Date(m + "-15T12:00:00").toLocaleDateString("de-DE", {month: "long", year: "numeric"}); }
  function tabelle(kopf, zeilen, id) {
    return el("div", {class: "tabw"}, el("table", {class: "tab", id: id}, [
      el("thead", {}, el("tr", {}, kopf.map(function (k) { return el("th", {}, k); }))),
      el("tbody", {}, zeilen.map(function (z) { return el("tr", {}, z.map(function (x) { return el("td", {}, x); })); }))]));
  }
  function rangliste(titel, werte, spalte) {
    return el("section", {}, [el("h2", {}, titel), werte.length ? tabelle(["Name", spalte].concat(werte[0].length > 2 ? "Zeit im Schnitt" : []), werte.map(function (w) { return [w[0], n(w[1])].concat(w.length > 2 ? dauer(w[2]) : []); }))
      : el("p", {class: "fine"}, "Noch nichts gezählt.")]);
  }
  function balken(w, max) { var b = el("span", {class: "zbar"}); b.style.width = Math.round(100 * w / max) + "%"; return b; }
  function besucherTeil() {
    var z = S.zahlen, kopf = el("h1", {}, "Besucher");
    if (!z) { ladeZahlen(); return [kopf, el("p", {class: "fine", role: "status"}, "Zahlen werden geladen.")]; }
    if (!z.ok) return [kopf, el("p", {class: "fehlertext", role: "alert"}, z.text), el("button", {type: "button", class: "btn", onclick: function () { S.zahlen = null; zeichne(); }}, "Neu laden")];
    var wahl = el("select", {id: "monat"}, z.monate.map(function (m) { return el("option", {value: m, selected: m === z.monat}, monatsname(m)); }));
    wahl.addEventListener("change", function () { S.monat = wahl.value; ladeZahlen(); });
    var zr = z.zeitraum || "monat", namen = {heute: "heute", gestern: "gestern", "7tage": "in den letzten 7 Tagen", monat: "im Monat", gesamt: "insgesamt"};
    function datum(t) { return t.slice(8) + "." + t.slice(5, 7) + "." + t.slice(0, 4); }
    var zeitraeume = el("div", {class: "zeitraeume", role: "group", "aria-label": "Zeitraum"}, [["heute", "Heute"], ["gestern", "Gestern"], ["7tage", "7 Tage"], ["monat", "Monat"], ["gesamt", "Gesamt"]].map(function (a) {
      return el("button", {type: "button", class: "btn" + (a[0] === zr ? " an" : ""), "aria-pressed": String(a[0] === zr), id: "zr-" + a[0], onclick: function () { S.zeitraum = a[0]; ladeZahlen(); }}, a[1]);
    }));
    var max = Math.max.apply(null, z.tage.map(function (t) { return t[1]; }).concat(1)), aus = hole(NICHT_ZAEHLEN) === "1";
    return [kopf,
      el("div", {class: "stats zwei", id: "heute"}, [kachel(z.heute[0], "Besucher heute"), kachel(z.heute[1], "Aufrufe heute")]),
      zeitraeume,
      zr === "monat" && el("div", {class: "monatwahl"}, [el("label", {for: "monat"}, "Monat"), wahl]),
      el("div", {class: "stats vier", id: "summen"}, [kachel(z.besucher, "Besucher"), kachel(z.aufrufe, "Aufrufe"),
        kachel(z.tage.length ? Math.round(z.besucher / z.tage.length) : 0, z.tage.length > 1 ? "Besucher pro Tag" : "Besucher am Tag"),
        kachel(dauer(z.dauer), "Zeit je Seite im Schnitt")]),
      zr === "gesamt" && z.seit && el("p", {class: "fine", id: "seit"}, "Gezählt seit " + datum(z.seit) + (z.herkunft_ab && z.herkunft_ab !== z.seit ? ", Herkunft und Geräte ab " + datum(z.herkunft_ab) : "") +
        (z.dauer_ab ? ", Zeit je Seite ab " + datum(z.dauer_ab) : ", Zeit je Seite noch nicht gemessen") + ". Davor gibt es keine Zahlen."),
      zr === "gesamt" && z.verlauf.length > 0 && el("section", {}, [el("h2", {}, "Verlauf je Monat"), tabelle(["Monat", "Besucher", "Aufrufe", "Tage", ""], z.verlauf.slice().reverse().map(function (v) {
        return [monatsname(v[0]), n(v[1]), n(v[2]), n(v[3]), balken(v[1], Math.max.apply(null, z.verlauf.map(function (x) { return x[1]; }).concat(1)))];
      }), "verlauf")]),
      el("div", {class: "listen"}, [
        el("section", {}, [el("h2", {}, "Tage"), z.tage.length ? tabelle(["Tag", "Besucher", "Aufrufe", ""], z.tage.slice().reverse().map(function (t) {
          return [t[0].slice(8) + "." + t[0].slice(5, 7) + "." + (zr === "gesamt" ? t[0].slice(0, 4) : ""), n(t[1]), n(t[2]), balken(t[1], max)];
        }), "tage") : el("p", {class: "fine"}, "Es wurde noch nichts gezählt (" + namen[zr] + ").")]),
        rangliste("Woher sie kommen (" + namen[zr] + ")", z.listen.herkunft, "Einstiege"), rangliste("Geräte", z.listen.geraete, "Einstiege"),
        rangliste("Gebiete", z.listen.gebiete, "Aufrufe"), rangliste("Loipen", z.listen.loipen, "Aufrufe"), rangliste("Seiten", z.listen.seiten, "Aufrufe")]),
      el("p", {class: "fine"}, "Gezählt wird ohne Cookies. Wer an zwei Tagen kommt, zählt zweimal. Bots zählen nicht. Die Zeit läuft nur, solange die Seite zu sehen ist, höchstens zwei Minuten ohne Eingabe und 15 Minuten je Ansicht. Manche Browser melden sie beim Schließen nicht."),
      el("button", {type: "button", class: "btn", id: "export", onclick: function (e) { exportiere(e.currentTarget); }}, "Zahlen als CSV herunterladen"),
      schalter("mitzaehlen", "Meine Besuche auf diesem Gerät mitzählen", !aus, function () { setze(NICHT_ZAEHLEN, aus ? "" : "1"); zeichne(); })];
  }
  function csvZelle(x) { x = String(x == null ? "" : x); return /[;"\n]/.test(x) ? '"' + x.replace(/"/g, '""') + '"' : x; }
  /* Export (M12 AK 7): alle Zeilen des gewaehlten Zeitraums als CSV, nur Summen, nichts Persoenliches. */
  function exportiere(knopf) {
    var z = S.zahlen, zeitraum = z.zeitraum || "monat";
    knopf.disabled = true;
    sende({aktion: "besucher", monat: z.monat, zeitraum: zeitraum, alle: "1"}).then(function (d) {
      knopf.disabled = false;
      if (!d.ok) { knopf.textContent = "Export fehlgeschlagen, nochmal versuchen"; return; }
      var zeilen = [["Bereich", "Name", "Zahl", "Zeit im Schnitt (s)"], ["Zeitraum", zeitraum === "monat" ? d.monat : zeitraum, "", ""],
        ["Summe", "Besucher", d.besucher, ""], ["Summe", "Aufrufe", d.aufrufe, d.dauer]];
      (d.verlauf || []).forEach(function (v) { zeilen.push(["Monat", v[0], v[1], ""], ["Monat Aufrufe", v[0], v[2], ""]); });
      d.tage.forEach(function (t) { zeilen.push(["Tag", t[0], t[1], ""], ["Tag Aufrufe", t[0], t[2], ""]); });
      [["herkunft", "Herkunft"], ["geraete", "Gerät"], ["gebiete", "Gebiet"], ["loipen", "Loipe"], ["seiten", "Seite"]].forEach(function (f) {
        d.listen[f[0]].forEach(function (w) { zeilen.push([f[1], w[0], w[1], w.length > 2 && w[2] !== null ? w[2] : ""]); });
      });
      var a = el("a", {href: URL.createObjectURL(new Blob(["\ufeff" + zeilen.map(function (r) { return r.map(csvZelle).join(";"); }).join("\r\n")], {type: "text/csv;charset=utf-8"})),
        download: "besucher-" + (zeitraum === "monat" ? d.monat : zeitraum + "-" + new Date().toISOString().slice(0, 10)) + ".csv"});
      document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
    });
  }
  function ladeZahlen() {
    var monat = S.monat, zeitraum = S.zeitraum || "heute";
    sende({aktion: "besucher", monat: monat, zeitraum: zeitraum}).then(function (d) {
      if (d.status === 401) { merke(""); anmeldung("Bitte melde dich neu an."); return; }
      if (monat !== S.monat || zeitraum !== (S.zeitraum || "heute") || raus.hidden) return;
      S.zahlen = d;
      if (ansicht() === "besucher") { zeichne(); var f = (S.zeitraum || monat) && document.getElementById(zeitraum === "monat" ? "monat" : "zr-" + zeitraum); if (f) f.focus({preventScroll: true}); }
    });
  }

  /* ---------- Push an dieses Geraet (M13) ---------- */
  function schalter(id, text, an, tut, unter) {
    return el("div", {class: "schalterzeile"}, [
      el("div", {}, [el("b", {id: id + "-name"}, text), unter && el("p", {class: "fine"}, unter)]),
      el("button", {type: "button", class: "schalter", role: "switch", id: id, "aria-checked": String(!!an), "aria-labelledby": id + "-name", onclick: tut}, el("span", {}, an ? "an" : "aus"))]);
  }
  function kannPush() { return "serviceWorker" in navigator && "PushManager" in window && "Notification" in window; }
  function bytes(b64) {
    var roh = atob(b64.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((b64.length + 3) % 4)), b = new Uint8Array(roh.length);
    for (var i = 0; i < roh.length; i++) b[i] = roh.charCodeAt(i);
    return b;
  }
  /* Die App hat den Service Worker der Seite; ohne ihn (Seite noch nie geoeffnet) wird er hier eingerichtet */
  function dienst() {
    return Promise.race([navigator.serviceWorker.register("../sw.js").then(function () { return navigator.serviceWorker.ready; }),
      new Promise(function (ok, nein) { setTimeout(function () { nein(new Error("Die App ist hier noch nicht fertig eingerichtet. Öffne einmal die Startseite und versuche es noch einmal.")); }, 8000); })]);
  }
  function abo() { return kannPush() ? dienst().then(function (r) { return r.pushManager.getSubscription(); }).catch(function () { return null; }) : Promise.resolve(null); }
  function aboDaten(aktion, a) { var j = a.toJSON(); return {aktion: aktion, url: a.endpoint, p: j.keys.p256dh, a: j.keys.auth}; }
  function pushStand(d, fehler) {
    if (d.status === 401) { merke(""); anmeldung("Bitte melde dich neu an."); return; }
    if (d.ok) S.push = d;
    S.pushFehler = d.ok ? fehler || "" : d.text;
    if (ansicht() === "push" && !raus.hidden) zeichne();
    return d;
  }
  /* Browser tauschen die Adresse beim Push-Dienst ab und zu aus. Ist Push hier eingeschaltet, meldet die Seite sie bei jedem Start neu */
  function pushAuffrischen() {
    if (!kannPush() || !hole(PUSH) || Notification.permission !== "granted") return Promise.resolve();
    return Promise.all([abo(), sende({aktion: "push"})]).then(function (x) {
      var a = x[0], k = a && a.options && a.options.applicationServerKey;
      if (!x[1].ok) return;
      /* ohne Abo oder mit einem Abo zu einem alten Schluessel des Webspace: neu einrichten */
      if (!a || (k && String(new Uint8Array(k)) !== String(bytes(x[1].schluessel)))) return pushAn();
      return sende(aboDaten("push_an", a)).then(function (d) { return pushStand(d); });
    });
  }
  function ladePush() { return abo().then(function (a) { return sende({aktion: "push", url: a ? a.endpoint : ""}); }).then(function (d) { return pushStand(d); }); }
  function pushAn() {
    /* zuerst fragen: Safari erlaubt die Frage nur direkt nach dem Tippen */
    return Notification.requestPermission().then(function (erlaubt) {
      if (erlaubt !== "granted") throw new Error("Mitteilungen sind für diese Seite gesperrt. Erlaube sie in den Einstellungen des Geräts oder Browsers.");
      return Promise.all([sende({aktion: "push"}), dienst()]);
    }).then(function (x) {
      if (!x[0].ok) return x[0];
      var pm = x[1].pushManager;
      return pm.getSubscription().then(function (alt) { return alt && alt.unsubscribe(); })
        .then(function () { return pm.subscribe({userVisibleOnly: true, applicationServerKey: bytes(x[0].schluessel)}); })
        .then(function (a) { return sende(aboDaten("push_an", a)); });
    }).then(function (d) { if (d.ok) setze(PUSH, "1"); return pushStand(d); }).catch(function (e) {
      S.pushFehler = e.name === "Error" ? e.message : "Der Browser konnte Push nicht einrichten (" + e.name + ").";
      if (ansicht() === "push" && !raus.hidden) zeichne();
    });
  }
  function pushAus() {
    setze(PUSH, "");
    return abo().then(function (a) {
      if (!a) return ladePush();
      return sende({aktion: "push_aus", url: a.endpoint}).then(function (d) { return a.unsubscribe().catch(function () {}).then(function () { return pushStand(d); }); });
    });
  }
  function einmal(f) { return function (e) { var b = e.currentTarget; if (b.disabled) return; b.disabled = true; Promise.resolve(f()).then(function () { b.disabled = false; }); }; }
  function pushTeil() {
    var p = S.push, kopf = el("h1", {}, "Push"), ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    if (!p) { if (!S.pushFehler) ladePush(); return [kopf, el("p", {class: S.pushFehler ? "fehlertext" : "fine", role: "status"}, S.pushFehler || "Einstellungen werden geladen.")]; }
    return [kopf, el("div", {class: "einstellungen"}, [
      kannPush() ? schalter("push-hier", "Push auf diesem Gerät", p.an, einmal(p.an ? pushAus : pushAn), "Bei neuen Meldungen, Beanstandungen und Hinweisen „Angabe falsch?“. Der Text ist verschlüsselt, nur dieses Gerät kann ihn lesen.")
        : el("p", {class: "hinweis glass", id: "push-geht-nicht"}, ios ? "Auf dem iPhone und iPad gibt es Push nur in der installierten App: in Safari auf Teilen tippen, dann „Zum Home-Bildschirm“, und dich dort anmelden." : "Dieser Browser kann keinen Push empfangen."),
      el("p", {class: "fehlertext", role: "alert"}, S.pushFehler),
      p.an && el("p", {}, el("button", {type: "button", class: "btn", id: "push-test", onclick: einmal(function () {
        return abo().then(function (a) { return sende({aktion: "push_test", url: a ? a.endpoint : ""}); }).then(function (d) { ansage.textContent = d.ok ? "Testnachricht verschickt" : d.text; return pushStand(d); });
      })}, "Testnachricht schicken")),
      p.ntfy !== null && schalter("push-ntfy", "Push über die ntfy-App", p.ntfy, einmal(function () { return sende({aktion: "push_ntfy", an: p.ntfy ? "0" : "1", url: ""}).then(function (d) { if (d.ok) d.an = p.an; return pushStand(d); }); }),
        "Der bisherige Weg. Ist beides an, kommt jede Meldung doppelt. Betriebsmeldungen vom NAS kommen immer über ntfy."),
      p.ntfy === false && !p.geraete && el("p", {class: "warnzeile", id: "push-stumm"}, "Alles aus: Neue Meldungen kommen jetzt gar nicht mehr als Push."),
      el("p", {class: "fine"}, (p.geraete === 0 ? "Push ist auf keinem Gerät eingeschaltet." : p.geraete === 1 ? "Push ist auf 1 Gerät eingeschaltet." : "Push ist auf " + p.geraete + " Geräten eingeschaltet.") + " Mails zu Beanstandungen und Hinweisen kommen in jedem Fall.")
    ])];
  }

  /* Abmelden beendet auch den Push hier, sonst kaemen Meldungen weiter auf ein Geraet ohne Anmeldung */
  raus.addEventListener("click", function () {
    var fertig = function () { merke(""); anmeldung(""); };
    if (hole(PUSH)) pushAus().then(fertig, fertig); else fertig();
  });
  window.addEventListener("hashchange", function () { if (raus.hidden) return; S.pushFehler = ""; zeichne(); window.scrollTo(0, 0); });
  if ("serviceWorker" in navigator) navigator.serviceWorker.addEventListener("message", function (e) { if (e.data && e.data.push) frisch(); });
  function frisch() { if (S.token && !raus.hidden && !S.belegt) { S.zahlen = null; S.kette = S.kette.then(function () { return lade(); }); } }
  function los() { return lade().then(function () { if (S.token) pushAuffrischen(); }); }
  document.addEventListener("keydown", function (e) {
    if (raus.hidden || ansicht() !== "meldungen" || e.ctrlKey || e.metaKey || e.altKey || e.repeat || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    var t = e.key === "ArrowLeft" ? function () { wirf("loeschen"); } : e.key === "ArrowRight" ? function () { wirf("behalten"); } : e.key === "z" || e.key === "Z" || e.key === "Backspace" ? zurueck : null;
    if (t) { e.preventDefault(); t(); }
  });
  /* Nach einer Pause am Handy frische Meldungen holen, aber nicht mitten im Durchgehen */
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) frisch();
  });
  if (S.token) los(); else anmeldung("");
})();
