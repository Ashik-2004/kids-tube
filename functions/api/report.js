/**
 * Cloudflare Pages Function: POST /api/report
 * Stores anonymous parent video reports in Cloudflare D1 (`video_reports`)
 * and flags broken videos in `video_status`.
 *
 * Privacy guarantee:
 * - Zero cookies, zero IP logging, zero child name/age/email/PII accepted or stored.
 * - Parameterized SQL queries only via `env.DB.prepare(...).bind(...)`.
 */

const YOUTUBE_ID_RE = /^[A-Za-z0-9_-]{11}$/;
const ALLOWED_REASONS = new Set(['Not safe', 'Wrong age', 'Broken video', 'Other']);
const MAX_BODY_BYTES = 8192;
const MAX_NOTE_LENGTH = 500;

const FORBIDDEN_PII_KEYS = new Set([
  'childname',
  'child_name',
  'childage',
  'child_age',
  'childageexact',
  'child_age_exact',
  'email',
  'e_mail',
  'phone',
  'phonenumber',
  'phone_number',
  'ip',
  'ipaddress',
  'ip_address',
  'cookie',
  'cookies',
  'password',
  'passwd',
  'secret',
  'address',
  'street',
  'firstname',
  'first_name',
  'lastname',
  'last_name',
  'fullname',
  'full_name',
  'userid',
  'user_id',
  'username',
  'user_name',
]);

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
    },
  });
}

function sanitizeText(value, maxLen) {
  if (typeof value !== 'string') {
    return '';
  }
  return value
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '')
    .trim()
    .slice(0, maxLen);
}

function hasForbiddenPii(payload) {
  for (const key of Object.keys(payload)) {
    if (FORBIDDEN_PII_KEYS.has(key.toLowerCase())) {
      return true;
    }
  }
  return false;
}

export async function onRequestPost({ request, env }) {
  let rawText = '';
  try {
    rawText = await request.text();
  } catch {
    return jsonResponse({ ok: false, error: 'Unable to read request body.' }, 400);
  }

  if (!rawText || rawText.length > MAX_BODY_BYTES) {
    return jsonResponse({ ok: false, error: 'Invalid or oversized request body.' }, 400);
  }

  let payload;
  try {
    payload = JSON.parse(rawText);
  } catch {
    return jsonResponse({ ok: false, error: 'Invalid JSON payload.' }, 400);
  }

  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    return jsonResponse({ ok: false, error: 'Request payload must be a JSON object.' }, 400);
  }

  if (hasForbiddenPii(payload)) {
    return jsonResponse({ ok: false, error: 'Personal information is not accepted.' }, 400);
  }

  const videoId = String(payload.videoId ?? payload.video_id ?? '').trim();
  if (!YOUTUBE_ID_RE.test(videoId)) {
    return jsonResponse({ ok: false, error: 'A valid 11-character YouTube videoId is required.' }, 400);
  }

  const reason = String(payload.reason ?? '').trim();
  if (!ALLOWED_REASONS.has(reason)) {
    return jsonResponse(
      { ok: false, error: 'Reason must be one of: Not safe, Wrong age, Broken video, Other.' },
      400
    );
  }

  const rawNote = payload.parentNote ?? payload.parent_note ?? '';
  if (rawNote !== null && rawNote !== undefined && typeof rawNote !== 'string') {
    return jsonResponse({ ok: false, error: 'parentNote must be a string.' }, 400);
  }

  const normalizedNote =
    typeof rawNote === 'string'
      ? rawNote.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '').trim()
      : '';
  if (normalizedNote.length > MAX_NOTE_LENGTH) {
    return jsonResponse(
      { ok: false, error: `parentNote must be ${MAX_NOTE_LENGTH} characters or fewer.` },
      400
    );
  }

  const videoTitle = sanitizeText(payload.videoTitle ?? payload.video_title ?? '', 200);
  const channelName = sanitizeText(payload.channelName ?? payload.channel_name ?? '', 120);

  if (!env || !env.DB) {
    return jsonResponse({ ok: false, error: 'Database is not configured yet.' }, 503);
  }

  try {
    const statements = [
      env.DB.prepare(
        'INSERT INTO video_reports (video_id, video_title, channel_name, reason, parent_note, status) VALUES (?, ?, ?, ?, ?, ?)'
      ).bind(videoId, videoTitle, channelName, reason, normalizedNote, 'open'),
    ];

    if (reason === 'Broken video') {
      const checkNote = normalizedNote || 'Flagged via parent report form';
      statements.push(
        env.DB.prepare(
          "INSERT INTO video_status (video_id, status, last_checked_at, check_note) VALUES (?, 'reported_broken', datetime('now'), ?) ON CONFLICT(video_id) DO UPDATE SET status = 'reported_broken', last_checked_at = datetime('now'), check_note = excluded.check_note"
        ).bind(videoId, checkNote)
      );
    }

    await env.DB.batch(statements);
    return jsonResponse({ ok: true, message: "Thanks, we'll check it." }, 201);
  } catch {
    return jsonResponse({ ok: false, error: 'Unable to save report right now.' }, 500);
  }
}

export async function onRequest() {
  return jsonResponse({ ok: false, error: 'Method not allowed. Use POST.' }, 405);
}
