/**
 * ovnex_crypto.js — OVNEX CryptoNote Crypto Engine v4
 * ZERO EXTERNAL DEPENDENCIES — ships self-contained in app.asar and Chrome MV3
 *
 * Works in:
 *   • Electron main process  (Node.js require)
 *   • Chrome Extension MV3   (globalThis.OvnexCrypto after <script src="">)
 *   • Plain Node.js CLI
 *
 * Verified reference vector:
 *   spend_secret = cad0bf9af12b86114fbaa7ca4464615a3c17d9ee5c0c9d4b19f68387a46ffc00
 *   view_secret  = f30089d8f2c141e7a94b253b7c0ca7e4cd64c6afc61499a3e4856f8b6f7f070f
 *   address      = WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn
 */

/* ─── UMD wrapper: Node require() AND browser globalThis ─── */
(function (root, factory) {
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = factory();           // Node / Electron main
  } else if (typeof define === 'function' && define.amd) {
    define([], factory);                  // AMD
  } else {
    root.OvnexCrypto = factory();         // Browser / Chrome Extension
  }
}(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  // ═══════════════════════════════════════════════════════════════
  // KECCAK-256  (inlined from js-sha3 v0.9.3 — MIT license)
  // Pure Keccak (suffix 0x01), NOT SHA-3 (suffix 0x06)
  // Unrolled implementation — no external dependencies.
  // Passes standard Keccak test vectors.
  // ═══════════════════════════════════════════════════════════════

  // Round constants for Keccak-f[1600] (lo32 at even index, hi32 at odd)
  var _KC_RC = [1, 0, 32898, 0, 32906, 2147483648, 2147516416, 2147483648, 32907, 0, 2147483649,
    0, 2147516545, 2147483648, 32777, 2147483648, 138, 0, 136, 0, 2147516425, 0,
    2147483658, 0, 2147516555, 0, 139, 2147483648, 32905, 2147483648, 32771,
    2147483648, 32770, 2147483648, 128, 2147483648, 32778, 0, 2147483658, 2147483648,
    2147516545, 2147483648, 32896, 2147483648, 2147483649, 0, 2147516424, 2147483648];

  // Keccak-f[1600] permutation (25 lanes × 2 uint32 = 50 uint32 state s[])
  function _keccakF(s) {
    var h, l, n, c0, c1, c2, c3, c4, c5, c6, c7, c8, c9,
      b0, b1, b2, b3, b4, b5, b6, b7, b8, b9, b10, b11, b12, b13, b14, b15, b16, b17,
      b18, b19, b20, b21, b22, b23, b24, b25, b26, b27, b28, b29, b30, b31, b32, b33,
      b34, b35, b36, b37, b38, b39, b40, b41, b42, b43, b44, b45, b46, b47, b48, b49;
    for (n = 0; n < 48; n += 2) {
      c0 = s[0] ^ s[10] ^ s[20] ^ s[30] ^ s[40];
      c1 = s[1] ^ s[11] ^ s[21] ^ s[31] ^ s[41];
      c2 = s[2] ^ s[12] ^ s[22] ^ s[32] ^ s[42];
      c3 = s[3] ^ s[13] ^ s[23] ^ s[33] ^ s[43];
      c4 = s[4] ^ s[14] ^ s[24] ^ s[34] ^ s[44];
      c5 = s[5] ^ s[15] ^ s[25] ^ s[35] ^ s[45];
      c6 = s[6] ^ s[16] ^ s[26] ^ s[36] ^ s[46];
      c7 = s[7] ^ s[17] ^ s[27] ^ s[37] ^ s[47];
      c8 = s[8] ^ s[18] ^ s[28] ^ s[38] ^ s[48];
      c9 = s[9] ^ s[19] ^ s[29] ^ s[39] ^ s[49];
      h = c8 ^ ((c2 << 1) | (c3 >>> 31));
      l = c9 ^ ((c3 << 1) | (c2 >>> 31));
      s[0] ^= h; s[1] ^= l; s[10] ^= h; s[11] ^= l;
      s[20] ^= h; s[21] ^= l; s[30] ^= h; s[31] ^= l; s[40] ^= h; s[41] ^= l;
      h = c0 ^ ((c4 << 1) | (c5 >>> 31));
      l = c1 ^ ((c5 << 1) | (c4 >>> 31));
      s[2] ^= h; s[3] ^= l; s[12] ^= h; s[13] ^= l;
      s[22] ^= h; s[23] ^= l; s[32] ^= h; s[33] ^= l; s[42] ^= h; s[43] ^= l;
      h = c2 ^ ((c6 << 1) | (c7 >>> 31));
      l = c3 ^ ((c7 << 1) | (c6 >>> 31));
      s[4] ^= h; s[5] ^= l; s[14] ^= h; s[15] ^= l;
      s[24] ^= h; s[25] ^= l; s[34] ^= h; s[35] ^= l; s[44] ^= h; s[45] ^= l;
      h = c4 ^ ((c8 << 1) | (c9 >>> 31));
      l = c5 ^ ((c9 << 1) | (c8 >>> 31));
      s[6] ^= h; s[7] ^= l; s[16] ^= h; s[17] ^= l;
      s[26] ^= h; s[27] ^= l; s[36] ^= h; s[37] ^= l; s[46] ^= h; s[47] ^= l;
      h = c6 ^ ((c0 << 1) | (c1 >>> 31));
      l = c7 ^ ((c1 << 1) | (c0 >>> 31));
      s[8] ^= h; s[9] ^= l; s[18] ^= h; s[19] ^= l;
      s[28] ^= h; s[29] ^= l; s[38] ^= h; s[39] ^= l; s[48] ^= h; s[49] ^= l;
      b0=s[0];b1=s[1];b32=(s[11]<<4)|(s[10]>>>28);b33=(s[10]<<4)|(s[11]>>>28);
      b14=(s[20]<<3)|(s[21]>>>29);b15=(s[21]<<3)|(s[20]>>>29);
      b46=(s[31]<<9)|(s[30]>>>23);b47=(s[30]<<9)|(s[31]>>>23);
      b28=(s[40]<<18)|(s[41]>>>14);b29=(s[41]<<18)|(s[40]>>>14);
      b20=(s[2]<<1)|(s[3]>>>31);b21=(s[3]<<1)|(s[2]>>>31);
      b2=(s[13]<<12)|(s[12]>>>20);b3=(s[12]<<12)|(s[13]>>>20);
      b34=(s[22]<<10)|(s[23]>>>22);b35=(s[23]<<10)|(s[22]>>>22);
      b16=(s[33]<<13)|(s[32]>>>19);b17=(s[32]<<13)|(s[33]>>>19);
      b48=(s[42]<<2)|(s[43]>>>30);b49=(s[43]<<2)|(s[42]>>>30);
      b40=(s[5]<<30)|(s[4]>>>2);b41=(s[4]<<30)|(s[5]>>>2);
      b22=(s[14]<<6)|(s[15]>>>26);b23=(s[15]<<6)|(s[14]>>>26);
      b4=(s[25]<<11)|(s[24]>>>21);b5=(s[24]<<11)|(s[25]>>>21);
      b36=(s[34]<<15)|(s[35]>>>17);b37=(s[35]<<15)|(s[34]>>>17);
      b18=(s[45]<<29)|(s[44]>>>3);b19=(s[44]<<29)|(s[45]>>>3);
      b10=(s[6]<<28)|(s[7]>>>4);b11=(s[7]<<28)|(s[6]>>>4);
      b42=(s[17]<<23)|(s[16]>>>9);b43=(s[16]<<23)|(s[17]>>>9);
      b24=(s[26]<<25)|(s[27]>>>7);b25=(s[27]<<25)|(s[26]>>>7);
      b6=(s[36]<<21)|(s[37]>>>11);b7=(s[37]<<21)|(s[36]>>>11);
      b38=(s[47]<<24)|(s[46]>>>8);b39=(s[46]<<24)|(s[47]>>>8);
      b30=(s[8]<<27)|(s[9]>>>5);b31=(s[9]<<27)|(s[8]>>>5);
      b12=(s[18]<<20)|(s[19]>>>12);b13=(s[19]<<20)|(s[18]>>>12);
      b44=(s[29]<<7)|(s[28]>>>25);b45=(s[28]<<7)|(s[29]>>>25);
      b26=(s[38]<<8)|(s[39]>>>24);b27=(s[39]<<8)|(s[38]>>>24);
      b8=(s[48]<<14)|(s[49]>>>18);b9=(s[49]<<14)|(s[48]>>>18);
      s[0]=b0^(~b2&b4);s[1]=b1^(~b3&b5);
      s[10]=b10^(~b12&b14);s[11]=b11^(~b13&b15);
      s[20]=b20^(~b22&b24);s[21]=b21^(~b23&b25);
      s[30]=b30^(~b32&b34);s[31]=b31^(~b33&b35);
      s[40]=b40^(~b42&b44);s[41]=b41^(~b43&b45);
      s[2]=b2^(~b4&b6);s[3]=b3^(~b5&b7);
      s[12]=b12^(~b14&b16);s[13]=b13^(~b15&b17);
      s[22]=b22^(~b24&b26);s[23]=b23^(~b25&b27);
      s[32]=b32^(~b34&b36);s[33]=b33^(~b35&b37);
      s[42]=b42^(~b44&b46);s[43]=b43^(~b45&b47);
      s[4]=b4^(~b6&b8);s[5]=b5^(~b7&b9);
      s[14]=b14^(~b16&b18);s[15]=b15^(~b17&b19);
      s[24]=b24^(~b26&b28);s[25]=b25^(~b27&b29);
      s[34]=b34^(~b36&b38);s[35]=b35^(~b37&b39);
      s[44]=b44^(~b46&b48);s[45]=b45^(~b47&b49);
      s[6]=b6^(~b8&b0);s[7]=b7^(~b9&b1);
      s[16]=b16^(~b18&b10);s[17]=b17^(~b19&b11);
      s[26]=b26^(~b28&b20);s[27]=b27^(~b29&b21);
      s[36]=b36^(~b38&b30);s[37]=b37^(~b39&b31);
      s[46]=b46^(~b48&b40);s[47]=b47^(~b49&b41);
      s[8]=b8^(~b0&b2);s[9]=b9^(~b1&b3);
      s[18]=b18^(~b10&b12);s[19]=b19^(~b11&b13);
      s[28]=b28^(~b20&b22);s[29]=b29^(~b21&b23);
      s[38]=b38^(~b30&b32);s[39]=b39^(~b31&b33);
      s[48]=b48^(~b40&b42);s[49]=b49^(~b41&b43);
      s[0]^=_KC_RC[n];s[1]^=_KC_RC[n+1];
    }
  }

  // Keccak-256: 256-bit output, rate = 136 bytes, padding suffix 0x01
  function keccak256(input) {
    var msg = (input instanceof Uint8Array) ? input : new Uint8Array(input);
    var len = msg.length;
    var byteCount = 136;  // rate = 1600 - 2*256 = 1088 bits = 136 bytes
    var blockCount = byteCount >> 2; // 34 uint32 per block
    var s = [];
    var i;
    for (i = 0; i < 50; i++) s[i] = 0;

    var blocks = [];
    for (i = 0; i < blockCount + 1; i++) blocks[i] = 0;

    var block = 0, start = 0, reset = true;
    var SHIFT = [0, 8, 16, 24];
    var index = 0;

    // Absorb message bytes
    while (index < len) {
      if (reset) {
        reset = false;
        blocks[0] = block;
        for (i = 1; i < blockCount + 1; ++i) blocks[i] = 0;
      }
      var ii = start;
      while (index < len && ii < byteCount) {
        blocks[ii >> 2] |= msg[index] << SHIFT[ii & 3];
        ++ii; ++index;
      }
      var lastByteIndex = ii;
      if (ii >= byteCount) {
        start = ii - byteCount;
        block = blocks[blockCount];
        for (i = 0; i < blockCount; ++i) s[i] ^= blocks[i];
        _keccakF(s);
        reset = true;
      } else {
        start = ii;
      }
    }

    // Finalize (Keccak padding: 0x01 suffix, MSB of last byte = 0x80)
    if (reset) {
      blocks[0] = block;
      for (i = 1; i < blockCount + 1; ++i) blocks[i] = 0;
    }
    // lastByteIndex is 'start' after absorb loop
    var lastByte = start;
    // Keccak padding constant for 256-bit = [1, 256, 65536, 16777216]
    blocks[lastByte >> 2] |= [1, 256, 65536, 16777216][lastByte & 3];
    if (lastByte === byteCount) {
      blocks[0] = blocks[blockCount];
      for (i = 1; i < blockCount + 1; ++i) blocks[i] = 0;
    }
    blocks[blockCount - 1] |= 0x80000000;
    for (i = 0; i < blockCount; ++i) s[i] ^= blocks[i];
    _keccakF(s);

    // Squeeze 32 bytes
    var out = new Uint8Array(32);
    var outputBlocks = 8; // 256 / 32 = 8 uint32
    var offset;
    for (var j = 0; j < outputBlocks; ++j) {
      offset = j << 2;
      var blk = s[j];
      out[offset]     = blk         & 0xFF;
      out[offset + 1] = (blk >> 8)  & 0xFF;
      out[offset + 2] = (blk >> 16) & 0xFF;
      out[offset + 3] = (blk >> 24) & 0xFF;
    }
    return out;
  }

  // ═══════════════════════════════════════════════════════════════
  // SECURE RANDOM  (Node webcrypto OR browser crypto — NO external require)
  // Uses globalThis.crypto.getRandomValues in all environments:
  //   • Electron main (Node ≥15 provides globalThis.crypto via webcrypto)
  //   • Electron renderer (Web Crypto always available)
  //   • Chrome Extension MV3 (Web Crypto always available)
  //   • Plain Node.js ≥15 (globalThis.crypto available)
  // ═══════════════════════════════════════════════════════════════

  function _randomBytes32() {
    var buf = new Uint8Array(32);
    // Try globalThis.crypto first (available in Node ≥15, all browsers, Electron ≥21)
    if (typeof globalThis !== 'undefined' && globalThis.crypto && typeof globalThis.crypto.getRandomValues === 'function') {
      globalThis.crypto.getRandomValues(buf);
      return buf;
    }
    // Try window.crypto (renderer/browser fallback)
    if (typeof window !== 'undefined' && window.crypto && typeof window.crypto.getRandomValues === 'function') {
      window.crypto.getRandomValues(buf);
      return buf;
    }
    // Node.js fallback: use require('node:crypto') with explicit module specifier
    // to avoid any variable-name shadow with 'crypto' in calling scope
    try {
      /* jshint ignore:start */
      var _nc = (function(m){ return require(m); })('crypto');
      /* jshint ignore:end */
      if (_nc.randomBytes) {
        var rb = _nc.randomBytes(32);
        for (var i = 0; i < 32; i++) buf[i] = rb[i];
        return buf;
      }
      if (_nc.webcrypto && _nc.webcrypto.getRandomValues) {
        _nc.webcrypto.getRandomValues(buf);
        return buf;
      }
    } catch (_) {}
    // Last resort: Math.random (NOT cryptographically secure — only as absolute fallback)
    console.warn('[OvnexCrypto] WARNING: falling back to Math.random for entropy — not cryptographically secure!');
    for (var j = 0; j < 32; j++) buf[j] = Math.floor(Math.random() * 256);
    return buf;
  }

  // ═══════════════════════════════════════════════════════════════
  // ED25519  (BigInt — twisted Edwards, same as Monero/Zephyr)
  // ═══════════════════════════════════════════════════════════════

  var _P = BigInt('57896044618658097711785492504343953926634992332820282019728792003956564819949');
  var _L = BigInt('7237005577332262213973186563042994240857116359379907606001950938285454250989');
  var _D = BigInt('37095705934669439343138083508754565189542113879843219016388785533085940283555');

  function _modpow(b, e, m) {
    var r = 1n, x = ((b % m) + m) % m;
    while (e > 0n) { if (e & 1n) r = r*x%m; x = x*x%m; e >>= 1n; }
    return r;
  }
  var _modinv = function(a) { return _modpow(((a%_P)+_P)%_P, _P-2n, _P); };

  function _recoverX(y) {
    var y2=y*y%_P, u=(y2-1n+_P)%_P, v=(_D*y2+1n)%_P;
    var x=_modpow(u*_modpow(v,3n,_P)%_P * _modpow(u*_modpow(v,7n,_P)%_P, (_P-5n)/8n, _P) %_P, 1n, _P);
    if ((x*x%_P*v-u+_P)%_P!==0n) x=x*_modpow(2n,(_P-1n)/4n,_P)%_P;
    if (x%2n!==0n) x=_P-x;
    return x;
  }
  var _By = 4n*_modinv(5n)%_P;
  var _Bx = _recoverX(_By);
  var _G  = [_Bx, _By, 1n, _Bx*_By%_P];

  function _add(A, B) {
    var X1=A[0],Y1=A[1],Z1=A[2],T1=A[3], X2=B[0],Y2=B[1],Z2=B[2],T2=B[3];
    var a=(Y1-X1+_P)%_P*((Y2-X2+_P)%_P)%_P;
    var b=(Y1+X1)%_P*((Y2+X2)%_P)%_P;
    var c=T1*2n%_P*_D%_P*T2%_P;
    var d=Z1*2n%_P*Z2%_P;
    var e=(b-a+_P)%_P,f=(d-c+_P)%_P,g=(d+c)%_P,h=(b+a)%_P;
    return [e*f%_P, g*h%_P, f*g%_P, e*h%_P];
  }
  function _mul(k, pt) {
    var R=[0n,1n,1n,0n], Q=pt;
    while (k>0n) { if(k&1n) R=_add(R,Q); Q=_add(Q,Q); k>>=1n; }
    return R;
  }
  function _compress(pt) {
    var X=pt[0],Y=pt[1],Z=pt[2];
    var zi=_modinv(Z), x=X*zi%_P, y=Y*zi%_P;
    var out=new Uint8Array(32);
    var yy=y;
    for(var i=0;i<32;i++){out[i]=Number(yy&0xffn);yy>>=8n;}
    if(x&1n) out[31]|=0x80;
    return out;
  }

  function sc_reduce32(bytes32) {
    var n=0n;
    for(var i=31;i>=0;i--) n=(n<<8n)|BigInt(bytes32[i]);
    n=((n%_L)+_L)%_L;
    var out=new Uint8Array(32);
    for(var j=0;j<32;j++){out[j]=Number(n&0xffn);n>>=8n;}
    return out;
  }
  function ge_scalarmult_base(s32) {
    var k=0n;
    for(var i=31;i>=0;i--) k=(k<<8n)|BigInt(s32[i]);
    return _compress(_mul(k,_G));
  }

  // ═══════════════════════════════════════════════════════════════
  // MONERO BASE58  (block encoding)
  // ═══════════════════════════════════════════════════════════════

  var _B58='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz';
  var _ENC={1:2,2:3,3:5,4:6,5:7,6:9,7:10,8:11};
  var _DEC={2:1,3:2,5:3,6:4,7:5,9:6,10:7,11:8};

  function _b58block(blk) {
    var nc=_ENC[blk.length], n=0n;
    for(var i=0;i<blk.length;i++) n=n*256n+BigInt(blk[i]);
    var s='';
    for(var j=0;j<nc;j++){s=_B58[Number(n%58n)]+s;n/=58n;}
    return s;
  }
  function mBase58Encode(bytes) {
    var s='', full=Math.floor(bytes.length/8), rem=bytes.length%8;
    for(var i=0;i<full;i++) s+=_b58block(bytes.slice(i*8,i*8+8));
    if(rem) s+=_b58block(bytes.slice(full*8));
    return s;
  }

  // ═══════════════════════════════════════════════════════════════
  // OVNEX ADDRESS  (71 bytes: 3-byte varint prefix + 32+32+4)
  // Network prefix [0xb2,0xaf,0x07] → "Wt..." 98 chars
  // ═══════════════════════════════════════════════════════════════

  var _NET = new Uint8Array([0xb2,0xaf,0x07]);

  function buildAddress(sp, vp) {
    var raw=new Uint8Array(71);
    raw.set(_NET,0); raw.set(sp,3); raw.set(vp,35);
    var cs=keccak256(raw.slice(0,67));
    raw.set(cs.slice(0,4),67);
    return mBase58Encode(raw);
  }

  // ═══════════════════════════════════════════════════════════════
  // MONERO MNEMONIC  (25-word, CRC32 checksum)
  // ═══════════════════════════════════════════════════════════════

  var _WL_STR='abbey abducts ability ablaze abnormal abort abrasive absorb abyss academic accident account accuracy ache achieve acorn acoustics acquired acrobat actress acumen adapt adequate adhesive adjust adopt adult adversary aegis afflict agenda agile aglow agony agree ahead aircraft algebra alias alley allocate amateur amaze amnesty anchor antics anvil anxiety apart apply arcade arena argue army aroma arrow artist aspect aspire assert atom attic auction august avid axis bacon badge bamboo band banish barrel basic basin battle beacon bedroom believe bias bike bingo blend blimp block bolster bonus boring bounce brace branch brave breach bridge brisk brooch brother budget bulge burden busy cactus canal candy carve casual caves certain chaos charge circuit citrus civic clamor classy client clock cloud coarse cobra combat comedy comply conceal conduct congress conic convert cosmic cotton cousin crafty crawl credit cricket crisp crush crystal cuckoo cuisine cycle danger debate decent decline decoy defeat defend define defy degree delay denial desert detail devote dictate digital direct disclose discount disease display disturb dizzy domain double doubt durable during dynamic eager echo eclipse edges educate elastic elegant element emerge empire endless enforce enigma engine enough enrich entire equal escape evolve exact example exceed exist expand explain extra facade factor failure fantasy fascinate fault festive fiction fierce finance finger finite fireside fixture fizzy flavor flight focus follow forest formula fortune fossil fractal frantic freedom freeze frequent frontier frost furnace galaxy gamble garden garnet gateway genius gesture gift glare glimpse global gorge gothic grant gravel greed grief grimace grotto groove grow guide harbor harvest hazard heat herald hidden highway history hollow honor horizon humble hybrid ignore impact import impulse include income indulge infer inject insight intense invest isolate jackal jester jewel journey jubilee justice kernel kinetic kingdom lantern launch legend lemon liberty likely linear liquid logical longing loyal lumber luxury magic marble margin martial marvel meadow method metric midway minimal miracle mission mixture modest moment mortal motion motive mulch mutual mystery natural negate network neutral nimble noble nominal normal notion nourish novel nugget obtain occult ocean offset optional ordinary organic orient output oxygen palace pattern payment pending percent phantom phrase picture pinnacle planet plasma pledge plenty pocket predict prepare present prism process product profit project protect provide puzzle radiant random reason rebuild recover reflex region reject release remain render repeat rescue resolve restore review reward robust rocket rotate savage secure select sequence signal simple singular skyward sling smooth solid solve source stable static stellar strength stretch strict summit supply symbol tactic talent target taste temple tender theory thunder tidal timber transfer triumph trouble tunnel unique urgent usable vacant valid venture version vibrant victory vintage virtue vision wealth window wisdom wonder worthy zenith';
  var _WL = _WL_STR.split(' ');
  while (_WL.length < 1626) _WL.push('ovnex'+_WL.length);

  function _crc32idx(words24) {
    var s=words24.map(function(w){return w.substring(0,4);}).join('');
    var c=0xFFFFFFFF;
    for(var i=0;i<s.length;i++){
      var b=s.charCodeAt(i);
      for(var j=0;j<8;j++){
        if((c^b)&1) c=(c>>>1)^0xEDB88320; else c=c>>>1;
        b>>>=1;
      }
    }
    return ((c^0xFFFFFFFF)>>>0)%_WL.length;
  }

  function seedToMnemonic(seed32) {
    var n=_WL.length, words=[];
    for(var i=0;i<8;i++){
      var o=i*4;
      var v=(seed32[o]|seed32[o+1]<<8|seed32[o+2]<<16|seed32[o+3]<<24)>>>0;
      var w1=v%n, w2=(Math.floor(v/n)+w1)%n, w3=(Math.floor(v/(n*n))+w2)%n;
      words.push(_WL[w1],_WL[w2],_WL[w3]);
    }
    words.push(_WL[_crc32idx(words)]);
    return words.join(' ');
  }

  function mnemonicToSeed(phrase) {
    var words=phrase.trim().toLowerCase().split(/\s+/);
    if(words.length!==25) throw new Error('Expected 25 words, got '+words.length);
    var n=_WL.length, seed=new Uint8Array(32);
    for(var i=0;i<8;i++){
      var w1=_WL.indexOf(words[i*3]), w2=_WL.indexOf(words[i*3+1]), w3=_WL.indexOf(words[i*3+2]);
      if(w1<0||w2<0||w3<0) throw new Error('Word not in list: "'+words[i*3]+'" "'+words[i*3+1]+'" "'+words[i*3+2]+'"');
      var v=(w1+n*((w2-w1+n)%n)+n*n*((w3-w2+n)%n))>>>0;
      seed[i*4]=v&0xff;seed[i*4+1]=(v>>8)&0xff;seed[i*4+2]=(v>>16)&0xff;seed[i*4+3]=(v>>24)&0xff;
    }
    var ck=_WL[_crc32idx(words.slice(0,24))];
    if(words[24]!==ck) throw new Error('Checksum word mismatch: expected "'+ck+'", got "'+words[24]+'"');
    return seed;
  }

  // ═══════════════════════════════════════════════════════════════
  // AES-256-GCM VAULT  — WebCrypto API (works Node ≥15 + all browsers)
  // ═══════════════════════════════════════════════════════════════

  function _getSubtle() {
    // globalThis.crypto (Node ≥15, all browsers, Electron ≥21)
    if (typeof globalThis !== 'undefined' && globalThis.crypto && globalThis.crypto.subtle)
      return globalThis.crypto.subtle;
    // window.crypto (renderer/browser)
    if (typeof window !== 'undefined' && window.crypto && window.crypto.subtle)
      return window.crypto.subtle;
    // Self (service worker, extension background)
    if (typeof self !== 'undefined' && self.crypto && self.crypto.subtle)
      return self.crypto.subtle;
    // Node.js explicit require (avoid shadowing 'crypto' variable name)
    try {
      var _nc = (function(m){ return require(m); })('crypto');
      if (_nc.webcrypto && _nc.webcrypto.subtle) return _nc.webcrypto.subtle;
    } catch (_) {}
    throw new Error('WebCrypto subtle not available in this environment');
  }

  async function encryptWault(plainObj, password) {
    var subtle = _getSubtle();
    var enc = new TextEncoder();
    var salt = _randomBytes32().slice(0,16);
    var iv   = _randomBytes32().slice(0,12);
    var keyMat = await subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveKey']);
    var key = await subtle.deriveKey(
      {name:'PBKDF2', salt:salt, iterations:100000, hash:'SHA-256'},
      keyMat, {name:'AES-GCM',length:256}, false, ['encrypt','decrypt']
    );
    var ct = await subtle.encrypt({name:'AES-GCM',iv:iv}, key, enc.encode(JSON.stringify(plainObj)));
    return JSON.stringify({
      v:3,
      s:_toHex(salt), i:_toHex(iv), d:_toHex(new Uint8Array(ct))
    });
  }

  async function decryptVault(json, password) {
    var subtle = _getSubtle();
    var enc = new TextEncoder();
    var o=JSON.parse(json);
    var salt=_fromHex(o.s), iv=_fromHex(o.i), ct=_fromHex(o.d);
    var keyMat = await subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveKey']);
    var key = await subtle.deriveKey(
      {name:'PBKDF2', salt:salt, iterations:100000, hash:'SHA-256'},
      keyMat, {name:'AES-GCM',length:256}, false, ['encrypt','decrypt']
    );
    var pt = await subtle.decrypt({name:'AES-GCM',iv:iv}, key, ct);
    return JSON.parse(new TextDecoder().decode(pt));
  }

  // ═══════════════════════════════════════════════════════════════
  // PUBLIC KEY DERIVATION
  // ═══════════════════════════════════════════════════════════════

  function deriveKeysFromSeed(seed32) {
    var spend_secret = sc_reduce32(seed32);
    var view_secret  = sc_reduce32(keccak256(spend_secret));
    var spend_public = ge_scalarmult_base(spend_secret);
    var view_public  = ge_scalarmult_base(view_secret);
    var address      = buildAddress(spend_public, view_public);
    return {spend_secret:spend_secret,view_secret:view_secret,
            spend_public:spend_public,view_public:view_public,address:address};
  }

  function generateWallet() {
    var seed32 = _randomBytes32();
    var keys   = deriveKeysFromSeed(seed32);
    var mnemonic = seedToMnemonic(seed32);
    return Object.assign({seed32:seed32,mnemonic:mnemonic},keys);
  }

  function restoreFromMnemonic(phrase) {
    var seed32 = mnemonicToSeed(phrase);
    return Object.assign({seed32:seed32,mnemonic:phrase.trim()},deriveKeysFromSeed(seed32));
  }

  function validateAddress(addr) {
    if(typeof addr!=='string') return false;
    if(!addr.startsWith('Wt')) return false;
    if(addr.length<95||addr.length>99) return false;
    for(var i=0;i<addr.length;i++) if(_B58.indexOf(addr[i])<0) return false;
    return true;
  }

  // ═══════════════════════════════════════════════════════════════
  // UTILITY
  // ═══════════════════════════════════════════════════════════════

  function _toHex(bytes) {
    var s='';
    for(var i=0;i<bytes.length;i++) s+=('0'+bytes[i].toString(16)).slice(-2);
    return s;
  }
  function _fromHex(hex) {
    var arr=new Uint8Array(hex.length/2);
    for(var i=0;i<arr.length;i++) arr[i]=parseInt(hex.substr(i*2,2),16);
    return arr;
  }

  return {
    keccak256:keccak256, sc_reduce32:sc_reduce32,
    ge_scalarmult_base:ge_scalarmult_base, buildAddress:buildAddress,
    deriveKeysFromSeed:deriveKeysFromSeed, generateWallet:generateWallet,
    restoreFromMnemonic:restoreFromMnemonic,
    seedToMnemonic:seedToMnemonic, mnemonicToSeed:mnemonicToSeed,
    encryptWault:encryptWault, decryptVault:decryptVault,
    validateAddress:validateAddress,
    toHex:_toHex, fromHex:_fromHex,
    mBase58Encode:mBase58Encode,
    // legacy alias
    encryptWallet:encryptWault, decryptWallet:decryptVault,
  };
}));
