// hero.config.js — home hero background (SVG route DSG1, violin theme).
// Colors come from CSS variables defined by the active theme (Oxford Deep Red).

export function buildHeroBackground() {
  return `
<svg class="hero-cosmos" xmlns="http://www.w3.org/2000/svg"
     viewBox="0 0 250 90" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
  <defs>
    <linearGradient id="violin-hero-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="var(--bg)" />
      <stop offset="55%" stop-color="var(--bg-box)" />
      <stop offset="100%" stop-color="var(--bg)" />
    </linearGradient>
    <linearGradient id="violin-wood" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="var(--accent)" stop-opacity="0.90" />
      <stop offset="100%" stop-color="var(--accent)" stop-opacity="0.55" />
    </linearGradient>
  </defs>

  <rect width="250" height="90" fill="url(#violin-hero-bg)"/>

  <!-- five staff lines sweeping gently, kept within the central 60% of the frame -->
  <g stroke="var(--border)" stroke-width="0.45" fill="none" opacity="0.9">
    <path d="M35 55 C 85 48, 165 62, 215 54"/>
    <path d="M35 59 C 85 52, 165 66, 215 58"/>
    <path d="M35 63 C 85 56, 165 70, 215 62"/>
    <path d="M35 67 C 85 60, 165 74, 215 66"/>
    <path d="M35 71 C 85 64, 165 78, 215 70"/>
  </g>

  <!-- bow crossing the staff -->
  <g opacity="0.85">
    <path d="M48 76 C 98 60, 158 45, 208 27" stroke="var(--fg-muted)" stroke-width="1.1" stroke-linecap="round" fill="none"/>
    <path d="M52 74 C 102 57, 160 42, 206 25" stroke="var(--border)" stroke-width="0.35" fill="none"/>
    <path d="M47 76.5 L51 78.5" stroke="var(--fg-muted)" stroke-width="1.4" stroke-linecap="round"/>
  </g>

  <!-- abstract violin body (upper and lower bouts, f-holes, fingerboard) -->
  <g transform="translate(176 46) rotate(-24)">
    <path d="M0 -32 C 14 -32, 20 -20, 13 -11 C 9 -6, 9 -3, 13 0 C 21 5, 25 18, 14 27
             C 5 34, -5 34, -14 27 C -25 18, -21 5, -13 0 C -9 -3, -9 -6, -13 -11
             C -20 -20, -14 -32, 0 -32 Z"
          fill="url(#violin-wood)" stroke="var(--accent)" stroke-width="0.7"/>
    <rect x="-3.2" y="-48" width="6.4" height="30" rx="1.2" fill="var(--fg-muted)" opacity="0.9"/>
    <circle cx="0" cy="-51" r="4.6" fill="none" stroke="var(--accent)" stroke-width="1.4"/>
    <path d="M-9 -10 C -5 -3, -5 6, -9 13" stroke="var(--bg)" stroke-width="1.1" fill="none" stroke-linecap="round"/>
    <path d="M9 -10 C 5 -3, 5 6, 9 13" stroke="var(--bg)" stroke-width="1.1" fill="none" stroke-linecap="round"/>
    <path d="M-14 24 L-20 34 L14 34 L10 24 Z" fill="var(--fg-muted)" opacity="0.85"/>
  </g>

  <!-- floating notes -->
  <g fill="var(--accent)" opacity="0.72">
    <g transform="translate(96 30) rotate(-8)">
      <ellipse cx="0" cy="0" rx="3.1" ry="2.2"/>
      <rect x="2.7" y="-12" width="1.1" height="12"/>
      <path d="M2.7 -12 C 7 -10, 9 -7, 8 -3" stroke="var(--accent)" stroke-width="1.1" fill="none"/>
    </g>
    <g transform="translate(128 38) rotate(6)">
      <ellipse cx="0" cy="0" rx="2.7" ry="1.9"/>
      <rect x="2.3" y="-10" width="1" height="10"/>
      <path d="M2.3 -10 C 6 -8.5, 8 -6, 7 -3" stroke="var(--accent)" stroke-width="1" fill="none"/>
    </g>
    <g transform="translate(66 42) rotate(-4)" opacity="0.6">
      <ellipse cx="0" cy="0" rx="2.4" ry="1.7"/>
      <rect x="2" y="-9" width="0.9" height="9"/>
    </g>
  </g>
</svg>`.trim();
}

// Static background, no animation: nothing to register for cleanup.
export function startHeroAnimation() {}
