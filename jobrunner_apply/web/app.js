'use strict';
const token = document.querySelector('meta[name=token]').content;
const main = document.getElementById('main');
const S = { profile: null, common: [], countries: [], folder: '', step: 'resume', version: '', job: { company: '', role: '', url: '', ad: '', person: '', why: '', picks: [], text: '', letter: '', resume: '', found: '' }, found: null, form: null };

// ---- small helpers. Text always goes in as text, never as HTML, so nothing in a resume or a job ad can run.
function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k in e && k !== 'list') e[k] = v; else if (v !== false && v != null) e.setAttribute(k, v);
  }
  e.append(...kids.flat(3).filter(x => x != null && x !== false).map(tr));
  return e;
}
function put(e, ...kids) { e.replaceChildren(...kids.flat(4).filter(x => x != null && x !== false).map(tr)); }
// ---- other languages. A language file pairs each English sentence with its translation; anything missing stays in English.
let lang = {}; const tr = t => typeof t === 'string' && lang[t] || t;
const pic = code => { const t = document.createElement('template'); t.innerHTML = code; return t.content.firstChild; };
let hide;
function say(text, bad) { const t = document.getElementById('toast'); t.textContent = tr(text); t.className = 'show' + (bad ? ' bad' : ''); clearTimeout(hide); hide = setTimeout(() => { t.className = ''; }, bad ? 9000 : 3500); }
async function ask(what, data) {
  let r, out;
  try { r = await fetch('/do/' + what, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Token': token }, body: JSON.stringify(data || {}) }); out = await r.json(); }
  catch { throw new Error("We can't reach the app. Check that its window is still open, then reload this page."); }
  if (!r.ok) throw new Error(out.error);
  if (out.profile) { S.profile = out.profile; S.version = out.resume_version; }
  return out;
}
const busy = (words, work) => async e => {
  const b = e.currentTarget, was = b.textContent; b.disabled = true; b.textContent = words;
  try { await work(e); } catch (error) { say(error.message, true); } finally { b.disabled = false; b.textContent = was; }
};
const save = async data => { try { await ask('save', data); } catch (e) { say(e.message, true); } };
const field = (label, obj, key, more = {}) => h('label', { className: 'f' }, label, more.hint && h('small', {}, more.hint),
  h(more.big ? 'textarea' : 'input', { type: more.big ? undefined : 'text', value: obj[key] || '', placeholder: more.eg ? 'For example: ' + more.eg : '', oninput: e => { obj[key] = e.target.value; }, onchange: () => more.save && more.save() }));
const choose = (name, options, value, set) => h('div', { className: 'pick' }, options.map(([v, t]) => h('label', {}, h('input', { type: 'radio', name, checked: v === value, onchange: () => set(v) }), t)));
async function download(name) {
  const f = await ask('file', { name }), bytes = Uint8Array.from(atob(f.file), c => c.charCodeAt(0));
  const a = h('a', { href: URL.createObjectURL(new Blob([bytes])), download: f.name }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
const files = names => names.map(n => h('button', { className: 'btn', onclick: busy('Saving\u2026', () => download(n)) }, n.endsWith('.pdf') ? 'Save the PDF' : 'Save the Word file'));

// ---- steps
const STEPS = [['resume', 'Your resume'], ['check', 'Check it'], ['questions', 'Common questions'], ['wants', 'What you want'], ['practice', 'Practise'], ['jobs', 'Apply'], ['sites', 'Job sites']];
const has = () => S.profile.jobs.length || S.profile.skills.length || S.profile.contact.name;
function open(step) { return !['questions', 'wants', 'practice', 'jobs', 'sites'].includes(step) ? (step !== 'check' || has()) : S.profile.confirmed; }
function go(step) {
  S.step = step; const p = S.profile, done = { resume: has(), check: p.confirmed, questions: Object.values(p.common).some(Boolean) || p.work_countries.length, wants: p.wants.titles };
  put(document.getElementById('steps'), ...STEPS.map(([k, t]) => h('button', { onclick: () => go(k), disabled: !open(k), 'aria-current': k === step ? 'step' : null }, done[k] && k !== step ? h('i', { title: 'Done' }, '\u2713') : null, t)));
  const strip = document.getElementById('sample'); strip.hidden = !p.sample;
  put(strip, "You're trying this out as Robin Hale, a made-up person.", h('button', { className: 'link', onclick: () => go('resume') }, 'Use my own resume'));
  remind();
  put(main, ...SCREENS[step]().flat(3).filter(Boolean)); window.scrollTo(0, 0); main.focus({ preventScroll: true });
}
// ---- putting application emails away. We can't see the inbox: this opens a search in the person's own email.
const OFTEN = [['each', 'After every job'], ['three', 'After every three jobs'], ['hour', 'Every hour'], ['day', 'Once a day'], ['week', 'Once a week'], ['custom', 'Custom'], ['off', 'Don\u2019t remind me']];
async function remind() {
  const strip = document.getElementById('tidy');
  try { S.tidy = (await ask('tidy')).tidy; } catch { return; }
  strip.hidden = !S.tidy.due; const n = S.tidy.waiting.length;
  put(strip, `Time to tidy your inbox. ${n} ${n === 1 ? 'job' : 'jobs'} sent since last time.`, h('button', { className: 'link', onclick: tidyUp }, 'Show me'));
}
setInterval(() => S.profile && !document.hidden && remind(), 60000);
async function tidyUp() {
  const { tidy: t } = await ask('tidy'), n = t.waiting.length, pick = t.how_often;
  const set = async () => { try { await ask('tidy', pick); say('Saved.'); remind(); } catch (x) { say(x.message, true); } };
  const own = h('div', { className: 'row', hidden: pick.when !== 'custom' }, 'Every', h('input', { type: 'text', inputMode: 'numeric', value: String(pick.number), style: 'width:80px', 'aria-label': 'How many', oninput: e => { pick.number = e.target.value; } }),
    h('select', { style: 'width:120px', 'aria-label': 'Jobs, hours or days', onchange: e => { pick.unit = e.target.value; } }, ['jobs', 'hours', 'days'].map(u => h('option', { value: u, selected: u === pick.unit }, u))), h('button', { className: 'btn', onclick: set }, 'Save'));
  put(main, h('button', { className: 'link', onclick: () => go(S.step) }, 'Back'), h('h1', {}, 'Tidy your inbox'), h('p', { className: 'lead' }, 'Put the emails about your applications in one place, so the ones that need you stand out.'),
    h('div', { className: 'sheet' }, h('label', { className: 'f' }, 'How often should we remind you?', h('select', { onchange: e => { pick.when = e.target.value; own.hidden = pick.when !== 'custom'; if (own.hidden) set(); } }, OFTEN.map(([v, words]) => h('option', { value: v, selected: v === pick.when }, words)))), own,
      h('p', { className: 'small', style: 'margin:12px 0 0' }, 'Reminders show here while the app is open.')),
    n ? [h('h2', {}, 'Jobs sent since last time'), h('ul', { className: 'list sheet' }, t.waiting.map(x => h('li', {}, [x.role, x.company].filter(Boolean).join(', ') || 'A job with no name', h('span', { className: 'small' }, ` sent ${x.date}`)))),
      h('h2', {}, 'What to do'), h('ol', {}, ['Open the emails. In Gmail, the button below finds them. In other email, look for the company names above.', 'Leave anything that needs you: interviews, questions, codes and offers.', 'Tick the rest, add a label such as \u201cJob applications\u201d, then archive them. That keeps them, out of your inbox.', 'Come back and press Done.'].map(x => h('li', {}, x))),
      h('div', { className: 'row' }, t.gmail ? h('a', { className: 'btn main', href: t.gmail, target: '_blank', rel: 'noreferrer' }, 'Find them in Gmail') : null,
        h('button', { className: 'btn', onclick: busy('Saving\u2026', async () => { await ask('tidy', { done: n }); say('Done. We\u2019ll remind you next time.'); go('jobs'); }) }, 'Done')),
      h('p', { className: 'small', style: 'margin-top:10px' }, 'We can\u2019t see your email and never ask for your password. The button opens a search with the company names in it, in your own Gmail. It can miss some, or show one that isn\u2019t about a job, so look before you tick.')]
      : h('p', { style: 'margin-top:18px' }, 'Nothing to tidy right now.'));
  window.scrollTo(0, 0); main.focus({ preventScroll: true });
}
document.getElementById('brand').onclick = () => go(S.profile.confirmed ? 'jobs' : 'resume');

const ART = [
  `<svg viewBox="0 0 250 130" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2"><rect x="18" y="12" width="84" height="106" rx="5" fill="var(--sheet)"/><path d="M32 32h34M32 48h56M32 64h50M32 80h56M32 96h40" stroke-linecap="round"/><rect x="148" y="30" width="84" height="26" rx="5" fill="var(--sheet)"/><rect x="148" y="70" width="84" height="26" rx="5" fill="var(--sheet)"/></g><rect x="29" y="42" width="62" height="12" fill="var(--pen)" opacity=".75"/><path d="M96 48C120 48 122 43 146 43" stroke="var(--pen)" stroke-width="6" fill="none"/><path d="M158 43h50M158 83h42" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
  `<svg viewBox="0 0 250 130" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2"><rect x="40" y="10" width="170" height="110" rx="6" fill="var(--sheet)"/><path d="M40 30h170"/><rect x="56" y="42" width="138" height="16" rx="3"/><rect x="56" y="66" width="138" height="16" rx="3"/><rect x="56" y="90" width="138" height="16" rx="3" stroke-dasharray="5 4"/></g><rect x="59" y="45" width="76" height="10" fill="var(--pen)"/><rect x="59" y="69" width="104" height="10" fill="var(--pen)"/><path d="M64 98h40" stroke="var(--soft)" stroke-width="2" stroke-linecap="round" stroke-dasharray="3 5"/></svg>`,
  `<svg viewBox="0 0 250 130" aria-hidden="true"><rect x="52" y="36" width="146" height="46" rx="9" fill="currentColor"/><text x="125" y="65" text-anchor="middle" font-size="18" font-weight="700" fill="var(--sheet)">Submit</text><path d="M168 66l4 42 10-10 9 17 8-4-9-17 14-2z" fill="var(--pen)" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round"/></svg>`];

const SCREENS = {
  resume() {
    const pick = h('input', { type: 'file', accept: '.pdf,.docx,.txt', hidden: true, onchange: () => pick.files[0] && send(pick.files[0]) });
    let adding = false;
    const send = async file => {
      if (!adding && has() && !S.profile.sample && !confirm('This replaces the details and ticks you have here now. Carry on?')) return;
      say('Reading your resume\u2026');
      try {
        const url = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(file); });
        const r = await ask('import_resume', { name: file.name, file: url.split(',')[1], add: adding }); S.skipped = r.skipped; say(adding ? `Added what was new, including ${r.added} ${r.added === 1 ? 'job' : 'jobs'}. Check it.` : 'Done. Now check what we copied.'); go('check');
      } catch (e) { say(e.message, true); }
      pick.value = '';
    };
    const paste = { text: '' };
    const drop = h('div', { className: 'drop', ondragover: e => { e.preventDefault(); drop.classList.add('over'); }, ondragleave: () => drop.classList.remove('over'), ondrop: e => { e.preventDefault(); drop.classList.remove('over'); adding = false; if (e.dataTransfer.files[0]) send(e.dataTransfer.files[0]); } },
      h('h2', { style: 'margin-top:0' }, has() && !S.profile.sample ? 'Swap in a newer resume' : 'Add your resume'), h('p', {}, "Drop a PDF or Word file here. We'll copy out the details for you to check."),
      h('button', { className: 'btn main', onclick: () => { adding = false; pick.click(); } }, 'Choose a file'), pick);
    const linked = h('section', { className: 'sheet', style: 'margin-top:22px' }, h('h3', {}, 'Add your LinkedIn profile'), h('p', { style: 'margin-top:6px' }, 'On LinkedIn, open your own profile, press “Resources” or “More”, then “Save to PDF”. Add that file here and we’ll copy in anything your resume left out.'),
      h('div', { className: 'row' }, h('a', { className: 'btn', href: 'https://www.linkedin.com/in/me/', target: '_blank', rel: 'noreferrer' }, 'Open my LinkedIn profile'), h('button', { className: 'btn', onclick: () => { adding = !!has() && !S.profile.sample; pick.click(); } }, 'Add the LinkedIn PDF')), h('p', { className: 'small', style: 'margin:12px 0 0' }, 'We don’t ask for your LinkedIn password or sign in for you. LinkedIn’s rules don’t allow it, and it could get your account restricted.'));
    return [h('h1', {}, 'Fill in job forms once, not fifty times'), h('p', { className: 'lead' }, 'Your details stay on this computer until you fill in a form. There is no account to make.'),
      h('ol', { className: 'three' }, [['Set up your details', 'We copy them from your resume. You say what is right.'], ['We fill in the form', "If we don't know an answer, we leave it blank."], ['You press Submit', 'We never press Submit for you.']].map(([a, b], i) => h('li', {}, pic(ART[i]), h('strong', {}, a), h('span', {}, b)))),
      drop, linked,
      h('details', {}, h('summary', {}, 'Paste the text instead'), field('Your resume', paste, 'text', { big: true }), h('button', { className: 'btn', onclick: busy('Reading\u2026', async () => { await ask('import_resume', { text: paste.text }); go('check'); }) }, 'Use this text')),
      has() ? null : h('p', { className: 'end' }, 'Only having a look? ', h('button', { className: 'link', onclick: busy('One moment\u2026', async () => { await ask('use_sample'); go('check'); }) }, 'Try it with a made-up person'))];
  },

  check() {
    const p = S.profile, lines = (p.resume_text || '').split('\n').map(t => h('div', {}, t));
    const flat = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '');
    const light = t => { const want = flat(t); let first; lines.forEach(l => { const have = flat(l.textContent), on = want.length > 2 && have.length > 2 && (have.includes(want) || (have.length > 14 && want.includes(have))); l.classList.toggle('on', on); if (on && !first) first = l; }); first && first.scrollIntoView({ block: 'nearest' }); };
    const store = () => { S.job.resume = ''; return save({ contact: p.contact, summary: p.summary, jobs: p.jobs, skills: p.skills, education: p.education, draft: { resume: '' } }); };
    const count = h('p', { className: 'small', 'aria-live': 'polite' });
    const tally = () => { const all = p.jobs.flatMap(j => j.points); count.textContent = `${all.filter(x => x.ok).length} of ${all.length} work lines ticked. Work lines you don't tick are left out.`; };
    const fact = (job, point) => {
      const row = h('div', { className: 'fact' + (point.ok ? ' ok' : ''), onmouseenter: () => light(point.text), onfocusin: () => light(point.text) },
        h('input', { type: 'checkbox', checked: point.ok, 'aria-label': 'This is right: ' + point.text, onchange: e => { point.ok = e.target.checked; row.classList.toggle('ok', point.ok); tally(); store(); } }),
        h('textarea', { value: point.text, rows: 2, 'aria-label': 'Edit this line', onchange: e => { point.text = e.target.value.trim(); store(); } }),
        h('button', { className: 'link', onclick: () => { job.points.splice(job.points.indexOf(point), 1); row.remove(); tally(); store(); } }, 'Remove'));
      return row;
    };
    const c = (label, key, eg) => { const f = field(label, p.contact, key, { save: store, eg }); f.addEventListener('focusin', () => light(p.contact[key] || '')); return f; };
    const jobs = h('div'), draw = () => put(jobs, ...p.jobs.map(job => { const rows = h('div', {}, job.points.map(x => fact(job, x)));
      const j = (label, key, eg) => { const f = field(label, job, key, { save: store, eg }); f.addEventListener('focusin', () => light(job[key] || '')); return f; };
      return h('div', { className: 'job' }, h('div', { className: 'grid' }, j('Job title', 'title', 'Storeperson'), j('Company', 'company', 'Pine & Bolt Hardware'), j('Dates', 'dates', 'Feb 2020 - Mar 2022')), rows,
        h('div', { className: 'row' }, h('button', { className: 'link', onclick: () => { job.points.forEach(x => { x.ok = true; }); draw(); store(); } }, 'All of these are right'),
          h('button', { className: 'link', onclick: () => { const x = { text: '', ok: true }; job.points.push(x); rows.append(fact(job, x)); rows.lastChild.querySelector('textarea').focus(); tally(); } }, 'Add a line'),
          h('button', { className: 'link', onclick: () => { p.jobs.splice(p.jobs.indexOf(job), 1); draw(); store(); } }, 'Remove this job'))); }), tally());
    draw();
    const lists = { skills: p.skills.join('\n'), education: p.education.join('\n') }, keep = k => () => { p[k] = lists[k].split('\n').map(x => x.trim()).filter(Boolean); store(); };
    return [h('h1', {}, 'Is this right?'), h('p', { className: 'lead' }, 'Fix or remove anything that\u2019s wrong, then tick each work line that\u2019s true. Everything else on this page is used as it is.'),
      h('p', {}, `We found ${p.jobs.length} ${p.jobs.length === 1 ? 'job' : 'jobs'}. If one is missing, press \u201cAdd a job\u201d.`, S.skipped && S.skipped.length ? ` We didn\u2019t copy these parts: ${S.skipped.join(', ')}. Add them under skills or education if you want them on your resume.` : null),
      h('div', { className: 'split' },
        h('section', { className: 'sheet paper', 'aria-label': 'Your resume as we read it', tabIndex: 0 }, lines),
        h('div', { className: 'sheet' }, h('h3', {}, 'You'), h('div', { className: 'grid', style: 'margin-top:12px' }, c('Full name', 'name', 'Robin Hale'), c('Last name, if your name has three or more words', 'last'), c('Email', 'email', 'robin@example.com'), c('Phone', 'phone', '+61 491 570 006'), c('Street address', 'address', '12 Example Street'), c('City or suburb', 'city', 'Ballarat'), c('State or region', 'state', 'Victoria'), c('Postcode', 'postcode', '3350'), c('Country', 'country', 'Australia'), c('LinkedIn', 'linkedin', 'linkedin.com/in/your-name'), c('Website, if you have one', 'website')),
          field('A few lines about you', p, 'summary', { big: true, save: store, hint: 'Two or three sentences: what you do, how long you\u2019ve done it, and what you\u2019re good at.', eg: 'Warehouse team member with six years in food distribution. I\u2019m quick with scanners and I like training new people.' }),
          h('h2', {}, 'Your work'), count, h('details', { style: 'margin:0 0 6px' }, h('summary', {}, 'What makes a good line?'), h('p', { style: 'margin-top:8px' }, 'Say what you did, then what came of it. Add a number if you know it and could explain it in an interview.'), h('p', { className: 'small' }, 'Weak: Responsible for stock'), h('p', { className: 'small' }, 'Better: Ran the monthly stock count and cut missing stock by half')), jobs, h('button', { className: 'btn', style: 'margin-top:16px', onclick: () => { p.jobs.push({ title: '', company: '', dates: '', points: [] }); draw(); } }, 'Add a job'),
          h('h2', {}, 'Skills, training and licences'), field('Skills, one on each line', lists, 'skills', { big: true, hint: 'Use the words you see in job ads, as long as they\u2019re true for you.', save: keep('skills') }), field('Education, licences and tickets, one on each line', lists, 'education', { big: true, save: keep('education') }))),
      h('div', { className: 'row end' }, h('button', { className: 'btn main', onclick: busy('Saving\u2026', async () => { if (!p.contact.name || !p.contact.email) throw new Error('Add your name and email first.'); if (!p.jobs.some(j => j.points.some(x => x.ok)) && !confirm('You haven\u2019t ticked any work lines, so your resume will only show job titles. Carry on?')) return;
        p.jobs.forEach(j => { j.points = j.points.filter(x => x.text.trim()); }); await ask('save', { contact: p.contact, summary: p.summary, jobs: p.jobs, skills: p.skills, education: p.education, confirmed: true }); go('questions'); }) }, 'Everything here is right'))];
  },

  questions() {
    const p = S.profile, store = () => save({ common: p.common, work_countries: p.work_countries });
    return [h('h1', {}, 'Questions most forms ask'), h('p', { className: 'lead' }, 'Answer what you like. Skip one and we\u2019ll leave it blank on the form so you can answer it there.'),
      h('div', { className: 'sheet' }, h('fieldset', {}, h('legend', {}, 'Which countries can you work in without a visa?'), h('div', { className: 'pick' }, S.countries.map(c => h('label', {}, h('input', { type: 'checkbox', checked: p.work_countries.includes(c), onchange: e => { p.work_countries = e.target.checked ? [...p.work_countries, c] : p.work_countries.filter(x => x !== c); store(); } }), c)))),
        S.common.map(q => q.choices ? h('fieldset', {}, h('legend', {}, q.ask), choose(q.id, [...q.choices.map(x => [x, x]), ['', 'Ask me each time']], p.common[q.id] || '', v => { p.common[q.id] = v; store(); })) : field(q.ask, p.common, q.id, { eg: q.eg, save: store }))),
      h('details', {}, h('summary', {}, 'Questions we always leave to you'), h('p', { style: 'margin-top:8px' }, 'Health, age, gender and background. Criminal and work history checks. Agreements you\u2019ve signed. Years of experience. Anything you have to promise or sign. We don\u2019t save those answers.')),
      p.remembered.length ? h('details', {}, h('summary', {}, `Answers you asked us to keep (${p.remembered.length})`), h('ul', { className: 'list' }, p.remembered.map(r => h('li', { className: 'answer' }, h('span', {}, r.question, h('br'), h('q', {}, r.answer)), h('button', { className: 'link', onclick: async () => { p.remembered = p.remembered.filter(x => x !== r); await save({ remembered: p.remembered }); go('questions'); } }, 'Remove'))))) : null,
      h('div', { className: 'row end' }, h('button', { className: 'btn main', onclick: () => go('wants') }, 'Next'))];
  },

  wants() {
    const w = S.profile.wants, store = () => save({ wants: w });
    return [h('h1', {}, 'What are you looking for?'), h('p', { className: 'lead' }, 'We\u2019ll mark job ads that mention something you want to avoid. The rest is for your own notes.'),
      h('div', { className: 'sheet' }, field('Kinds of work', w, 'titles', { eg: 'storeperson, warehouse team leader', save: store }), field('Places', w, 'places', { eg: 'Ballarat, or anywhere if it\u2019s from home', save: store }),
        field('Things you want to avoid', w, 'avoid', { eg: 'night shift, commission only', hint: 'Put a comma between them. We\u2019ll mark any ad that mentions one.', save: store }),
        field('Pay you\u2019re asking for, a year', w, 'pay', { eg: '70000', save: store }),
        h('fieldset', {}, h('legend', {}, 'When a form asks what pay you expect'), choose('fill', [[false, 'Leave it blank for me'], [true, 'Fill in that number']], w.fill_pay, v => { w.fill_pay = v; store(); })),
        S.profile.own_file ? h('fieldset', {}, h('legend', {}, 'Which resume should we attach to forms?'), choose('attach', [['new', 'The plain one we make from your details'], ['own', 'My own file: ' + S.profile.own_file]], w.attach, v => { w.attach = v; store(); })) : null,
        h('fieldset', {}, h('legend', {}, 'Paper size for your resume'), choose('paper', [['A4', 'A4'], ['Letter', 'US Letter']], w.paper, v => { w.paper = v; store(); }))),
      h('div', { className: 'row end' }, h('button', { className: 'btn main', onclick: busy('Making your resume\u2026', async () => { await store(); S.job.resume = (await ask('resume')).files[0]; S.form = null; go('practice'); }) }, 'Next'))];
  },

  practice() {
    return [h('h1', {}, 'Try it on a practice form'), h('p', { className: 'lead' }, 'Little Creek Bakery Supplies isn\u2019t a real company. Nothing gets sent, so press anything you like.'), S.job.resume ? h('p', { className: 'row' }, 'Your new plain resume is ready. Have a read:', files([S.job.resume])) : null, formPanel(true),
      h('div', { className: 'row end' }, h('button', { className: S.form && S.form.practice ? 'btn main' : 'btn', onclick: () => { S.form = null; go('jobs'); } }, S.form && S.form.practice ? 'I\u2019m ready for a real one' : 'Skip this'))];
  },

  sites() {
    const p = S.profile, mine = p.sites, v = S.version, store = () => save({ sites: mine });
    const known = [['linkedin', 'LinkedIn', 'https://www.linkedin.com/in/me/'], ['seek', 'SEEK', 'https://www.seek.com.au/'], ['indeed', 'Indeed', 'https://www.indeed.com/'], ['glassdoor', 'Glassdoor', 'https://www.glassdoor.com/'], ['jora', 'Jora', 'https://www.jora.com/'], ['jobstreet', 'Jobstreet', 'https://www.jobstreet.com/'], ['monster', 'Monster', 'https://www.monster.com/'], ['reed', 'Reed', 'https://www.reed.co.uk/'], ['totaljobs', 'Totaljobs', 'https://www.totaljobs.com/']];
    const all = [...known, ...Object.entries(mine).filter(([, s]) => s.url).map(([k, s]) => [k, s.name, s.url])], fresh = h('span', { className: 'row' }), add = { name: '', url: '' };
    const copy = (name, text) => h('li', { className: 'answer' }, h('div', {}, h('strong', {}, name), h('div', { className: 'small', style: 'white-space:pre-line' }, text.length > 220 ? text.slice(0, 220) + '\u2026' : text)), h('button', { className: 'btn', onclick: async () => { await navigator.clipboard.writeText(text); say('Copied.'); } }, 'Copy'));
    const on = all.filter(([k]) => mine[k] && mine[k].on), old = on.filter(([k]) => mine[k].done !== v);
    return [h('h1', {}, 'Keep your job sites up to date'), h('p', { className: 'lead' }, on.length ? (old.length ? `${old.length} of your ${on.length} sites still have an old resume.` : 'You\u2019ve marked all your sites as up to date.') : 'Pick the sites you use. When your resume changes, we\u2019ll show you which ones still have the old one.'),
      h('div', { className: 'sheet' }, h('h3', {}, 'Your sites'), h('div', { className: 'pick', style: 'margin-top:10px' }, all.map(([k, n, url]) => h('label', {}, h('input', { type: 'checkbox', checked: !!(mine[k] && mine[k].on), onchange: async e => { mine[k] = { ...(mine[k] || {}), on: e.target.checked }; await store(); go('sites'); } }), n))),
        on.length ? h('ul', { className: 'list' }, on.map(([k, n, url]) => h('li', { className: 'answer' }, h('div', {}, h('strong', {}, n), ' ', mine[k].done === v ? h('span', { className: 'tag good' }, 'Up to date') : h('span', { className: 'tag bad' }, mine[k].done ? 'Has an old one' : 'Not done yet')), h('div', { className: 'row' }, h('a', { className: 'btn', href: url, target: '_blank', rel: 'noreferrer' }, 'Open it'), mine[k].done === v ? null : h('button', { className: 'btn', onclick: async () => { mine[k].done = v; await store(); go('sites'); } }, 'I\u2019ve updated it'))))) : null,
        h('details', {}, h('summary', {}, 'Add another site'), h('div', { className: 'grid', style: 'margin-top:10px' }, field('Its name', add, 'name'), field('Its web address', add, 'url', { eg: 'https://jobs.example.com' })), h('button', { className: 'btn', onclick: busy('Adding\u2026', async () => { if (!add.name || !/^https?:\/\//.test(add.url)) throw new Error('Add a name, and an address that starts with https://'); mine['my-' + add.name.toLowerCase()] = { on: true, name: add.name, url: add.url }; await store(); go('sites'); }) }, 'Add it'))),
      h('div', { className: 'sheet', style: 'margin-top:22px' }, h('h3', {}, 'What to put there'), h('p', { className: 'small', style: 'margin-top:6px' }, 'Open the site, upload your new resume, and paste in any part that\u2019s changed. You do this bit yourself. We stay off LinkedIn, SEEK and Indeed because their rules restrict automatic tools.'),
        h('div', { className: 'row' }, h('button', { className: 'btn main', onclick: busy('Making your resume\u2026', async () => { put(fresh, ...files((await ask('resume')).files)); }) }, 'Make my latest resume'), fresh),
        h('ul', { className: 'list', style: 'margin-top:14px' }, p.summary ? copy('About you', p.summary) : null, p.jobs.map(j => copy([j.title, j.company].filter(Boolean).join(', '), j.points.filter(x => x.ok).map(x => '\u2022 ' + x.text).join('\n') || j.dates)), p.skills.length ? copy('Skills', p.skills.join(', ')) : null))];
  },

  jobs() {
    const j = S.job, p = S.profile, out = h('div'), letterBox = h('div');
    const showAd = () => { if (!S.found) return; const f = S.found, close = f.asks.filter(a => a.close.length), gaps = f.asks.filter(a => !a.close.length);
      put(out, h('h2', {}, 'Before you apply'), f.flags.length ? h('ul', { className: 'list' }, f.flags.map(x => h('li', {}, h('strong', {}, x.name), h('div', { className: 'small' }, x.note), x.quotes.map(q => h('blockquote', {}, q))))) : h('p', {}, 'We didn\u2019t spot anything about visas, pay, place, hours or licences. Read the ad yourself too.'),
        gaps.length ? [h('h2', {}, 'The job asks for these, and we couldn\u2019t find them in your details'), h('ul', { className: 'list' }, gaps.map(a => h('li', {}, a.text))), h('p', { className: 'small' }, 'If you do have one, ', h('button', { className: 'link', onclick: () => go('check') }, 'add it to your details'), '.')] : [],
        close.length ? [h('h2', {}, 'You have something close to these'), h('p', { className: 'small' }, 'We match on words, so check that each pair really fits. Tick up to three to put in your letter.'), h('ul', { className: 'list' }, close.map(a => h('li', {}, a.text, a.close.map(c => h('div', { className: 'fact' }, h('input', { type: 'checkbox', checked: j.picks.includes(c.text), 'aria-label': 'Use in letter: ' + c.text, onchange: e => { j.picks = e.target.checked ? [...j.picks, c.text] : j.picks.filter(x => x !== c.text); if (j.picks.length > 3) say('That\u2019s more than three. A short letter reads better.'); } }), h('span', {}, c.text, h('span', { className: 'small' }, ' \u00b7 ' + c.from))))))) ] : []); };
    const keep = () => save({ draft: j }); // so a reload doesn't lose the job in progress
    const checked = h('div', { 'aria-live': 'polite' });
    const runCheck = async () => { const r = await ask('check_letter', { text: j.text, ad: j.ad }); put(checked, r.problems.length || r.notes.length ? h('ul', { className: 'list' }, r.problems.map(t => h('li', {}, h('span', { className: 'tag bad' }, 'Fix'), ' ', t)), r.notes.map(t => h('li', {}, h('span', { className: 'tag already' }, 'Look at'), ' ', t))) : h('p', {}, h('span', { className: 'tag good' }, 'No problems found'), ' We only check numbers, qualifications, gaps and stock phrases, so read it yourself.')); return r; };
    const letter = () => { if (!j.text) return; put(letterBox, field('Your letter', j, 'text', { big: true, hint: 'Change any of it. It should sound like you.' }), checked,
      h('div', { className: 'row' }, h('button', { className: 'btn', onclick: busy('Checking\u2026', runCheck) }, 'Check it'), h('button', { className: 'btn main', onclick: busy('Making the files\u2026', async () => { await runCheck(); const r = await ask('letter', j); j.letter = r.files[0]; j.made = j.text; keep(); put(made, ...files(r.files)); say('Your letter is ready.'); }) }, 'Make the letter'), made)); letterBox.querySelector('textarea').style.minHeight = '320px'; };
    const made = h('span', { className: 'row' }), resumeFiles = h('span', { className: 'row' });
    showAd(); letter();
    const offers = h('div', { id: 'offers' }); showOffers(offers);
    let later; main.oninput = () => { if (S.step !== 'jobs') return; if (j.letter && j.text !== j.made) { j.letter = ''; put(made); } clearTimeout(later); later = setTimeout(keep, 800); };
    return [h('h1', {}, 'Apply for a job'), h('p', { className: 'lead' }, 'Paste the ad, see how you line up, then fill in the form.'), offers,
      h('div', { className: 'sheet' }, h('h3', {}, '1. The job'), h('div', { className: 'grid', style: 'margin-top:12px' }, field('Company', j, 'company', { save: () => { j.letter = ''; } }), field('Job title', j, 'role', { save: () => { j.letter = ''; } }), field('Where did you find it?', j, 'found', { eg: 'SEEK, a friend' })), field('Paste the job ad here', j, 'ad', { big: true, hint: 'Open the ad, select all of it, copy it, and paste it here.' }),
        h('button', { className: 'btn main', onclick: busy('Reading\u2026', async () => { if (j.ad.trim().split(/\s+/).length < 15) throw new Error('Paste the whole ad first.'); S.found = await ask('read_ad', { ad: j.ad, company: j.company, role: j.role, url: j.url }); showAd(); }) }, 'Read the ad'), out),
      h('div', { className: 'sheet', style: 'margin-top:22px' }, h('h3', {}, '2. Your resume and letter'), h('p', { className: 'small', style: 'margin-top:6px' }, 'The letter is optional. We set it out; the reason you want the job has to come from you.'),
        h('div', { className: 'row', style: 'margin-bottom:18px' }, h('button', { className: 'btn', onclick: busy('Making your resume\u2026', async () => { const r = await ask('resume'); j.resume = r.files[0]; keep(); put(resumeFiles, ...files(r.files)); }) }, 'Make my resume'), resumeFiles),
        field('Who is it to?', j, 'person', { hint: 'Leave this blank if the ad doesn\u2019t give a name.' }), field('Why do you want this job?', j, 'why', { big: true, hint: 'One or two sentences, the way you\u2019d say it to a friend. What do you know about them? What part of the job do you like?', eg: 'I shop at your Ballarat store and the staff always know where things are. I\u2019d like to work somewhere that runs like that.' }),
        h('button', { className: 'btn', onclick: busy('Starting it\u2026', async () => { j.text = (await ask('draft_letter', j)).text; letter(); }) }, 'Start my letter'), letterBox, chatHelp()),
      h('div', { className: 'sheet', style: 'margin-top:22px' }, h('h3', {}, '3. The form'), formPanel(false)),
      history(), settings()];
  },
};

// ---- filling a form, used by the practice screen and the real one
const WORDS = { filled: 'Filled in', blank: 'Needs you', yours: 'Yours to answer', already: 'Already there', problem: 'Check this' };
function formPanel(practice) {
  const box = h('div'), list = h('div', { 'aria-live': 'polite' }), j = S.job, blocked = h('div');
  const show = () => {
    const f = S.form; if (!f || f.practice !== practice) return;
    const rows = f.rows, n = k => rows.filter(r => k.includes(r.state)).length;
    if (f.final) {
      const empty = rows.filter(r => r.required && !r.value);
      put(list, h('h2', {}, 'Read this through'), h('p', {}, 'This is what the page says right now. If it\u2019s all true, go to the form window and press Next or Submit yourself.'),
        empty.length ? h('p', {}, h('span', { className: 'tag bad' }, 'Still empty'), ' ', empty.map(r => r.label || 'a field with no label').join('; ')) : null,
        h('ul', { className: 'list' }, rows.filter(r => r.value).map(r => h('li', {}, h('div', { className: 'small' }, r.label), h('q', { style: 'quotes:none;font-weight:600' }, r.value)))),
        practice ? null : h('button', { className: 'btn main', onclick: busy('Saving\u2026', async () => { await ask('record', { ...j, url: f.url, rows: Object.values(S.seen || {}) }); S.seen = {}; await save({ draft: { company: '', role: '', url: '', ad: '', person: '', why: '', picks: [], text: '', letter: '', found: '' } }); S.form = null; S.found = null; S.job = { company: '', role: '', url: '', ad: '', person: '', why: '', picks: [], text: '', letter: '', resume: j.resume, found: '' }; say('Saved to your list.'); go('jobs'); }) }, 'I sent it. Keep a copy, without the private answers'));
      return;
    }
    put(list, h('h2', {}, f.title || 'The form'), f.note ? h('p', {}, h('strong', {}, f.note)) : null,
      rows.length ? h('div', { className: 'tally' }, h('div', {}, h('b', {}, n(['filled'])), 'filled in'), h('div', {}, h('b', {}, n(['blank', 'problem'])), 'need you'), h('div', {}, h('b', {}, n(['yours'])), 'yours to answer')) : h('p', {}, 'We couldn\u2019t find any questions on this page. If the form is on the next page, go there and press the button again.'),
      h('ul', { className: 'list' }, [...rows].sort((a, b) => 'problem blank yours filled already'.split(' ').indexOf(a.state) - 'problem blank yours filled already'.split(' ').indexOf(b.state)).map(rowView)),
      h('p', { className: 'small', style: 'margin-top:14px' }, 'More pages? Press Next in the form window, then fill the next page here.'),
      h('div', { className: 'row' }, h('button', { className: 'btn', onclick: fill }, 'Fill this page'), h('button', { className: 'btn main', onclick: busy('Reading the page\u2026', async () => { S.form = { ...(await ask('read_form')), practice, final: true }; S.seen = S.seen || {}; if (!practice) { const count = {}; S.form.rows.forEach(r => { const at = [S.form.url, r.section, r.label].join('|'); count[at] = (count[at] || 0) + 1; S.seen[at + '|' + count[at]] = r; }); } show(); list.scrollIntoView(); }) }, 'Show me this page before I press Next or Submit')));
  };
  const rowView = r => {
    const li = h('li', { className: 'answer' }, h('div', {}, r.label || 'A field with no label', r.required ? h('span', { className: 'small' }, ' (must be answered)') : null), h('span', { className: 'tag ' + r.state }, WORDS[r.state]),
      r.value ? h('q', { className: 'wide' }, r.value) : null, h('div', { className: 'small wide' }, r.why));
    if (['blank', 'problem'].includes(r.state) && r.kind !== 'file' && r.label) {
      const hint = !practice && S.offers && S.offers.answers[r.asked], fits = hint && (!r.options.length || r.options.includes(hint.answer)), a = { value: fits ? hint.answer : '' }, keep = h('input', { type: 'checkbox' });
      const input = ['select', 'radio'].includes(r.kind) && r.options.length ? h('select', { 'aria-label': 'Your answer', onchange: e => { a.value = e.target.value; } }, h('option', { value: '' }, 'Pick one'), r.options.map(o => h('option', { value: o, selected: o === a.value }, o))) : h('input', { type: 'text', value: a.value, 'aria-label': 'Your answer', oninput: e => { a.value = e.target.value; } });
      if (hint) li.append(h('div', { className: 'small wide' }, `Your assistant suggested ${fits ? 'this' : '\u201c' + hint.answer + '\u201d, which isn\u2019t one of the choices'}. Its reason: ${hint.because || 'none given'}`));
      li.append(h('div', { className: 'row wide' }, h('span', { style: 'flex:1 1 220px' }, input), h('button', { className: 'btn', onclick: busy('Filling\u2026', async () => { await ask('answer', { key: r.key, label: r.label, value: a.value, remember: keep.checked }); r.state = 'filled'; r.value = a.value; r.why = 'You typed this just now'; show(); }) }, 'Put it in'), r.remember ? h('label', { className: 'row small' }, keep, 'Use this every time') : null));
    }
    return li;
  };
  const fill = busy('Filling\u2026', async () => { S.form = { ...(await ask('fill', { resume: j.resume, letter: practice ? '' : j.letter })), practice }; show(); if (practice) go('practice'); });
  const copy = name => { const c = S.profile.contact, items = [['Name', c.name], ['Email', c.email], ['Phone', c.phone], ['City', c.city], ...S.common.map(q => [q.ask, S.profile.common[q.id]]), ...S.profile.remembered.map(r => [r.question, r.answer])].filter(x => x[1]);
    put(blocked, h('p', { style: 'margin-top:14px' }, `${name} has rules against tools like this one, so we don't touch its pages. Copy your answers from here and paste them in. Or look for the same job on the company's own site.`),
      h('ul', { className: 'list' }, items.map(([k, v]) => h('li', { className: 'answer' }, h('span', {}, h('span', { className: 'small' }, k), h('br'), v), h('button', { className: 'btn', onclick: async () => { await navigator.clipboard.writeText(v); say('Copied.'); } }, 'Copy'))))); };
  const openIt = busy('Opening\u2026', async () => { blocked.replaceChildren(); if (!practice) { const { before } = await ask('applied_before', j); if (before && !confirm(`You applied to ${before.company || 'this company'} for ${before.role || 'this job'} on ${before.date}. Open the form anyway?`)) return; } const r = await ask('open_form', { url: j.url, practice }); if (r.off_limits) return copy(r.off_limits); S.seen = {}; say('The form is open in a new window.'); });
  put(box, practice ? null : field('Web address of the form', j, 'url', { eg: 'https://careers.example.com/apply/123', hint: 'Use the company\u2019s own careers page when you can.' }),
    h('div', { className: 'row' }, h('button', { className: 'btn main', onclick: openIt }, practice ? 'Open the practice form' : 'Open the form'), h('button', { className: 'btn', onclick: fill }, 'Fill this page')),
    practice ? null : h('p', { className: 'small', style: 'margin-top:10px' }, 'We\u2019ll attach: ', S.profile.wants.attach === 'own' && S.profile.own_file || j.resume || 'no resume yet (make it in step 2)', j.letter ? ' and ' + j.letter : ', and no letter', '.'),
    practice ? h('p', { className: 'small', style: 'margin-top:10px' }, 'Open it first, then come back here and press \u201cFill this page\u201d. We\u2019ll leave one question blank, because the resume doesn\u2019t answer it.') : h('p', { className: 'small', style: 'margin-top:10px' }, 'Sign in yourself if the site asks. Then come back here and press \u201cFill this page\u201d. Some sites save what\u2019s filled in, or upload your resume, straight away. If a site won\u2019t let you sign in here, open the form in your usual browser and use the browser button, or copy your answers across.'), blocked, list);
  if (practice) box.classList.add('sheet');
  show(); return box;
}
const DAY = 864e5, daysSince = d => Math.floor((Date.now() - new Date(d + 'T00:00')) / DAY);
function working(a) {   // which kinds of job, and which places, get an answer
  const heard = x => ['Interview', 'Offer'].includes(x.status), group = key => { const g = {}; a.forEach(x => { const k = (x[key] || '').trim() || 'Not written down'; (g[k.toLowerCase()] ||= { name: k, n: 0, yes: 0 }); g[k.toLowerCase()].n++; if (heard(x)) g[k.toLowerCase()].yes++; }); return Object.values(g).sort((p, q) => q.yes / q.n - p.yes / p.n || q.n - p.n).slice(0, 8); };
  if (a.length < 5) return null;
  const table = (title, key) => h('div', { className: 'scroll' }, h('table', {}, h('tr', {}, [title, 'Sent', 'Interviews'].map(t => h('th', {}, t))), group(key).map(g => h('tr', {}, h('td', {}, g.name), h('td', {}, String(g.n)), h('td', {}, String(g.yes))))));
  return h('details', {}, h('summary', {}, 'What\u2019s getting you interviews'), h('div', { className: 'sheet', style: 'margin-top:10px' }, a.length < 20 ? h('p', { className: 'small' }, `You\u2019ve sent ${a.length} so far. That\u2019s too few to read much into.`) : null, h('div', { className: 'grid' }, table('Job', 'role'), table('Found on', 'found'))));
}
function tracker() {
  const p = S.profile, last = p.applications[0], box = { url: p.tracker };
  return h('div', { className: 'row', style: 'margin:14px 0' }, p.applications.length ? h('button', { className: 'btn', onclick: busy('Saving\u2026', async () => { await download((await ask('spreadsheet')).files[0]); say('Saved. Excel and Google Sheets can both open it.'); }) }, 'Save this list as a spreadsheet') : null,
    p.tracker && /^https?:\/\//.test(p.tracker) ? h('a', { className: 'btn', href: p.tracker, target: '_blank', rel: 'noreferrer' }, 'Open my tracker') : null,
    p.tracker && last ? h('button', { className: 'btn', onclick: async () => { await navigator.clipboard.writeText([last.date, last.company, last.role, last.status, last.found, last.url].map(t => String(t || '').replace(/\s+/g, ' ').replace(/^[=+@-]/, "'$&")).join('\t')); say('Copied. Click an empty row in your tracker and paste.'); } }, 'Copy my latest one as a row') : null,
    h('details', { style: 'margin:0' }, h('summary', {}, p.tracker ? 'Change my tracker link' : 'I keep my own tracker'), h('div', { style: 'margin-top:8px' }, field('Link to your spreadsheet', box, 'url', { eg: 'https://docs.google.com/spreadsheets/...', hint: 'We only keep the link, so you can open it from here. We can\u2019t see or change what\u2019s in it.' }), h('button', { className: 'btn', onclick: busy('Saving\u2026', async () => { if (box.url && !/^https?:\/\//.test(box.url)) throw new Error('The link should start with https://'); await ask('save', { tracker: box.url }); go('jobs'); }) }, 'Save the link'))));
}
// ---- help from an AI assistant. Off until the person turns it on, and nothing it suggests is used until they say so.
function chatHelp() {
  const j = S.job, p = S.profile, facts = () => p.jobs.flatMap(x => x.points.filter(y => y.ok).map(y => `- ${y.text} (${[x.title, x.company].filter(Boolean).join(', ')})`)).concat(p.skills.map(x => '- ' + x), p.education.map(x => '- ' + x)).join('\n');
  const rules = 'Only use the facts below. Don\u2019t add any number, job, skill or qualification that isn\u2019t there. If something is missing, ask me. Use short sentences and plain words, the way I\u2019d say it out loud.';
  const about = () => `\n\nTHE JOB: ${j.role || '(job title)'}${j.company ? ' at ' + j.company : ''}\n${j.ad || '(paste the job ad here)'}\n\nFACTS ABOUT ME:\n${facts()}`;
  const prompts = [['Write my letter', () => `Help me write a job application letter, under 250 words. First ask me why I want this job, and wait for my answer. ${rules}${about()}`],
    ['Answer a question on the form', () => `Help me answer this question on a job form: (paste the question here)\n\n${rules}${about()}`],
    ['Practise an interview', () => `Give me a practice interview for this job. Ask one question at a time and wait for my answer. Then tell me what was clear, what was vague, and which of my facts I could have used. ${rules}${about()}`],
    ['Tidy up my work lines', () => `Rewrite each of these lines so it says what I did and what came of it. Keep every number exactly as it is. Where a result is missing, ask me instead of making one up. ${rules}\n\n${facts()}`]];
  const view = h('div');
  return h('details', {}, h('summary', {}, 'Get help from ChatGPT, Claude or another chat'), h('p', { style: 'margin-top:8px' }, 'Pick one and we\u2019ll write the message for you. It has the job ad and the lines you ticked in it. Your name, phone, email and address are left out. Whatever you paste goes to the company that runs the chat.'),
    h('div', { className: 'row' }, prompts.map(([name, make]) => h('button', { className: 'btn', onclick: () => { const box = { text: make() }; put(view, field(name, box, 'text', { big: true, hint: 'Read it and change what you like before you copy it.' }), h('button', { className: 'btn main', onclick: async () => { await navigator.clipboard.writeText(box.text); say('Copied. Paste it into your chat, then bring the answer back here.'); } }, 'Copy this')); } }, name))), view);
}
function assistantHelp() {
  const p = S.profile, a = S.assistant, full = [a.command, ...a.args], quote = x => /[\s"]/.test(x) ? `"${x}"` : x, line = full.map(quote).join(' ');
  const ways = [['Claude Code', `claude mcp add jobrunner-apply -- ${line}`], ['Codex', `codex mcp add jobrunner-apply -- ${line}`], ['Claude Desktop, LM Studio and most others', JSON.stringify({ mcpServers: { 'jobrunner-apply': a } }, null, 2)], ['OpenCode', JSON.stringify({ mcp: { 'jobrunner-apply': { type: 'local', command: full, enabled: true } } }, null, 2)]];
  return h('details', {}, h('summary', {}, 'Get help from an AI assistant'), h('p', { style: 'margin-top:8px' }, 'This is optional. An assistant can read the job ad and the lines you ticked, then suggest a letter or an answer. You see each suggestion here and decide. It can\u2019t see your contact details, and it can\u2019t send a form through this app.'),
    h('p', {}, 'If you use Claude or GPT, the ad and those lines go to that company. With a model that runs on your own computer, they stay here.'),
    choose('helper', [[false, 'Off'], [true, 'Let my assistant connect']], p.helper, async v => { await save({ helper: v }); go('jobs'); }),
    p.helper ? [h('p', {}, 'Add it to your assistant once. Then tell it: \u201cHelp me with my job application.\u201d'), h('ul', { className: 'list' }, ways.map(([name, code]) => h('li', { className: 'answer' }, h('div', { style: 'min-width:0' }, h('strong', {}, name), h('pre', { style: 'white-space:pre-wrap;overflow-wrap:anywhere;margin:6px 0 0;font-size:14px' }, code)), h('button', { className: 'btn', onclick: async () => { await navigator.clipboard.writeText(code); say('Copied.'); } }, 'Copy'))))] : null);
}
let lastOffer = '';
setInterval(async () => {
  if (!S.profile || !S.profile.helper || document.hidden || S.step !== 'jobs') return;
  let offers; try { ({ offers } = await ask('agent_offers')); } catch { return; }
  const now = JSON.stringify(offers), box = document.getElementById('offers'); if (now === lastOffer || !box) return; lastOffer = now; S.offers = offers; showOffers(box);
}, 3000);
function showOffers(box) {
  const o = S.offers, j = S.job, drop = what => async () => { await ask('clear_offer', { what }); o[what] = what === 'answers' ? {} : null; lastOffer = ''; showOffers(box); };
  if (!o) return;
  put(box, o.job ? h('div', { className: 'sheet', style: 'margin-bottom:22px' }, h('h3', {}, 'Your assistant found a job'), h('p', {}, [o.job.role, o.job.company].filter(Boolean).join(', ')), h('div', { className: 'row' }, h('button', { className: 'btn main', onclick: async () => { Object.assign(j, o.job); j.letter = ''; await drop('job')(); go('jobs'); } }, 'Put it in'), h('button', { className: 'btn', onclick: drop('job') }, 'No thanks'))) : null,
    o.open ? h('div', { className: 'sheet', style: 'margin-bottom:22px' }, h('h3', {}, 'Your assistant wants to open a form'), h('p', { style: 'overflow-wrap:anywhere' }, o.open), h('p', { className: 'small' }, 'Check that this is the company\u2019s real site. When you fill in a page, your details go into it.'), h('div', { className: 'row' }, h('button', { className: 'btn main', onclick: async () => { j.url = o.open; await drop('open')(); go('jobs'); say('It\u2019s in the form box below. Press \u201cOpen the form\u201d when you\u2019re ready.'); } }, 'Use this address'), h('button', { className: 'btn', onclick: drop('open') }, 'No thanks'))) : null,
    o.letter ? h('div', { className: 'sheet', style: 'margin-bottom:22px' }, h('h3', {}, 'Your assistant wrote a letter'), h('p', { style: 'white-space:pre-line' }, o.letter), h('p', { className: 'small' }, 'We found each number somewhere in your details. Check that it\u2019s about the right thing, and that the rest is true.'), h('div', { className: 'row' }, h('button', { className: 'btn main', onclick: async () => { j.text = o.letter; j.letter = ''; await drop('letter')(); go('jobs'); } }, 'Use it and edit it'), h('button', { className: 'btn', onclick: drop('letter') }, 'No thanks'))) : null,
    Object.keys(o.answers).length ? h('div', { className: 'sheet', style: 'margin-bottom:22px' }, h('h3', {}, 'Your assistant suggested some answers'), h('p', {}, 'They\u2019re waiting beside each question below. Press \u201cPut it in\u201d for the ones that are right.'), h('button', { className: 'btn', onclick: () => go('jobs') }, 'Show them')) : null);
}
function history() {
  const a = S.profile.applications; if (!a.length) return tracker();
  const status = async (row, data) => { try { await ask('set_status', { row, status: a[row].status, ...data }); go('jobs'); } catch (e) { say(e.message, true); } };
  const due = a.map((x, row) => [x, row]).filter(([x]) => x.status === 'Sent' && !x.chased && daysSince(x.date) >= 10);
  const note = x => `Hello,\n\nI applied for the ${x.role || 'job'}${x.company ? ' at ' + x.company : ''} on ${new Date(x.date + 'T00:00').toLocaleDateString(undefined, { day: 'numeric', month: 'long' })}. I'm still keen, and I wanted to ask where things are up to.\n\nThanks,\n${S.profile.contact.name}`;
  const sheet = (x, row) => () => put(main, h('button', { className: 'link', onclick: () => go('jobs') }, 'Back'), h('h1', {}, [x.role, x.company].filter(Boolean).join(', ') || 'This job'), h('p', { className: 'lead' }, `Sent ${x.date}. Read this before you talk to them.`),
    h('div', { className: 'sheet' }, h('h3', {}, 'What you told them, from the pages you checked'), h('ul', { className: 'list' }, x.answers.filter(y => y.answer).map(y => h('li', {}, h('div', { className: 'small' }, y.question), y.answer))), x.letter ? [h('h2', {}, 'Your letter'), h('p', { style: 'white-space:pre-line' }, x.letter)] : [], x.ad ? [h('h2', {}, 'The job ad'), h('p', { style: 'white-space:pre-line' }, x.ad)] : [],
      h('h2', {}, 'Worth asking them'), h('ul', {}, ['What does a normal day look like?', 'What would you want done in the first three months?', 'Why is the job open?', 'What happens next, and when?'].map(q => h('li', {}, q)))), h('div', { className: 'row end' }, h('button', { className: 'btn', onclick: () => print() }, 'Print it')));
  return [due.length ? [h('h2', {}, 'Might be worth a follow-up'), h('ul', { className: 'list sheet' }, due.map(([x, row]) => h('li', { className: 'answer' }, h('span', {}, `${[x.role, x.company].filter(Boolean).join(', ')}: sent ${daysSince(x.date)} days ago and no reply marked.`), h('div', { className: 'row' }, h('button', { className: 'btn', onclick: async () => { await navigator.clipboard.writeText(note(x)); say('Copied a short note. Paste it into an email and change what you like.'); } }, 'Copy a short note'), h('button', { className: 'btn', onclick: () => status(row, { chased: true }) }, 'Done')))))] : [],
    h('h2', {}, 'Jobs you\u2019ve applied for'), h('div', { className: 'sheet scroll' }, h('table', {}, h('tr', {}, ['Date', 'Company', 'Job', 'Where it\u2019s up to', ''].map(t => h('th', {}, t))),
      a.map((x, row) => h('tr', {}, h('td', {}, x.date), h('td', {}, x.company), h('td', {}, x.role), h('td', {}, h('select', { 'aria-label': 'Where it\u2019s up to', onchange: e => status(row, { status: e.target.value }) }, ['Sent', 'Interview', 'Offer', 'Said no', 'I pulled out'].map(s => h('option', { value: s, selected: s === x.status }, s)))), h('td', {}, h('button', { className: 'link', onclick: sheet(x, row) }, 'Get ready to talk to them')))))), h('div', { className: 'row', style: 'margin-top:14px' }, h('button', { className: 'btn', onclick: tidyUp }, 'Tidy your inbox')), tracker(), working(a)];
}
function settings() {
  let sure = false; const p = S.profile;
  const pick = h('input', { type: 'file', accept: '.json', hidden: true, onchange: async () => { try { const text = await pick.files[0].text(); if (!confirm('This replaces everything here now. Carry on?')) { pick.value = ''; return; } await ask('restore', { file: btoa([...new TextEncoder().encode(text)].map(c => String.fromCharCode(c)).join('')) }); say('Your backup is loaded.'); go('jobs'); } catch (e) { say(e.message, true); } pick.value = ''; } });
  return h('details', {}, h('summary', {}, 'Your files'), h('p', { style: 'margin-top:8px' }, 'Everything is in this folder on your computer: ', h('code', {}, S.folder)),
    assistantHelp(),
    h('details', {}, h('summary', {}, 'Fill in the tab you already have open'), h('p', { style: 'margin-top:8px' }, 'There\u2019s a small browser button you can add to Chrome, Edge or Brave. The \u201cextension\u201d folder has the steps. It will ask for this code once:'), h('div', { className: 'row' }, h('button', { className: 'btn', onclick: async () => { await navigator.clipboard.writeText(`${location.port}:${S.key}`); say('Copied. Paste it into the browser button.'); } }, 'Copy the code'))),
    h('div', { className: 'row', style: 'margin-top:16px' }, h('button', { className: 'btn', onclick: busy('Saving\u2026', async () => { await download((await ask('backup')).files[0]); say('Saved. Keep it somewhere private: it has your details in it.'); }) }, 'Save a backup'), h('button', { className: 'btn', onclick: () => pick.click() }, 'Load a backup'), pick,
      h('button', { className: 'btn risk', onclick: async e => { if (!sure) { sure = true; e.target.textContent = 'Yes, delete it all. This can\u2019t be undone'; return; } try { await ask('delete_everything', { sure: 'delete' }); say('All gone.'); go('resume'); } catch (error) { say(error.message, true); } } }, 'Delete everything')));
}
const speak = document.getElementById('lang');
async function language(code) { lang = code === 'en' ? {} : await (await fetch(`/lang/${code}.json`)).json(); document.documentElement.lang = code; localStorage.setItem('lang', code); speak.value = code; }
speak.onchange = async () => { await language(speak.value); go(S.step); };
ask('get').then(async r => { const was = localStorage.getItem('lang'); if (was === 'es') await language(was); Object.assign(S, { common: r.common, countries: r.countries, folder: r.folder, key: r.key, assistant: r.assistant }); Object.assign(S.job, S.profile.draft); go(S.profile.confirmed ? 'jobs' : has() ? 'check' : 'resume'); }).catch(e => say(e.message, true));
