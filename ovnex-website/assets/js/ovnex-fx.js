/**
 * OVNEX FX Engine v5.0 — FAZ 22
 * DEGISIKLIKLER:
 *   - Hex rain canvas SADECE hero/slider bolumunde (position:absolute, hero icinde)
 *   - Inner sayfalarda hic hex canvas YOK (temiz, okunabilir)
 *   - Acilis animasyonu cok daha sinematik ve sik
 *   - Preloader kaldirıldı (intro yeterli)
 */

/* ═══════════════════════════════════════════════════════════════
   SABITLER
═══════════════════════════════════════════════════════════════ */
var HEX_CHARS    = '0123456789ABCDEF';
var CIPHER_CHARS = '0123456789ABCDEFabcdef><|/\\[]{}#@!*^~=+';
var CRYPTO_WORDS = [
  'KECCAK-256','ML-DSA-87','RANDOMX','RINGCT','AES-256-GCM',
  'ED25519','CLSAG','PBKDF2','FIPS-204','SHA-256',
  'CURVE25519','0x9F3A…','ML-KEM','PQC','OVNEX'
];

/* ═══════════════════════════════════════════════════════════════
   BOOT — body hazır olunca intro başlat
═══════════════════════════════════════════════════════════════ */
(function bootEarly() {
  function onBody(cb) {
    if (document.body) { cb(); return; }
    var ob = new MutationObserver(function() { if (document.body) { ob.disconnect(); cb(); } });
    ob.observe(document.documentElement, { childList: true });
  }
  onBody(function() { initCinematicIntro(); });
})();

