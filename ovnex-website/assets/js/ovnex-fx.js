/**
 * OVNEX FX Engine v7.0
 * Cinematic intro: 3D particles + cipher-decode + curtain open
 * Ambient particles on inner pages, hex rain on hero
 */

/* ?? Constants ?? */
var HEX_CHARS    = '0123456789ABCDEF';
var CIPHER_CHARS = '0123456789ABCDEFabcdef><|/\\[]{}#@!*^~=+';
var CRYPTO_WORDS = [
  'KECCAK-256','ML-DSA-87','RANDOMX','RINGCT','AES-256-GCM',
  'ED25519','CLSAG','PBKDF2','FIPS-204','SHA-256',
  'CURVE25519','0xA9F3','ML-KEM','PQC','OVNEX'
];

/* ?? Boot: start intro as soon as body exists ?? */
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

/* ============================================================
   CINEMATIC INTRO v3
   Phase 1 (0.0-0.5s) : dark + 3D particle field
   Phase 2 (0.5-1.1s) : cipher words flash, particles converge
   Phase 3 (1.1-1.8s) : "OVNEX" title appears from particles
   Phase 4 (1.8-2.3s) : logo + "ENCRYPTING THE FUTURE" typewrite
   Phase 5 (2.3-2.9s) : curtain split open, site revealed
   Skip button always visible. Plays once per session.
   ============================================================ */
