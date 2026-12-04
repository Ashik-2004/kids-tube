#!/usr/bin/env python3
"""
Build and verify static data/allowlist.json for Kids.tube (600 curated videos).

Uses ONLY public YouTube channel uploads playlists (UU...), channel /videos &
/playlists pages, public RSS feeds, and the public YouTube oEmbed endpoint at
build time so the web app requires ZERO runtime YouTube API keys.
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CHANNELS_PATH = DATA_DIR / "channels.json"
BLOCKLIST_PATH = DATA_DIR / "blocklist.json"
ALLOWLIST_PATH = DATA_DIR / "allowlist.json"

YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
DURATION_TEXT_RE = re.compile(r"^\d+(?::\d{2}){1,2}$")
NON_LATIN_SCRIPT_RE = re.compile(
    r"[\u0400-\u04FF\u0600-\u06FF\u0900-\u097F\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]"
)
NON_ENGLISH_TITLE_RE = re.compile(
    r"[¿¡]|"
    r"\b(?:qué|cómo|por qué|cuál|cuándo|dónde|para niños|en español|español|"
    r"hora del cuento|lectura en voz alta|canciones infantiles|semana \d+|"
    r"de la semilla|la pintura|el sistema|nebulosa|efecto invernadero)\b",
    re.IGNORECASE,
)

# Reject compilations, marathons, megamixes, multi-hour blocks, and live streams.
COMPILATION_OR_LIVE_RE = re.compile(
    r"\b(?:compilation|compilations|marathon|marathons|megamix|mega\s*mix|"
    r"non-?stop|hours?\s+of|\d+\s*(?:hours?|hrs?)|best\s+of|back\s+to\s+back|"
    r"all\s+episodes|live\s*stream|livestream|24/7|streaming\s+live|live\s+now)\b",
    re.IGNORECASE,
)

# Skip occasional off-topic personal vlogs from otherwise educational channels.
OFF_TOPIC_TITLE_RE = re.compile(
    r"\b(?:early voting|gas station|thanksgiving side dish)\b",
    re.IGNORECASE,
)

MIN_DURATION_SECONDS = 180
MAX_DURATION_SECONDS = 5400
TARGET_VIDEOS_PER_CHANNEL = 20

EXPECTED_CHANNEL_COUNT = 30
EXPECTED_CORE_CHANNEL_COUNT = 22
EXPECTED_BONUS_CHANNEL_COUNT = 8
EXPECTED_NURSERY_CORE_COUNT = 18590
EXPECTED_OLDER_CORE_COUNT = 12356
EXPECTED_CORE_CATALOG_COUNT = 30946
EXPECTED_BONUS_CATALOG_COUNT = 6305
EXPECTED_TOTAL_CATALOG_COUNT = 37251
EXPECTED_CURATED_TOTAL = EXPECTED_CHANNEL_COUNT * TARGET_VIDEOS_PER_CHANNEL  # 600

# Reddit parent opinion priority order (placed at the very top of videos[]).
REDDIT_PRIORITY_ORDER: list[str] = [
    "Bluey Official",
    "Numberblocks",
    "Sesame Street",
    "Daniel Tiger",
    "Ms Rachel",
]

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

# Strictly hand-picked age 10+ educational TED-Ed videos (verified science/history/math, >=180s).
CURATED_TED_ED_VIDEOS: list[dict[str, str]] = [
    {"id": "dkocGur84i8", "ogCategory": "Learning", "olderCategory": "Science"},
    {"id": "aDblEBU41nA", "ogCategory": "Explore", "olderCategory": "History"},
    {"id": "nBVuemyrMgE", "ogCategory": "Explore", "olderCategory": "History"},
    {"id": "8EtdC9Bjubk", "ogCategory": "Learning", "olderCategory": "Science"},
    {"id": "8RPK5KwYhgA", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "NPJ9KZqrl50", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "z3Y-gsBKChc", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "jG7ULeWUfDw", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "I8XaYkRW1tA", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "_gP3aXvNmv8", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "2A1IEBFt6Xg", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "-61qDRPG3to", "ogCategory": "Learning", "olderCategory": "Science"},
    {"id": "krNP8RlDsbw", "ogCategory": "Explore", "olderCategory": "History"},
    {"id": "5jPCAlE0z7I", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "JhxuP0AuRPA", "ogCategory": "Explore", "olderCategory": "History"},
    {"id": "5ljV0Vxu00M", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "FBpBUwlDId0", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "eR5blcjll8o", "ogCategory": "Explore", "olderCategory": "History"},
    {"id": "JDqpcHGfJ2I", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "Q9Vt6NGBVBc", "ogCategory": "Explore", "olderCategory": "History"},
    {"id": "HDt_rTPPh70", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "aob7rM5PV5A", "ogCategory": "Explore", "olderCategory": "History"},
    {"id": "uBwkMc1llmM", "ogCategory": "Explore", "olderCategory": "History"},
    {"id": "8H--GLt3h8I", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "m2BE9GZJJbs", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "qKM4JzToM-A", "ogCategory": "Explore", "olderCategory": "Science"},
    {"id": "dOqqBQ5Ha6Q", "ogCategory": "Explore", "olderCategory": "History"},
]

VALID_OG_CATEGORIES = {"Shows", "Music", "Learning", "Explore"}
VALID_OLDER_CATEGORIES = {"Science", "Drawing", "Stories", "History", "Music"}


def http_get_bytes(url: str, timeout: int = 12, retries: int = 2) -> bytes:
    """Fetch URL bytes with polite retry handling."""
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code in (404, 429):
                raise
            if attempt < retries:
                time.sleep(0.5 * (attempt + 1))
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < retries:
                time.sleep(0.5 * (attempt + 1))
    assert last_err is not None
    raise last_err


def extract_yt_initial_data(html: str) -> dict[str, Any] | None:
    """Extract and parse var ytInitialData JSON safely without regex backtracking."""
    marker = "var ytInitialData = "
    idx = html.find(marker)
    if idx == -1:
        return None
    start = idx + len(marker)
    end = html.find(";</script>", start)
    if end == -1:
        return None
    try:
        return json.loads(html[start:end])
    except json.JSONDecodeError:
        return None


def compile_blocklist_patterns(blocklist: dict[str, Any]) -> tuple[list[str], list[re.Pattern[str]]]:
    """Build normalized blocked channel strings and compiled term regexes."""
    raw_channels = list(blocklist.get("blockedChannels", [])) + list(
        blocklist.get("blockedChannelAliases", [])
    )
    blocked_channels = sorted({c.strip().lower() for c in raw_channels if isinstance(c, str) and c.strip()})

    raw_terms = list(blocklist.get("bannedTerms", []))
    patterns: list[re.Pattern[str]] = []
    for term in raw_terms:
        if not isinstance(term, str) or not term.strip():
            continue
        t = term.strip().lower()
        if t in {"shorts", "#shorts"}:
            patterns.append(re.compile(r"#shorts\b|/shorts/|\bshorts\b", re.IGNORECASE))
        elif re.fullmatch(r"[a-z0-9\s]+", t):
            patterns.append(re.compile(rf"\b{re.escape(t)}\b", re.IGNORECASE))
        else:
            patterns.append(re.compile(re.escape(t), re.IGNORECASE))

    return blocked_channels, patterns


def is_text_blocked(text: str, blocked_channels: list[str], term_patterns: list[re.Pattern[str]]) -> bool:
    """Return True if text contains any blocked channel name, banned term, or /shorts/."""
    lowered = text.lower()
    if "/shorts/" in lowered:
        return True
    for ch in blocked_channels:
        if ch in lowered:
            return True
    for pat in term_patterns:
        if pat.search(text):
            return True
    return False


def is_english_title(title: str) -> bool:
    """Return True if title appears to be in English (no non-Latin or Spanish markers)."""
    if not title:
        return False
    if NON_LATIN_SCRIPT_RE.search(title):
        return False
    if NON_ENGLISH_TITLE_RE.search(title):
        return False
    return True


def is_compilation_or_live(title: str, duration_seconds: int | None = None) -> bool:
    """Return True if title or duration looks like a compilation, marathon, or live stream."""
    if COMPILATION_OR_LIVE_RE.search(title):
        return True
    if duration_seconds is not None and duration_seconds > MAX_DURATION_SECONDS:
        return True
    return False


def normalize_title_key(title: str) -> str:
    """Normalize title for deduplication across playlists."""
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def parse_duration_text(text: str) -> int | None:
    """Convert MM:SS or H:MM:SS text to integer seconds."""
    if not DURATION_TEXT_RE.match(text.strip()):
        return None
    parts = [int(p) for p in text.strip().split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return None


def format_duration(seconds: int) -> str:
    """Format duration in seconds as MM:SS or H:MM:SS."""
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def infer_categories(
    title: str,
    channel: dict[str, Any],
    override_og: str | None = None,
    override_older: str | None = None,
) -> tuple[str, str]:
    """Assign ogCategory and olderCategory using channel defaults and title cues."""
    og = override_og or channel.get("defaultOgCategory", "Learning")
    older = override_older or channel.get("defaultOlderCategory", "Science")
    t = title.lower()

    if not override_older:
        if any(k in t for k in ("how to draw", "draw ", "drawing", "sketch", "origami", "craft", "arts and crafts", "coloring")):
            older = "Drawing"
        elif any(k in t for k in ("song", "songs", "nursery rhyme", "sing along", "sing-along", "lullaby", "music", "carols", "times table")):
            older = "Music"
        elif any(k in t for k in ("history", "ancient", "civilization", "president", "biography", "world war", "mythology", "medieval", "mayflower", "louisiana purchase", "constitution", "social studies", "veterans")):
            older = "History"
        elif any(k in t for k in ("story", "stories", "read aloud", "read-aloud", "storybook", "adventure", "fairy tale", "episode", "full movie", "yoga", "vowels")):
            older = "Stories"
        elif any(k in t for k in ("science", "planet", "space", "nasa", "earth", "animal", "experiment", "physics", "biology", "brain", "body", "volcano", "dinosaur", "solar", "eclipse", "black hole", "measurement", "lightning", "electricity", "platelets", "ears", "weevil")):
            older = "Science"

    if not override_og:
        if any(k in t for k in ("song", "songs", "nursery rhyme", "sing along", "sing-along", "music", "carols")):
            og = "Music"
        elif any(k in t for k in ("how to draw", "learn", "phonics", "counting", "alphabet", "math", "numbers", "lesson", "vowels")):
            og = "Learning"
        elif any(k in t for k in ("space", "planet", "animal", "ocean", "science", "experiment", "nature", "tour", "volcano", "eclipse")):
            og = "Explore"

    if og not in VALID_OG_CATEGORIES:
        og = "Learning"
    if older not in VALID_OLDER_CATEGORIES:
        older = "Science"
    return og, older


def walk_lockup_videos(node: Any) -> list[dict[str, Any]]:
    """Extract videoId, title, and durationSeconds from ytInitialData lockupViewModel nodes."""
    found: list[dict[str, Any]] = []

    def _walk(obj: Any) -> None:
        if isinstance(obj, dict):
            vm = obj.get("lockupViewModel")
            if isinstance(vm, dict):
                vid = vm.get("contentId")
                dur_secs: int | None = None
                overlays = vm.get("contentImage", {}).get("thumbnailViewModel", {}).get("overlays", [])
                for ov in overlays:
                    for badge in ov.get("thumbnailBottomOverlayViewModel", {}).get("badges", []):
                        txt = badge.get("thumbnailBadgeViewModel", {}).get("text")
                        if isinstance(txt, str):
                            parsed = parse_duration_text(txt)
                            if parsed is not None:
                                dur_secs = parsed
                title = (
                    vm.get("metadata", {})
                    .get("lockupMetadataViewModel", {})
                    .get("title", {})
                    .get("content", "")
                )
                if isinstance(vid, str) and YOUTUBE_ID_RE.match(vid) and dur_secs is not None:
                    found.append({"id": vid, "title": str(title).strip(), "durationSeconds": dur_secs})
            for val in obj.values():
                _walk(val)
        elif isinstance(obj, list):
            for item in obj:
                _walk(item)

    _walk(node)
    return found


def fetch_playlist_entries(playlist_id: str) -> list[dict[str, Any]]:
    """Fetch video entries + durations from a YouTube playlist page."""
    url = f"https://www.youtube.com/playlist?list={urllib.parse.quote(playlist_id)}"
    try:
        html = http_get_bytes(url, timeout=15).decode("utf-8", "ignore")
    except Exception:  # noqa: BLE001
        return []
    data = extract_yt_initial_data(html)
    if not data:
        return []
    return walk_lockup_videos(data)


def fetch_channel_videos_tab(channel_id: str) -> list[dict[str, Any]]:
    """Fetch regular long-form videos + durations from the channel /videos page."""
    url = f"https://www.youtube.com/channel/{urllib.parse.quote(channel_id)}/videos"
    try:
        html = http_get_bytes(url, timeout=12).decode("utf-8", "ignore")
    except Exception:  # noqa: BLE001
        return []
    data = extract_yt_initial_data(html)
    if not data:
        return []
    return walk_lockup_videos(data)


def fetch_channel_playlist_ids(channel_id: str, limit: int = 12) -> list[str]:
    """Fetch public playlist IDs from a channel's /playlists tab."""
    url = f"https://www.youtube.com/channel/{urllib.parse.quote(channel_id)}/playlists"
    try:
        html = http_get_bytes(url, timeout=12).decode("utf-8", "ignore")
    except Exception:  # noqa: BLE001
        return []
    pids = list(dict.fromkeys(re.findall(r'"playlistId":"(PL[A-Za-z0-9_-]+)"', html)))
    return pids[:limit]