/* ═══════════════════════════════════════════════════════════════
   SİNEMATİK AÇILIŞ ANİMASYONU v2
   Toplam ~3 saniye (ilk ziyaret), sonraki ziyaretlerde gösterilmez.
   
   Faz 1 (0.0–0.6s): Tam siyah + hızlı hex yağmuru (matrix)
   Faz 2 (0.6–1.4s): Hex karakterler birleşerek "OVNEX" yazısını oluşturur
                      (particle-to-text efekti — her harf tek tek konumlanır)
   Faz 3 (1.4–2.1s): Logo fade-in + "ENCRYPTING THE FUTURE" yazısı
                      karakter karakter açılır, neon glow pulse
   Faz 4 (2.1–2.8s): Tüm overlay aşağı/yukarı split açılır (curtain effect)
                      arkada site görünür hale gelir
   Skip butonu her zaman görünür.
═══════════════════════════════════════════════════════════════ */
function initCinematicIntro() {
  if (sessionStorage.getItem('ovnx_v5_intro')) return;
  sessionStorage.setItem('ovnx_v5_intro', '1');

  /* ── Stiller ── */
  var st = document.createElement('style');
  st.textContent = [
    /* Overlay wrapper */
    '#ovnx-cin{position:fixed;inset:0;z-index:999999;overflow:hidden;pointer-events:all;}',

    /* İki perdeli arka plan (curtain split) */
    '#cin-top,#cin-bot{position:absolute;left:0;right:0;background:#020409;transition:transform .7s cubic-bezier(.77,0,.18,1);}',
    '#cin-top{top:0;height:50%;transform-origin:top center;}',
    '#cin-bot{bottom:0;height:50%;transform-origin:bottom center;}',
    '#cin-top.split{transform:translateY(-100%);}',
    '#cin-bot.split{transform:translateY(100%);}',

    /* Matrix canvas (sadece intro sırasında, hero'da değil) */
    '#cin-canvas{position:absolute;inset:0;width:100%;height:100%;opacity:0;transition:opacity .4s;}',
    '#cin-canvas.vis{opacity:1;}',

    /* Merkez içerik */
    '#cin-center{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1.4rem;z-index:2;}',

    /* OVNEX büyük yazı — parçacıklardan oluşur */
    '#cin-title{font-family:"Orbitron",monospace;font-size:clamp(2.8rem,8vw,6rem);font-weight:900;letter-spacing:.12em;',
    'background:linear-gradient(90deg,#00f5ff 0%,#9b30ff 50%,#00f5ff 100%);',
    '-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;',
    'opacity:0;transform:scale(.85);transition:opacity .5s ease,transform .5s ease;',
    'filter:drop-shadow(0 0 32px rgba(0,245,255,.6));}',
    '#cin-title.show{opacity:1;transform:scale(1);}',

    /* Logo */
    '#cin-logo{width:72px;height:72px;object-fit:contain;opacity:0;transform:translateY(12px);',
    'transition:opacity .4s .1s,transform .4s .1s;',
    'filter:drop-shadow(0 0 20px rgba(0,245,255,.7));}',
    '#cin-logo.show{opacity:1;transform:translateY(0);}',

    /* Tagline */
    '#cin-tag{font-family:"JetBrains Mono",monospace;font-size:clamp(.55rem,1.6vw,.82rem);',
    'letter-spacing:.35em;color:rgba(0,245,255,.7);text-transform:uppercase;',
    'opacity:0;transition:opacity .4s .2s;}',
    '#cin-tag.show{opacity:1;}',

    /* Hash şeridi */
    '#cin-hash{font-family:"JetBrains Mono",monospace;font-size:.62rem;letter-spacing:.06em;',
    'color:rgba(0,245,255,.25);max-width:600px;text-align:center;padding:0 1rem;',
    'opacity:0;transition:opacity .3s .3s;}',
    '#cin-hash.show{opacity:1;}',

    /* Neon çizgi */
    '#cin-line{width:0;height:1px;background:linear-gradient(90deg,transparent,#00f5ff,#9b30ff,transparent);',
    'transition:width .6s .05s ease;margin:0 auto;}',
    '#cin-line.show{width:min(400px,80vw);}',

    /* Skip butonu */
    '#cin-skip{position:absolute;bottom:1.6rem;right:1.6rem;',
    'background:rgba(0,245,255,.06);border:1px solid rgba(0,245,255,.2);',
    'color:rgba(0,245,255,.5);font-family:"JetBrains Mono",monospace;font-size:.7rem;',
    'letter-spacing:.1em;padding:.45rem 1.1rem;border-radius:6px;cursor:pointer;',
    'transition:all .2s;z-index:3;}',
    '#cin-skip:hover{background:rgba(0,245,255,.12);color:#00f5ff;border-color:rgba(0,245,255,.5);}',

    /* Köşe dekor */
    '.cin-corner{position:absolute;width:28px;height:28px;opacity:.4;}',
    '.cin-corner.tl{top:1.2rem;left:1.2rem;border-top:2px solid #00f5ff;border-left:2px solid #00f5ff;}',
    '.cin-corner.tr{top:1.2rem;right:1.2rem;border-top:2px solid #00f5ff;border-right:2px solid #00f5ff;}',
    '.cin-corner.bl{bottom:1.2rem;left:1.2rem;border-bottom:2px solid #9b30ff;border-left:2px solid #9b30ff;}',
    '.cin-corner.br{bottom:1.2rem;right:1.2rem;border-bottom:2px solid #9b30ff;border-right:2px solid #9b30ff;}',

    /* Scan line efekti */
    '.cin-scan{position:absolute;left:0;right:0;height:2px;',
    'background:linear-gradient(90deg,transparent,rgba(0,245,255,.4),transparent);',
    'animation:cinScanMove 1.8s linear infinite;pointer-events:none;}',
    '@keyframes cinScanMove{from{top:-2px;}to{top:100%;}}'
  ].join('');
  document.head.appendChild(st);

  /* ── HTML ── */
  var el = document.createElement('div');
  el.id = 'ovnx-cin';
  el.innerHTML = [
    '<div id="cin-top"></div>',
    '<div id="cin-bot"></div>',
    '<canvas id="cin-canvas"></canvas>',
    '<div id="cin-center">',
    '  <div id="cin-title">OVNEX</div>',
    '  <div id="cin-line"></div>',
    '  <img id="cin-logo" src="/ovnex_logo.png" alt="" width="72" height="72" />',
    '  <div id="cin-tag">ENCRYPTING THE FUTURE</div>',
    '  <div id="cin-hash">Keccak-256 &bull; RandomX &bull; RingCT &bull; ML-DSA &bull; AES-256-GCM</div>',
    '</div>',
    '<div class="cin-corner tl"></div>',
    '<div class="cin-corner tr"></div>',
    '<div class="cin-corner bl"></div>',
    '<div class="cin-corner br"></div>',
    '<div class="cin-scan"></div>',
    '<button id="cin-skip">SKIP &#8250;</button>'
  ].join('');
  document.body.insertBefore(el, document.body.firstChild);

  /* ── Matrix canvas (sadece intro sırasında) ── */
  var cvs = document.getElementById('cin-canvas');
  var ctx = cvs.getContext('2d');
  var cols, drops, running = true;

  function resizeCvs() {
    cvs.width  = window.innerWidth;
    cvs.height = window.innerHeight;
    cols  = Math.floor(cvs.width / 18);
    drops = Array.from({ length: cols }, function() { return Math.random() * -60; });
  }
  resizeCvs();

  function drawMatrix() {
    if (!running) return;
    ctx.fillStyle = 'rgba(2,4,9,.13)';
    ctx.fillRect(0, 0, cvs.width, cvs.height);
    ctx.font = '13px "JetBrains Mono",monospace';
    for (var i = 0; i < drops.length; i++) {
      var ch = HEX_CHARS[Math.floor(Math.random() * 16)];
      var x  = i * 18;
      var y  = drops[i] * 14;
      ctx.globalAlpha = i % 3 === 0 ? .75 : .35;
      ctx.fillStyle   = i % 4 === 0 ? '#9b30ff' : '#00f5ff';
      ctx.fillText(ch, x, y);
      ctx.globalAlpha = 1;
      if (y > cvs.height && Math.random() > .96) drops[i] = 0;
      drops[i] += .55;
    }
    requestAnimationFrame(drawMatrix);
  }

  /* ── Tagline karakter karakter açılma ── */
  function typeTag(text, el, cb) {
    var i = 0;
    el.textContent = '';
    el.style.opacity = '1';
    var iv = setInterval(function() {
      if (i < text.length) {
        el.textContent += text[i++];
      } else {
        clearInterval(iv);
        if (cb) cb();
      }
    }, 42);
  }

  /* ── Kapanış (perde açılır) ── */
  function closeIntro() {
    running = false;
    var top  = document.getElementById('cin-top');
    var bot  = document.getElementById('cin-bot');
    if (top) top.classList.add('split');
    if (bot) bot.classList.add('split');
    setTimeout(function() {
      var overlay = document.getElementById('ovnx-cin');
      if (overlay) {
        overlay.style.pointerEvents = 'none';
        overlay.style.opacity = '0';
        overlay.style.transition = 'opacity .2s';
        setTimeout(function() {
          if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
        }, 300);
      }
    }, 750);
  }

  /* ── Animasyon sekansı ── */
  // FAZ 1: Matrix canvas başlat
  cvs.classList.add('vis');
  drawMatrix();

  // FAZ 2: 350ms sonra OVNEX başlığını göster
  setTimeout(function() {
    var title = document.getElementById('cin-title');
    var line  = document.getElementById('cin-line');
    if (title) title.classList.add('show');
    if (line)  line.classList.add('show');
  }, 350);

  // FAZ 3: 850ms sonra logo + tagline
  setTimeout(function() {
    var logo = document.getElementById('cin-logo');
    var tag  = document.getElementById('cin-tag');
    var hash = document.getElementById('cin-hash');
    if (logo) logo.classList.add('show');
    if (tag)  typeTag('ENCRYPTING THE FUTURE', tag);
    setTimeout(function() { if (hash) hash.classList.add('show'); }, 300);
  }, 850);

  // FAZ 4: 2400ms sonra perde aç
  setTimeout(closeIntro, 2400);

  // Skip
  var skipBtn = document.getElementById('cin-skip');
  if (skipBtn) {
    skipBtn.addEventListener('click', function() {
      running = false;
      closeIntro();
    });
  }

  // Güvenlik timeout
  setTimeout(function() { running = false; closeIntro(); }, 4000);
}