function initCinematicIntro() {
  if (sessionStorage.getItem('ovnx_v7_intro')) return;
  sessionStorage.setItem('ovnx_v7_intro', '1');

  /* Inject styles */
  var st = document.createElement('style');
  st.textContent =
    '#ovnx-cin{position:fixed;inset:0;z-index:999999;overflow:hidden;pointer-events:all;background:#020409;}' +
    '#cin-top,#cin-bot{position:absolute;left:0;right:0;background:#020409;transition:transform .75s cubic-bezier(.77,0,.18,1);will-change:transform;z-index:5;}' +
    '#cin-top{top:0;height:50%;transform-origin:top;}' +
    '#cin-bot{bottom:0;height:50%;transform-origin:bottom;}' +
    '#cin-top.split{transform:translateY(-101%);}' +
    '#cin-bot.split{transform:translateY(101%);}' +
    '#cin-canvas{position:absolute;inset:0;width:100%;height:100%;}' +
    '#cin-cipher{position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:1;}' +
    '.cin-cword{position:absolute;font-family:monospace;font-size:.7rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase;pointer-events:none;transition:opacity .3s;}' +
    '#cin-center{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1.2rem;z-index:3;pointer-events:none;}' +
    '#cin-title{font-family:Orbitron,monospace;font-size:clamp(2.8rem,8vw,6.5rem);font-weight:900;letter-spacing:.15em;' +
      'background:linear-gradient(90deg,#00f5ff 0%,#9b30ff 50%,#00f5ff 100%);background-size:200% auto;' +
      'animation:cinShimmer 3s linear infinite;' +
      '-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;' +
      'opacity:0;transform:scale(.7) translateY(20px);' +
      'transition:opacity .6s cubic-bezier(.34,1.56,.64,1),transform .6s cubic-bezier(.34,1.56,.64,1);' +
      'filter:drop-shadow(0 0 40px rgba(0,245,255,.7));}' +
    '#cin-title.show{opacity:1;transform:scale(1) translateY(0);}' +
    '@keyframes cinShimmer{from{background-position:0% center;}to{background-position:200% center;}}' +
    '#cin-line{width:0;height:1px;background:linear-gradient(90deg,transparent,#00f5ff 20%,#9b30ff 80%,transparent);transition:width .7s .1s ease;margin:0 auto;}' +
    '#cin-line.show{width:min(480px,85vw);}' +
    '#cin-logo{width:64px;height:64px;object-fit:contain;opacity:0;transform:translateY(-18px) scale(.8);transition:opacity .5s .15s,transform .5s .15s cubic-bezier(.34,1.56,.64,1);filter:drop-shadow(0 0 24px rgba(0,245,255,.8));}' +
    '#cin-logo.show{opacity:1;transform:translateY(0) scale(1);}' +
    '#cin-tag{font-family:monospace;font-size:clamp(.55rem,1.6vw,.82rem);letter-spacing:.35em;color:rgba(0,245,255,.85);text-transform:uppercase;opacity:0;min-height:1.2em;}' +
    '#cin-hash{font-family:monospace;font-size:.62rem;letter-spacing:.06em;color:rgba(0,245,255,.22);max-width:580px;text-align:center;padding:0 1rem;opacity:0;transition:opacity .4s .35s;}' +
    '#cin-hash.show{opacity:1;}' +
    '#cin-scan{position:absolute;left:0;right:0;height:2px;background:linear-gradient(90deg,transparent,rgba(0,245,255,.5),transparent);animation:cinScan 2s linear infinite;pointer-events:none;z-index:2;}' +
    '@keyframes cinScan{from{top:-2px;}to{top:100%;}}' +
    '.cin-corner{position:absolute;width:32px;height:32px;opacity:.45;z-index:4;}' +
    '.cin-corner.tl{top:1.4rem;left:1.4rem;border-top:2px solid #00f5ff;border-left:2px solid #00f5ff;}' +
    '.cin-corner.tr{top:1.4rem;right:1.4rem;border-top:2px solid #00f5ff;border-right:2px solid #00f5ff;}' +
    '.cin-corner.bl{bottom:1.4rem;left:1.4rem;border-bottom:2px solid #9b30ff;border-left:2px solid #9b30ff;}' +
    '.cin-corner.br{bottom:1.4rem;right:1.4rem;border-bottom:2px solid #9b30ff;border-right:2px solid #9b30ff;}' +
    '#cin-skip{position:absolute;bottom:1.6rem;right:1.6rem;background:rgba(0,245,255,.06);border:1px solid rgba(0,245,255,.2);color:rgba(0,245,255,.55);font-family:monospace;font-size:.7rem;letter-spacing:.1em;padding:.45rem 1.1rem;border-radius:6px;cursor:pointer;transition:all .2s;z-index:10;pointer-events:all;}' +
    '#cin-skip:hover{background:rgba(0,245,255,.14);color:#00f5ff;border-color:rgba(0,245,255,.55);}' +
    '.ovnx-replay-btn{background:rgba(0,245,255,.06);border:1px solid rgba(0,245,255,.18);color:rgba(0,245,255,.55);font-family:monospace;font-size:.62rem;letter-spacing:.1em;padding:.3rem .8rem;border-radius:5px;cursor:pointer;transition:all .2s;}' +
    '.ovnx-replay-btn:hover{background:rgba(0,245,255,.12);color:#00f5ff;}';
  document.head.appendChild(st);

  /* Build overlay HTML */
  var el = document.createElement('div');
  el.id = 'ovnx-cin';
  el.innerHTML =
    '<div id="cin-top"></div>' +
    '<div id="cin-bot"></div>' +
    '<canvas id="cin-canvas"></canvas>' +
    '<div id="cin-cipher"></div>' +
    '<div id="cin-center">' +
      '<div id="cin-title">OVNEX</div>' +
      '<div id="cin-line"></div>' +
      '<img id="cin-logo" src="/ovnex_logo.png" alt="" width="64" height="64" loading="eager" />' +
      '<div id="cin-tag"></div>' +
      '<div id="cin-hash">Keccak-256 &bull; RandomX &bull; RingCT &bull; ML-DSA &bull; AES-256-GCM</div>' +
    '</div>' +
    '<div class="cin-corner tl"></div>' +
    '<div class="cin-corner tr"></div>' +
    '<div class="cin-corner bl"></div>' +
    '<div class="cin-corner br"></div>' +
    '<div id="cin-scan"></div>' +
    '<button id="cin-skip" aria-label="Skip intro">SKIP &#8250;</button>';
  document.body.insertBefore(el, document.body.firstChild);

  /* 3D Particle system */
  var cvs   = document.getElementById('cin-canvas');
  var ctx2d = cvs.getContext('2d');
  var W, H, particles, running = true;
  var PCOUNT = window.innerWidth < 640 ? 200 : 400;

  function makeParticle(init) {
    var angle  = Math.random() * Math.PI * 2;
    var radius = Math.random() * Math.min(W || 600, H || 400) * 0.46 + 20;
    return {
      x: (W||600)/2 + Math.cos(angle)*radius, y: (H||400)/2 + Math.sin(angle)*radius,
      z: init ? Math.random()*1800+100 : Math.random()*800+400,
      vx:(Math.random()-.5)*.6, vy:(Math.random()-.5)*.6, vz:Math.random()*1.5+.5,
      color: Math.random()<.3 ? '#9b30ff' : Math.random()<.5 ? '#00ff88' : '#00f5ff',
      alpha: Math.random()*.6+.2, size: Math.random()*2.2+.6,
      tx:(W||600)/2+(Math.random()-.5)*180, ty:(H||400)/2+(Math.random()-.5)*60
    };
  }

  function resizeCvs() {
    W = cvs.width  = window.innerWidth;
    H = cvs.height = window.innerHeight;
    if (!particles) {
      particles = [];
      for (var i=0; i<PCOUNT; i++) particles.push(makeParticle(true));
    }
  }
  resizeCvs();

  var fov = 480, convergeFactor = 0, dissolve = false;

  function drawParticles() {
    if (!running) return;
    ctx2d.fillStyle = dissolve ? 'rgba(2,4,9,.18)' : 'rgba(2,4,9,.11)';
    ctx2d.fillRect(0, 0, W, H);

    for (var i=0; i<particles.length; i++) {
      var p = particles[i];
      if (convergeFactor > 0) {
        p.x += (p.tx-p.x)*convergeFactor*.045;
        p.y += (p.ty-p.y)*convergeFactor*.045;
        p.z  = Math.max(50, p.z - p.vz*3.5*convergeFactor);
      } else { p.x+=p.vx; p.y+=p.vy; p.z-=p.vz; }
      if (p.z < 1) p.z = 1800;

      var sc = fov/(fov+p.z);
      var px = (p.x-W/2)*sc+W/2, py = (p.y-H/2)*sc+H/2;
      var sz = p.size*sc*2.5, al = p.alpha*sc;
      if (px<0||px>W||py<0||py>H||sz<.15) continue;

      ctx2d.save();
      ctx2d.globalAlpha = Math.min(al, dissolve ? al*.4 : al);
      ctx2d.shadowColor = p.color; ctx2d.shadowBlur = sz*2.8;
      ctx2d.fillStyle   = p.color;
      ctx2d.beginPath(); ctx2d.arc(px, py, Math.max(.2,sz), 0, Math.PI*2); ctx2d.fill();
      ctx2d.restore();
    }

    /* Connection lines */
    if (!dissolve) {
      for (var a=0; a<particles.length; a+=3) {
        for (var b=a+1; b<particles.length; b+=3) {
          var dx=particles[a].x-particles[b].x, dy=particles[a].y-particles[b].y;
          var d=Math.sqrt(dx*dx+dy*dy);
          if (d<90) {
            ctx2d.save(); ctx2d.globalAlpha=(1-d/90)*.12;
            ctx2d.strokeStyle='#00f5ff'; ctx2d.lineWidth=.4;
            ctx2d.beginPath(); ctx2d.moveTo(particles[a].x,particles[a].y);
            ctx2d.lineTo(particles[b].x,particles[b].y); ctx2d.stroke(); ctx2d.restore();
          }
        }
      }
    }
    requestAnimationFrame(drawParticles);
  }

  /* Cipher word flash */
  var cipherEl = document.getElementById('cin-cipher');
  var cipherOn = true, cipherTimers = [];

  function spawnCipher() {
    if (!cipherOn || convergeFactor > 0.3) return;
    var word = CRYPTO_WORDS[Math.floor(Math.random()*CRYPTO_WORDS.length)];
    var span = document.createElement('div');
    span.className = 'cin-cword';
    var x = Math.random()*(window.innerWidth-160)+20;
    var y = Math.random()*(window.innerHeight-60)+20;
    var col = Math.random()<.4 ? 'rgba(155,48,255,' : Math.random()<.5 ? 'rgba(0,245,255,' : 'rgba(0,255,136,';
    span.style.cssText = 'left:'+x+'px;top:'+y+'px;color:'+col+(Math.random()*.35+.15).toFixed(2)+');opacity:0;';
    span.textContent = word;
    cipherEl.appendChild(span);
    var t1=setTimeout(function(){ span.style.opacity='1';
      var t2=setTimeout(function(){ span.style.opacity='0';
        var t3=setTimeout(function(){ if(span.parentNode) span.parentNode.removeChild(span); },350);
        cipherTimers.push(t3);
      }, Math.random()*400+200); cipherTimers.push(t2);
    }, Math.random()*300); cipherTimers.push(t1);
  }
  var cipherIv = setInterval(function(){ if(!cipherOn){clearInterval(cipherIv);return;} spawnCipher(); spawnCipher(); }, 120);

  /* Typewrite tagline */
  function typeTag(text) {
    var el2 = document.getElementById('cin-tag');
    if (!el2) return;
    var i=0; el2.textContent=''; el2.style.opacity='1';
    var iv=setInterval(function(){ if(i<text.length){el2.textContent+=text[i++];}else{clearInterval(iv);} }, 36);
  }

  /* Close / curtain open */
  function closeIntro() {
    if (!running) return;
    running=false; cipherOn=false; clearInterval(cipherIv); cipherTimers.forEach(clearTimeout); dissolve=true;
    setTimeout(function() {
      var top=document.getElementById('cin-top'), bot=document.getElementById('cin-bot');
      if(top) top.classList.add('split');
      if(bot) bot.classList.add('split');
      setTimeout(function() {
        var ov=document.getElementById('ovnx-cin');
        if(ov){ ov.style.pointerEvents='none'; ov.style.opacity='0'; ov.style.transition='opacity .3s';
          setTimeout(function(){
            if(ov.parentNode) ov.parentNode.removeChild(ov);
            /* Replay button */
            setTimeout(function(){
              var ni=document.querySelector('.nav-inner');
              if(ni && !ni.querySelector('.ovnx-replay-btn')){
                var rb=document.createElement('button'); rb.className='ovnx-replay-btn';
                rb.title='Replay intro'; rb.textContent='INTRO';
                rb.addEventListener('click',function(){ sessionStorage.removeItem('ovnx_v7_intro'); location.reload(); });
                ni.appendChild(rb);
              }
            }, 400);
          }, 350);
        }
      }, 800);
    }, 60);
  }

  /* Sequence */
  drawParticles();
  setTimeout(function(){ convergeFactor=0.15; }, 500);
  setTimeout(function(){
    convergeFactor=1; cipherOn=false; clearInterval(cipherIv);
    setTimeout(function(){ if(cipherEl) cipherEl.innerHTML=''; }, 400);
    var t=document.getElementById('cin-title'), l=document.getElementById('cin-line');
    if(t) t.classList.add('show');
    if(l) l.classList.add('show');
  }, 1100);
  setTimeout(function(){
    var logo=document.getElementById('cin-logo'), hash=document.getElementById('cin-hash');
    if(logo) logo.classList.add('show');
    typeTag('ENCRYPTING THE FUTURE');
    setTimeout(function(){ if(hash) hash.classList.add('show'); }, 280);
  }, 1800);
  setTimeout(closeIntro, 2800);

  /* Skip */
  var skipBtn=document.getElementById('cin-skip');
  if(skipBtn) skipBtn.addEventListener('click', function(){ running=false; closeIntro(); });
  setTimeout(function(){ if(running) closeIntro(); }, 5000);
}

