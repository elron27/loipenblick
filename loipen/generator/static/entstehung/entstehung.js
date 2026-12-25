/* Seite /entstehung/ (B17 AK 15): Film, Etappen, Tagebuch und Kurve aus den Daten im HTML (generator/entstehung.py). */
(() => {
'use strict';
const $ = i => document.getElementById(i), X = JSON.parse($('ent-daten').textContent);
// G: Name, Region, x, y, Tag seit Start, Etappe, Loipen, Pfad. R: Name, Land, Bundesland. S: von, bis, Titel.
// Zahlen werden Zahlen und Laender nur bekannte Kuerzel, Texte laufen vor dem Einsetzen durch esc().
const LN = {DE: 'Deutschland', AT: 'Österreich', CH: 'Schweiz und Liechtenstein', IT: 'Italien'};
const H = Number(X.H), T = Number(X.T);
const G = X.G.map(g => ({name: g[0], r: Number(g[1]), x: Number(g[2]), y: Number(g[3]), t: Number(g[4]), e: Number(g[5]), n: Number(g[6]), pfad: g[7]}));
const S = X.S.map(s => ({von: Number(s[0]), bis: Number(s[1]), titel: s[2]}));
const R = X.R.map(r => ({name: r[0], land: ['DE', 'AT', 'CH', 'LI', 'IT'].find(l => l === r[1]) || 'DE', bl: r[2]}));
const LK = Object.keys(LN), TAGE = Array.from({length: T + 1}, (_, t) => t), [J, M, D] = X.start.split('-').map(Number);
const esc = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt() + ';');
const land = g => { const l = R[g.r].land; return l === 'LI' ? 'CH' : l; };
const dat = (t, o) => new Date(J, M - 1, D + t).toLocaleDateString('de-DE', o || {day: 'numeric', month: 'long'});
const iso = t => new Date(Date.UTC(J, M - 1, D + t)).toISOString().slice(0, 10);
const spanne = ({von: a, bis: b}) => a === b ? dat(a) : (dat(a, {month: 'long'}) === dat(b, {month: 'long'}) ? dat(a, {day: 'numeric'}).replace('.', '') + '. bis ' : dat(a) + ' bis ') + dat(b);
const gebiete = n => n + (n === 1 ? ' Gebiet' : ' Gebiete'), loipen = n => n + (n === 1 ? ' Loipe' : ' Loipen');
const neuAm = TAGE.map(t => G.filter(g => g.t === t).length), summe = [];
neuAm.reduce((a, n, t) => summe[t] = a + n, 0);
const link = g => `<a href="${esc(g.pfad)}">${esc(g.name)}</a>`;
const kreise = (gs, r, k = '') => gs.map(g => `<circle class="p${k}" cx="${g.x}" cy="${g.y}" r="${r}"/>`).join('');

// Kartengrund als Bild, passend zu hell oder dunkel
const dunkel = matchMedia('(prefers-color-scheme: dark)'), grundBild = () => `entstehung/karte-${dunkel.matches ? 'dunkel' : 'hell'}.svg`;
const grund = () => `<image class="grund" width="1000" height="${H}" href="${grundBild()}"/>`;
dunkel.addEventListener('change', () => document.querySelectorAll('.ent .grund').forEach(b => b.setAttribute('href', grundBild())));

// Hinweis am Zeiger: naechster sichtbarer Punkt
const tip = $('tip');
const zeig = (e, h) => {
  tip.innerHTML = h; tip.hidden = false;
  tip.style.left = Math.max(6, Math.min(innerWidth - tip.offsetWidth - 6, e.clientX + 14)) + 'px';
  tip.style.top = Math.max(6, e.clientY - tip.offsetHeight - 12) + 'px';
};
const nah = (svg, sichtbar) => {
  const f = e => {
    const m = svg.getScreenCTM(), q = new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
    let b = null, d = (20 / m.a) ** 2;
    for (const g of G) if (sichtbar(g)) { const k = (g.x - q.x) ** 2 + (g.y - q.y) ** 2; if (k < d) { d = k; b = g; } }
    if (b) zeig(e, `<b>${esc(b.name)}</b><br>${esc(R[b.r].name)}<br>seit ${dat(b.t)}, ${loipen(b.n)}`); else tip.hidden = true;
  };
  svg.addEventListener('pointermove', f); svg.addEventListener('pointerdown', f);
  svg.addEventListener('pointerleave', () => tip.hidden = true);
};
addEventListener('scroll', () => tip.hidden = true, {passive: true});

// Film
const fm = $('fm'), regler = $('tag'); let tag = T, uhr = 0;
fm.innerHTML = grund() + `<g>${kreise(G, 5)}</g>`;
const ebene = fm.querySelector('g'), punkte = [...ebene.children], mehr = Math.max(...neuAm);
$('fb').innerHTML = neuAm.map(n => `<b style="height:${n ? Math.max(5, Math.sqrt(n / mehr) * 100) : 0}%"></b>`).join('');
const balken = [...$('fb').children];
regler.max = T;
$('fx').innerHTML = [0, Math.round(T / 2), T].map(t => `<span>${dat(t)}</span>`).join('');
const maxLand = Math.max(...LK.map(l => G.filter(g => land(g) === l).length));
const film = (t, laeuft) => {
  tag = t; regler.value = t; regler.setAttribute('aria-valuetext', dat(t));
  let letzt = t; while (!neuAm[letzt]) letzt--;
  punkte.forEach((c, i) => { const n = G[i].t; c.setAttribute('class', 'p' + (n > t ? ' x' : n === letzt ? ' n' : '') + (laeuft && n === t ? ' pop' : '')); });
  ebene.append(...punkte.filter((c, i) => G[i].t === letzt));
  balken.forEach((b, i) => b.className = i === letzt ? 'cur' : i <= t ? 'on' : '');
  $('fz').textContent = summe[t]; $('fd').textContent = dat(t);
  const rs = [...new Set(G.filter(g => g.t === letzt).map(g => R[g.r].name))], rest = rs.length - 4;
  $('fn').innerHTML = `<span class="neu">+${neuAm[letzt]}</span> ${letzt === t ? 'an diesem Tag' : 'zuletzt am ' + dat(letzt)}: ${rs.slice(0, 4).map(esc).join(', ')}${rest > 0 ? ` und ${rest} weitere Region${rest === 1 ? '' : 'en'}` : ''}`;
  $('fl').innerHTML = LK.map(l => { const n = G.filter(g => g.t <= t && land(g) === l).length; return `<li><span>${LN[l]}</span><b class="num">${n}</b><i style="width:${n / maxLand * 100}%"></i></li>`; }).join('');
};
const halt = () => { clearInterval(uhr); uhr = 0; $('play').textContent = 'Abspielen'; };
$('play').onclick = () => {
  if (uhr) return halt();
  if (tag === T) film(0, true);
  $('play').textContent = 'Pause';
  uhr = setInterval(() => { film(tag + 1, true); if (tag === T) halt(); }, Math.max(60, Math.min(260, 14000 / T)));
};
regler.oninput = () => { halt(); film(+regler.value); };
const AUSSCHNITT = {alles: [[0, 0, 1000, H], 5], alpen: [[20, H * .49, 960, H * .51], 4.5], start: [[440, H * .555, 300, 300 * H / 1000], 3]};
const zoom = z => {
  const [box, r] = AUSSCHNITT[z], k = Math.max(1, 560 / (fm.clientWidth || 560));
  fm.setAttribute('viewBox', box.join(' ')); punkte.forEach(c => c.setAttribute('r', r * k));
  document.querySelectorAll('.ent [data-z]').forEach(b => b.setAttribute('aria-pressed', b.dataset.z === z));
};
document.querySelectorAll('.ent [data-z]').forEach(b => b.onclick = () => zoom(b.dataset.z));
nah(fm, g => g.t <= tag);

// Etappen
const etappen = () => {
  $('eg').innerHTML = S.map((s, i) => {
    const neu = G.filter(g => g.e === i), alt = G.filter(g => g.e < i);
    return `<article><div class="ent-karte"><svg viewBox="0 0 1000 ${H}" role="img" aria-label="${esc(s.titel)}">${grund()}${kreise(alt, 9)}${kreise(neu, 13, ' n')}</svg></div>
      <div class="ent-zeile"><span class="mute">${spanne(s)}</span><span class="neu num">+${neu.length}</span></div><h2>${esc(s.titel)}<span class="mute num">zusammen ${alt.length + neu.length}</span></h2></article>`;
  }).join('');
  $('eg').querySelectorAll('svg').forEach((v, i) => nah(v, g => g.e <= i));
};

// Tagebuch
const tagebuch = () => {
  $('lg').innerHTML = S.map((s, i) => {
    const neu = G.filter(g => g.e === i), alt = G.filter(g => g.e < i), xs = neu.map(g => g.x), ys = neu.map(g => g.y);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    let w = Math.max(260, x1 - x0 + 90, (y1 - y0 + 90) * 1.4), h = w / 1.4;
    if (w > 1000) { w = 1000; h = H; }
    const x = Math.max(0, Math.min(1000 - w, (x0 + x1 - w) / 2)), y = Math.max(0, Math.min(H - h, (y0 + y1 - h) / 2)), k = w / 300;
    const je = {}; neu.forEach(g => (je[g.r] ??= []).push(g));
    const n = Object.keys(je).length;
    return `<li><time datetime="${iso(s.bis)}">${spanne(s)}<span>zusammen ${alt.length + neu.length}</span></time><span class="spur"></span><div class="t"><h2>${esc(s.titel)}</h2>
      <p><span class="neu">+${gebiete(neu.length)}</span> in ${n} ${n === 1 ? 'Region' : 'Regionen'}</p><details><summary>Alle Gebiete dieser Etappe</summary><dl>${Object.entries(je).map(([r, gs]) => `<div><dt>${esc(R[r].name)}</dt><dd>${gs.map(link).join(', ')}</dd></div>`).join('')}</dl></details></div>
      <div class="ent-karte"><svg viewBox="${[x, y, w, h].map(v => v.toFixed(1)).join(' ')}" role="img" aria-label="Lage: ${esc(s.titel)}">${grund()}${kreise(alt, 2.6 * k)}${kreise(neu, 4 * k, ' n')}</svg></div></li>`;
  }).join('');
  $('lg').querySelectorAll('svg').forEach((v, i) => nah(v, g => g.e <= i));
};
$('ent-q').oninput = e => {
  const q = e.target.value.trim().toLowerCase(), t = $('treffer');
  if (q.length < 2) { t.innerHTML = ''; return; }
  const im = g => g.name.toLowerCase().includes(q), m = G.filter(g => im(g) || R[g.r].name.toLowerCase().includes(q)).sort((a, b) => im(b) - im(a));
  t.innerHTML = m.length ? m.slice(0, 8).map(g => `<div>${link(g)} seit ${dat(g.t)}<br><span class="mute">${esc(R[g.r].name)}, ${loipen(g.n)}</span></div>`).join('') + (m.length > 8 ? `<p class="mute">und ${m.length - 8} weitere</p>` : '')
    : '<p>Dieses Gebiet kenne ich noch nicht.</p>';
};

// Kurve
const kv = $('kurve'), kum = LK.map(l => { let n = 0; const je = TAGE.map(() => 0); G.forEach(g => { if (land(g) === l) je[g.t]++; }); return je.map(v => n += v); });
let gewaehlt = T, xx = () => 0;
$('am').setAttribute('viewBox', `0 0 1000 ${H}`); $('am').innerHTML = grund() + '<g></g>';
const stand = t => {
  gewaehlt = t;
  $('am').querySelector('g').innerHTML = G.filter(g => g.t <= t).map(g => `<circle class="p" style="fill:var(--${land(g)})" cx="${g.x}" cy="${g.y}" r="8"/>`).join('');
  $('ad').textContent = gebiete(summe[t]) + ' am ' + dat(t);
  $('al').innerHTML = LK.map((l, i) => `<div><i style="background:var(--${l})"></i>${LN[l]}<b class="num">${kum[i][t]}</b></div>`).join('');
  const c = kv.querySelector('#cur'); if (c) { c.setAttribute('x1', xx(t)); c.setAttribute('x2', xx(t)); }
};
const kurve = () => {
  const w = kv.clientWidth, h = kv.clientHeight; if (!w) return;
  const l = 36, r = 8, o = 30, u = 30, schmal = w < 560, schritt = G.length > 1500 ? 500 : G.length > 300 ? 200 : 50, oben = G.length * 1.04;
  xx = t => l + (w - l - r) * t / T; const yy = v => h - u - (h - u - o) * v / oben;
  kv.setAttribute('viewBox', `0 0 ${w} ${h}`);
  let s = '';
  for (let v = schritt; v < oben; v += schritt) s += `<line x1="${l}" x2="${w - r}" y1="${yy(v)}" y2="${yy(v)}" stroke="var(--linie)"/><text class="m" x="0" y="${yy(v) + 4}">${v}</text>`;
  let unten = TAGE.map(() => 0);
  LK.forEach((k, i) => {
    const ob = unten.map((v, t) => v + kum[i][t]); let a = `M${xx(0)} ${yy(ob[0])}`;
    for (let t = 1; t <= T; t++) a += `H${xx(t)}V${yy(ob[t])}`;
    for (let t = T; t > 0; t--) a += `L${xx(t)} ${yy(unten[t])}H${xx(t)}V${yy(unten[t - 1])}H${xx(t - 1)}`;
    s += `<path d="${a}Z" fill="var(--${k})" stroke="var(--bg)" stroke-width="2"/>`; unten = ob;
  });
  // Die groessten Spruenge beschriften, mit Abstand zueinander
  const marken = [];
  TAGE.filter(t => t && neuAm[t] >= mehr / 4).sort((a, b) => neuAm[b] - neuAm[a]).forEach(t => { if (marken.length < (schmal ? 2 : 3) && marken.every(m => Math.abs(xx(m) - xx(t)) > 200)) marken.push(t); });
  for (const t of marken) {
    const x = `+${neuAm[t]} am ${dat(t)}`, breit = x.length * 7.6, links = xx(t) + 7 + breit > w - r;
    let e = t; if (!links) while (e < T && xx(e) < xx(t) + 7 + breit) e++;
    const y = yy(summe[e]) - 10;
    s += `<line x1="${xx(t) + 1}" x2="${xx(t) + 1}" y1="${yy(summe[t])}" y2="${y - 10}" stroke="var(--grenz)"/><text x="${xx(t) + (links ? -7 : 7)}" y="${y}"${links ? ' text-anchor="end"' : ''}>${x}</text>`;
  }
  for (const a of schmal ? [0, .5, 1] : [0, .25, .5, .75, 1]) s += `<text class="m" x="${xx(Math.round(a * T))}" y="${h - 8}" text-anchor="${a === 0 ? 'start' : a === 1 ? 'end' : 'middle'}">${dat(Math.round(a * T), {day: 'numeric', month: schmal ? 'short' : 'long'})}</text>`;
  kv.innerHTML = s + `<line id="cur" y1="${o - 10}" y2="${h - u}" stroke="var(--ink)" stroke-width="1.5"/>`; stand(gewaehlt);
};
const zeigTag = e => {
  const b = kv.getBoundingClientRect(), t = Math.max(0, Math.min(T, Math.round((e.clientX - b.left - 36) / (b.width - 44) * T)));
  if (t !== gewaehlt) stand(t);
  zeig(e, `<b>${dat(t)}</b><br>${gebiete(summe[t])}${neuAm[t] ? ', +' + neuAm[t] + ' an diesem Tag' : ''}`);
};
kv.addEventListener('pointermove', zeigTag); kv.addEventListener('pointerdown', zeigTag);
kv.addEventListener('pointerleave', () => { tip.hidden = true; stand(T); });
nah($('am'), g => g.t <= gewaehlt);
const groesse = new ResizeObserver(kurve);
const laender = () => {
  const bl = {}; G.forEach(g => { const {land: l, bl: b} = R[g.r], k = l === 'CH' ? 'Schweiz' : l === 'LI' ? 'Liechtenstein' : b || LN[l]; (bl[k] ??= [0, land(g)])[0]++; });
  const reihe = Object.entries(bl).sort((a, b) => b[1][0] - a[1][0]);
  $('bl').innerHTML = reihe.map(([k, [n, l]]) => `<li><span>${esc(k)}</span><i style="width:${n / reihe[0][1][0] * 100}%;background:var(--${l})"></i><b class="num">${n}</b></li>`).join('');
};

// Umschalten; die Ansicht steht in der Adresse (#etappen)
const START = {film: () => { zoom('alles'); film(T); }, etappen, tagebuch, kurve: () => { groesse.observe(kv); laender(); }}, gebaut = {};
const wechsel = () => {
  const h = location.hash.slice(1), v = Object.keys(START).find(k => k === h) || 'film';
  if (v !== 'film') halt();
  document.querySelectorAll('.ent .ent-ansicht').forEach(s => s.hidden = s.id !== 'v-' + v);
  document.querySelectorAll('.ent [data-v]').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === v));
  if (!gebaut[v]) { gebaut[v] = true; START[v](); }
};
// Die Seite hat eine Basisadresse (/): die Raute muss an den eigenen Pfad
document.querySelectorAll('.ent [data-v]').forEach(b => b.onclick = () => { history.replaceState(null, '', location.pathname + '#' + b.dataset.v); wechsel(); });
addEventListener('hashchange', wechsel);
document.querySelector('.ent-wahl').hidden = false;
wechsel();
})();