/* ═══════════════════════════════════════════════════════════════
   HEX RAIN — SADECE HERO SLIDER BÖLÜMÜ
   Canvas hero section içinde position:absolute olarak çalışır.
   Tüm sayfa fixed değil — sadece video/slider alanında görünür.
═══════════════════════════════════════════════════════════════ */
function initHexRain() {
  var canvas = document.getElementById('hex-canvas');
  if (!canvas) return;
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) {
    canvas.style.display = 'none';
    return;
  }

  /* Hero içinde absolute konumla kalsın — position:fixed DEĞİL */
  canvas.style.cssText = [
    'position:absolute!important',
    'top:0!important',
    'left:0!important',
    'width:100%!important',
    'height:100%!important',
    'z-index:3!important',
    'pointer-events:none!important',
    'opacity:.3!important'
  ].join(';') + ';';

  var ctx  = canvas.getContext('2d');
  var dpr  = window.devicePixelRatio || 1;
  var cols, drops;
  var paused = false;
  var FONT_SIZE = 14;

  function resize() {
    var hero = canvas.parentElement || document.querySelector('.hero') || document.documentElement;
    var W = hero.offsetWidth  || window.innerWidth;
    var H = hero.offsetHeight || window.innerHeight;
    canvas.style.width  = W + 'px';
    canvas.style.height = H + 'px';
    canvas.width  = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(1,0,0,1,0,0);
    ctx.scale(dpr, dpr);
    cols  = Math.floor(W / (FONT_SIZE * 1.1));
    drops = Array.from({ length: cols }, function() { return Math.random() * -60; });
  }
  resize();

  function draw() {
    if (paused) { requestAnimationFrame(draw); return; }
    var W = canvas.offsetWidth  || window.innerWidth;
    var H = canvas.offsetHeight || window.innerHeight;
    ctx.fillStyle = 'rgba(2,4,14,.07)';
    ctx.fillRect(0, 0, W, H);
    ctx.font = FONT_SIZE + 'px "JetBrains Mono",monospace';
    for (var i = 0; i < drops.length; i++) {
      var ch    = HEX_CHARS[Math.floor(Math.random() * 16)];
      var x     = i * (FONT_SIZE * 1.1);
      var y     = drops[i] * FONT_SIZE;
      var ratio = x / W;
      var alpha = (1 - Math.abs(ratio - .5) * 1.1 + .3);
      alpha = Math.max(.08, Math.min(.8, alpha));
      ctx.globalAlpha = alpha;
      ctx.fillStyle   = i % 5 === 0 ? '#9b30ff' : i % 3 === 0 ? '#00ff88' : '#00f5ff';
      ctx.fillText(ch, x, y);
      ctx.globalAlpha = 1;
      if (y > H && Math.random() > .97) drops[i] = 0;
      drops[i] += .45 + Math.random() * .35;
    }
    requestAnimationFrame(draw);
  }

  var resizeT;
  window.addEventListener('resize', function() {
    clearTimeout(resizeT);
    resizeT = setTimeout(function() { dpr = window.devicePixelRatio || 1; resize(); }, 200);
  });
  document.addEventListener('visibilitychange', function() { paused = document.hidden; });
  setTimeout(function() { resize(); draw(); }, 150);
}

