const SAFE_YT_ID_RE = /^[A-Za-z0-9_-]{11}$/;

const CATEGORY_META = {
  all: {
    label: 'Recommended',
    colorKey: 'gold',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <circle cx="24" cy="24" r="20" fill="#FFF3C4"/>
      <path d="M24 8 L28.4 17.3 L38.6 18.6 L31.1 25.7 L33 35.9 L24 31 L15 35.9 L16.9 25.7 L9.4 18.6 L19.6 17.3 Z"
        fill="#FFB300" stroke="#E65100" stroke-width="2" stroke-linejoin="round"/>
      <circle cx="21" cy="22" r="1.4" fill="#1B365D"/>
      <circle cx="27" cy="22" r="1.4" fill="#1B365D"/>
      <path d="M21 25.5 Q24 28 27 25.5" fill="none" stroke="#1B365D" stroke-width="1.8" stroke-linecap="round"/>
    </svg>`
  },
  shows: {
    label: 'Shows',
    colorKey: 'red',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <path d="M16 12 L22 18 M32 12 L26 18" stroke="#E62117" stroke-width="3.2" stroke-linecap="round"/>
      <rect x="8" y="16" width="32" height="24" rx="7" fill="#FF5252" stroke="#C62828" stroke-width="2"/>
      <rect x="12" y="20" width="24" height="16" rx="4" fill="#FFF8E1"/>
      <circle cx="20" cy="27" r="1.8" fill="#1B365D"/>
      <circle cx="28" cy="27" r="1.8" fill="#1B365D"/>
      <path d="M20 31.5 Q24 34.5 28 31.5" fill="none" stroke="#E62117" stroke-width="2" stroke-linecap="round"/>
    </svg>`
  },
  music: {
    label: 'Music',
    colorKey: 'purple',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <circle cx="24" cy="24" r="20" fill="#F3E5F5"/>
      <path d="M20 32 V14 L36 11 V29" fill="none" stroke="#8E24AA" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M20 19 L36 16" stroke="#BA68C8" stroke-width="2.6" stroke-linecap="round"/>
      <circle cx="16" cy="33" r="5" fill="#AB47BC"/>
      <circle cx="32" cy="30" r="5" fill="#7B1FA2"/>
    </svg>`
  },
  learning: {
    label: 'Learning',
    colorKey: 'blue',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <rect x="8" y="20" width="16" height="16" rx="4" fill="#42A5F5" stroke="#1565C0" stroke-width="2"/>
      <rect x="24" y="22" width="16" height="16" rx="4" fill="#FFD54F" stroke="#F57F17" stroke-width="2"/>
      <rect x="16" y="8" width="16" height="16" rx="4" fill="#66BB6A" stroke="#2E7D32" stroke-width="2"/>
      <text x="24" y="19.5" text-anchor="middle" font-size="10" font-weight="800" fill="#FFFFFF" font-family="system-ui, sans-serif">A</text>
      <text x="16" y="31.5" text-anchor="middle" font-size="10" font-weight="800" fill="#FFFFFF" font-family="system-ui, sans-serif">1</text>
      <text x="32" y="33.5" text-anchor="middle" font-size="10" font-weight="800" fill="#1B365D" font-family="system-ui, sans-serif">B</text>
    </svg>`
  },
  explore: {
    label: 'Explore',
    colorKey: 'green',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <circle cx="24" cy="24" r="19" fill="#4DD0E1" stroke="#00838F" stroke-width="2"/>
      <path d="M16 14 C22 14, 24 20, 19 24 C14 27, 16 34, 22 36 C13 36, 9 28, 11 20 Z" fill="#66BB6A"/>
      <path d="M28 11 C35 14, 38 22, 34 29 C30 27, 27 23, 30 18 C27 16, 26 13, 28 11 Z" fill="#81C784"/>
      <path d="M32 9 L36 14 L30 15 Z" fill="#FF7043"/>
    </svg>`
  },
  science: {
    label: 'Science',
    colorKey: 'teal',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <path d="M19 10 H29 M21 10 V19 L12 35 C11 37, 12.5 39, 15 39 H33 C35.5 39, 37 37, 36 35 L27 19 V10"
        fill="#E0F7FA" stroke="#00838F" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>
      <path d="M15.5 30 H32.5 L35.2 35 C35.7 36, 35 37.5, 33 37.5 H15 C13 37.5, 12.3 36, 12.8 35 Z" fill="#26C6DA"/>
      <circle cx="21" cy="33" r="1.8" fill="#FFFFFF"/>
      <circle cx="26.5" cy="26" r="1.6" fill="#00ACC1"/>
      <circle cx="24" cy="21" r="1.3" fill="#00ACC1"/>
    </svg>`
  },
  drawing: {
    label: 'Drawing',
    colorKey: 'orange',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <path d="M24 8 C14 8, 8 15, 8 24 C8 33, 15 39, 23 39 C26 39, 28 37, 27 34 C26 32, 28 30, 31 30 H34 C38 30, 40 27, 40 23 C40 14, 33 8, 24 8 Z"
        fill="#FFE0B2" stroke="#E65100" stroke-width="2.2"/>
      <circle cx="17" cy="18" r="3" fill="#EF5350"/>
      <circle cx="25" cy="14" r="3" fill="#FFCA28"/>
      <circle cx="33" cy="19" r="3" fill="#42A5F5"/>
      <circle cx="15" cy="27" r="3" fill="#66BB6A"/>
      <circle cx="22" cy="33" r="2.2" fill="#FFFFFF" stroke="#E65100" stroke-width="1.5"/>
    </svg>`
  },
  stories: {
    label: 'Stories',
    colorKey: 'indigo',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <path d="M8 14 C14 11, 20 12, 24 16 C28 12, 34 11, 40 14 V36 C34 33, 28 34, 24 38 C20 34, 14 33, 8 36 Z"
        fill="#EDE7F6" stroke="#5E35B1" stroke-width="2.4" stroke-linejoin="round"/>
      <path d="M24 16 V38" stroke="#5E35B1" stroke-width="2.2"/>
      <path d="M12 20 H20 M12 25 H19 M28 20 H36 M28 25 H35" stroke="#9575CD" stroke-width="2.2" stroke-linecap="round"/>
      <path d="M35 8 L36.5 11 L39.5 11.5 L37.2 13.5 L37.8 16.5 L35 15 L32.2 16.5 L32.8 13.5 L30.5 11.5 L33.5 11 Z" fill="#FFD54F"/>
    </svg>`
  },
  history: {
    label: 'History',
    colorKey: 'amber',
    svg: `<svg viewBox="0 0 48 48" class="cat-svg" aria-hidden="true">
      <path d="M10 19 L24 10 L38 19 Z" fill="#FFB74D" stroke="#E65100" stroke-width="2.2" stroke-linejoin="round"/>
      <rect x="13" y="19" width="4.5" height="15" fill="#FFF3E0" stroke="#E65100" stroke-width="1.8"/>
      <rect x="21.75" y="19" width="4.5" height="15" fill="#FFF3E0" stroke="#E65100" stroke-width="1.8"/>
      <rect x="30.5" y="19" width="4.5" height="15" fill="#FFF3E0" stroke="#E65100" stroke-width="1.8"/>
      <rect x="9" y="34" width="30" height="5" rx="2" fill="#FF9800" stroke="#E65100" stroke-width="2"/>
    </svg>`
  }
};

