/**
 * Parent Lock Gate & Parent Controls Modal for Kids.tube.
 * Requires solving a randomized adult multiplication problem OR entering a local 4-digit PIN.
 */

import { MAX_CHILD_NAME_LENGTH, sanitizeExactAge } from '../state/store.js';
import { trapFocusInModal } from './modalUtils.js';
import {
  BASELINE_BANNED_TERMS,
  BASELINE_BLOCKED_CHANNELS,
  EXPECTED_BONUS_CATALOG_COUNT,
  EXPECTED_BONUS_CHANNEL_COUNT,
  EXPECTED_CORE_CATALOG_COUNT,
  EXPECTED_CORE_CHANNEL_COUNT,
  EXPECTED_NURSERY_CORE_COUNT,
  EXPECTED_OLDER_CORE_COUNT,
  EXPECTED_SAFE_CHANNEL_COUNT,
  EXPECTED_TOTAL_CATALOG_COUNT,
} from '../logic/filter.js';

function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function randomChallenge() {
  const a = 4 + Math.floor(Math.random() * 9); // 4..12
  const b = 4 + Math.floor(Math.random() * 9); // 4..12
  return { a, b, answer: a * b };
}

function formatNumber(n) {
  const num = Number(n);
  if (!Number.isFinite(num)) return String(n);
  return num.toLocaleString('en-US');
}

// Parent modal styles live in styles/main.css so CSP can enforce style-src 'self'.

/**
 * Create a controller managing the Parent Controls modal lifecycle.
 * @param {object} params
 * @param {HTMLElement} params.modalEl
 * @param {object} params.store
 * @param {() => Array<object>} params.getChannels
 * @param {() => object} params.getAllowlistMeta
 * @param {() => { blockedChannels: string[], bannedTerms: string[] }} params.getBlocklistSummary
 */
