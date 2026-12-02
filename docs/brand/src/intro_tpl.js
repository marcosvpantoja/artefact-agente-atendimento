/* Empório da Música: abertura da marca (ao carregar a página) e violão tocando (nova conversa).
   Gerado por docs/brand/proposta-twos/src/make_intro.py. Desenho em SVG, sem imagens. */
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const CSS = `
#teo-intro{position:fixed;inset:0;z-index:10000;display:grid;place-items:center;overflow:hidden;cursor:pointer;
 --cream:#F3EBDD;--terra:#C9653F;--ipe:#E2A93B;--bg:#F3EBDD;--fg:#2B1B12;--hole:#2B1B12;--str:#F3EBDD;--neck:#2B1B12;--head:#2F4636;--hand:#56704F;
 background:var(--bg);transition:opacity .45s ease}
#teo-intro.dark{--bg:#1E1611;--fg:#F3EBDD;--hole:#0B0705;--neck:#4A3426;--head:#4D7358;--hand:#7E9A72;--terra:#D2714A}
#teo-intro.out{opacity:0;pointer-events:none}
#teo-intro svg{overflow:visible}
#teo-intro .logo{width:min(84vw,860px)}
#teo-intro .guitar{width:min(80vw,520px);max-height:78vh;height:auto}
#teo-intro .l1,#teo-intro .l2{fill:var(--fg)}
#teo-intro .mv{transform-box:view-box;transform-origin:0 0}
#teo-intro .grain{position:absolute;inset:-50%;pointer-events:none;opacity:.22;mix-blend-mode:multiply;
 background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='220'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='0 0 0 0 0.17 0 0 0 0 0.1 0 0 0 0 0.07 0 0 0 1.1 -0.25'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
 animation:teo-g .5s steps(4) infinite}
#teo-intro.dark .grain{mix-blend-mode:screen;filter:invert(1);opacity:.1}
@keyframes teo-g{0%{transform:translate(0,0)}25%{transform:translate(-3%,2%)}50%{transform:translate(2%,-3%)}75%{transform:translate(-2%,-1%)}}`;
  const DEFS = `<svg width="0" height="0" style="position:absolute"><defs>
 <filter id="ti-boil" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence class="ti-bt" type="fractalNoise" baseFrequency=".03" numOctaves="2" seed="1"/><feDisplacementMap in="SourceGraphic" scale="4"/></filter>
 <clipPath id="ti-hc"><circle r="46"/></clipPath>
 <g id="ti-n1"><ellipse cx="0" cy="0" rx="12" ry="8.5" transform="rotate(-22)"/><rect x="8" y="-46" width="4.5" height="45"/><path d="M 8,-46 C 22,-38 32,-28 26,-10 C 26,-22 18,-30 8,-33 Z"/></g>
 <g id="ti-n2"><ellipse cx="0" cy="0" rx="12" ry="8.5" transform="rotate(-22)"/><ellipse cx="34" cy="-6" rx="12" ry="8.5" transform="rotate(-22 34 -6)"/><rect x="8" y="-46" width="4.5" height="45"/><rect x="42" y="-52" width="4.5" height="45"/><path d="M 8,-46 L 46.5,-52 L 46.5,-42 L 8,-36 Z"/></g>
</defs></svg>`;
  const LOGO = `<svg class="logo" viewBox="-60 -1500 %W1% 2200" aria-label="Empório da Música" role="img">
 <mask id="ti-m" maskUnits="userSpaceOnUse" x="-4000" y="-6000" width="16000" height="12000">
  <rect x="-4000" y="-6000" width="16000" height="12000" fill="#fff"/><circle cx="%CX%" cy="%CY%" r="%HR%" fill="#000"/></mask>
 <g mask="url(#ti-m)">%L1%</g>
 <g transform="translate(%X2%,%Y2%) scale(%S2%)"><g class="l2">%L2%</g></g>
 <g filter="url(#ti-boil)"><g class="notes"></g><g class="gs mv">%GUITAR%</g></g></svg>`;
  const GUITAR = `<svg class="guitar" viewBox="-340 -440 680 700" aria-label="Violão tocando" role="img">
 <g filter="url(#ti-boil)"><g class="notes"></g><g class="g1">%GUITAR%</g>
  <g class="hand"><path d="M 0,0 C 18,-20 52,-18 62,4 C 70,22 50,40 24,38 C 6,36 -6,18 0,0 Z" fill="var(--hand)"/></g></g></svg>`;

  function isDark() {
    if (document.body && document.body.classList.contains('dark')) return true;
    let saved = null; try { saved = localStorage.getItem('teo-theme'); } catch (e) {}
    return saved ? saved === 'dark' : true;  // tema escuro é o padrão (D-62)
  }
  function overlay(html) {
    if (!document.getElementById('teo-intro-css')) {
      const s = document.createElement('style'); s.id = 'teo-intro-css'; s.textContent = CSS; document.head.appendChild(s);
    }
    const old = document.getElementById('teo-intro'); if (old) old.remove();
    const o = document.createElement('div'); o.id = 'teo-intro'; if (isDark()) o.classList.add('dark');
    o.innerHTML = DEFS + '<div class="grain"></div>' + html;
    document.body.appendChild(o);
    return o;
  }
  // ---- animação comum: cordas vibrando, notas subindo, contorno "fervendo" ----
  function strings(root) {
    const xs = [-12, -7.2, -2.4, 2.4, 7.2, 12];
    return [...root.querySelectorAll('.gstr')].map(el => xs.map(x => {
      const p = document.createElementNS(NS, 'path'); el.appendChild(p); return { p, x, a: 0 }; }));
  }
  const COL = ['var(--ipe)', 'var(--head)', 'var(--terra)', 'var(--fg)'];
  function note(layer, x, y, k) {
    const u = document.createElementNS(NS, 'use');
    u.setAttribute('href', Math.random() < .45 ? '#ti-n2' : '#ti-n1');
    u.setAttribute('fill', COL[Math.random() * COL.length | 0]); layer.appendChild(u);
    const dx = (40 + Math.random() * 150) * k * (Math.random() < .3 ? -1 : 1), up = (230 + Math.random() * 90) * k,
          r = Math.random() * 30 - 15, w = 12 * k;
    u.style.transformBox = 'view-box'; u.style.transformOrigin = '0 0';
    u.animate([{ transform: `translate(${x}px,${y}px) scale(0)` },
      { transform: `translate(${x + dx * .25 + w}px,${y - up * .3}px) rotate(${r}deg) scale(${k})`, offset: .25 },
      { transform: `translate(${x + dx * .6 - w}px,${y - up * .65}px) rotate(${-r}deg) scale(${k})`, opacity: 1, offset: .8 },
      { transform: `translate(${x + dx}px,${y - up}px) rotate(${r}deg) scale(${k * .7})`, opacity: 0 }],
      { duration: 2800, easing: 'ease-out' }).onfinish = () => u.remove();
  }
  function run(o, total, tick) {
    let seed = 1, t0 = performance.now(), done = false, raf;
    const boil = setInterval(() => { seed = seed % 5 + 1; o.querySelectorAll('.ti-bt').forEach(t => t.setAttribute('seed', seed)); }, 125);
    const S = strings(o);
    function frame(now) {
      if (done) return;
      tick((now - t0) / 1000, S);
      S.forEach(gs => gs.forEach(s => { s.a *= .93; const off = Math.sin(now / 16 + s.x) * s.a;
        s.p.setAttribute('d', `M ${s.x * 1.6},120 Q ${s.x * 1.25 + off},-90 ${s.x * .9},-300`); }));
      raf = requestAnimationFrame(frame);
    }
    raf = requestAnimationFrame(frame);
    function close() {
      if (done) return; done = true; clearInterval(boil); cancelAnimationFrame(raf);
      o.classList.add('out'); setTimeout(() => o.remove(), 500);
    }
    o.addEventListener('click', close);   // um clique pula a animação
    setTimeout(close, reduce ? 600 : total);
  }
  const strum = gs => gs.forEach((s, i) => setTimeout(() => s.a = 6, i * 30));

  // ---- 1) abertura da marca: violão tocando -> câmera entra na boca -> ela vira o "o" ----
  function splash() {
    const o = overlay(LOGO), gs = o.querySelector('.gs'), notes = o.querySelector('.notes');
    const CX = %CX%, CY = %CY%, K = %K%, P0 = { x: 3700, y: -380, s: 3.4, r: -28 };
    const tf = p => `translate(${p.x}px,${p.y}px) rotate(${p.r}deg) scale(${p.s})`;
    const E = { duration: reduce ? 1 : 4400, fill: 'both' };
    gs.animate([{ transform: tf({ ...P0, s: 0 }) }, { transform: tf(P0), offset: .1, easing: 'ease-in-out' },
      { transform: tf({ ...P0, r: -24 }), offset: .42, easing: 'cubic-bezier(.7,0,.2,1)' },
      { transform: tf({ x: CX, y: CY, s: K, r: 0 }), offset: .66 }, { transform: tf({ x: CX, y: CY, s: K, r: 0 }) }], E);
    gs.querySelector('.gbody').animate([{ opacity: 1 }, { opacity: 1, offset: .5 }, { opacity: 0, offset: .64 }, { opacity: 0 }], E);
    gs.querySelector('.gstr').animate([{ opacity: 1 }, { opacity: 1, offset: .5 }, { opacity: 0, offset: .6 }, { opacity: 0 }], E);
    o.querySelectorAll('.l1').forEach((l, i) => l.animate([{ transform: 'translateY(300px)', opacity: 0 },
      { transform: 'translateY(300px)', opacity: 0, offset: .6 },
      { transform: 'translateY(0)', opacity: 1, offset: .78 + i * .012, easing: 'cubic-bezier(.2,.9,.3,1.2)' },
      { transform: 'translateY(0)', opacity: 1 }], { ...E, easing: 'linear' }));
    o.querySelector('.l2').animate([{ opacity: 0, transform: 'translateY(200px)' }, { opacity: 0, transform: 'translateY(200px)', offset: .8 },
      { opacity: 1, transform: 'translateY(0)', offset: .92 }, { opacity: 1, transform: 'translateY(0)' }], E);
    let beat = -1;
    run(o, 5200, (t, S) => { const b = Math.floor(t / .5);
      if (!reduce && t > .4 && t < 2.2 && b !== beat) { beat = b; strum(S[0]);
        note(notes, P0.x + 40, P0.y - 60, 5); setTimeout(() => note(notes, P0.x + 20, P0.y - 60, 5), 180); } });
  }

  // ---- 2) nova conversa: o violão toca alguns acordes ----
  function guitar() {
    const o = overlay(GUITAR), g1 = o.querySelector('.g1'), hand = o.querySelector('.hand'), notes = o.querySelector('.notes');
    const svg = o.querySelector('svg.guitar');
    svg.animate([{ transform: 'scale(.6) rotate(8deg)', opacity: 0 }, { transform: 'scale(1) rotate(0)', opacity: 1, offset: .15 },
      { transform: 'scale(1)', opacity: 1, offset: .85 }, { transform: 'scale(.9)', opacity: 1 }],
      { duration: 2800, easing: 'cubic-bezier(.2,.9,.3,1.1)', fill: 'both' });
    let beat = -1;
    run(o, 2800, (t, S) => {
      const b = Math.floor(t / .6), ph = (t % .6) / .6;
      if (!reduce && b !== beat && t < 2.2) { beat = b; strum(S[0]); note(notes, 20, -30, 1); setTimeout(() => note(notes, 10, -30, 1), 220); }
      const sway = Math.sin(t * Math.PI / 1.2) * 3 - 28;
      g1.setAttribute('transform', `rotate(${sway})`);
      const a = sway * Math.PI / 180, hx = Math.sin(ph * Math.PI) * -30 + 8, hy = 78;
      hand.setAttribute('transform', `translate(${hx * Math.cos(a) - hy * Math.sin(a) - 30},${hx * Math.sin(a) + hy * Math.cos(a) - 10}) rotate(${sway + 8}) translate(0,-6)`);
    });
  }

  window.teoIntro = { splash, guitar };
  if (document.body) splash(); else document.addEventListener('DOMContentLoaded', splash);
})();
