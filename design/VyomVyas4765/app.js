// Tartarus interface prototype. Plain JS, no build step.
// URL parameters: screen, tab (results), state (history: empty, notfound: error), theme (day | night).
const q = new URLSearchParams(location.search);
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const D = window.TARTARUS_DATA;

/* ---------- bit-plane sprite sheet (32 planes packed in assets/planes.png) ---------- */
const PLANE_URLS = {};
const loadPlanes = (() => {
  const sheet = new Image();
  sheet.onload = () => {
    const cv = document.createElement('canvas');
    cv.width = 256; cv.height = 256;
    const ctx = cv.getContext('2d');
    ['r', 'g', 'b', 'a'].forEach((ch, row) => {
      for (let b = 0; b < 8; b++) {
        ctx.drawImage(sheet, (7 - b) * 256, row * 256, 256, 256, 0, 0, 256, 256);
        PLANE_URLS[ch + b] = cv.toDataURL('image/png');
      }
    });
    document.documentElement.style.setProperty('--plane-r2', `url(${PLANE_URLS.r2})`);
    $$('img[data-plane]').forEach(img => { img.src = PLANE_URLS[img.dataset.plane]; });
    $$('[data-plane-mask]').forEach(el => el.style.setProperty('--src', `url(${PLANE_URLS[el.dataset.planeMask]})`));
  };
  sheet.src = 'assets/planes.png';
})();

/* ---------- theme ---------- */
const root = document.documentElement;
let theme = q.get('theme') || localStorage.getItem('tartarus-theme') || 'night';
function setTheme(t) {
  theme = t; root.className = t;
  const btn = $('#theme');
  btn.setAttribute('aria-label', t === 'night' ? 'Switch to day mode' : 'Switch to night mode');
  btn.querySelector('use').setAttribute('href', t === 'night' ? '#i-sun' : '#i-moon');
  const mm = $('#mm-theme');
  if (mm) { mm.querySelector('use').setAttribute('href', t === 'night' ? '#i-sun' : '#i-moon'); mm.querySelector('span').textContent = t === 'night' ? 'Day mode' : 'Night mode'; }
  try { localStorage.setItem('tartarus-theme', t); } catch {}
}
setTheme(theme);
if (q.has('export')) document.body.classList.add('export');
$('#theme').addEventListener('click', () => setTheme(theme === 'night' ? 'day' : 'night'));

/* ---------- router ---------- */
const screen = q.get('screen') || 'upload';
$$('[data-screen]').forEach(s => s.classList.toggle('on', s.dataset.screen === screen));
$$('[data-nav]').forEach(a => { if (a.dataset.nav.split(' ').includes(screen)) a.setAttribute('aria-current', 'page'); });

/* ---------- phone menu: the hamburger opens a sheet with the nav, the theme switch and the 24-hour note ---------- */
const menuBtn = $('.nav-menu'), menu = $('#mobile-menu');
function setMenu(open) {
  menu.hidden = !open;
  menuBtn.setAttribute('aria-expanded', String(open));
  menuBtn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  menuBtn.querySelector('use').setAttribute('href', open ? '#i-x' : '#i-menu');
  document.body.classList.toggle('menu-open', open);
}
menuBtn.addEventListener('click', () => setMenu(menu.hidden));
addEventListener('keydown', e => { if (e.key === 'Escape' && !menu.hidden) { setMenu(false); menuBtn.focus(); } });
matchMedia('(min-width: 861px)').addEventListener('change', e => { if (e.matches) setMenu(false); });
$('#mm-theme').addEventListener('click', () => setTheme(theme === 'night' ? 'day' : 'night'));
// ?menu=open shows the expanded state for review and export; only on phone widths, where the menu exists
if (q.get('menu') === 'open' && matchMedia('(max-width: 860px)').matches) setMenu(true);

