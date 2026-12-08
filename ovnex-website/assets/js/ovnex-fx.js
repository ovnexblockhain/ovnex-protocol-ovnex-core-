/**
 * OVNEX FX Engine v3.0 — Hex Rain + Video Controls + Preloader + Scroll Reveal
 * No external dependencies. Pure vanilla JS.
 * FAZ 19 — Fixed preloader, video play, roadmap timeline animations
 */

/* ══ 1. PRELOADER ════════════════════════════════════════════════════ */
(function initPreloader() {
  // Inject preloader if not already in DOM
  if (!document.getElementById('ovnx-preloader')) {
    var pl = document.createElement('div');
    pl.id = 'ovnx-preloader';
    pl.setAttribute('role', 'status');
    pl.setAttribute('aria-label', 'Loading OVNEX');
    pl.innerHTML = [
      '<canvas id="pl-hex" aria-hidden="true"></canvas>',
      '<div class="pl-inner">',
      '  <img src="/ovnex_logo.png" alt="OVNEX" class="pl-logo" width="72" height="72" />',
      '  <div class="pl-name">OVNEX</div>',
      '  <div class="pl-bar-wrap"><div id="pl-bar" class="pl-bar"></div></div>',
      '  <div class="pl-status" id="pl-status">Initializing...</div>',
      '</div>'
    ].join('');

    // Inject styles inline so they never depend on external CSS loading
    var style = document.createElement('style');
    style.textContent = [
      '#ovnx-preloader{position:fixed;inset:0;background:#02040e;z-index:99999;display:flex;align-items:center;justify-content:center;flex-direction:column;transition:opacity .5s ease,visibility .5s ease}',
      '#ovnx-preloader.fade-out{opacity:0;visibility:hidden;pointer-events:none}',
      '#pl-hex{position:absolute;inset:0;width:100%;height:100%;opacity:.18}',
      '.pl-inner{position:relative;z-index:2;text-align:center;display:flex;flex-direction:column;align-items:center;gap:.75rem}',
      '.pl-logo{width:72px;height:72px;object-fit:contain;animation:plPulse 1.6s ease-in-out infinite;filter:drop-shadow(0 0 18px rgba(0,245,255,.5))}',
      '.pl-name{font-family:Orbitron,monospace,sans-serif;font-size:1.4rem;font-weight:900;letter-spacing:.2em;background:linear-gradient(90deg,#00f5ff,#9b30ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}',
      '.pl-bar-wrap{width:200px;height:3px;background:rgba(0,245,255,.12);border-radius:2px;overflow:hidden}',
      '.pl-bar{height:100%;width:0%;background:linear-gradient(90deg,#00f5ff,#9b30ff);border-radius:2px;transition:width .3s ease}',
      '.pl-status{font-family:JetBrains Mono,monospace,sans-serif;font-size:.7rem;color:rgba(0,245,255,.5);letter-spacing:.1em}',
      '@keyframes plPulse{0%,100%{transform:scale(1);filter:drop-shadow(0 0 12px rgba(0,245,255,.4))}50%{transform:scale(1.08);filter:drop-shadow(0 0 28px rgba(0,245,255,.7))}}'
    ].join('');
    document.head.appendChild(style);
    document.body.insertBefore(pl, document.body.firstChild);
  }

  // Mini hex rain on preloader canvas
  var plCanvas = document.getElementById('pl-hex');
  if (plCanvas && !window.matchMedia('(prefers-reduced-motion:reduce)').matches) {
    var ctx = plCanvas.getContext('2d');
    var cols, drops;
    function resizePl() {
      plCanvas.width = window.innerWidth;
      plCanvas.height = window.innerHeight;
      cols = Math.floor(plCanvas.width / 22);
      drops = Array.from({length: cols}, function() { return Math.random() * -40; });
    }
    resizePl();
    window.addEventListener('resize', resizePl);
    function drawPl() {
      if (!document.getElementById('ovnx-preloader') || document.getElementById('ovnx-preloader').classList.contains('fade-out')) return;
      ctx.fillStyle = 'rgba(2,4,14,.12)';
      ctx.fillRect(0, 0, plCanvas.width, plCanvas.height);
      ctx.font = '13px JetBrains Mono,monospace';
      var chars = '0123456789ABCDEF';
      for (var i = 0; i < drops.length; i++) {
        ctx.fillStyle = i % 3 === 0 ? 'rgba(0,245,255,.7)' : 'rgba(155,48,255,.5)';
        ctx.fillText(chars[Math.floor(Math.random() * 16)], i * 22, drops[i] * 13);
        if (drops[i] * 13 > plCanvas.height && Math.random() > .97) drops[i] = 0;
        drops[i] += .5;
      }
      requestAnimationFrame(drawPl);
    }
    drawPl();
  }

  var bar = document.getElementById('pl-bar');
  var statusEl = document.getElementById('pl-status');
  var prog = 0;
  var progInterval = setInterval(function() {
    prog = Math.min(prog + Math.random() * 12, 85);
    if (bar) bar.style.width = prog + '%';
  }, 200);

  function closePl() {
    clearInterval(progInterval);
    if (bar) bar.style.width = '100%';
    if (statusEl) statusEl.textContent = 'Ready';
    setTimeout(function() {
      var pl = document.getElementById('ovnx-preloader');
      if (pl) pl.classList.add('fade-out');
      setTimeout(function() {
        var pl2 = document.getElementById('ovnx-preloader');
        if (pl2) pl2.remove();
      }, 600);
    }, 200);
  }

  // Check if already seen this session (shorter preloader on return visits)
  var alreadySeen = sessionStorage.getItem('ovnx_preloaded');
  var maxWait = alreadySeen ? 800 : 3500;
  if (!alreadySeen) sessionStorage.setItem('ovnx_preloaded', '1');

  // Safety timeout — NEVER block user
  var safetyTimer = setTimeout(closePl, maxWait);

  // Close when page is ready (DOMContentLoaded + small delay for CSS paint)
  function tryClose() {
    clearTimeout(safetyTimer);
    closePl();
  }

  if (document.readyState === 'complete') {
    setTimeout(tryClose, alreadySeen ? 300 : 800);
  } else {
    window.addEventListener('load', function() { setTimeout(tryClose, alreadySeen ? 200 : 500); });
    // Fallback if load never fires
    setTimeout(closePl, maxWait);
  }
})();