/* ============================================================
   HEX RAIN - hero section only
   ============================================================ */
function initHexRain() {
  var canvas = document.getElementById('hex-canvas');
  if (!canvas) return;
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) { canvas.style.display='none'; return; }
  canvas.style.cssText='position:absolute!important;top:0!important;left:0!important;width:100%!important;height:100%!important;z-index:3!important;pointer-events:none!important;opacity:.28!important;';
  var ctx=canvas.getContext('2d'), dpr=window.devicePixelRatio||1, cols, drops, paused=false, FS=14;
  function resize(){
    var hero=canvas.parentElement||document.documentElement;
    var W2=hero.offsetWidth||window.innerWidth, H2=hero.offsetHeight||window.innerHeight;
    canvas.style.width=W2+'px'; canvas.style.height=H2+'px';
    canvas.width=Math.round(W2*dpr); canvas.height=Math.round(H2*dpr);
    ctx.setTransform(1,0,0,1,0,0); ctx.scale(dpr,dpr);
    cols=Math.floor(W2/(FS*1.1));
    drops=Array.from({length:cols},function(){return Math.random()*-60;});
  }
  resize();
  function draw(){
    if(paused){requestAnimationFrame(draw);return;}
    var W2=canvas.offsetWidth||window.innerWidth, H2=canvas.offsetHeight||window.innerHeight;
    ctx.fillStyle='rgba(2,4,14,.07)'; ctx.fillRect(0,0,W2,H2);
    ctx.font=FS+'px monospace';
    for(var i=0;i<drops.length;i++){
      var ch=HEX_CHARS[Math.floor(Math.random()*16)];
      var x=i*(FS*1.1), y=drops[i]*FS;
      var ratio=x/W2, alpha=(1-Math.abs(ratio-.5)*1.1+.3);
      alpha=Math.max(.08,Math.min(.8,alpha));
      ctx.globalAlpha=alpha;
      ctx.fillStyle=i%5===0?'#9b30ff':i%3===0?'#00ff88':'#00f5ff';
      ctx.fillText(ch,x,y); ctx.globalAlpha=1;
      if(y>H2&&Math.random()>.97) drops[i]=0;
      drops[i]+=.45+Math.random()*.35;
    }
    requestAnimationFrame(draw);
  }
  var rt; window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){dpr=window.devicePixelRatio||1;resize();},200);});
  document.addEventListener('visibilitychange',function(){paused=document.hidden;});
  setTimeout(function(){resize();draw();},150);
}

