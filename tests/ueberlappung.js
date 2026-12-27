/* Sucht auf der gerade sichtbaren Seite nach Darstellungsfehlern (U60) und gibt sie als Liste von Saetzen zurueck:
   Text ueber Text, Text unter einem fremden Kasten, Kaesten uebereinander, Text ausserhalb seines Kastens oder des
   Bildschirms, abgeschnittener Text, mitten im Wort umbrochener Text. Gerechnet wird mit den gemalten Zeilen (Range),
   nicht mit Elementgrenzen; darum faellt auch Text auf, der aus einer zu schmalen Spalte herauslaeuft.
   Wird von tests/test_ueberlappung_ui.py in die Seite geladen. */
() => {
  const LUFT = 2;  // so viele Pixel duerfen sich zwei Flaechen beruehren
  const AUSNAHME = ".vh, .skip, .leaflet-pane, .leaflet-control-container, script, style, noscript, option, datalist";
  const funde = new Set(), stil = new Map();
  const cs = e => { let s = stil.get(e); if (!s) stil.set(e, s = getComputedStyle(e)); return s; };
  const kurz = t => t.replace(/\s+/g, " ").trim().slice(0, 40);
  const name = e => { const k = (e.getAttribute("class") || "").trim().split(/\s+/).filter(Boolean).slice(0, 2).join("."); return e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + (k ? "." + k : ""); };
  const ort = e => (e.parentElement ? name(e.parentElement) + " > " : "") + name(e);
  const sichtbar = e => e.checkVisibility({opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true});
  const farbig = f => !/^(transparent|rgba\(.*, 0\))$/.test(f);
  const rahmen = e => { const s = cs(e); return ["Top", "Right", "Bottom", "Left"].filter(k => parseFloat(s["border" + k + "Width"]) > 0 && s["border" + k + "Style"] !== "none" && farbig(s["border" + k + "Color"])).length === 4; };
  const gemalt = e => rahmen(e) || farbig(cs(e).backgroundColor) || cs(e).backgroundImage !== "none";
  const vorfahren = function* (e) { for (; e && e !== document.body && e !== document.documentElement; e = e.parentElement) yield e; };
  // Fest stehende Leisten und Dialoge duerfen ueber dem Inhalt liegen: verglichen wird nur innerhalb derselben Ebene
  const ebene = e => { for (const v of vorfahren(e)) { const s = cs(v); if (s.position === "fixed" || s.position === "sticky" || (s.position === "absolute" && +s.zIndex >= 1000) || v.id === "vorschlaege") return v; } return null; };
  const schnitt = (a, b) => ({x: Math.min(a.r, b.r) - Math.max(a.l, b.l), y: Math.min(a.b, b.b) - Math.max(a.t, b.t)});
  const kasten = r => ({l: r.left, t: r.top, r: r.right, b: r.bottom});
  // Was von einer Flaeche nach dem Beschneiden durch Rollbereiche (overflow) uebrig bleibt
  const beschnitten = (f, e) => {
    let g = {...f}, hart = null;
    for (const v of vorfahren(e)) {
      const s = cs(v); if (s.overflowX === "visible" && s.overflowY === "visible") continue;
      if (s.display === "inline" || s.display === "contents") continue;
      const k = kasten(v.getBoundingClientRect()), n = {l: Math.max(g.l, k.l), t: Math.max(g.t, k.t), r: Math.min(g.r, k.r), b: Math.min(g.b, k.b)};
      const rollt = /auto|scroll/.test(s.overflowX + s.overflowY);
      if (rollt) { g = n; break; }
      if (!hart && (g.r - n.r > LUFT || n.l - g.l > LUFT || (g.b - g.t) - (n.b - n.t) > (g.b - g.t) * .3)) hart = v;
      g = n;
    }
    return {f: g, hart};
  };
  const rollbar = e => { for (const v of vorfahren(e)) if (/auto|scroll/.test(cs(v).overflowX) && v.scrollWidth > v.clientWidth + 1) return true; return false; };

  /* 1. Texte einsammeln, je gemalter Zeile eine Flaeche */
  const texte = [], lauf = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), bereich = document.createRange();
  for (let n; (n = lauf.nextNode());) {
    const e = n.parentElement;
    if (!n.data.trim() || !e || e.closest(AUSNAHME) || !sichtbar(e)) continue;
    bereich.selectNodeContents(n);
    const svg = !!e.closest("svg"), eb = ebene(e);
    const zeilen = [...(svg ? [e.getBoundingClientRect()] : bereich.getClientRects())].filter(r => r.width > 1 && r.height > 1);
    for (const r of zeilen) {
      const rand = r.height * .2;  // Zeilen duerfen eng stehen: es zaehlt die Hoehe der Buchstaben, nicht der Zeile
      const voll = {l: r.left, t: r.top + rand, r: r.right, b: r.bottom - rand}, {f, hart} = beschnitten(voll, e);
      if (hart && !svg && cs(hart).textOverflow !== "ellipsis") funde.add(`abgeschnitten: "${kurz(n.data)}" in ${ort(hart)}`);
      if (!svg && !rollbar(e) && (voll.r > document.documentElement.clientWidth + LUFT || voll.l < -LUFT)) funde.add(`ausserhalb des Bildschirms: "${kurz(n.data)}" in ${ort(e)}`);
      /* Text klebt links oder rechts am runden Rahmen seines Kastens (27.12.2026: Kopf der Gebietskarte bekam fremde Regeln) */
      const k = svg ? null : [...vorfahren(e)].find(rahmen);
      if (k && parseFloat(cs(k).borderTopLeftRadius) >= 8 && !rollbar(e)) {
        const q = k.getBoundingClientRect();
        if (f.l - q.left < 4 || q.right - f.r < 4) funde.add(`klebt am Rand: "${kurz(n.data)}" in ${ort(k)}`);
      }
      if (f.r - f.l > 1 && f.b - f.t > 1) texte.push({n, e, f, eb, svg, voll});
    }
    /* mitten im Wort umbrochen, ohne Trennstrich */
    if (!svg && zeilen.length > 1 && cs(e).hyphens !== "auto") {
      for (const m of n.data.matchAll(/[\p{L}\p{N}]{2,}/gu)) {
        if (/\w\.\w/.test((/\S*$/.exec(n.data.slice(0, m.index)) || [""])[0] + /^\S*/.exec(n.data.slice(m.index))[0])) continue;  // Webadressen
        bereich.setStart(n, m.index); bereich.setEnd(n, m.index + m[0].length);
        const o = [...bereich.getClientRects()].filter(r => r.width > 1).map(r => Math.round(r.top));
        if (new Set(o).size > 1) funde.add(`mitten im Wort umbrochen: "${m[0]}" in ${ort(e)}`);
      }
    }
  }
  /* 2. Kaesten einsammeln: alles mit Rahmen oder Hintergrund, dazu Eingabefelder */
  const kaesten = [];
  for (const e of document.body.querySelectorAll("*")) {
    if (e.closest("svg") && e.tagName !== "svg" || e.closest(AUSNAHME) || !(gemalt(e) || /^(INPUT|SELECT|TEXTAREA|BUTTON|svg|IMG)$/.test(e.tagName)) || !sichtbar(e)) continue;
    if (e.matches(".himmel, .sky svg, .mapw, .minimap, .mapw #map, .sz > picture > img, .kach a > img, .bk > i, .gk-bild > img")) continue;  // Zeichnungen, die absichtlich hinter Text liegen
    const {f} = beschnitten(kasten(e.getBoundingClientRect()), e);
    if (f.r - f.l > 3 && f.b - f.t > 3) kaesten.push({e, f, eb: ebene(e)});
  }
  /* 3. Vergleichen (nach oberer Kante sortiert, damit lange Listen schnell bleiben) */
  const paare = function* (a, b) {
    const s = [...b].sort((x, y) => x.f.t - y.f.t), hoch = Math.max(0, ...s.map(x => x.f.b - x.f.t));
    for (const x of a) {
      let lo = 0, hi = s.length; while (lo < hi) { const m = (lo + hi) >> 1; if (s[m].f.t < x.f.t - hoch) lo = m + 1; else hi = m; }
      for (; lo < s.length && s[lo].f.t < x.f.b; lo++) if (s[lo] !== x && s[lo].eb === x.eb) { const g = schnitt(x.f, s[lo].f); if (g.x > LUFT && g.y > LUFT) yield [x, s[lo]]; }
    }
  };
  for (const [a, b] of paare(texte, texte)) if (a.n !== b.n && a.n.compareDocumentPosition(b.n) & 4) funde.add(`Text ueber Text: "${kurz(a.n.data)}" und "${kurz(b.n.data)}" in ${ort(a.e)}`);
  for (const [t, k] of paare(texte, kaesten)) if (!k.e.contains(t.e) && !t.e.contains(k.e)) funde.add(`Kasten ueber Text: ${ort(k.e)} auf "${kurz(t.n.data)}"`);
  for (const [a, b] of paare(kaesten, kaesten)) if (!a.e.contains(b.e) && !b.e.contains(a.e) && a.e.compareDocumentPosition(b.e) & 4) funde.add(`Kasten ueber Kasten: ${ort(a.e)} und ${ort(b.e)}`);
  /* 4. Text und kleine Kaesten bleiben in dem Kasten, zu dem sie gehoeren */
  const raus = (f, e, was) => {
    for (const v of vorfahren(e)) {
      if (cs(v).display === "inline" || /auto|scroll/.test(cs(v).overflowX) || cs(v).position === "fixed") return;
      if (!gemalt(v)) continue;
      const k = kasten(v.getBoundingClientRect());
      if (f.r > k.r + 1 || f.l < k.l - 1 || f.b > k.b + LUFT || f.t < k.t - LUFT) funde.add(`ragt heraus: ${was} aus ${ort(v)}`);
      return;
    }
  };
  for (const t of texte) if (!t.svg) raus(t.voll, t.e, `"${kurz(t.n.data)}"`);
  for (const k of kaesten) if (!/absolute|fixed/.test(cs(k.e).position)) raus(k.f, k.e.parentElement, name(k.e));
  /* 5. Seite rollt nicht seitlich */
  const zuBreit = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  if (zuBreit > 0) funde.add(`Seite ist ${zuBreit} px zu breit`);
  return [...funde];
}
