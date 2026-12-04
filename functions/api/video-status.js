/**
 * Cloudflare Pages Function: GET /api/video-status
 * Reads public non-PII video availability status from Cloudflare D1 (`video_status`).
 *
 * Privacy guarantee:
 * - Zero cookies, zero IP logging, zero personal data.
 * - Parameterized SQL queries only via `env.DB.prepare(...).bind(...)`.
 */

const YOUTUBE_ID_RE = /^[A-Za-z0-9_-]{11}$/;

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

export async function onRequestGet({ request, env }) {
  const url = new URL(request.url);
  const rawVideoId = url.searchParams.get('videoId') ?? url.searchParams.get('video_id');

  if (rawVideoId !== null) {
    const videoId = rawVideoId.trim();
    if (!YOUTUBE_ID_RE.test(videoId)) {
      return jsonResponse({ ok: false, error: 'Invalid 11-character YouTube videoId.' }, 400);
    }

    if (!env || !env.DB) {
      return jsonResponse({ ok: false, error: 'Database is not configured yet.' }, 503);
    }

    try {
      const row = await env.DB.prepare(
        'SELECT video_id, status, last_checked_at, check_note FROM video_status WHERE video_id = ?'
      )
        .bind(videoId)
        .first();

      return jsonResponse({
        ok: true,
        videoId,
        status: row?.status || 'ok',
        lastCheckedAt: row?.last_checked_at || null,
        checkNote: row?.check_note || '',
      });
    } catch {
      return jsonResponse({ ok: false, error: 'Unable to query video status right now.' }, 500);
    }
  }

  if (!env || !env.DB) {
    return jsonResponse({ ok: false, error: 'Database is not configured yet.' }, 503);
  }

  try {
    const result = await env.DB.prepare(
      "SELECT video_id, status, last_checked_at, check_note FROM video_status WHERE status != 'ok' ORDER BY last_checked_at DESC LIMIT ?"
    )
      .bind(100)
      .all();

    return jsonResponse({
      ok: true,
      items: Array.isArray(result?.results) ? result.results : [],
    });
  } catch {
    return jsonResponse({ ok: false, error: 'Unable to query video statuses right now.' }, 500);
  }
}

export async function onRequest() {
  return jsonResponse({ ok: false, error: 'Method not allowed. Use GET.' }, 405);
}