/* ============================================================
   AMBIENT PARTICLES - inner page banners (.ambient-particle-bg)
   ============================================================ */
function initAmbientParticles() {
  if (window.matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  var targets = document.querySelectorAll('.ambient-particle-bg');
  if (!targets.length) return;
  targets.forEach(function(container) {
    var cvs2=document.createElement('canvas');
    cvs2.style.cssText='position:absolute;inset:0;width:100%;height:100%;pointer-events:none;opacity:.18;z-index:0;';
    container.style.position=container.style.position||'relative';
    container.insertBefore(cvs2,container.firstChild);
    var ctx3=cvs2.getContext('2d'), dpr3=window.devicePixelRatio||1, pts=[], paused3=false;
    function resize3(){
      var W3=container.offsetWidth||800, H3=container.offsetHeight||300;
      cvs2.width=W3*dpr3; cvs2.height=H3*dpr3;
      cvs2.style.width=W3+'px'; cvs2.style.height=H3+'px';
      ctx3.setTransform(1,0,0,1,0,0); ctx3.scale(dpr3,dpr3);
      var cnt=Math.min(80,Math.floor((W3*H3)/8000)); pts=[];
      for(var i=0;i<cnt;i++) pts.push({x:Math.random()*W3,y:Math.random()*H3,vx:(Math.random()-.5)*.4,vy:(Math.random()-.5)*.4,r:Math.random()*1.8+.4,col:Math.random()<.35?'#9b30ff':Math.random()<.5?'#00ff88':'#00f5ff'});
    }
    resize3();
    function draw3(){
      if(paused3){requestAnimationFrame(draw3);return;}
      var W3=cvs2.width/dpr3, H3=cvs2.height/dpr3;
      ctx3.clearRect(0,0,W3,H3);
      for(var i=0;i<pts.length;i++){
        var p=pts[i]; p.x+=p.vx; p.y+=p.vy;
        if(p.x<0||p.x>W3) p.vx*=-1; if(p.y<0||p.y>H3) p.vy*=-1;
        ctx3.beginPath(); ctx3.arc(p.x,p.y,p.r,0,Math.PI*2); ctx3.fillStyle=p.col; ctx3.fill();
      }
      for(var a=0;a<pts.length;a++){for(var b=a+1;b<pts.length;b++){
        var dx3=pts[a].x-pts[b].x,dy3=pts[a].y-pts[b].y,d3=Math.sqrt(dx3*dx3+dy3*dy3);
        if(d3<80){ctx3.save();ctx3.globalAlpha=(1-d3/80)*.2;ctx3.strokeStyle='#00f5ff';ctx3.lineWidth=.5;ctx3.beginPath();ctx3.moveTo(pts[a].x,pts[a].y);ctx3.lineTo(pts[b].x,pts[b].y);ctx3.stroke();ctx3.restore();}
      }}
      requestAnimationFrame(draw3);
    }
    document.addEventListener('visibilitychange',function(){paused3=document.hidden;});
    setTimeout(draw3,100);
  });
}

/* ============================================================
   HERO VIDEO - robust autoplay
   ============================================================ */
function initVideoCtrl() {
  var video=document.getElementById('hero-video'), btn=document.getElementById('video-ctrl-btn');
  if(!video) return;
  video.muted=true; video.setAttribute('muted',''); video.setAttribute('playsinline','');
  function tryPlay(){ var p=video.play(); if(p&&p.catch) p.catch(function(){ if(btn){btn.textContent='&#9654;';btn.style.opacity='1';} }); }
  if(video.readyState>=2) tryPlay(); else video.addEventListener('canplay',tryPlay,{once:true});
  video.addEventListener('error',function(){ var h=document.querySelector('.hero'); if(h) h.style.background='linear-gradient(135deg,#030818 0%,#0b1535 40%,#120530 100%)'; video.style.display='none'; });
  document.addEventListener('visibilitychange',function(){ if(document.hidden){if(!video.paused)video.pause();}else{if(video.paused)tryPlay();} });
  if(!btn) return;
  function updateBtn(){ btn.setAttribute('aria-label',video.paused?'Play':'Pause'); btn.textContent=video.paused?'&#9654;':'&#9208;'; }
  btn.addEventListener('click',function(){ if(video.paused)tryPlay(); else video.pause(); setTimeout(updateBtn,50); });
  video.addEventListener('play',updateBtn); video.addEventListener('pause',updateBtn); updateBtn();
}

/* ============================================================
   MOBILE NAV
   ============================================================ */
function initMobileNav() {
  var hb=document.getElementById('nav-hamburger'), mn=document.getElementById('nav-mobile'), cl=document.getElementById('nav-mobile-close');
  if(!hb||!mn) return;
  function open(){mn.classList.add('open');hb.setAttribute('aria-expanded','true');document.body.style.overflow='hidden';}
  function close(){mn.classList.remove('open');hb.setAttribute('aria-expanded','false');document.body.style.overflow='';}
  hb.addEventListener('click',function(){mn.classList.contains('open')?close():open();});
  if(cl) cl.addEventListener('click',close);
  mn.addEventListener('click',function(e){if(e.target===mn)close();});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')close();});
}

/* ============================================================
   DROPDOWNS
   ============================================================ */
function initDropdowns() {
  document.querySelectorAll('.nav-dropdown').forEach(function(dd){
    var btn=dd.querySelector('.nav-dropdown-btn'), menu=dd.querySelector('.nav-dropdown-menu');
    if(!btn||!menu) return;
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      var open=menu.classList.contains('open');
      document.querySelectorAll('.nav-dropdown-menu.open').forEach(function(m){m.classList.remove('open');});
      if(!open) menu.classList.add('open');
      btn.setAttribute('aria-expanded',!open);
    });
  });
  document.addEventListener('click',function(){document.querySelectorAll('.nav-dropdown-menu.open').forEach(function(m){m.classList.remove('open');});});
}

