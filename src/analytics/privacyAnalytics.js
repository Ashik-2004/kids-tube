/**
 * Privacy-Safe Analytics for Kids.tube.
 *
 * Guarantees:
 * - Zero Google Analytics, zero cookies, zero child profiling, zero PII/text capture.
 * - Cloudflare Web Analytics (cookieless) when `cloudflareBeaconToken` is configured.
 * - Microsoft Clarity in STRICT MASKING ONLY mode (`data-clarity-mask="true"`)
 *   when `clarityProjectId` is configured, sending only anonymous functional event tags:
 *   `search`, `age_switch`, `parent_lock`, `play`.
 */

import { ANALYTICS_CONFIG } from '../config/analytics.js';

const ALLOWED_EVENTS = new Set(ANALYTICS_CONFIG.allowedFunctionalEvents);
const SAFE_TOKEN_RE = /^[A-Za-z0-9_-]{8,64}$/;
const SAFE_CLARITY_ID_RE = /^[A-Za-z0-9]{6,24}$/;

let initialized = false;
let clarityActive = false;

/**
 * Enforce strict Clarity masking attributes across body and all text/input containers
 * so no child inputs, search queries, titles, or parent modal contents are ever captured.
 * @param {HTMLElement | null} rootEl
 */
export function applyStrictDomMasking(rootEl) {
  if (typeof document === 'undefined') {
    return;
  }

  const root = rootEl || document.body;
  if (root && typeof root.setAttribute === 'function') {
    root.setAttribute('data-clarity-mask', 'true');
  }

  if (document.body) {
    document.body.setAttribute('data-clarity-mask', 'true');
  }

  const selectorList = [
    '#search-input',
    '#search-form',
    '#video-grid',
    '#parent-modal',
    '#player-modal',
    '#onboarding-modal',
    '#child-greeting',
    '#category-bar',
    '#recommended-heading',
    'main',
    'header',
    'footer',
    'input',
    'textarea',
    'select',
  ];

  for (const selector of selectorList) {
    const nodes = document.querySelectorAll(selector);
    for (const node of nodes) {
      node.setAttribute('data-clarity-mask', 'true');
    }
  }
}

function loadCloudflareBeacon(token) {
  if (!token || !SAFE_TOKEN_RE.test(token)) {
    return;
  }
  if (document.querySelector('script[data-kt-cf-analytics="true"]')) {
    return;
  }
  const script = document.createElement('script');
  script.defer = true;
  script.src = 'https://static.cloudflareinsights.com/beacon.min.js';
  script.setAttribute('data-cf-beacon', JSON.stringify({ token }));
  script.setAttribute('data-kt-cf-analytics', 'true');
  document.head.appendChild(script);
}

function loadClarityMaskedOnly(projectId) {
  if (!projectId || !SAFE_CLARITY_ID_RE.test(projectId)) {
    return;
  }
  if (document.querySelector('script[data-kt-clarity="true"]')) {
    return;
  }

  if (typeof window.clarity !== 'function') {
    window.clarity = function clarityQueue() {
      (window.clarity.q = window.clarity.q || []).push(arguments);
    };
  }

  // Enforce strict masking configuration before script executes.
  window.clarity('set', 'masking', 'strict');
  window.clarity('set', 'captureText', 'false');

  const script = document.createElement('script');
  script.async = true;
  script.src = `https://www.clarity.ms/tag/${encodeURIComponent(projectId)}`;
  script.setAttribute('data-kt-clarity', 'true');
  document.head.appendChild(script);
  clarityActive = true;
}

/**
 * Initialize privacy-safe analytics and apply strict DOM masking.
 * Safe to call multiple times across home and SEO pages.
 * @param {HTMLElement | null} [rootEl]
 */
export function initPrivacyAnalytics(rootEl = null) {
  if (typeof document === 'undefined') {
    return;
  }

  applyStrictDomMasking(rootEl);

  if (initialized) {
    return;
  }
  initialized = true;

  const cfToken = String(ANALYTICS_CONFIG.cloudflareBeaconToken || '').trim();
  const clarityId = String(ANALYTICS_CONFIG.clarityProjectId || '').trim();

  if (cfToken) {
    loadCloudflareBeacon(cfToken);
  }
  if (clarityId) {
    loadClarityMaskedOnly(clarityId);
  }
}

/**
 * Emit an anonymous functional event tag (no PII, no search text, no video titles).
 * Allowed tags: 'search', 'age_switch', 'parent_lock', 'play'.
 * @param {'search' | 'age_switch' | 'parent_lock' | 'play'} eventName
 */
export function trackFunctionalEvent(eventName) {
  if (!ALLOWED_EVENTS.has(eventName)) {
    return;
  }
  if (!clarityActive || typeof window === 'undefined' || typeof window.clarity !== 'function') {
    return;
  }
  window.clarity('event', eventName);
}
