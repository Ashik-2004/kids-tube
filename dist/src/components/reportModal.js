import { trapFocusInModal } from './modalUtils.js';

const SAFE_YT_ID_RE = /^[A-Za-z0-9_-]{11}$/;
const REPORT_REASONS = ['Not safe', 'Wrong age', 'Broken video', 'Other'];

const activeReportState = new WeakMap();

/**
 * Close the Report a Video modal and clean up listeners and focus.
 * @param {HTMLElement|null} modalEl
 */
export function closeReportModal(modalEl) {
  if (!modalEl) return;

  const state = activeReportState.get(modalEl);
  if (state?.onKeyDown) {
    document.removeEventListener('keydown', state.onKeyDown, true);
  }

  modalEl.innerHTML = '';
  modalEl.hidden = true;
  modalEl.classList.remove('is-open');

  if (state?.previousFocus && typeof state.previousFocus.focus === 'function') {
    state.previousFocus.focus();
  }
  activeReportState.delete(modalEl);
}

/**
 * Open the Report a Video modal for parents.
 * Submits anonymously to POST /api/report (zero login, zero cookies, zero child PII).
 * @param {HTMLElement|null} modalEl
 * @param {object} video
 */
export function openReportModal(modalEl, video) {
  if (!modalEl) return;

  closeReportModal(modalEl);

  const previousFocus = document.activeElement;
  const videoId = typeof video?.id === 'string' ? video.id.trim() : '';
  const videoTitle = typeof video?.title === 'string' && video.title.trim() ? video.title.trim() : 'Safe Video';
  const channelName = typeof video?.channelName === 'string' ? video.channelName.trim() : '';

  const backdrop = document.createElement('div');
  backdrop.className = 'modal-backdrop';
  backdrop.addEventListener('click', () => closeReportModal(modalEl));

  const dialog = document.createElement('div');
  dialog.className = 'modal-dialog report-dialog';
  dialog.setAttribute('role', 'document');
  dialog.setAttribute('data-clarity-mask', 'true');
  dialog.addEventListener('click', (event) => event.stopPropagation());

  const header = document.createElement('div');
  header.className = 'report-header';

  const heading = document.createElement('h2');
  heading.className = 'report-title';
  heading.textContent = 'Report a Video';

  const closeBtn = document.createElement('button');
  closeBtn.type = 'button';
  closeBtn.className = 'report-close-btn';
  closeBtn.setAttribute('aria-label', 'Close report dialog');
  closeBtn.textContent = '✕';
  closeBtn.addEventListener('click', () => closeReportModal(modalEl));

  header.appendChild(heading);
  header.appendChild(closeBtn);
  dialog.appendChild(header);

  const intro = document.createElement('p');
  intro.className = 'report-intro';
  intro.textContent = 'Let us know if this video seems unsafe, mis-aged, or broken. No account, email, or child details are needed.';
  dialog.appendChild(intro);

  const form = document.createElement('form');
  form.className = 'report-form';
  form.setAttribute('data-clarity-mask', 'true');

  // Read-only video title field
  const titleLabel = document.createElement('label');
  titleLabel.className = 'report-label';
  titleLabel.htmlFor = 'report-video-title-input';
  titleLabel.textContent = channelName ? `Video (${channelName})` : 'Video';

  const titleInput = document.createElement('input');
  titleInput.id = 'report-video-title-input';
  titleInput.className = 'report-input report-input--readonly';
  titleInput.type = 'text';
  titleInput.readOnly = true;
  titleInput.value = videoTitle;
  titleInput.setAttribute('data-clarity-mask', 'true');

  form.appendChild(titleLabel);
  form.appendChild(titleInput);

  // Reason dropdown
  const reasonLabel = document.createElement('label');
  reasonLabel.className = 'report-label';
  reasonLabel.htmlFor = 'report-reason-select';
  reasonLabel.textContent = 'Reason';

  const reasonSelect = document.createElement('select');
  reasonSelect.id = 'report-reason-select';
  reasonSelect.className = 'report-select';
  reasonSelect.required = true;
  reasonSelect.setAttribute('data-clarity-mask', 'true');

  for (const reason of REPORT_REASONS) {
    const opt = document.createElement('option');
    opt.value = reason;
    opt.textContent = reason;
    reasonSelect.appendChild(opt);
  }

  form.appendChild(reasonLabel);
  form.appendChild(reasonSelect);

  // Optional parent note
  const noteLabel = document.createElement('label');
  noteLabel.className = 'report-label';
  noteLabel.htmlFor = 'report-parent-note';
  noteLabel.textContent = 'Optional parent note (max 500 characters)';

  const noteTextarea = document.createElement('textarea');
  noteTextarea.id = 'report-parent-note';
  noteTextarea.className = 'report-textarea';
  noteTextarea.maxLength = 500;
  noteTextarea.rows = 3;
  noteTextarea.placeholder = 'Optional context (please do not enter personal names or emails).';
  noteTextarea.setAttribute('data-clarity-mask', 'true');

  form.appendChild(noteLabel);
  form.appendChild(noteTextarea);

  const statusMsg = document.createElement('p');
  statusMsg.className = 'report-status';
  statusMsg.setAttribute('role', 'status');
  statusMsg.setAttribute('aria-live', 'polite');
  statusMsg.hidden = true;
  form.appendChild(statusMsg);

  const actions = document.createElement('div');
  actions.className = 'report-actions';

  const cancelBtn = document.createElement('button');
  cancelBtn.type = 'button';
  cancelBtn.className = 'report-cancel-btn';
  cancelBtn.textContent = 'Cancel';
  cancelBtn.addEventListener('click', () => closeReportModal(modalEl));

  const submitBtn = document.createElement('button');
  submitBtn.type = 'submit';
  submitBtn.className = 'report-submit-btn';
  submitBtn.textContent = 'Send Report';

  actions.appendChild(cancelBtn);
  actions.appendChild(submitBtn);
  form.appendChild(actions);

  form.addEventListener('submit', async (event) => {
    event.preventDefault();

    if (!SAFE_YT_ID_RE.test(videoId)) {
      statusMsg.hidden = false;
      statusMsg.className = 'report-status report-status--error';
      statusMsg.textContent = 'Invalid video ID; cannot submit report.';
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Sending...';
    statusMsg.hidden = true;

    try {
      const response = await fetch('/api/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          videoId,
          videoTitle: videoTitle.slice(0, 200),
          channelName: channelName.slice(0, 120),
          reason: reasonSelect.value,
          parentNote: noteTextarea.value.trim().slice(0, 500),
        }),
      });

      const payload = await response.json().catch(() => ({}));

      if (response.ok && payload?.ok !== false) {
        statusMsg.hidden = false;
        statusMsg.className = 'report-status report-status--success';
        statusMsg.textContent = payload?.message || "Thanks, we'll check it.";
        submitBtn.hidden = true;
        cancelBtn.textContent = 'Done';
        cancelBtn.focus();
        return;
      }

      statusMsg.hidden = false;
      statusMsg.className = 'report-status report-status--warn';
      statusMsg.textContent =
        payload?.error ||
        'Report endpoint is unavailable in static preview (live on Cloudflare Pages). You can email ashikreji349@gmail.com anytime.';
      submitBtn.disabled = false;
      submitBtn.textContent = 'Send Report';
    } catch {
      statusMsg.hidden = false;
      statusMsg.className = 'report-status report-status--warn';
      statusMsg.textContent =
        'Report endpoint is offline in static preview (live on Cloudflare Pages). You can email ashikreji349@gmail.com anytime.';
      submitBtn.disabled = false;
      submitBtn.textContent = 'Send Report';
    }
  });

  dialog.appendChild(form);
  modalEl.appendChild(backdrop);
  modalEl.appendChild(dialog);
  modalEl.hidden = false;
  modalEl.classList.add('is-open');

  const onKeyDown = (event) => {
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopImmediatePropagation();
      closeReportModal(modalEl);
      return;
    }
    trapFocusInModal(modalEl, event);
  };
  document.addEventListener('keydown', onKeyDown, true);

  activeReportState.set(modalEl, { onKeyDown, previousFocus });
  reasonSelect.focus();
}