/* ============================================================
   LIVE STATS
   ============================================================ */
function initStats() {
  var els={height:document.getElementById('stat-height'),hashrate:document.getElementById('stat-hashrate'),supply:document.getElementById('stat-supply'),maxsupply:document.getElementById('stat-maxsupply')};
  if(!els.height&&!els.hashrate) return;
  function fmt(n){return n>=1e6?(n/1e6).toFixed(2)+'M':n>=1e3?(n/1e3).toFixed(1)+'K':String(n);}
  function fmtH(h){return h>=1e9?(h/1e9).toFixed(2)+' GH/s':h>=1e6?(h/1e6).toFixed(2)+' MH/s':h>=1e3?(h/1e3).toFixed(1)+' KH/s':h+' H/s';}
  fetch('/api/stats.json').then(function(r){return r.ok?r.json():null;}).then(function(d){
    if(!d){showU();return;}
    if(els.height)    els.height.textContent=fmt(d.height||0);
    if(els.hashrate)  els.hashrate.textContent=fmtH(d.hash_rate||0);
    if(els.supply)    els.supply.textContent=fmt(3000000+(d.height||0)*50);
    if(els.maxsupply) els.maxsupply.textContent='100M';
    var note=document.getElementById('stats-note'); if(note&&d.height) note.textContent='Last updated: live';
  }).catch(showU);
  function showU(){Object.values(els).forEach(function(e){if(e)e.textContent='--';});var note=document.getElementById('stats-note');if(note)note.textContent='Network telemetry unavailable';}
}

