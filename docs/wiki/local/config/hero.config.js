// hero.config.js — home hero background (dynamic import; missing is silent but looks broken).
// Colors come from CSS variables: --accent is set in local.css (= PRIMARY_COLOR in local/config.md).
// Edit here to give this wiki its own look; BRH26 signs it off.

export function buildHeroBackground() {
  return `
<svg class="hero-cosmos" xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 250 90" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
  <defs>
    <linearGradient id="hero-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%"   stop-color="var(--accent)" stop-opacity="0.9"/>
      <stop offset="60%"  stop-color="var(--bg)"     stop-opacity="0.9"/>
      <stop offset="100%" stop-color="var(--bg)"     stop-opacity="1"/>
    </linearGradient>
  </defs>
  <rect width="250" height="90" fill="url(#hero-sky)"/>
</svg>`.trim();
}

// Static background, no animation: nothing to register for cleanup.
export function startHeroAnimation() {}