function makeFallbackThumbDataUri() {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 270">
    <rect width="480" height="270" fill="#FFE0B2"/>
    <circle cx="240" cy="135" r="54" fill="#E62117"/>
    <polygon points="224,108 274,135 224,162" fill="#FFFFFF"/>
  </svg>`;
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

const FALLBACK_THUMB = makeFallbackThumbDataUri();

function getCategoryMeta(rawCat) {
  const id = typeof rawCat === 'string' ? rawCat : (rawCat?.id ?? rawCat?.name ?? rawCat?.label ?? '');
  const key = String(id).trim().toLowerCase();
  const known = CATEGORY_META[key];
  const label = typeof rawCat === 'object' && rawCat?.label
    ? rawCat.label
    : (known?.label || String(id));
  return {
    id: String(id),
    key,
    label,
    colorKey: known?.colorKey || 'blue',
    svg: known?.svg || CATEGORY_META.all.svg
  };
}

function getSafeThumbnailUrl(video) {
  if (typeof video?.thumbnail === 'string') {
    try {
      const parsed = new URL(video.thumbnail);
      if (parsed.origin === 'https://i.ytimg.com' && parsed.pathname.startsWith('/vi/')) {
        return video.thumbnail;
      }
    } catch {
      // Fall through to ID-derived safe URL or inline SVG fallback.
    }
  }
  if (typeof video?.id === 'string' && SAFE_YT_ID_RE.test(video.id)) {
    return `https://i.ytimg.com/vi/${video.id}/hqdefault.jpg`;
  }
  return FALLBACK_THUMB;
}

