// Made by tools/make_extension.py from jobrunner_apply/fields.js. Change that one, then run the tool.
(() => {
  // List what a person can see and fill in on this page. This only reads; it changes nothing except adding a marker to each field.
  const out = [];
  const deep = (root, q) => { const o = []; for (const e of root.querySelectorAll('*')) { if (e.matches(q)) o.push(e); if (e.shadowRoot) o.push(...deep(e.shadowRoot, q)); } return o; };
  const text = e => (e ? e.innerText || e.textContent || '' : '').replace(/\s+/g, ' ').trim();
  const byIds = (el, name) => (el.getAttribute(name) || '').split(/\s+/).filter(Boolean).map(i => text(el.getRootNode().getElementById(i))).join(' ').trim();
  const forLabel = el => el.id ? text(el.getRootNode().querySelector(`label[for="${CSS.escape(el.id)}"]`)) : '';
  const own = el => byIds(el, 'aria-labelledby') || forLabel(el) || el.getAttribute('aria-label') || text(el.closest('label')) || '';
  const label = el => {
    let t = own(el);
    if (!t) { const host = el.getRootNode().host; t = host ? host.getAttribute('label') || host.getAttribute('aria-label') || '' : ''; }
    const set = el.closest('fieldset');
    if (!t && set && set.querySelectorAll('input,select,textarea').length === 1) t = text(set.querySelector('legend'));
    if (!t) t = el.getAttribute('placeholder') || el.name || '';
    if (el.tagName === 'SELECT' && el.closest('label')) for (const o of el.options) if (o.text.length > 3) t = t.replace(o.text, '');
    return t.replace(/\s+/g, ' ').trim().slice(0, 400);
  };
  const question = el => {   // the question above a set of round buttons
    const box = el.closest('fieldset,[role=radiogroup],[role=group]');
    const names = root => new Set([...root.querySelectorAll('input[type=radio]')].map(x => x.name));
    if (box && names(box).size < 2) { const t = byIds(box, 'aria-labelledby') || text(box.querySelector('legend')) || box.getAttribute('aria-label'); if (t) return t.slice(0, 400); }
    let up = el.parentElement;
    for (let i = 0; i < 6 && up; i++, up = up.parentElement) {
      if (names(up).size > 1) break;   // this box holds another question too
      const before = up.previousElementSibling; if (before && text(before) && !before.querySelector('input,select,textarea')) return text(before).slice(0, 400);
    }
    return '';
  };
  const seen = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none'; };
  // Some sites hide a box from people to catch robots. If a person can't see it, we leave it alone.
  const hidden = el => {
    const r = el.getBoundingClientRect(); if (r.right + scrollX <= 0 || r.bottom + scrollY <= 0 || el.closest('[aria-hidden=true]')) return true;
    for (let e = el; e; e = e.parentElement || e.getRootNode().host) { const s = getComputedStyle(e), b = e.getBoundingClientRect(); if (s.opacity === '0' || (s.overflow !== 'visible' && s.display !== 'contents' && s.display !== 'inline' && (b.width <= 1 || b.height <= 1))) return true; }
    return false;
  };
  const must = (el, l) => !!(el.required || el.getAttribute('aria-required') === 'true' || /\*\s*$/.test(l));
  const heads = deep(document, 'h1,h2,h3,h4,h5,h6,legend,[role=heading]').filter(e => text(e));
  const section = el => { let last = ''; for (const x of heads) if (x.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING) last = text(x).slice(0, 120); return last; };
  const groups = new Map(); let n = 0;
  const mark = el => { const k = 'f' + (n++); el.setAttribute('data-jr', k); return k; };
  for (const el of deep(document, 'input, select, textarea, [role=combobox], button[aria-haspopup=listbox]')) {
    if (['hidden', 'submit', 'button', 'image', 'reset', 'search'].includes(el.type) && !el.matches('[aria-haspopup=listbox]')) continue;
    if (el.closest('header,nav') || el.disabled) continue;
    if (el.type === 'submit' && el.form) continue;   // a button like this sends the form, even when it looks like a list
    if (el.type === 'radio') {
      const box = el.closest('fieldset,[role=radiogroup]'); const key = el.name || box || el;
      const shown = seen(el) || seen(el.closest('label') || el) || seen(el.parentElement || el); if (!shown) continue;
      if (!groups.has(key)) { const q = question(el), g = { label: q, section: '', kind: 'radio', required: false, value: '', options: [], keys: [], key: 'g' + n }; groups.set(key, g); out.push(g); }
      const g = groups.get(key), t = own(el) || el.value; g.options.push(t); g.keys.push(mark(el)); if (el.checked) g.value = t;
      g.required = g.required || must(el, g.label); continue;
    }
    const shown = seen(el) || el.type === 'file' || (el.type === 'checkbox' && seen(el.closest('label') || el.parentElement || el));
    if (!shown) continue;
    if (!['checkbox', 'file'].includes(el.type) && hidden(el)) continue;
    const l = label(el), f = { label: l, section: section(el), required: must(el, l), key: mark(el), options: [] };
    if (el.tagName === 'SELECT') { f.kind = 'select'; const o = el.selectedOptions[0]; f.options = [...el.options].filter(x => x.value !== '' && !x.disabled).map(x => x.text.trim()); f.value = o && o.value !== '' && !o.disabled ? o.text.trim() : ''; }
    else if (el.type === 'checkbox') { f.kind = 'checkbox'; f.value = el.checked ? 'Ticked' : ''; }
    else if (el.type === 'file') { f.kind = 'file'; f.value = [...(el.files || [])].map(x => x.name).join(', '); f.hint = (l + ' ' + el.id + ' ' + el.name + ' ' + text(el.closest('fieldset,section,.field,div[id]')).slice(0, 200)); }
    else if (el.matches('[role=combobox], button[aria-haspopup=listbox]')) { f.kind = 'list'; const v = 'value' in el && el.tagName !== 'BUTTON' ? el.value || text(el.closest('[class*=control]')?.querySelector('[class*=single-value],[class*=singleValue]')) : text(el); f.value = /^(select|choose|please select)\b/i.test(v) || v === l ? '' : v; }
    else if (el.type === 'password') { f.kind = 'password'; f.value = el.value ? '(hidden)' : ''; }
    else { f.kind = 'text'; f.value = el.value || ''; }
    if (el.getAttribute('aria-invalid') === 'true') f.invalid = true;
    out.push(f);
  }
  return out;
})()
