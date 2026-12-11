/* Entwicklermodus (E-47): Auf der Loipenseite der Testversion Angaben ergaenzen, wenn dieser Browser auf mithilfe/ angemeldet ist.
   Wird von app.js nur nachgeladen, wenn daten.json "mithilfe" meldet und ein Token im Browser liegt. Kein Fremdskript. */
(function () {
  'use strict';
  var API = 'mithilfe/api.php';
  function token() { try { return localStorage.getItem('mithilfe_token') || ''; } catch (e) { return ''; } }
  function h(tag, attrs) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) {
      if (k === 'text') e.textContent = attrs[k];
      else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] !== false && attrs[k] != null) e.setAttribute(k, attrs[k] === true ? '' : attrs[k]);
    });
    (function add(liste) {
      liste.forEach(function (c) {
        if (c == null || c === false) return;
        if (Array.isArray(c)) { add(c); return; }
        e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
      });
    })(Array.prototype.slice.call(arguments, 2));
    return e;
  }
  function api(aktion, daten) {
    return fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(Object.assign({ aktion: aktion, token: token() }, daten || {})) })
      .then(function (r) { return r.json().then(function (j) { j.status = r.status; return j; }); }, function () { return { status: 0, fehler: 'Keine Verbindung' }; });
  }
  if (!document.querySelector('link[href="mithilfe/mithilfe.css"]')) {
    document.head.appendChild(h('link', { rel: 'stylesheet', href: 'mithilfe/mithilfe.css' }));
  }

  var ARTEN = [
    ['gpx_url', 'GPX-Link'], ['parkplatz', 'Parkplatz und Gebühr'], ['schwierigkeit', 'Schwierigkeit'], ['technik', 'Technik'],
    ['rundkurs', 'Rundkurs'], ['nachtloipe', 'Flutlicht'], ['laenge_km', 'Länge in km'], ['notiz', 'Notiz (frei)']
  ];
  var OPT = {
    schwierigkeit: [['leicht', 'leicht'], ['mittel', 'mittel'], ['schwer', 'schwer']],
    technik: [['klassisch', 'klassisch'], ['skating', 'Skating'], ['beides', 'beides']],
    rundkurs: [[true, 'ja'], [false, 'nein']], nachtloipe: [[true, 'ja'], [false, 'nein']]
  };

  function umschalter(optionen) {
    var gewaehlt, knoepfe = [];
    var box = h('div', { class: 'mh-gruppe', role: 'group' });
    function setze(w) { gewaehlt = w; knoepfe.forEach(function (k) { k.b.setAttribute('aria-pressed', String(k.w === w)); }); }
    optionen.forEach(function (o) {
      var b = h('button', { type: 'button', class: 'mh-opt', 'aria-pressed': 'false', text: o[1], onclick: function () { setze(gewaehlt === o[0] ? undefined : o[0]); } });
      knoepfe.push({ b: b, w: o[0] });
      box.appendChild(b);
    });
    return { el: box, wert: function () { return gewaehlt; } };
  }

  function mountEditor(el, l) {
    var quelle = h('input', { type: 'text', id: 'mh-q', autocomplete: 'off', placeholder: 'https://… oder z. B. Telefonat Tourist-Info', value: (function () { try { return localStorage.getItem('mithilfe_quelle_loipe') || ''; } catch (e) { return ''; } })() });
    var art = h('select', { id: 'mh-art', 'aria-label': 'Was ergänzen?' }, ARTEN.map(function (a) { return h('option', { value: a[0], text: a[1] }); }));
    var feld = h('div', { class: 'mh-block' });
    var meldung = h('p', { class: 'hinweis glass', role: 'status', hidden: true });
    var eigene = h('ul', { class: 'mh-eigene' });
    var lies = null;   // liefert {feld, wert, extra} der aktuellen Auswahl oder {fehler}

    function zeigeFeld() {
      var a = art.value;
      feld.replaceChildren();
      if (a === 'gpx_url') {
        var u = h('input', { type: 'text', inputmode: 'url', placeholder: 'https://… .gpx oder Seite mit dem Download', 'aria-label': 'GPX-Link' });
        feld.appendChild(u); lies = function () { return { feld: a, wert: u.value.trim(), quelleStandard: u.value.trim() }; };
      } else if (a === 'notiz') {
        var t = h('textarea', { rows: '3', maxlength: '500', placeholder: 'Was hast du gefunden? (bis 500 Zeichen)', 'aria-label': 'Notiz' });
        feld.appendChild(t); lies = function () { return { feld: a, wert: t.value.trim() }; };
      } else if (a === 'laenge_km') {
        var z = h('input', { type: 'text', inputmode: 'decimal', placeholder: 'z. B. 4,5', 'aria-label': 'Länge in Kilometern' });
        feld.appendChild(z); lies = function () { var v = z.value.trim().replace(',', '.'); return { feld: a, wert: v === '' ? '' : Number(v) }; };
      } else if (OPT[a]) {
        var u2 = umschalter(OPT[a].concat([['keine_angabe', 'Quelle nennt nichts']]));
        feld.appendChild(u2.el); lies = function () { return { feld: a, wert: u2.wert() }; };
      } else {
        // Parkplatz: einer der bekannten (nur Gebühr) oder ein neuer mit Koordinate
        var namen = (l.parken || []).map(function (n) { return n && typeof n === 'object' ? n.name : n; }).filter(function (n) { return n; });
        var sel = h('select', { 'aria-label': 'Parkplatz' }, namen.map(function (n) { return h('option', { value: n, text: n }); }).concat([h('option', { value: '', text: 'Anderer Parkplatz …' })]));
        var nm = h('input', { type: 'text', placeholder: 'Name des Parkplatzes', 'aria-label': 'Name des Parkplatzes' });
        var ko = h('input', { type: 'text', inputmode: 'decimal', placeholder: 'Koordinate, z. B. 47.6123, 11.7456', 'aria-label': 'Koordinate' });
        var neu = h('div', { class: 'mh-feld' }, nm, ko);
        var modus, text = h('input', { type: 'text', placeholder: 'Text, z. B. Tagesticket 8 €', 'aria-label': 'Gebühr als Text' });
        var eur = h('input', { type: 'text', inputmode: 'decimal', placeholder: '€ je Tag', 'aria-label': 'Gebühr in Euro je Tag' });
        var zeile = h('div', { class: 'mh-zeile2', hidden: true }, text, eur);
        var kn = {};
        var gb = h('div', { class: 'mh-gruppe', role: 'group', 'aria-label': 'Gebühr' });
        function setze(m) { modus = m; Object.keys(kn).forEach(function (k) { kn[k].setAttribute('aria-pressed', String(k === m)); }); zeile.hidden = m !== 'pflicht'; }
        [['frei', 'kostenlos'], ['pflicht', 'kostenpflichtig']].forEach(function (o) {
          kn[o[0]] = h('button', { type: 'button', class: 'mh-opt', 'aria-pressed': 'false', text: o[1], onclick: function () { setze(modus === o[0] ? undefined : o[0]); } });
          gb.appendChild(kn[o[0]]);
        });
        function neuAn() { neu.hidden = sel.value !== ''; }
        sel.addEventListener('change', neuAn); neuAn();
        feld.append(sel, neu, gb, zeile);
        lies = function () {
          var w = {};
          if (sel.value) w.name = sel.value;
          else {
            var m = ko.value.trim().match(/^(-?\d{1,2}[.,]\d+)\s*[,;\s]\s*(-?\d{1,3}[.,]\d+)$/);
            if (!nm.value.trim() || !m) return { fehler: 'Neuer Parkplatz: Name und Koordinate (Breite, Länge) angeben' };
            w = { name: nm.value.trim(), lat: Number(m[1].replace(',', '.')), lon: Number(m[2].replace(',', '.')) };
          }
          if (modus === 'frei') { w.gebuehr_text = 'kostenlos'; w.gebuehr_eur_tag = 0; }
          else if (modus === 'pflicht') {
            var e = eur.value.trim().replace(',', '.');
            w.gebuehr_text = text.value.trim(); w.gebuehr_eur_tag = e === '' ? null : Number(e);
            if ((e !== '' && isNaN(w.gebuehr_eur_tag)) || (!w.gebuehr_text && w.gebuehr_eur_tag === null)) return { fehler: 'Gebühr: Text oder Betrag angeben' };
          } else return { fehler: 'Gebühr wählen: kostenlos oder kostenpflichtig' };
          return { feld: 'parkplatz', art: 'parkplatz', wert: w };
        };
      }
    }
    art.addEventListener('change', zeigeFeld);
    zeigeFeld();

    function zeige(text, schlecht) { meldung.hidden = false; meldung.textContent = text; meldung.className = 'hinweis glass' + (schlecht ? ' mh-schlecht' : ''); }
    function abgelaufen() { try { localStorage.removeItem('mithilfe_token'); } catch (e) {} anmeldung(el, l, 'Die Anmeldung ist abgelaufen. Bitte neu anmelden.'); }

    function ladeEigene() {
      api('loipe', { id: l.id }).then(function (j) {
        if (j.status === 401) { abgelaufen(); return; }
        eigene.replaceChildren();
        (j.eintraege || []).forEach(function (e) {
          var was = e.art === 'parkplatz' ? e.wert.name + ': ' + (e.wert.gebuehr_text || e.wert.gebuehr_eur_tag + ' €')
            : (e.feld === 'gpx_url' ? 'GPX-Link: ' : e.feld === 'notiz' ? 'Notiz: ' : e.feld + ' = ') + (e.wert === true ? 'ja' : e.wert === false ? 'nein' : e.wert === 'keine_angabe' ? 'Quelle nennt nichts' : e.wert);
          eigene.appendChild(h('li', {}, h('span', {}, was, h('small', { class: 'fine', text: ' (Quelle: ' + (e.quelle || '').slice(0, 60) + ', ' + e.geprueft_am + ')' })),
            h('button', { class: 'btn', type: 'button', 'aria-label': 'Eintrag löschen: ' + was, text: '✕', onclick: function () { api('loeschen', { id: e.id }).then(ladeEigene); } })));
        });
      });
    }

    var speichern = h('button', { class: 'btn prim', type: 'button', text: 'Speichern', onclick: function () {
      var r = lies();
      if (r.fehler) { zeige(r.fehler, true); return; }
      if (r.wert === '' || r.wert === undefined || (typeof r.wert === 'number' && isNaN(r.wert))) { zeige('Bitte einen Wert eintragen oder auswählen.', true); return; }
      var q = quelle.value.trim() || r.quelleStandard || '';
      if (q.length < 3) { zeige('Bitte eine Quelle angeben (Link oder Freitext).', true); quelle.focus(); return; }
      if (r.wert === 'keine_angabe' && !/^https?:\/\//i.test(q)) { zeige('„Quelle nennt nichts“ geht nur mit einem Link als Quelle.', true); return; }
      var e = { art: r.art || 'loipe', gebiet: (l.gebiet && l.gebiet.slug) || l.gebiet, loipe_id: l.id, feld: r.feld, wert: r.wert, quelle: q };
      speichern.disabled = true;
      api('speichern', { eintraege: [e] }).then(function (j) {
        speichern.disabled = false;
        if (j.status === 401) { abgelaufen(); return; }
        if (j.fehler && j.fehler.length) { zeige(Array.isArray(j.fehler) ? j.fehler.join(' ') : j.fehler, true); return; }
        try { localStorage.setItem('mithilfe_quelle_loipe', quelle.value.trim()); } catch (x) {}
        zeige('Gespeichert. Die Angabe steht in der Liste unten und kommt mit Quelle und Datum in die Konfiguration.', false);
        zeigeFeld(); ladeEigene();
      });
    } });

    el.replaceChildren(h('details', { class: 'mh-dev glass' },
      h('summary', { text: 'Entwickler: Angabe zu dieser Loipe ergänzen' }),
      h('div', { class: 'mh-karte' },
        h('p', { class: 'fine', text: 'Nur du siehst das (angemeldet mit dem Mithilfe-Passwort), nur in der Testversion. Jede Angabe braucht eine Quelle; das Datum setzt die Seite selbst.' }),
        h('label', { class: 'feld', for: 'mh-q' }, 'Quelle (Pflicht)', quelle),
        h('label', { class: 'feld', for: 'mh-art' }, 'Was ergänzen?', art),
        feld, meldung, h('div', { class: 'mh-leiste' }, speichern),
        h('h3', { text: 'Schon eingetragen' }), eigene)));
    ladeEigene();
  }
  /* Ohne Token: Anmeldung direkt auf der Loipenseite (gleiches Passwort wie mithilfe/), danach der Editor */
  function anmeldung(el, l, fehler) {
    var pw = h('input', { type: 'password', id: 'mh-pw', autocomplete: 'current-password', 'aria-label': 'Mithilfe-Passwort' });
    var msg = h('p', { class: 'hinweis glass mh-schlecht', role: 'status', hidden: !fehler, text: fehler || '' });
    var f = h('form', { class: 'mh-karte', onsubmit: function (ev) {
      ev.preventDefault();
      api('anmelden', { passwort: pw.value }).then(function (j) {
        if (j.token) { try { localStorage.setItem('mithilfe_token', j.token); } catch (e) {} mount(el, l); }
        else { msg.hidden = false; msg.textContent = j.status === 429 ? 'Zu viele Versuche. Bitte in einer Stunde noch einmal.' : (j.fehler || 'Passwort stimmt nicht.'); }
      });
    } },
      h('p', { class: 'fine', text: 'Nur Testversion: Mit dem Mithilfe-Passwort kannst du hier Angaben zu dieser Loipe ergänzen.' }),
      h('label', { class: 'feld', for: 'mh-pw' }, 'Passwort', pw), msg,
      h('div', { class: 'mh-leiste' }, h('button', { class: 'btn prim', type: 'submit', text: 'Anmelden' })));
    el.replaceChildren(h('details', { class: 'mh-dev glass', open: !!fehler }, h('summary', { text: 'Entwickler: Angabe ergänzen (anmelden)' }), f));
  }
  function mount(el, l) { if (token()) mountEditor(el, l); else anmeldung(el, l); }
  window.MithilfeLoipe = mount;
})();