/* ---------- passphrase: show / hide ---------- */
const pw = $('#pw'), pwBtn = $('#pw-toggle');
if (pw && pwBtn) pwBtn.addEventListener('click', () => {
  const show = pw.type === 'password';
  pw.type = show ? 'text' : 'password';
  pwBtn.setAttribute('aria-pressed', String(show));
  pwBtn.setAttribute('aria-label', show ? 'Hide passphrase' : 'Show passphrase');
  pwBtn.querySelector('use').setAttribute('href', show ? '#i-eye-off' : '#i-eye');
  pw.focus();
});
const titles = { upload: 'Analyze an image', analysis: 'Analyzing', results: 'challenge.png', history: 'History', wiki: 'Bit plane steganography', cheatsheet: 'Cheatsheet', notfound: 'Not found', limited: 'Slow down' };
document.title = `${titles[screen] || 'Tartarus'} | Tartarus`;

/* ---------- hero: the red channel's 8 bit planes ---------- */
const stage = $('#stage'), stack = $('#stack');
if (screen === 'upload' && stage) {
  const hex = h => [1, 3, 5].map(k => parseInt(h.slice(k, k + 2), 16));
  const mix = (a, b, t) => { const A = hex(a), B = hex(b); return `rgb(${A.map((v, k) => Math.round(v + (B[k] - v) * t)).join(' ')})`; };
  const planes = [];
  for (let i = 7; i >= 0; i--) {
    const t = i / 7, el = document.createElement('div');
    el.className = 'plane' + (i === 0 ? ' flag' : '');
    el.style.setProperty('--i', i);
    el.dataset.planeMask = `r${i}`;
    if (PLANE_URLS[`r${i}`]) el.style.setProperty('--src', `url(${PLANE_URLS[`r${i}`]})`);
    // night: deep crimson at R7, pale rose at the flag plane. day: sumi ink at R7, crimson at the flag plane.
    el.style.setProperty('--c1', i === 0 ? '#ffffff' : mix('#ffc4ce', '#e3123d', t));
    el.style.setProperty('--c2', i === 0 ? '#ffd3da' : mix('#ff6c84', '#5c0619', t));
    el.style.setProperty('--d1', i === 0 ? '#d4183a' : mix('#c0213c', '#2a1f1c', t));
    el.style.setProperty('--d2', i === 0 ? '#8a1229' : mix('#7a1428', '#120d0b', t));
    el.innerHTML = `<div class="glass"></div><div class="bits"></div><div class="scan"></div><span class="tag">R${i}</span>`;
    stack.appendChild(el); planes.push({ el, i });
  }
  for (let k = 0; k < 34; k++) {
    const m = document.createElement('i'); m.className = 'mote';
    m.style.cssText = `left:${10 + Math.random() * 80}%;top:${25 + Math.random() * 65}%;--dx:${(Math.random() - .5) * 60}px;animation-duration:${7 + Math.random() * 9}s;animation-delay:${-Math.random() * 12}s;scale:${.6 + Math.random()}`;
    stage.appendChild(m);
  }
  const BASE = { rx: 58, rz: -42 };
  let rx = BASE.rx, rz = BASE.rz, vx = 0, vy = 0, drag = null, idleSince = -1e9, hover = 0, hoverT = 0;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const clamp = v => Math.max(12, Math.min(82, v));
  function frame(t) {
    hover += (hoverT - hover) * 0.07;
    if (!drag) {
      rx = clamp(rx + vy); rz += vx; vx *= 0.94; vy *= 0.94;
      if (t - idleSince > 1600) {
        const sw = still ? 0 : Math.sin(t / 2600) * 8, sw2 = still ? 0 : Math.sin(t / 3900) * 3;
        rx += (BASE.rx + sw2 - rx) * 0.02; rz += (BASE.rz + sw - rz) * 0.02;
      }
    }
    const gap = 30 + (still ? 0 : Math.sin(t / 1500) * 4) + hover * 18;
    stack.style.transform = `rotateX(${rx}deg) rotateZ(${rz}deg)`;
    for (const p of planes) p.el.style.transform = `translateZ(${(7 - p.i) * gap}px)`;
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  stage.addEventListener('pointerenter', () => hoverT = 1);
  stage.addEventListener('pointerleave', () => hoverT = 0);
  stage.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY }; stage.setPointerCapture(e.pointerId); stage.style.cursor = 'grabbing'; hoverT = 1; });
  stage.addEventListener('pointermove', e => {
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag = { x: e.clientX, y: e.clientY };
    vx = dx * 0.35; vy = -dy * 0.25; rx = clamp(rx + vy); rz += vx;
  });
  const release = () => { if (!drag) return; drag = null; idleSince = performance.now(); stage.style.cursor = ''; };
  stage.addEventListener('pointerup', release); stage.addEventListener('pointercancel', release);
}

