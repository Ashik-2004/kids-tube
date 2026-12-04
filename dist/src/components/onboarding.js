/**
 * Friendly local-only first-start onboarding modal for Kids.tube.
 * Zero passwords, zero accounts, zero servers, zero cookies, zero tracking.
 * Stores child's first name and age preference only in localStorage ('kidstube_prefs_v1').
 */

import { MAX_CHILD_NAME_LENGTH, mapExactAgeToMode, sanitizeExactAge } from '../state/store.js';
import { renderChristmasLogo } from './logo.js';
import { trapFocusInModal } from './modalUtils.js';

function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/**
 * Retained as a no-op for backwards compatibility; onboarding styles live in styles/main.css
 * so Content-Security-Policy can enforce `style-src 'self'` with zero `'unsafe-inline'`.
 */
export function ensureOnboardingStyles() {}

/**
 * Create a controller managing the first-start local onboarding modal.
 * @param {object} params
 * @param {HTMLElement | null} params.modalEl
 * @param {object} params.store
 */
export function createOnboardingController({ modalEl, store }) {
  ensureOnboardingStyles();

  let isOpen = false;
  let draftName = '';
  let draftAgeMode = '6-10';
  let draftExactAge = '';
  let draftAllowTedEd = false;
  let previousFocus = null;

  function close() {
    if (!modalEl) return;
    isOpen = false;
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
    ensureOnboardingStyles();
    const state = store.getState();
    previousFocus = typeof document !== 'undefined' ? document.activeElement : null;
    draftName = state.childName || '';
    draftAgeMode = state.ageMode || '6-10';
    draftExactAge = state.childAgeExact !== null && state.childAgeExact !== undefined ? String(state.childAgeExact) : '';
    draftAllowTedEd = Boolean(state.allowTedEd10Plus);
    isOpen = true;
    modalEl.hidden = false;
    modalEl.setAttribute('data-clarity-mask', 'true');
    modalEl.classList.add('is-open');
    render();
    modalEl.querySelector('#ob-child-name')?.focus();
  }

  function handleKeyDown(event) {
    if (!isOpen) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      skipAndClose();
      return;
    }
    trapFocusInModal(modalEl, event);
  }

  function skipAndClose() {
    store.setOnboardingCompleted(true);
    close();
  }

  if (typeof document !== 'undefined') {
    document.addEventListener('keydown', handleKeyDown);
  }

  if (modalEl) {
    modalEl.addEventListener('click', (event) => {
      if (event.target === modalEl || event.target.hasAttribute('data-ob-backdrop')) {
        skipAndClose();
      }
    });
  }

  function getParsedExactAge() {
    return sanitizeExactAge(draftExactAge);
  }

  function render() {
    if (!isOpen || !modalEl) return;

    const parsedExact = getParsedExactAge();
    const effectiveMode = mapExactAgeToMode(parsedExact) || draftAgeMode;
    const isTenPlus = parsedExact !== null && parsedExact >= 10;

    modalEl.innerHTML = `
      <div class="modal-backdrop" data-ob-backdrop></div>
      <div class="modal-dialog onboarding-dialog" role="document" data-clarity-mask="true">
        <div class="ob-topbar">
          <div id="ob-logo" class="ob-logo"></div>
          <button type="button" class="ob-skip-btn" data-ob-skip>Skip</button>
        </div>

        <h2 class="ob-title">Welcome to Kids.tube!</h2>

        <form data-ob-form class="ob-form" data-clarity-mask="true">
          <div class="ob-field" data-clarity-mask="true">
            <label class="ob-label" for="ob-child-name">Child&apos;s first name (optional)</label>
            <input
              id="ob-child-name"
              type="text"
              class="ob-input"
              maxlength="${MAX_CHILD_NAME_LENGTH}"
              value="${escapeHtml(draftName)}"
              placeholder="e.g. Maya"
              autocomplete="off"
              data-clarity-mask="true"
            >
          </div>

          <div class="ob-field" data-clarity-mask="true">
            <span class="ob-label">Choose age</span>
            <div class="ob-age-grid">
              <button
                type="button"
                class="ob-age-card ${effectiveMode === '2-5' ? 'is-selected' : ''}"
                data-ob-age-mode="2-5"
                aria-pressed="${effectiveMode === '2-5' ? 'true' : 'false'}"
              >
                <span class="ob-age-main">Ages 2-5 (Nursery)</span>
              </button>

              <button
                type="button"
                class="ob-age-card ${effectiveMode === '6-10' ? 'is-selected' : ''}"
                data-ob-age-mode="6-10"
                aria-pressed="${effectiveMode === '6-10' ? 'true' : 'false'}"
              >
                <span class="ob-age-main">Ages 6-10 (Older Kids)</span>
              </button>
            </div>

            <div class="ob-exact-row">
              <label for="ob-exact-age" class="ob-exact-label">Exact age (optional, 2–12):</label>
              <input
                id="ob-exact-age"
                type="number"
                inputmode="numeric"
                min="2"
                max="12"
                class="ob-input ob-exact-input"
                value="${escapeHtml(draftExactAge)}"
                placeholder="2–12"
                data-clarity-mask="true"
              >
              <span class="ob-exact-hint" data-ob-exact-hint aria-live="polite">
                ${
                  parsedExact !== null
                    ? `Age ${parsedExact} uses ${effectiveMode === '2-5' ? 'Ages 2-5 (Nursery)' : 'Ages 6-10 (Older Kids)'}`
                    : ''
                }
              </span>
            </div>

            <div class="ob-teded-note" data-ob-teded-box ${isTenPlus ? '' : 'hidden'}>
              <label class="ob-teded-label">
                <span>Allow TED-Ed (age 10+ with parent preview)</span>
                <input
                  type="checkbox"
                  class="ob-teded-checkbox"
                  data-ob-teded-toggle
                  ${draftAllowTedEd ? 'checked' : ''}
                >
              </label>
            </div>
          </div>

          <button type="submit" class="ob-submit-btn">Start Watching Safely</button>
        </form>
      </div>
    `;

    renderChristmasLogo(modalEl.querySelector('#ob-logo'));
    attachListeners();
  }

  function updateAgeUiInPlace() {
    if (!modalEl) return;
    const parsedExact = getParsedExactAge();
    const effectiveMode = mapExactAgeToMode(parsedExact) || draftAgeMode;
    const isTenPlus = parsedExact !== null && parsedExact >= 10;

    modalEl.querySelectorAll('[data-ob-age-mode]').forEach((btn) => {
      const mode = btn.getAttribute('data-ob-age-mode');
      const selected = mode === effectiveMode;
      btn.classList.toggle('is-selected', selected);
      btn.setAttribute('aria-pressed', selected ? 'true' : 'false');
    });

    const hint = modalEl.querySelector('[data-ob-exact-hint]');
    if (hint) {
      const rawTrimmed = String(draftExactAge || '').trim();
      if (rawTrimmed !== '' && parsedExact === null) {
        hint.textContent = 'Enter an age from 2 to 12.';
      } else {
        hint.textContent =
          parsedExact !== null
            ? `Age ${parsedExact} uses ${effectiveMode === '2-5' ? 'Ages 2–5' : 'Ages 6–10'}`
            : '';
      }
    }

    const tedBox = modalEl.querySelector('[data-ob-teded-box]');
    if (tedBox) {
      tedBox.hidden = !isTenPlus;
    }
  }

  function attachListeners() {
    modalEl.querySelector('[data-ob-skip]')?.addEventListener('click', skipAndClose);

    const nameInput = modalEl.querySelector('#ob-child-name');
    nameInput?.setAttribute('data-clarity-mask', 'true');
    nameInput?.addEventListener('input', () => {
      draftName = nameInput.value;
    });

    const exactInput = modalEl.querySelector('#ob-exact-age');
    exactInput?.setAttribute('data-clarity-mask', 'true');
    exactInput?.addEventListener('input', () => {
      draftExactAge = exactInput.value;
      const mapped = mapExactAgeToMode(sanitizeExactAge(draftExactAge));
      if (mapped) {
        draftAgeMode = mapped;
      }
      updateAgeUiInPlace();
    });

    modalEl.querySelectorAll('[data-ob-age-mode]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const pickedMode = btn.getAttribute('data-ob-age-mode');
        if (pickedMode === '2-5' || pickedMode === '6-10') {
          draftAgeMode = pickedMode;
          const mapped = mapExactAgeToMode(getParsedExactAge());
          if (mapped && mapped !== pickedMode) {
            draftExactAge = '';
            if (exactInput) exactInput.value = '';
          }
          updateAgeUiInPlace();
        }
      });
    });

    modalEl.querySelector('[data-ob-teded-toggle]')?.addEventListener('change', (event) => {
      draftAllowTedEd = Boolean(event.target.checked);
    });

    modalEl.querySelector('[data-ob-form]')?.addEventListener('submit', (event) => {
      event.preventDefault();
      const rawExact = exactInput ? exactInput.value.trim() : String(draftExactAge || '').trim();
      const parsedExact = getParsedExactAge();
      if (rawExact !== '' && parsedExact === null) {
        draftExactAge = rawExact;
        updateAgeUiInPlace();
        exactInput?.focus();
        return;
      }
      const effectiveMode = mapExactAgeToMode(parsedExact) || draftAgeMode;
      const payload = {
        childName: nameInput ? nameInput.value : draftName,
        childAgeExact: parsedExact,
        ageMode: effectiveMode,
      };
      if (parsedExact !== null && parsedExact >= 10) {
        payload.allowTedEd10Plus = draftAllowTedEd;
      }
      store.completeOnboarding(payload);
      close();
    });
  }

  return {
    open,
    close,
    isOpen: () => isOpen,
  };
}
