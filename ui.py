#!/usr/bin/env python3
"""Self-contained, mobile-first HTML templates for Sapphire Private Approval Page.

Zero external fonts/CDNs so it renders instantly on mobile over any connection.
"""
from __future__ import annotations


def render_pin_page(base_path: str, error_msg: str = "") -> str:
    err_html = f'<div class="err">{error_msg}</div>' if error_msg else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="referrer" content="no-referrer">
<title>Approval Gate</title>
<style>
  :root {{
    --bg: #0b1020; --card: #121a2f; --border: #24304d;
    --text: #f1f5f9; --muted: #94a3b8; --accent: #38bdf8;
    --danger: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; min-height: 100svh; display: grid; place-items: center; padding: 20px;
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif;
  }}
  .box {{
    width: 100%; max-width: 360px; background: var(--card);
    border: 1px solid var(--border); border-radius: 18px; padding: 28px 22px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.45);
  }}
  h1 {{ margin: 0 0 6px; font-size: 20px; font-weight: 700; letter-spacing: -0.02em; }}
  p {{ margin: 0 0 20px; color: var(--muted); font-size: 14px; line-height: 1.45; }}
  input {{
    width: 100%; font-size: 28px; letter-spacing: 0.35em; text-align: center;
    padding: 14px 12px; border-radius: 12px; border: 1px solid var(--border);
    background: #0b1224; color: var(--text); outline: none; font-weight: 600;
  }}
  input:focus {{ border-color: var(--accent); }}
  button {{
    margin-top: 14px; width: 100%; padding: 14px; font-size: 16px; font-weight: 600;
    border: 0; border-radius: 12px; background: var(--accent); color: #061322; cursor: pointer;
  }}
  button:active {{ transform: scale(0.99); }}
  .err {{
    margin-top: 12px; padding: 10px 12px; border-radius: 10px;
    background: rgba(248,113,113,0.12); border: 1px solid rgba(248,113,113,0.35);
    color: var(--danger); font-size: 13px; text-align: center;
  }}
  .note {{ margin-top: 16px; font-size: 12px; color: var(--muted); text-align: center; }}
</style>
</head>
<body>
  <form class="box" method="POST" action="{base_path}/auth" id="pinForm" autocomplete="off">
    <h1>Sapphire Approval</h1>
    <p>Enter your 6-digit PIN to review drafts. Status changes only &mdash; never sends email.</p>
    <input id="pin" name="pin" type="password" inputmode="numeric" pattern="[0-9]{{6}}"
           maxlength="6" placeholder="••••••" autofocus required autocomplete="one-time-code">
    <button type="submit">Unlock</button>
    {err_html}
    <div class="note">Private link &middot; noindex</div>
  </form>
  <script>
    const inp = document.getElementById('pin');
    const form = document.getElementById('pinForm');
    inp.addEventListener('input', () => {{
      inp.value = inp.value.replace(/\\D/g, '').slice(0, 6);
      if (inp.value.length === 6) form.submit();
    }});
  </script>