/* ---------- results: sliding tabs ---------- */
const tabs = $$('.tab'), ind = $('.tab-ind');
function showTab(name) {
  tabs.forEach(t => t.setAttribute('aria-selected', String(t.dataset.tab === name)));
  $$('[data-panel]').forEach(p => p.hidden = p.dataset.panel !== name);
  const on = tabs.find(t => t.dataset.tab === name);
  if (on && ind) { ind.style.width = on.offsetWidth + 'px'; ind.style.transform = `translateX(${on.offsetLeft - 4}px)`; }
}
if (screen === 'results') {
  tabs.forEach(t => t.addEventListener('click', () => showTab(t.dataset.tab)));
  showTab(q.get('tab') || 'findings');
  document.fonts.ready.then(() => showTab($('.tab[aria-selected="true"]').dataset.tab));
  addEventListener('resize', () => showTab($('.tab[aria-selected="true"]')?.dataset.tab || 'findings'));
  addEventListener('keydown', e => { const n = Number(e.key); if (n >= 1 && n <= 4 && !e.target.closest('input')) showTab(tabs[n - 1].dataset.tab); });
}

/* ---------- results: 32 bit planes + viewer ---------- */
const pgrid = $('#pgrid');
if (pgrid) {
  let ch = 'r', bit = 0;
  const pick = (c, b) => {
    ch = c; bit = b;
    const pv = $('#pv-img');
    pv.dataset.plane = c + b;
    if (PLANE_URLS[c + b]) pv.src = PLANE_URLS[c + b];
    $('#pv-name').textContent = c.toUpperCase() + b;
    $('#pv-bit').value = b; $('#pv-bitv').textContent = b;
    $$('#pv-ch button').forEach(x => x.setAttribute('aria-pressed', String(x.textContent.toLowerCase() === c)));
    $$('.ptile').forEach(x => x.classList.toggle('sel', x.dataset.p === c + b));
    $('.pviewer .stamp').hidden = c + b !== 'r0';
  };
  let h = '<span class="lab ch"></span>' + [7, 6, 5, 4, 3, 2, 1, 0].map((b, k) => `<span class="lab${k < 4 ? ' hide-sm' : ''}">${b}</span>`).join('');
  for (const c of 'rgba') {
    h += `<span class="lab ch">${c.toUpperCase()}</span>`;
    for (let b = 7; b >= 0; b--) h += `<button class="ptile${b > 3 ? ' hide-sm' : ''}" data-p="${c}${b}" aria-label="${c.toUpperCase()} plane ${b}"><img data-plane="${c}${b}" alt="">${c + b === 'r0' ? '<span class="mark"></span>' : ''}</button>`;
  }
  pgrid.innerHTML = h;
  pgrid.addEventListener('click', e => { const t = e.target.closest('.ptile'); if (t) pick(t.dataset.p[0], Number(t.dataset.p[1])); });
  $('#pv-bit').addEventListener('input', e => pick(ch, Number(e.target.value)));
  $$('#pv-ch button').forEach(x => x.addEventListener('click', () => pick(x.textContent.toLowerCase(), bit)));
  addEventListener('keydown', e => {
    if (e.target.closest('input') || $('[data-panel="planes"]').hidden) return;
    if (e.key === 'ArrowLeft') pick(ch, Math.min(7, bit + 1));
    if (e.key === 'ArrowRight') pick(ch, Math.max(0, bit - 1));
  });
  pick('r', 0);
}