/**
 * Renders the category navigation bar.
 * In 2-5 mode, shows big colorful picture icons only (no visible text).
 * In 6-10 mode, shows fun icons + category tab labels.
 * @param {HTMLElement|null} container
 * @param {{ categories: Array<string|object>, activeCategory: string, ageMode: string, onSelect?: Function }} options
 */
export function renderCategoryBar(container, { categories = [], activeCategory = '', ageMode = '6-10', onSelect } = {}) {
  if (!container) return;
  container.innerHTML = '';

  const isNursery = ageMode === '2-5';
  const activeKey = String(activeCategory || '').trim().toLowerCase();

  categories.forEach((rawCat) => {
    const meta = getCategoryMeta(rawCat);
    const isActive = meta.key === activeKey;

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `category-btn${isActive ? ' is-active' : ''}`;
    btn.dataset.category = meta.id;
    btn.dataset.color = meta.colorKey;
    btn.setAttribute('aria-pressed', isActive ? 'true' : 'false');
    btn.setAttribute('aria-label', meta.label);
    btn.title = meta.label;

    const iconWrap = document.createElement('span');
    iconWrap.className = 'category-icon';
    iconWrap.innerHTML = meta.svg;
    btn.appendChild(iconWrap);

    if (!isNursery) {
      const labelEl = document.createElement('span');
      labelEl.className = 'category-label';
      labelEl.textContent = meta.label;
      btn.appendChild(labelEl);
    }

    btn.addEventListener('click', () => {
      if (typeof onSelect === 'function') {
        onSelect(meta.id);
      }
    });

    container.appendChild(btn);
  });
}