/* ══ 2. HEX RAIN CANVAS ══════════════════════════════════════════ */
(function initHexRain() {
  var canvas = document.getElementById('hex-canvas');
  if (!canvas) return;
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    canvas.style.display = 'none';
    return;
  }
  // Skip on low-power mobile
  if (/Android|iPhone|iPad/.test(navigator.userAgent) && window.innerWidth < 480) {
    canvas.style.display = 'none';
    return;
  }

  var ctx = canvas.getContext('2d');
  var HEX = '0123456789ABCDEF';
  var cols, drops, animId;
  var paused = false;
  var COLORS = ['#00f5ff', '#9b30ff', '#00ff88'];

  function resize() {
    canvas.width  = canvas.offsetWidth  || window.innerWidth;
    canvas.height = canvas.offsetHeight || window.innerHeight;
    cols  = Math.floor(canvas.width / 22);
    drops = Array.from({length: cols}, function() { return Math.random() * -50; });
  }

  function draw() {
    if (paused) { animId = requestAnimationFrame(draw); return; }
    ctx.fillStyle = 'rgba(2,4,14,0.08)';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.font = '13px JetBrains Mono,monospace';
    for (var i = 0; i < drops.length; i++) {
      var ch = HEX[Math.floor(Math.random() * 16)];
      var x  = (i / drops.length) * canvas.width;
      var y  = drops[i] * 13;
      var edge = Math.abs((x / canvas.width) - 0.5) * 2;
      ctx.globalAlpha = 0.12 + edge * 0.6;
      ctx.fillStyle   = COLORS[i % COLORS.length];
      ctx.fillText(ch, x, y);
      ctx.globalAlpha = 1;
      if (y > canvas.height && Math.random() > 0.975) drops[i] = 0;
      drops[i] += 0.4 + Math.random() * 0.3;
    }
    animId = requestAnimationFrame(draw);
  }

  window.addEventListener('resize', resize);
  document.addEventListener('visibilitychange', function() {
    paused = document.hidden;
  });
  resize();
  draw();
})();