def fetch_rss_candidates(channel_id: str) -> list[dict[str, str]]:
    """Fetch latest candidate videos from a YouTube channel's public Atom RSS feed."""
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={urllib.parse.quote(channel_id)}"
    try:
        xml_bytes = http_get_bytes(url, timeout=12)
        root = ET.fromstring(xml_bytes)
    except Exception:  # noqa: BLE001
        return []
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
    }
    candidates: list[dict[str, str]] = []
    seen: set[str] = set()
    for entry in root.findall("atom:entry", ns):
        vid_el = entry.find("yt:videoId", ns)
        title_el = entry.find("atom:title", ns)
        link_el = entry.find("atom:link", ns)
        if vid_el is None or not vid_el.text:
            continue
        vid = vid_el.text.strip()
        if not YOUTUBE_ID_RE.match(vid) or vid in seen:
            continue
        href = link_el.attrib.get("href", "") if link_el is not None else ""
        if "/shorts/" in href.lower():
            continue
        title = title_el.text.strip() if title_el is not None and title_el.text else ""
        seen.add(vid)
        candidates.append({"id": vid, "title": title, "href": href})
    return candidates


def verify_video(
    video_id: str,
    duration_seconds: int,
    channel: dict[str, Any],
    blocked_channels: list[str],
    term_patterns: list[re.Pattern[str]],
    seen_title_keys: set[str],
    override_og: str | None = None,
    override_older: str | None = None,
) -> dict[str, Any] | None:
    """Verify video via YouTube oEmbed + duration, compilation, live, English & safety checks."""
    if not YOUTUBE_ID_RE.match(video_id):
        return None
    if duration_seconds < MIN_DURATION_SECONDS or duration_seconds > MAX_DURATION_SECONDS:
        return None

    oembed_url = (
        "https://www.youtube.com/oembed?url="
        + urllib.parse.quote(f"https://www.youtube.com/watch?v={video_id}", safe="")
        + "&format=json"
    )
    try:
        oembed_raw = http_get_bytes(oembed_url, timeout=10, retries=2)
        oembed = json.loads(oembed_raw.decode("utf-8"))
    except Exception:  # noqa: BLE001
        return None

    title = str(oembed.get("title", "")).strip()
    author_name = str(oembed.get("author_name", "")).strip()
    if not is_english_title(title) or OFF_TOPIC_TITLE_RE.search(title):
        return None
    if is_compilation_or_live(title, duration_seconds):
        return None
    if is_text_blocked(f"{title} {author_name}", blocked_channels, term_patterns):
        return None

    title_key = normalize_title_key(title)
    if not title_key or title_key in seen_title_keys:
        return None
    seen_title_keys.add(title_key)

    og_cat, older_cat = infer_categories(title, channel, override_og, override_older)

    return {
        "id": video_id,
        "title": title,
        "channelId": channel["id"],
        "channelName": channel["name"],
        "duration": format_duration(duration_seconds),
        "durationSeconds": duration_seconds,
        "ageGroups": list(channel["ageGroups"]),
        "minAge": int(channel["minAge"]),
        "ogCategory": og_cat,
        "olderCategory": older_cat,
        "thumbnail": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
        "embedUrl": f"https://www.youtube-nocookie.com/embed/{video_id}?autoplay=0&rel=0",
        "recommended": False,
    }


