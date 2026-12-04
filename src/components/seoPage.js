/**
 * Kids.tube Programmatic SEO Landing Page Controller.
 * Renders channel, topic, age, keyword, and combo guide video grids using the
 * static allow-list JSON, youtube-nocookie.com modal player, and privacy-safe analytics.
 */

import { renderChristmasLogo } from './logo.js';
import { renderVideoGrid } from './cards.js';
import { openPlayerModal, closePlayerModal } from './playerModal.js';
import { openReportModal } from './reportModal.js';
import { initPrivacyAnalytics, trackFunctionalEvent } from '../analytics/privacyAnalytics.js';
import { isVideoSafe, normalizeBlocklist } from '../logic/filter.js';

const TOPIC_RULES = {
  numbers: {
    channels: new Set(['Numberblocks']),
    olderCategories: new Set(),
    ogCategories: new Set(),
    keywords: /\b(numbers?|count(?:ing)?|math|addition|subtract(?:ion)?|multiply|multiplication|fraction|shapes?|geometry|123s?)\b/i,
  },
  letters: {
    channels: new Set(['Alphablocks']),
    olderCategories: new Set(),
    ogCategories: new Set(),
    keywords: /\b(letters?|abc(?:s)?|alphabet|phonics|reading|read-?along|vowels?|spell(?:ing)?|words?|rhym(?:e|ing)|speech)\b/i,
  },
  science: {
    channels: new Set([
      'SciShow Kids',
      'Crash Course Kids',
      'Mystery Doug',
      'Science Max',
      'NASA Space Place',
      'Operation Ouch',
      'Mark Rober',
      'MinuteEarth',
      'Peekaboo Kidz',
    ]),
    olderCategories: new Set(['Science']),
    ogCategories: new Set(),
    keywords: /\b(science|space|planet|earth|experiment|biology|physics|chemistry|engineer(?:ing)?|rocket|solar|volcano|weather)\b/i,
  },
  stories: {
    channels: new Set(['Storyline Online', 'Vooks', 'Bluey Official', 'Daniel Tiger', 'PBS Kids']),
    olderCategories: new Set(['Stories']),
    ogCategories: new Set(),
    keywords: /\b(stor(?:y|ies)|book|read(?:\s+aloud)?|tale|adventure|fable|reading)\b/i,
  },
  drawing: {
    channels: new Set(['Art for Kids Hub']),
    olderCategories: new Set(['Drawing']),
    ogCategories: new Set(),
    keywords: /\b(draw(?:ing)?|art|paint(?:ing)?|sketch|craft|origami|how\s+to\s+draw)\b/i,
  },
  music: {
    channels: new Set(['Super Simple Songs', 'Scratch Garden']),
    olderCategories: new Set(['Music']),
    ogCategories: new Set(['Music']),
    keywords: /\b(songs?|music|sing(?:-?along)?|nursery\s+rhyme|melody|lullaby|dance)\b/i,
  },
  animals: {
    channels: new Set(['National Geographic Kids']),
    olderCategories: new Set(),
    ogCategories: new Set(),
    keywords: /\b(animals?|wildlife|dinosaurs?|dogs?|cats?|pupp(?:y|ies)|whales?|sharks?|lions?|tigers?|bears?|birds?|oceans?|bugs?|insects?|butterfl(?:y|ies)|frogs?|penguins?|elephants?|fish|zoo|pets?)\b/i,
  },
};

export function matchesSeoTopic(video, topicSlug, { allowTenPlus = false } = {}) {
  const rule = TOPIC_RULES[String(topicSlug || '').toLowerCase()];
  if (!rule || !video) return false;
  if (!allowTenPlus && (Number(video.minAge) || 0) >= 10) return false;

  if (rule.channels.has(video.channelName)) return true;
  if (rule.olderCategories.has(video.olderCategory)) return true;
  if (rule.ogCategories.has(video.ogCategory)) return true;
  return rule.keywords.test(String(video.title || ''));
}

function parseKeywordTokens(keywordQuery) {
  if (typeof keywordQuery !== 'string' || !keywordQuery.trim()) {
    return [];
  }
  return keywordQuery
    .toLowerCase()
    .split(/[\s,|]+/)
    .map((t) => t.trim())
    .filter((t) => t.length >= 2);
}