/* ---------- results: hex viewer, real bytes of challenge.png ---------- */
const hexBox = $('#hex');
if (hexBox && D) {
  const FLAG0 = 0x6f835, FLAG1 = FLAG0 + 24, ZIP0 = D.zip_offset, IEND0 = 0x6f803;
  const cls = off => off >= FLAG0 && off < FLAG1 ? 'b-flag' : off >= ZIP0 ? 'b-zip' : off < 8 ? 'b-sig' : (off >= IEND0 + 4 && off < IEND0 + 8) || (off >= 0x0c && off < 0x10) || (off >= 0x25 && off < 0x29) ? 'b-chunk' : off < 0x60 ? '' : 'b-dim';
  const row = ([off, hx, asc]) => {
    const bytes = hx.split(' ');
    const b = bytes.map((x, k) => `<span class="${cls(off + k)}${k === 8 ? ' g' : ''}">${x.toUpperCase()}</span>`).join(' ');
    const a = [...asc].map((x, k) => `<span class="${cls(off + k)}">${x.replace('<', '&lt;')}</span>`).join('');
    return `<div class="hex-row"><span class="hex-off">${off.toString(16).toUpperCase().padStart(8, '0')}</span><span class="hex-bytes">${b}</span><span class="hex-ascii">${a}</span></div>`;
  };
  hexBox.innerHTML = D.head.map(row).join('') +
    `<div class="hex-gap">456,576 bytes of compressed pixels (IDAT)</div>` + D.tail.map(row).join('');
}

/* ---------- wiki: real planes strip ---------- */
const strip = $('#strip');
if (strip) strip.innerHTML = [7, 6, 5, 4, 3, 2, 1, 0].map(b => `<div class="${b === 0 ? 'hit' : ''}"><img data-plane="r${b}" alt="Red plane ${b}">R${b}</div>`).join('');

/* ---------- states ---------- */
const state = q.get('state');
$$('[data-state]').forEach(el => el.hidden = (state === 'empty') !== (el.dataset.state === 'empty'));
if (screen === 'notfound' && state === 'error') {
  $('[data-code]').textContent = '500';
  $('[data-title]').textContent = 'Our side broke, not your image.';
  $('[data-body]').innerHTML = 'A worker stopped answering while it read your file. Nothing was lost: your upload is still queued and will run again on its own.';
  $('[data-req]').hidden = false;
  $('.lost .actions').innerHTML = '<button class="btn btn-primary" type="button">Try again</button><a class="btn btn-outline" href="?screen=history">Open history</a>';
}
if (screen === 'limited' && !q.has('static')) {
  let s = 252; const c = $('#count');
  setInterval(() => { s = Math.max(0, s - 1); c.textContent = `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`; }, 1000);
}

/* ---------- keyboard ---------- */
addEventListener('keydown', e => {
  if (e.key === '/' && !e.target.closest('input')) { const i = $('[data-screen].on input'); if (i) { e.preventDefault(); i.focus(); } }
});