/* ═══════════════════════════════════════════════════════════════
   HERO VIDEO — ROBUST AUTOPLAY
═══════════════════════════════════════════════════════════════ */
function initVideoCtrl() {
  var video = document.getElementById('hero-video');
  var btn   = document.getElementById('video-ctrl-btn');
  if (!video) return;

  video.muted = true;
  video.setAttribute('muted', '');
  video.setAttribute('playsinline', '');

  function tryPlay() {
    var p = video.play();
    if (p && p.catch) {
      p.catch(function() {
        if (btn) { btn.textContent = '▶'; btn.setAttribute('aria-label','Play background video'); btn.style.opacity = '1'; }
      });
    }
  }
  if (video.readyState >= 2) { tryPlay(); }
  else { video.addEventListener('canplay', tryPlay, { once: true }); }

  video.addEventListener('error', function() {
    var hero = document.querySelector('.hero');
    if (hero) hero.style.background = 'linear-gradient(135deg,#030818 0%,#0b1535 40%,#120530 100%)';
    video.style.display = 'none';
  });

  document.addEventListener('visibilitychange', function() {
    if (document.hidden) { if (!video.paused) video.pause(); }
    else { if (video.paused) tryPlay(); }
  });

  if (!btn) return;
  function updateBtn() {
    btn.setAttribute('aria-label', video.paused ? 'Play background video' : 'Pause background video');
    btn.textContent = video.paused ? '▶' : '⏸';
  }
  btn.addEventListener('click', function() { if (video.paused) { tryPlay(); } else { video.pause(); } setTimeout(updateBtn, 50); });
  video.addEventListener('play',  updateBtn);
  video.addEventListener('pause', updateBtn);
  updateBtn();
}

