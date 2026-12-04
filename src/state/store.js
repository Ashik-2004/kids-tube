/**
 * Pure local preference store for Kids.tube.
 * Uses only localStorage under key 'kidstube_prefs_v1'.
 * Zero network calls, zero third-party storage, zero telemetry.
 */

export const STORAGE_KEY = 'kidstube_prefs_v1';

const VALID_AGE_MODES = new Set(['2-5', '6-10']);

export const MAX_CHILD_NAME_LENGTH = 24;

const DEFAULT_STATE = Object.freeze({
  ageMode: '6-10',
  allowTedEd10Plus: false,
  disabledChannelIds: [],
  parentPinHash: null,
  activeCategory: 'All',
  searchQuery: '',
  childName: '',
  childAgeExact: null,
  onboardingCompleted: false,
});

const PIN_HASH_SALT = 'kidstube-local-parent-pin-v1:';

function syncFallbackDigest(input) {
  let h1 = 0x811c9dc5;
  let h2 = 0x9e3779b9;
  for (let i = 0; i < input.length; i += 1) {
    const code = input.charCodeAt(i);
    h1 = Math.imul(h1 ^ code, 0x01000193) >>> 0;
    h2 = Math.imul(h2 ^ (code + i), 0x85ebca6b) >>> 0;
  }
  return `fnv1:${h1.toString(16).padStart(8, '0')}${h2.toString(16).padStart(8, '0')}`;
}

export async function hashParentPin(pin) {
  const salted = `${PIN_HASH_SALT}${pin}`;
  if (typeof crypto !== 'undefined' && crypto.subtle && typeof TextEncoder !== 'undefined') {
    const bytes = new TextEncoder().encode(salted);
    const digest = await crypto.subtle.digest('SHA-256', bytes);
    const hex = Array.from(new Uint8Array(digest))
      .map((b) => b.toString(16).padStart(2, '0'))
      .join('');
    return `sha256:${hex}`;
  }
  return syncFallbackDigest(salted);
}

export function sanitizeChildName(rawName) {
  if (typeof rawName !== 'string') {
    return '';
  }
  const cleaned = rawName
    .replace(/[<>"'&]/g, '')
    .replace(/[\u0000-\u001F\u007F]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  return cleaned.slice(0, MAX_CHILD_NAME_LENGTH);
}

export function sanitizeExactAge(rawAge) {
  if (rawAge === null || rawAge === undefined || rawAge === '') {
    return null;
  }
  const num = Number(rawAge);
  if (!Number.isFinite(num)) {
    return null;
  }
  const rounded = Math.round(num);
  if (rounded < 2 || rounded > 12) {
    return null;
  }
  return rounded;
}

export function mapExactAgeToMode(exactAge) {
  const valid = sanitizeExactAge(exactAge);
  if (valid === null) {
    return null;
  }
  return valid <= 5 ? '2-5' : '6-10';
}

/**
 * Validate and normalize persisted preferences into a clean state object.
 * @param {unknown} raw
 * @returns {typeof DEFAULT_STATE & { disabledChannelIds: string[] }}
 */
function sanitizeState(raw) {
  const input = raw && typeof raw === 'object' ? raw : {};

  const childAgeExact = sanitizeExactAge(input.childAgeExact);
  const mappedMode = mapExactAgeToMode(childAgeExact);
  const ageMode = VALID_AGE_MODES.has(input.ageMode)
    ? input.ageMode
    : mappedMode || DEFAULT_STATE.ageMode;
  const allowTedEd10Plus = ageMode === '2-5' ? false : Boolean(input.allowTedEd10Plus);
  const disabledChannelIds = Array.isArray(input.disabledChannelIds)
    ? Array.from(
        new Set(
          input.disabledChannelIds.filter((id) => typeof id === 'string' && id.trim().length > 0)
        )
      )
    : [];

  const parentPinHash =
    typeof input.parentPinHash === 'string' && /^(sha256:[0-9a-f]{64}|fnv1:[0-9a-f]{16})$/.test(input.parentPinHash)
      ? input.parentPinHash
      : typeof input.parentPin === 'string' && /^\d{4}$/.test(input.parentPin)
        ? syncFallbackDigest(`${PIN_HASH_SALT}${input.parentPin}`)
        : null;

  const activeCategory =
    typeof input.activeCategory === 'string' && input.activeCategory.trim().length > 0
      ? input.activeCategory.trim()
      : 'All';

  const searchQuery =
    ageMode === '2-5'
      ? ''
      : typeof input.searchQuery === 'string'
        ? input.searchQuery
        : '';

  const childName = sanitizeChildName(input.childName);
  const onboardingCompleted = Boolean(input.onboardingCompleted);

  return {
    ageMode,
    allowTedEd10Plus,
    disabledChannelIds,
    parentPinHash,
    hasParentPin: Boolean(parentPinHash),
    activeCategory,
    searchQuery,
    childName,
    childAgeExact,
    onboardingCompleted,
  };
}

function loadPersistedState() {
  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return sanitizeState(DEFAULT_STATE);
    }
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return sanitizeState(DEFAULT_STATE);
    }
    return sanitizeState(JSON.parse(raw));
  } catch {
    return sanitizeState(DEFAULT_STATE);
  }
}

function persistState(state) {
  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return;
    }
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  } catch {
    // Ignore storage quota or private-mode errors gracefully.
  }
}

function cloneState(state) {
  return {
    ...state,
    disabledChannelIds: [...state.disabledChannelIds],
  };
}

class KidsTubeStore {
  constructor() {
    this._state = loadPersistedState();
    this._listeners = new Set();
  }

  getState() {
    return cloneState(this._state);
  }