/* ══ 3. HERO VIDEO — ROBUST AUTOPLAY ════════════════════════════════ */
(function initVideoCtrl() {
  var video = document.getElementById('hero-video');
  var btn   = document.getElementById('video-ctrl-btn');
  if (!video) return;

  // Ensure muted before play (required for autoplay policy)
  video.muted = true;
  video.setAttribute('muted', '');
  video.setAttribute('playsinline', '');

  function tryPlay() {
    var p = video.play();
    if (p && p.catch) {
      p.catch(function(e) {
        // Autoplay blocked — show play button prominently
        if (btn) {
          btn.textContent = '▶';
          btn.setAttribute('aria-label', 'Play background video');
          btn.style.opacity = '1';
        }
      });
    }
  }

  // Start playing
  if (video.readyState >= 2) {
    tryPlay();
  } else {
    video.addEventListener('canplay', tryPlay, {once: true});
  }

  // Video error fallback — show animated gradient
  video.addEventListener('error', function() {
    var hero = document.querySelector('.hero');
    if (hero) {
      hero.style.background = 'linear-gradient(135deg,#030818 0%,#0b1535 40%,#120530 100%)';
    }
    video.style.display = 'none';
  });

  // Pause when page hidden (save CPU)
  document.addEventListener('visibilitychange', function() {
    if (document.hidden) {
      if (!video.paused) video.pause();
    } else {
      if (video.paused) tryPlay();
    }
  });

  if (!btn) return;
  function updateBtn() {
    var pl = video.paused;
    btn.setAttribute('aria-label', pl ? 'Play background video' : 'Pause background video');
    btn.textContent = pl ? '▶' : '⏸';
  }
  btn.addEventListener('click', function() {
    if (video.paused) { tryPlay(); } else { video.pause(); }
    setTimeout(updateBtn, 50);
  });
  video.addEventListener('play',  updateBtn);
  video.addEventListener('pause', updateBtn);
  updateBtn();
})();

/* ══ 4. MOBILE NAV ══════════════════════════════════════════════════ */
(function initMobileNav() {
  var hamburger = document.getElementById('nav-hamburger');
  var mobileNav = document.getElementById('nav-mobile');
  var closeBtn  = document.getElementById('nav-mobile-close');
  if (!hamburger || !mobileNav) return;

  function openNav() {
    mobileNav.classList.add('open');
    hamburger.setAttribute('aria-expanded', 'true');
    document.body.style.overflow = 'hidden';
  }
  function closeNav() {
    mobileNav.classList.remove('open');
    hamburger.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
  }
  hamburger.addEventListener('click', function() {
    mobileNav.classList.contains('open') ? closeNav() : openNav();
  });
  if (closeBtn) closeBtn.addEventListener('click', closeNav);
  mobileNav.addEventListener('click', function(e) { if (e.target === mobileNav) closeNav(); });
  document.addEventListener('keydown', function(e) { if (e.key === 'Escape') closeNav(); });
})();

/* ══ 5. LIVE STATS ══════════════════════════════════════════════════ */
(function initStats() {
  var els = {
    height:    document.getElementById('stat-height'),
    hashrate:  document.getElementById('stat-hashrate'),
    supply:    document.getElementById('stat-supply'),
    maxsupply: document.getElementById('stat-maxsupply')
  };
  if (!els.height && !els.hashrate) return;

  function fmt(n)     { return n>=1e6?(n/1e6).toFixed(2)+'M':n>=1e3?(n/1e3).toFixed(1)+'K':String(n); }
  function fmtH(h)    { return h>=1e9?(h/1e9).toFixed(2)+' GH/s':h>=1e6?(h/1e6).toFixed(2)+' MH/s':h>=1e3?(h/1e3).toFixed(1)+' KH/s':h+' H/s'; }

  fetch('/api/stats.json')
    .then(function(r) { return r.ok ? r.json() : null; })
    .then(function(d) {
      if (!d) { showUnavailable(); return; }
      if (els.height)    els.height.textContent   = fmt(d.height||0);
      if (els.hashrate)  els.hashrate.textContent  = fmtH(d.hash_rate||0);
      if (els.supply)    els.supply.textContent    = fmt(3000000+(d.height||0)*50);
      if (els.maxsupply) els.maxsupply.textContent = '100M';
      var note = document.getElementById('stats-note');
      if (note && d.height) note.textContent = 'Last updated: live';
    })
    .catch(showUnavailable);

  function showUnavailable() {
    Object.values(els).forEach(function(el) { if (el) el.textContent = '—'; });
    var note = document.getElementById('stats-note');
    if (note) note.textContent = 'Network telemetry unavailable';
  }
})();

