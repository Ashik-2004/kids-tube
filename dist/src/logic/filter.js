/**
 * Strict allow-list + defense-in-depth blocklist + age-mode filtering for Kids.tube.
 */

export const YOUTUBE_ID_REGEX = /^[A-Za-z0-9_-]{11}$/;
export const NOCOOKIE_EMBED_PREFIX = 'https://www.youtube-nocookie.com/embed/';
export const MIN_DURATION_SECONDS = 180;
export const REDDIT_PRIORITY_ORDER = Object.freeze([
  'bluey official',
  'numberblocks',
  'sesame street',
  'daniel tiger',
  'ms rachel',
]);
export const EXPECTED_CORE_CHANNEL_COUNT = 22;
export const EXPECTED_BONUS_CHANNEL_COUNT = 8;
export const EXPECTED_SAFE_CHANNEL_COUNT = 30;
export const EXPECTED_NURSERY_CORE_COUNT = 18590;
export const EXPECTED_OLDER_CORE_COUNT = 12356;
export const EXPECTED_CORE_CATALOG_COUNT = 30946;
export const EXPECTED_BONUS_CATALOG_COUNT = 6305;
export const EXPECTED_TOTAL_CATALOG_COUNT = 37251;

export const BASELINE_BLOCKED_CHANNELS = Object.freeze([
  'Cocomelon',
  'Pinkfong',
  'ChuChu TV',
  'Blippi',
  "Ryan's World",
  'Kids Diana Show',
  'Vlad and Niki',
  'Like Nastya',
]);

export const BASELINE_BANNED_TERMS = Object.freeze([
  'AI slop',
  'brainrot',
  '#shorts',
  'Shorts',
  'toy unboxing',
  'unboxing',
  'surprise eggs',
  'skibidi',
  'elsagate',
]);

export const NURSERY_CATEGORIES = Object.freeze([
  { id: 'Shows', label: 'Shows', icon: '📺', color: '#FF595E' },
  { id: 'Music', label: 'Music', icon: '🎵', color: '#FFCA3A' },
  { id: 'Learning', label: 'Learning', icon: '🔤', color: '#8AC926' },
  { id: 'Explore', label: 'Explore', icon: '🦕', color: '#1982C4' },
]);

export const OLDER_CATEGORIES = Object.freeze([
  { id: 'All', label: 'All', icon: '⭐', color: '#E62117' },
  { id: 'Science', label: 'Science', icon: '🔬', color: '#1982C4' },
  { id: 'Drawing', label: 'Drawing', icon: '🎨', color: '#FF595E' },
  { id: 'Stories', label: 'Stories', icon: '📚', color: '#8AC926' },
  { id: 'History', label: 'History', icon: '🏛️', color: '#FF924C' },
  { id: 'Music', label: 'Music', icon: '🎸', color: '#6A4C93' },
]);

/**
 * Return category definitions (with icon metadata) for the given age mode.
 * @param {'2-5' | '6-10'} ageMode
 */
export function getCategoriesForAgeMode(ageMode) {
  return ageMode === '2-5' ? NURSERY_CATEGORIES : OLDER_CATEGORIES;
}

function normalizeString(value) {
  return typeof value === 'string' ? value.trim().toLowerCase() : '';
}