/* ============================================================
   SCROLL REVEAL
   ============================================================ */
function initScrollReveal() {
  if(window.matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  if(!window.IntersectionObserver) return;
  var s=document.createElement('style');
  s.textContent='.sr-hidden{opacity:0;transform:translateY(24px);transition:opacity .5s ease,transform .5s ease}.sr-visible{opacity:1;transform:none}';
  document.head.appendChild(s);
  var io=new IntersectionObserver(function(entries){entries.forEach(function(e){if(e.isIntersecting){e.target.classList.add('sr-visible');io.unobserve(e.target);}});},{threshold:.1,rootMargin:'0px 0px -40px 0px'});
  function apply(){document.querySelectorAll('.card,.roadmap-phase,.section-reveal,.stat-item,.phase-card,.rule-card').forEach(function(el,i){if(!el.classList.contains('sr-hidden')){el.classList.add('sr-hidden');el.style.transitionDelay=(i%6)*.07+'s';io.observe(el);}});}
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',apply); else apply();
}

/* ============================================================
   ACTIVE NAV + SMOOTH SCROLL + GLOSSARY
   ============================================================ */
function markActiveNav() {
  var path=location.pathname.replace(/\/$/,'')||'/';
  document.querySelectorAll('.nav-link').forEach(function(a){var href=(a.getAttribute('href')||'').replace(/\/$/,'');if(href&&href!==''&&path===href)a.classList.add('active');});
}
function initSmoothScroll() {
  document.querySelectorAll('a[href^="#"]').forEach(function(a){a.addEventListener('click',function(e){var id=a.getAttribute('href').slice(1),target=document.getElementById(id);if(target){e.preventDefault();target.scrollIntoView({behavior:'smooth',block:'start'});}});});
}
function initGlossarySearch() {
  var input=document.getElementById('glossary-search'); if(!input) return;
  var terms=document.querySelectorAll('[data-term]');
  input.addEventListener('input',function(){var q=input.value.toLowerCase().trim();terms.forEach(function(el){var match=!q||(el.dataset.term||'').toLowerCase().includes(q)||el.textContent.toLowerCase().includes(q);el.style.display=match?'':'none';});});
}

/* ============================================================
   SECURITY CARDS (quantum page)
   ============================================================ */
function initSecurityCards() {
  var container=document.getElementById('sec-cards'); if(!container) return;
  var note=document.getElementById('sec-note');
  fetch('/api/security.json',{cache:'no-store'}).then(function(r){return r.ok?r.json():Promise.reject('HTTP '+r.status);}).then(function(d){
    var items=[
      ['PQC Mainnet',d.pqc_status&&d.pqc_status.mainnet_pqc?'Active':'Research Phase',d.pqc_status&&d.pqc_status.mainnet_pqc?'q-safe':'q-warn'],
      ['Status Label',(d.pqc_status&&d.pqc_status.status_label)||'--','q-warn'],
      ['Audit Status',(d.audit_status&&d.audit_status.scope)||'Not yet conducted',''],
      ['Last Updated',d.last_updated||'--','']
    ];
    container.innerHTML=items.map(function(it){return '<div class="card" style="padding:1rem 1.25rem;"><div class="metric-label" style="font-size:.7rem;margin-bottom:.4rem;">'+it[0]+'</div><div style="font-size:.95rem;font-weight:600;color:var(--text-primary);">'+(it[2]?'<span class="'+it[2]+'">'+it[1]+'</span>':it[1])+'</div></div>';}).join('');
    if(note) note.textContent='Live data from /api/security.json';
  }).catch(function(){if(container) container.innerHTML='<div class="card" style="padding:1rem;color:var(--text-muted);font-size:.88rem;">Security telemetry unavailable.</div>';});
}

/* ============================================================
   INIT ALL
   ============================================================ */
(function initAllFX() {
  function run() {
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
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run);
  else run();
})();
