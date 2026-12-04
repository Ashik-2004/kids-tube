/**
 * Cloudflare Pages Function: POST /api/feedback
 * Stores anonymous parent feedback in Cloudflare D1 (`parent_feedback`).
 *
 * Privacy guarantee:
 * - Zero cookies, zero IP logging, zero child name/age/email/PII accepted or stored.
 * - Parameterized SQL queries only via `env.DB.prepare(...).bind(...)`.
 */

const MAX_BODY_BYTES = 8192;
const MAX_MESSAGE_LENGTH = 1000;
const ALLOWED_CATEGORIES = new Set([
  'Suggestion',
  'Bug',
  'Channel Request',
  'Age Filter',
  'Privacy',
  'Other',
]);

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

function hasForbiddenPii(payload) {
  for (const key of Object.keys(payload)) {
    if (FORBIDDEN_PII_KEYS.has(key.toLowerCase())) {
      return true;
    }
  }
  return false;
}

function sanitizePagePath(rawPath) {
  if (typeof rawPath !== 'string') {
    return '/';
  }
  const clean = rawPath.replace(/[\u0000-\u001F\u007F]/g, '').trim();
  if (!clean.startsWith('/') || clean.startsWith('//')) {
    return '/';
  }
  return clean.slice(0, 200);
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

  const rawCategory = String(payload.category ?? 'Other').trim();
  const category = ALLOWED_CATEGORIES.has(rawCategory) ? rawCategory : 'Other';

  const rawMessage = payload.message;
  if (typeof rawMessage !== 'string') {
    return jsonResponse({ ok: false, error: 'Feedback message is required.' }, 400);
  }

  const message = rawMessage
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '')
    .trim();
  if (!message || message.length > MAX_MESSAGE_LENGTH) {
    return jsonResponse(
      { ok: false, error: `Message must be between 1 and ${MAX_MESSAGE_LENGTH} characters.` },
      400
    );
  }

  const pagePath = sanitizePagePath(payload.pagePath ?? payload.page_path ?? '/');

  if (!env || !env.DB) {
    return jsonResponse({ ok: false, error: 'Database is not configured yet.' }, 503);
  }

  try {
    await env.DB.prepare(
      'INSERT INTO parent_feedback (category, message, page_path) VALUES (?, ?, ?)'
    )
      .bind(category, message, pagePath)
      .run();

    return jsonResponse({ ok: true, message: 'Thanks for your feedback!' }, 201);
  } catch {
    return jsonResponse({ ok: false, error: 'Unable to save feedback right now.' }, 500);
  }
}

export async function onRequest() {
  return jsonResponse({ ok: false, error: 'Method not allowed. Use POST.' }, 405);
}
