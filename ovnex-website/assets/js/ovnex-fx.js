/**
 * OVNEX FX Engine v8.0
 * - Cinematic intro: OVNEX logo + encryption cipher decode animation
 * - Hero WebGL cyber background (particle network + data streams)
 * - Ambient particles on inner pages
 */

/* ?? Session key: change to force replay for all visitors ?? */
var INTRO_KEY = 'ovnx_v8_intro';

/* ?? Boot immediately when body is available ?? */
(function bootEarly() {
  function onBody(cb) {
    if (document.body) { cb(); return; }
    var ob = new MutationObserver(function() {
      if (document.body) { ob.disconnect(); cb(); }
    });
    ob.observe(document.documentElement, { childList: true });
  }
  onBody(initCinematicIntro);
})();

/* =============================================================
   CINEMATIC INTRO v4 ? "OVNEX DECRYPTION"
   
   Timeline:
   0.0s  Black screen, scanlines boot
   0.3s  Random cipher chars fill screen (matrix-style but denser)
   0.8s  Cipher chars converge spelling "OVNEX" letter by letter
   1.4s  "OVNEX" morphs: outline glow -> filled gradient
   1.7s  Logo drops in from above with glow burst
   2.0s  Tagline types out: "ENCRYPTING THE FUTURE"
   2.5s  Hash line + tech labels appear
   2.9s  Curtain wipe (top+bottom) reveals the site
   
   Always visible: SKIP button
   Plays once per session, replay button in nav after
   ============================================================= */