export function createParentControlsController({
  modalEl,
  store,
  getChannels,
  getAllowlistMeta,
  getBlocklistSummary,
  onRerunOnboarding,
}) {
  let isOpen = false;
  let isUnlocked = false;
  let challenge = randomChallenge();
  let gateError = '';
  let pinStatusMessage = '';
  let profileStatusMessage = '';
  let previousFocus = null;

  function close() {
    if (!modalEl) return;
    isOpen = false;
    isUnlocked = false;
    gateError = '';
    pinStatusMessage = '';
    profileStatusMessage = '';
    modalEl.hidden = true;
    modalEl.classList.remove('is-open');
    modalEl.innerHTML = '';
    if (previousFocus && typeof previousFocus.focus === 'function') {
      previousFocus.focus();
    }
    previousFocus = null;
  }

  function open() {
    if (!modalEl) return;
    previousFocus = typeof document !== 'undefined' ? document.activeElement : null;
    isOpen = true;
    isUnlocked = false;
    challenge = randomChallenge();
    gateError = '';
    pinStatusMessage = '';
    profileStatusMessage = '';
    modalEl.hidden = false;
    modalEl.classList.add('is-open');
    render();
    const firstInput = modalEl.querySelector('input');
    if (firstInput) {
      firstInput.focus();
    }
  }

  function handleKeyDown(event) {
    if (!isOpen) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      close();
      return;
    }
    trapFocusInModal(modalEl, event);
  }

  if (typeof document !== 'undefined') {
    document.addEventListener('keydown', handleKeyDown);
  }

  if (modalEl) {
    modalEl.addEventListener('click', (event) => {
      if (event.target === modalEl || event.target.hasAttribute('data-pm-backdrop')) {
        close();
      }
    });
  }

  function renderLockedGate() {
    const state = store.getState();
    const hasPin = Boolean(state.hasParentPin || state.parentPinHash);

    return `
      <div class="modal-backdrop" data-pm-backdrop></div>
      <div class="modal-dialog parent-modal-dialog" role="document" data-clarity-mask="true">
        <div class="pm-header">
          <h2 class="pm-title">🔒 Parent Lock</h2>
          <button type="button" class="pm-close-btn" data-pm-close>Close</button>
        </div>

        <div class="pm-gate-box">
          <p class="pm-gate-subtitle">
            For grown-ups only: solve the multiplication problem${hasPin ? ' or enter your 4-digit Parent PIN' : ''} to open Parent Controls.
          </p>
          <div class="pm-math-prompt" aria-live="polite">${challenge.a} &times; ${challenge.b} = ?</div>

          <form data-pm-math-form class="pm-gate-row">
            <input
              type="number"
              inputmode="numeric"
              class="pm-input"
              data-pm-math-input
              placeholder="Answer"
              aria-label="Multiplication answer"
              required
            >
            <button type="submit" class="pm-btn-primary">Unlock</button>
            <button type="button" class="pm-btn-secondary" data-pm-new-math>New Problem</button>
          </form>

          ${
            hasPin
              ? `
                <div class="pm-pin-divider">Or unlock with your 4-digit Parent PIN</div>
                <form data-pm-pin-unlock-form class="pm-gate-row">
                  <input
                    type="password"
                    inputmode="numeric"
                    maxlength="4"
                    pattern="\\d{4}"
                    class="pm-input"
                    data-pm-pin-unlock-input
                    placeholder="4-digit PIN"
                    aria-label="4-digit Parent PIN"
                    required
                  >
                  <button type="submit" class="pm-btn-primary">Unlock with PIN</button>
                </form>
              `
              : ''
          }

          ${gateError ? `<p class="pm-error" role="alert">${escapeHtml(gateError)}</p>` : ''}
        </div>
      </div>
    `;
  }

  function renderUnlockedPanel() {
    const state = store.getState();
    const channels = getChannels() || [];
    const meta = getAllowlistMeta() || {};
    const blockSummary = getBlocklistSummary() || {
      blockedChannels: BASELINE_BLOCKED_CHANNELS,
      bannedTerms: BASELINE_BANNED_TERMS,
    };

    const nurseryCoreCount = meta.nurseryCoreVideoCount || EXPECTED_NURSERY_CORE_COUNT;
    const olderCoreCount = meta.olderCoreVideoCount || EXPECTED_OLDER_CORE_COUNT;
    const totalCoreVideos = meta.coreVideoCatalogCount || EXPECTED_CORE_CATALOG_COUNT;
    const bonusVideos = meta.bonusVideoCatalogCount || EXPECTED_BONUS_CATALOG_COUNT;
    const totalCatalogVideos = meta.totalVideoCatalogCount || EXPECTED_TOTAL_CATALOG_COUNT;
    const coreChannelCount = meta.coreChannelCount || EXPECTED_CORE_CHANNEL_COUNT;
    const bonusChannelCount = meta.bonusChannelCount || EXPECTED_BONUS_CHANNEL_COUNT;
    const channelCount = channels.length || EXPECTED_SAFE_CHANNEL_COUNT;
    const disabledSet = new Set(state.disabledChannelIds || []);
    const enabledCount = channels.filter((ch) => !disabledSet.has(ch.id)).length;

    const blockedChannelsDisplay = (
      blockSummary.blockedChannels?.length ? blockSummary.blockedChannels : BASELINE_BLOCKED_CHANNELS
    )
      .slice(0, 8)
      .join(', ');
    const bannedTermsDisplay = (
      blockSummary.bannedTerms?.length ? blockSummary.bannedTerms : BASELINE_BANNED_TERMS
    )
      .slice(0, 9)
      .join(', ');

    const getChannelBadge = (ch) => {
      const lower = String(ch.name || '').toLowerCase();
      if (lower === 'ted-ed' || lower.startsWith('ted-ed')) {
        return 'age 10+ hand-pick with parent preview';
      }
      if (lower === 'mark rober' || lower === 'minuteearth') {
        return 'age 8-10+';
      }
      if (ch.tier === 'bonus') {
        return 'bonus';
      }
      return '';
    };

    const channelsHtml = channels
      .map((ch) => {
        const isEnabled = !disabledSet.has(ch.id);
        const rawCount = ch.videoCount ?? ch.coreVideoCount;
        const countLabel = rawCount ? `${formatNumber(rawCount)} videos` : 'Safe channel';
        const ageBadge = getChannelBadge(ch);
        const subText = ageBadge ? `${countLabel} • ${ageBadge}` : countLabel;
        const tedEdAgeNote =
      state.childAgeExact !== null && state.childAgeExact < 10
        ? ` (Currently paused while exact age is ${escapeHtml(String(state.childAgeExact))}; applies at age 10+ or when exact age is blank.)`
        : '';

    return `
          <label class="pm-channel-item">
            <span class="pm-channel-meta">
              <span class="pm-channel-name">${escapeHtml(ch.name)}</span>
              <span class="pm-channel-count">${escapeHtml(subText)}</span>
            </span>
            <input
              type="checkbox"
              class="pm-switch"
              data-pm-channel-toggle="${escapeHtml(ch.id)}"
              ${isEnabled ? 'checked' : ''}
              aria-label="Allow ${escapeHtml(ch.name)}"
            >
          </label>
        `;
      })
      .join('');

    const hasPin = Boolean(state.hasParentPin || state.parentPinHash);

    const tedEdAgeNote =
      state.childAgeExact !== null && state.childAgeExact < 10
        ? ` (Currently paused while exact age is ${escapeHtml(String(state.childAgeExact))}; applies at age 10+ or when exact age is blank.)`
        : '';

    return `
      <div class="modal-backdrop" data-pm-backdrop></div>
      <div class="modal-dialog parent-modal-dialog" role="document" data-clarity-mask="true">
        <div class="pm-header">
          <h2 class="pm-title">🛡️ Parent Controls</h2>
          <button type="button" class="pm-close-btn" data-pm-close>Done &amp; Lock</button>
        </div>

        <section class="pm-section" aria-label="Child Profile and Age Mode Picker">
          <h3 class="pm-section-title">1. Child Profile &amp; Age Mode</h3>

          <form data-pm-profile-form class="pm-pin-row pm-pin-row--profile" data-clarity-mask="true">
            <input
              type="text"
              class="pm-input pm-input--name"
              data-pm-child-name
              maxlength="${MAX_CHILD_NAME_LENGTH}"
              value="${escapeHtml(state.childName || '')}"
              placeholder="Child first name"
              aria-label="Child first name"
              data-clarity-mask="true"
            >
            <input
              type="number"
              inputmode="numeric"
              min="2"
              max="12"
              class="pm-input pm-input--age"
              data-pm-exact-age
              value="${state.childAgeExact !== null && state.childAgeExact !== undefined ? escapeHtml(String(state.childAgeExact)) : ''}"
              placeholder="Age (2–12)"
              aria-label="Child exact age"
              data-clarity-mask="true"
            >
            <button type="submit" class="pm-btn-primary">Save Profile</button>
            <button type="button" class="pm-btn-secondary" data-pm-rerun-onboarding>Re-run Welcome Screen</button>
          </form>
          ${profileStatusMessage ? `<div class="pm-pin-msg pm-pin-msg--profile">${escapeHtml(profileStatusMessage)}</div>` : ''}
          ${
            state.childAgeExact !== null && state.childAgeExact >= 10
              ? `<p class="pm-age-note">Age ${escapeHtml(String(state.childAgeExact))} selected — you can enable hand-picked TED-Ed (10+) in Section 2 below.</p>`
              : ''
          }

          <div class="pm-age-grid">
            <button
              type="button"
              class="pm-age-card ${state.ageMode === '2-5' ? 'is-selected' : ''}"
              data-pm-age="2-5"
              aria-pressed="${state.ageMode === '2-5' ? 'true' : 'false'}"
            >
              <div class="pm-age-card-head">
                <span>🧸 Age 2–5 (Nursery)</span>
                <span>${state.ageMode === '2-5' ? 'Active' : ''}</span>
              </div>
              <p class="pm-age-card-desc">
                Zero-reading mode: 2 huge picture cards per row, big category icons (Shows, Music, Learning, Explore), search hidden.
              </p>
            </button>

            <button
              type="button"
              class="pm-age-card ${state.ageMode === '6-10' ? 'is-selected' : ''}"
              data-pm-age="6-10"
              aria-pressed="${state.ageMode === '6-10' ? 'true' : 'false'}"
            >
              <div class="pm-age-card-head">
                <span>🚀 Age 6–10 (Older Kids)</span>
                <span>${state.ageMode === '6-10' ? 'Active' : ''}</span>
              </div>
              <p class="pm-age-card-desc">
                Instant safe search, 4 cards per row, Science, Drawing, Stories, History &amp; Music categories.
              </p>
            </button>
          </div>
        </section>

        <section class="pm-section" aria-label="Age 10+ Option">
          <h3 class="pm-section-title">2. Age 10+ Hand-Picked Content</h3>
          <label class="pm-toggle-row">
            <span>
              <span class="pm-toggle-label">Allow TED-Ed (age 10+ hand-pick with parent preview)</span>
              <span class="pm-toggle-hint">
                Off by default. When enabled, hand-picked TED-Ed videos appear in Age 6–10 mode with parent preview (never in Age 2–5 Nursery). Note: Mark Rober &amp; MinuteEarth are labeled age 8-10+ in Age 6–10 mode.${tedEdAgeNote}
              </span>
            </span>
            <input
              type="checkbox"
              class="pm-switch"
              data-pm-teded-toggle
              ${state.allowTedEd10Plus ? 'checked' : ''}
            >
          </label>
        </section>

        <section class="pm-section" aria-label="Safe Channel Controls">
          <div class="pm-section-head">
            <h3 class="pm-section-title pm-section-title--inline">3. Safe Allow-Listed Channels (${enabledCount}/${channelCount} enabled)</h3>
            <button type="button" class="pm-btn-secondary" data-pm-enable-all>Enable All ${channelCount}</button>
          </div>

          <div class="pm-stats-bar">
            <span class="pm-stat-pill">✅ ${formatNumber(totalCoreVideos)} Core Videos (${coreChannelCount} channels: ${formatNumber(nurseryCoreCount)} Age 2–5 + ${formatNumber(olderCoreCount)} Age 6–10)</span>
            <span class="pm-stat-pill">🌟 ${formatNumber(totalCatalogVideos)} Total Across All ${channelCount} Channels (+${formatNumber(bonusVideos)} in ${bonusChannelCount} bonus)</span>
            <span class="pm-stat-pill">⏱️ 3+ Min Only (&lt;180s &amp; Shorts Blocked)</span>
          </div>

          <p class="pm-gate-subtitle pm-gate-subtitle--left">
            Note: After removing Shorts and compilations, exact Shorts-free count is not verified; the curated static allow-list JSON is authoritative.
          </p>

          <div class="pm-blocked-summary">
            <strong>Always Blocked:</strong> ${escapeHtml(blockedChannelsDisplay)}<br>
            <strong>Banned Keywords &amp; Formats:</strong> ${escapeHtml(bannedTermsDisplay)}
          </div>

          <div class="pm-channel-grid">
            ${channelsHtml}
          </div>
        </section>

        <section class="pm-section" aria-label="Optional Local Parent PIN">
          <h3 class="pm-section-title">4. Optional Local 4-Digit Parent PIN</h3>
          <p class="pm-gate-subtitle pm-gate-subtitle--pin">
            ${hasPin ? 'A hashed local 4-digit PIN is currently set on this device.' : 'Set an optional 4-digit PIN (stored as a salted hash only on this browser).'}
          </p>
          <form data-pm-pin-set-form class="pm-pin-row">
            <input
              type="password"
              inputmode="numeric"
              maxlength="4"
              pattern="\\d{4}"
              class="pm-input pm-input--pin"
              data-pm-pin-set-input
              placeholder="4-digit PIN"
              aria-label="New 4-digit Parent PIN"
            >
            <button type="submit" class="pm-btn-primary">Save PIN</button>
            ${
              hasPin
                ? '<button type="button" class="pm-btn-secondary" data-pm-pin-clear>Clear PIN</button>'
                : ''
            }
          </form>
          ${pinStatusMessage ? `<div class="pm-pin-msg">${escapeHtml(pinStatusMessage)}</div>` : ''}
        </section>

        <section class="pm-privacy-panel" aria-label="Privacy Guarantee">
          <strong>🔒 Kids.tube Privacy Guarantee</strong>
          <ul class="pm-privacy-list">
            <li>✔ No Login</li>
            <li>✔ No Cookies</li>
            <li>✔ No Child Tracking (Zero Google Analytics / Zero Ads)</li>
            <li>✔ Cookieless Cloudflare Web Analytics &amp; Masked-Only UX Insights (text &amp; inputs masked)</li>
            <li>✔ Static Allow-List Only (3+ min videos, Shorts &amp; compilations blocked)</li>
            <li>✔ youtube-nocookie.com (autoplay=0, rel=0)</li>
          </ul>
        </section>
      </div>
    `;
  }

  function attachGateListeners() {
    modalEl.querySelector('[data-pm-close]')?.addEventListener('click', close);

    modalEl.querySelector('[data-pm-new-math]')?.addEventListener('click', () => {
      challenge = randomChallenge();
      gateError = '';
      render();
      modalEl.querySelector('[data-pm-math-input]')?.focus();
    });

    modalEl.querySelector('[data-pm-math-form]')?.addEventListener('submit', (event) => {
      event.preventDefault();
      const input = modalEl.querySelector('[data-pm-math-input]');
      const val = Number(String(input?.value || '').trim());
      if (Number.isFinite(val) && val === challenge.answer) {
        isUnlocked = true;
        gateError = '';
        render();
      } else {
        gateError = 'Not quite! Please try again or generate a new problem.';
        challenge = randomChallenge();
        render();
        modalEl.querySelector('[data-pm-math-input]')?.focus();
      }
    });

    modalEl.querySelector('[data-pm-pin-unlock-form]')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      const input = modalEl.querySelector('[data-pm-pin-unlock-input]');
      const entered = String(input?.value || '').trim();
      const ok = await store.verifyParentPin(entered);
      if (ok) {
        isUnlocked = true;
        gateError = '';
        render('[data-pm-close]');
      } else {
        gateError = 'Incorrect PIN. You can also solve the multiplication problem above.';
        render('[data-pm-pin-unlock-input]');
      }
    });
  }

  function attachUnlockedListeners() {
    modalEl.querySelector('[data-pm-close]')?.addEventListener('click', close);

    modalEl.querySelector('[data-pm-profile-form]')?.addEventListener('submit', (event) => {
      event.preventDefault();
      const nameInput = modalEl.querySelector('[data-pm-child-name]');
      const ageInput = modalEl.querySelector('[data-pm-exact-age]');
      const rawAge = String(ageInput?.value || '').trim();
      const parsedAge = rawAge === '' ? null : sanitizeExactAge(rawAge);
      if (rawAge !== '' && parsedAge === null) {
        profileStatusMessage = 'Please enter a valid age between 2 and 12 (or leave blank).';
        render('[data-pm-exact-age]');
        return;
      }
      store.setChildProfile({
        childName: nameInput ? nameInput.value : '',
        childAgeExact: parsedAge,
      });
      profileStatusMessage = 'Child profile saved locally on this device.';
      render('[data-pm-child-name]');
    });

    modalEl.querySelector('[data-pm-rerun-onboarding]')?.addEventListener('click', () => {
      close();
      if (typeof onRerunOnboarding === 'function') {
        onRerunOnboarding();
      }
    });

    modalEl.querySelectorAll('[data-pm-age]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const mode = btn.getAttribute('data-pm-age');
        store.setAgeMode(mode);
        render(`[data-pm-age="${mode}"]`);
      });
    });

    modalEl.querySelector('[data-pm-teded-toggle]')?.addEventListener('change', (event) => {
      store.setAllowTedEd10Plus(Boolean(event.target.checked));
    });

    modalEl.querySelector('[data-pm-enable-all]')?.addEventListener('click', () => {
      store.enableAllChannels();
      render('[data-pm-enable-all]');
    });

    modalEl.querySelectorAll('[data-pm-channel-toggle]').forEach((checkbox) => {
      checkbox.addEventListener('change', (event) => {
        const channelId = checkbox.getAttribute('data-pm-channel-toggle');
        store.setChannelEnabled(channelId, Boolean(event.target.checked));
        const safeId =
          typeof CSS !== 'undefined' && typeof CSS.escape === 'function'
            ? CSS.escape(channelId)
            : String(channelId || '').replace(/[^A-Za-z0-9_-]/g, '');
        render(`[data-pm-channel-toggle="${safeId}"]`);
      });
    });

    modalEl.querySelector('[data-pm-pin-set-form]')?.addEventListener('submit', async (event) => {
      event.preventDefault();
      const input = modalEl.querySelector('[data-pm-pin-set-input]');
      const pinVal = String(input?.value || '').trim();
      const saved = await store.setParentPin(pinVal);
      if (saved) {
        pinStatusMessage = 'Local 4-digit PIN saved securely on this device.';
      } else {
        pinStatusMessage = 'Please enter exactly 4 digits (0–9).';
      }
      render('[data-pm-pin-set-input]');
    });

    modalEl.querySelector('[data-pm-pin-clear]')?.addEventListener('click', async () => {
      await store.setParentPin(null);
      pinStatusMessage = 'Local PIN cleared.';
      render('[data-pm-pin-set-input]');
    });
  }

  function render(focusSelector = null) {
    if (!isOpen || !modalEl) return;
    if (!isUnlocked) {
      modalEl.innerHTML = renderLockedGate();
      attachGateListeners();
    } else {
      modalEl.innerHTML = renderUnlockedPanel();
      attachUnlockedListeners();
    }
    if (focusSelector) {
      modalEl.querySelector(focusSelector)?.focus();
    }
  }

  return {
    open,
    close,
    isOpen: () => isOpen,
  };
}
