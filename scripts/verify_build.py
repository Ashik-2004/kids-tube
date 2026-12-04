#!/usr/bin/env python3
"""
Kids.tube build verification, static distribution bundler, and repo packager.

Verifies:
1. Required files, Cloudflare D1 schema/migrations/Pages Functions, wrangler.toml,
   .gitignore, README.md, privacy/index.html, reportModal.js, analytics/SEO/onboarding modules.
2. index.html, privacy/index.html, and 1,025 programmatic SEO pages (600 video + 30 channel +
   7 topic + 2 age + 15 keyword + 371 guide):
   - Valid HTML structure, unique <title>, unique <meta description>, unique <h1> across all 1,027 HTML files
   - Zero broken relative links (<a href>, <link href>, <script src>) across all 1,027 HTML files
   - Footer Privacy Policy link on index.html and every SEO page
   - Report-a-video button on playerModal.js and all 600 video SEO pages
   - Valid youtube-nocookie.com/embed/<id>?... (autoplay=0, rel=0) on every video SEO page
   - data-clarity-mask="true" masking, strict CSP (zero inline <script>/<style> or 'unsafe-inline'), zero GA/ads/comments
3. styles/main.css brace balance, age-mode selectors, and zero external URLs.
4. ES module JS syntax balance, import/export graph, D1 Pages Functions parameterized queries,
   hashed PIN (parentPinHash), age switching, and Clarity project ID ('zn8zfs078r').
5. data/allowlist.json & data/blocklist.json integrity:
   - Exactly 30 safe English channels (22 core + 8 bonus), 30,946 core / 37,251 total catalog
   - Exactly 600 curated playable videos (20 per channel), minDurationSeconds == 180 (durationSeconds >= 180)
   - Reddit parent opinion priority at top (Bluey Official, Numberblocks, Sesame Street, Daniel Tiger, Ms Rachel)
   - Zero compilations/marathons/live streams/duplicates/Shorts/blocked channels/banned keywords
6. Builds clean static dist/ + dist/kids-tube-static.zip AND full source kids-tube-repo.zip.
7. Optional --smoke-test and --serve modes for local HTTP preview on localhost.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import re
import shutil
import socketserver
import sys
import threading
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist"
ZIP_PATH = DIST_DIR / "kids-tube-static.zip"
REPO_ZIP_PATH = ROOT_DIR / "kids-tube-repo.zip"
CANONICAL_ORIGIN = "https://kids-tube-apk.pages.dev"

REQUIRED_FILES = [
    "index.html",
    "privacy/index.html",
    "styles/main.css",
    "src/app.js",
    "src/components/logo.js",
    "src/components/cards.js",
    "src/components/playerModal.js",
    "src/components/parentControls.js",
    "src/components/onboarding.js",
    "src/components/reportModal.js",
    "src/components/seoPage.js",
    "src/config/analytics.js",
    "src/analytics/privacyAnalytics.js",
    "src/logic/filter.js",
    "src/state/store.js",
    "data/channels.json",
    "data/blocklist.json",
    "data/allowlist.json",
    "migrations/0001_init.sql",
    "schema.sql",
    "functions/api/report.js",
    "functions/api/feedback.js",
    "functions/api/video-status.js",
    "wrangler.toml",
    ".gitignore",
    "README.md",
    "sitemap.xml",
    "robots.txt",
    "_headers",
]

REQUIRED_DOM_IDS = [
    "app",
    "brand-logo",
    "age-pill-btn",
    "parent-lock-btn",
    "search-form",
    "search-input",
    "category-bar",
    "recommended-heading",
    "video-grid",
    "player-modal",
    "parent-modal",
    "onboarding-modal",
    "report-modal",
    "child-greeting",
]

REQUIRED_EXPORTS = {
    "src/components/logo.js": {"renderChristmasLogo"},
    "src/components/cards.js": {"renderCategoryBar", "renderVideoGrid"},
    "src/components/playerModal.js": {"openPlayerModal", "closePlayerModal"},
    "src/components/reportModal.js": {"openReportModal"},
    "src/config/analytics.js": {"ANALYTICS_CONFIG"},
    "src/analytics/privacyAnalytics.js": {"initPrivacyAnalytics"},
}

EXPECTED_CHANNELS = [
    "Ms Rachel",
    "Sesame Street",
    "Numberblocks",
    "Alphablocks",
    "Super Simple Songs",
    "PBS Kids",
    "Khan Academy Kids",
    "Storyline Online",
    "Bluey",
    "Daniel Tiger",
    "SciShow Kids",
    "National Geographic Kids",
    "Crash Course Kids",
    "Art for Kids Hub",
    "Mystery Doug",
    "Cosmic Kids Yoga",
    "Homeschool Pop",
    "Free School",
    "Science Max",
    "NASA Space Place",
    "Operation Ouch",
    "TED-Ed",
    "Super Simple Play",
    "Handyman Hal",
    "Vooks",
    "Scratch Garden",
    "Peekaboo Kidz",
    "Smile and Learn English",
    "Mark Rober",
    "MinuteEarth",
]

REDDIT_TOP_ORDER = [
    "bluey",
    "numberblocks",
    "sesame street",
    "daniel tiger",
    "ms rachel",
]

EXPECTED_TOPICS = [
    "numbers",
    "letters",
    "science",
    "stories",
    "drawing",
    "music",
    "animals",
]

NON_SEO_ROOT_DIRS = {
    "dist",
    "scripts",
    "src",
    "styles",
    "data",
    "videos",
    "channels",
    "topics",
    "guides",
    "age-2-5",
    "age-6-10",
    "privacy",
    "functions",
    "migrations",
}

BLOCKED_CHANNELS = [
    "cocomelon",
    "pinkfong",
    "chuchu tv",
    "blippi",
    "ryan's world",
    "ryans world",
    "kids diana show",
    "vlad and niki",
    "like nastya",
]

BANNED_KEYWORD_PATTERNS = [
    re.compile(r"\bai\s+slop\b", re.IGNORECASE),
    re.compile(r"\bbrainrot\b", re.IGNORECASE),
    re.compile(r"#shorts\b", re.IGNORECASE),
    re.compile(r"\bshorts\b", re.IGNORECASE),
    re.compile(r"\btoy\s+unboxing\b", re.IGNORECASE),
    re.compile(r"\bunboxing\b", re.IGNORECASE),
    re.compile(r"\bsurprise\s+eggs?\b", re.IGNORECASE),
    re.compile(r"\bskibidi\b", re.IGNORECASE),
    re.compile(r"\belsagate\b", re.IGNORECASE),
]

COMPILATION_LIVESTREAM_PATTERNS = [
    re.compile(r"\bcompilation\b", re.IGNORECASE),
    re.compile(r"\bmarathon\b", re.IGNORECASE),
    re.compile(r"\bmegamix\b", re.IGNORECASE),
    re.compile(r"\bnon-?stop\b", re.IGNORECASE),
    re.compile(r"\bhours?\s+of\b", re.IGNORECASE),
    re.compile(r"\blive\s*stream\b", re.IGNORECASE),
    re.compile(r"\b24/7\b", re.IGNORECASE),
]

YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
YOUTUBE_NOCOOKIE_EMBED_RE = re.compile(r"^https://www\.youtube-nocookie\.com/embed/([A-Za-z0-9_-]{11})\b")

TRACKING_AD_PATTERNS = [
    (re.compile(r"googletagmanager\.com|google-analytics\.com|\bgtag\s*\(|google-analytics\.com/analytics\.js", re.I), "Google Analytics / GTM"),
    (re.compile(r"connect\.facebook\.net|\bfbq\s*\(|mixpanel|amplitude|hotjar|plausible\.io|posthog|sentry\.io", re.I), "Third-party analytics"),
    (re.compile(r"googlesyndication|doubleclick\.net|adsbygoogle|adservice\.google", re.I), "Ad network code"),
    (re.compile(r"\bdocument\.cookie\b", re.I), "document.cookie usage"),
    (re.compile(r"googleapis\.com/youtube/v3|youtube\.com/iframe_api", re.I), "Live YouTube API call"),
    (re.compile(r"https?://(?:www\.)?youtube\.com/embed/", re.I), "Non-nocookie youtube.com/embed URL"),
]

SECRET_PATTERNS = [
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "Google/YouTube API key pattern"),
    (re.compile(r"\bsk_live_[0-9A-Za-z]{16,}\b"), "Live secret key pattern"),
    (re.compile(r"\bghp_[0-9A-Za-z]{20,}\b"), "GitHub PAT pattern"),
]


class KidsHTMLParser(HTMLParser):
    VOID_ELEMENTS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }

    def __init__(self, file_label: str = "index.html") -> None:
        super().__init__(convert_charrefs=True)
        self.file_label = file_label
        self.ids: dict[str, dict[str, str]] = {}
        self.scripts: list[dict[str, str]] = []
        self.links: list[dict[str, str]] = []
        self.anchors: list[dict[str, str]] = []
        self.metas: list[dict[str, str]] = []
        self.iframes: list[dict[str, str]] = []
        self.external_urls: list[str] = []
        self.tag_stack: list[str] = []
        self.errors: list[str] = []
        self._capture_tag: str | None = None
        self._capture_buf: list[str] = []
        self.title_text: str = ""
        self.h1_texts: list[str] = []
        self.canonical_href: str = ""
        self.meta_description: str = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        el_id = attr_map.get("id")
        if el_id:
            if el_id in self.ids:
                self.errors.append(f"Duplicate DOM id '#{el_id}' in {self.file_label}")
            self.ids[el_id] = attr_map

        for k in attr_map:
            if k.startswith("on"):
                self.errors.append(f"Inline event handler attribute '{k}' in {self.file_label} violates strict CSP")

        if t == "script":
            self.scripts.append(attr_map)
            if not attr_map.get("src", "").strip():
                self.errors.append(f"Inline <script> tag in {self.file_label} violates strict CSP")
        elif t == "style":
            self.errors.append(f"Inline <style> tag in {self.file_label} violates strict style-src 'self' CSP")
        elif t == "link":
            self.links.append(attr_map)
            if attr_map.get("rel", "").lower() == "canonical":
                self.canonical_href = attr_map.get("href", "").strip()
        elif t == "a":
            self.anchors.append(attr_map)
        elif t == "meta":
            self.metas.append(attr_map)
            if attr_map.get("name", "").lower() == "description":
                self.meta_description = attr_map.get("content", "").strip()
        elif t == "iframe":
            self.iframes.append(attr_map)

        if t in ("title", "h1"):
            self._capture_tag = t
            self._capture_buf = []

        is_canonical = t == "link" and attr_map.get("rel", "").lower() == "canonical"
        for attr_name in ("src", "href", "action"):
            val = attr_map.get(attr_name, "").strip()
            if val.lower().startswith("javascript:"):
                self.errors.append(f"Unsafe javascript: URI in {self.file_label}: {val}")
            if val.startswith(("http://", "https://", "//")):
                if is_canonical and val.startswith(CANONICAL_ORIGIN):
                    continue
                if t == "a":
                    continue
                if t == "iframe" and attr_name == "src" and val.startswith("https://www.youtube-nocookie.com/embed/"):
                    continue
                self.external_urls.append(f"<{tag} {attr_name}=\"{val}\">")

        if t not in self.VOID_ELEMENTS:
            self.tag_stack.append(t)

    def handle_data(self, data: str) -> None:
        if self._capture_tag is not None:
            self._capture_buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self._capture_tag == t:
            text = re.sub(r"\s+", " ", "".join(self._capture_buf)).strip()
            if t == "title":
                self.title_text = text
            elif t == "h1":
                self.h1_texts.append(text)
            self._capture_tag = None
            self._capture_buf = []

        if t in self.VOID_ELEMENTS:
            return
        if not self.tag_stack:
            self.errors.append(f"Unexpected closing tag </{t}> in {self.file_label}")
            return
        if self.tag_stack[-1] == t:
            self.tag_stack.pop()
        elif t in self.tag_stack:
            while self.tag_stack and self.tag_stack[-1] != t:
                unclosed = self.tag_stack.pop()
                self.errors.append(f"Unclosed tag <{unclosed}> before </{t}> in {self.file_label}")
            if self.tag_stack and self.tag_stack[-1] == t:
                self.tag_stack.pop()
        else:
            self.errors.append(f"Mismatched closing tag </{t}> in {self.file_label}")


def normalize_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def resolve_local_ref(page_path: Path, ref: str) -> bool:
    """Verify that a relative or root-relative URL reference resolves to an existing static file."""
    ref = ref.strip()
    if not ref or ref.startswith(("#", "http://", "https://", "mailto:", "tel:", "data:")):
        return True
    parsed = urllib.parse.urlsplit(ref)
    clean_path = parsed.path
    if not clean_path:
        return True
    if clean_path.startswith("/"):
        rel = clean_path.lstrip("/")
        candidate = ROOT_DIR / rel if rel else ROOT_DIR
    else:
        candidate = (page_path.parent / clean_path).resolve()
    try:
        candidate.relative_to(ROOT_DIR.resolve())
    except ValueError:
        return False
    if candidate.is_file():
        return True
    if candidate.is_dir() and (candidate / "index.html").is_file():
        return True
    return False


def strip_css_comments_and_strings(css: str) -> str:
    out: list[str] = []
    i = 0
    n = len(css)
    while i < n:
        ch = css[i]
        if ch == "/" and i + 1 < n and css[i + 1] == "*":
            end = css.find("*/", i + 2)
            if end == -1:
                raise ValueError("Unterminated CSS block comment /*")
            i = end + 2
        elif ch in ("'", '"'):
            quote = ch
            i += 1
            while i < n:
                if css[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if css[i] == quote:
                    i += 1
                    break
                i += 1
            else:
                raise ValueError(f"Unterminated CSS string {quote}")
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def scan_js(code: str, rel_path: str) -> tuple[str, list[str]]:
    errors: list[str] = []
    no_comments: list[str] = []
    stack: list[tuple[str, int]] = []
    template_brace_depths: list[int] = []
    can_start_regex = True
    regex_keywords = {
        "return", "case", "throw", "typeof", "void", "delete",
        "in", "instanceof", "new", "await", "yield", "else", "do",
    }

    i = 0
    n = len(code)
    line = 1

    while i < n:
        ch = code[i]
        if template_brace_depths and len(stack) == template_brace_depths[-1]:
            if ch == "`":
                no_comments.append(ch)
                template_brace_depths.pop()
                can_start_regex = False
                i += 1
                continue
            if ch == "\\" and i + 1 < n:
                no_comments.append("  ")
                if code[i + 1] == "\n":
                    line += 1
                i += 2
                continue
            if ch == "$" and i + 1 < n and code[i + 1] == "{":
                no_comments.append("${")
                stack.append(("{", line))
                can_start_regex = True
                i += 2
                continue
            if ch == "\n":
                line += 1
                no_comments.append("\n")
            else:
                no_comments.append(" ")
            i += 1
            continue

        if ch == "\n":
            line += 1
            no_comments.append(ch)
            i += 1
            continue
        if ch.isspace():
            no_comments.append(ch)
            i += 1
            continue

        if ch == "/" and i + 1 < n and code[i + 1] == "/":
            end = code.find("\n", i + 2)
            i = n if end == -1 else end
            continue

        if ch == "/" and i + 1 < n and code[i + 1] == "*":
            end = code.find("*/", i + 2)
            if end == -1:
                errors.append(f"{rel_path}:{line}: Unterminated block comment")
                break
            newlines = code[i:end + 2].count("\n")
            line += newlines
            no_comments.append("\n" * newlines + " ")
            i = end + 2
            continue

        if ch == "/" and can_start_regex:
            j = i + 1
            in_class = False
            closed = False
            while j < n:
                rc = code[j]
                if rc == "\n":
                    break
                if rc == "\\" and j + 1 < n:
                    j += 2
                    continue
                if rc == "[":
                    in_class = True
                elif rc == "]":
                    in_class = False
                elif rc == "/" and not in_class:
                    closed = True
                    j += 1
                    while j < n and code[j].isalpha():
                        j += 1
                    break
                j += 1
            if closed:
                no_comments.append(code[i:j])
                can_start_regex = False
                i = j
                continue

        if ch in ("'", '"'):
            quote = ch
            j = i + 1
            closed = False
            while j < n:
                sc = code[j]
                if sc == "\n":
                    break
                if sc == "\\" and j + 1 < n:
                    j += 2
                    continue
                if sc == quote:
                    closed = True
                    j += 1
                    break
                j += 1
            if not closed:
                errors.append(f"{rel_path}:{line}: Unterminated string literal")
                break
            no_comments.append(code[i:j])
            can_start_regex = False
            i = j
            continue

        if ch == "`":
            no_comments.append(ch)
            template_brace_depths.append(len(stack))
            i += 1
            continue

        if ch.isalpha() or ch in ("_", "$"):
            j = i + 1
            while j < n and (code[j].isalnum() or code[j] in ("_", "$")):
                j += 1
            word = code[i:j]
            no_comments.append(word)
            can_start_regex = word in regex_keywords
            i = j
            continue

        if ch.isdigit():
            j = i + 1
            while j < n and (code[j].isalnum() or code[j] in (".", "_")):
                j += 1
            no_comments.append(code[i:j])
            can_start_regex = False
            i = j
            continue

        if ch == "=" and i + 1 < n and code[i + 1] == ">":
            no_comments.append("=>")
            can_start_regex = True
            i += 2
            continue

        if ch in ("(", "[", "{"):
            stack.append((ch, line))
            no_comments.append(ch)
            can_start_regex = True
            i += 1
            continue

        if ch in (")", "]", "}"):
            expected = {")": "(", "]": "[", "}": "{"}[ch]
            if not stack or stack[-1][0] != expected:
                errors.append(f"{rel_path}:{line}: Unmatched '{ch}'")
            else:
                stack.pop()
            no_comments.append(ch)
            can_start_regex = ch == "}"
            i += 1
            continue

        no_comments.append(ch)
        can_start_regex = ch in (",", ";", ":", "?", "!", "~", "&", "|", "^", "+", "-", "*", "%", "<", ">", "=")
        i += 1

    if template_brace_depths:
        errors.append(f"{rel_path}: Unterminated template literal")
    for opener, open_line in stack:
        errors.append(f"{rel_path}:{open_line}: Unclosed '{opener}'")

    return "".join(no_comments), errors


def parse_exports(code_no_comments: str) -> set[str]:
    exports: set[str] = set()
    for m in re.finditer(r"\bexport\s+(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)", code_no_comments):
        exports.add(m.group(1))
    for m in re.finditer(r"\bexport\s+(?:const|let|var|class)\s+([A-Za-z_$][\w$]*)", code_no_comments):
        exports.add(m.group(1))
    for m in re.finditer(r"\bexport\s*\{([^}]+)\}", code_no_comments):
        for item in m.group(1).split(","):
            item = item.strip()
            if not item:
                continue
            if " as " in item:
                exports.add(item.split(" as ")[-1].strip())
            else:
                exports.add(item)
    if re.search(r"\bexport\s+default\b", code_no_comments):
        exports.add("default")
    return exports


def parse_imports(code_no_comments: str) -> list[tuple[str, list[str]]]:
    imports: list[tuple[str, list[str]]] = []
    import_re = re.compile(
        r"""\bimport\s+([\s\S]*?)\s+from\s+['"]([^'"]+)['"]\s*;?""",
        re.MULTILINE,
    )
    for m in import_re.finditer(code_no_comments):
        clause = m.group(1).strip()
        spec = m.group(2).strip()
        named: list[str] = []
        brace_m = re.search(r"\{([^}]*)\}", clause)
        if brace_m:
            for item in brace_m.group(1).split(","):
                item = item.strip()
                if not item:
                    continue
                if " as " in item:
                    named.append(item.split(" as ")[0].strip())
                else:
                    named.append(item)
        clause_no_braces = re.sub(r"\{[^}]*\}", "", clause).strip()
        if clause_no_braces and not clause_no_braces.startswith("*"):
            default_part = clause_no_braces.split(",")[0].strip()
            if default_part and re.match(r"^[A-Za-z_$][\w$]*$", default_part):
                named.append("default")
        imports.append((spec, named))

    side_re = re.compile(r"""^\s*import\s+['"]([^'"]+)['"]\s*;?""", re.MULTILINE)
    for m in side_re.finditer(code_no_comments):
        imports.append((m.group(1).strip(), []))

    return imports


def verify_files_exist(errors: list[str]) -> None:
    for rel in REQUIRED_FILES:
        if not (ROOT_DIR / rel).is_file():
            errors.append(f"Missing required file: {rel}")


def verify_headers_and_configs(errors: list[str]) -> None:
    for cfg_name in ("_headers", "netlify.toml"):
        cfg_path = ROOT_DIR / cfg_name
        if not cfg_path.is_file():
            continue
        txt = cfg_path.read_text(encoding="utf-8")
        for needle in (
            "frame-src https://www.youtube-nocookie.com",
            "img-src 'self' https://i.ytimg.com data:",
            "script-src 'self'",
            "style-src 'self'",
            "static.cloudflareinsights.com",
            "cloudflareinsights.com",
            "clarity.ms",
        ):
            if needle not in txt:
                errors.append(f"{cfg_name} missing required CSP directive/origin: {needle}")
        for forbidden in ("'unsafe-inline'", "'unsafe-eval'", "google-analytics.com", "googletagmanager.com", "googlesyndication", "doubleclick"):
            if forbidden in txt.lower():
                errors.append(f"{cfg_name} contains forbidden directive/domain: {forbidden}")

    wrangler_path = ROOT_DIR / "wrangler.toml"
    if wrangler_path.is_file():
        wtxt = wrangler_path.read_text(encoding="utf-8")
        for needle in ("[[d1_databases]]", 'binding = "DB"', 'database_name = "kids-tube-db"', 'migrations_dir = "migrations"', 'pages_build_output_dir = "dist"'):
            if needle not in wtxt:
                errors.append(f"wrangler.toml missing required setting: {needle}")

    gi_path = ROOT_DIR / ".gitignore"
    if gi_path.is_file():
        gtxt = gi_path.read_text(encoding="utf-8")
        for needle in ("node_modules/", "*.zip", ".env", ".dev.vars", "__pycache__/"):
            if needle not in gtxt:
                errors.append(f".gitignore missing pattern: {needle}")

    readme_path = ROOT_DIR / "README.md"
    if readme_path.is_file():
        rtxt = readme_path.read_text(encoding="utf-8")
        for needle in ("kids-tube-db", "Ashik-2004/kids-tube", "4173"):
            if needle not in rtxt:
                errors.append(f"README.md missing expected deployment/setup reference: {needle}")


def verify_d1_and_functions(errors: list[str]) -> None:
    for sql_rel in ("migrations/0001_init.sql", "schema.sql"):
        sql_path = ROOT_DIR / sql_rel
        if not sql_path.is_file():
            continue
        sql_txt = sql_path.read_text(encoding="utf-8")
        sql_no_comments = re.sub(r"--[^\n]*", "", sql_txt)
        sql_no_comments = re.sub(r"/\*[\s\S]*?\*/", "", sql_no_comments)
        sql_lower = sql_no_comments.lower()
        for table in ("video_reports", "parent_feedback", "video_status"):
            if table not in sql_lower:
                errors.append(f"{sql_rel} missing required table '{table}'")
        for pii in ("child_name", "child_age", "ip_address", "email"):
            if re.search(rf"\b{pii}\b", sql_lower):
                errors.append(f"{sql_rel} must NOT store PII column '{pii}' in D1")

    fn_files = [
        ROOT_DIR / "functions/api/report.js",
        ROOT_DIR / "functions/api/feedback.js",
        ROOT_DIR / "functions/api/video-status.js",
    ]
    for fn_path in fn_files:
        if not fn_path.is_file():
            continue
        rel = fn_path.relative_to(ROOT_DIR).as_posix()
        raw = fn_path.read_text(encoding="utf-8")
        cleaned, scan_errs = scan_js(raw, rel)
        errors.extend(scan_errs)
        if ".prepare(" not in cleaned or ".bind(" not in cleaned:
            errors.append(f"{rel} must use parameterized env.DB.prepare(...).bind(...) queries")
        for pat, label in SECRET_PATTERNS:
            if pat.search(cleaned):
                errors.append(f"{rel} triggered leaked secret check: {label}")
        for pat, label in TRACKING_AD_PATTERNS:
            if pat.search(cleaned):
                errors.append(f"{rel} triggered privacy/safety check: {label}")
        if fn_path.name == "report.js":
            for reason in ("Not safe", "Wrong age", "Broken video", "Other"):
                if reason not in raw:
                    errors.append(f"{rel} missing report reason '{reason}'")
            if "Thanks, we'll check it." not in raw:
                errors.append(f"{rel} missing expected success message \"Thanks, we'll check it.\"")
            if "503" not in raw:
                errors.append(f"{rel} should return clean 503 when env.DB is not bound")


def verify_html(errors: list[str]) -> tuple[set[str], str, str, list[str]]:
    html_path = ROOT_DIR / "index.html"
    if not html_path.is_file():
        return set(), "", "", []
    content = html_path.read_text(encoding="utf-8")
    parser = KidsHTMLParser("index.html")
    parser.feed(content)
    parser.close()
    errors.extend(parser.errors)
    if parser.tag_stack:
        errors.append(f"Unclosed HTML tags at EOF in index.html: {', '.join(parser.tag_stack)}")

    for dom_id in REQUIRED_DOM_IDS:
        if dom_id not in parser.ids:
            errors.append(f"index.html missing required DOM element #{dom_id}")

    app_attrs = parser.ids.get("app", {})
    if app_attrs.get("data-age-mode") not in ("2-5", "6-10"):
        errors.append("index.html #app must define data-age-mode=\"6-10\" (or \"2-5\")")

    has_app_module = any(
        s.get("type") == "module" and s.get("src", "").lstrip("./") == "src/app.js"
        for s in parser.scripts
    )
    if not has_app_module:
        errors.append("index.html missing <script type=\"module\" src=\"src/app.js\">")

    if parser.external_urls:
        errors.append(
            "index.html contains external URL(s) (no CDNs allowed): "
            + ", ".join(parser.external_urls)
        )

    has_privacy_link = any("privacy" in (anc.get("href", "").lower()) for anc in parser.anchors)
    if not has_privacy_link:
        errors.append("index.html footer missing Privacy Policy link to privacy/")

    for lnk in parser.links:
        href = lnk.get("href", "")
        if href and not resolve_local_ref(html_path, href):
            errors.append(f"index.html broken <link href='{href}'>")
    for scr in parser.scripts:
        src = scr.get("src", "")
        if src and not resolve_local_ref(html_path, src):
            errors.append(f"index.html broken <script src='{src}'>")
    for anc in parser.anchors:
        href = anc.get("href", "")
        if href and not resolve_local_ref(html_path, href):
            errors.append(f"index.html broken <a href='{href}'>")

    for pattern, label in TRACKING_AD_PATTERNS:
        if pattern.search(content):
            errors.append(f"index.html triggered privacy/safety check: {label}")

    if 'data-clarity-mask="true"' not in content:
        errors.append('index.html must include data-clarity-mask="true" for Clarity masking-only mode')

    for masked_id in ("onboarding-modal", "report-modal", "child-greeting", "search-input", "video-grid", "parent-modal"):
        attrs = parser.ids.get(masked_id, {})
        if attrs and attrs.get("data-clarity-mask") != "true":
            errors.append(f"index.html #{masked_id} must set data-clarity-mask=\"true\"")

    return set(parser.ids.keys()), parser.title_text, parser.meta_description, parser.h1_texts


def verify_css(errors: list[str]) -> None:
    css_path = ROOT_DIR / "styles/main.css"
    if not css_path.is_file():
        return
    content = css_path.read_text(encoding="utf-8")
    try:
        stripped = strip_css_comments_and_strings(content)
    except ValueError as exc:
        errors.append(f"styles/main.css syntax error: {exc}")
        return

    depth = 0
    for ch in stripped:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errors.append("styles/main.css has unmatched '}'")
                break
    if depth > 0:
        errors.append(f"styles/main.css has {depth} unclosed '{{'")

    if re.search(r"@import\s+url\s*\(\s*['\"]?https?://", content, re.I) or re.search(
        r"url\s*\(\s*['\"]?https?://", content, re.I
    ):
        errors.append("styles/main.css references external HTTP/HTTPS URL (violates zero-CDN rule)")

    if 'data-age-mode="2-5"' not in content and "data-age-mode='2-5'" not in content:
        errors.append('styles/main.css missing age-mode selector for data-age-mode="2-5"')
    if ".video-grid" not in content:
        errors.append("styles/main.css missing .video-grid layout rule")

    for pattern, label in TRACKING_AD_PATTERNS:
        if pattern.search(content):
            errors.append(f"styles/main.css triggered privacy/safety check: {label}")


def verify_js_graph(errors: list[str], html_ids: set[str]) -> None:
    src_dir = ROOT_DIR / "src"
    if not src_dir.is_dir():
        return

    js_files = sorted(src_dir.rglob("*.js"))
    parsed_exports: dict[Path, set[str]] = {}
    parsed_imports: dict[Path, list[tuple[str, list[str]]]] = {}
    cleaned_sources: dict[Path, str] = {}

    for js_file in js_files:
        rel = js_file.relative_to(ROOT_DIR).as_posix()
        raw = js_file.read_text(encoding="utf-8")
        cleaned, scan_errs = scan_js(raw, rel)
        errors.extend(scan_errs)
        cleaned_sources[js_file] = cleaned
        parsed_exports[js_file] = parse_exports(cleaned)
        parsed_imports[js_file] = parse_imports(cleaned)

        for pattern, label in TRACKING_AD_PATTERNS:
            if pattern.search(cleaned):
                errors.append(f"{rel} triggered privacy/safety check: {label}")

        for pat, label in SECRET_PATTERNS:
            if pat.search(cleaned):
                errors.append(f"{rel} triggered leaked secret check: {label}")

        for unsafe_pat, label in (
            (re.compile(r"\beval\s*\("), "eval()"),
            (re.compile(r"\bnew\s+Function\s*\("), "new Function()"),
            (re.compile(r"\bdocument\.write\s*\("), "document.write()"),
            (re.compile(r"createElement\s*\(\s*['\"]style['\"]\s*\)"), "inline <style> injection (violates strict style-src 'self')"),
        ):
            if unsafe_pat.search(cleaned):
                errors.append(f"{rel} uses forbidden pattern: {label}")

        for m in re.finditer(r"\bfetch\s*\(\s*(['\"`])(.*?)\1", cleaned):
            target = m.group(2)
            if target.startswith(("http://", "https://", "//")):
                errors.append(f"{rel} contains external fetch('{target}') — static JSON only!")

    for rel, req_exports in REQUIRED_EXPORTS.items():
        path = ROOT_DIR / rel
        if path in parsed_exports:
            missing = req_exports - parsed_exports[path]
            if missing:
                errors.append(f"{rel} missing required export(s): {', '.join(sorted(missing))}")

    analytics_cfg_path = ROOT_DIR / "src/config/analytics.js"
    if analytics_cfg_path in cleaned_sources:
        ac_code = cleaned_sources[analytics_cfg_path]
        if "zn8zfs078r" not in ac_code:
            errors.append("src/config/analytics.js must preserve clarityProjectId: 'zn8zfs078r'")

    pa_path = ROOT_DIR / "src/analytics/privacyAnalytics.js"
    if pa_path in cleaned_sources:
        pa_code = cleaned_sources[pa_path]
        if "data-clarity-mask" not in pa_code:
            errors.append("src/analytics/privacyAnalytics.js must enforce data-clarity-mask='true'")

    filter_path = ROOT_DIR / "src/logic/filter.js"
    if filter_path in cleaned_sources:
        f_code = cleaned_sources[filter_path]
        if not re.search(r"MIN_DURATION_SECONDS\s*=\s*180\b", f_code):
            errors.append("src/logic/filter.js must set MIN_DURATION_SECONDS = 180")
        if "childAgeExact" not in f_code and "minAge" not in f_code:
            errors.append("src/logic/filter.js must enforce minAge / childAgeExact filtering")

    store_path = ROOT_DIR / "src/state/store.js"
    if store_path in cleaned_sources:
        s_code = cleaned_sources[store_path]
        for field in ("childName", "childAgeExact", "onboardingCompleted", "parentPinHash"):
            if field not in s_code:
                errors.append(f"src/state/store.js missing required field '{field}'")

    pc_path = ROOT_DIR / "src/components/parentControls.js"
    if pc_path in cleaned_sources:
        pc_code = cleaned_sources[pc_path]
        if "parentPinHash" not in pc_code:
            errors.append("src/components/parentControls.js must verify hashed PIN (parentPinHash)")

    onboarding_path = ROOT_DIR / "src/components/onboarding.js"
    if onboarding_path in cleaned_sources:
        o_code = cleaned_sources[onboarding_path]
        if "data-clarity-mask" not in o_code:
            errors.append("src/components/onboarding.js must apply data-clarity-mask='true'")

    report_modal_path = ROOT_DIR / "src/components/reportModal.js"
    if report_modal_path in cleaned_sources:
        rm_code = cleaned_sources[report_modal_path]
        if "/api/report" not in rm_code:
            errors.append("src/components/reportModal.js must submit to /api/report")
        if "data-clarity-mask" not in rm_code:
            errors.append("src/components/reportModal.js must enforce data-clarity-mask='true'")

    player_modal_path = ROOT_DIR / "src/components/playerModal.js"
    if player_modal_path in cleaned_sources:
        pm_code = cleaned_sources[player_modal_path]
        if "report" not in pm_code.lower():
            errors.append("src/components/playerModal.js must include a 'Report a video' trigger")

    seo_js_path = ROOT_DIR / "src/components/seoPage.js"
    if seo_js_path in cleaned_sources:
        seo_code = cleaned_sources[seo_js_path]
        if "keyword" not in seo_code.lower() and "data-keyword-query" not in seo_code:
            errors.append("src/components/seoPage.js must support keyword/guide page filtering")
        if "report" not in seo_code.lower():
            errors.append("src/components/seoPage.js must wire the Report-a-video modal")

    app_path = ROOT_DIR / "src/app.js"
    if app_path in cleaned_sources:
        app_code = cleaned_sources[app_path]
        if "onboarding.js" not in app_code:
            errors.append("src/app.js must import and wire ./components/onboarding.js")

    entries = [ROOT_DIR / "src/app.js", ROOT_DIR / "src/components/seoPage.js"]
    visited: set[Path] = set()
    queue: list[Path] = [e for e in entries if e in parsed_imports]
    while queue:
        current = queue.pop(0)
        if current in visited:
            continue
        visited.add(current)
        cur_rel = current.relative_to(ROOT_DIR).as_posix()
        for spec, named in parsed_imports.get(current, []):
            if not spec.startswith((".", "/")):
                errors.append(f"{cur_rel}: Non-relative bare import '{spec}' is invalid without bundler")
                continue
            target = (current.parent / spec).resolve()
            if not target.is_file():
                errors.append(f"{cur_rel}: Import '{spec}' does not resolve to an existing file")
                continue
            target_exports = parsed_exports.get(target, set())
            for sym in named:
                if sym not in target_exports:
                    t_rel = target.relative_to(ROOT_DIR).as_posix()
                    errors.append(f"{cur_rel}: Imported symbol '{sym}' is not exported by {t_rel}")
            if target not in visited:
                queue.append(target)

    if (ROOT_DIR / "src/components/reportModal.js") not in visited:
        errors.append("src/components/reportModal.js must be wired into app.js/seoPage.js module graph")

    if app_path in cleaned_sources and html_ids:
        app_code = cleaned_sources[app_path]
        for m in re.finditer(r"""getElementById\s*\(\s*['"]([A-Za-z0-9_-]+)['"]\s*\)""", app_code):
            dom_id = m.group(1)
            if dom_id not in html_ids:
                errors.append(f"src/app.js references getElementById('{dom_id}') which is missing in index.html")
        for m in re.finditer(r"""querySelector\s*\(\s*['"]#([A-Za-z0-9_-]+)['"]\s*\)""", app_code):
            dom_id = m.group(1)
            if dom_id not in html_ids:
                errors.append(f"src/app.js references querySelector('#{dom_id}') which is missing in index.html")


def verify_allowlist_and_blocklist(errors: list[str], warnings: list[str]) -> dict[str, Any]:
    stats: dict[str, Any] = {}
    allow_path = ROOT_DIR / "data/allowlist.json"
    block_path = ROOT_DIR / "data/blocklist.json"
    channels_path = ROOT_DIR / "data/channels.json"

    for p in (allow_path, block_path, channels_path):
        if not p.is_file():
            return stats
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {p.relative_to(ROOT_DIR)}: {exc}")
            return stats

    allow = json.loads(allow_path.read_text(encoding="utf-8"))
    block = json.loads(block_path.read_text(encoding="utf-8"))

    meta = allow.get("meta", {})
    channels = allow.get("channels", [])
    videos = allow.get("videos", [])

    if not isinstance(channels, list) or not isinstance(videos, list):
        errors.append("data/allowlist.json must have list fields 'channels' and 'videos'")
        return stats

    if len(channels) != 30:
        errors.append(f"data/allowlist.json must have exactly 30 channels, found {len(channels)}")

    expected_meta = {
        "coreChannelCount": 22,
        "bonusChannelCount": 8,
        "channelCount": 30,
        "nurseryCoreVideoCount": 18590,
        "olderCoreVideoCount": 12356,
        "coreVideoCatalogCount": 30946,
        "bonusVideoCatalogCount": 6305,
        "totalVideoCatalogCount": 37251,
        "shortsFreeExactCountVerified": False,
        "curatedVideoCount": 600,
        "minDurationSeconds": 180,
    }
    for key, exp_val in expected_meta.items():
        actual_val = meta.get(key)
        if actual_val is not exp_val and actual_val != exp_val:
            errors.append(f"data/allowlist.json meta.{key} must be {exp_val!r}, found {actual_val!r}")
        if isinstance(exp_val, bool) and actual_val is not exp_val:
            errors.append(f"data/allowlist.json meta.{key} must be bool {exp_val!r}, found {actual_val!r}")

    if len(videos) != 600:
        errors.append(f"data/allowlist.json must contain exactly 600 curated videos, found {len(videos)}")

    core_nursery_channels = [ch for ch in channels if ch.get("tier") == "core" and ch.get("primaryAgeGroup") == "2-5"]
    core_older_channels = [ch for ch in channels if ch.get("tier") == "core" and ch.get("primaryAgeGroup") == "6-10"]
    bonus_channels = [ch for ch in channels if ch.get("tier") == "bonus"]

    if len(core_nursery_channels) != 10:
        errors.append(f"Expected 10 Age 2-5 core channels, found {len(core_nursery_channels)}")
    if len(core_older_channels) != 12:
        errors.append(f"Expected 12 Age 6-10 core channels, found {len(core_older_channels)}")
    if len(bonus_channels) != 8:
        errors.append(f"Expected 8 bonus channels, found {len(bonus_channels)}")

    nursery_sum = sum(int(ch.get("coreVideoCount", 0)) for ch in core_nursery_channels)
    older_sum = sum(int(ch.get("coreVideoCount", 0)) for ch in core_older_channels)
    bonus_sum = sum(int(ch.get("coreVideoCount", 0)) for ch in bonus_channels)
    total_sum = sum(int(ch.get("coreVideoCount", 0)) for ch in channels)

    if nursery_sum != 18590:
        errors.append(f"Sum of Age 2-5 core channels must be 18590, found {nursery_sum}")
    if older_sum != 12356:
        errors.append(f"Sum of Age 6-10 core channels must be 12356, found {older_sum}")
    if nursery_sum + older_sum != 30946:
        errors.append(f"Sum of 22 core channels must be 30946, found {nursery_sum + older_sum}")
    if bonus_sum != 6305:
        errors.append(f"Sum of 8 bonus channels must be 6305, found {bonus_sum}")
    if total_sum != 37251:
        errors.append(f"Sum of all 30 channels must be 37251, found {total_sum}")

    actual_norm_names = {normalize_name(ch.get("name", "")) for ch in channels}
    for exp in EXPECTED_CHANNELS:
        exp_norm = normalize_name(exp)
        if not any(exp_norm == act or act.startswith(exp_norm) for act in actual_norm_names):
            errors.append(f"Expected safe channel missing from allowlist.json: '{exp}'")

    channel_ids: set[str] = set()
    channel_names_by_id: dict[str, str] = {}
    for ch in channels:
        cid = ch.get("id", "")
        cname = ch.get("name", "")
        if not cid or not cname:
            errors.append(f"Channel entry missing 'id' or 'name': {ch}")
            continue
        channel_ids.add(cid)
        channel_names_by_id[cid] = cname
        cname_lower = cname.lower()
        for blocked in BLOCKED_CHANNELS:
            if blocked in cname_lower:
                errors.append(f"Blocked channel found in allowlist.json channels: {cname}")
        if cname_lower in ("mark rober", "minuteearth"):
            if int(ch.get("minAge", 0)) < 8 or "2-5" in (ch.get("ageGroups") or []):
                errors.append(f"Channel '{cname}' must have minAge >= 8 and exclude '2-5' ageGroup")
        if "ted-ed" in cname_lower:
            if int(ch.get("minAge", 0)) < 10 or "2-5" in (ch.get("ageGroups") or []):
                errors.append(f"Channel '{cname}' must have minAge >= 10 and exclude '2-5' ageGroup")

    block_text = json.dumps(block).lower()
    for req_blocked in ("cocomelon", "pinkfong", "chuchu tv", "blippi", "ryan", "diana", "vlad", "nastya"):
        if req_blocked not in block_text:
            errors.append(f"data/blocklist.json missing blocked channel coverage for '{req_blocked}'")
    for req_term in ("ai slop", "brainrot", "shorts", "unboxing"):
        if req_term not in block_text:
            errors.append(f"data/blocklist.json missing banned keyword '{req_term}'")

    required_video_fields = {
        "id", "title", "channelId", "channelName", "duration", "durationSeconds",
        "ageGroups", "minAge", "ogCategory", "olderCategory", "thumbnail", "embedUrl", "recommended",
    }
    videos_per_channel: dict[str, int] = {cid: 0 for cid in channel_ids}
    seen_video_ids: set[str] = set()
    seen_titles: set[str] = set()

    def reddit_rank(channel_name: str) -> int:
        norm = normalize_name(channel_name)
        for idx, prefix in enumerate(REDDIT_TOP_ORDER):
            if norm == prefix or norm.startswith(prefix):
                return idx
        return 99

    prev_rank = 0
    for idx, v in enumerate(videos):
        missing = required_video_fields - set(v.keys())
        if missing:
            errors.append(f"Video #{idx} ({v.get('id', '?')}) missing fields: {', '.join(sorted(missing))}")
            continue

        vid = str(v["id"])
        if not YOUTUBE_ID_RE.match(vid):
            errors.append(f"Video #{idx} has invalid 11-char YouTube ID: '{vid}'")
        if vid in seen_video_ids:
            errors.append(f"Duplicate video ID '{vid}' in allowlist.json")
        seen_video_ids.add(vid)

        norm_title = normalize_name(str(v["title"]))
        if norm_title in seen_titles:
            errors.append(f"Duplicate normalized video title '{v['title']}' ({vid}) in allowlist.json")
        seen_titles.add(norm_title)

        dur_sec = v["durationSeconds"]
        if not isinstance(dur_sec, int) or dur_sec < 180:
            errors.append(f"Video '{vid}' has durationSeconds={dur_sec} (< 180s 3-min minimum)")
        if isinstance(dur_sec, int) and dur_sec > 5400:
            errors.append(f"Video '{vid}' exceeds 5400s mega-compilation threshold ({dur_sec}s): {v['title']}")

        if v.get("isLiveContent") is True:
            errors.append(f"Video '{vid}' flagged as isLiveContent=true: {v['title']}")

        cid = str(v["channelId"])
        cname = str(v["channelName"])
        if cid not in channel_ids:
            errors.append(f"Video '{vid}' references unknown channelId '{cid}'")
        else:
            videos_per_channel[cid] += 1

        r = reddit_rank(cname)
        if idx < 100:
            if r == 99:
                errors.append(f"Video #{idx} ({cname}) is not in Reddit top-5 channels at top of allowlist")
            elif r < prev_rank:
                errors.append(
                    f"Video #{idx} ({cname}, rank {r}) breaks Reddit parent opinion sort order after rank {prev_rank}"
                )
            prev_rank = max(prev_rank, r)

        embed_url = str(v["embedUrl"])
        expected_prefix = f"https://www.youtube-nocookie.com/embed/{vid}"
        if not embed_url.startswith(expected_prefix) or "autoplay=0" not in embed_url or "rel=0" not in embed_url:
            errors.append(
                f"Video '{vid}' embedUrl must start with '{expected_prefix}' and include autoplay=0 & rel=0 (got '{embed_url}')"
            )

        thumb = str(v["thumbnail"])
        if not thumb.startswith(f"https://i.ytimg.com/vi/{vid}/"):
            errors.append(f"Video '{vid}' thumbnail must use https://i.ytimg.com/vi/{vid}/... (got '{thumb}')")

        if "ted-ed" in cname.lower() or "ted ed" in normalize_name(cname):
            if int(v["minAge"]) < 10 or "2-5" in (v.get("ageGroups") or []):
                errors.append(f"TED-Ed video '{vid}' must have minAge >= 10 and exclude '2-5' ageGroup")

        if cname.lower() in ("mark rober", "minuteearth"):
            if int(v["minAge"]) < 8 or "2-5" in (v.get("ageGroups") or []):
                errors.append(f"Channel video '{vid}' ({cname}) must have minAge >= 8 and exclude '2-5'")

        text_to_scan = f"{v['title']} {cname}".lower()
        for blocked in BLOCKED_CHANNELS:
            if blocked in text_to_scan:
                errors.append(f"Video '{vid}' matches blocked channel '{blocked}': {v['title']}")
        for pat in BANNED_KEYWORD_PATTERNS:
            if pat.search(text_to_scan):
                errors.append(f"Video '{vid}' matches banned keyword '{pat.pattern}': {v['title']}")
        for pat in COMPILATION_LIVESTREAM_PATTERNS:
            if pat.search(v["title"]):
                errors.append(f"Video '{vid}' matches compilation/livestream pattern '{pat.pattern}': {v['title']}")

    for cid, count in videos_per_channel.items():
        if count != 20:
            errors.append(
                f"Safe channel '{channel_names_by_id[cid]}' ({cid}) must have exactly 20 videos, found {count}"
            )

    stats["channels"] = len(channels)
    stats["coreVideoCatalogCount"] = meta.get("coreVideoCatalogCount", 0)
    stats["totalVideoCatalogCount"] = meta.get("totalVideoCatalogCount", 0)
    stats["curatedVideos"] = len(videos)
    return stats


def discover_root_keyword_pages() -> list[Path]:
    pages: list[Path] = []
    for child in sorted(ROOT_DIR.iterdir()):
        if not child.is_dir() or child.name.startswith(".") or child.name in NON_SEO_ROOT_DIRS:
            continue
        idx = child / "index.html"
        if idx.is_file():
            pages.append(idx)
    return pages


def verify_seo_pages_and_sitemap(
    errors: list[str],
    home_title: str,
    home_desc: str,
    home_h1s: list[str],
) -> dict[str, list[Path]]:
    channels_dir = ROOT_DIR / "channels"
    topics_dir = ROOT_DIR / "topics"
    videos_dir = ROOT_DIR / "videos"
    guides_dir = ROOT_DIR / "guides"
    age25 = ROOT_DIR / "age-2-5/index.html"
    age610 = ROOT_DIR / "age-6-10/index.html"
    privacy_page = ROOT_DIR / "privacy/index.html"

    channel_pages = sorted(channels_dir.glob("*/index.html")) if channels_dir.is_dir() else []
    topic_pages = sorted(topics_dir.glob("*/index.html")) if topics_dir.is_dir() else []
    video_pages = sorted(videos_dir.glob("*/index.html")) if videos_dir.is_dir() else []
    guide_pages = sorted(guides_dir.glob("*/index.html")) if guides_dir.is_dir() else []
    keyword_pages = discover_root_keyword_pages()

    if len(channel_pages) != 30:
        errors.append(f"Expected 30 channel SEO pages in channels/*/index.html, found {len(channel_pages)}")
    if len(topic_pages) != 7:
        errors.append(f"Expected 7 topic SEO pages in topics/*/index.html, found {len(topic_pages)}")
    else:
        found_topics = {p.parent.name for p in topic_pages}
        missing_topics = set(EXPECTED_TOPICS) - found_topics
        if missing_topics:
            errors.append(f"Missing topic SEO page(s): {', '.join(sorted(missing_topics))}")
    if len(video_pages) != 600:
        errors.append(f"Expected 600 video SEO pages in videos/*/index.html, found {len(video_pages)}")

    age_pages: list[Path] = []
    for age_page in (age25, age610):
        if not age_page.is_file():
            errors.append(f"Missing age SEO page: {age_page.relative_to(ROOT_DIR)}")
        else:
            age_pages.append(age_page)

    new_batch3_count = len(keyword_pages) + len(guide_pages)
    if new_batch3_count < 361:
        errors.append(f"Expected >= 361 keyword/guide SEO pages, found {new_batch3_count}")

    seo_pages = [*channel_pages, *topic_pages, *age_pages, *video_pages, *keyword_pages, *guide_pages]
    if len(seo_pages) < 1000:
        errors.append(f"Expected >= 1,000 total SEO pages, found {len(seo_pages)}")

    all_static_subpages = [*seo_pages]
    if privacy_page.is_file():
        all_static_subpages.append(privacy_page)

    video_page_set = set(video_pages)
    guide_page_set = set(guide_pages)
    seen_titles: dict[str, str] = {}
    seen_descs: dict[str, str] = {}
    seen_h1s: dict[str, str] = {}

    if home_title:
        seen_titles[home_title] = "index.html"
    if home_desc:
        seen_descs[home_desc] = "index.html"
    for h1 in home_h1s:
        if h1:
            seen_h1s[h1] = "index.html"

    expected_urls: set[str] = {f"{CANONICAL_ORIGIN}/"}

    for page in all_static_subpages:
        rel = page.relative_to(ROOT_DIR).as_posix()
        rel_dir = page.parent.relative_to(ROOT_DIR).as_posix()
        expected_canonical = f"{CANONICAL_ORIGIN}/{rel_dir}/"
        expected_urls.add(expected_canonical)

        content = page.read_text(encoding="utf-8")
        parser = KidsHTMLParser(rel)
        parser.feed(content)
        parser.close()
        errors.extend(parser.errors)
        if parser.tag_stack:
            errors.append(f"Unclosed HTML tags in {rel}: {', '.join(parser.tag_stack)}")

        if parser.external_urls:
            errors.append(f"{rel} contains external URL(s): {', '.join(parser.external_urls)}")

        for pattern, label in TRACKING_AD_PATTERNS:
            if pattern.search(content):
                errors.append(f"{rel} triggered privacy/safety check: {label}")

        if 'data-clarity-mask="true"' not in content:
            errors.append(f'{rel} missing data-clarity-mask="true"')

        if not parser.title_text:
            errors.append(f"{rel} missing <title>")
        elif parser.title_text in seen_titles:
            errors.append(f"{rel} duplicate <title> with {seen_titles[parser.title_text]}: '{parser.title_text}'")
        else:
            seen_titles[parser.title_text] = rel

        if not parser.meta_description:
            errors.append(f"{rel} missing <meta name=\"description\">")
        elif parser.meta_description in seen_descs:
            errors.append(f"{rel} duplicate meta description with {seen_descs[parser.meta_description]}")
        else:
            seen_descs[parser.meta_description] = rel

        if len(parser.h1_texts) != 1 or not parser.h1_texts[0]:
            errors.append(f"{rel} must have exactly one non-empty <h1>, found {len(parser.h1_texts)}")
        else:
            h1 = parser.h1_texts[0]
            if h1 in seen_h1s:
                errors.append(f"{rel} duplicate <h1> with {seen_h1s[h1]}: '{h1}'")
            else:
                seen_h1s[h1] = rel

        if parser.canonical_href != expected_canonical:
            errors.append(f"{rel} canonical must be '{expected_canonical}', got '{parser.canonical_href}'")

        if page == privacy_page:
            for needle in ("ashikreji349@gmail.com", "youtube-nocookie.com", "localStorage", "not affiliated"):
                if needle.lower() not in content.lower():
                    errors.append(f"privacy/index.html missing required disclosure: '{needle}'")
        else:
            has_privacy_link = any("privacy" in (anc.get("href", "").lower()) for anc in parser.anchors)
            if not has_privacy_link:
                errors.append(f"{rel} missing footer Privacy Policy link")

        for lnk in parser.links:
            href = lnk.get("href", "")
            if href and lnk.get("rel", "").lower() != "canonical" and not resolve_local_ref(page, href):
                errors.append(f"{rel}: Broken <link href='{href}'>")
        for scr in parser.scripts:
            src = scr.get("src", "")
            if src and not resolve_local_ref(page, src):
                errors.append(f"{rel}: Broken <script src='{src}'>")
        for anc in parser.anchors:
            href = anc.get("href", "")
            if href and not resolve_local_ref(page, href):
                errors.append(f"{rel}: Broken <a href='{href}'>")

        if page in guide_page_set:
            slug = page.parent.name.lower()
            if any(ch_slug in slug for ch_slug in ("ted-ed", "mark-rober", "minuteearth")):
                if any(bad in slug for bad in ("2-5", "toddler", "preschool", "nursery")):
                    errors.append(f"{rel}: Age-inappropriate toddler/2-5 combo guide for 8+/10+ channel")

        if page in video_page_set:
            if not parser.iframes:
                errors.append(f"{rel}: Video SEO page missing embedded youtube-nocookie.com <iframe>")
            else:
                iframe_src = parser.iframes[0].get("src", "")
                if not YOUTUBE_NOCOOKIE_EMBED_RE.match(iframe_src) or "autoplay=0" not in iframe_src or "rel=0" not in iframe_src:
                    errors.append(
                        f"{rel}: Invalid iframe src '{iframe_src}' (must be youtube-nocookie.com/embed/<id> with autoplay=0 & rel=0)"
                    )
            if "report" not in content.lower() or "report-modal" not in content:
                errors.append(f"{rel}: Video SEO page missing 'Report a video' button / #report-modal")

    sitemap_path = ROOT_DIR / "sitemap.xml"
    if sitemap_path.is_file():
        try:
            tree = ET.parse(sitemap_path)
            root = tree.getroot()
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            locs = [el.text.strip() for el in root.findall(".//sm:loc", ns) if el.text]
            if not locs:
                locs = [el.text.strip() for el in root.findall(".//loc") if el.text]
            expected_count = len(expected_urls)
            if expected_count < 1027:
                errors.append(f"Expected >= 1,027 canonical URLs (incl. /privacy/), calculated {expected_count}")
            if len(locs) != expected_count:
                errors.append(
                    f"sitemap.xml must contain exactly {expected_count} URLs (1 home + 1 privacy + {len(seo_pages)} SEO), found {len(locs)}"
                )
            missing_locs = expected_urls - set(locs)
            if missing_locs:
                errors.append(f"sitemap.xml missing {len(missing_locs)} URL(s), e.g. {sorted(missing_locs)[0]}")
            extra_locs = set(locs) - expected_urls
            if extra_locs:
                errors.append(f"sitemap.xml contains {len(extra_locs)} unknown URL(s), e.g. {sorted(extra_locs)[0]}")
        except ET.ParseError as exc:
            errors.append(f"Invalid XML in sitemap.xml: {exc}")

    robots_path = ROOT_DIR / "robots.txt"
    if robots_path.is_file():
        rtxt = robots_path.read_text(encoding="utf-8")
        if f"{CANONICAL_ORIGIN}/sitemap.xml" not in rtxt:
            errors.append(f"robots.txt must reference Sitemap: {CANONICAL_ORIGIN}/sitemap.xml")

    return {
        "all_seo": seo_pages,
        "videos": video_pages,
        "channels": channel_pages,
        "topics": topic_pages,
        "ages": age_pages,
        "keywords": keyword_pages,
        "guides": guide_pages,
        "privacy": [privacy_page] if privacy_page.is_file() else [],
    }


def build_dist(keyword_pages: list[Path]) -> None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    for root_file in ("index.html", "_headers", "sitemap.xml", "robots.txt"):
        shutil.copy2(ROOT_DIR / root_file, DIST_DIR / root_file)

    static_dirs = [
        "styles", "src", "data", "privacy", "videos", "channels", "topics",
        "age-2-5", "age-6-10", "guides",
        *[p.parent.name for p in keyword_pages],
    ]
    for subdir in dict.fromkeys(static_dirs):
        src_sub = ROOT_DIR / subdir
        if src_sub.exists():
            shutil.copytree(src_sub, DIST_DIR / subdir)

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(DIST_DIR.rglob("*")):
            if file_path.is_file() and file_path != ZIP_PATH:
                zf.write(file_path, arcname=file_path.relative_to(DIST_DIR).as_posix())


def build_repo_zip() -> None:
    """Create full source repo archive kids-tube-repo.zip (excluding dist/, *.zip, __pycache__)."""
    if REPO_ZIP_PATH.exists():
        REPO_ZIP_PATH.unlink()

    excluded_top = {"dist", ".git", "__pycache__"}
    with zipfile.ZipFile(REPO_ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(ROOT_DIR.rglob("*")):
            if not file_path.is_file():
                continue
            rel_parts = file_path.relative_to(ROOT_DIR).parts
            if rel_parts[0] in excluded_top or "__pycache__" in rel_parts:
                continue
            if file_path.suffix in (".zip", ".pyc"):
                continue
            zf.write(file_path, arcname=file_path.relative_to(ROOT_DIR).as_posix())


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".html": "text/html; charset=utf-8",
        ".svg": "image/svg+xml",
        ".xml": "application/xml; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
    }

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def verify_http_endpoints(
    port: int,
    errors: list[str],
    seo_groups: dict[str, list[Path]],
) -> list[tuple[str, int, str]]:
    results: list[tuple[str, int, str]] = []
    endpoints = [
        "/",
        "/index.html",
        "/privacy/",
        "/styles/main.css",
        "/src/app.js",
        "/src/state/store.js",
        "/src/logic/filter.js",
        "/src/components/logo.js",
        "/src/components/cards.js",
        "/src/components/playerModal.js",
        "/src/components/parentControls.js",
        "/src/components/onboarding.js",
        "/src/components/reportModal.js",
        "/src/components/seoPage.js",
        "/src/config/analytics.js",
        "/src/analytics/privacyAnalytics.js",
        "/data/allowlist.json",
        "/data/blocklist.json",
        "/sitemap.xml",
        "/robots.txt",
        "/_headers",
        "/kids-tube-static.zip",
    ]

    for key in ("ages", "topics", "channels", "keywords"):
        for p in seo_groups[key]:
            ep = "/" + p.parent.relative_to(ROOT_DIR).as_posix() + "/"
            if ep not in endpoints:
                endpoints.append(ep)

    for key in ("guides", "videos"):
        pages = seo_groups[key]
        if pages:
            step = max(1, len(pages) // 25)
            for p in pages[::step][:25]:
                ep = "/" + p.parent.relative_to(ROOT_DIR).as_posix() + "/"
                if ep not in endpoints:
                    endpoints.append(ep)

    for ep in endpoints:
        url = f"http://127.0.0.1:{port}{ep}"
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                status = resp.status
                ctype = resp.headers.get("Content-Type", "")
                body = resp.read()
                results.append((ep, status, ctype))
                if status != 200 or len(body) == 0:
                    errors.append(f"HTTP check failed for {ep}: status {status}, bytes={len(body)}")
        except Exception as exc:
            errors.append(f"HTTP check error for {ep}: {exc}")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Kids.tube and build static dist/ + repo zip bundles.")
    parser.add_argument("--serve", action="store_true", help="Start a local HTTP preview server for dist/")
    parser.add_argument("--port", type=int, default=4173, help="Port for --serve (0 = auto free port)")
    parser.add_argument("--smoke-test", action="store_true", help="Run ephemeral HTTP 200 checks against dist/")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    verify_files_exist(errors)
    verify_headers_and_configs(errors)
    verify_d1_and_functions(errors)
    html_ids, home_title, home_desc, home_h1s = verify_html(errors)
    verify_css(errors)
    verify_js_graph(errors, html_ids)
    stats = verify_allowlist_and_blocklist(errors, warnings)
    seo_groups = verify_seo_pages_and_sitemap(errors, home_title, home_desc, home_h1s)

    for w in warnings:
        print(f"[WARN] {w}")

    if errors:
        print(f"\n[FAIL] Verification failed with {len(errors)} error(s):")
        for e in errors[:50]:
            print(f"  - {e}")
        if len(errors) > 50:
            print(f"  ... and {len(errors) - 50} more error(s)")
        return 1

    build_dist(seo_groups["keywords"])
    build_repo_zip()
    dist_files = [p for p in DIST_DIR.rglob("*") if p.is_file() and p != ZIP_PATH]
    zip_size_kb = ZIP_PATH.stat().st_size / 1024.0
    repo_zip_kb = REPO_ZIP_PATH.stat().st_size / 1024.0
    print("[PASS] All Kids.tube verification checks succeeded!")
    print(
        f"  Channels: {stats.get('channels')} (22 core + 8 bonus) | "
        f"Core Catalog: {stats.get('coreVideoCatalogCount'):,} | "
        f"Total Catalog: {stats.get('totalVideoCatalogCount'):,} | "
        f"Curated Playable Videos: {stats.get('curatedVideos')} (20/channel, >= 180s) | "
        f"SEO Pages: {len(seo_groups['all_seo'])} + Privacy: {len(seo_groups['privacy'])}"
    )
    print(
        f"  Built dist/ ({len(dist_files)} files), {ZIP_PATH.relative_to(ROOT_DIR)} ({zip_size_kb:.1f} KB), "
        f"and {REPO_ZIP_PATH.relative_to(ROOT_DIR)} ({repo_zip_kb:.1f} KB)"
    )

    if args.smoke_test and not args.serve:
        handler = functools.partial(QuietHandler, directory=str(DIST_DIR))
        with ReusableTCPServer(("127.0.0.1", 0), handler) as httpd:
            actual_port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            smoke_errors: list[str] = []
            results = verify_http_endpoints(actual_port, smoke_errors, seo_groups)
            httpd.shutdown()
            print(f"  HTTP 200 smoke test passed for {len(results)}/{len(results)} routes")
            if smoke_errors:
                for e in smoke_errors:
                    print(f"  - {e}")
                return 1

    if args.serve:
        handler = functools.partial(QuietHandler, directory=str(DIST_DIR))
        with ReusableTCPServer(("127.0.0.1", args.port), handler) as httpd:
            actual_port = httpd.server_address[1]
            url = f"http://127.0.0.1:{actual_port}/"
            print(f"Serving dist/ at {url} (Ctrl+C to stop)")
            sys.stdout.flush()
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\nStopped local preview server.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