function initCinematicIntro() {
  if (sessionStorage.getItem(INTRO_KEY)) return;
  sessionStorage.setItem(INTRO_KEY, '1');

  /* ---- Inject CSS ---- */
  var s = document.createElement('style');
  s.textContent =
    /* Overlay */
    '#oi{position:fixed;inset:0;z-index:999999;background:#000;overflow:hidden;font-family:monospace;}' +
    /* Curtain panels */
    '#ot,#ob{position:absolute;left:0;right:0;background:#000;z-index:8;transition:transform .9s cubic-bezier(.87,0,.13,1);}' +
    '#ot{top:0;height:50%;transform-origin:top;}' +
    '#ob{bottom:0;height:50%;transform-origin:bottom;}' +
    '#ot.gone{transform:translateY(-100%);}' +
    '#ob.gone{transform:translateY(100%);}' +
    /* Canvas */
    '#oc{position:absolute;inset:0;width:100%;height:100%;}' +
    /* Center stage */
    '#occ{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.8rem;z-index:3;pointer-events:none;}' +
    /* Big OVNEX title */
    '#otl{font-family:Orbitron,monospace;font-size:clamp(3.5rem,10vw,8rem);font-weight:900;' +
      'letter-spacing:.2em;color:#00f5ff;position:relative;text-align:center;' +
      'text-shadow:0 0 20px rgba(0,245,255,.8),0 0 60px rgba(0,245,255,.4),0 0 120px rgba(0,245,255,.2);' +
      'opacity:0;transform:scale(1.15);transition:opacity .5s,transform .5s;}' +
    '#otl.show{opacity:1;transform:scale(1);}' +
    /* Logo */
    '#olog{width:70px;height:70px;object-fit:contain;opacity:0;transform:translateY(-30px);' +
      'filter:drop-shadow(0 0 20px rgba(0,245,255,1)) drop-shadow(0 0 40px rgba(155,48,255,.7));' +
      'transition:opacity .5s,transform .5s cubic-bezier(.34,1.56,.64,1);}' +
    '#olog.show{opacity:1;transform:translateY(0);}' +
    /* Neon line */
    '#oline{height:1px;width:0;background:linear-gradient(90deg,transparent,#00f5ff,#9b30ff,transparent);' +
      'box-shadow:0 0 8px #00f5ff;transition:width .8s ease;margin:0 auto;}' +
    '#oline.show{width:min(500px,80vw);}' +
    /* Tagline */
    '#otag{font-size:clamp(.6rem,1.8vw,.85rem);letter-spacing:.4em;color:rgba(0,245,255,.9);' +
      'text-transform:uppercase;min-height:1.4em;text-shadow:0 0 10px rgba(0,245,255,.5);}' +
    /* Tech labels row */
    '#olabs{display:flex;gap:clamp(.4rem,1.5vw,1rem);flex-wrap:wrap;justify-content:center;' +
      'opacity:0;transition:opacity .4s .2s;margin-top:.3rem;}' +
    '#olabs.show{opacity:1;}' +
    '.olab{font-size:clamp(.45rem,1.1vw,.62rem);letter-spacing:.12em;padding:.25rem .6rem;' +
      'border:1px solid rgba(0,245,255,.2);color:rgba(0,245,255,.45);border-radius:3px;}' +
    /* Skip */
    '#oskip{position:absolute;bottom:1.5rem;right:1.5rem;z-index:10;pointer-events:all;' +
      'background:rgba(0,245,255,.07);border:1px solid rgba(0,245,255,.25);' +
      'color:rgba(0,245,255,.6);font-family:monospace;font-size:.7rem;letter-spacing:.1em;' +
      'padding:.4rem 1rem;border-radius:5px;cursor:pointer;transition:all .2s;}' +
    '#oskip:hover{background:rgba(0,245,255,.15);color:#00f5ff;}' +
    /* Scanlines overlay */
    '#oscn{position:absolute;inset:0;z-index:2;pointer-events:none;' +
      'background:repeating-linear-gradient(0deg,transparent,transparent 2px,rgba(0,0,0,.08) 2px,rgba(0,0,0,.08) 4px);}' +
    /* Boot text top-left */
    '#oboot{position:absolute;top:1.4rem;left:1.6rem;z-index:4;font-size:.6rem;' +
      'color:rgba(0,245,255,.35);letter-spacing:.05em;line-height:1.8;}' +
    /* Corners */
    '.ocnr{position:absolute;width:28px;height:28px;z-index:4;}' +
    '.ocnr.tl{top:1.2rem;left:1.2rem;border-top:1px solid rgba(0,245,255,.4);border-left:1px solid rgba(0,245,255,.4);}' +
    '.ocnr.tr{top:1.2rem;right:1.2rem;border-top:1px solid rgba(0,245,255,.4);border-right:1px solid rgba(0,245,255,.4);}' +
    '.ocnr.bl{bottom:1.2rem;left:1.2rem;border-bottom:1px solid rgba(155,48,255,.4);border-left:1px solid rgba(155,48,255,.4);}' +
    '.ocnr.br{bottom:1.2rem;right:1.2rem;border-bottom:1px solid rgba(155,48,255,.4);border-right:1px solid rgba(155,48,255,.4);}' +
    /* Replay btn */
    '.orpl{background:transparent;border:1px solid rgba(0,245,255,.2);color:rgba(0,245,255,.45);' +
      'font-family:monospace;font-size:.6rem;letter-spacing:.1em;padding:.25rem .7rem;' +
      'border-radius:4px;cursor:pointer;transition:all .2s;margin-left:.5rem;}' +
    '.orpl:hover{color:#00f5ff;border-color:rgba(0,245,255,.5);}';
  document.head.appendChild(s);

  /* ---- Build DOM ---- */
  var oi = document.createElement('div'); oi.id = 'oi';
  oi.innerHTML =
    '<div id="ot"></div>' +
    '<div id="ob"></div>' +
    '<canvas id="oc"></canvas>' +
    '<div id="oscn"></div>' +
    '<div id="oboot">OVNEX PROTOCOL v2.0<br>INITIALIZING CRYPTOGRAPHIC ENGINE...<br>RandomX OK &gt; RingCT OK &gt; AES-256 OK</div>' +
    '<div id="occ">' +
      '<img id="olog" src="/ovnex_logo.png" alt="" width="70" height="70" loading="eager" />' +
      '<div id="otl">OVNEX</div>' +
      '<div id="oline"></div>' +
      '<div id="otag"></div>' +
      '<div id="olabs">' +
        '<span class="olab">KECCAK-256</span>' +
        '<span class="olab">RANDOMX</span>' +
        '<span class="olab">RINGCT</span>' +
        '<span class="olab">ML-DSA</span>' +
        '<span class="olab">AES-256</span>' +
        '<span class="olab">ED25519</span>' +
      '</div>' +
    '</div>' +
    '<div class="ocnr tl"></div>' +
    '<div class="ocnr tr"></div>' +
    '<div class="ocnr bl"></div>' +
    '<div class="ocnr br"></div>' +
    '<button id="oskip">SKIP &#8250;</button>';
  document.body.insertBefore(oi, document.body.firstChild);

  /* ---- Canvas: cipher rain + particle bursts ---- */
  var cvs = document.getElementById('oc');
  var ctx = cvs.getContext('2d');
  var W, H, cols, drops, running = true;
  var CHARS = '0123456789ABCDEFabcdef#@!*^><|/\\[]{}=+~';
  var CRYPTO = ['KECCAK','ML-DSA','RANDOMX','RINGCT','AES256','ED25519','SHA256','FIPS204','CLSAG','0xA9F3','PBKDF2','PQC'];
  var phase = 0; // 0=rain, 1=cipher flash, 2=converge, 3=done
  var burstParticles = [];

  function resize() {
    W = cvs.width  = window.innerWidth;
    H = cvs.height = window.innerHeight;
    cols  = Math.floor(W / 16);
    drops = Array.from({length: cols}, function() { return Math.random() * -80; });
  }
  resize();

  /* Cipher word flashes */
  var flashWords = [];
  function spawnFlash() {
    if (phase > 1) return;
    var word = CRYPTO[Math.floor(Math.random() * CRYPTO.length)];
    flashWords.push({
      text: word,
      x: Math.random() * (W - 120) + 20,
      y: Math.random() * (H - 40) + 20,
      alpha: 0, life: 0, maxLife: 60,
      col: Math.random() < .4 ? '#9b30ff' : '#00f5ff',
      size: Math.random() * 4 + 10
    });
  }
  var flashTimer = setInterval(spawnFlash, 90);

  /* Burst particles (logo reveal) */
  function doBurst(cx, cy) {
    for (var i = 0; i < 80; i++) {
      var angle = Math.random() * Math.PI * 2;
      var speed = Math.random() * 6 + 2;
      burstParticles.push({
        x: cx, y: cy,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        alpha: 1, size: Math.random() * 3 + 1,
        col: Math.random() < .5 ? '#00f5ff' : '#9b30ff'
      });
    }
  }

  function drawFrame() {
    if (!running) return;

    /* Trail fade */
    ctx.fillStyle = phase === 0 ? 'rgba(0,0,0,.1)' : phase === 1 ? 'rgba(0,0,0,.14)' : 'rgba(0,0,0,.2)';
    ctx.fillRect(0, 0, W, H);

    /* Cipher rain (phase 0 and 1) */
    if (phase < 2) {
      ctx.font = '13px monospace';
      for (var i = 0; i < drops.length; i++) {
        var ch = CHARS[Math.floor(Math.random() * CHARS.length)];
        var x  = i * 16 + 2;
        var y  = drops[i] * 14;
        var isBright = i % 7 === 0;
        ctx.globalAlpha = isBright ? .9 : .25;
        ctx.fillStyle = isBright ? '#00f5ff' : (i % 3 === 0 ? '#9b30ff' : '#004d55');
        ctx.fillText(ch, x, y);
        ctx.globalAlpha = 1;
        if (y > H && Math.random() > .95) drops[i] = 0;
        drops[i] += .6 + Math.random() * .4;
      }
    }

    /* Flash words */
    for (var fi = flashWords.length - 1; fi >= 0; fi--) {
      var fw = flashWords[fi];
      fw.life++;
      fw.alpha = fw.life < 20 ? fw.life / 20 : (fw.maxLife - fw.life) / 20;
      if (fw.alpha <= 0 || fw.life >= fw.maxLife) { flashWords.splice(fi, 1); continue; }
      ctx.save();
      ctx.globalAlpha = fw.alpha * .7;
      ctx.fillStyle = fw.col;
      ctx.font = 'bold ' + fw.size + 'px monospace';
      ctx.letterSpacing = '.1em';
      ctx.fillText(fw.text, fw.x, fw.y);
      ctx.restore();
    }

    /* Burst particles */
    for (var bi = burstParticles.length - 1; bi >= 0; bi--) {
      var bp = burstParticles[bi];
      bp.x += bp.vx; bp.y += bp.vy;
      bp.vx *= .92; bp.vy *= .92;
      bp.alpha -= .025;
      if (bp.alpha <= 0) { burstParticles.splice(bi, 1); continue; }
      ctx.save();
      ctx.globalAlpha = bp.alpha;
      ctx.fillStyle = bp.col;
      ctx.shadowColor = bp.col;
      ctx.shadowBlur = 6;
      ctx.beginPath();
      ctx.arc(bp.x, bp.y, bp.size, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    requestAnimationFrame(drawFrame);
  }
  drawFrame();

  /* ---- Typewriter ---- */
  function typewrite(el, text, speed, cb) {
    el.textContent = '';
    var i = 0;
    var iv = setInterval(function() {
      if (i < text.length) { el.textContent += text[i++]; }
      else { clearInterval(iv); if (cb) cb(); }
    }, speed);
  }

  /* ---- Close intro (curtain wipe) ---- */
  function closeIntro() {
    if (!running) return;
    running = false;
    clearInterval(flashTimer);
    phase = 3;

    setTimeout(function() {
      var top = document.getElementById('ot');
      var bot = document.getElementById('ob');
      if (top) top.classList.add('gone');
      if (bot) bot.classList.add('gone');

      setTimeout(function() {
        var overlay = document.getElementById('oi');
        if (overlay) {
          overlay.style.pointerEvents = 'none';
          overlay.style.transition = 'opacity .3s';
          overlay.style.opacity = '0';
          setTimeout(function() {
            if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
            /* Inject replay button */
            setTimeout(function() {
              var ni = document.querySelector('.nav-inner');
              if (ni && !ni.querySelector('.orpl')) {
                var rb = document.createElement('button');
                rb.className = 'orpl';
                rb.textContent = 'INTRO';
                rb.title = 'Replay intro';
                rb.addEventListener('click', function() {
                  sessionStorage.removeItem(INTRO_KEY);
                  location.reload();
                });
                ni.appendChild(rb);
              }
            }, 500);
          }, 350);
        }
      }, 950);
    }, 100);
  }

  /* ---- Animation sequence ---- */

  /* Phase 0 (0-300ms): boot text visible, rain starts */

  /* Phase 1 (300ms): cipher flash words appear */
  setTimeout(function() {
    phase = 1;
  }, 300);

  /* Phase 2 (900ms): show OVNEX title */
  setTimeout(function() {
    phase = 2;
    clearInterval(flashTimer);
    flashWords = [];
    var title = document.getElementById('otl');
    if (title) title.classList.add('show');
    var line  = document.getElementById('oline');
    if (line)  line.classList.add('show');
  }, 900);

  /* Phase 3 (1400ms): logo burst */
  setTimeout(function() {
    var logo = document.getElementById('olog');
    if (logo) {
      logo.classList.add('show');
      /* Burst from logo center */
      setTimeout(function() {
        doBurst(W / 2, H / 2 - 60);
      }, 200);
    }
  }, 1400);

  /* Phase 4 (1800ms): typewrite tagline */
  setTimeout(function() {
    var tag = document.getElementById('otag');
    if (tag) typewrite(tag, 'ENCRYPTING THE FUTURE', 38);
  }, 1800);

  /* Phase 5 (2200ms): tech labels */
  setTimeout(function() {
    var labs = document.getElementById('olabs');
    if (labs) labs.classList.add('show');
  }, 2200);

  /* Phase 6 (3000ms): curtain close */
  setTimeout(closeIntro, 3000);

  /* Skip button */
  var skipBtn = document.getElementById('oskip');
  if (skipBtn) skipBtn.addEventListener('click', function() { running = false; closeIntro(); });

  /* Safety net */
  setTimeout(function() { if (running) closeIntro(); }, 6000);
}

/* =============================================================
   HERO BACKGROUND ? WebGL Cyber Network
   Renders animated particle node network + data stream lines
   Falls back to CSS gradient if canvas unavailable
   ============================================================= */
function initHeroBg() {
  /* Only on pages with #hero-bg-canvas */
  var canvas = document.getElementById('hero-bg-canvas');
  if (!canvas) return;
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) return;

  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:1;opacity:.55;';

  var ctx = canvas.getContext('2d');
  var dpr = window.devicePixelRatio || 1;
  var W, H, nodes, edges, streams, paused = false;

  var NODE_COUNT = window.innerWidth < 768 ? 40 : 80;

  function mkNode() {
    return {
      x: Math.random() * W, y: Math.random() * H,
      vx: (Math.random() - .5) * .3, vy: (Math.random() - .5) * .3,
      r: Math.random() * 2.5 + .8,
      pulse: Math.random() * Math.PI * 2,
      col: Math.random() < .2 ? '#9b30ff' : '#00f5ff'
    };
  }

  function resize() {
    var hero = canvas.parentElement || document.documentElement;
    W = hero.offsetWidth  || window.innerWidth;
    H = hero.offsetHeight || window.innerHeight;
    canvas.width  = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    canvas.style.width  = W + 'px';
    canvas.style.height = H + 'px';
    ctx.setTransform(1,0,0,1,0,0);
    ctx.scale(dpr, dpr);
    nodes = Array.from({length: NODE_COUNT}, mkNode);
    streams = [];
  }
  resize();

  /* Data stream: a bright line traveling along an edge */
  function mkStream(a, b) {
    return { ax: a.x, ay: a.y, bx: b.x, by: b.y, t: 0, speed: .008 + Math.random() * .012 };
  }

  var tick = 0;
  function draw() {
    if (paused) { requestAnimationFrame(draw); return; }
    ctx.clearRect(0, 0, W, H);
    tick++;

    /* Move nodes */
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      n.x += n.vx; n.y += n.vy;
      if (n.x < 0 || n.x > W) n.vx *= -1;
      if (n.y < 0 || n.y > H) n.vy *= -1;
      n.pulse += .025;
    }

    /* Edges between close nodes */
    for (var a = 0; a < nodes.length; a++) {
      for (var b = a + 1; b < nodes.length; b++) {
        var dx = nodes[a].x - nodes[b].x;
        var dy = nodes[a].y - nodes[b].y;
        var d  = Math.sqrt(dx*dx + dy*dy);
        var maxD = W < 768 ? 100 : 150;
        if (d < maxD) {
          var alpha = (1 - d / maxD) * .18;
          ctx.save();
          ctx.globalAlpha = alpha;
          ctx.strokeStyle = '#00f5ff';
          ctx.lineWidth   = .6;
          ctx.beginPath();
          ctx.moveTo(nodes[a].x, nodes[a].y);
          ctx.lineTo(nodes[b].x, nodes[b].y);
          ctx.stroke();
          ctx.restore();

          /* Occasionally spawn data stream */
          if (tick % 90 === 0 && Math.random() < .08 && streams.length < 20) {
            streams.push(mkStream(nodes[a], nodes[b]));
          }
        }
      }
    }

    /* Nodes */
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      var glow = (.5 + .5 * Math.sin(n.pulse)) * .6 + .2;
      ctx.save();
      ctx.globalAlpha = glow;
      ctx.shadowColor = n.col;
      ctx.shadowBlur  = 8;
      ctx.fillStyle   = n.col;
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    /* Data streams */
    for (var si = streams.length - 1; si >= 0; si--) {
      var st = streams[si];
      st.t += st.speed;
      if (st.t >= 1) { streams.splice(si, 1); continue; }
      var sx = st.ax + (st.bx - st.ax) * st.t;
      var sy = st.ay + (st.by - st.ay) * st.t;
      ctx.save();
      ctx.globalAlpha = .9;
      ctx.fillStyle = '#00ff88';
      ctx.shadowColor = '#00ff88';
      ctx.shadowBlur  = 10;
      ctx.beginPath();
      ctx.arc(sx, sy, 2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    requestAnimationFrame(draw);
  }

  var rt;
  window.addEventListener('resize', function() {
    clearTimeout(rt);
    rt = setTimeout(function() { dpr = window.devicePixelRatio || 1; resize(); }, 200);
  });
  document.addEventListener('visibilitychange', function() { paused = document.hidden; });
  setTimeout(function() { resize(); draw(); }, 100);
}

/* =============================================================
   HEX RAIN ? legacy hex-canvas (hero section)
   ============================================================= */
function initHexRain() {
  var canvas = document.getElementById('hex-canvas');
  if (!canvas) return;
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) { canvas.style.display='none'; return; }

  canvas.style.cssText = 'position:absolute!important;inset:0!important;width:100%!important;height:100%!important;z-index:3!important;pointer-events:none!important;opacity:.22!important;';
  var ctx = canvas.getContext('2d'), dpr = window.devicePixelRatio||1, cols, drops, paused=false, FS=13;

  function resize() {
    var el = canvas.parentElement||document.documentElement;
    var W2 = el.offsetWidth||window.innerWidth, H2 = el.offsetHeight||window.innerHeight;
    canvas.style.width=W2+'px'; canvas.style.height=H2+'px';
    canvas.width=Math.round(W2*dpr); canvas.height=Math.round(H2*dpr);
    ctx.setTransform(1,0,0,1,0,0); ctx.scale(dpr,dpr);
    cols=Math.floor(W2/(FS*1.1));
    drops=Array.from({length:cols},function(){return Math.random()*-60;});
  }
  resize();

  function draw() {
    if(paused){requestAnimationFrame(draw);return;}
    var W2=canvas.offsetWidth||window.innerWidth, H2=canvas.offsetHeight||window.innerHeight;
    ctx.fillStyle='rgba(2,4,14,.07)'; ctx.fillRect(0,0,W2,H2);
    ctx.font=FS+'px monospace';
    for(var i=0;i<drops.length;i++){
      var ch='0123456789ABCDEF'[Math.floor(Math.random()*16)];
      ctx.globalAlpha=Math.max(.06,Math.min(.7, 1-Math.abs(i/drops.length-.5)*1.4+.2));
      ctx.fillStyle=i%5===0?'#9b30ff':i%3===0?'#00ff88':'#00f5ff';
      ctx.fillText(ch,i*(FS*1.1),drops[i]*FS);
      ctx.globalAlpha=1;
      if(drops[i]*FS>H2&&Math.random()>.97) drops[i]=0;
      drops[i]+=.5+Math.random()*.3;
    }
    requestAnimationFrame(draw);
  }
  var rt2; window.addEventListener('resize',function(){clearTimeout(rt2);rt2=setTimeout(function(){dpr=window.devicePixelRatio||1;resize();},200);});
  document.addEventListener('visibilitychange',function(){paused=document.hidden;});
  setTimeout(function(){resize();draw();},150);
}

/* =============================================================
   AMBIENT PARTICLES ? inner page banners (.ambient-particle-bg)
   ============================================================= */
function initAmbientParticles() {
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  document.querySelectorAll('.ambient-particle-bg').forEach(function(container) {
    var cvs = document.createElement('canvas');
    cvs.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;opacity:.15;z-index:0;';
    container.style.position = container.style.position || 'relative';
    container.insertBefore(cvs, container.firstChild);
    var ctx3 = cvs.getContext('2d'), dpr3 = window.devicePixelRatio||1, pts=[], paused3=false;
    function r3() {
      var W3=container.offsetWidth||800, H3=container.offsetHeight||300;
      cvs.width=W3*dpr3; cvs.height=H3*dpr3; cvs.style.width=W3+'px'; cvs.style.height=H3+'px';
      ctx3.setTransform(1,0,0,1,0,0); ctx3.scale(dpr3,dpr3);
      var cnt=Math.min(70,Math.floor((W3*H3)/9000)); pts=[];
      for(var i=0;i<cnt;i++) pts.push({x:Math.random()*W3,y:Math.random()*H3,vx:(Math.random()-.5)*.35,vy:(Math.random()-.5)*.35,r:Math.random()*1.6+.4,col:Math.random()<.3?'#9b30ff':Math.random()<.5?'#00ff88':'#00f5ff'});
    }
    r3();
    function d3() {
      if(paused3){requestAnimationFrame(d3);return;}
      var W3=cvs.width/dpr3, H3=cvs.height/dpr3;
      ctx3.clearRect(0,0,W3,H3);
      for(var i=0;i<pts.length;i++){
        var p=pts[i]; p.x+=p.vx; p.y+=p.vy;
        if(p.x<0||p.x>W3)p.vx*=-1; if(p.y<0||p.y>H3)p.vy*=-1;
        ctx3.beginPath(); ctx3.arc(p.x,p.y,p.r,0,Math.PI*2); ctx3.fillStyle=p.col; ctx3.fill();
      }
      for(var a=0;a<pts.length;a++) for(var b=a+1;b<pts.length;b++){
        var dx=pts[a].x-pts[b].x, dy=pts[a].y-pts[b].y, d=Math.sqrt(dx*dx+dy*dy);
        if(d<80){ctx3.save();ctx3.globalAlpha=(1-d/80)*.18;ctx3.strokeStyle='#00f5ff';ctx3.lineWidth=.5;ctx3.beginPath();ctx3.moveTo(pts[a].x,pts[a].y);ctx3.lineTo(pts[b].x,pts[b].y);ctx3.stroke();ctx3.restore();}
      }
      requestAnimationFrame(d3);
    }
    document.addEventListener('visibilitychange',function(){paused3=document.hidden;});
    setTimeout(d3,100);
  });
}

/* =============================================================
   HERO VIDEO ? robust autoplay
   ============================================================= */
function initVideoCtrl() {
  var video=document.getElementById('hero-video'), btn=document.getElementById('video-ctrl-btn');
  if(!video) return;
  video.muted=true; video.setAttribute('muted',''); video.setAttribute('playsinline','');
  function tryPlay(){var p=video.play();if(p&&p.catch)p.catch(function(){if(btn){btn.innerHTML='&#9654;';btn.style.opacity='1';}});}
  if(video.readyState>=2)tryPlay(); else video.addEventListener('canplay',tryPlay,{once:true});
  video.addEventListener('error',function(){var h=document.querySelector('.hero');if(h)h.style.background='linear-gradient(135deg,#030818,#0b1535 40%,#120530)';video.style.display='none';});
  document.addEventListener('visibilitychange',function(){if(document.hidden){if(!video.paused)video.pause();}else{if(video.paused)tryPlay();}});
  if(!btn)return;
  function upd(){btn.setAttribute('aria-label',video.paused?'Play':'Pause');btn.innerHTML=video.paused?'&#9654;':'&#9208;';}
  btn.addEventListener('click',function(){if(video.paused)tryPlay();else video.pause();setTimeout(upd,50);});
  video.addEventListener('play',upd); video.addEventListener('pause',upd); upd();
}

/* =============================================================
   MOBILE NAV
   ============================================================= */
function initMobileNav() {
  var hb=document.getElementById('nav-hamburger'),mn=document.getElementById('nav-mobile'),cl=document.getElementById('nav-mobile-close');
  if(!hb||!mn)return;
  function open(){mn.classList.add('open');hb.setAttribute('aria-expanded','true');document.body.style.overflow='hidden';}
  function close(){mn.classList.remove('open');hb.setAttribute('aria-expanded','false');document.body.style.overflow='';}
  hb.addEventListener('click',function(){mn.classList.contains('open')?close():open();});
  if(cl)cl.addEventListener('click',close);
  mn.addEventListener('click',function(e){if(e.target===mn)close();});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')close();});
}

/* =============================================================
   DROPDOWNS
   ============================================================= */
function initDropdowns() {
  document.querySelectorAll('.nav-dropdown').forEach(function(dd){
    var btn=dd.querySelector('.nav-dropdown-btn'),menu=dd.querySelector('.nav-dropdown-menu');
    if(!btn||!menu)return;
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      var open=menu.classList.contains('open');
      document.querySelectorAll('.nav-dropdown-menu.open').forEach(function(m){m.classList.remove('open');});
      if(!open)menu.classList.add('open');
      btn.setAttribute('aria-expanded',!open);
    });
  });
  document.addEventListener('click',function(){document.querySelectorAll('.nav-dropdown-menu.open').forEach(function(m){m.classList.remove('open');});});
}

