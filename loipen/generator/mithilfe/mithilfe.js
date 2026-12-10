/* Mitmach-Seite (E-47): fehlende Pflichtfelder von Hand eintragen, mit Quelle. Kein Framework, kein Fremdskript. */
(function () {
  'use strict';
  var API = 'api.php';
  var view = document.getElementById('view');
  var token = localStorage.getItem('mithilfe_token') || '';
  var FELDER = {
    schwierigkeit: { name: 'Schwierigkeit', opt: [['leicht', 'leicht'], ['mittel', 'mittel'], ['schwer', 'schwer']] },
    technik: { name: 'Technik', opt: [['klassisch', 'klassisch'], ['skating', 'Skating'], ['beides', 'beides']] },
    rundkurs: { name: 'Rundkurs', opt: [[true, 'ja'], [false, 'nein']] },
    nachtloipe: { name: 'Flutlicht', opt: [[true, 'ja'], [false, 'nein']] },
    laenge_km: { name: 'Länge in km', zahl: true }
  };
  var REIHE = ['schwierigkeit', 'technik', 'rundkurs', 'nachtloipe', 'laenge_km'];

  function h(tag, attrs) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === 'text') e.textContent = attrs[k];
      else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] !== false && attrs[k] != null) e.setAttribute(k, attrs[k] === true ? '' : attrs[k]);
    });
    for (var i = 2; i < arguments.length; i++) {
      var c = arguments[i];
      if (c == null || c === false) continue;
      e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
    }
    return e;
  }

  function api(aktion, daten) {
    var body = Object.assign({ aktion: aktion, token: token }, daten || {});
    return fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(function (r) {
        return r.json().catch(function () { return { fehler: 'Unerwartete Antwort (Status ' + r.status + ')' }; })
          .then(function (j) { j.status = r.status; if (r.status === 401) abmelden(); return j; });
      }, function () { return { status: 0, fehler: 'Keine Verbindung' }; });
  }

  function abmelden() {
    token = '';
    localStorage.removeItem('mithilfe_token');
    anmeldung();
  }

  // ------------------------------------------------------------ Anmeldung
  function anmeldung(fehler) {
    var pw = h('input', { type: 'password', autocomplete: 'current-password', required: true, id: 'pw' });
    var meldung = h('p', { class: 'hinweis glass', role: 'alert', hidden: !fehler, text: fehler || '' });
    var f = h('form', { class: 'anmeldung glass', onsubmit: function (ev) {
      ev.preventDefault();
      api('anmelden', { passwort: pw.value }).then(function (j) {
        if (j.token) { token = j.token; localStorage.setItem('mithilfe_token', token); start(); }
        else { meldung.hidden = false; meldung.textContent = j.fehler || 'Anmeldung fehlgeschlagen'; }
      });
    } },
    h('label', { class: 'feld' }, 'Passwort', pw),
    h('button', { class: 'btn prim', type: 'submit', text: 'Anmelden' }),
    h('p', { class: 'fine', text: 'Das Passwort steht als LOIPEN_MITHILFE_PASSWORT in der .env auf dem NAS.' }));
    view.replaceChildren(h('h1', {}, 'Mithilfe ', h('span', { class: 'badge', text: 'Testseite' })), meldung, f);
    pw.focus();
  }

  // ------------------------------------------------------------ Übersicht
  var liste = null;
  function start() {
    view.replaceChildren(h('p', { class: 'fine', text: 'Lade …' }));
    api('liste').then(function (j) {
      if (j.status === 401) return;
      if (!j.gebiete) { view.replaceChildren(h('h1', { text: 'Mithilfe' }), h('p', { class: 'hinweis glass', text: j.fehler || 'Fehler beim Laden' })); return; }
      liste = j;
      uebersicht();
    });
  }

  function exportieren() {
    api('export').then(function (j) {
      if (!j.eintraege) { alert(j.fehler || 'Export fehlgeschlagen'); return; }
      var tag = new Date().toISOString().slice(0, 10);
      var a = h('a', { href: URL.createObjectURL(new Blob([JSON.stringify(j, null, 1)], { type: 'application/json' })),
        download: 'mithilfe-export-' + tag + '.json' });
      document.body.appendChild(a); a.click(); a.remove();
    });
  }

  function uebersicht() {
    var suche = h('input', { type: 'search', id: 'suche', placeholder: 'Gebiet oder Region suchen', autocomplete: 'off' });
    var ul = h('ul', { class: 'mh-liste' });
    function zeichne() {
      var q = suche.value.trim().toLowerCase();
      ul.replaceChildren();
      liste.gebiete.forEach(function (g) {
        if (q && (g.name + ' ' + g.region_name).toLowerCase().indexOf(q) < 0) return;
        ul.appendChild(zeile(g));
      });
      if (!ul.firstChild) ul.appendChild(h('li', { class: 'fine', text: 'Nichts gefunden.' }));
    }
    suche.addEventListener('input', zeichne);
    var offen = liste.gebiete.reduce(function (s, g) { return s + g.loipen + g.parkplaetze + (g.ohne_parkplatz ? 1 : 0); }, 0);
    view.replaceChildren(
      h('h1', {}, 'Mithilfe ', h('span', { class: 'badge', text: 'Testseite' })),
      h('p', { class: 'fine', text: 'Gebiete mit offenen Pflichtfeldern, die meistbesuchten zuerst. Jede Angabe braucht eine Quelle (Link oder Freitext wie „Telefonat Tourist-Info“); das Datum setzt die Seite selbst. Die Quelle wird später erneut angesehen, ob sich etwas geändert hat.' }),
      h('p', { class: 'fine', text: liste.gebiete.length + ' Gebiete, ' + offen + ' offene Punkte, ' + liste.eintraege + ' Angaben von dir gespeichert.' + (liste.stand ? ' Stand der Liste: ' + liste.stand.slice(0, 16).replace('T', ' ') + ' Uhr.' : '') }),
      h('div', { class: 'mh-leiste' },
        h('button', { class: 'btn', type: 'button', onclick: exportieren, text: 'Eingaben exportieren (JSON)' }),
        h('button', { class: 'btn', type: 'button', onclick: abmelden, text: 'Abmelden' })),
      h('label', { class: 'feld', for: 'suche' }, 'Suche', suche), ul);
    zeichne();
  }

  function zeile(g) {
    var n = g.loipen + g.parkplaetze + (g.ohne_parkplatz ? 1 : 0);
    var rumpf = h('div', { class: 'mh-karte', hidden: true });
    var knopf = h('button', { class: 'mh-kopf', type: 'button', 'aria-expanded': 'false', onclick: function () {
      var auf = knopf.getAttribute('aria-expanded') === 'true';
      knopf.setAttribute('aria-expanded', auf ? 'false' : 'true');
      rumpf.hidden = auf;
      if (!auf && !rumpf.firstChild) laden(g.slug, rumpf, knopf);
    } },
    h('span', { class: 'mh-name' }, g.name, h('small', { text: ' ' + g.region_name })),
    h('span', { class: 'mh-zahl' }, n + ' offen', g.eingetragen ? h('span', { class: 'badge neu', text: g.eingetragen + ' eingetragen' }) : null));
    return h('li', { class: 'mh-gebiet glass', 'data-slug': g.slug }, knopf, rumpf);
  }

  function laden(slug, rumpf) {
    rumpf.replaceChildren(h('p', { class: 'fine', text: 'Lade …' }));
    api('gebiet', { slug: slug }).then(function (j) {
      if (!j.eintraege) { rumpf.replaceChildren(h('p', { class: 'hinweis', text: j.fehler || 'Fehler' })); return; }
      karte(slug, j.karte, j.eintraege, rumpf);
    });
  }

  // ------------------------------------------------------------ Karte eines Gebiets
  // Auswahlfeld mit Umschalt-Knöpfen: Klick wählt, zweiter Klick nimmt zurück. wert() liefert die Auswahl oder undefined.
  function auswahl(feld, name, mitKeine) {
    var spec = FELDER[feld], gewaehlt, knoepfe = [];
    var box = h('div', { class: 'mh-gruppe', role: 'group', 'aria-label': name });
    function setze(w) {
      gewaehlt = w;
      knoepfe.forEach(function (k) { k.b.setAttribute('aria-pressed', String(k.w === w)); });
    }
    var opt = spec.opt.concat(mitKeine ? [['keine_angabe', 'Quelle nennt nichts']] : []);
    opt.forEach(function (o) {
      var b = h('button', { type: 'button', class: 'mh-opt', 'aria-pressed': 'false', text: o[1], onclick: function () {
        setze(gewaehlt === o[0] ? undefined : o[0]);
      } });
      knoepfe.push({ b: b, w: o[0] });
      box.appendChild(b);
    });
    return { el: h('div', { class: 'mh-feld' }, h('span', { class: 'mh-bez', text: name }), box), wert: function () { return gewaehlt; } };
  }

  function zahlfeld(name) {
    var i = h('input', { type: 'text', inputmode: 'decimal', placeholder: 'z. B. 4,5', autocomplete: 'off', 'aria-label': name });
    return { el: h('div', { class: 'mh-feld' }, h('span', { class: 'mh-bez', text: name }), i), wert: function () {
      var t = i.value.trim().replace(',', '.');
      return t === '' ? undefined : (isNaN(Number(t)) ? NaN : Number(t));
    }, roh: i };
  }

  // Gebührenblock für einen Parkplatz: kostenlos / kostenpflichtig (Text und Betrag)
  function gebuehr(name) {
    var modus, text = h('input', { type: 'text', placeholder: 'Text, z. B. Tagesticket 8 €', 'aria-label': 'Gebühr als Text' });
    var eur = h('input', { type: 'text', inputmode: 'decimal', placeholder: '€ je Tag', 'aria-label': 'Gebühr in Euro pro Tag' });
    var felder = h('div', { class: 'mh-zeile2', hidden: true }, text, eur);
    var knoepfe = {};
    function setze(m) {
      modus = m;
      Object.keys(knoepfe).forEach(function (k) { knoepfe[k].setAttribute('aria-pressed', String(k === m)); });
      felder.hidden = m !== 'pflicht';
    }
    var box = h('div', { class: 'mh-gruppe', role: 'group', 'aria-label': 'Gebühr ' + name });
    [['frei', 'kostenlos'], ['pflicht', 'kostenpflichtig']].forEach(function (o) {
      knoepfe[o[0]] = h('button', { type: 'button', class: 'mh-opt', 'aria-pressed': 'false', text: o[1], onclick: function () { setze(modus === o[0] ? undefined : o[0]); } });
      box.appendChild(knoepfe[o[0]]);
    });
    return { el: h('div', { class: 'mh-feld' }, h('span', { class: 'mh-bez', text: 'Gebühr' }), box, felder), wert: function () {
      if (modus === 'frei') return { gebuehr_text: 'kostenlos', gebuehr_eur_tag: 0 };
      if (modus !== 'pflicht') return undefined;
      var e = eur.value.trim().replace(',', '.');
      var w = { gebuehr_text: text.value.trim(), gebuehr_eur_tag: e === '' ? null : Number(e) };
      if (e !== '' && isNaN(w.gebuehr_eur_tag)) return NaN;
      return (w.gebuehr_text || w.gebuehr_eur_tag !== null) ? w : NaN;
    } };
  }

  function karte(slug, k, eigene, rumpf) {
    var sammler = [];   // Funktionen, die je einen Eintrag (oder null) liefern; Fehler als {fehler}
    var merk = 'mithilfe_quelle_' + slug;
    var quelle = h('input', { type: 'text', id: 'q-' + slug, placeholder: 'https://… oder z. B. Telefonat Tourist-Info, 10.12.', autocomplete: 'off', value: localStorage.getItem(merk) || '' });
    var meldung = h('p', { class: 'hinweis glass', role: 'status', hidden: true });
    var teile = [];

    if (k) {
      teile.push(h('label', { class: 'feld' }, 'Quelle für die Angaben unten (Pflicht)', quelle),
        h('p', { class: 'fine' }, 'Hilfe zum Suchen: ', k.tourist_url ? h('a', { href: k.tourist_url, target: '_blank', rel: 'noopener noreferrer', text: 'Seite des Gebiets' }) : '', k.tourist_url ? ' · ' : '',
          h('a', { href: 'https://www.google.com/search?q=' + encodeURIComponent(k.name + ' Langlauf Loipe Parkplatz Gebühr'), target: '_blank', rel: 'noopener noreferrer', text: 'Suche' })));

      if (k.parkplaetze.length || k.ohne_parkplatz) {
        teile.push(h('h3', { text: 'Parkplätze' }));
        k.parkplaetze.forEach(function (name) {
          var g = gebuehr(name);
          teile.push(h('div', { class: 'mh-block' }, h('b', { text: name }), g.el));
          sammler.push(function () {
            var w = g.wert();
            if (w === undefined) return null;
            if (w !== w || w === NaN || typeof w !== 'object') return { fehler: name + ': Gebühr unvollständig' };
            return { art: 'parkplatz', gebiet: slug, feld: 'parkplatz', wert: Object.assign({ name: name }, w) };
          });
        });
        if (k.ohne_parkplatz) {
          var nm = h('input', { type: 'text', placeholder: 'Name des Parkplatzes', 'aria-label': 'Name des neuen Parkplatzes' });
          var ko = h('input', { type: 'text', inputmode: 'decimal', placeholder: 'Koordinate, z. B. 47.6123, 11.7456', 'aria-label': 'Koordinate des neuen Parkplatzes' });
          var g2 = gebuehr('neu');
          teile.push(h('div', { class: 'mh-block' }, h('b', { text: 'Parkplatz ergänzen' }),
            h('p', { class: 'fine', text: k.ohne_parkplatz + ' Loipen im Gebiet haben noch keinen Parkplatz. Koordinate: in Google Maps die Stelle lange drücken und die Zahlen kopieren.' }),
            h('div', { class: 'mh-feld' }, nm, ko), g2.el));
          sammler.push(function () {
            if (!nm.value.trim() && !ko.value.trim() && g2.wert() === undefined) return null;
            var m = ko.value.trim().match(/^(-?\d{1,2}[.,]\d+)\s*[,;\s]\s*(-?\d{1,3}[.,]\d+)$/);
            var w = g2.wert();
            if (!nm.value.trim() || !m) return { fehler: 'Neuer Parkplatz: Name und Koordinate (Breite, Länge) angeben' };
            if (w === undefined || w !== w || typeof w !== 'object') return { fehler: 'Neuer Parkplatz: Gebühr angeben oder „kostenlos“' };
            return { art: 'parkplatz', gebiet: slug, feld: 'parkplatz',
              wert: Object.assign({ name: nm.value.trim(), lat: Number(m[1].replace(',', '.')), lon: Number(m[2].replace(',', '.')) }, w) };
          });
        }
      }

      if (k.loipen.length) {
        // Felder, die bei mehreren Loipen fehlen: einmal für das ganze Gebiet eintragen
        var zaehl = {};
        k.loipen.forEach(function (l) { l.fehlt.forEach(function (f) { zaehl[f] = (zaehl[f] || 0) + 1; }); });
        var alle = REIHE.filter(function (f) { return zaehl[f] >= 2 && f !== 'laenge_km'; });
        if (alle.length) {
          var bl = h('div', { class: 'mh-block' }, h('b', { text: 'Gilt für alle Loipen im Gebiet' }),
            h('p', { class: 'fine', text: 'Trägt den Wert bei allen Loipen ein, die ihn noch nicht haben. Einzelne Loipen kannst du unten gesondert setzen.' }));
          alle.forEach(function (f) {
            var a = auswahl(f, FELDER[f].name + ' (' + zaehl[f] + ' Loipen)', true);
            bl.appendChild(a.el);
            sammler.push(function () {
              var w = a.wert();
              return w === undefined ? null : { art: 'gebiet', gebiet: slug, feld: f, wert: w };
            });
          });
          teile.push(h('h3', { text: 'Loipen' }), bl);
        } else {
          teile.push(h('h3', { text: 'Loipen' }));
        }
        k.loipen.forEach(function (l) {
          var bl2 = h('div', { class: 'mh-block' }, h('b', { text: l.name }),
            l.quelle_url ? h('a', { class: 'fine', href: l.quelle_url, target: '_blank', rel: 'noopener noreferrer', text: ' Seite der Loipe' }) : null);
          l.fehlt.forEach(function (f) {
            var spec = FELDER[f];
            if (spec.zahl) {
              var z = zahlfeld(spec.name);
              bl2.appendChild(z.el);
              sammler.push(function () {
                var w = z.wert();
                if (w === undefined) return null;
                return (w !== w) ? { fehler: l.name + ': Länge keine Zahl' } : { art: 'loipe', gebiet: slug, loipe_id: l.id, feld: f, wert: w };
              });
            } else {
              var a = auswahl(f, spec.name, true);
              bl2.appendChild(a.el);
              sammler.push(function () {
                var w = a.wert();
                return w === undefined ? null : { art: 'loipe', gebiet: slug, loipe_id: l.id, feld: f, wert: w };
              });
            }
          });
          teile.push(bl2);
        });
      }

      var speichern = h('button', { class: 'btn prim', type: 'button', text: 'Speichern', onclick: function () {
        var q = quelle.value.trim();
        var eintraege = [], fehler = [];
        sammler.forEach(function (s) {
          var e = s();
          if (!e) return;
          if (e.fehler) fehler.push(e.fehler); else { e.quelle = q; eintraege.push(e); }
        });
        function zeige(text, schlecht) { meldung.hidden = false; meldung.textContent = text; meldung.className = 'hinweis glass' + (schlecht ? ' mh-schlecht' : ''); meldung.scrollIntoView({ block: 'nearest' }); }
        if (!eintraege.length && !fehler.length) { zeige('Noch nichts ausgewählt.', true); return; }
        if (q.length < 3) { zeige('Bitte oben eine Quelle angeben (Link oder Freitext).', true); quelle.focus(); return; }
        if (fehler.length) { zeige(fehler.join(' '), true); return; }
        if (eintraege.some(function (e) { return e.wert === 'keine_angabe' && !/^https?:\/\//i.test(q); })) { zeige('„Quelle nennt nichts“ geht nur mit einem Link als Quelle.', true); return; }
        speichern.disabled = true;
        api('speichern', { eintraege: eintraege }).then(function (j) {
          speichern.disabled = false;
          if (j.status === 401) return;
          if (j.fehler && j.fehler.length) { zeige((Array.isArray(j.fehler) ? j.fehler.join(' ') : j.fehler), true); return; }
          localStorage.setItem(merk, q);
          laden(slug, rumpf);
        });
      } });
      teile.push(meldung, h('div', { class: 'mh-leiste' }, speichern));
    } else {
      teile.push(h('p', { class: 'fine', text: 'Hier ist nichts mehr offen.' }));
    }

    if (eigene.length) {
      var ul = h('ul', { class: 'mh-eigene' });
      eigene.forEach(function (e) {
        var was = e.art === 'parkplatz' ? e.wert.name + ': ' + (e.wert.gebuehr_text || e.wert.gebuehr_eur_tag + ' €')
          : (e.art === 'loipe' ? e.loipe_name + ': ' : 'Alle Loipen: ') + FELDER[e.feld].name + ' = ' + (e.wert === 'keine_angabe' ? 'Quelle nennt nichts' : (e.wert === true ? 'ja' : e.wert === false ? 'nein' : e.wert));
        ul.appendChild(h('li', {}, h('span', {}, was, h('small', { class: 'fine', text: ' (Quelle: ' + e.quelle.slice(0, 60) + ', ' + e.geprueft_am + ')' })),
          h('button', { class: 'btn', type: 'button', 'aria-label': 'Eintrag löschen: ' + was, text: '✕', onclick: function () {
            api('loeschen', { id: e.id }).then(function () { laden(slug, rumpf); });
          } })));
      });
      teile.push(h('h3', { text: 'Schon eingetragen' }), ul,
        h('p', { class: 'fine', text: 'Diese Angaben stehen auf dem Webspace. Sie werden in die Konfiguration übernommen (ohne Aufwand für dich); danach verschwindet der Punkt aus der Liste.' }));
    }
    rumpf.replaceChildren.apply(rumpf, teile);
  }

  if (token) start(); else anmeldung();
})();