/* ══ 6. SCROLL REVEAL ═══════════════════════════════════════════════ */
(function initScrollReveal() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (!window.IntersectionObserver) return;

  var style = document.createElement('style');
  style.textContent = [
    '.sr-hidden{opacity:0;transform:translateY(28px);transition:opacity .55s ease,transform .55s ease}',
    '.sr-visible{opacity:1;transform:none}'
  ].join('');
  document.head.appendChild(style);

  var observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(e) {
      if (e.isIntersecting) {
        e.target.classList.add('sr-visible');
        observer.unobserve(e.target);
      }
    });
  }, {threshold: 0.1, rootMargin: '0px 0px -40px 0px'});

  // Apply to cards, sections, roadmap phases after DOM ready
  function applyReveal() {
    var targets = document.querySelectorAll('.card,.roadmap-phase,.section-reveal,.stat-item');
    targets.forEach(function(el, i) {
      if (!el.classList.contains('sr-hidden')) {
        el.classList.add('sr-hidden');
        // Stagger delay
        el.style.transitionDelay = (i % 6) * 0.07 + 's';
        observer.observe(el);
      }
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', applyReveal);
  } else {
    applyReveal();
  }
})();

/* ══ 7. GLOSSARY SEARCH ═════════════════════════════════════════════ */
(function initGlossarySearch() {
  var input = document.getElementById('glossary-search');
  if (!input) return;
  var terms = document.querySelectorAll('[data-term]');
  input.addEventListener('input', function() {
    var q = input.value.toLowerCase().trim();
    terms.forEach(function(el) {
      var match = !q || (el.dataset.term||'').toLowerCase().includes(q) || el.textContent.toLowerCase().includes(q);
      el.style.display = match ? '' : 'none';
    });
  });
})();

/* ══ 8. SMOOTH SCROLL ════════════════════════════════════════════════ */
document.querySelectorAll('a[href^="#"]').forEach(function(a) {
  a.addEventListener('click', function(e) {
    var id = a.getAttribute('href').slice(1);
    var target = document.getElementById(id);
    if (target) { e.preventDefault(); target.scrollIntoView({behavior:'smooth',block:'start'}); }
  });
});

/* ══ 9. ACTIVE NAV LINK ══════════════════════════════════════════════ */
(function markActiveNav() {
  var path = location.pathname.replace(/\/$/, '') || '/';
  document.querySelectorAll('.nav-link').forEach(function(a) {
    var href = (a.getAttribute('href')||'').replace(/\/$/, '');
    if (href && href !== '' && path === href) a.classList.add('active');
  });
})();

/* ══ 10. DROPDOWN NAV ════════════════════════════════════════════════ */
(function initDropdowns() {
  document.querySelectorAll('.nav-dropdown').forEach(function(dd) {
    var btn  = dd.querySelector('.nav-dropdown-btn');
    var menu = dd.querySelector('.nav-dropdown-menu');
    if (!btn || !menu) return;
    btn.addEventListener('click', function(e) {
      e.stopPropagation();
      var open = menu.classList.contains('open');
      document.querySelectorAll('.nav-dropdown-menu.open').forEach(function(m) { m.classList.remove('open'); });
      if (!open) menu.classList.add('open');
      btn.setAttribute('aria-expanded', !open);
    });
  });
  document.addEventListener('click', function() {
    document.querySelectorAll('.nav-dropdown-menu.open').forEach(function(m) { m.classList.remove('open'); });
  });
})();