/* =============================================================
   LIVE STATS
   ============================================================= */
function initStats() {
  var els={height:document.getElementById('stat-height'),hashrate:document.getElementById('stat-hashrate'),supply:document.getElementById('stat-supply'),maxsupply:document.getElementById('stat-maxsupply')};
  if(!els.height&&!els.hashrate)return;
  function fmt(n){return n>=1e6?(n/1e6).toFixed(2)+'M':n>=1e3?(n/1e3).toFixed(1)+'K':String(n);}
  function fmtH(h){return h>=1e9?(h/1e9).toFixed(2)+' GH/s':h>=1e6?(h/1e6).toFixed(2)+' MH/s':h>=1e3?(h/1e3).toFixed(1)+' KH/s':h+' H/s';}
  fetch('/api/stats.json').then(function(r){return r.ok?r.json():null;}).then(function(d){
    if(!d){su();return;}
    if(els.height)    els.height.textContent=fmt(d.height||0);
    if(els.hashrate)  els.hashrate.textContent=fmtH(d.hash_rate||0);
    if(els.supply)    els.supply.textContent=fmt(3000000+(d.height||0)*50);
    if(els.maxsupply) els.maxsupply.textContent='100M';
    var note=document.getElementById('stats-note');if(note)note.textContent='Last updated: live';
  }).catch(su);
  function su(){Object.values(els).forEach(function(e){if(e)e.textContent='--';});}
}