def curate_channel_videos(
    channel: dict[str, Any],
    blocked_channels: list[str],
    term_patterns: list[re.Pattern[str]],
    duration_cache: dict[str, int],
) -> list[dict[str, Any]]:
    """Collect and verify 20 safe 3+ minute non-compilation English videos for one channel."""
    verified: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_title_keys: set[str] = set()

    if channel.get("curatedOnly") and channel["name"] == "TED-Ed":
        uu_entries = fetch_playlist_entries("UU" + channel["id"][2:])
        uu_durations = {e["id"]: e["durationSeconds"] for e in uu_entries}
        for spec in CURATED_TED_ED_VIDEOS:
            vid = spec["id"]
            if vid in seen_ids:
                continue
            seen_ids.add(vid)
            dur = uu_durations.get(vid) or duration_cache.get(vid)
            if dur is None:
                continue
            item = verify_video(
                vid,
                dur,
                channel,
                blocked_channels,
                term_patterns,
                seen_title_keys,
                override_og=spec["ogCategory"],
                override_older=spec["olderCategory"],
            )
            if item is not None:
                verified.append(item)
            if len(verified) >= TARGET_VIDEOS_PER_CHANNEL:
                break
        return verified

    # Gather candidates from /videos tab, UU uploads playlist, and RSS.
    uu_playlist_id = "UU" + channel["id"][2:]
    tab_entries = fetch_channel_videos_tab(channel["id"])
    uu_entries = fetch_playlist_entries(uu_playlist_id)
    rss_entries = fetch_rss_candidates(channel["id"])

    duration_map: dict[str, int] = dict(duration_cache)
    for entry in uu_entries + tab_entries:
        duration_map[entry["id"]] = entry["durationSeconds"]

    merged_candidates: list[dict[str, Any]] = []
    seen_cand: set[str] = set()

    for entry in tab_entries + uu_entries:
        vid = entry["id"]
        if vid not in seen_cand:
            seen_cand.add(vid)
            merged_candidates.append(entry)

    for entry in rss_entries:
        vid = entry["id"]
        if vid not in seen_cand and vid in duration_map:
            seen_cand.add(vid)
            merged_candidates.append(
                {
                    "id": vid,
                    "title": entry["title"],
                    "durationSeconds": duration_map[vid],
                }
            )

    def _try_candidates(cands: list[dict[str, Any]]) -> None:
        for cand in cands:
            if len(verified) >= TARGET_VIDEOS_PER_CHANNEL:
                break
            vid = cand["id"]
            if vid in seen_ids:
                continue
            seen_ids.add(vid)
            dur = cand.get("durationSeconds")
            if dur is None or dur < MIN_DURATION_SECONDS or dur > MAX_DURATION_SECONDS:
                continue
            pre_title = cand.get("title", "")
            if pre_title:
                if not is_english_title(pre_title) or OFF_TOPIC_TITLE_RE.search(pre_title):
                    continue
                if is_compilation_or_live(pre_title, dur):
                    continue
                if is_text_blocked(pre_title, blocked_channels, term_patterns):
                    continue
            item = verify_video(
                vid,
                dur,
                channel,
                blocked_channels,
                term_patterns,
                seen_title_keys,
            )
            if item is not None:
                verified.append(item)

    _try_candidates(merged_candidates)

    # Fallback to channel playlists if we still have fewer than 20 verified videos.
    if len(verified) < TARGET_VIDEOS_PER_CHANNEL:
        playlist_limit = 16 if channel["name"] == "NASA Space Place" else 8
        for pid in fetch_channel_playlist_ids(channel["id"], limit=playlist_limit):
            if len(verified) >= TARGET_VIDEOS_PER_CHANNEL:
                break
            pl_entries = fetch_playlist_entries(pid)
            _try_candidates(pl_entries)

    return verified


