const CYCLE = ['default', 'always', 'ignored'];
const STATE_TITLE = {
  default: '默认 — 跟随 ize.options',
  always: '启用 — 强制启用（覆盖 ize.options 中的禁用）',
  ignored: '忽略 — 跳过此规则',
};
const THEME_KEY = 'zfr-browse-theme';

let STATE = null;
let currentId = null;

function theme() {
  return document.documentElement.getAttribute('data-theme')
    || (window.ZFR_THEME_DEFAULT || 'light-gal');
}
function normalizeThemeId(t) {
  if (!t) return window.ZFR_THEME_DEFAULT || 'light-gal';
  if (t === 'dark') return 'dark-gal';
  if (t === 'light') return 'light-gal';
  return t;
}
function fillThemeSelect() {
  const sel = document.getElementById('theme');
  if (!sel || !window.ZFR_THEMES) return;
  const cur = theme();
  const groups = {};
  for (const t of window.ZFR_THEMES) {
    const g = t.group || t.type || 'other';
    (groups[g] || (groups[g] = [])).push(t);
  }
  sel.innerHTML = '';
  for (const [g, items] of Object.entries(groups)) {
    const og = document.createElement('optgroup');
    og.label = g;
    for (const t of items) {
      const opt = document.createElement('option');
      opt.value = t.id;
      opt.textContent = t.label;
      if (t.id === cur) opt.selected = true;
      og.appendChild(opt);
    }
    sel.appendChild(og);
  }
  sel.value = cur;
}
function setTheme(t) {
  t = normalizeThemeId(t);
  document.documentElement.setAttribute('data-theme', t);
  try { localStorage.setItem(THEME_KEY, t); } catch (e) {}
  const sel = document.getElementById('theme');
  if (sel && sel.value !== t) sel.value = t;
}
(function initTheme() {
  let t = window.ZFR_THEME_DEFAULT || 'light-gal';
  try { t = normalizeThemeId(localStorage.getItem(THEME_KEY) || t); } catch (e) {}
  document.documentElement.setAttribute('data-theme', t);
})();

function showAll() {
  return document.getElementById('show-all').checked;
}

function visibleRules() {
  const all = STATE.rules || [];
  if (showAll()) return all;
  return all.filter(r => !r.nop && (r.edit_count || 0) > 0);
}

function nextState(cur) {
  const i = CYCLE.indexOf(cur);
  return CYCLE[((i < 0 ? 0 : i) + 1) % CYCLE.length];
}

function applyTriState(cb, st) {
  cb.checked = st === 'always';
  cb.indeterminate = st === 'ignored';
  cb.dataset.state = st;
  cb.title = STATE_TITLE[st] || st;
  cb.setAttribute('aria-label', '规则状态: ' + (STATE_TITLE[st] || st));
  cb.className = 'tri ' + st;
}

async function loadData(refresh) {
  const el = document.getElementById('loading');
  el.hidden = false;
  try {
    const q = refresh ? '?refresh=1' : '';
    const r = await fetch('/api/data' + q);
    STATE = await r.json();
    const n = (STATE.rules || []).length;
    const v = visibleRules().length;
    document.getElementById('meta').textContent =
      'zfr ize — ' + (STATE.root || '') + '  lang=' + (STATE.lang || '') +
      '  (' + v + (v === n ? '' : '/' + n) + ' rules)';
    renderRules();
    const vis = visibleRules();
    if (vis.length) {
      const keep = currentId && vis.find(x => x.rule_id === currentId);
      selectRule(keep ? currentId : vis[0].rule_id);
    } else {
      currentId = null;
      document.getElementById('title').textContent = '';
      document.getElementById('docs').textContent = '';
      document.getElementById('diffs').innerHTML =
        '<p class="loading">No pending edits' +
        (showAll() ? '.' : ' (enable Show All to see nop rules).') + '</p>';
      document.getElementById('comments').textContent = '';
    }
  } finally {
    el.hidden = true;
  }
}

function renderRules() {
  const box = document.getElementById('rules');
  box.innerHTML = '';
  for (const rule of visibleRules()) {
    const st = rule.state || 'default';
    const row = document.createElement('div');
    row.className = 'rule' + (rule.rule_id === currentId ? ' active' : '');
    row.dataset.id = rule.rule_id;

    const lab = document.createElement('label');
    lab.className = 'tri-wrap';
    lab.title = STATE_TITLE[st] || st;
    lab.onclick = (ev) => ev.stopPropagation();

    const tri = document.createElement('input');
    tri.type = 'checkbox';
    tri.dataset.rid = rule.rule_id;
    applyTriState(tri, st);
    tri.onclick = (ev) => {
      // Prevent native toggle; we cycle ourselves.
      ev.preventDefault();
      ev.stopPropagation();
      cycleRuleState(rule.rule_id);
    };

    lab.appendChild(tri);

    const body = document.createElement('button');
    body.type = 'button';
    body.className = 'rule-body';
    body.innerHTML =
      '<span class="id">' + esc(rule.rule_id) + '</span>' +
      '<span class="code">' + esc(rule.code) + '</span>' +
      '<span class="n">' + (rule.edit_count || 0) + '</span>';
    body.onclick = () => selectRule(rule.rule_id);

    row.appendChild(lab);
    row.appendChild(body);
    box.appendChild(row);
  }
}

