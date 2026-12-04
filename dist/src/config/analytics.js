/**
 * Privacy-safe analytics configuration for Kids.tube (kids-tube-apk.pages.dev).
 *
 * - Cloudflare Web Analytics: free, cookieless, zero child tracking.
 *   Leave `cloudflareBeaconToken` as "" to use Cloudflare Pages 1-click Web Analytics
 *   or paste your Cloudflare Web Analytics site token here.
 * - Microsoft Clarity (MASKING ONLY): strict DOM masking (`data-clarity-mask="true"`)
 *   with zero personal data, zero text capture, and anonymous functional event tags only.
 *   Leave `clarityProjectId` as "" until you paste your Clarity project ID.
 * - ZERO Google Analytics, ZERO cookies, ZERO ad pixels.
 */

export const ANALYTICS_CONFIG = Object.freeze({
  siteHost: 'kids-tube-apk.pages.dev',
  cloudflareBeaconToken: '',
  clarityProjectId: 'zn8zfs078r',
  maskingMode: 'strict',
  allowedFunctionalEvents: ['search', 'age_switch', 'parent_lock', 'play'],
});

export const cloudflareBeaconToken = ANALYTICS_CONFIG.cloudflareBeaconToken;
export const clarityProjectId = ANALYTICS_CONFIG.clarityProjectId;