function scoreKeywordMatch(video, tokens) {
  if (!tokens.length) return 0;
  const haystack = [
    video.title,
    video.channelName,
    video.ogCategory,
    video.olderCategory,
  ]
    .filter((part) => typeof part === 'string')
    .join(' ')
    .toLowerCase();

  let score = 0;
  for (const token of tokens) {
    if (haystack.includes(token)) {
      score += 1;
    }
  }
  return score;
}

function matchesAgeSuitability(video, ageMode, exactAge) {
  const minAge = Number(video.minAge) || 2;
  const ageGroups = Array.isArray(video.ageGroups) ? video.ageGroups : [];

  if (Number.isFinite(exactAge) && exactAge > 0) {
    if (exactAge < minAge) return false;
    const expectedGroup = exactAge <= 5 ? '2-5' : '6-10';
    return ageGroups.includes(expectedGroup);
  }

  if (ageMode === '2-5') {
    return minAge < 10 && ageGroups.includes('2-5');
  }

  return minAge < 10 && ageGroups.includes('6-10');
}

export function filterVideosForSeoPage(
  videos,
  { kind, slug, channelId, topicSlug, ageMode, keywordQuery, exactAge }
) {
  const list = Array.isArray(videos) ? videos : [];

  if (kind === 'channel') {
    return list.filter((v) => v.channelId === channelId);
  }

  if (kind === 'age') {
    return list.filter((v) => matchesAgeSuitability(v, ageMode, exactAge));
  }

  if (kind === 'topic') {
    return list.filter((v) => matchesSeoTopic(v, slug));
  }

  if (kind === 'keyword' || kind === 'guide') {
    const tokens = parseKeywordTokens(keywordQuery);
    const hasChannel = typeof channelId === 'string' && channelId.trim().length > 0;
    const hasTopic = typeof topicSlug === 'string' && topicSlug.trim().length > 0;
    const exactNum = Number(exactAge);
    const parsedExactAge = Number.isFinite(exactNum) && exactNum > 0 ? exactNum : null;

    if (hasChannel) {
      const channelVideos = list.filter((v) => v.channelId === channelId);
      const ageChecked =
        ageMode === '2-5'
          ? channelVideos.filter((v) => matchesAgeSuitability(v, '2-5', parsedExactAge))
          : parsedExactAge
            ? channelVideos.filter((v) => matchesAgeSuitability(v, ageMode, parsedExactAge))
            : channelVideos;

      const ranked = ageChecked
        .map((video, index) => {
          const kwScore = scoreKeywordMatch(video, tokens);
          const topicBonus = hasTopic && matchesSeoTopic(video, topicSlug, { allowTenPlus: true }) ? 2 : 0;
          return { video, index, score: kwScore + topicBonus };
        })
        .sort((a, b) => b.score - a.score || a.index - b.index)
        .map((entry) => entry.video);

      return ranked;
    }

    const agePool = list.filter((v) => matchesAgeSuitability(v, ageMode, parsedExactAge));
    const directMatches = [];
    const topicFallbacks = [];

    for (const v of agePool) {
      const kwScore = scoreKeywordMatch(v, tokens);
      const topicMatch = hasTopic ? matchesSeoTopic(v, topicSlug) : false;
      if (kwScore > 0) {
        directMatches.push({ video: v, score: kwScore + (topicMatch ? 1 : 0) });
      } else if (topicMatch) {
        topicFallbacks.push(v);
      }
    }

    directMatches.sort((a, b) => b.score - a.score);
    const combined = [...directMatches.map((m) => m.video), ...topicFallbacks];

    if (combined.length >= 8) {
      return combined;
    }

    const seenIds = new Set(combined.map((v) => v.id));
    for (const v of agePool) {
      if (!seenIds.has(v.id)) {
        combined.push(v);
        seenIds.add(v.id);
      }
      if (combined.length >= 24) break;
    }
    return combined;
  }

  return list;
}