  /**
   * Subscribe to store updates.
   * @param {(state: ReturnType<KidsTubeStore['getState']>) => void} listener
   * @returns {() => void} Unsubscribe callback
   */
  subscribe(listener) {
    if (typeof listener !== 'function') {
      return () => {};
    }
    this._listeners.add(listener);
    return () => {
      this._listeners.delete(listener);
    };
  }

  _update(partial) {
    const nextState = sanitizeState({
      ...this._state,
      ...partial,
    });
    this._state = nextState;
    persistState(this._state);
    const snapshot = cloneState(this._state);
    for (const listener of this._listeners) {
      listener(snapshot);
    }
  }

  setAgeMode(ageMode) {
    if (!VALID_AGE_MODES.has(ageMode)) {
      return;
    }
    const currentExactMapped = mapExactAgeToMode(this._state.childAgeExact);
    const nextExact = currentExactMapped && currentExactMapped !== ageMode ? null : this._state.childAgeExact;
    if (this._state.ageMode === ageMode && nextExact === this._state.childAgeExact) {
      return;
    }
    this._update({
      ageMode,
      childAgeExact: nextExact,
      activeCategory: 'All',
      searchQuery: '',
    });
  }

  completeOnboarding({ childName = '', childAgeExact = null, ageMode = '6-10', allowTedEd10Plus } = {}) {
    const cleanName = sanitizeChildName(childName);
    const cleanExact = sanitizeExactAge(childAgeExact);
    const derivedMode = mapExactAgeToMode(cleanExact);
    const nextAgeMode = derivedMode || (VALID_AGE_MODES.has(ageMode) ? ageMode : this._state.ageMode);
    const modeChanged = nextAgeMode !== this._state.ageMode;

    const patch = {
      childName: cleanName,
      childAgeExact: cleanExact,
      ageMode: nextAgeMode,
      onboardingCompleted: true,
    };

    if (modeChanged || nextAgeMode === '2-5') {
      patch.activeCategory = 'All';
      patch.searchQuery = '';
    }
    if (typeof allowTedEd10Plus === 'boolean') {
      patch.allowTedEd10Plus = nextAgeMode === '2-5' ? false : allowTedEd10Plus;
    }

    this._update(patch);
  }

  setChildProfile({ childName, childAgeExact, ageMode } = {}) {
    const patch = {};
    if (childName !== undefined) {
      patch.childName = sanitizeChildName(childName);
    }
    if (childAgeExact !== undefined) {
      const cleanExact = sanitizeExactAge(childAgeExact);
      patch.childAgeExact = cleanExact;
      const derivedMode = mapExactAgeToMode(cleanExact);
      if (derivedMode) {
        patch.ageMode = derivedMode;
      }
    }
    if (!patch.ageMode && VALID_AGE_MODES.has(ageMode)) {
      patch.ageMode = ageMode;
    }
    if (patch.ageMode && patch.ageMode !== this._state.ageMode) {
      patch.activeCategory = 'All';
      patch.searchQuery = '';
    }
    this._update(patch);
  }

  setOnboardingCompleted(completed) {
    this._update({ onboardingCompleted: Boolean(completed) });
  }

  setAllowTedEd10Plus(allow) {
    this._update({ allowTedEd10Plus: Boolean(allow) });
  }

  setChannelEnabled(channelId, enabled) {
    if (typeof channelId !== 'string' || !channelId.trim()) {
      return;
    }
    const next = new Set(this._state.disabledChannelIds);
    if (enabled) {
      next.delete(channelId);
    } else {
      next.add(channelId);
    }
    this._update({ disabledChannelIds: Array.from(next) });
  }

  toggleChannelEnabled(channelId) {
    const currentlyDisabled = this._state.disabledChannelIds.includes(channelId);
    this.setChannelEnabled(channelId, currentlyDisabled);
  }

  enableAllChannels() {
    this._update({ disabledChannelIds: [] });
  }

  /**
   * Set or clear an optional local 4-digit parent PIN (stored as salted hash only).
   * @param {string | null} pin
   * @returns {Promise<boolean>} True if valid PIN or null was applied
   */
  async setParentPin(pin) {
    if (pin === null || pin === '') {
      this._update({ parentPinHash: null });
      return true;
    }
    if (typeof pin === 'string' && /^\d{4}$/.test(pin)) {
      const hashed = await hashParentPin(pin);
      this._update({ parentPinHash: hashed });
      return true;
    }
    return false;
  }

  /**
   * Verify a candidate 4-digit parent PIN against the stored local hash.
   * @param {string} candidatePin
   * @returns {Promise<boolean>}
   */
  async verifyParentPin(candidatePin) {
    if (typeof candidatePin !== 'string' || !/^\d{4}$/.test(candidatePin)) {
      return false;
    }
    const stored = this._state.parentPinHash;
    if (!stored) {
      return false;
    }
    if (stored.startsWith('fnv1:')) {
      return syncFallbackDigest(`${PIN_HASH_SALT}${candidatePin}`) === stored;
    }
    const hashed = await hashParentPin(candidatePin);
    return hashed === stored;
  }

  setActiveCategory(category) {
    const clean = typeof category === 'string' && category.trim() ? category.trim() : 'All';
    this._update({ activeCategory: clean });
  }

  setSearchQuery(query) {
    if (this._state.ageMode === '2-5') {
      if (this._state.searchQuery !== '') {
        this._update({ searchQuery: '' });
      }
      return;
    }
    this._update({ searchQuery: typeof query === 'string' ? query : '' });
  }

  resetPreferences() {
    this._state = sanitizeState(DEFAULT_STATE);
    persistState(this._state);
    const snapshot = cloneState(this._state);
    for (const listener of this._listeners) {
      listener(snapshot);
    }
  }
}

export const store = new KidsTubeStore();
