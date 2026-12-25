// LocalSettings.js — site-level config (statically imported by js/core.js; missing breaks the whole site).
export const wgSiteName = 'Violin Score Library';

// Plugins are opt-out (RFC-stoic-0006): everything listed in plugins.json loads by default.
// This field is only for local experimental plugins outside that manifest.
export const wgEnabledPlugins = ['abc-score', 'page-lang'];

// Explicitly disabled: the three geo-map plugins need dedicated coordinate data (BRH16).
export const wgDisabledPlugins = ['place-map', 'route-map', 'geomap'];
