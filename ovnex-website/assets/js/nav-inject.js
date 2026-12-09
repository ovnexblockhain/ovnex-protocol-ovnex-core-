/**
 * OVNEX — Shared Navbar + Footer injector
 * Include this script in every page and call injectNav() + injectFooter()
 */

(function() {
  const NAV_HTML = `
<a href="#main" class="skip-link" data-i18n="skip_to_main">Skip to main content</a>
<nav class="ovnx-nav" role="navigation" aria-label="Main navigation">
  <div class="nav-inner">
    <a href="/" class="nav-logo" aria-label="OVNEX home">
      <img src="/ovnex_logo.png" alt="OVNEX logo" width="36" height="36" />
      <span>OVNEX</span>
    </a>
    <div class="nav-links" role="menubar">
      <a href="/explorer" class="nav-link" data-i18n="nav_explorer">Explorer</a>
      <a href="/pool"     class="nav-link" data-i18n="nav_pool">Pool</a>
      <a href="/roadmap"  class="nav-link" data-i18n="nav_roadmap">Roadmap</a>
      <div class="nav-dropdown" role="none">
        <button class="nav-dropdown-btn" aria-haspopup="true" aria-expanded="false" data-i18n="nav_learn">
          Learn ▾
        </button>
        <div class="nav-dropdown-menu" role="menu">
          <a href="/cryptography" role="menuitem" data-i18n="nav_cryptography">Cryptography Hub</a>
          <a href="/aes"          role="menuitem">AES-256</a>
          <a href="/keccak"       role="menuitem">Keccak-256</a>
          <a href="/ecc"          role="menuitem">Elliptic Curves</a>
          <a href="/post-quantum" role="menuitem" data-i18n="nav_pqc">Post-Quantum</a>
          <a href="/randomx"      role="menuitem">RandomX PoW</a>
          <a href="/ringct"       role="menuitem">RingCT Privacy</a>
          <a href="/faq"          role="menuitem" data-i18n="nav_faq">FAQ</a>
          <a href="/glossary"     role="menuitem" data-i18n="nav_glossary">Glossary</a>
        </div>
      </div>
      <div class="nav-dropdown" role="none">
        <button class="nav-dropdown-btn" aria-haspopup="true" aria-expanded="false" data-i18n="nav_security">
          Security ▾
        </button>
        <div class="nav-dropdown-menu" role="menu">
          <a href="/security"       role="menuitem" data-i18n="nav_security_hub">Security Hub</a>
          <a href="/quantum"        role="menuitem" data-i18n="nav_quantum">Quantum Roadmap</a>
          <a href="/threat-model"   role="menuitem" data-i18n="nav_threat_model">Threat Model</a>
          <a href="/cold-storage"   role="menuitem" data-i18n="nav_cold_storage">Cold Storage</a>
          <a href="/seed-security"  role="menuitem" data-i18n="nav_seed_security">Seed Security</a>
          <a href="/supply-chain"   role="menuitem" data-i18n="nav_supply_chain">Supply Chain</a>
        </div>
      </div>
      <a href="/quantum" class="nav-link" data-i18n="nav_quantum_short">Quantum</a>
      <a href="/whitepaper" class="nav-link" data-i18n="nav_whitepaper">Whitepaper</a>
      <a href="/presale" class="nav-link" style="color:var(--cyan);font-weight:600;" data-i18n="nav_presale">Presale</a>
    </div>
    <div style="display:flex;align-items:center;gap:.75rem;">
      <!-- Language selector -->
      <div class="lang-selector">
        <button id="lang-selector-btn" class="lang-btn" aria-haspopup="listbox" aria-expanded="false" aria-label="Select language">
          <span id="lang-btn-label">🇬🇧 English</span>
          <span aria-hidden="true" style="font-size:.7rem;opacity:.5">▾</span>
        </button>
        <div id="lang-menu" class="lang-menu" role="listbox" aria-label="Language selection"></div>
      </div>
      <a href="/wallet" class="btn btn-outline btn-sm" data-i18n="nav_wallet">Wallet</a>
      <button id="nav-hamburger" class="nav-hamburger" aria-label="Open menu" aria-expanded="false" aria-controls="nav-mobile">
        <span></span><span></span><span></span>
      </button>
    </div>
  </div>
</nav>
<!-- Mobile nav -->
<div id="nav-mobile" class="nav-mobile" role="dialog" aria-label="Mobile navigation">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1.5rem;">
    <span style="font-family:var(--font-display);color:var(--cyan);font-weight:700;">OVNEX</span>
    <button id="nav-mobile-close" aria-label="Close menu" style="background:none;border:none;color:var(--text-secondary);font-size:1.5rem;cursor:pointer;">✕</button>
  </div>
  <a href="/"            data-i18n="nav_home">Home</a>
  <a href="/explorer"    data-i18n="nav_explorer">Explorer</a>
  <a href="/pool"        data-i18n="nav_pool">Pool</a>
  <a href="/wallet"      data-i18n="nav_wallet">Wallet</a>
  <a href="/cryptography" data-i18n="nav_cryptography">Cryptography Hub</a>
  <a href="/quantum"     data-i18n="nav_quantum">Quantum Roadmap</a>
  <a href="/security"    data-i18n="nav_security_hub">Security Hub</a>
  <a href="/whitepaper"  data-i18n="nav_whitepaper">Whitepaper</a>
  <a href="/roadmap"     data-i18n="nav_roadmap">Roadmap</a>
  <a href="/faq"         data-i18n="nav_faq">FAQ</a>
  <a href="/presale" style="color:var(--cyan);font-weight:600;" data-i18n="nav_presale">Presale</a>
  <a href="/bridge"      data-i18n="nav_bridge">Bridge</a>
</div>`;

  const FOOTER_HTML = `
<footer class="ovnx-footer" role="contentinfo">
  <div class="footer-grid">
    <div class="footer-brand">
      <div class="brand-name">OVNEX</div>
      <div class="brand-tagline" data-i18n="footer_tagline">Privacy-first blockchain. Quantum-aware research.</div>
      <div style="margin-top:1rem;">
        <span class="badge badge-research" style="font-size:.65rem;" data-i18n="footer_status">STATUS: Research Phase — Not yet quantum-proof</span>
      </div>
    </div>
    <div class="footer-col">
      <h5 data-i18n="footer_col_ecosystem">ECOSYSTEM</h5>
      <a href="/explorer"  data-i18n="nav_explorer">Explorer</a>
      <a href="/pool"      data-i18n="nav_pool">Mining Pool</a>
      <a href="/wallet"    data-i18n="nav_wallet">Wallet</a>
      <a href="/bridge"    data-i18n="nav_bridge">Bridge / DEX</a>
      <a href="/presale"   data-i18n="nav_presale">Presale</a>
      <a href="/faucet"    data-i18n="nav_faucet">Faucet</a>
    </div>
    <div class="footer-col">
      <h5 data-i18n="footer_col_learn">LEARN</h5>
      <a href="/cryptography" data-i18n="nav_cryptography">Cryptography Hub</a>
      <a href="/post-quantum"  data-i18n="nav_pqc">Post-Quantum</a>
      <a href="/randomx">RandomX PoW</a>
      <a href="/ringct">RingCT Privacy</a>
      <a href="/faq"       data-i18n="nav_faq">FAQ</a>
      <a href="/glossary"  data-i18n="nav_glossary">Glossary</a>
    </div>
    <div class="footer-col">
      <h5 data-i18n="footer_col_security">SECURITY</h5>
      <a href="/security"      data-i18n="nav_security_hub">Security Hub</a>
      <a href="/quantum"       data-i18n="nav_quantum">Quantum Roadmap</a>
      <a href="/threat-model"  data-i18n="nav_threat_model">Threat Model</a>
      <a href="/seed-security" data-i18n="nav_seed_security">Seed Security</a>
      <a href="/cold-storage"  data-i18n="nav_cold_storage">Cold Storage</a>
      <a href="/supply-chain"  data-i18n="nav_supply_chain">Supply Chain</a>
    </div>
    <div class="footer-col">
      <h5 data-i18n="footer_col_project">PROJECT</h5>
      <a href="/whitepaper"    data-i18n="nav_whitepaper">Whitepaper</a>
      <a href="/roadmap"       data-i18n="nav_roadmap">Roadmap</a>
      <a href="/mission"       data-i18n="nav_mission">Mission</a>
      <a href="/downloads"     data-i18n="nav_downloads">Downloads</a>
      <a href="https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-" target="_blank" rel="noopener">GitHub ↗</a>
      <a href="/privacy"       data-i18n="nav_privacy">Privacy</a>
      <a href="/terms"         data-i18n="nav_terms">Terms</a>
    </div>
  </div>
  <div class="footer-bottom">
    <span>© 2026 OVNEX Protocol. <span data-i18n="footer_rights">All rights reserved.</span></span>
    <span class="footer-disclaimer" data-i18n="footer_disclaimer">Quantum-Ready Roadmap — STATUS: Research Phase — OVNEX mainnet is NOT yet quantum-proof.</span>
  </div>
</footer>`;

  // Cipher hash ticker HTML (injected on inner pages)
  const TICKER_CONTENT = 'Keccak-256 • RandomX • RingCT • ML-DSA (Research) • AES-256-GCM • Ed25519 • CLSAG • Pedersen Commitments • FIPS-204 • SHA-256 • Curve25519 • PQC Research Phase • OVNEX Protocol';
  const TICKER_HTML = `
<div class="cipher-ticker" aria-hidden="true">
  <div class="cipher-ticker-inner">
    ${TICKER_CONTENT} &nbsp;•&nbsp; ${TICKER_CONTENT} &nbsp;•&nbsp; ${TICKER_CONTENT}
  </div>
</div>`;

  // Inject into page if placeholder elements exist
  document.addEventListener('DOMContentLoaded', function() {
    const navSlot = document.getElementById('nav-slot');
    if (navSlot) navSlot.outerHTML = NAV_HTML;

    const footerSlot = document.getElementById('footer-slot');
    if (footerSlot) {
      footerSlot.outerHTML = FOOTER_HTML;
    }

    // Add cipher ticker ONLY to inner pages if explicitly enabled
    // (FAZ 22: disabled by default to keep inner pages clean)
    // Uncomment below to re-enable:
    // if (!document.getElementById('hero-video') && !document.querySelector('.cipher-ticker')) {
    //   document.body.insertAdjacentHTML('beforeend', TICKER_HTML);
    //   document.body.classList.add('has-ticker');
    // }

    // Language selector logic
    const btn = document.getElementById('lang-selector-btn');
    const menu = document.getElementById('lang-menu');
    if (btn && menu) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        const open = menu.classList.contains('open');
        menu.classList.toggle('open', !open);
        btn.setAttribute('aria-expanded', !open);
      });
      document.addEventListener('click', function() {
        menu.classList.remove('open');
        btn.setAttribute('aria-expanded', 'false');
      });
    }
  });

  // Export for direct use
  window.OvnexNav    = NAV_HTML;
  window.OvnexFooter = FOOTER_HTML;
})();