def load_existing_duration_cache() -> dict[str, int]:
    """Load previously verified video durations from allowlist.json if present."""
    if not ALLOWLIST_PATH.exists():
        return {}
    try:
        doc = json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
        return {
            v["id"]: int(v["durationSeconds"])
            for v in doc.get("videos", [])
            if isinstance(v, dict)
            and YOUTUBE_ID_RE.match(str(v.get("id", "")))
            and isinstance(v.get("durationSeconds"), int)
        }
    except Exception:  # noqa: BLE001
        return {}


def sort_channels_reddit_first(channels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order channels with Reddit parent favorites first, then remaining channels."""
    priority_index = {name: i for i, name in enumerate(REDDIT_PRIORITY_ORDER)}
    return sorted(
        channels,
        key=lambda ch: (
            0 if ch["name"] in priority_index else 1,
            priority_index.get(ch["name"], 999),
        ),
    )


def validate_output(
    allowlist: dict[str, Any],
    blocked_channels: list[str],
    term_patterns: list[re.Pattern[str]],
) -> None:
    """Strictly verify every invariant on the generated allowlist."""
    channels = allowlist.get("channels", [])
    videos = allowlist.get("videos", [])
    meta = allowlist.get("meta", {})

    assert len(channels) == EXPECTED_CHANNEL_COUNT, f"Expected {EXPECTED_CHANNEL_COUNT} channels, got {len(channels)}"
    core_channels = [ch for ch in channels if ch.get("tier") == "core"]
    bonus_channels = [ch for ch in channels if ch.get("tier") == "bonus"]
    assert len(core_channels) == EXPECTED_CORE_CHANNEL_COUNT
    assert len(bonus_channels) == EXPECTED_BONUS_CHANNEL_COUNT

    nursery_core = sum(int(ch["coreVideoCount"]) for ch in core_channels if ch.get("primaryAgeGroup") == "2-5")
    older_core = sum(int(ch["coreVideoCount"]) for ch in core_channels if ch.get("primaryAgeGroup") == "6-10")
    core_sum = sum(int(ch["coreVideoCount"]) for ch in core_channels)
    bonus_sum = sum(int(ch["coreVideoCount"]) for ch in bonus_channels)
    total_sum = sum(int(ch["coreVideoCount"]) for ch in channels)

    assert nursery_core == EXPECTED_NURSERY_CORE_COUNT, f"nursery_core={nursery_core}"
    assert older_core == EXPECTED_OLDER_CORE_COUNT, f"older_core={older_core}"
    assert core_sum == EXPECTED_CORE_CATALOG_COUNT, f"core_sum={core_sum}"
    assert bonus_sum == EXPECTED_BONUS_CATALOG_COUNT, f"bonus_sum={bonus_sum}"
    assert total_sum == EXPECTED_TOTAL_CATALOG_COUNT, f"total_sum={total_sum}"

    assert meta.get("coreChannelCount") == EXPECTED_CORE_CHANNEL_COUNT
    assert meta.get("bonusChannelCount") == EXPECTED_BONUS_CHANNEL_COUNT
    assert meta.get("channelCount") == EXPECTED_CHANNEL_COUNT
    assert meta.get("nurseryCoreVideoCount") == EXPECTED_NURSERY_CORE_COUNT
    assert meta.get("olderCoreVideoCount") == EXPECTED_OLDER_CORE_COUNT
    assert meta.get("coreVideoCatalogCount") == EXPECTED_CORE_CATALOG_COUNT
    assert meta.get("bonusVideoCatalogCount") == EXPECTED_BONUS_CATALOG_COUNT
    assert meta.get("totalVideoCatalogCount") == EXPECTED_TOTAL_CATALOG_COUNT
    assert meta.get("curatedVideoCount") == EXPECTED_CURATED_TOTAL
    assert meta.get("minDurationSeconds") == MIN_DURATION_SECONDS
    assert meta.get("shortsFreeExactCountVerified") is False

    assert len(videos) == EXPECTED_CURATED_TOTAL, f"Expected {EXPECTED_CURATED_TOTAL} videos, got {len(videos)}"

    # Verify Reddit parent opinion top ordering in videos[].
    expected_top_blocks = [
        videos[i * TARGET_VIDEOS_PER_CHANNEL : (i + 1) * TARGET_VIDEOS_PER_CHANNEL]
        for i in range(len(REDDIT_PRIORITY_ORDER))
    ]
    for expected_name, block in zip(REDDIT_PRIORITY_ORDER, expected_top_blocks):
        assert all(v["channelName"] == expected_name for v in block), (
            f"Top block mismatch for {expected_name}: {[v['channelName'] for v in block[:3]]}"
        )

    allowed_ids = {ch["id"] for ch in channels}
    assert len(allowed_ids) == EXPECTED_CHANNEL_COUNT

    per_channel_counts: dict[str, int] = {cid: 0 for cid in allowed_ids}
    seen_video_ids: set[str] = set()
    seen_title_keys: set[str] = set()

    for v in videos:
        vid = v["id"]
        assert YOUTUBE_ID_RE.match(vid), f"Invalid video ID: {vid}"
        assert vid not in seen_video_ids, f"Duplicate video ID: {vid}"
        seen_video_ids.add(vid)

        tkey = normalize_title_key(v["title"])
        assert tkey not in seen_title_keys, f"Duplicate title: {v['title']}"
        seen_title_keys.add(tkey)

        assert v["channelId"] in allowed_ids, f"Unlisted channelId: {v['channelId']}"
        assert is_english_title(v["title"]), f"Non-English title leaked: {v['title']}"
        assert not is_compilation_or_live(v["title"], v["durationSeconds"]), (
            f"Compilation/marathon/live leaked: {v['title']} ({v['durationSeconds']}s)"
        )
        assert MIN_DURATION_SECONDS <= v["durationSeconds"] <= MAX_DURATION_SECONDS, (
            f"Duration out of bounds: {vid} ({v['durationSeconds']}s)"
        )
        assert v["embedUrl"] == f"https://www.youtube-nocookie.com/embed/{vid}?autoplay=0&rel=0"
        assert v["thumbnail"] == f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        assert v["ogCategory"] in VALID_OG_CATEGORIES
        assert v["olderCategory"] in VALID_OLDER_CATEGORIES
        assert isinstance(v["recommended"], bool)
        assert not is_text_blocked(
            f"{v['title']} {v['channelName']} {v['embedUrl']}",
            blocked_channels,
            term_patterns,
        ), f"Blocked term/channel leaked into video: {v}"

        if v["channelName"] == "TED-Ed":
            assert v["minAge"] == 10
            assert v["ageGroups"] == ["6-10"]
        if v["channelName"] in {"Mark Rober", "MinuteEarth"}:
            assert v["minAge"] == 8
            assert v["ageGroups"] == ["6-10"]

        per_channel_counts[v["channelId"]] += 1

    wrong_counts = {
        ch["name"]: per_channel_counts[ch["id"]]
        for ch in channels
        if per_channel_counts[ch["id"]] != TARGET_VIDEOS_PER_CHANNEL
    }
    assert not wrong_counts, f"Channels not at {TARGET_VIDEOS_PER_CHANNEL} videos: {wrong_counts}"


def main() -> int:
    channels_doc = json.loads(CHANNELS_PATH.read_text(encoding="utf-8"))
    blocklist_doc = json.loads(BLOCKLIST_PATH.read_text(encoding="utf-8"))

    channels: list[dict[str, Any]] = channels_doc["channels"]
    channels_meta: dict[str, Any] = channels_doc["meta"]
    blocked_channels, term_patterns = compile_blocklist_patterns(blocklist_doc)
    duration_cache = load_existing_duration_cache()

    if len(channels) != EXPECTED_CHANNEL_COUNT:
        raise SystemExit(f"Expected {EXPECTED_CHANNEL_COUNT} channels in {CHANNELS_PATH}, found {len(channels)}")

    for ch in channels:
        if is_text_blocked(ch["name"], blocked_channels, term_patterns):
            raise SystemExit(f"Safe channel conflicts with blocklist: {ch['name']}")

    print(f"Fetching & verifying {TARGET_VIDEOS_PER_CHANNEL} videos/channel (>=180s, no compilations) across {len(channels)} channels...", flush=True)
    results_by_id: dict[str, list[dict[str, Any]]] = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        future_map = {
            pool.submit(curate_channel_videos, ch, blocked_channels, term_patterns, duration_cache): ch
            for ch in channels
        }
        for future in concurrent.futures.as_completed(future_map):
            ch = future_map[future]
            vids = future.result()
            results_by_id[ch["id"]] = vids
            print(f"  [OK] {ch['name']:30s} -> {len(vids)} verified videos", flush=True)

    ordered_channels = sort_channels_reddit_first(channels)
    all_videos: list[dict[str, Any]] = []
    for ch in ordered_channels:
        vids = results_by_id.get(ch["id"], [])
        is_reddit_top = ch["name"] in REDDIT_PRIORITY_ORDER
        rec_limit = 4 if is_reddit_top else (1 if ch["name"] == "TED-Ed" else 2)
        for idx, v in enumerate(vids):
            v["recommended"] = idx < rec_limit
            all_videos.append(v)

    allowlist_doc = {
        "meta": {
            "version": "1.2.0",
            "language": "en",
            "catalogAsOf": channels_meta.get("catalogAsOf", "2026-11"),
            "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "channelCount": EXPECTED_CHANNEL_COUNT,
            "coreChannelCount": EXPECTED_CORE_CHANNEL_COUNT,
            "bonusChannelCount": EXPECTED_BONUS_CHANNEL_COUNT,
            "nurseryCoreVideoCount": EXPECTED_NURSERY_CORE_COUNT,
            "olderCoreVideoCount": EXPECTED_OLDER_CORE_COUNT,
            "coreVideoCatalogCount": EXPECTED_CORE_CATALOG_COUNT,
            "bonusVideoCatalogCount": EXPECTED_BONUS_CATALOG_COUNT,
            "totalVideoCatalogCount": EXPECTED_TOTAL_CATALOG_COUNT,
            "shortsFreeExactCountVerified": False,
            "catalogCountNote": channels_meta.get("catalogCountNote", ""),
            "curatedVideoCount": len(all_videos),
            "videosPerChannel": TARGET_VIDEOS_PER_CHANNEL,
            "redditPriorityOrder": REDDIT_PRIORITY_ORDER,
            "embedDomain": "https://www.youtube-nocookie.com",
            "shortsFiltered": True,
            "compilationsFiltered": True,
            "minDurationSeconds": MIN_DURATION_SECONDS,
            "maxDurationSeconds": MAX_DURATION_SECONDS,
        },
        "channels": channels,
        "videos": all_videos,
    }

    validate_output(allowlist_doc, blocked_channels, term_patterns)

    ALLOWLIST_PATH.write_text(json.dumps(allowlist_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"\nWrote {ALLOWLIST_PATH}: {len(channels)} channels, "
        f"{len(all_videos)} verified videos (minDurationSeconds={MIN_DURATION_SECONDS}), "
        f"coreVideoCatalogCount={EXPECTED_CORE_CATALOG_COUNT}, "
        f"totalVideoCatalogCount={EXPECTED_TOTAL_CATALOG_COUNT}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
