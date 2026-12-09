/**
 * OVNEX FX Engine v4.0 â€” FAZ 21
 * Features:
 *   1. Cipher-Decrypt Intro Overlay (1.5s, skip on second visit)
 *   2. Full-viewport hex/cipher rain canvas (position:fixed, correct DPR)
 *   3. Hero video robust autoplay with WebGL fallback
 *   4. Inner-page ambient hex canvas (pool, wallet, presale, bridge, quantum, etc.)
 *   5. Scroll reveal (cards, sections)
 *   6. Mobile nav, dropdown nav, active nav, smooth scroll
 *   7. Live stats, glossary search
 * No external dependencies. Pure vanilla JS. requestAnimationFrame-based.
 */

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   0. SHARED CONSTANTS
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
var HEX_CHARS   = '0123456789ABCDEF';
var CIPHER_POOL = '0123456789ABCDEFabcdef#@%&!?*^~<>[]{}|\\/$+=-_.,:;';
var OVNEX_GLYPHS = ['0xKECCAK','ML-DSA','RANDOMX','RINGCT','AES256','ED25519','CLSAG','PBKDF2','FIPS204','SHA256','CURVE25519','PQC'];
var BRAND_COLORS = ['#00f5ff','#9b30ff','#00f5ff','#00ff88','#00f5ff'];

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   BOOT: Run immediately on script load (before DOMContentLoaded)
   This ensures intro + preloader are injected ASAP
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
(function bootEarly() {
  // We need body to exist â€” if not, wait for it
  function waitForBody(cb) {
    if (document.body) { cb(); return; }
    var obs = new MutationObserver(function() {
      if (document.body) { obs.disconnect(); cb(); }
    });
    obs.observe(document.documentElement, { childList: true });
  }
  waitForBody(function() {
    initCipherIntro();
    initPreloader();
  });
})();

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   1. CIPHER-DECRYPT INTRO OVERLAY
   - Only shown on first visit per session
   - 1.5s total (0.8s cipher scramble â†’ 0.5s logo reveal â†’ 0.2s fade out)
   - "Skip" button always available
   - NEVER blocks page content after fade-out
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initCipherIntro() {
  // Skip on return visits in same session
  if (sessionStorage.getItem('ovnx_intro_seen')) return;
  sessionStorage.setItem('ovnx_intro_seen', '1');

  var style = document.createElement('style');
  style.textContent = [
    '#ovnx-intro{position:fixed;inset:0;z-index:999999;background:#02040e;display:flex;align-items:center;justify-content:center;flex-direction:column;gap:1.2rem;transition:opacity .4s ease,visibility .4s ease}',
    '#ovnx-intro.done{opacity:0;visibility:hidden;pointer-events:none}',
    '#intro-canvas{position:absolute;inset:0;width:100%;height:100%;opacity:.22}',
    '#intro-inner{position:relative;z-index:2;text-align:center;display:flex;flex-direction:column;align-items:center;gap:.9rem}',
    '#intro-logo{width:72px;height:72px;object-fit:contain;opacity:0;transform:scale(.7);transition:opacity .4s ease,transform .4s ease;filter:drop-shadow(0 0 24px rgba(0,245,255,.7))}',
    '#intro-logo.show{opacity:1;transform:scale(1)}',
    '#intro-cipher{font-family:"JetBrains Mono",monospace;font-size:clamp(.9rem,2.5vw,1.3rem);letter-spacing:.08em;color:#00f5ff;min-height:1.6em;text-shadow:0 0 10px rgba(0,245,255,.5)}',
    '#intro-tagline{font-family:"Orbitron",monospace;font-size:clamp(.55rem,1.5vw,.75rem);letter-spacing:.25em;color:rgba(0,245,255,.5);opacity:0;transition:opacity .3s .2s}',
    '#intro-tagline.show{opacity:1}',
    '#intro-skip{position:absolute;bottom:1.5rem;right:1.5rem;background:none;border:1px solid rgba(0,245,255,.25);color:rgba(0,245,255,.5);font-family:"JetBrains Mono",monospace;font-size:.72rem;padding:.4rem .9rem;border-radius:6px;cursor:pointer;letter-spacing:.08em;transition:border-color .2s,color .2s}',
    '#intro-skip:hover{border-color:rgba(0,245,255,.6);color:#00f5ff}'
  ].join('');
  document.head.appendChild(style);

  var el = document.createElement('div');
  el.id = 'ovnx-intro';
  el.setAttribute('role','dialog');
  el.setAttribute('aria-label','OVNEX loading');
  el.innerHTML = [
    '<canvas id="intro-canvas" aria-hidden="true"></canvas>',
    '<div id="intro-inner">',
    '  <img id="intro-logo" src="/ovnex_logo.png" alt="OVNEX" width="72" height="72" />',
    '  <div id="intro-cipher" aria-live="off" aria-hidden="true"></div>',
    '  <div id="intro-tagline">ENCRYPTING THE FUTURE</div>',
    '</div>',
    '<button id="intro-skip" aria-label="Skip intro">SKIP â€º</button>'
  ].join('');
  document.body.insertBefore(el, document.body.firstChild);

  // Mini hex rain on intro canvas
  var ic = document.getElementById('intro-canvas');
  if (ic) {
    var ictx = ic.getContext('2d');
    var icCols, icDrops;
    function resizeIC() {
      ic.width = window.innerWidth;
      ic.height = window.innerHeight;
      icCols = Math.floor(ic.width / 20);
      icDrops = Array.from({length:icCols}, function() { return Math.random() * -50; });
    }
    resizeIC();
    var icRunning = true;
    (function icDraw() {
      if (!icRunning) return;
      ictx.fillStyle = 'rgba(2,4,14,.1)';
      ictx.fillRect(0,0,ic.width,ic.height);
      ictx.font = '12px "JetBrains Mono",monospace';
      for (var i=0;i<icDrops.length;i++) {
        ictx.fillStyle = i%4===0?'rgba(0,245,255,.7)':'rgba(155,48,255,.4)';
        ictx.fillText(CIPHER_POOL[Math.floor(Math.random()*CIPHER_POOL.length)], i*20, icDrops[i]*13);
        if (icDrops[i]*13 > ic.height && Math.random()>.97) icDrops[i]=0;
        icDrops[i]+=.6;
      }
      requestAnimationFrame(icDraw);
    })();
  }

  // Cipher scramble â†’ target text animation
  var TARGET = 'OVNEX PROTOCOL';
  var cipherEl = document.getElementById('intro-cipher');
  var logoEl = document.getElementById('intro-logo');
  var tagEl = document.getElementById('intro-tagline');
  var scramble = '';
  var revealIndex = 0;
  var SCRAMBLE_TICKS = 18;
  var tick = 0;
  var GLYPH_PHASE_DURATION = 700; // ms of pure cipher phase
  var glyphInterval, revealInterval;

  // Phase 1: pure cipher scramble (glyphs flying)
  glyphInterval = setInterval(function() {
    if (tick < SCRAMBLE_TICKS) {
      var word = OVNEX_GLYPHS[Math.floor(Math.random()*OVNEX_GLYPHS.length)];
      var extra = '';
      for (var x=0;x<Math.floor(Math.random()*8);x++) extra += CIPHER_POOL[Math.floor(Math.random()*CIPHER_POOL.length)];
      if (cipherEl) cipherEl.textContent = extra + word + extra;
      tick++;
    } else {
      clearInterval(glyphInterval);
      startReveal();
    }
  }, GLYPH_PHASE_DURATION / SCRAMBLE_TICKS);

  // Phase 2: character-by-character reveal of TARGET
  function startReveal() {
    revealInterval = setInterval(function() {
      if (revealIndex <= TARGET.length) {
        var revealed = TARGET.slice(0, revealIndex);
        var scramPart = '';
        for (var x=0; x<Math.min(4, TARGET.length - revealIndex); x++) {
          scramPart += CIPHER_POOL[Math.floor(Math.random()*CIPHER_POOL.length)];
        }
        if (cipherEl) cipherEl.textContent = revealed + scramPart;
        revealIndex++;
      } else {
        clearInterval(revealInterval);
        // Phase 3: show logo + tagline
        if (logoEl) logoEl.classList.add('show');
        if (tagEl) tagEl.classList.add('show');
        setTimeout(closeIntro, 600);
      }
    }, 55);
  }

  function closeIntro() {
    icRunning = false;
    var overlay = document.getElementById('ovnx-intro');
    if (overlay) {
      overlay.classList.add('done');
      setTimeout(function() { if (overlay.parentNode) overlay.parentNode.removeChild(overlay); }, 500);
    }
  }

  // Skip button
  var skipBtn = document.getElementById('intro-skip');
  if (skipBtn) {
    skipBtn.addEventListener('click', function() {
      clearInterval(glyphInterval);
      clearInterval(revealInterval);
      closeIntro();
    });
  }

  // Absolute safety: never block page > 2.5s
  setTimeout(function() {
    clearInterval(glyphInterval);
    clearInterval(revealInterval);
    closeIntro();
  }, 2500);
} // end initCipherIntro

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   2. PRELOADER  (shown while page assets load, after intro)
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initPreloader() {
  if (!document.getElementById('ovnx-preloader')) {
    var pl = document.createElement('div');
    pl.id = 'ovnx-preloader';
    pl.setAttribute('role','status');
    pl.setAttribute('aria-label','Loading OVNEX');
    pl.innerHTML = [
      '<canvas id="pl-hex" aria-hidden="true"></canvas>',
      '<div class="pl-inner">',
      '  <img src="/ovnex_logo.png" alt="OVNEX" class="pl-logo" width="72" height="72" />',
      '  <div class="pl-name">OVNEX</div>',
      '  <div class="pl-bar-wrap"><div id="pl-bar" class="pl-bar"></div></div>',
      '  <div class="pl-status" id="pl-status">Initializing...</div>',
      '</div>'
    ].join('');

    var pstyle = document.createElement('style');
    pstyle.textContent = [
      '#ovnx-preloader{position:fixed;inset:0;background:#02040e;z-index:99998;display:flex;align-items:center;justify-content:center;flex-direction:column;transition:opacity .5s ease,visibility .5s ease}',
      '#ovnx-preloader.fade-out{opacity:0;visibility:hidden;pointer-events:none}',
      '#pl-hex{position:absolute;inset:0;width:100%;height:100%;opacity:.18}',
      '.pl-inner{position:relative;z-index:2;text-align:center;display:flex;flex-direction:column;align-items:center;gap:.75rem}',
      '.pl-logo{width:72px;height:72px;object-fit:contain;animation:plPulse 1.6s ease-in-out infinite;filter:drop-shadow(0 0 18px rgba(0,245,255,.5))}',
      '.pl-name{font-family:Orbitron,monospace,sans-serif;font-size:1.4rem;font-weight:900;letter-spacing:.2em;background:linear-gradient(90deg,#00f5ff,#9b30ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}',
      '.pl-bar-wrap{width:200px;height:3px;background:rgba(0,245,255,.12);border-radius:2px;overflow:hidden}',
      '.pl-bar{height:100%;width:0%;background:linear-gradient(90deg,#00f5ff,#9b30ff);border-radius:2px;transition:width .3s ease}',
      '.pl-status{font-family:"JetBrains Mono",monospace,sans-serif;font-size:.7rem;color:rgba(0,245,255,.5);letter-spacing:.1em}',
      '@keyframes plPulse{0%,100%{transform:scale(1);filter:drop-shadow(0 0 12px rgba(0,245,255,.4))}50%{transform:scale(1.08);filter:drop-shadow(0 0 28px rgba(0,245,255,.7))}}'
    ].join('');
    document.head.appendChild(pstyle);
    document.body.insertBefore(pl, document.body.firstChild);
  }

  var plCanvas = document.getElementById('pl-hex');
  if (plCanvas && !window.matchMedia('(prefers-reduced-motion:reduce)').matches) {
    var ctx = plCanvas.getContext('2d');
    var cols, drops;
    function resizePl() {
      plCanvas.width = window.innerWidth;
      plCanvas.height = window.innerHeight;
      cols = Math.floor(plCanvas.width / 22);
      drops = Array.from({length:cols}, function() { return Math.random()*-40; });
    }
    resizePl();
    window.addEventListener('resize', resizePl);
    function drawPl() {
      if (!document.getElementById('ovnx-preloader') || document.getElementById('ovnx-preloader').classList.contains('fade-out')) return;
      ctx.fillStyle = 'rgba(2,4,14,.12)';
      ctx.fillRect(0,0,plCanvas.width,plCanvas.height);
      ctx.font = '13px "JetBrains Mono",monospace';
      for (var i=0;i<drops.length;i++) {
        ctx.fillStyle = i%3===0?'rgba(0,245,255,.7)':'rgba(155,48,255,.5)';
        ctx.fillText(HEX_CHARS[Math.floor(Math.random()*16)], i*22, drops[i]*13);
        if (drops[i]*13>plCanvas.height && Math.random()>.97) drops[i]=0;
        drops[i]+=.5;
      }
      requestAnimationFrame(drawPl);
    }
    drawPl();
  }

  var bar = document.getElementById('pl-bar');
  var statusEl = document.getElementById('pl-status');
  var prog = 0;
  var alreadySeen = sessionStorage.getItem('ovnx_preloaded');
  var maxWait = alreadySeen ? 600 : 2800;
  if (!alreadySeen) sessionStorage.setItem('ovnx_preloaded', '1');

  var progInterval = setInterval(function() {
    prog = Math.min(prog + Math.random()*12, 85);
    if (bar) bar.style.width = prog+'%';
  }, 200);

  function closePl() {
    clearInterval(progInterval);
    if (bar) bar.style.width = '100%';
    if (statusEl) statusEl.textContent = 'Ready';
    setTimeout(function() {
      var pl2 = document.getElementById('ovnx-preloader');
      if (pl2) pl2.classList.add('fade-out');
      setTimeout(function() {
        var pl3 = document.getElementById('ovnx-preloader');
        if (pl3 && pl3.parentNode) pl3.parentNode.removeChild(pl3);
      }, 600);
    }, 200);
  }

  var safetyTimer = setTimeout(closePl, maxWait);
  function tryClose() { clearTimeout(safetyTimer); closePl(); }

  if (document.readyState === 'complete') {
    setTimeout(tryClose, alreadySeen ? 200 : 600);
  } else {
    window.addEventListener('load', function() { setTimeout(tryClose, alreadySeen ? 150 : 400); });
    setTimeout(closePl, maxWait);
  }
} // end initPreloader

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   After DOM is ready: start remaining FX (canvas, video, nav, etc.)
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
(function initAllFX() {
  function run() {
    initHexRain();
    initInnerPageAmbient();
    initVideoCtrl();
    initMobileNav();
    initDropdowns();
    initStats();
    initScrollReveal();
    initHeadingDecrypt();
    markActiveNav();
    initGlossarySearch();
    initSecurityCards();
    initSmoothScroll();
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', run);
  } else {
    run();
  }
})();

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   3. HEX RAIN â€” HERO CANVAS (index.html full-viewport fixed layer)
   Canvas is position:fixed to cover entire viewport including navbar.
   Uses devicePixelRatio for crisp rendering.
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initHexRain() {
  var canvas = document.getElementById('hex-canvas');
  if (!canvas) return;
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) {
    canvas.style.display = 'none';
    return;
  }

  // Force correct positioning â€” full fixed viewport
  canvas.style.cssText = 'position:fixed!important;top:0!important;left:0!important;width:100vw!important;height:100vh!important;z-index:0!important;pointer-events:none!important;';

  var ctx = canvas.getContext('2d');
  var dpr = window.devicePixelRatio || 1;
  var cols, drops;
  var paused = false;
  var FONT_SIZE = 14;

  function resize() {
    var W = window.innerWidth;
    var H = window.innerHeight;
    canvas.style.width  = W + 'px';
    canvas.style.height = H + 'px';
    canvas.width  = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.scale(dpr, dpr);
    cols  = Math.floor(W / (FONT_SIZE * 1.1));
    drops = Array.from({length:cols}, function() { return Math.random()*-60; });
  }
  resize();

  function draw() {
    if (paused) { requestAnimationFrame(draw); return; }
    var W = window.innerWidth;
    var H = window.innerHeight;
    ctx.fillStyle = 'rgba(2,4,14,0.07)';
    ctx.fillRect(0,0,W,H);
    ctx.font = FONT_SIZE + 'px "JetBrains Mono",monospace';

    for (var i=0;i<drops.length;i++) {
      var ch = HEX_CHARS[Math.floor(Math.random()*16)];
      var x  = i*(FONT_SIZE*1.1);
      var y  = drops[i]*FONT_SIZE;
      var ratio = x/W;
      var edge = 1 - Math.abs(ratio-.5)*1.2;
      edge = Math.max(.12, Math.min(1, edge+.3));
      ctx.globalAlpha = edge*.7;
      ctx.fillStyle = BRAND_COLORS[i%BRAND_COLORS.length];
      ctx.fillText(ch, x, y);
      ctx.globalAlpha = 1;
      if (y > H && Math.random()>.97) drops[i]=0;
      drops[i] += .5 + Math.random()*.4;
    }
    requestAnimationFrame(draw);
  }

  var resizeTimer;
  window.addEventListener('resize', function() {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function() {
      dpr = window.devicePixelRatio || 1;
      resize();
    }, 150);
  });
  document.addEventListener('visibilitychange', function() { paused = document.hidden; });

  setTimeout(function() { resize(); draw(); }, 120);
} // end initHexRain

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   4. INNER-PAGE AMBIENT HEX CANVAS
   Injected into pages that have no #hex-canvas but have class="inner-page"
   or any inner page (pool, wallet, presale, bridge, quantum, explorer, etc.)
   Creates a subtle fixed background â€” doesn't overwhelm text content.
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initInnerPageAmbient() {
  // Run only on inner pages (no hero video), skip homepage
  if (document.getElementById('hex-canvas')) return; // already has hero canvas
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) return;

  var canvas = document.createElement('canvas');
  canvas.id = 'inner-hex-canvas';
  canvas.setAttribute('aria-hidden','true');
  canvas.style.cssText = 'position:fixed;top:0;left:0;width:100vw;height:100vh;z-index:0;pointer-events:none;opacity:.18;';
  document.body.appendChild(canvas);

  var ctx = canvas.getContext('2d');
  var dpr = window.devicePixelRatio || 1;
  var cols, drops;
  var paused = false;
  var FONT_SIZE = 13;

  function resize() {
    var W = window.innerWidth;
    var H = window.innerHeight;
    canvas.style.width  = W + 'px';
    canvas.style.height = H + 'px';
    canvas.width  = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(1,0,0,1,0,0);
    ctx.scale(dpr, dpr);
    cols  = Math.floor(W / (FONT_SIZE * 1.3));
    drops = Array.from({length:cols}, function() { return Math.random()*-80; });
  }
  resize();

  function draw() {
    if (paused) { requestAnimationFrame(draw); return; }
    var W = window.innerWidth;
    var H = window.innerHeight;
    ctx.fillStyle = 'rgba(2,4,14,0.09)';
    ctx.fillRect(0,0,W,H);
    ctx.font = FONT_SIZE+'px "JetBrains Mono",monospace';
    for (var i=0;i<drops.length;i++) {
      // Alternate between hex chars and crypto glyphs for variety
      var src = i%7===0 ? CIPHER_POOL : HEX_CHARS;
      var ch = src[Math.floor(Math.random()*src.length)];
      var x = i*(FONT_SIZE*1.3);
      var y = drops[i]*FONT_SIZE;
      ctx.globalAlpha = .6;
      ctx.fillStyle = i%3===0?'#00f5ff':i%3===1?'#9b30ff':'#00ff88';
      ctx.fillText(ch, x, y);
      ctx.globalAlpha = 1;
      if (y>H && Math.random()>.97) drops[i]=0;
      drops[i] += .35 + Math.random()*.3;
    }
    requestAnimationFrame(draw);
  }

  var resizeTimer;
  window.addEventListener('resize', function() {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function() { dpr=window.devicePixelRatio||1; resize(); }, 150);
  });
  document.addEventListener('visibilitychange', function() { paused = document.hidden; });

  setTimeout(function() { resize(); draw(); }, 150);
} // end initInnerPageAmbient

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   5. HERO VIDEO â€” ROBUST AUTOPLAY
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initVideoCtrl() {
  var video = document.getElementById('hero-video');
  var btn   = document.getElementById('video-ctrl-btn');
  if (!video) return;

  video.muted = true;
  video.setAttribute('muted','');
  video.setAttribute('playsinline','');

  function tryPlay() {
    var p = video.play();
    if (p && p.catch) {
      p.catch(function() {
        if (btn) { btn.textContent='â–¶'; btn.setAttribute('aria-label','Play background video'); btn.style.opacity='1'; }
      });
    }
  }

  if (video.readyState >= 2) { tryPlay(); }
  else { video.addEventListener('canplay', tryPlay, {once:true}); }

  video.addEventListener('error', function() {
    var hero = document.querySelector('.hero');
    if (hero) hero.style.background='linear-gradient(135deg,#030818 0%,#0b1535 40%,#120530 100%)';
    video.style.display='none';
  });

  document.addEventListener('visibilitychange', function() {
    if (document.hidden) { if (!video.paused) video.pause(); }
    else { if (video.paused) tryPlay(); }
  });

  if (!btn) return;
  function updateBtn() {
    var pl=video.paused;
    btn.setAttribute('aria-label', pl?'Play background video':'Pause background video');
    btn.textContent = pl?'â–¶':'â¸';
  }
  btn.addEventListener('click', function() { if(video.paused){tryPlay();}else{video.pause();} setTimeout(updateBtn,50); });
  video.addEventListener('play', updateBtn);
  video.addEventListener('pause', updateBtn);
  updateBtn();
} // end initVideoCtrl

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   6. MOBILE NAV
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initMobileNav() {
  var hamburger = document.getElementById('nav-hamburger');
  var mobileNav = document.getElementById('nav-mobile');
  var closeBtn  = document.getElementById('nav-mobile-close');
  if (!hamburger || !mobileNav) return;

  function openNav()  { mobileNav.classList.add('open'); hamburger.setAttribute('aria-expanded','true'); document.body.style.overflow='hidden'; }
  function closeNav() { mobileNav.classList.remove('open'); hamburger.setAttribute('aria-expanded','false'); document.body.style.overflow=''; }
  hamburger.addEventListener('click', function() { mobileNav.classList.contains('open')?closeNav():openNav(); });
  if (closeBtn) closeBtn.addEventListener('click', closeNav);
  mobileNav.addEventListener('click', function(e) { if(e.target===mobileNav) closeNav(); });
  document.addEventListener('keydown', function(e) { if(e.key==='Escape') closeNav(); });
} // end initMobileNav

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   7. DROPDOWN NAV
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initDropdowns() {
  document.querySelectorAll('.nav-dropdown').forEach(function(dd) {
    var btn  = dd.querySelector('.nav-dropdown-btn');
    var menu = dd.querySelector('.nav-dropdown-menu');
    if (!btn||!menu) return;
    btn.addEventListener('click', function(e) {
      e.stopPropagation();
      var open=menu.classList.contains('open');
      document.querySelectorAll('.nav-dropdown-menu.open').forEach(function(m){m.classList.remove('open');});
      if (!open) menu.classList.add('open');
      btn.setAttribute('aria-expanded',!open);
    });
  });
  document.addEventListener('click', function() {
    document.querySelectorAll('.nav-dropdown-menu.open').forEach(function(m){m.classList.remove('open');});
  });
} // end named function

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   8. LIVE STATS
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initStats() {
  var els = {
    height:   document.getElementById('stat-height'),
    hashrate: document.getElementById('stat-hashrate'),
    supply:   document.getElementById('stat-supply'),
    maxsupply:document.getElementById('stat-maxsupply')
  };
  if (!els.height && !els.hashrate) return;

  function fmt(n) { return n>=1e6?(n/1e6).toFixed(2)+'M':n>=1e3?(n/1e3).toFixed(1)+'K':String(n); }
  function fmtH(h){ return h>=1e9?(h/1e9).toFixed(2)+' GH/s':h>=1e6?(h/1e6).toFixed(2)+' MH/s':h>=1e3?(h/1e3).toFixed(1)+' KH/s':h+' H/s'; }

  fetch('/api/stats.json')
    .then(function(r){return r.ok?r.json():null;})
    .then(function(d){
      if (!d) { showUnavailable(); return; }
      if (els.height)    els.height.textContent   = fmt(d.height||0);
      if (els.hashrate)  els.hashrate.textContent  = fmtH(d.hash_rate||0);
      if (els.supply)    els.supply.textContent    = fmt(3000000+(d.height||0)*50);
      if (els.maxsupply) els.maxsupply.textContent = '100M';
      var note=document.getElementById('stats-note');
      if (note && d.height) note.textContent='Last updated: live';
    })
    .catch(showUnavailable);

  function showUnavailable() {
    Object.values(els).forEach(function(el){if(el)el.textContent='â€”';});
    var note=document.getElementById('stats-note');
    if(note) note.textContent='Network telemetry unavailable';
  }
} // end named function

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   9. SCROLL REVEAL
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initScrollReveal() {
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  if (!window.IntersectionObserver) return;

  var style=document.createElement('style');
  style.textContent=[
    '.sr-hidden{opacity:0;transform:translateY(28px);transition:opacity .55s ease,transform .55s ease}',
    '.sr-visible{opacity:1;transform:none}'
  ].join('');
  document.head.appendChild(style);

  var observer = new IntersectionObserver(function(entries) {
    entries.forEach(function(e) {
      if (e.isIntersecting) { e.target.classList.add('sr-visible'); observer.unobserve(e.target); }
    });
  }, {threshold:.1, rootMargin:'0px 0px -40px 0px'});

  function applyReveal() {
    document.querySelectorAll('.card,.roadmap-phase,.section-reveal,.stat-item,.phase-card,.rule-card').forEach(function(el,i) {
      if (!el.classList.contains('sr-hidden')) {
        el.classList.add('sr-hidden');
        el.style.transitionDelay = (i%6)*.07+'s';
        observer.observe(el);
      }
    });
  }
  if (document.readyState==='loading') { document.addEventListener('DOMContentLoaded',applyReveal); }
  else { applyReveal(); }
} // end named function

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   10. CIPHER-DECODE SCROLL REVEAL for headings
   When a heading enters viewport, it scrambles then decodes to real text.
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initHeadingDecrypt() {
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  if (!window.IntersectionObserver) return;

  var CHARS = '0123456789ABCDEF#@%&!?';
  function scrambleDecode(el) {
    var original = el.dataset.originalText || el.textContent;
    el.dataset.originalText = original;
    var total = original.length;
    var revealed = 0;
    var interval = setInterval(function() {
      if (revealed > total) { el.textContent = original; clearInterval(interval); return; }
      var out = original.slice(0,revealed);
      for (var x=0; x<Math.min(3,total-revealed); x++) out += CHARS[Math.floor(Math.random()*CHARS.length)];
      el.textContent = out;
      revealed++;
    }, 40);
  }

  var io = new IntersectionObserver(function(entries) {
    entries.forEach(function(e) {
      if (e.isIntersecting) {
        scrambleDecode(e.target);
        io.unobserve(e.target);
      }
    });
  }, {threshold:.5});

  function attachDecrypt() {
    // Only section-level h2 headings (not navbar, not hero title)
    document.querySelectorAll('main h2, main h3.section-heading').forEach(function(el) {
      if (!el.dataset.decryptDone) {
        el.dataset.decryptDone='1';
        io.observe(el);
      }
    });
  }
  if (document.readyState==='loading') { document.addEventListener('DOMContentLoaded',attachDecrypt); }
  else { attachDecrypt(); }
} // end named function

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   11. ACTIVE NAV LINK
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function markActiveNav() {
  var path = location.pathname.replace(/\/$/, '') || '/';
  document.querySelectorAll('.nav-link').forEach(function(a) {
    var href=(a.getAttribute('href')||'').replace(/\/$/, '');
    if (href && href!=='' && path===href) a.classList.add('active');
  });
} // end named function

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   12. SMOOTH SCROLL
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach(function(a) {
    a.addEventListener('click', function(e) {
      var id=a.getAttribute('href').slice(1);
      var target=document.getElementById(id);
      if(target){e.preventDefault();target.scrollIntoView({behavior:'smooth',block:'start'});}
    });
  });
}
/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   13. GLOSSARY SEARCH
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initGlossarySearch() {
  var input=document.getElementById('glossary-search');
  if (!input) return;
  var terms=document.querySelectorAll('[data-term]');
  input.addEventListener('input', function() {
    var q=input.value.toLowerCase().trim();
    terms.forEach(function(el) {
      var match=!q||(el.dataset.term||'').toLowerCase().includes(q)||el.textContent.toLowerCase().includes(q);
      el.style.display=match?'':'none';
    });
  });
} // end named function

