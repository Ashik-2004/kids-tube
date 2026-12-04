/**
 * Kids.tube main application controller.
 * Static allow-list only, zero external API calls, zero tracking.
 */

import { renderChristmasLogo } from './components/logo.js';
import { renderCategoryBar, renderVideoGrid } from './components/cards.js';
import { openPlayerModal, closePlayerModal } from './components/playerModal.js';
import { createParentControlsController } from './components/parentControls.js';
import { createOnboardingController, ensureOnboardingStyles } from './components/onboarding.js';
import { initPrivacyAnalytics, trackFunctionalEvent } from './analytics/privacyAnalytics.js';
import { store } from './state/store.js';
import {
  filterVideos,
  getAllowlistedChannels,
  getCategoriesForAgeMode,
  isVideoSafe,
  normalizeBlocklist,
} from './logic/filter.js';

function getElements() {
  return {
    app: document.getElementById('app'),
    brandLogo: document.getElementById('brand-logo'),
    agePillBtn: document.getElementById('age-pill-btn'),
    parentLockBtn: document.getElementById('parent-lock-btn'),
    searchForm: document.getElementById('search-form'),
    searchInput: document.getElementById('search-input'),
    categoryBar: document.getElementById('category-bar'),
    recommendedHeading: document.getElementById('recommended-heading'),
    childGreeting: document.getElementById('child-greeting'),
    videoGrid: document.getElementById('video-grid'),
    playerModal: document.getElementById('player-modal'),
    parentModal: document.getElementById('parent-modal'),
    onboardingModal: document.getElementById('onboarding-modal'),
  };
}

function updateChildGreeting(greetingEl, state) {
  if (!greetingEl) return;
  const name = typeof state.childName === 'string' ? state.childName.trim() : '';
  greetingEl.setAttribute('data-clarity-mask', 'true');
  if (name) {
    greetingEl.textContent = `Hi, ${name}!`;
    greetingEl.hidden = false;
  } else {
    greetingEl.textContent = '';
    greetingEl.hidden = true;
  }
}

function updateHeading(headingEl, state) {
  if (!headingEl) return;
  if (state.ageMode === '2-5') {
    headingEl.textContent = 'Recommended';
    return;
  }
  const q = state.searchQuery.trim();
  if (q) {
    headingEl.textContent = `Results for "${q}"`;
    return;
  }
  if (state.activeCategory && state.activeCategory !== 'All') {
    headingEl.textContent = state.activeCategory;
    return;
  }
  headingEl.textContent = 'Recommended';
}

