import { trapFocusInModal } from './modalUtils.js';
import { openReportModal } from './reportModal.js';

const SAFE_YT_ID_RE = /^[A-Za-z0-9_-]{11}$/;

const activeModalState = new WeakMap();

function getOrCreateReportModal() {
  let reportModal = document.getElementById('report-modal');
  if (reportModal) {
    return reportModal;
  }
  reportModal = document.createElement('div');
  reportModal.id = 'report-modal';
  reportModal.className = 'modal report-modal';
  reportModal.setAttribute('role', 'dialog');
  reportModal.setAttribute('aria-modal', 'true');
  reportModal.setAttribute('aria-label', 'Report a video');
  reportModal.setAttribute('data-clarity-mask', 'true');
  reportModal.hidden = true;
  (document.getElementById('app') || document.body).appendChild(reportModal);
  return reportModal;
}

/**
 * Closes the video player modal, stops playback by clearing any iframe,
 * cleans up keyboard listeners, and restores previous focus.
 * @param {HTMLElement|null} modalEl
 */
export function closePlayerModal(modalEl) {
  if (!modalEl) return;

  const state = activeModalState.get(modalEl);
  if (state?.onKeyDown) {
    document.removeEventListener('keydown', state.onKeyDown);
  }

  const iframe = modalEl.querySelector('iframe');
  if (iframe) {
    iframe.src = 'about:blank';
  }

  modalEl.innerHTML = '';
  modalEl.hidden = true;
  modalEl.classList.remove('is-open');

  if (state?.previousFocus && typeof state.previousFocus.focus === 'function') {
    state.previousFocus.focus();
  }
  activeModalState.delete(modalEl);
}

/**
 * Opens the privacy-safe YouTube nocookie player modal for a curated video.
 * Only allows valid 11-character YouTube IDs and embeds strictly with
 * autoplay=0&rel=0&modestbranding=1.
 * @param {HTMLElement|null} modalEl
 * @param {object} video
 */
export function openPlayerModal(modalEl, video) {
  if (!modalEl) return;

  // Clean up any existing modal state before opening
  closePlayerModal(modalEl);

  const previousFocus = document.activeElement;
  const videoId = typeof video?.id === 'string' ? video.id.trim() : '';

  const backdrop = document.createElement('div');
  backdrop.className = 'modal-backdrop';
  backdrop.addEventListener('click', () => closePlayerModal(modalEl));

  const dialog = document.createElement('div');
  dialog.className = 'modal-dialog player-dialog';
  dialog.setAttribute('role', 'document');
  dialog.setAttribute('data-clarity-mask', 'true');
  dialog.addEventListener('click', (event) => event.stopPropagation());

  const topBar = document.createElement('div');
  topBar.className = 'player-top-bar';

  const metaWrap = document.createElement('div');
  metaWrap.className = 'player-meta';

  const titleEl = document.createElement('h2');
  titleEl.className = 'player-title';
  titleEl.textContent = video?.title || 'Safe Video';
  metaWrap.appendChild(titleEl);

  if (video?.channelName) {
    const channelEl = document.createElement('p');
    channelEl.className = 'player-channel';
    channelEl.textContent = video.channelName;
    metaWrap.appendChild(channelEl);
  }

  const closeBtn = document.createElement('button');
  closeBtn.type = 'button';
  closeBtn.className = 'player-close-btn';
  closeBtn.setAttribute('aria-label', 'Close video player');
  closeBtn.innerHTML = `
    <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
      <path d="M6 6 L18 18 M18 6 L6 18" stroke="currentColor" stroke-width="3.2" stroke-linecap="round"/>
    </svg>
    <span class="player-close-label">Close</span>
  `;
  closeBtn.addEventListener('click', () => closePlayerModal(modalEl));

  topBar.appendChild(metaWrap);
  topBar.appendChild(closeBtn);
  dialog.appendChild(topBar);

  const stage = document.createElement('div');
  stage.className = 'player-stage';

  if (SAFE_YT_ID_RE.test(videoId)) {
    const iframe = document.createElement('iframe');
    iframe.className = 'player-iframe';
    iframe.src = `https://www.youtube-nocookie.com/embed/${videoId}?autoplay=0&rel=0&modestbranding=1`;
    iframe.title = video?.title || 'Kids.tube Safe Video Player';
    iframe.setAttribute('allow', 'encrypted-media; picture-in-picture; fullscreen');
    iframe.setAttribute('allowfullscreen', '');
    iframe.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
    stage.appendChild(iframe);
  } else {
    const errorBox = document.createElement('div');
    errorBox.className = 'player-error';
    errorBox.textContent = 'This video could not be opened safely.';
    stage.appendChild(errorBox);
  }

  dialog.appendChild(stage);

  if (SAFE_YT_ID_RE.test(videoId)) {
    const bottomBar = document.createElement('div');
    bottomBar.className = 'player-bottom-bar';

    const reportBtn = document.createElement('button');
    reportBtn.type = 'button';
    reportBtn.className = 'player-report-btn';
    reportBtn.setAttribute('aria-label', 'Report a video');
    reportBtn.textContent = '🚩 Report a video';
    reportBtn.addEventListener('click', () => {
      const reportModal = getOrCreateReportModal();
      openReportModal(reportModal, {
        id: videoId,
        title: video?.title || 'Safe Video',
        channelName: video?.channelName || '',
      });
    });

    bottomBar.appendChild(reportBtn);
    dialog.appendChild(bottomBar);
  }

  modalEl.appendChild(backdrop);
  modalEl.appendChild(dialog);
  modalEl.hidden = false;
  modalEl.classList.add('is-open');

  const onKeyDown = (event) => {
    const reportModal = document.getElementById('report-modal');
    if (reportModal && !reportModal.hidden) {
      return;
    }
    if (event.key === 'Escape') {
      event.preventDefault();
      closePlayerModal(modalEl);
      return;
    }
    trapFocusInModal(modalEl, event);
  };
  document.addEventListener('keydown', onKeyDown);

  activeModalState.set(modalEl, { onKeyDown, previousFocus });
  closeBtn.focus();
}