function patchLocalState(rid, state) {
  const rule = (STATE.rules || []).find(r => r.rule_id === rid);
  if (rule) rule.state = state;
  renderRules();
}

async function cycleRuleState(rid) {
  const rule = (STATE.rules || []).find(r => r.rule_id === rid);
  if (!rule) return;
  const cur = rule.state || 'default';
  const next = nextState(cur);
  patchLocalState(rid, next);
  try {
    const r = await fetch('/api/rule-state', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rule_id: rid, state: next }),
    });
    const j = await r.json();
    if (!j.ok) {
      patchLocalState(rid, cur);
      alert(j.error || 'rule-state failed');
    }
  } catch (err) {
    patchLocalState(rid, cur);
    alert(String(err));
  }
}

const sourceCache = {};
const sourcePick = {};

function installHighlightCss(css) {
  if (!css || document.getElementById('pygments-css')) return;
  const st = document.createElement('style');
  st.id = 'pygments-css';
  st.textContent = css;
  document.head.appendChild(st);
}

function paintSource(rid) {
  const files = sourceCache[rid] || [];
  const ul = document.getElementById('src-files');
  const box = document.getElementById('src-code');
  if (!ul || !box) return;
  if (!files.length) {
    ul.innerHTML = '';
    box.textContent = '(no source files)';
    return;
  }
  let pick = sourcePick[rid];
  if (!files.some(f => f.name === pick)) pick = files[0].name;
  sourcePick[rid] = pick;
  ul.innerHTML = files.map(f =>
    '<li><button type="button" class="src-file' + (f.name === pick ? ' active' : '') +
    '" data-name="' + esc(f.name) + '">' + esc(f.name) + '</button></li>'
  ).join('');
  const file = files.find(f => f.name === pick);
  box.innerHTML = file ? file.html : '';
  ul.querySelectorAll('.src-file').forEach(btn => {
    btn.onclick = () => {
      sourcePick[rid] = btn.dataset.name;
      paintSource(rid);
    };
  });
}

async function ensureSource(rid) {
  const on = document.getElementById('view-src').checked;
  document.getElementById('docs').hidden = on;
  document.getElementById('src-view').hidden = !on;
  if (!on || !rid) return;
  if (!sourceCache[rid]) {
    document.getElementById('src-code').textContent = '…';
    try {
      const r = await fetch('/api/rule-source?rule_id=' + encodeURIComponent(rid));
      const j = await r.json();
      if (!j.ok) throw new Error(j.error || 'source failed');
      installHighlightCss(j.css);
      sourceCache[rid] = j.files || [];
    } catch (err) {
      document.getElementById('src-code').textContent = String(err);
      return;
    }
  }
  paintSource(rid);
}

function selectRule(id) {
  currentId = id;
  const rule = (STATE.rules || []).find(r => r.rule_id === id);
  if (!rule) return;
  renderRules();
  const st = rule.state || 'default';
  document.getElementById('title').textContent =
    rule.rule_id + '  ' + rule.code + ' — ' + (rule.title || '');
  document.getElementById('title').title = STATE_TITLE[st] || st;
  const docs = rule.docs && rule.docs.sections
    ? rule.docs.sections.map(s => '## ' + s.title + '\n' + s.body).join('\n\n')
    : '';
  document.getElementById('docs').textContent = docs;
  const diffs = document.getElementById('diffs');
  diffs.innerHTML = (rule.diffs || []).map(d =>
    '<div><strong>' + esc(d.path) + '</strong> (' + esc(d.kind) + ') ' +
    esc(d.detail || '') + d.diff_html + '</div>'
  ).join('') || '<p class="loading">No pending edits for this rule.</p>';
  const c = rule.comments || {};
  document.getElementById('comments').textContent =
    [c.project, c.user].filter(Boolean).join('\n---\n') || '';
  ensureSource(id);
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

document.getElementById('refresh').onclick = () => loadData(true);
document.getElementById('show-all').onchange = () => {
  renderRules();
  const vis = visibleRules();
  if (!vis.length) {
    currentId = null;
    document.getElementById('title').textContent = '';
    document.getElementById('diffs').innerHTML =
      '<p class="loading">No pending edits (enable Show All to see nop rules).</p>';
    return;
  }
  if (!vis.find(r => r.rule_id === currentId)) {
    selectRule(vis[0].rule_id);
  }
};
document.getElementById('apply-all').onclick = async () => {
  await fetch('/api/apply-all', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
  });
  await loadData(true);
};
document.getElementById('apply-one').onclick = async () => {
  if (!currentId) return;
  await fetch('/api/apply', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: currentId }),
  });
  await loadData(true);
};
document.getElementById('comment-submit').onclick = async () => {
  const text = document.getElementById('comment').value;
  if (!currentId || !text.trim()) return;
  await fetch('/api/comment', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      rule_id: currentId,
      text,
      project_only: document.getElementById('proj-only').checked,
    }),
  });
  document.getElementById('comment').value = '';
  await loadData(true);
};

document.getElementById('theme').addEventListener('change', (e) => {
  setTheme(e.target.value);
});

document.getElementById('view-src').onchange = () => {
  if (currentId) ensureSource(currentId);
  else {
    const on = document.getElementById('view-src').checked;
    document.getElementById('docs').hidden = on;
    document.getElementById('src-view').hidden = !on;
  }
};

fillThemeSelect();
setTheme(theme());
loadData(false);