/* =============================================================
   SCROLL REVEAL
   ============================================================= */
function initScrollReveal() {
  if(window.matchMedia('(prefers-reduced-motion:reduce)').matches)return;
  if(!window.IntersectionObserver)return;
  var st=document.createElement('style');
  st.textContent='.sr-h{opacity:0;transform:translateY(22px);transition:opacity .5s ease,transform .5s ease}.sr-v{opacity:1;transform:none}';
  document.head.appendChild(st);
  var io=new IntersectionObserver(function(entries){entries.forEach(function(e){if(e.isIntersecting){e.target.classList.replace('sr-h','sr-v');io.unobserve(e.target);}});},{threshold:.1,rootMargin:'0px 0px -40px 0px'});
  function ap(){document.querySelectorAll('.card,.roadmap-phase,.section-reveal,.stat-item,.phase-card,.rule-card').forEach(function(el,i){if(!el.classList.contains('sr-h')&&!el.classList.contains('sr-v')){el.classList.add('sr-h');el.style.transitionDelay=(i%6)*.07+'s';io.observe(el);}});}
  document.readyState==='loading'?document.addEventListener('DOMContentLoaded',ap):ap();
}

/* =============================================================
   MISC: active nav, smooth scroll, glossary, security cards
   ============================================================= */
