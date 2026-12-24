/* Uebersicht des Betreibers ueber alle Meldungen (M11, E-49): Liste und Stapel zum Durchgehen.
   Nach links wischen loescht, nach rechts behaelt, "Zurück" nimmt die letzten Entscheidungen Schritt fuer Schritt zurueck.
   Am Rechner dasselbe mit Knoepfen oder den Pfeiltasten. Texte von Besuchern kommen nur ueber textContent in die Seite. */
(function () {
  "use strict";
  var MERK = "loipenblick-meldungen", WEIT = 90;
  var view = document.getElementById("view"), ansage = document.getElementById("ansage"), raus = document.getElementById("abmelden");
  var S = {token: lies(), alle: [], verlauf: [], filter: "alle", tage: 7, hinweisTage: 30, fehler: "", kette: Promise.resolve(), belegt: false, wartend: 0, veraltet: false, ladeFehler: ""};
  var FILTER = [["alle", "Alle"], ["langlauf", "Von Langläufern"], ["hinweis", "Angabe falsch"], ["geloescht", "Gelöscht"]];
  var ICON = {
    loeschen: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13", behalten: "M5 12.5l4.5 4.5L19 7.5", zurueck: "M9 7L4 12l5 5M4 12h10a5 5 0 0 1 5 5v1"
  };

  function lies() { try { return localStorage.getItem(MERK) || ""; } catch (e) { return ""; } }
  function merke(t) { S.token = t; try { if (t) localStorage.setItem(MERK, t); else localStorage.removeItem(MERK); } catch (e) { /* nur fuer diesen Besuch */ } }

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
    var t = m.sorte === "hinweis" ? [m.was] : [m.spur, m.schnee, m.technik, m.wann === "gerade eben" ? "" : "war " + m.wann + " dort"];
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
      el("p", {class: m.text ? "worte" : "worte fine"}, m.text || "Ohne Text."),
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
      el("p", {class: "fine"}, "Langläufer-Meldungen verschwinden nach " + S.tage + " von selbst, Hinweise nach " + S.hinweisTage + " Tagen. Gelöschtes lässt sich 24 Stunden lang zurückholen.")
    ]);
  }
  function zeichne() {
    var aktiv = document.activeElement, fokus = aktiv && aktiv.dataset && aktiv.dataset.filter, offene = stapel();
    var reihe = aktiv && aktiv.closest && aktiv.closest(".zeilen li");
    var taste = aktiv && aktiv.closest && aktiv.closest(".tasten") && aktiv.className;
    view.replaceChildren(
      el("div", {class: "kopf"}, [el("h1", {}, "Meldungen"), el("p", {id: "anzahl"}, offene.length ? offene.length + " noch durchzusehen, " + S.alle.length + " insgesamt" : S.alle.length + " insgesamt")]),
      el("div", {class: "spalten"}, [stapelTeil(offene), listenTeil()]));
    raus.hidden = false;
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
    var f = el("form", {class: "glass anmelden"}, [el("h1", {}, "Meldungen durchgehen"), el("label", {class: "feld"}, ["Passwort", feld]), knopfRein, antwort]);
    S.alle = []; S.verlauf = []; raus.hidden = true;
    f.addEventListener("submit", function (e) {
      e.preventDefault(); knopfRein.disabled = true; antwort.textContent = "";
      sende({aktion: "anmelden", passwort: feld.value}).then(function (d) {
        if (d.ok) { merke(d.token); return lade(); }
        knopfRein.disabled = false; antwort.textContent = d.text; feld.select();
      });
    });
    view.replaceChildren(f); feld.focus();
  }

  raus.addEventListener("click", function () { merke(""); anmeldung(""); });
  document.addEventListener("keydown", function (e) {
    if (raus.hidden || e.ctrlKey || e.metaKey || e.altKey || e.repeat || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    var t = e.key === "ArrowLeft" ? function () { wirf("loeschen"); } : e.key === "ArrowRight" ? function () { wirf("behalten"); } : e.key === "z" || e.key === "Z" || e.key === "Backspace" ? zurueck : null;
    if (t) { e.preventDefault(); t(); }
  });
  /* Nach einer Pause am Handy frische Meldungen holen, aber nicht mitten im Durchgehen */
  document.addEventListener("visibilitychange", function () {
    if (!document.hidden && S.token && !raus.hidden && !S.belegt) S.kette = S.kette.then(function () { return lade(); });
  });
  if (S.token) lade(); else anmeldung("");
})();