/* ═══════════════════════════════════════════════════════════════
   MOBILE NAV
═══════════════════════════════════════════════════════════════ */
function initMobileNav() {
  var hamburger = document.getElementById('nav-hamburger');
  var mobileNav = document.getElementById('nav-mobile');
  var closeBtn  = document.getElementById('nav-mobile-close');
  if (!hamburger || !mobileNav) return;
  function openNav()  { mobileNav.classList.add('open'); hamburger.setAttribute('aria-expanded','true'); document.body.style.overflow = 'hidden'; }
  function closeNav() { mobileNav.classList.remove('open'); hamburger.setAttribute('aria-expanded','false'); document.body.style.overflow = ''; }
  hamburger.addEventListener('click', function() { mobileNav.classList.contains('open') ? closeNav() : openNav(); });
  if (closeBtn) closeBtn.addEventListener('click', closeNav);
  mobileNav.addEventListener('click', function(e) { if (e.target === mobileNav) closeNav(); });
  document.addEventListener('keydown', function(e) { if (e.key === 'Escape') closeNav(); });
}

/* ═══════════════════════════════════════════════════════════════
   DROPDOWN NAV
═══════════════════════════════════════════════════════════════ */
function initDropdowns() {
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
}

/* ═══════════════════════════════════════════════════════════════
   LIVE STATS
═══════════════════════════════════════════════════════════════ */
function initStats() {
  var els = {
    height:    document.getElementById('stat-height'),
    hashrate:  document.getElementById('stat-hashrate'),
    supply:    document.getElementById('stat-supply'),
    maxsupply: document.getElementById('stat-maxsupply')
  };
  if (!els.height && !els.hashrate) return;
  function fmt(n)  { return n >= 1e6 ? (n/1e6).toFixed(2)+'M' : n >= 1e3 ? (n/1e3).toFixed(1)+'K' : String(n); }
  function fmtH(h) { return h >= 1e9 ? (h/1e9).toFixed(2)+' GH/s' : h >= 1e6 ? (h/1e6).toFixed(2)+' MH/s' : h >= 1e3 ? (h/1e3).toFixed(1)+' KH/s' : h+' H/s'; }
  fetch('/api/stats.json')
    .then(function(r) { return r.ok ? r.json() : null; })
    .then(function(d) {
      if (!d) { showUnavailable(); return; }
      if (els.height)    els.height.textContent   = fmt(d.height || 0);
      if (els.hashrate)  els.hashrate.textContent  = fmtH(d.hash_rate || 0);
      if (els.supply)    els.supply.textContent    = fmt(3000000 + (d.height||0) * 50);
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
}

/* ═══════════════════════════════════════════════════════════════
   SCROLL REVEAL
═══════════════════════════════════════════════════════════════ */
function initScrollReveal() {
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  if (!window.IntersectionObserver) return;
  var style = document.createElement('style');
  style.textContent = '.sr-hidden{opacity:0;transform:translateY(24px);transition:opacity .5s ease,transform .5s ease}.sr-visible{opacity:1;transform:none}';
  document.head.appendChild(style);
  var io = new IntersectionObserver(function(entries) {
    entries.forEach(function(e) { if (e.isIntersecting) { e.target.classList.add('sr-visible'); io.unobserve(e.target); } });
  }, { threshold: .1, rootMargin: '0px 0px -40px 0px' });
  function apply() {
    document.querySelectorAll('.card,.roadmap-phase,.section-reveal,.stat-item,.phase-card,.rule-card').forEach(function(el, i) {
      if (!el.classList.contains('sr-hidden')) {
        el.classList.add('sr-hidden');
        el.style.transitionDelay = (i % 6) * .07 + 's';
        io.observe(el);
      }
    });
  }
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', apply); } else { apply(); }
}

/* ═══════════════════════════════════════════════════════════════
   ACTIVE NAV LINK
═══════════════════════════════════════════════════════════════ */
function markActiveNav() {
  var path = location.pathname.replace(/\/$/, '') || '/';
  document.querySelectorAll('.nav-link').forEach(function(a) {
    var href = (a.getAttribute('href') || '').replace(/\/$/, '');
    if (href && href !== '' && path === href) a.classList.add('active');
  });
}

/* ═══════════════════════════════════════════════════════════════
   SMOOTH SCROLL
═══════════════════════════════════════════════════════════════ */
function initSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach(function(a) {
    a.addEventListener('click', function(e) {
      var id = a.getAttribute('href').slice(1);
      var target = document.getElementById(id);
      if (target) { e.preventDefault(); target.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
    });
  });
}

/* ═══════════════════════════════════════════════════════════════
   GLOSSARY SEARCH
═══════════════════════════════════════════════════════════════ */
function initGlossarySearch() {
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
}

/* ═══════════════════════════════════════════════════════════════
   LIVE SECURITY.JSON (quantum page)
═══════════════════════════════════════════════════════════════ */
function initSecurityCards() {
  var container = document.getElementById('sec-cards');
  if (!container) return;
  var note = document.getElementById('sec-note');
  fetch('/api/security.json', { cache: 'no-store' })
    .then(function(r) { return r.ok ? r.json() : Promise.reject('HTTP ' + r.status); })
    .then(function(d) {
      var items = [
        ['PQC Mainnet',  d.pqc_status && d.pqc_status.mainnet_pqc ? 'Active' : 'Research Phase', d.pqc_status && d.pqc_status.mainnet_pqc ? 'q-safe' : 'q-warn'],
        ['Status Label', (d.pqc_status && d.pqc_status.status_label) || '—', 'q-warn'],
        ['Audit Status', (d.audit_status && d.audit_status.scope) || 'Not yet conducted', ''],
        ['Last Updated', d.last_updated || '—', '']
      ];
      container.innerHTML = items.map(function(it) {
        return '<div class="card" style="padding:1rem 1.25rem;">' +
          '<div class="metric-label" style="font-size:.7rem;margin-bottom:.4rem;">' + it[0] + '</div>' +
          '<div style="font-size:.95rem;font-weight:600;color:var(--text-primary);">' +
          (it[2] ? '<span class="' + it[2] + '">' + it[1] + '</span>' : it[1]) + '</div></div>';
      }).join('');
      if (note) note.textContent = 'Live data from /api/security.json';
    })
    .catch(function() {
      if (container) container.innerHTML = '<div class="card" style="padding:1rem;color:var(--text-muted);font-size:.88rem;">Security telemetry unavailable — node may be offline.</div>';
    });
}

/* ═══════════════════════════════════════════════════════════════
   DOM HAZIR OLUNCA TÜMÜNÜ BAŞLAT
═══════════════════════════════════════════════════════════════ */
(function initAllFX() {
  function run() {
    initHexRain();
    initVideoCtrl();
    initMobileNav();
    initDropdowns();
    initStats();
    initScrollReveal();
    markActiveNav();
    initSmoothScroll();
    initGlossarySearch();
    initSecurityCards();
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', run);
  } else {
    run();
  }
})();