/* ---------- cherry blossom: a tree grown in code that arches over the hero; its petals fall past the stack ---------- */
(function () {
  const host = document.querySelector('[data-canopy]');
  if (host) {
    // one scene laid out in the proportions of an ink-and-blossom print (735 x 414): branches in two corners,
    // misty mountains and a torii over water on the left, a pagoda against the moon on the right
    let seed = 7;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
    const r = (a, b) => a + rnd() * (b - a);
    const petal = 'M0-3C-6-9-8-19-3-24L0-21.5 3-24C8-19 6-9 0-3Z';
    const TORII = 'M-25-41Q0-37 25-41L24-37Q0-34-24-37ZM-19-31H19V-28.5H-19ZM-15-36H-11.5V2H-15ZM11.5-36H15V2H11.5ZM-1.2-36H1.2V-31H-1.2Z';
    const box = (x0, y0, x1, y1) => `M${x0} ${y0}H${x1}V${y1}H${x0}Z`;
    const roof = (y, w, h) => `M${-w} ${y - 8}C${-w * .82} ${y - 1} ${-w * .56} ${y + 1} ${-w * .3} ${y - h * .42}L${-w * .15} ${y - h}H${w * .15}L${w * .3} ${y - h * .42}C${w * .56} ${y + 1} ${w * .82} ${y - 1} ${w} ${y - 8}L${w * .93} ${y - 3}Q0 ${y + 6} ${-w * .93} ${y - 3}Z`;
    const slats = (x0, x1, y0, y1, step) => { let o = ''; for (let x = x0; x <= x1; x += step) o += box(x - .6, y0, x + .6, y1); return o; };
    const tier = (yb, yt, hw, rail) => `<path class="pg-wall" d="${box(-hw, yt, hw, yb)}"/><path d="${slats(-hw + 2, hw - 2, yt, yb, 5) + box(-hw - 5, rail, hw + 5, rail + 2) + slats(-hw - 4, hw + 4, rail - 4, rail, 3) + box(-hw - 5, rail - 5, hw + 5, rail - 4) + box(-hw - 1, yt, hw + 1, yt + 3)}"/>`;
    const PAGODA = `<path d="${box(-42, -6, 42, 0) + box(-36, -10, 36, -6)}"/>` + tier(-10, -48, 24, -22) + `<path d="${roof(-48, 54, 17)}"/>`
      + tier(-63, -86, 19, -72) + `<path d="${roof(-86, 45, 15)}"/>` + tier(-99, -120, 14, -108) + `<path d="${roof(-120, 37, 13)}"/>`
      + `<path d="${box(-1.3, -176, 1.3, -132) + [-168, -163, -158, -153, -148, -143, -138].map(y => box(-4.5, y, 4.5, y + 1.4)).join('')}"/><ellipse cx="0" cy="-179" rx="2.4" ry="3.4"/>`;
    const cloud = (x, y, w, k) => `<g transform="translate(${x} ${y}) scale(${k})">${[[0, 0, w * .5, 9], [w * .18, -7, w * .26, 9], [w * .42, -10, w * .22, 10], [w * .62, -5, w * .24, 8], [w * .3, 4, w * .44, 5]].map(([cx, cy, rx, ry]) => `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}"/>`).join('')}</g>`
      + `<rect x="${x - w * .55 * k}" y="${y + 12 * k}" width="${w * 1.3 * k}" height="${1.4 * k}" rx="1"/><rect x="${x - w * .2 * k}" y="${y + 17 * k}" width="${w * .9 * k}" height="${1 * k}" rx="1"/>`;
    const wood = list => list.map(([d, w]) => `<path class="wood" d="${d}" stroke-width="${w}"/>`).join('');
    const blooms = list => list.map(([x, y, n, sp, R]) => {
      let o = '';
      for (let k = 0; k < n; k++) {
        const a = r(0, 6.28), d = Math.sqrt(rnd()) * sp, fx = (x + Math.cos(a) * d).toFixed(1), fy = (y + Math.sin(a) * d * .75).toFixed(1);
        o += rnd() < .16 ? `<circle class="bud c${k % 3}" cx="${fx}" cy="${fy}" r="${(R * .3).toFixed(1)}"/>`
          : `<use href="#sk" class="c${Math.floor(r(0, 3))}" transform="translate(${fx} ${fy}) rotate(${r(0, 72).toFixed(0)}) scale(${(r(.6, 1) * R / 24).toFixed(3)})"/>`;
      }
      return o;
    }).join('');
    const tree = (x, y, s) => `<rect x="${x - .4 * s}" y="${y - 7 * s}" width="${.8 * s}" height="${7 * s}"/><ellipse cx="${x}" cy="${y - 7 * s}" rx="${5 * s}" ry="${1.8 * s}"/><ellipse cx="${x - s}" cy="${y - 10 * s}" rx="${3.8 * s}" ry="${1.6 * s}"/><ellipse cx="${x + .5 * s}" cy="${y - 12.6 * s}" rx="${2.4 * s}" ry="${1.3 * s}"/>`;
    const BR_WOOD = [
      ['M745 342L712 350', 10], ['M712 350L684 347', 8.5], ['M684 347L652 359', 7], ['M652 359L622 365', 6], ['M622 365L592 378', 5],
      ['M592 378L560 384', 4], ['M560 384L530 395', 3], ['M530 395L500 399', 2.2], ['M500 399L478 404', 1.5],
      ['M712 350L716 326', 3.5], ['M716 326L728 306', 2.2], ['M684 347L670 322', 4], ['M670 322L654 302', 2.6], ['M654 302L644 290', 1.5],
      ['M622 365L606 340', 3.2], ['M606 340L590 322', 2], ['M590 322L578 306', 1.3], ['M652 359L640 376', 2], ['M592 378L580 395', 1.6], ['M560 384L548 372', 1.4]];
    const BR_BLOOM = [
      [728, 304, 5, 12, 8], [716, 330, 4, 10, 7], [700, 352, 4, 12, 7.5], [652, 296, 5, 12, 8], [670, 324, 3, 9, 6.5], [684, 350, 3, 10, 7],
      [578, 304, 4, 10, 6.5], [600, 336, 3, 9, 6], [622, 368, 4, 11, 7], [640, 378, 3, 9, 6.5], [580, 396, 3, 9, 6], [548, 370, 2, 7, 5.5],
      [560, 388, 3, 9, 6], [530, 396, 3, 8, 5.5], [480, 404, 2, 5, 4], [736, 362, 4, 12, 8], [700, 382, 3, 10, 7]];
    // blossom all along the main limb as well, not only at the twig tips
    BR_BLOOM.push([738, 344, 5, 12, 8], [712, 352, 5, 12, 7.5], [668, 354, 5, 12, 7.5], [637, 362, 5, 12, 7], [607, 372, 5, 12, 7],
      [576, 381, 4, 11, 6.5], [545, 390, 4, 10, 6], [515, 397, 4, 9, 5.5], [492, 401, 3, 7, 5], [662, 312, 3, 9, 6], [596, 330, 3, 8, 5.5]);
    const bottomRight = wood(BR_WOOD) + blooms(BR_BLOOM);
    // the top-left bough is the same tree mirrored, flattened and kept high so it stays above the headline
    const tlPt = (x, y) => [735 - x, (y - 342) * .5 + 44];
    const topLeft = wood(BR_WOOD.map(([d, w]) => [d.replace(/(-?[\d.]+) (-?[\d.]+)/g, (m, x, y) => tlPt(+x, +y).map(v => v.toFixed(1)).join(' ')), w]))
      + blooms(BR_BLOOM.map(([x, y, n, sp, R]) => [...tlPt(x, y), n, sp, R]));
    const fit = innerWidth <= 860 ? 'xMaxYMax' : 'xMidYMid';
    const W = 362;   // waterline, before the landscape is lifted
    host.innerHTML = `<svg viewBox="0 0 735 414" preserveAspectRatio="${fit} slice" focusable="false">
      <defs><g id="sk">${[0, 72, 144, 216, 288].map(a => `<path d="${petal}" transform="rotate(${a})"/>`).join('')}<circle r="3.4" class="core"/></g><radialGradient id="moonG" cx=".42" cy=".38" r=".62"><stop offset="0" stop-color="var(--moon-hi)"/><stop offset=".7" stop-color="var(--moon-c)"/><stop offset=".93" stop-color="var(--moon-c)" stop-opacity=".85"/><stop offset="1" stop-color="var(--moon-c)" stop-opacity="0"/></radialGradient><radialGradient id="halo"><stop offset=".6" stop-color="var(--moon-c)" stop-opacity=".35"/><stop offset="1" stop-color="var(--moon-c)" stop-opacity="0"/></radialGradient><filter id="soft" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="2.4"/></filter></defs>
      <g class="cloud" filter="url(#soft)">${cloud(650, 40, 120, 1)}${cloud(590, 78, 80, .8)}${cloud(720, 92, 70, .7)}</g>
      <g transform="translate(0 -46)">
        <circle class="moon-halo" cx="680" cy="195" r="128" fill="url(#halo)"/><circle class="moon" cx="680" cy="195" r="92" fill="url(#moonG)"/><g class="moon-mark"><ellipse cx="650" cy="170" rx="26" ry="9"/><ellipse cx="700" cy="215" rx="32" ry="7"/><ellipse cx="668" cy="238" rx="18" ry="5"/></g>
        <g class="cloud" filter="url(#soft)">${cloud(40, 212, 70, .8)}${cloud(560, 262, 60, .6)}</g>
        <g class="h1"><path id="m1" d="M0 262L20 252Q45 240 62 240L75 234 88 241Q110 250 130 262 150 270 168 272L190 268 205 274Q240 290 275 312 300 326 330 340 345 350 360 362L0 362Z"/>
          <path id="m3" d="M370 362Q410 346 450 340 490 332 530 337 570 328 605 318 640 322 680 314 710 316 735 310L735 362Z"/></g>
        <g class="h2"><path id="m2" d="M0 300Q25 288 45 290 70 282 95 296 120 306 150 304 175 300 200 312 235 326 265 342 285 352 300 362L0 362Z"/>${tree(14, 292, 1.5)}${tree(30, 290, 1.2)}</g>
        <g class="h3"><path d="M0 330Q20 322 40 330 62 340 80 352 90 358 96 362L0 362ZM150 362Q160 354 172 353 186 354 196 362ZM600 362Q630 350 660 345 700 338 735 340L735 362Z"/>${tree(16, 331, 2.2)}${tree(34, 333, 1.8)}${tree(54, 340, 1.5)}${tree(166, 355, 1.4)}${tree(180, 355, 1.1)}</g>
        <rect class="water" x="0" y="${W}" width="735" height="100"/>
        <g class="refl" transform="translate(0 ${W}) scale(1 -.5) translate(0 ${-W})"><use href="#m1"/><use href="#m2"/><use href="#m3"/></g>
        <path class="ripples" d="M20 372H120M160 380H300M60 392H200M400 376H560M480 398H700M250 404H420M330 386H380M520 388H640M90 414H260M600 412H720M300 424H460M40 432H150"/>
        <g class="mark torii"><path d="${TORII}" transform="translate(105 ${W}) scale(1.45)"/></g><g class="mark pagoda" transform="translate(700 342) scale(1.02)">${PAGODA}</g>
        <g class="mark reflect"><path d="${TORII}" transform="translate(105 ${W + 1}) scale(1.45 -.9)"/></g><g class="mark reflect pagoda" transform="translate(700 ${W + 1}) scale(1.02 -.28)">${PAGODA}</g>
      </g>
      <g class="bough tl">${topLeft}</g><g class="bough br">${bottomRight}</g></svg>`;
  }
  // petals on the wind: each one drifts left on a gusting breeze, sways, and tumbles in 3D
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fliers = [];
  document.querySelectorAll('[data-petals]').forEach(el => {
    const n = +el.dataset.petals || 8;
    for (let k = 0; k < n; k++) {
      const p = document.createElement('i'), z = Math.random();           // z: 0 far, 1 near
      p.className = 'petal' + (z > .82 ? ' near' : z < .35 ? ' far' : '');
      el.appendChild(p);
      fliers.push({ el: p, host: el, z, x: Math.random(), y: Math.random(), ph: Math.random() * 6.3, sp: .6 + z * .9, spin: (Math.random() - .5) * 2, size: 7 + z * 9 });
    }
  });
  if (fliers.length) {
    let last = performance.now();
    const step = t => {
      const dt = Math.min(.05, (t - last) / 1000); last = t;
      const gust = .55 + .45 * Math.sin(t / 3100) + .25 * Math.sin(t / 1270);   // the wind rises and falls
      for (const f of fliers) {
        const w = f.host.clientWidth || 1, h = f.host.clientHeight || 1;
        if (!still) {
          f.x -= dt * f.sp * (.035 + .05 * gust);
          f.y += dt * f.sp * (.022 + .012 * Math.sin(t / 900 + f.ph));
          if (f.x < -.05 || f.y > 1.05) { const side = Math.random() < .65; f.x = side ? 1.05 : Math.random(); f.y = side ? Math.random() * .9 : -.05; }   // re-enter from the right edge at any height, or from the top
        }
        const sway = Math.sin(t / 700 + f.ph) * 14 * f.sp, a = t / 1000 * f.sp;
        f.el.style.width = f.size + 'px'; f.el.style.height = f.size * .72 + 'px';
        f.el.style.transform = `translate3d(${(f.x * w + sway).toFixed(1)}px, ${(f.y * h).toFixed(1)}px, 0) rotate(${(a * 60 * f.spin + f.ph * 57).toFixed(0)}deg) rotate3d(1, .3, 0, ${(Math.sin(a * 1.7 + f.ph) * 70).toFixed(0)}deg)`;
      }
      if (!still) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
})();