</body>
</html>
"""


def render_app_page(base_path: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow, noarchive">
<meta name="referrer" content="no-referrer">
<title>Sapphire Draft Approvals</title>
<style>
  :root {{
    --bg: #f4f6fa; --surface: #ffffff; --surface2: #f8fafc;
    --border: #e2e8f0; --text: #0f172a; --muted: #64748b;
    --green: #059669; --green-bg: #ecfdf5; --green-bd: #a7f3d0;
    --blue: #0284c7; --blue-bg: #f0f9ff; --blue-bd: #bae6fd;
    --red: #dc2626; --red-bg: #fef2f2; --red-bd: #fecaca;
    --amber: #d97706; --amber-bg: #fffbeb; --amber-bd: #fde68a;
    --purple: #7c3aed; --purple-bg: #f5f3ff;
    --slate: #334155;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, sans-serif;
    line-height: 1.45; -webkit-font-smoothing: antialiased;
    padding-bottom: 48px;
  }}
  header {{
    position: sticky; top: 0; z-index: 20;
    background: rgba(255,255,255,0.95); backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border); padding: 10px 14px;
  }}
  .hdr-inner {{
    max-width: 860px; margin: 0 auto; display: flex;
    align-items: center; justify-content: space-between; gap: 10px;
  }}
  .brand {{ font-weight: 800; font-size: 16px; letter-spacing: -0.02em; }}
  .sub {{ font-size: 11px; color: var(--green); font-weight: 600; }}
  .hdr-actions {{ display: flex; gap: 8px; }}
  .icon-btn {{
    border: 1px solid var(--border); background: var(--surface); color: var(--text);
    border-radius: 9px; padding: 7px 11px; font-size: 13px; font-weight: 600; cursor: pointer;
  }}
  main {{ max-width: 860px; margin: 0 auto; padding: 12px 14px; }}
  .stats {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 12px;
  }}
  .stat {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    padding: 10px 8px; text-align: center;
  }}
  .stat .num {{ font-size: 20px; font-weight: 800; line-height: 1.1; }}
  .stat .lbl {{ font-size: 11px; color: var(--muted); font-weight: 600; margin-top: 3px; }}
  .stat.pending .num {{ color: var(--blue); }}
  .stat.approved .num {{ color: var(--green); }}
  .stat.skip .num {{ color: var(--muted); }}
  .stat.sent .num {{ color: var(--purple); }}

  .bar {{
    display: flex; gap: 6px; overflow-x: auto; padding-bottom: 6px; margin-bottom: 8px;
    -webkit-overflow-scrolling: touch; scrollbar-width: none;
  }}
  .bar::-webkit-scrollbar {{ display: none; }}
  .pill {{
    flex: 0 0 auto; border: 1px solid var(--border); background: var(--surface);
    color: var(--slate); border-radius: 999px; padding: 7px 13px;
    font-size: 13px; font-weight: 600; cursor: pointer; white-space: nowrap;
  }}
  .pill.active {{ background: var(--text); color: #fff; border-color: var(--text); }}
  .pill.lane.active {{ background: var(--blue); border-color: var(--blue); color: #fff; }}

  .meta-line {{
    font-size: 12px; color: var(--muted); margin-bottom: 12px;
    display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px;
  }}

  .card {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
    padding: 14px; margin-bottom: 12px; box-shadow: 0 1px 2px rgba(15,23,42,0.04);
  }}
  .card.st-approved {{ border-left: 4px solid var(--green); }}
  .card.st-skip {{ border-left: 4px solid #cbd5e1; opacity: 0.82; }}
  .card.st-sent, .card.st-sent_by_polin {{ border-left: 4px solid var(--purple); }}

  .badges {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 8px; }}
  .badge {{
    font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 6px;
    text-transform: uppercase; letter-spacing: 0.03em;
  }}
  .b-agency {{ background: var(--blue-bg); color: var(--blue); }}
  .b-daily {{ background: #dcfce7; color: #15803d; }}
  .b-linkedin {{ background: #e0f2fe; color: #0077b5; }}
  .b-manufacturer {{ background: #fef3c7; color: #b45309; }}
  .b-job {{ background: var(--purple-bg); color: var(--purple); }}
  .b-gig {{ background: #fce7f3; color: #be185d; }}
  .b-shanghai {{ background: #e0e7ff; color: #4338ca; }}
  .b-mv-ok {{ background: var(--green-bg); color: var(--green); border: 1px solid var(--green-bd); }}
  .b-mv-bad {{ background: var(--red-bg); color: var(--red); border: 1px solid var(--red-bd); }}
  .b-status {{ background: #f1f5f9; color: var(--slate); }}
  .b-status.approved {{ background: var(--green-bg); color: var(--green); }}
  .b-status.skip {{ background: #f1f5f9; color: var(--muted); }}
  .b-status.backup {{ background: var(--amber-bg); color: var(--amber); }}
  .row-id {{ font-size: 11px; color: var(--muted); margin-left: auto; font-family: ui-monospace, SFMono-Regular, monospace; }}

  .company {{ font-size: 18px; font-weight: 800; letter-spacing: -0.02em; margin: 0 0 2px; }}
  .contact {{ font-size: 14px; color: var(--slate); font-weight: 600; }}
  .contact span.title {{ font-weight: 400; color: var(--muted); }}
  .email-row {{
    margin-top: 4px; display: flex; align-items: center; flex-wrap: wrap; gap: 8px;
    font-size: 13px; color: var(--blue); font-family: ui-monospace, SFMono-Regular, monospace;
    word-break: break-all;
  }}
  .copy-btn {{
    font-size: 11px; padding: 2px 7px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--surface2); color: var(--slate); cursor: pointer; font-family: inherit;
  }}
  .links {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
  .elink {{
    font-size: 12px; font-weight: 600; color: var(--blue); text-decoration: none;
    background: var(--blue-bg); border: 1px solid var(--blue-bd);
    padding: 4px 9px; border-radius: 8px;
  }}
  .quote {{
    margin-top: 8px; font-size: 12px; color: var(--muted);
    background: var(--surface2); border-left: 3px solid var(--border);
    padding: 6px 10px; border-radius: 0 8px 8px 0;
  }}

  .email-box {{
    margin-top: 12px; background: var(--surface2); border: 1px solid var(--border);
    border-radius: 10px; overflow: hidden;
  }}
  .subj {{
    padding: 9px 12px; border-bottom: 1px solid var(--border); font-size: 14px; font-weight: 700;
    background: #fff; display: flex; justify-content: space-between; gap: 8px; align-items: baseline;
  }}
  .wc {{ font-size: 11px; font-weight: 500; color: var(--muted); white-space: nowrap; }}
  .body-txt {{
    padding: 12px; margin: 0; white-space: pre-wrap; word-wrap: break-word;
    font-family: inherit; font-size: 14px; line-height: 1.55; color: var(--text);
  }}

  .audit {{ margin-top: 8px; font-size: 12px; color: var(--green); font-weight: 600; }}

  .actions {{
    margin-top: 12px; display: grid; grid-template-columns: 1.4fr 1fr 1fr; gap: 8px;
  }}
  .btn {{
    min-height: 46px; border-radius: 11px; border: 1px solid transparent;
    font-size: 15px; font-weight: 700; cursor: pointer;
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
  }}
  .btn:disabled {{ opacity: 0.45; cursor: not-allowed; }}
  .btn-approve {{ background: var(--green); color: #fff; }}
  .btn-approve:active {{ filter: brightness(0.95); }}
  .btn-edit {{ background: var(--surface); border-color: var(--border); color: var(--text); }}
  .btn-skip {{ background: var(--red-bg); border-color: var(--red-bd); color: var(--red); }}
  .btn-pending {{ background: var(--amber-bg); border-color: var(--amber-bd); color: var(--amber); }}

  .editor {{ margin-top: 12px; display: none; }}
  .editor.open {{ display: block; }}
  .editor label {{ display: block; font-size: 12px; font-weight: 700; color: var(--muted); margin: 8px 0 4px; }}
  .editor input[type="text"], .editor textarea {{
    width: 100%; border: 1px solid var(--border); border-radius: 10px;
    padding: 10px 12px; font-size: 14px; font-family: inherit; background: #fff; color: var(--text);
  }}
  .editor textarea {{ min-height: 220px; line-height: 1.5; resize: vertical; }}
  .ed-actions {{ display: flex; gap: 8px; margin-top: 10px; }}
  .ed-actions .btn {{ flex: 1; }}
  .btn-save {{ background: var(--blue); color: #fff; }}

  .log-card {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
    padding: 14px; margin-bottom: 12px;
  }}
  .log-card h2 {{ margin: 0 0 8px; font-size: 15px; }}
  .log-row {{
    padding: 8px 0; border-top: 1px solid var(--border); font-size: 13px;
    display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px;
  }}
  .log-row:first-of-type {{ border-top: 0; }}
  .empty {{
    text-align: center; padding: 36px 16px; color: var(--muted);
    background: var(--surface); border: 1px dashed var(--border); border-radius: 14px;
    font-size: 14px;
  }}

  #toast {{
    position: fixed; left: 50%; bottom: 20px; transform: translateX(-50%) translateY(20px);
    background: #0f172a; color: #fff; padding: 10px 16px; border-radius: 999px;
    font-size: 13px; font-weight: 600; opacity: 0; pointer-events: none;
    transition: opacity 0.2s, transform 0.2s; z-index: 50; max-width: 92vw; text-align: center;
  }}
  #toast.show {{ opacity: 1; transform: translateX(-50%) translateY(0); }}
</style>
</head>
<body>
<header>
  <div class="hdr-inner">
    <div>
      <div class="brand">Sapphire Approval</div>
      <div class="sub">CSV status only &middot; NEVER sends email</div>
    </div>
    <div class="hdr-actions">
      <button class="icon-btn" id="refreshBtn" type="button">Refresh</button>
      <form method="POST" action="{base_path}/logout" style="margin:0">
        <button class="icon-btn" type="submit">Lock</button>
      </form>
    </div>
  </div>
</header>

<main>
  <div class="stats">
    <div class="stat pending"><div class="num" id="cPending">-</div><div class="lbl">Pending</div></div>
    <div class="stat approved"><div class="num" id="cApproved">-</div><div class="lbl">Approved</div></div>
    <div class="stat skip"><div class="num" id="cSkip">-</div><div class="lbl">Skipped</div></div>
    <div class="stat sent"><div class="num" id="cSentToday">-</div><div class="lbl">Sent Today</div></div>
  </div>

  <div class="bar" id="statusTabs">
    <button class="pill active" data-tab="pending">Pending</button>
    <button class="pill" data-tab="approved">Approved</button>
    <button class="pill" data-tab="skip">Skipped</button>
    <button class="pill" data-tab="all">All Drafts</button>
    <button class="pill" data-tab="sentlog">Sent Log</button>
  </div>

  <div class="bar" id="laneTabs">
    <button class="pill lane active" data-lane="all">All Lanes</button>
    <button class="pill lane" data-lane="daily">Daily List</button>
    <button class="pill lane" data-lane="linkedin">LinkedIn</button>
    <button class="pill lane" data-lane="agency">Agency</button>
    <button class="pill lane" data-lane="manufacturer">Manufacturer</button>
    <button class="pill lane" data-lane="job">Job</button>
    <button class="pill lane" data-lane="gig">Gig</button>
  </div>

  <div class="meta-line">
    <span id="sourceSummary">Loading sources...</span>
    <span id="asOf"></span>
  </div>

  <div id="content"></div>
</main>

<div id="toast"></div>

<script>
const BASE = {base_path!r};
let STATE = null;
let TAB = 'pending';
let LANE = 'all';

function esc(s) {{
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}}

function wordCount(s) {{
  const t = String(s || '').trim();
  return t ? t.split(/\\s+/).length : 0;
}}

let toastTimer = null;
function toast(msg) {{
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), 2600);
}}

async function fetchData() {{
  const btn = document.getElementById('refreshBtn');
  btn.textContent = '...';
  try {{
    const res = await fetch(BASE + '/api/data', {{ credentials: 'same-origin' }});
    if (res.status === 401) {{ location.reload(); return; }}
    if (!res.ok) throw new Error('HTTP ' + res.status);
    STATE = await res.json();
    render();
  }} catch (e) {{
    toast('Load failed: ' + e.message);
  }} finally {{
    btn.textContent = 'Refresh';
  }}
}}

async function doAction(sourceId, rowKey, action, extra) {{
  const payload = Object.assign({{ source_id: sourceId, row_key: rowKey, action }}, extra || {{}});
  const res = await fetch(BASE + '/api/action', {{
    method: 'POST',
    credentials: 'same-origin',
    headers: {{
      'Content-Type': 'application/json',
      'X-Requested-With': 'SapphireApprove'
    }},
    body: JSON.stringify(payload)
  }});
  if (res.status === 401) {{ location.reload(); return null; }}
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || ('HTTP ' + res.status));
  return data;
}}

function renderSentLog() {{
  const sl = STATE.sent_log || {{}};
  const todayItems = [].concat(sl.shanghai_today || [], sl.engine_today || []);
  const recentItems = [].concat(sl.shanghai_recent || [], sl.engine_recent || []);

  let html = '<div class="log-card">';
  html += `<h2>Sent Today (${{esc(sl.today_date || '')}} Asia/Dhaka): ${{todayItems.length}}</h2>`;
  if (!todayItems.length) {{
    html += '<div style="color:#64748b;font-size:13px;">No emails sent today in shanghai_gigs_log.csv or outbox/sent.log.</div>';
  }} else {{
    for (const r of todayItems) {{
      html += `<div class="log-row">
        <div><strong>${{esc(r.company || r.email)}}</strong> &middot; <span style="color:#0284c7">${{esc(r.email)}}</span></div>
        <div><span class="badge b-${{r.channel === 'agency' ? 'agency' : 'shanghai'}}">${{esc(r.channel)}}</span> <span style="color:#64748b">${{esc(r.status)}}</span></div>
      </div>`;
    }}
  }}
  html += '</div>';

  html += '<div class="log-card"><h2>Recent Sent History (Last 10 per log)</h2>';
  if (!recentItems.length) {{
    html += '<div style="color:#64748b;font-size:13px;">No sent history recorded.</div>';
  }} else {{
    recentItems.sort((a, b) => (b.date || '').localeCompare(a.date || ''));
    for (const r of recentItems.slice(0, 20)) {{
      html += `<div class="log-row">
        <div><strong>${{esc(r.company || '(no company)')}}</strong> &middot; <span style="color:#0284c7">${{esc(r.email)}}</span></div>
        <div style="color:#64748b">${{esc(r.date)}} &middot; ${{esc(r.channel)}}</div>
      </div>`;
    }}
  }}
  html += '</div>';
  return html;
}}

function renderCard(d, idx) {{
  const laneClass = ['agency','daily','linkedin','manufacturer','job','gig'].includes(d.lane) ? d.lane : 'shanghai';
  const mvClass = d.mv_ok ? 'b-mv-ok' : 'b-mv-bad';
  const stClass = d.status === 'approved' ? 'approved' : (d.status === 'skip' ? 'skip' : (d.status === 'backup' ? 'backup' : ''));
  const titleHtml = d.contact_title ? ` <span class="title">&mdash; ${{esc(d.contact_title)}}</span>` : '';
  const linksHtml = (d.evidence_urls || []).map(u =>
    `<a class="elink" href="${{esc(u.url)}}" target="_blank" rel="noopener noreferrer">${{esc(u.label)}} &#8599;</a>`
  ).join('');
  const quoteHtml = d.dm_proof_quote ? `<div class="quote">${{esc(d.dm_proof_quote)}}</div>` : '';
  const auditHtml = d.approved_at ? `<div class="audit">Approved by ${{esc(d.approved_by || 'polin_web')}} at ${{esc(d.approved_at)}}</div>` : '';
  const metaExtra = [d.country, d.score ? ('Score ' + d.score) : '', d.source_file].filter(Boolean).join(' · ');
  const keyAttr = `data-idx="${{idx}}"`;

  let buttonsHtml = '';
  if (d.immutable) {{
    buttonsHtml = `<div style="margin-top:10px;font-size:12px;color:#7c3aed;font-weight:700;">Locked: status is ${{esc(d.status)}} ${{d.sent_at ? '(' + esc(d.sent_at) + ')' : ''}}</div>`;
  }} else if (d.status === 'approved' || d.status === 'skip') {{
    buttonsHtml = `<div class="actions">
      <button class="btn btn-pending" data-act="pending" ${{keyAttr}}>Set Pending</button>
      <button class="btn btn-edit" data-act="toggle-edit" ${{keyAttr}}>Edit</button>
      ${{d.status === 'skip'
        ? `<button class="btn btn-approve" data-act="approve" ${{keyAttr}}>Approve</button>`
        : `<button class="btn btn-skip" data-act="skip" ${{keyAttr}}>Skip</button>`}}
    </div>`;
  }} else {{
    buttonsHtml = `<div class="actions">
      <button class="btn btn-approve" data-act="approve" ${{keyAttr}}>Approve</button>
      <button class="btn btn-edit" data-act="toggle-edit" ${{keyAttr}}>Edit</button>
      <button class="btn btn-skip" data-act="skip" ${{keyAttr}}>Skip</button>
    </div>`;
  }}

  return `<article class="card st-${{esc(d.status)}}" id="card-${{idx}}">
    <div class="badges">
      <span class="badge b-${{laneClass}}">${{esc(d.lane)}}</span>
      <span class="badge b-status ${{stClass}}">${{esc(d.status)}}</span>
      <span class="badge ${{mvClass}}">MV: ${{esc(d.mv_result)}}</span>
      <span class="row-id">${{esc(d.row_key)}}</span>
    </div>
    <h3 class="company">${{esc(d.company || '(Unnamed Company)')}}</h3>
    <div class="contact">${{esc(d.contact_name || '(No Contact)')}}${{titleHtml}}</div>
    <div class="email-row">
      ${{d.email ? `<span>${{esc(d.email)}}</span>
      <button type="button" class="copy-btn" data-copy="${{esc(d.email)}}" data-toast="Copied email">Copy Email</button>` : `<span style="color:#0077b5;font-weight:700;">LinkedIn Outreach</span>`}}
      <span style="color:#94a3b8;font-family:inherit;font-size:11px;">${{esc(metaExtra)}}</span>
    </div>
    ${{linksHtml ? `<div class="links">${{linksHtml}}</div>` : ''}}
    ${{quoteHtml}}
    <div class="email-box">
      <div class="subj">
        <span>${{esc(d.subject)}}</span>
        <div style="display:flex;align-items:center;gap:6px;">
          <span class="wc">${{wordCount(d.body)}} words</span>
          <button type="button" class="copy-btn" data-copy="${{esc(d.body)}}" data-toast="Copied message text">Copy Text</button>
        </div>
      </div>
      <pre class="body-txt">${{esc(d.body)}}</pre>
    </div>
    ${{auditHtml}}
    ${{buttonsHtml}}
    <div class="editor" id="ed-${{idx}}">
      <label>Subject</label>
      <input type="text" id="ed-subj-${{idx}}" value="${{esc(d.subject)}}">
      <label>Body (saving keeps draft needing Approve)</label>
      <textarea id="ed-body-${{idx}}">${{esc(d.body)}}</textarea>
      <div class="ed-actions">
        <button type="button" class="btn btn-save" data-act="save-edit" ${{keyAttr}}>Save Edit</button>
        <button type="button" class="btn btn-edit" data-act="cancel-edit" ${{keyAttr}}>Cancel</button>
      </div>
    </div>
  </article>`;
}}

function render() {{
  if (!STATE) return;
  const c = STATE.counts;
  document.getElementById('cPending').textContent = c.pending;
  document.getElementById('cApproved').textContent = c.approved;
  document.getElementById('cSkip').textContent = c.skip;
  document.getElementById('cSentToday').textContent = (STATE.sent_log || {{}}).today_total || 0;

  const srcText = (STATE.sources || []).map(s => `${{s.filename}} (${{s.counts.pending}} pending)`).join(' · ');
  document.getElementById('sourceSummary').textContent = srcText || 'No CSV sources found';
  document.getElementById('asOf').textContent = 'Dhaka ' + (STATE.as_of_dhaka || '');

  document.getElementById('laneTabs').style.display = TAB === 'sentlog' ? 'none' : 'flex';
  const container = document.getElementById('content');

  if (TAB === 'sentlog') {{
    container.innerHTML = renderSentLog();
    return;
  }}

  const list = [];
  STATE.drafts.forEach((d, idx) => {{
    if (LANE !== 'all' && d.lane !== LANE) return;
    if (TAB === 'pending' && !(d.status === 'pending_approval' || d.status === 'backup')) return;
    if (TAB === 'approved' && d.status !== 'approved') return;
    if (TAB === 'skip' && d.status !== 'skip') return;
    list.push({{ d, idx }});
  }});

  if (!list.length) {{
    container.innerHTML = `<div class="empty">No drafts in this view.</div>`;
    return;
  }}
  container.innerHTML = list.map(x => renderCard(x.d, x.idx)).join('');
}}

document.getElementById('statusTabs').addEventListener('click', e => {{
  const b = e.target.closest('button[data-tab]');
  if (!b) return;
  TAB = b.dataset.tab;
  document.querySelectorAll('#statusTabs .pill').forEach(p => p.classList.toggle('active', p === b));
  render();
}});

document.getElementById('laneTabs').addEventListener('click', e => {{
  const b = e.target.closest('button[data-lane]');
  if (!b) return;
  LANE = b.dataset.lane;
  document.querySelectorAll('#laneTabs .pill').forEach(p => p.classList.toggle('active', p === b));
  render();
}});

document.getElementById('refreshBtn').addEventListener('click', fetchData);

document.getElementById('content').addEventListener('click', async e => {{
  const copyBtn = e.target.closest('button[data-copy]');
  if (copyBtn) {{
    try {{
      await navigator.clipboard.writeText(copyBtn.dataset.copy);
      toast(copyBtn.dataset.toast || 'Copied to clipboard');
    }} catch (_) {{ toast('Copy failed'); }}
    return;
  }}

  const btn = e.target.closest('button[data-act]');
  if (!btn || !STATE) return;
  const idx = Number(btn.dataset.idx);
  const act = btn.dataset.act;
  const d = STATE.drafts[idx];
  if (!d) return;

  if (act === 'toggle-edit') {{
    document.getElementById('ed-' + idx).classList.toggle('open');
    return;
  }}
  if (act === 'cancel-edit') {{
    document.getElementById('ed-' + idx).classList.remove('open');
    return;
  }}

  btn.disabled = true;
  try {{
    if (act === 'save-edit') {{
      const subj = document.getElementById('ed-subj-' + idx).value;
      const body = document.getElementById('ed-body-' + idx).value;
      await doAction(d.source_id, d.row_key, 'edit', {{ subject: subj, body }});
      toast('Saved edit (still needs Approve)');
    }} else if (act === 'approve') {{
      await doAction(d.source_id, d.row_key, 'approve');
      toast('Approved in CSV (not sent)');
    }} else if (act === 'skip') {{
      await doAction(d.source_id, d.row_key, 'skip');
      toast('Marked skip in CSV');
    }} else if (act === 'pending') {{
      await doAction(d.source_id, d.row_key, 'pending');
      toast('Reverted to pending_approval');
    }}
    await fetchData();
  }} catch (err) {{
    toast('Error: ' + err.message);
    btn.disabled = false;
  }}
}});

fetchData();
</script>
</body>
</html>
"""