function escapeRegExp(str) {
  return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function extractStringList(rawList) {
  if (!Array.isArray(rawList)) {
    return [];
  }
  const out = [];
  for (const item of rawList) {
    if (typeof item === 'string' && item.trim()) {
      out.push(item.trim());
    } else if (item && typeof item === 'object') {
      const candidate = item.name || item.channelName || item.term || item.keyword || item.pattern;
      if (typeof candidate === 'string' && candidate.trim()) {
        out.push(candidate.trim());
      }
    }
  }
  return out;
}

/**
 * Normalize blocklist JSON + baseline protections into fast lookup structures.
 * @param {object | null | undefined} blocklistData
 */
export function normalizeBlocklist(blocklistData) {
  const data = blocklistData && typeof blocklistData === 'object' ? blocklistData : {};

  const rawChannels = [
    ...BASELINE_BLOCKED_CHANNELS,
    ...extractStringList(data.blockedChannels || data.channels || data.blocked_channels),
    ...extractStringList(data.blockedChannelAliases),
  ];
  const rawTerms = [
    ...BASELINE_BANNED_TERMS,
    ...extractStringList(
      data.bannedTerms || data.bannedKeywords || data.keywords || data.terms || data.banned_terms
    ),
    ...extractStringList(data.bannedUrlPatterns),
  ];

  const blockedChannels = Array.from(new Set(rawChannels.map(normalizeString).filter(Boolean)));
  const bannedTerms = Array.from(new Set(rawTerms.map(normalizeString).filter(Boolean)));

  const termMatchers = bannedTerms.map((term) => {
    if (term === 'shorts' || term === '#shorts') {
      return /#shorts\b|\/shorts\/|\bshorts\b/i;
    }
    if (/^[a-z0-9\s]+$/i.test(term)) {
      return new RegExp(`\\b${escapeRegExp(term)}\\b`, 'i');
    }
    return new RegExp(escapeRegExp(term), 'i');
  });

  return {
    blockedChannels,
    bannedTerms,
    termMatchers,
  };
}

/**
 * Extract normalized channel list from allowlist JSON, capping strictly at 30 safe channels.
 * @param {object | null | undefined} allowlistData
 * @param {ReturnType<typeof normalizeBlocklist>} blocklist
 */
export function getAllowlistedChannels(allowlistData, blocklist) {
  const rawChannels = Array.isArray(allowlistData?.channels) ? allowlistData.channels : [];
  const safeChannels = [];
  const seenIds = new Set();

  for (const ch of rawChannels) {
    if (!ch || typeof ch !== 'object') continue;
    const id = typeof (ch.id || ch.channelId) === 'string' ? (ch.id || ch.channelId).trim() : '';
    const name =
      typeof (ch.name || ch.channelName) === 'string' ? (ch.name || ch.channelName).trim() : '';

    if (!id || !name || seenIds.has(id)) continue;

    const lowerName = normalizeString(name);
    const isBlockedChannel = blocklist.blockedChannels.some(
      (blocked) => lowerName === blocked || lowerName.includes(blocked)
    );
    if (isBlockedChannel) continue;

    seenIds.add(id);
    safeChannels.push({
      ...ch,
      id,
      name,
    });

    if (safeChannels.length >= EXPECTED_SAFE_CHANNEL_COUNT) {
      break;
    }
  }

  return safeChannels;
}

/**
 * Validate embedUrl is strictly youtube-nocookie.com for the exact video ID without autoplay.
 * @param {string} embedUrl
 * @param {string} videoId
 */
export function isValidNoCookieEmbedUrl(embedUrl, videoId) {
  if (typeof embedUrl !== 'string' || !YOUTUBE_ID_REGEX.test(videoId)) {
    return false;
  }
  const expectedBase = `${NOCOOKIE_EMBED_PREFIX}${videoId}`;
  if (!embedUrl.startsWith(expectedBase)) {
    return false;
  }
  try {
    const url = new URL(embedUrl);
    if (url.origin !== 'https://www.youtube-nocookie.com') {
      return false;
    }
    if (url.pathname !== `/embed/${videoId}`) {
      return false;
    }
    const autoplay = url.searchParams.get('autoplay');
    if (autoplay !== null && autoplay !== '0') {
      return false;
    }
    const rel = url.searchParams.get('rel');
    if (rel !== null && rel !== '0') {
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

/**
 * Validate a single video against ID, Shorts/duration, nocookie embed, allow-list, and blocklist.
 * @param {object} video
 * @param {Set<string>} allowedChannelIds
 * @param {ReturnType<typeof normalizeBlocklist>} blocklist
 */
export function isVideoSafe(video, allowedChannelIds, blocklist) {
  if (!video || typeof video !== 'object') {
    return false;
  }

  if (typeof video.id !== 'string' || !YOUTUBE_ID_REGEX.test(video.id)) {
    return false;
  }

  if (typeof video.durationSeconds !== 'number' || !Number.isFinite(video.durationSeconds)) {
    return false;
  }
  if (video.durationSeconds < MIN_DURATION_SECONDS) {
    return false;
  }
  if (video.isLiveContent === true) {
    return false;
  }

  if (!isValidNoCookieEmbedUrl(video.embedUrl, video.id)) {
    return false;
  }

  const channelId = typeof video.channelId === 'string' ? video.channelId.trim() : '';
  if (!channelId || !allowedChannelIds.has(channelId)) {
    return false;
  }

  const channelNameNorm = normalizeString(video.channelName);
  if (
    blocklist.blockedChannels.some(
      (blocked) =>
        channelNameNorm === blocked ||
        channelNameNorm.includes(blocked) ||
        normalizeString(channelId) === blocked
    )
  ) {
    return false;
  }

  const searchableSafetyText = [
    video.title,
    video.channelName,
    video.ogCategory,
    video.olderCategory,
    video.embedUrl,
    Array.isArray(video.tags) ? video.tags.join(' ') : '',
  ]
    .filter((v) => typeof v === 'string')
    .join(' ');

  if (searchableSafetyText.toLowerCase().includes('/shorts/')) {
    return false;
  }

  for (const matcher of blocklist.termMatchers) {
    if (matcher.test(searchableSafetyText)) {
      return false;
    }
  }

  return true;
}

function isTedEdVideo(video) {
  const minAge = typeof video.minAge === 'number' ? video.minAge : 0;
  const channelName = normalizeString(video.channelName);
  return minAge >= 10 || channelName === 'ted-ed' || channelName.startsWith('ted-ed');
}

function matchesAgeMode(video, ageMode, allowTedEd10Plus, childAgeExact = null) {
  const ageGroups = Array.isArray(video.ageGroups) ? video.ageGroups : [];
  const tedEdOr10Plus = isTedEdVideo(video);
  const minAge = typeof video.minAge === 'number' && Number.isFinite(video.minAge) ? video.minAge : 2;

  if (ageMode === '2-5') {
    if (tedEdOr10Plus || minAge > 5) {
      return false;
    }
    return ageGroups.includes('2-5');
  }

  // Older kids mode ('6-10')
  if (tedEdOr10Plus) {
    if (!allowTedEd10Plus) {
      return false;
    }
    if (typeof childAgeExact === 'number' && Number.isFinite(childAgeExact)) {
      return childAgeExact >= 10;
    }
    return true;
  }
  if (!ageGroups.includes('6-10')) {
    return false;
  }
  if (typeof childAgeExact === 'number' && Number.isFinite(childAgeExact) && childAgeExact >= 6) {
    return minAge <= childAgeExact;
  }
  return true;
}

function matchesCategory(video, ageMode, activeCategory) {
  if (!activeCategory || activeCategory === 'All') {
    return true;
  }
  if (ageMode === '2-5') {
    const valid = new Set(NURSERY_CATEGORIES.map((c) => c.id));
    if (!valid.has(activeCategory)) {
      return true;
    }
    return video.ogCategory === activeCategory;
  }
  const valid = new Set(OLDER_CATEGORIES.map((c) => c.id));
  if (!valid.has(activeCategory)) {
    return true;
  }
  return video.olderCategory === activeCategory;
}

function matchesSearchQuery(video, ageMode, searchQuery) {
  // Zero-reading nursery friendly: ignore search queries in 2-5 mode.
  if (ageMode === '2-5') {
    return true;
  }
  const q = normalizeString(searchQuery);
  if (!q) {
    return true;
  }
  const haystack = [video.title, video.channelName, video.olderCategory, video.ogCategory]
    .filter((v) => typeof v === 'string')
    .join(' ')
    .toLowerCase();
  return haystack.includes(q);
}

function getRedditChannelPriority(channelName) {
  const norm = normalizeString(channelName);
  if (norm === 'bluey official' || norm === 'bluey') return 0;
  if (norm === 'numberblocks') return 1;
  if (norm === 'sesame street') return 2;
  if (norm === 'daniel tiger' || norm === "daniel tiger's neighborhood") return 3;
  if (norm === 'ms rachel') return 4;
  return 5;
}

/**
 * Filter allowlisted videos by safety rules, disabled channels, age mode, category, and search.
 * Preserves Reddit-parent-opinion priority order: Bluey Official, Numberblocks,
 * Sesame Street, Daniel Tiger, and Ms Rachel first, followed by remaining allow-listed channels.
 */
export function filterVideos({ allowlistData, blocklistData, prefs }) {
  const blocklist = normalizeBlocklist(blocklistData);
  const safeChannels = getAllowlistedChannels(allowlistData, blocklist);
  const allowedChannelIds = new Set(safeChannels.map((ch) => ch.id));
  const disabledSet = new Set(Array.isArray(prefs?.disabledChannelIds) ? prefs.disabledChannelIds : []);

  const ageMode = prefs?.ageMode === '2-5' ? '2-5' : '6-10';
  const allowTedEd10Plus = Boolean(prefs?.allowTedEd10Plus);
  const childAgeExact =
    typeof prefs?.childAgeExact === 'number' && Number.isFinite(prefs.childAgeExact)
      ? prefs.childAgeExact
      : null;
  const activeCategory = prefs?.activeCategory || 'All';
  const searchQuery = ageMode === '2-5' ? '' : prefs?.searchQuery || '';

  const rawVideos = Array.isArray(allowlistData?.videos) ? allowlistData.videos : [];
  const filtered = rawVideos.filter((video) => {
    if (!isVideoSafe(video, allowedChannelIds, blocklist)) {
      return false;
    }
    if (disabledSet.has(video.channelId)) {
      return false;
    }
    if (!matchesAgeMode(video, ageMode, allowTedEd10Plus, childAgeExact)) {
      return false;
    }
    if (!matchesCategory(video, ageMode, activeCategory)) {
      return false;
    }
    if (!matchesSearchQuery(video, ageMode, searchQuery)) {
      return false;
    }
    return true;
  });

  // Preserve Reddit-parent-opinion channel order first, then original allowlist order.
  return filtered
    .map((video, index) => ({
      video,
      index,
      rank: getRedditChannelPriority(video.channelName),
    }))
    .sort((a, b) => a.rank - b.rank || a.index - b.index)
    .map((entry) => entry.video);
}
