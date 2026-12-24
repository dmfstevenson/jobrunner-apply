'use strict';
const where = new URLSearchParams(location.search).get('country');
if (where) document.querySelectorAll('.where').forEach(e => { e.textContent = where; });
const box = document.getElementById('a5'), list = document.getElementById('countries');
const names = ['Australia', 'Canada', 'France', 'Germany', 'India', 'Ireland', 'Malaysia', 'Netherlands', 'New Zealand', 'Philippines', 'Singapore', 'South Africa', 'United Kingdom', 'United States'];
const show = () => {
  list.replaceChildren(...names.filter(n => n.toLowerCase().includes(box.value.toLowerCase())).map(n => { const li = document.createElement('li'); li.setAttribute('role', 'option'); li.textContent = n; li.onclick = () => { box.value = n; list.hidden = true; }; return li; }));
  list.hidden = false;
};
box.onfocus = box.oninput = show;
box.onkeydown = e => { if (e.key === 'Escape') list.hidden = true; };
document.getElementById('form').onsubmit = e => {
  e.preventDefault(); document.body.dataset.submitted = 'yes';
  const missing = [...e.target.elements].filter(x => x.required && !x.validity.valid && x.type !== 'radio').length;
  alert(missing ? `A real form would stop here: ${missing} answers are still missing.` : 'Well done. On a real form, that would be sent. This one went nowhere.');
};