function markActiveNav() {
  var path=location.pathname.replace(/\/$/,'')||'/';
  document.querySelectorAll('.nav-link').forEach(function(a){var h=(a.getAttribute('href')||'').replace(/\/$/,'');if(h&&path===h)a.classList.add('active');});
}
function initSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach(function(a){a.addEventListener('click',function(e){var t=document.getElementById(a.getAttribute('href').slice(1));if(t){e.preventDefault();t.scrollIntoView({behavior:'smooth',block:'start'});}});});
}
function initGlossarySearch() {
  var inp=document.getElementById('glossary-search');if(!inp)return;
  var terms=document.querySelectorAll('[data-term]');
  inp.addEventListener('input',function(){var q=inp.value.toLowerCase();terms.forEach(function(el){el.style.display=(!q||(el.dataset.term||'').toLowerCase().includes(q)||el.textContent.toLowerCase().includes(q))?'':'none';});});
}
function initSecurityCards() {
  var c=document.getElementById('sec-cards');if(!c)return;
  var n=document.getElementById('sec-note');
  fetch('/api/security.json',{cache:'no-store'}).then(function(r){return r.ok?r.json():Promise.reject(r.status);}).then(function(d){
    var items=[['PQC Mainnet',d.pqc_status&&d.pqc_status.mainnet_pqc?'Active':'Research Phase',d.pqc_status&&d.pqc_status.mainnet_pqc?'q-safe':'q-warn'],['Status Label',(d.pqc_status&&d.pqc_status.status_label)||'--','q-warn'],['Audit Status',(d.audit_status&&d.audit_status.scope)||'Not yet conducted',''],['Last Updated',d.last_updated||'--','']];
    c.innerHTML=items.map(function(it){return '<div class="card" style="padding:1rem 1.25rem;"><div class="metric-label" style="font-size:.7rem;margin-bottom:.4rem;">'+it[0]+'</div><div style="font-size:.95rem;font-weight:600;color:var(--text-primary);">'+(it[2]?'<span class="'+it[2]+'">'+it[1]+'</span>':it[1])+'</div></div>';}).join('');
    if(n)n.textContent='Live data from /api/security.json';
  }).catch(function(){if(c)c.innerHTML='<div class="card" style="padding:1rem;color:var(--text-muted);font-size:.88rem;">Security telemetry unavailable.</div>';});
}

/* =============================================================
   INIT ALL
   ============================================================= */
(function() {
  function run() {
    initHeroBg();
    initHexRain();
    initAmbientParticles();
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
  document.readyState === 'loading'
    ? document.addEventListener('DOMContentLoaded', run)
    : run();
})();
