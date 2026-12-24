'use strict';
const at = id => document.getElementById(id);
const OFF = /(^|\.)(linkedin|indeed|seek|jobstreet|jobsdb)\.[a-z.]+$|^lnkd\.in$|^my\.greenhouse\.(io|com)$/;

function tell(...lines) { at('out').replaceChildren(...lines.map(t => { const p = document.createElement('p'); p.textContent = t; return p; })); }

// This runs inside the page. It types, picks from lists and chooses round buttons. It never presses Submit and never ticks a box.
function put(items) {
  const deep = (root, q) => { let e = root.querySelector(q); if (e) return e; for (const x of root.querySelectorAll('*')) if (x.shadowRoot && (e = deep(x.shadowRoot, q))) return e; return null; };
  const done = [];
  for (const { row, value } of items) {
    const key = row.kind === 'radio' ? row.keys[row.options.indexOf(value)] : row.key, el = deep(document, `[data-jr="${key}"]`);
    if (!el) { done.push(false); continue; }
    if (row.kind === 'radio') { el.click(); done.push(el.checked); continue; }
    const kind = el.tagName === 'SELECT' ? HTMLSelectElement : el.tagName === 'TEXTAREA' ? HTMLTextAreaElement : HTMLInputElement;
    const want = row.kind === 'select' ? [...el.options].find(o => o.text.trim() === value)?.value : value;
    if (want === undefined) { done.push(false); continue; }
    Object.getOwnPropertyDescriptor(kind.prototype, 'value').set.call(el, want);
    for (const name of ['input', 'change', 'blur']) el.dispatchEvent(new Event(name, { bubbles: true }));
    done.push(el.value === want);
  }
  return done;
}

async function fill() {
  const { code } = await chrome.storage.local.get('code'), [port, key] = code.split(':');
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!/^https?:/.test(tab.url || '')) return tell('Open a job form first.');
  if (OFF.test(new URL(tab.url).hostname)) return tell("This site has rules against tools like this one, so we don't touch its pages. Copy your answers from the app instead.");
  const [{ result: rows }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ['fields.js'] });
  if (!rows.length) return tell("We couldn't find any questions here. If the form sits inside another page, open it on its own first.");
  let reply;
  try { reply = await fetch(`http://127.0.0.1:${port}/do/button`, { method: 'POST', headers: { 'X-Key': key }, body: JSON.stringify({ url: tab.url, rows: rows.map(({ label, section, kind, value, options }) => ({ label, section, kind, value: value ? 'yes' : '', options })) }) }); }
  catch { return tell("We can't reach the app. Start jobrunner-apply, then try again."); }
  const plan = await reply.json();
  if (reply.status === 403) { await chrome.storage.local.remove('code'); show(); return tell("That code didn't work. Copy it from the app again."); }
  if (!reply.ok) return tell(plan.error);
  const items = plan.rows.map((p, i) => ({ row: rows[i], value: p.value })).filter(x => x.value);
  const [{ result: done }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: put, args: [items] });
  const filled = done.filter(Boolean).length, left = plan.rows.filter(p => p.state !== 'filled' && p.state !== 'already').length + done.length - filled;
  tell(`Filled in ${filled}. ${left} left for you.`, 'Read the whole form through before you send it. Add your resume file yourself.');
}

async function show() { const { code } = await chrome.storage.local.get('code'); at('setup').hidden = !!code; at('use').hidden = !code; }
at('keep').onclick = async () => { const code = at('code').value.trim(); if (!/^\d+:[\w-]{20,}$/.test(code)) return tell("That doesn't look like the code. Copy it from the app again."); await chrome.storage.local.set({ code }); tell(); show(); };
at('fill').onclick = async () => { at('fill').disabled = true; try { await fill(); } catch { tell("We couldn't read this page. Reload it and try again."); } at('fill').disabled = false; };
show();