async function fetchJson(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Failed to load ${path} (${response.status})`);
  }
  return response.json();
}

async function initSeoPage() {
  const appEl = document.getElementById('app');
  if (!appEl) return;

  initPrivacyAnalytics(appEl);

  const rootPrefix = appEl.dataset.rootPrefix || '../../';
  const kind = appEl.dataset.seoKind || 'channel';
  const slug = appEl.dataset.seoSlug || '';
  const channelId = appEl.dataset.channelId || '';
  const topicSlug = appEl.dataset.topicSlug || '';
  const keywordQuery = appEl.dataset.keywordQuery || '';
  const exactAge = appEl.dataset.exactAge ? Number(appEl.dataset.exactAge) : null;
  const ageMode = appEl.dataset.ageMode === '2-5' ? '2-5' : '6-10';

  const brandLogo = document.getElementById('brand-logo');
  const videoGrid = document.getElementById('video-grid');
  const playerModal = document.getElementById('player-modal');
  const reportModal = document.getElementById('report-modal');
  const reportBtn = document.getElementById('report-video-btn');
  const clearDataBtn = document.getElementById('clear-browser-data-btn');
  const clearDataStatus = document.getElementById('clear-data-status');
  const countEl = document.getElementById('seo-video-count');

  if (brandLogo) {
    renderChristmasLogo(brandLogo);
    brandLogo.addEventListener('click', () => {
      closePlayerModal(playerModal);
    });
  }

  if (reportBtn && reportModal) {
    reportBtn.addEventListener('click', () => {
      openReportModal(reportModal, {
        id: reportBtn.dataset.videoId || '',
        title: reportBtn.dataset.videoTitle || 'Safe Video',
        channelName: reportBtn.dataset.channelName || '',
      });
    });
  }

  if (clearDataBtn) {
    clearDataBtn.addEventListener('click', () => {
      try {
        window.localStorage.removeItem('kidstube_prefs_v1');
      } catch {
        // Ignore storage restrictions
      }
      if (clearDataStatus) {
        clearDataStatus.hidden = false;
        clearDataStatus.textContent =
          'Local Kids.tube preferences (child name, exact age, age mode, channel toggles, and PIN hash) have been cleared from this browser.';
      }
    });
  }

  if (!videoGrid) return;

  try {
    const [allowlistData, blocklistData] = await Promise.all([
      fetchJson(`${rootPrefix}data/allowlist.json`),
      fetchJson(`${rootPrefix}data/blocklist.json`),
    ]);

    const channels = Array.isArray(allowlistData?.channels) ? allowlistData.channels : [];
    const allowedChannelIds = new Set(channels.map((ch) => ch.id));
    const normalizedBlocklist = normalizeBlocklist(blocklistData);

    const allVideos = Array.isArray(allowlistData?.videos) ? allowlistData.videos : [];
    const safeVideos = allVideos.filter((v) =>
      isVideoSafe(v, allowedChannelIds, normalizedBlocklist)
    );

    const matchedVideos = filterVideosForSeoPage(safeVideos, {
      kind,
      slug,
      channelId,
      topicSlug,
      ageMode,
      keywordQuery,
      exactAge,
    });

    if (countEl) {
      countEl.textContent = `${matchedVideos.length} safe video${matchedVideos.length === 1 ? '' : 's'}`;
    }

    const gridAgeMode = kind === 'age' ? ageMode : '6-10';
    if (gridAgeMode !== ageMode) {
      appEl.setAttribute('data-age-mode', gridAgeMode);
    }

    renderVideoGrid(videoGrid, {
      videos: matchedVideos,
      ageMode: gridAgeMode,
      onPlay: (video) => {
        trackFunctionalEvent('play');
        openPlayerModal(playerModal, video);
      },
    });
  } catch (err) {
    console.error('[Kids.tube SEO] Failed to load safe catalog:', err);
    videoGrid.innerHTML = '';
    const box = document.createElement('div');
    box.className = 'empty-grid-state';
    const msg = document.createElement('p');
    msg.className = 'empty-grid-text';
    msg.textContent = 'Could not load the safe video catalog right now. Please refresh or visit the home page.';
    box.appendChild(msg);
    videoGrid.appendChild(box);
  }
}

if (typeof document !== 'undefined') {
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initSeoPage);
  } else {
    initSeoPage();
  }
}