/* â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•
   14. LIVE SECURITY.JSON (quantum page)
â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• */
function initSecurityCards() {
  var container = document.getElementById('sec-cards');
  if (!container) return;
  var note = document.getElementById('sec-note');

  fetch('/api/security.json', {cache:'no-store'})
    .then(function(r){return r.ok?r.json():Promise.reject('HTTP '+r.status);})
    .then(function(d){
      var items = [
        ['PQC Mainnet', d.pqc_status&&d.pqc_status.mainnet_pqc?'Active':'Research Phase', d.pqc_status&&d.pqc_status.mainnet_pqc?'q-safe':'q-warn'],
        ['Status Label', (d.pqc_status&&d.pqc_status.status_label)||'â€”', 'q-warn'],
        ['Audit Status', (d.audit_status&&d.audit_status.scope)||'Not yet conducted', ''],
        ['Last Updated', d.last_updated||'â€”', '']
      ];
      container.innerHTML = items.map(function(it){
        return '<div class="card" style="padding:1rem 1.25rem;">'+
          '<div class="metric-label" style="font-size:.7rem;margin-bottom:.4rem;">'+it[0]+'</div>'+
          '<div style="font-size:.95rem;font-weight:600;color:var(--text-primary);">'+
          (it[2]?'<span class="'+it[2]+'">'+it[1]+'</span>':it[1])+
          '</div></div>';
      }).join('');
      if (note) note.textContent='Live data from /api/security.json';
    })
    .catch(function(){
      if (container) container.innerHTML='<div class="card" style="padding:1rem;color:var(--text-muted);font-size:.88rem;">Security telemetry unavailable â€” node may be offline.</div>';
    });
} // end named function