async function fetchJson(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Failed to load ${path} (${response.status})`);
  }
  return response.json();
}

async function init() {
  const els = getElements();
  ensureOnboardingStyles();
  initPrivacyAnalytics(els.app || document.body);

  if (els.brandLogo) {
    renderChristmasLogo(els.brandLogo);
    els.brandLogo.addEventListener('click', (event) => {
      event.preventDefault();
      closePlayerModal(els.playerModal);
      store.setActiveCategory('All');
      store.setSearchQuery('');
    });
  }

  let allowlistData = null;
  let blocklistData = null;
  let safeChannels = [];
  let allowedChannelIds = new Set();
  let normalizedBlocklist = normalizeBlocklist(null);
  let dataLoaded = false;
  let lastAgeMode = store.getState().ageMode;

  const onboarding = createOnboardingController({
    modalEl: els.onboardingModal,
    store,
  });

  const parentControls = createParentControlsController({
    modalEl: els.parentModal,
    store,
    getChannels: () => safeChannels,
    getAllowlistMeta: () => allowlistData?.meta || {},
    getBlocklistSummary: () => ({
      blockedChannels: normalizedBlocklist.blockedChannels,
      bannedTerms: normalizedBlocklist.bannedTerms,
    }),
    onRerunOnboarding: () => onboarding.open(),
  });

  if (els.parentLockBtn) {
    els.parentLockBtn.addEventListener('click', () => {
      closePlayerModal(els.playerModal);
      trackFunctionalEvent('parent_lock');
      parentControls.open();
    });
  }

  if (els.agePillBtn) {
    els.agePillBtn.addEventListener('click', () => {
      closePlayerModal(els.playerModal);
      trackFunctionalEvent('parent_lock');
      parentControls.open();
    });
  }

  if (els.searchForm) {
    els.searchForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const state = store.getState();
      if (state.ageMode === '2-5') {
        if (els.searchInput) els.searchInput.value = '';
        store.setSearchQuery('');
        return;
      }
      const query = els.searchInput ? els.searchInput.value : '';
      if (query.trim()) {
        trackFunctionalEvent('search');
      }
      store.setSearchQuery(query);
    });
  }

  let searchTrackTimer = null;
  if (els.searchInput) {
    els.searchInput.addEventListener('input', () => {
      const state = store.getState();
      if (state.ageMode === '2-5') {
        els.searchInput.value = '';
        return;
      }
      const val = els.searchInput.value;
      store.setSearchQuery(val);
      if (searchTrackTimer) {
        clearTimeout(searchTrackTimer);
      }
      if (val.trim()) {
        searchTrackTimer = setTimeout(() => {
          trackFunctionalEvent('search');
        }, 900);
      }
    });
  }

  function renderApp(state) {
    if (state.ageMode !== lastAgeMode) {
      lastAgeMode = state.ageMode;
      trackFunctionalEvent('age_switch');
    }

    if (els.app) {
      els.app.setAttribute('data-age-mode', state.ageMode);
    }

    if (els.agePillBtn) {
      els.agePillBtn.textContent = state.ageMode === '2-5' ? 'Ages 2–5' : 'Ages 6–10';
      els.agePillBtn.setAttribute(
        'aria-label',
        state.ageMode === '2-5'
          ? 'Current mode: Ages 2 to 5. Open Parent Controls to switch.'
          : 'Current mode: Ages 6 to 10. Open Parent Controls to switch.'
      );
    }

    if (els.searchInput) {
      if (state.ageMode === '2-5') {
        els.searchInput.value = '';
      } else if (els.searchInput.value !== state.searchQuery) {
        els.searchInput.value = state.searchQuery;
      }
    }

    updateChildGreeting(els.childGreeting, state);
    updateHeading(els.recommendedHeading, state);

    const categories = getCategoriesForAgeMode(state.ageMode);
    renderCategoryBar(els.categoryBar, {
      categories,
      activeCategory: state.activeCategory,
      ageMode: state.ageMode,
      onSelect: (categoryId) => {
        const current = store.getState();
        if (current.ageMode === '2-5' && current.activeCategory === categoryId) {
          store.setActiveCategory('All');
        } else {
          store.setActiveCategory(categoryId);
        }
      },
    });

    if (!dataLoaded) {
      return;
    }

    const videos = filterVideos({
      allowlistData,
      blocklistData,
      prefs: state,
    });

    renderVideoGrid(els.videoGrid, {
      videos,
      ageMode: state.ageMode,
      onPlay: (video) => {
        if (!isVideoSafe(video, allowedChannelIds, normalizedBlocklist)) {
          return;
        }
        trackFunctionalEvent('play');
        openPlayerModal(els.playerModal, video);
      },
    });
  }

  store.subscribe(renderApp);
  renderApp(store.getState());

  if (!store.getState().onboardingCompleted) {
    onboarding.open();
  }

  try {
    const [loadedAllowlist, loadedBlocklist] = await Promise.all([
      fetchJson('./data/allowlist.json'),
      fetchJson('./data/blocklist.json'),
    ]);
    allowlistData = loadedAllowlist;
    blocklistData = loadedBlocklist;
    normalizedBlocklist = normalizeBlocklist(blocklistData);
    safeChannels = getAllowlistedChannels(allowlistData, normalizedBlocklist);
    allowedChannelIds = new Set(safeChannels.map((ch) => ch.id));
    dataLoaded = true;
    renderApp(store.getState());
  } catch (error) {
    if (els.videoGrid) {
      const msg = document.createElement('p');
      msg.className = 'empty-grid-text';
      msg.textContent = 'Unable to load safe video catalog right now.';
      els.videoGrid.innerHTML = '';
      els.videoGrid.appendChild(msg);
    }
    console.error('Kids.tube initialization error:', error);
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init);
} else {
  init();
}