function buildVideoCardElement(video, idx, isNursery, onPlay) {
  const card = document.createElement('button');
  card.type = 'button';
  card.className = 'video-card';
  card.dataset.colorIdx = String(idx % 6);
  card.setAttribute('aria-label', `Play ${video.title || 'video'}`);

  const thumbBox = document.createElement('div');
  thumbBox.className = 'video-thumb-wrap';

  const img = document.createElement('img');
  img.className = 'video-thumb';
  img.src = getSafeThumbnailUrl(video);
  img.alt = '';
  img.loading = 'lazy';
  img.decoding = 'async';
  img.addEventListener('error', () => {
    if (img.src !== FALLBACK_THUMB) {
      img.src = FALLBACK_THUMB;
    }
  });
  thumbBox.appendChild(img);

  const playOverlay = document.createElement('span');
  playOverlay.className = 'video-play-overlay';
  playOverlay.setAttribute('aria-hidden', 'true');
  playOverlay.innerHTML = `
    <svg viewBox="0 0 64 64" class="play-overlay-svg">
      <circle cx="32" cy="32" r="28" fill="#E62117" fill-opacity="0.92" stroke="#FFFFFF" stroke-width="4"/>
      <path d="M26 20 L46 32 L26 44 Z" fill="#FFFFFF" stroke="#FFFFFF" stroke-width="3" stroke-linejoin="round"/>
    </svg>
  `;
  thumbBox.appendChild(playOverlay);

  if (isNursery) {
    const catMeta = getCategoryMeta(video.ogCategory || 'Shows');
    const catBadge = document.createElement('span');
    catBadge.className = 'nursery-cat-badge';
    catBadge.setAttribute('aria-hidden', 'true');
    catBadge.innerHTML = catMeta.svg;
    thumbBox.appendChild(catBadge);
  } else if (video.duration) {
    const durationBadge = document.createElement('span');
    durationBadge.className = 'video-duration-badge';
    durationBadge.textContent = String(video.duration);
    thumbBox.appendChild(durationBadge);
  }

  card.appendChild(thumbBox);

  if (!isNursery) {
    const metaBox = document.createElement('div');
    metaBox.className = 'video-card-meta';

    const titleEl = document.createElement('h2');
    titleEl.className = 'video-title';
    titleEl.textContent = video.title || 'Untitled Video';
    metaBox.appendChild(titleEl);

    const channelRow = document.createElement('div');
    channelRow.className = 'video-channel-row';

    const safeDot = document.createElement('span');
    safeDot.className = 'channel-safe-badge';
    safeDot.setAttribute('aria-hidden', 'true');
    safeDot.innerHTML = `<svg viewBox="0 0 20 20" width="14" height="14"><circle cx="10" cy="10" r="9" fill="#4CAF50"/><path d="M6 10.2 L8.8 13 L14.2 7.4" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    channelRow.appendChild(safeDot);

    const channelEl = document.createElement('span');
    channelEl.className = 'video-channel';
    channelEl.textContent = video.channelName || 'Kids.tube Channel';
    channelRow.appendChild(channelEl);

    metaBox.appendChild(channelRow);
    card.appendChild(metaBox);
  }

  card.addEventListener('click', () => {
    if (typeof onPlay === 'function') {
      onPlay(video);
    }
  });

  return card;
}

/**
 * Renders the video card grid with progressive batching for fast mobile & desktop load.
 * In 2-5 mode: huge rounded picture cards (2 per row), rainbow frames, category picture badge, big play icon, no visible text.
 * In 6-10 mode: 4 smaller cards per row on desktop with duration badge, video title, and channel name.
 * @param {HTMLElement|null} container
 * @param {{ videos: Array<object>, ageMode: string, onPlay?: Function }} options
 */
export function renderVideoGrid(container, { videos = [], ageMode = '6-10', onPlay } = {}) {
  if (!container) return;
  container.innerHTML = '';

  const isNursery = ageMode === '2-5';
  const safeList = (Array.isArray(videos) ? videos : []).filter(
    (v) => v && typeof v.id === 'string' && SAFE_YT_ID_RE.test(v.id)
  );

  if (safeList.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'empty-grid-state';

    const icon = document.createElement('div');
    icon.className = 'empty-grid-icon';
    icon.innerHTML = CATEGORY_META.shows.svg;
    empty.appendChild(icon);

    if (!isNursery) {
      const msg = document.createElement('p');
      msg.className = 'empty-grid-text';
      msg.textContent = 'No safe videos matched that search. Try another word or category!';
      empty.appendChild(msg);
    }

    container.appendChild(empty);
    return;
  }

  const batchSize = isNursery ? 16 : 24;
  let renderedCount = 0;
  let loadMoreWrap = null;

  function appendNextBatch() {
    if (loadMoreWrap && loadMoreWrap.parentNode === container) {
      loadMoreWrap.remove();
    }

    const fragment = document.createDocumentFragment();
    const end = Math.min(renderedCount + batchSize, safeList.length);
    for (let idx = renderedCount; idx < end; idx += 1) {
      fragment.appendChild(buildVideoCardElement(safeList[idx], idx, isNursery, onPlay));
    }
    renderedCount = end;
    container.appendChild(fragment);

    const remaining = safeList.length - renderedCount;
    if (remaining > 0) {
      loadMoreWrap = document.createElement('div');
      loadMoreWrap.className = 'load-more-wrap';

      const moreBtn = document.createElement('button');
      moreBtn.type = 'button';
      moreBtn.className = 'load-more-btn';
      moreBtn.setAttribute('aria-label', `Load ${Math.min(batchSize, remaining)} more safe videos`);
      if (isNursery) {
        moreBtn.innerHTML = `
          <svg viewBox="0 0 48 48" width="38" height="38" aria-hidden="true">
            <circle cx="24" cy="24" r="20" fill="#FFFFFF" fill-opacity="0.24"/>
            <path d="M24 14 V34 M14 24 H34" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round"/>
          </svg>
        `;
      } else {
        moreBtn.textContent = `Show More Videos (${remaining} more)`;
      }
      moreBtn.addEventListener('click', appendNextBatch);
      loadMoreWrap.appendChild(moreBtn);
      container.appendChild(loadMoreWrap);
    }
  }

  appendNextBatch();
}
