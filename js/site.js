/* ==========================================================================
   Mianzi Food Garden — site.js
   No dependencies. Every module checks for its markup and returns early, so
   one file serves every page. All scroll-linked work shares one rAF pass;
   the continuous effects (embers, fireflies, marquees) each run only while
   on screen. Everything that moves stands still under prefers-reduced-motion.
   ========================================================================== */
(() => {
  'use strict';
  const d = document;
  const root = d.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = matchMedia('(hover: hover) and (pointer: fine)').matches;
  const $ = (s, c = d) => c.querySelector(s);
  const $$ = (s, c = d) => [...c.querySelectorAll(s)];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const css = (name) => getComputedStyle(root).getPropertyValue(name).trim();
  const onScreen = (cb, opts) => ('IntersectionObserver' in window ? new IntersectionObserver(cb, opts) : null);

  /* ---- Page transition: the bamboo curtain drops, then we leave ------------- */
  if (!reduce) {
    d.addEventListener('click', (e) => {
      const a = e.target.closest('a[href]');
      if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      if ((a.target && a.target !== '_self') || a.hasAttribute('download')) return;
      const url = new URL(a.href, location.href);
      if (url.origin !== location.origin || !/^https?:$/.test(url.protocol)) return;
      if (url.pathname === location.pathname && (url.hash || url.href === location.href)) return;
      e.preventDefault();
      root.classList.add('is-leaving');
      setTimeout(() => { location.href = url.href; }, 560);
    });
    addEventListener('pageshow', (e) => { if (e.persisted) root.classList.remove('is-leaving'); });
  }

  /* ---- Header: solid off the top, hides on the way down, progress hairline -- */
  const header = $('[data-header]');
  const fab = $('[data-fab]');
  const hero = $('[data-hero]');
  let lastY = scrollY;
  const chrome = () => {
    const y = scrollY;
    const max = root.scrollHeight - innerHeight;
    if (header) {
      header.classList.toggle('is-solid', y > 24);
      const open = root.classList.contains('drawer-open');
      const hide = header.hasAttribute('data-hide') && !open && y > 640 && y > lastY + 4;
      const show = y < lastY - 4 || y < 640 || open;
      if (hide) { header.classList.add('is-hidden'); root.classList.add('header-hidden'); }
      else if (show) { header.classList.remove('is-hidden'); root.classList.remove('header-hidden'); }
      header.style.setProperty('--p', max > 0 ? (y / max).toFixed(4) : 0);
    }
    if (fab) fab.classList.toggle('is-shown', y > (hero ? hero.offsetHeight * 0.75 : 320));
    lastY = y;
  };

  /* ---- Drawer (mobile nav): Escape closes, focus is trapped and returned ---- */
  const burger = $('[data-burger]');
  const drawer = $('[data-drawer]');
  if (burger && drawer) {
    const label = $('.sr-only', burger);
    const focusables = () => [burger, ...$$('a, button', drawer)];
    const set = (open) => {
      burger.setAttribute('aria-expanded', String(open));
      label.textContent = open ? 'Close menu' : 'Open menu';
      root.classList.toggle('drawer-open', open);
      if (open) {
        header && header.classList.remove('is-hidden');
        drawer.hidden = false;
        requestAnimationFrame(() => requestAnimationFrame(() => drawer.classList.add('is-open')));
        setTimeout(() => { const a = $('a', drawer); a && a.focus(); }, reduce ? 0 : 120);
      } else {
        drawer.classList.remove('is-open');
        setTimeout(() => { if (!drawer.classList.contains('is-open')) drawer.hidden = true; }, reduce ? 0 : 620);
      }
    };
    burger.addEventListener('click', () => set(burger.getAttribute('aria-expanded') !== 'true'));
    drawer.addEventListener('click', (e) => { if (e.target.closest('a')) set(false); });
    d.addEventListener('keydown', (e) => {
      if (burger.getAttribute('aria-expanded') !== 'true') return;
      if (e.key === 'Escape') { set(false); burger.focus(); }
      if (e.key === 'Tab') {
        const f = focusables(); const i = f.indexOf(d.activeElement);
        if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
        else if (!e.shiftKey && i === f.length - 1) { e.preventDefault(); f[0].focus(); }
      }
    });
    matchMedia('(min-width: 961px)').addEventListener('change', (m) => { if (m.matches) set(false); });
  }

  /* ---- Particle loop shared by embers and fireflies --------------------------- */
  const fields = new Set();
  let pRaf = 0;
  const pTick = (t) => {
    let any = false;
    fields.forEach((f) => { if (f.live()) { f.draw(t); any = true; } });
    pRaf = any ? requestAnimationFrame(pTick) : 0;
  };
  const pWake = () => { if (!pRaf && !reduce) pRaf = requestAnimationFrame(pTick); };
  d.addEventListener('visibilitychange', () => { if (!d.hidden) pWake(); });

  function Field(canvas, opts) {
    const ctx = canvas.getContext('2d');
    let w = 0, h = 0, parts = [], visible = false, on = opts.on !== false;
    const resize = () => {
      const dpr = Math.min(devicePixelRatio || 1, 1.5);
      w = canvas.clientWidth; h = canvas.clientHeight;
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    const f = {
      live: () => on && visible && !d.hidden,
      draw(t) {
        ctx.clearRect(0, 0, w, h);
        ctx.globalCompositeOperation = 'lighter';
        opts.draw(ctx, parts, w, h, t);
      },
      set(v) { on = v; if (!v) setTimeout(() => { if (!on) ctx.clearRect(0, 0, w, h); }, 1700); else pWake(); },
    };
    resize();
    parts = Array.from({ length: opts.count(w, h) }, () => opts.spawn({}, w, h, true));
    addEventListener('resize', () => { resize(); }, { passive: true });
    const io = onScreen(([e]) => { visible = e.isIntersecting; if (visible) pWake(); });
    io ? io.observe(canvas) : (visible = true);
    fields.add(f); pWake();
    return f;
  }

  // Embers: sparks off the fire pit, favouring the fire's side of the photograph
  const ember = {
    count: () => (innerWidth < 700 ? 26 : 58),
    spawn(p, w, h, anywhere) {
      const g = (Math.random() + Math.random() + Math.random()) / 3;
      p.x = w * (0.3 + g * 0.62); p.y = anywhere ? Math.random() * h : h * (0.62 + Math.random() * 0.4);
      p.vx = (Math.random() - 0.5) * 0.25; p.vy = -(0.35 + Math.random() * 0.9);
      p.r = 0.6 + Math.random() * 1.8; p.life = p.max = 260 + Math.random() * 380;
      p.hue = 16 + Math.random() * 26; p.ph = Math.random() * 6.28; p.f = 0.6 + Math.random() * 1.4;
      return p;
    },
    draw(ctx, parts, w, h, t) {
      for (const p of parts) {
        p.x += p.vx + Math.sin(t * 0.0012 * p.f + p.ph) * 0.32; p.y += p.vy; p.life -= 1;
        if (p.life <= 0 || p.y < -20) { ember.spawn(p, w, h, false); continue; }
        const k = p.life / p.max;
        const a = Math.min(1, (1 - k) * 6) * k * (0.75 + 0.25 * Math.sin(t * 0.01 * p.f + p.ph));
        ctx.fillStyle = `hsla(${p.hue},100%,62%,${a * 0.22})`; ctx.beginPath(); ctx.arc(p.x, p.y, p.r * 4, 0, 6.283); ctx.fill();
        ctx.fillStyle = `hsla(${p.hue + 10},100%,72%,${a})`; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.283); ctx.fill();
      }
    },
  };

  // Fireflies: slow wanderers that pulse, coloured by the palette
  let flyRGB = '243 227 160', glowCache = null;
  const readFly = () => { const v = css('--firefly-rgb'); if (v && v !== flyRGB) { flyRGB = v; glowCache = null; } };
  // A soft glow drawn once per palette, then stamped: far cheaper than a gradient per fly.
  const flyGlow = () => {
    if (glowCache) return glowCache;
    const c = d.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'); const [r, gg, b] = flyRGB.split(/\s+/);
    const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grd.addColorStop(0, `rgba(${r},${gg},${b},1)`); grd.addColorStop(0.12, `rgba(${r},${gg},${b},.85)`);
    grd.addColorStop(0.3, `rgba(${r},${gg},${b},.22)`); grd.addColorStop(1, `rgba(${r},${gg},${b},0)`);
    g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
    return (glowCache = c);
  };
  readFly();
  const firefly = {
    count: (w, h) => Math.max(7, Math.min(22, Math.round((w * h) / 52000))),
    spawn(p, w, h) {
      p.x = Math.random() * w; p.y = Math.random() * h;
      p.a = Math.random() * 6.28; p.s = 0.12 + Math.random() * 0.28;
      p.r = 1 + Math.random() * 1.6; p.ph = Math.random() * 6.28; p.f = 0.4 + Math.random() * 0.9;
      return p;
    },
    draw(ctx, parts, w, h, t) {
      const glow = flyGlow();
      for (const p of parts) {
        p.a += (Math.random() - 0.5) * 0.12;
        p.x += Math.cos(p.a) * p.s; p.y += Math.sin(p.a) * p.s * 0.7 - 0.04;
        if (p.x < -20) p.x = w + 20; if (p.x > w + 20) p.x = -20;
        if (p.y < -20) p.y = h + 20; if (p.y > h + 20) p.y = -20;
        const pulse = Math.pow((Math.sin(t * 0.0016 * p.f + p.ph) + 1) / 2, 2.2);
        const s = p.r * (10 + pulse * 6);
        ctx.globalAlpha = 0.15 + pulse * 0.85;
        ctx.drawImage(glow, p.x - s / 2, p.y - s / 2, s, s);
      }
      ctx.globalAlpha = 1;
    },
  };
  if (!reduce) $$('[data-ambient] canvas').forEach((c) => Field(c, firefly));

  // Lantern light: a warm glow that follows the pointer through night sections
  if (finePointer && !reduce) {
    $$('[data-ambient]').forEach((amb) => {
      const host = amb.parentElement;
      host.addEventListener('pointermove', (e) => {
        const r = amb.getBoundingClientRect();
        amb.style.setProperty('--gx', (e.clientX - r.left) + 'px');
        amb.style.setProperty('--gy', (e.clientY - r.top) + 'px');
        amb.style.setProperty('--go', 1);
      }, { passive: true });
      host.addEventListener('pointerleave', () => amb.style.setProperty('--go', 0));
    });
  }

  /* ---- Day / night: the hero's signature ---------------------------------- */
  const dn = $('[data-daynight]');
  if (dn) {
    const canvas = $('[data-embers]', dn);
    const embers = canvas && !reduce ? Field(canvas, { ...ember, on: false }) : null;
    const radios = $$('[data-set]', dn);
    const apply = (mode, chosen) => {
      root.setAttribute('data-daypart', mode);
      radios.forEach((b) => { const on = b.dataset.set === mode; b.setAttribute('aria-checked', String(on)); b.tabIndex = on ? 0 : -1; });
      $$('[data-for]', dn).forEach((el) => el.setAttribute('aria-hidden', String(el.dataset.for !== mode)));
      if (chosen) { try { sessionStorage.setItem('mianzi-daypart', mode); } catch (e) { /* private mode */ } }
      if (embers) embers.set(mode === 'night');
    };
    radios.forEach((b) => b.addEventListener('click', () => apply(b.dataset.set, true)));
    radios.forEach((b) => b.addEventListener('keydown', (e) => {
      if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(e.key)) return;
      e.preventDefault();
      const next = b.dataset.set === 'day' ? 'night' : 'day';
      apply(next, true); $(`[data-set="${next}"]`, dn).focus();
    }));
    apply(root.getAttribute('data-daypart') || 'day', false);
    const facts = $('.hero-facts', dn);
    const measure = () => facts && dn.style.setProperty('--facts-h', facts.offsetHeight + 'px');
    measure(); addEventListener('resize', measure, { passive: true });
  }
  $$('[data-hero]').forEach((h) => requestAnimationFrame(() => requestAnimationFrame(() => h.classList.add('is-ready'))));

  /* ---- Headlines rise word by word --------------------------------------- */
  const splitWords = (el) => {
    let i = 0;
    const walk = (node) => {
      [...node.childNodes].forEach((n) => {
        if (n.nodeType === 3) {
          const frag = d.createDocumentFragment();
          n.textContent.split(/(\s+)/).forEach((part) => {
            if (!part) return;
            if (/^\s+$/.test(part)) { frag.appendChild(d.createTextNode(part)); return; }
            const w = d.createElement('span'); w.className = 'w';
            const s = d.createElement('span'); s.textContent = part; s.style.setProperty('--i', i++);
            w.appendChild(s); frag.appendChild(w);
          });
          n.replaceWith(frag);
        } else if (n.nodeType === 1 && n.tagName !== 'BR') walk(n);
      });
    };
    el.setAttribute('aria-label', el.textContent.replace(/\s+/g, ' ').trim());
    walk(el);
    el.classList.add('split');
  };
  const splits = reduce ? [] : $$('[data-split]');
  splits.forEach(splitWords);

  /* ---- Reveal on scroll: fades, words, and images that open like windows --- */
  const reveals = [...$$('[data-reveal]'), ...splits, ...$$('[data-clip]')];
  $$('section, footer').forEach((sec) => {
    let i = 0;
    $$('[data-reveal], [data-split], [data-clip]', sec).forEach((el) => {
      if (el.closest('[data-reveal-group]') && el.closest('section') === sec && el.hasAttribute('data-reveal')) return;
      el.style.setProperty('--d', Math.min(i++ * 0.08, 0.4) + 's');
    });
  });
  $$('[data-reveal-group]').forEach((g) => $$('[data-reveal]', g).forEach((el, i) => el.style.setProperty('--d', Math.min(i * 0.08, 0.56) + 's')));
  const rio = !reduce && onScreen((entries) => entries.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add('is-in'); rio.unobserve(e.target); }
  }), { rootMargin: '0px 0px -7% 0px', threshold: 0.05 });
  reveals.forEach((el) => (rio ? rio.observe(el) : el.classList.add('is-in')));

  /* ---- Bento: tilt toward the pointer, and a glint that follows it ---------- */
  if (finePointer && !reduce) {
    $$('[data-tilt]').forEach((t) => {
      t.addEventListener('pointermove', (e) => {
        const r = t.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        t.style.setProperty('--ry', ((x - 0.5) * 6).toFixed(2) + 'deg');
        t.style.setProperty('--rx', ((0.5 - y) * 5).toFixed(2) + 'deg');
        t.style.setProperty('--gx', (x * 100).toFixed(1) + '%');
        t.style.setProperty('--gy', (y * 100).toFixed(1) + '%');
      });
      t.addEventListener('pointerleave', () => { t.style.setProperty('--rx', '0deg'); t.style.setProperty('--ry', '0deg'); });
    });
  }

  /* ---- Bento becomes a swipe deck on phones: dots follow the scroll -------- */
  $$('[data-deck]').forEach((deck) => {
    const dots = deck.parentElement.querySelector('[data-deck-dots]');
    if (!dots) return;
    const tiles = $$('.tile', deck);
    dots.removeAttribute('aria-hidden');
    dots.setAttribute('role', 'group'); dots.setAttribute('aria-label', 'Choose a card');
    tiles.forEach((t, i) => {
      const b = d.createElement('button');
      b.type = 'button';
      b.setAttribute('aria-label', `Card ${i + 1} of ${tiles.length}: ${$('h3', t).textContent.trim()}`);
      b.addEventListener('click', () => deck.scrollTo({ left: t.offsetLeft - (deck.clientWidth - t.clientWidth) / 2, behavior: reduce ? 'auto' : 'smooth' }));
      dots.appendChild(b);
    });
    const btns = $$('button', dots);
    const mark = () => {
      const mid = deck.scrollLeft + deck.clientWidth / 2;
      let best = 0, dist = Infinity;
      tiles.forEach((t, i) => { const c = t.offsetLeft + t.clientWidth / 2; if (Math.abs(c - mid) < dist) { dist = Math.abs(c - mid); best = i; } });
      btns.forEach((b, i) => b.setAttribute('aria-current', String(i === best)));
    };
    deck.addEventListener('scroll', () => requestAnimationFrame(mark), { passive: true });
    mark();
  });

  /* ---- Marquees and the ticker: drift, and speed up with the scroll -------- */
  const marquees = reduce ? [] : $$('[data-marquee]').map((el) => ({
    el, base: parseFloat(el.dataset.speedPx || '30'), x: 0, span: 0, visible: true,
  }));
  let velocity = 0;
  if (marquees.length) {
    const measureM = () => marquees.forEach((m) => { const c = m.el.children; m.span = c.length > 1 ? c[1].offsetLeft - c[0].offsetLeft : c[0].offsetWidth; });
    measureM(); addEventListener('resize', measureM, { passive: true });
    addEventListener('load', measureM);
    marquees.forEach((m) => {
      const io = onScreen(([e]) => { m.visible = e.isIntersecting; });
      io && io.observe(m.el);
      m.el.addEventListener('pointerenter', () => { m.hold = true; });
      m.el.addEventListener('pointerleave', () => { m.hold = false; });
    });
    let prev = performance.now();
    const loop = (t) => {
      const dt = Math.min(64, t - prev) / 1000; prev = t;
      velocity *= 0.92;
      marquees.forEach((m) => {
        if (!m.visible || !m.span) return;
        const boost = 1 + Math.min(4, Math.abs(velocity) * 0.9);
        m.x -= (m.hold ? 0 : m.base * boost) * dt;
        if (m.x <= -m.span) m.x += m.span;
        if (m.x > 0) m.x -= m.span;
        m.el.style.transform = `translate3d(${m.x.toFixed(2)}px,0,0)`;
      });
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  }

  /* ---- Scroll-linked scenes: one pass per frame --------------------------- */
  const speeds = reduce ? [] : $$('[data-speed]').map((el) => ({ el, k: parseFloat(el.dataset.speed) }));
  const spins = reduce ? [] : $$('[data-spin]').map((el) => ({ el, k: parseFloat(el.dataset.spin) }));
  const pars = reduce ? [] : $$('[data-parallax]');
  const drifts = reduce ? [] : $$('[data-drift]').map((el) => ({ el, dir: parseFloat(el.dataset.drift) }));
  const heroes = $$('[data-hero]');
  const stack = $$('[data-space]');

  const arcEl = $('[data-arc]');
  let arc = null;
  if (arcEl) {
    const steps = $$('[data-arc-steps] li', arcEl);
    const imgs = $$('.arc-img', arcEl);
    const sun = $('[data-arc-sun]', arcEl);
    const done = $('[data-arc-done]', arcEl);
    const clock = $('[data-arc-clock]', arcEl);
    const path = $('.arc-path', arcEl);
    const len = path ? path.getTotalLength() : 0;
    if (done) { done.style.strokeDasharray = len; done.style.strokeDashoffset = len; }
    arc = { steps, imgs, sun, done, clock, path, len, cur: -1 };
  }
  const hex = (h) => { h = h.replace('#', ''); return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)); };
  const lerpCol = (a, b, t) => { const A = hex(a), B = hex(b); return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',')})`; };

  const scene = () => {
    const vh = innerHeight;
    heroes.forEach((h) => {
      const r = h.getBoundingClientRect();
      if (r.bottom < 0) return;
      h.style.setProperty('--hp', clamp(-r.top / r.height).toFixed(4));
    });
    speeds.forEach(({ el, k }) => {
      const r = el.getBoundingClientRect();
      if (r.bottom < -200 || r.top > vh + 200) return;
      const off = (r.top + r.height / 2 - vh / 2) * k;
      el.style.translate = `0 ${off.toFixed(1)}px`;
    });
    spins.forEach(({ el, k }) => { el.style.rotate = `${(scrollY * k).toFixed(2)}deg`; });
    pars.forEach((el) => {
      const r = el.parentElement.parentElement.getBoundingClientRect();
      if (r.bottom < 0 || r.top > vh) return;
      el.style.transform = `translate3d(0, ${(((r.top + r.height / 2 - vh / 2) / vh) * -9).toFixed(2)}%, 0)`;
    });
    drifts.forEach(({ el, dir }) => {
      const r = el.parentElement.getBoundingClientRect();
      if (r.bottom < 0 || r.top > vh) return;
      const p = clamp((vh - r.top) / (vh + r.height));
      const extra = el.scrollWidth - innerWidth;
      const x = -extra / 2 + dir * (p - 0.5) * Math.min(extra, 900);
      el.style.transform = `translate3d(${x.toFixed(1)}px,0,0)`;
    });
    if (arc && root.classList.contains('js')) {
      const r = arcEl.getBoundingClientRect();
      const total = arcEl.offsetHeight - vh;
      const p = total > 0 ? clamp(-r.top / total) : 0;
      const n = arc.steps.length;
      const step = Math.min(n - 1, Math.floor(p * n));
      if (step !== arc.cur) {
        arc.cur = step;
        arc.steps.forEach((li, i) => { li.classList.toggle('is-active', i === step); li.classList.toggle('is-past', i < step); });
        arc.imgs.forEach((im, i) => im.classList.toggle('is-active', i === step));
        if (arc.clock) arc.clock.textContent = arc.steps[step].querySelector('.arc-when').textContent;
      }
      $('[data-arc-steps]', arcEl).style.setProperty('--p', p.toFixed(4));
      if (arc.path && arc.sun) {
        const pt = arc.path.getPointAtLength(arc.len * p);
        arc.sun.setAttribute('cx', pt.x.toFixed(1)); arc.sun.setAttribute('cy', pt.y.toFixed(1));
        arc.sun.setAttribute('fill', lerpCol(css('--gold') || '#D8B46A', css('--ember') || '#E8692B', p));
        arc.done.style.strokeDashoffset = (arc.len * (1 - p)).toFixed(1);
      }
    }
    for (let i = 0; i < stack.length - 1; i++) {
      const a = stack[i].getBoundingClientRect(), b = stack[i + 1].getBoundingClientRect();
      const t = reduce ? 0 : clamp(1 - (b.top - a.top) / a.height);
      stack[i].style.setProperty('--s', (1 - t * 0.06).toFixed(4));
      stack[i].style.setProperty('--dim', (t * 0.5).toFixed(3));
    }
  };

  let ticking = false, vy = scrollY, vt = performance.now();
  const onScroll = () => {
    const now = performance.now();
    velocity = 0.8 * velocity + 0.2 * ((scrollY - vy) / Math.max(1, now - vt));
    vy = scrollY; vt = now;
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => { chrome(); scene(); ticking = false; });
  };
  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', () => requestAnimationFrame(scene), { passive: true });
  chrome(); scene();

  /* ---- Walk-the-garden film: plays when in view, never when asked not to -- */
  const film = $('[data-film]');
  const toggle = $('[data-film-toggle]');
  if (film && toggle) {
    let userPaused = reduce;
    const sync = () => {
      const playing = !film.paused;
      toggle.classList.toggle('is-playing', playing);
      toggle.setAttribute('aria-label', playing ? 'Pause the film' : 'Play the film');
    };
    film.addEventListener('play', sync); film.addEventListener('pause', sync);
    toggle.addEventListener('click', () => {
      if (film.paused) { userPaused = false; film.preload = 'auto'; film.play().catch(() => {}); }
      else { userPaused = true; film.pause(); }
    });
    const io = onScreen(([e]) => {
      if (e.isIntersecting && !userPaused) { film.preload = 'auto'; film.play().catch(() => {}); }
      else if (!e.isIntersecting && !film.paused) film.pause();
    }, { threshold: 0.35 });
    io && io.observe(film);
    sync();
  }

  /* ---- Menu: section tabs follow the reader ------------------------------- */
  const tabs = $('[data-menu-tabs]');
  if (tabs) {
    const links = $$('a', tabs);
    const byId = Object.fromEntries(links.map((a) => [a.hash.slice(1), a]));
    const io = onScreen((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      links.forEach((a) => a.classList.toggle('is-active', a === byId[e.target.id]));
      const a = byId[e.target.id];
      if (a) a.parentElement.parentElement.scrollTo({ left: a.offsetLeft - 20, behavior: 'smooth' });
    }), { rootMargin: '-35% 0px -55% 0px' });
    io && $$('.menu-sec').forEach((s) => io.observe(s));
    links[0] && links[0].classList.add('is-active');
  }

  /* ---- Gallery: filters that re-deal the cards, and the lightbox ----------- */
  const grid = $('[data-gallery]');
  if (grid) {
    const data = JSON.parse($('#gallery-data').textContent);
    const cells = $$('.g-cell', grid);
    const chips = $$('[data-filter]');
    const setFilter = (t, push) => {
      chips.forEach((c) => c.setAttribute('aria-pressed', String(c.dataset.filter === t)));
      let k = 0;
      cells.forEach((c) => {
        const show = t === 'all' || c.dataset.tag === t;
        c.hidden = !show;
        c.classList.remove('is-pop');
        if (show) {
          c.classList.add('is-in');
          if (!reduce && push) { void c.offsetWidth; c.style.setProperty('--pd', Math.min(k++ * 0.04, 0.6) + 's'); c.classList.add('is-pop'); }
        }
      });
      if (push) history.replaceState(null, '', t === 'all' ? location.pathname : '#' + t);
    };
    chips.forEach((c) => c.addEventListener('click', () => setFilter(c.dataset.filter, true)));
    const initial = location.hash.slice(1);
    if (['day', 'night', 'events'].includes(initial)) setFilter(initial, false);

    const lb = $('[data-lightbox]');
    const lbImg = $('[data-lb-img]', lb), cap = $('[data-lb-caption]', lb), count = $('[data-lb-count]', lb);
    let idx = 0, order = [], opener = null;
    const show = (i) => {
      idx = i; const it = data[i];
      lbImg.style.animation = 'none'; void lbImg.offsetWidth; lbImg.style.animation = '';
      lbImg.src = it.src; lbImg.alt = it.alt; lbImg.width = it.w; lbImg.height = it.h;
      cap.textContent = it.alt;
      count.textContent = `${order.indexOf(i) + 1} / ${order.length}`;
    };
    const step = (dir) => { const p = order.indexOf(idx); show(order[(p + dir + order.length) % order.length]); };
    const open = (i, btn) => {
      opener = btn;
      order = cells.filter((c) => !c.hidden).map((c) => +$('.g-open', c).dataset.index);
      show(i);
      if (typeof lb.showModal === 'function') lb.showModal(); else lb.setAttribute('open', '');
      root.classList.add('lb-open');
    };
    const close = () => { if (lb.open) lb.close(); };
    lb.addEventListener('close', () => { root.classList.remove('lb-open'); opener && opener.focus(); });
    grid.addEventListener('click', (e) => { const b = e.target.closest('.g-open'); if (b) open(+b.dataset.index, b); });
    $('[data-lb-prev]', lb).addEventListener('click', () => step(-1));
    $('[data-lb-next]', lb).addEventListener('click', () => step(1));
    $('[data-lb-close]', lb).addEventListener('click', close);
    lb.addEventListener('click', (e) => { if (e.target === lb || e.target.classList.contains('lb-stage')) close(); });
    lb.addEventListener('keydown', (e) => { if (e.key === 'ArrowLeft') step(-1); if (e.key === 'ArrowRight') step(1); });
    let x0 = null;
    lb.addEventListener('touchstart', (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', (e) => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0; x0 = null;
      if (Math.abs(dx) > 50) step(dx < 0 ? 1 : -1);
    });
  }

  /* ---- Event enquiry: the form writes a WhatsApp message ------------------- */
  const form = $('[data-enquiry]');
  if (form) {
    const err = $('[data-form-error]', form);
    const wa = $('a[href^="https://wa.me/"]');
    const number = wa ? new URL(wa.href).pathname.replace(/\D/g, '') : '';
    const date = $('input[type="date"]', form);
    if (date) date.min = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    const compose = () => {
      const f = new FormData(form);
      const v = (k) => String(f.get(k) || '').trim();
      const when = v('date') ? new Date(v('date') + 'T12:00').toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }) : '';
      return ['Hello Mianzi Food Garden, I would like to plan an event.', '',
        `Name: ${v('name')}`, `Phone: ${v('phone')}`, `Date: ${when}`, `Guests: ${v('guests')}`, `Occasion: ${v('type')}`]
        .concat(v('notes') ? [`Notes: ${v('notes')}`] : []).join('\n');
    };
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const req = $$('[required]', form);
      req.forEach((i) => i.removeAttribute('aria-invalid'));
      const missing = req.filter((i) => !i.value.trim());
      if (missing.length) {
        missing.forEach((i) => i.setAttribute('aria-invalid', 'true'));
        err.textContent = 'Please add: ' + missing.map((i) => $(`label[for="${i.id}"]`, form).textContent.trim().toLowerCase()).join(', ') + '.';
        err.hidden = false; missing[0].focus();
        return;
      }
      err.hidden = true;
      const url = `https://wa.me/${number}?text=${encodeURIComponent(compose())}`;
      const w = window.open(url, '_blank', 'noopener');
      if (!w) location.href = url;
    });
    const mail = $('[data-enquiry-mail]', form);
    if (mail) mail.addEventListener('click', () => {
      const to = mail.getAttribute('href').split('?')[0];
      mail.href = `${to}?subject=${encodeURIComponent('Event enquiry')}&body=${encodeURIComponent(compose())}`;
    });
  }

  /* ---- Booking sheet: every "book a table" link opens it ------------------- */
  const bk = $('[data-booker]');
  if (bk && typeof bk.showModal === 'function') {
    const bf = $('[data-booker-form]', bk), berr = $('[data-form-error]', bk), sum = $('[data-bk-summary]', bk);
    const dateBox = $('[data-bk-date]', bk), dateIn = $('#bk-date', bk), guests = $('#bk-guests', bk), nameIn = $('#bk-name', bk);
    const bkNumber = (() => { const a = $('a[data-book]'); return a ? new URL(a.href).pathname.replace(/\D/g, '') : ''; })();
    const iso = (t) => new Date(t - new Date(t).getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    const long = (s) => new Date(s + 'T12:00').toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
    let opener = null;
    const pick = (n) => { const c = $(`input[name="${n}"]:checked`, bk); return c ? c.value : ''; };
    const dayText = () => {
      const d0 = pick('day');
      if (d0 === 'today') return 'Today, ' + long(iso(Date.now()));
      if (d0 === 'tomorrow') return 'Tomorrow, ' + long(iso(Date.now() + 864e5));
      return dateIn.value ? long(dateIn.value) : '';
    };
    const n = () => Math.max(1, Math.min(200, parseInt(guests.value, 10) || 1));
    const refresh = () => {
      dateBox.hidden = pick('day') !== 'other';
      const bits = [dayText(), pick('time'), n() + (n() === 1 ? ' guest' : ' guests')].filter(Boolean);
      sum.textContent = bits.join(' · ');
    };
    const open = (e) => {
      opener = e.currentTarget;
      dateIn.min = iso(Date.now());
      if (!pick('time')) { const h = new Date().getHours(); const t = $(`input[name="time"][value="${h < 14 ? 'Lunch' : h < 17 ? 'Afternoon' : 'Evening'}"]`, bk); if (t) t.checked = true; }
      try { if (!nameIn.value) nameIn.value = localStorage.getItem('mz-name') || ''; } catch (x) { /* */ }
      berr.hidden = true; refresh();
      bk.showModal(); root.classList.add('lb-open');
      const first = $('input[name="day"]:checked', bk); if (first) first.focus();
    };
    $$('[data-book]').forEach((a) => a.addEventListener('click', (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button === 1) return;
      e.preventDefault(); open(e);
    }));
    bk.addEventListener('close', () => { root.classList.remove('lb-open'); if (opener) opener.focus(); });
    $('[data-booker-close]', bk).addEventListener('click', () => bk.close());
    bk.addEventListener('click', (e) => { if (e.target === bk) bk.close(); });
    $$('[data-bk-step]', bk).forEach((b) => b.addEventListener('click', () => { guests.value = Math.max(1, Math.min(200, n() + +b.dataset.bkStep)); refresh(); }));
    bf.addEventListener('input', (e) => { if (e.target.getAttribute('aria-invalid')) { e.target.removeAttribute('aria-invalid'); berr.hidden = true; } refresh(); });
    bf.addEventListener('change', () => { refresh(); if (pick('day') === 'other' && document.activeElement && document.activeElement.name === 'day') dateIn.focus(); });
    bf.addEventListener('submit', (e) => {
      e.preventDefault();
      const miss = [];
      [nameIn, dateIn].forEach((i) => i.removeAttribute('aria-invalid'));
      if (pick('day') === 'other' && !dateIn.value) { miss.push('the day'); dateIn.setAttribute('aria-invalid', 'true'); }
      if (!nameIn.value.trim()) { miss.push('your name'); nameIn.setAttribute('aria-invalid', 'true'); }
      if (miss.length) { berr.textContent = 'Please add ' + miss.join(' and ') + '.'; berr.hidden = false; (pick('day') === 'other' && !dateIn.value ? dateIn : nameIn).focus(); return; }
      berr.hidden = true;
      try { localStorage.setItem('mz-name', nameIn.value.trim()); } catch (x) { /* */ }
      const notes = String(new FormData(bf).get('notes') || '').trim();
      const msg = ['Hello Mianzi Food Garden, I would like to book a table.', '',
        `Name: ${nameIn.value.trim()}`, `Day: ${dayText()}`, `Time: ${pick('time') || 'Any time'}`,
        `Guests: ${n()}`, `Seating: ${pick('seat') || 'Anywhere'}`].concat(notes ? [`Notes: ${notes}`] : []).join('\n');
      const url = `https://wa.me/${bkNumber}?text=${encodeURIComponent(msg)}`;
      const w = window.open(url, '_blank', 'noopener');
      if (!w) location.href = url;
      bk.close();
    });
  }

  /* ---- Copy buttons (the plus code) -------------------------------------- */
  $$('[data-copy]').forEach((b) => b.addEventListener('click', async () => {
    const text = b.getAttribute('data-copy'), label = $('[data-copy-label]', b) || b;
    let ok = false;
    try { await navigator.clipboard.writeText(text); ok = true; } catch (e) {
      const t = document.createElement('textarea'); t.value = text; t.setAttribute('readonly', '');
      t.style.cssText = 'position:fixed;opacity:0'; document.body.appendChild(t); t.select();
      try { ok = document.execCommand('copy'); } catch (e2) { ok = false; }
      document.body.removeChild(t);
    }
    label.textContent = ok ? 'Copied' : 'Press and hold to copy';
    b.classList.toggle('is-done', ok);
    clearTimeout(b._t); b._t = setTimeout(() => { label.textContent = 'Copy'; b.classList.remove('is-done'); }, 1800);
  }));

  /* ---- Design options (preview builds): palette and logo, live ------------- */
  const syncDesign = () => {
    const pal = root.getAttribute('data-palette'), logo = root.getAttribute('data-logo');
    $$('[data-set-palette]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.setPalette === pal)));
    $$('[data-set-logo]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.setLogo === logo)));
    $$('[data-pal-card]').forEach((c) => c.setAttribute('aria-current', String(c.dataset.palCard === pal)));
    $$('[data-mark-card]').forEach((c) => c.setAttribute('aria-current', String(c.dataset.markCard === logo)));
    const meta = $('meta[name="theme-color"]'); if (meta) meta.content = css('--night') || meta.content;
    readFly();
  };
  d.addEventListener('click', (e) => {
    const p = e.target.closest('[data-set-palette]');
    const l = e.target.closest('[data-set-logo]');
    if (p) { root.setAttribute('data-palette', p.dataset.setPalette); try { localStorage.setItem('mz-palette', p.dataset.setPalette); } catch (x) { /* */ } }
    if (l) { root.setAttribute('data-logo', l.dataset.setLogo); try { localStorage.setItem('mz-logo', l.dataset.setLogo); } catch (x) { /* */ } }
    if (p || l) syncDesign();
  });
  syncDesign();
  const panel = $('[data-design]');
  if (panel) {
    const b = $('.dp-toggle', panel), body = $('.dp-body', panel);
    b.addEventListener('click', () => {
      const open = b.getAttribute('aria-expanded') !== 'true';
      b.setAttribute('aria-expanded', String(open)); body.hidden = !open;
    });
    d.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !body.hidden) { body.hidden = true; b.setAttribute('aria-expanded', 'false'); b.focus(); } });
    const hl = $('[data-show-pending]', panel);
    hl && hl.addEventListener('change', () => root.classList.toggle('show-pending', hl.checked));
  }
})();
