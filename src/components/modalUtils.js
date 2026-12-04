/**
 * Shared accessible focus-trap helper for Kids.tube modal dialogs.
 */

const FOCUSABLE_SELECTOR =
  'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), iframe, [tabindex]:not([tabindex="-1"])';

/**
 * Trap Tab / Shift+Tab keyboard focus inside an open modal element.
 * @param {HTMLElement | null} modalEl
 * @param {KeyboardEvent} event
 */
export function trapFocusInModal(modalEl, event) {
  if (!modalEl || event.key !== 'Tab') {
    return;
  }

  const focusable = Array.from(modalEl.querySelectorAll(FOCUSABLE_SELECTOR)).filter(
    (el) => el.offsetParent !== null || el === document.activeElement
  );

  if (focusable.length === 0) {
    return;
  }

  const first = focusable[0];
  const last = focusable[focusable.length - 1];
  const active = document.activeElement;

  if (event.shiftKey) {
    if (active === first || !modalEl.contains(active)) {
      event.preventDefault();
      last.focus();
    }
  } else if (active === last || !modalEl.contains(active)) {
    event.preventDefault();
    first.focus();
  }
}
