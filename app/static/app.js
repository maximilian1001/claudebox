'use strict';
const TEXT = {
  en: { newChat: 'New chat', empty: 'No chats yet. Start one above.', projects: 'Projects', addProject: 'Add project', logout: 'Sign out',
    projectsHint: 'With the switch on, you can also start new chats for a project directly in the Claude app.',
    placeholder: 'Pick a chat on the left or start a new one.', openShell: 'Open a plain terminal', back: 'Back', actions: 'Actions', composer: 'Message', send: 'Send', password: 'Password', login: 'Sign in',
    project: 'Project', name: 'Name', optional: 'Optional', mode: 'Permissions', model: 'Model', effort: 'Effort', byClaude: 'Set by Claude Code', f_low: 'Low', f_medium: 'Medium', f_high: 'High', f_xhigh: 'Very high', f_max: 'Maximum', remote: 'Remote Control', remoteHint: 'Shows the chat in the Claude app and on claude.ai/code',
    worktree: 'Own working copy', worktreeHint: 'Git worktree with its own branch, so parallel chats do not collide', cancel: 'Cancel', dismiss: 'Dismiss', start: 'Start',
    repo: 'Repository', repoPh: 'owner/repo or URL, empty for a new project', folder: 'Folder name', folderPh: 'Taken from the repository', add: 'Add',
    running: 'Running', waiting: 'Confirm now', starting: 'Connecting …', stopped: 'Paused', off: 'Ended', failed: 'Ended with an error', noProject: 'No project (projects folder)', fromApp: 'Start from app', serverShell: 'Show terminal of the app connection', dense: 'Compact view', roomy: 'Large view',
    server: 'Accepts new chats from the Claude app', shell: 'Terminal', restart: 'Restart', restartQ: 'Restart this chat? The history stays, a running step is cancelled.',
    resume: 'Resume', open: 'Start', pause: 'Pause', stop: 'End', busyQ: 'Claude is working right now. Pause anyway? The running step is cancelled.', remove: 'Remove from list', removeQ: 'Remove this chat from the list? The branch and the Claude history stay.', rename: 'Rename',
    remoteOn: 'Turn on Remote Control', remoteOff: 'Turn off Remote Control', remoteOffQ: 'Turning it off restarts the chat. The history stays, a running step is cancelled.',
    remoteSent: 'Sent /remote-control to the chat', kept: 'Working copy has changes and was kept: ', c_connect: 'Connecting …', c_receive: 'Downloading', c_resolve: 'Unpacking', c_files: 'Writing files', cloneFailed: 'Cloning failed', notReady: 'still cloning', ready: 'Ready for chats: ', created: ' was created', retry: 'Try again', againQ: n => `This repository is already here as “${n}”. Clone it a second time?`, removeProject: 'Remove project', removed: ' was removed', renamed: 'New name: ', q_live: 'Open chats restart. Their history stays.', typeName: n => `Type ${n} to remove it anyway:`,
    r_folder: n => `Remove “${n}”? The folder with its working copies is deleted for good. The repository on GitHub or elsewhere stays.`, r_chats: n => n === 1 ? '1 chat ends and leaves the list.' : `${n} chats end and leave the list.`, r_busy: 'Claude is working in it right now.', r_server: 'Chats started from the Claude app end, too.',
    r_lost: 'Not saved anywhere else:', r_changes: n => n === 1 ? '1 uncommitted file' : `${n} uncommitted files`, r_commits: n => n === 1 ? '1 commit that was never pushed' : `${n} commits that were never pushed`, r_stashes: n => n === 1 ? '1 stash' : `${n} stashes`, r_unknown: 'Files that Git does not know, or could not check', r_ignored: 'Files ignored by Git are deleted as well: ', r_safe: 'All commits are pushed, nothing is uncommitted.', noClaude: 'Claude Code is not installed. Check the container log.', offline: 'No connection to the server',
    copy: 'Copy', copyTitle: 'Links and text', copyAll: 'Copy all text', copied: 'Copied', copyFailed: 'Blocked, select by hand', close: 'Close',
    lost: 'Connection lost', lostHint: 'Reconnecting automatically …', lostStuck: 'Several attempts failed.', reconnect: 'Reconnect', ended: 'Ended', pausedHint: 'You can read the history. Tap or scroll it to move this message aside.', emptyHint: 'There is no history yet.', older: 'Older messages are not shown.', newer: 'What is new',
    m_default: 'Ask before changes', m_acceptEdits: 'Edit files freely, ask for commands', m_plan: 'Plan only', m_auto: 'Auto', m_bypassPermissions: 'Never ask',
    e_bad_password: 'Wrong password', e_no_project: 'Project not found', e_bad_project: 'Invalid project name', e_bad_repo: 'Invalid repository', e_project_exists: 'A project with this name already exists', e_rename_failed: 'Could not rename the folder', e_project_changed: 'The project has just changed. Please check again',
    e_git_failed: 'Git failed', e_no_access: 'Repository not found or no access. For a private one, sign in first: open a terminal and run gh auth login', e_worktree_failed: 'Could not create the working copy', e_no_commit: 'A new project needs a first commit before it can have working copies', e_not_git: 'Project is not a Git repository', e_dir_missing: 'Folder no longer exists', e_timeout: 'Took too long', e_: 'That did not work' },
  de: { newChat: 'Neuer Chat', empty: 'Noch keine Chats. Starte oben einen.', projects: 'Projekte', addProject: 'Projekt hinzufügen', logout: 'Abmelden',
    projectsHint: 'Mit eingeschaltetem Schalter startest du neue Chats für ein Projekt auch direkt in der Claude-App.',
    placeholder: 'Wähle links einen Chat oder starte einen neuen.', openShell: 'Einfaches Terminal öffnen', back: 'Zurück', actions: 'Aktionen', composer: 'Nachricht', send: 'Senden', password: 'Passwort', login: 'Anmelden',
    project: 'Projekt', name: 'Name', optional: 'Optional', mode: 'Rechte', model: 'Modell', effort: 'Aufwand', byClaude: 'Vorgabe von Claude Code', f_low: 'Niedrig', f_medium: 'Mittel', f_high: 'Hoch', f_xhigh: 'Sehr hoch', f_max: 'Maximal', remote: 'Remote Control', remoteHint: 'Zeigt den Chat in der Claude-App und auf claude.ai/code',
    worktree: 'Eigene Arbeitskopie', worktreeHint: 'Git-Worktree mit eigenem Branch, damit sich parallele Chats nicht stören', cancel: 'Abbrechen', dismiss: 'Verwerfen', start: 'Starten',
    repo: 'Repository', repoPh: 'owner/repo oder URL, leer für ein neues Projekt', folder: 'Ordnername', folderPh: 'Wird vom Repository übernommen', add: 'Hinzufügen',
    running: 'Läuft', waiting: 'Noch bestätigen', starting: 'Verbindet …', stopped: 'Pausiert', off: 'Beendet', failed: 'Mit Fehler beendet', noProject: 'Ohne Projekt (Projektordner)', fromApp: 'Aus der App startbar', serverShell: 'Terminal der App-Verbindung zeigen', dense: 'Kompakte Ansicht', roomy: 'Große Ansicht',
    server: 'Nimmt neue Chats aus der Claude-App an', shell: 'Terminal', restart: 'Neu starten', restartQ: 'Chat neu starten? Der Verlauf bleibt, ein laufender Schritt wird abgebrochen.',
    resume: 'Fortsetzen', open: 'Starten', pause: 'Pausieren', stop: 'Beenden', busyQ: 'Claude arbeitet gerade. Trotzdem pausieren? Der laufende Schritt wird abgebrochen.', remove: 'Aus der Liste entfernen', removeQ: 'Chat aus der Liste entfernen? Branch und Claude-Verlauf bleiben erhalten.', rename: 'Umbenennen',
    remoteOn: 'Remote Control einschalten', remoteOff: 'Remote Control ausschalten', remoteOffQ: 'Beim Ausschalten startet der Chat neu. Der Verlauf bleibt, ein laufender Schritt wird abgebrochen.',
    remoteSent: '/remote-control an den Chat gesendet', kept: 'Arbeitskopie enthält Änderungen und bleibt liegen: ', c_connect: 'Verbindet …', c_receive: 'Laden', c_resolve: 'Entpacken', c_files: 'Dateien schreiben', cloneFailed: 'Klonen fehlgeschlagen', notReady: 'wird noch geklont', ready: 'Bereit für Chats: ', created: ' wurde angelegt', retry: 'Erneut versuchen', againQ: n => `Dieses Repository gibt es hier schon als „${n}“. Trotzdem ein zweites Mal klonen?`, removeProject: 'Projekt entfernen', removed: ' wurde entfernt', renamed: 'Neuer Name: ', q_live: 'Offene Chats starten dabei neu. Ihr Verlauf bleibt.', typeName: n => `Zum Entfernen trotzdem ${n} eintippen:`,
    r_folder: n => `„${n}“ entfernen? Der Ordner mit seinen Arbeitskopien wird endgültig gelöscht. Das Repository auf GitHub oder anderswo bleibt.`, r_chats: n => n === 1 ? '1 Chat wird beendet und aus der Liste entfernt.' : `${n} Chats werden beendet und aus der Liste entfernt.`, r_busy: 'Claude arbeitet dort gerade.', r_server: 'Auch Chats aus der Claude-App enden.',
    r_lost: 'Nirgendwo sonst gesichert:', r_changes: n => n === 1 ? '1 Datei ohne Commit' : `${n} Dateien ohne Commit`, r_commits: n => n === 1 ? '1 Commit, der nie gepusht wurde' : `${n} Commits, die nie gepusht wurden`, r_stashes: n => n === 1 ? '1 Stash' : `${n} Stashes`, r_unknown: 'Dateien, die Git nicht kennt oder nicht prüfen konnte', r_ignored: 'Von Git ignorierte Dateien werden mit gelöscht: ', r_safe: 'Alle Commits sind gepusht, nichts ist offen.', noClaude: 'Claude Code ist nicht installiert. Sieh ins Container-Log.', offline: 'Keine Verbindung zum Server',
    copy: 'Kopieren', copyTitle: 'Links und Text', copyAll: 'Ganzen Text kopieren', copied: 'Kopiert', copyFailed: 'Gesperrt, von Hand markieren', close: 'Schließen',
    lost: 'Verbindung unterbrochen', lostHint: 'Wird automatisch wiederhergestellt …', lostStuck: 'Mehrere Versuche haben nicht geklappt.', reconnect: 'Neu verbinden', ended: 'Beendet', pausedHint: 'Du kannst den Verlauf lesen. Tippe ihn an oder scrolle, dann rückt diese Meldung zur Seite.', emptyHint: 'Es gibt noch keinen Verlauf.', older: 'Ältere Nachrichten werden nicht angezeigt.', newer: 'Was ist neu',
    m_default: 'Vor Änderungen fragen', m_acceptEdits: 'Dateien frei, Befehle fragen', m_plan: 'Nur planen', m_auto: 'Auto', m_bypassPermissions: 'Nie fragen',
    e_bad_password: 'Falsches Passwort', e_no_project: 'Projekt nicht gefunden', e_bad_project: 'Ungültiger Projektname', e_bad_repo: 'Ungültiges Repository', e_project_exists: 'Ein Projekt mit diesem Namen gibt es schon', e_rename_failed: 'Der Ordner ließ sich nicht umbenennen', e_project_changed: 'Das Projekt hat sich gerade geändert. Bitte noch einmal prüfen',
    e_git_failed: 'Git-Fehler', e_no_access: 'Repository nicht gefunden oder kein Zugriff. Bei einem privaten zuerst anmelden: Terminal öffnen und gh auth login ausführen', e_worktree_failed: 'Arbeitskopie ließ sich nicht anlegen', e_no_commit: 'Ein neues Projekt braucht erst einen Commit, bevor es Arbeitskopien haben kann', e_not_git: 'Projekt ist kein Git-Repository', e_dir_missing: 'Ordner gibt es nicht mehr', e_timeout: 'Hat zu lange gedauert', e_: 'Das hat nicht geklappt' }
};
const lang = navigator.language.startsWith('de') ? 'de' : 'en';
const t = k => TEXT[lang][k] ?? k;
const $ = id => document.getElementById(id);
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const desktop = matchMedia('(min-width: 900px)');
let state = null, last = '', current = null, toastTimer;

document.documentElement.lang = lang;
document.querySelectorAll('[data-t]').forEach(e => { e.textContent = t(e.dataset.t); });
document.querySelectorAll('[data-tl]').forEach(e => { e.ariaLabel = t(e.dataset.tl); });
document.querySelectorAll('[data-tp]').forEach(e => { e.placeholder = t(e.dataset.tp); if (!e.labels?.length) e.ariaLabel = t(e.dataset.tp); });

function icon(name, cls = '') {
  const NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg'), use = document.createElementNS(NS, 'use');
  svg.setAttribute('class', ('i ' + cls).trim()); svg.setAttribute('aria-hidden', 'true'); use.setAttribute('href', '#i-' + name); svg.append(use);
  return svg;
}
// remembered per browser: compact on the PC, large on the phone
function setDense(on) {
  document.body.classList.toggle('dense', on);
  $('density').title = $('density').ariaLabel = t(on ? 'roomy' : 'dense'); $('density').replaceChildren(icon(on ? 'roomy' : 'dense'));
}
setDense(localStorage.getItem('dense') === '1');
$('density').onclick = () => { const on = !document.body.classList.contains('dense'); localStorage.setItem('dense', on ? '1' : ''); setDense(on); };
// the shape tells the state, not only the color; the text next to it says it too
const nameOf = c => c.name || t('newChat');
const stateOf = c => t(c.status === 'stopped' && c.kind !== 'chat' ? 'off' : c.status);
const statusIcon = s => { if (['waiting', 'starting'].includes(s)) s = 'running'; return icon(s, 'status s-' + s); };
function toast(msg, ms = 5000) {
  clearTimeout(toastTimer); $('toast').textContent = msg; $('toast').hidden = false;
  if (ms) toastTimer = setTimeout(() => { $('toast').hidden = true; }, ms);
}
async function api(path, body) {
  let r;
  try {
    r = await fetch('api/' + path, body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Claudebox': '1' }, body: JSON.stringify(body) });
  } catch { throw new Error(t('offline')); }
  const data = await r.json().catch(() => null);
  if (r.status === 401 && path !== 'login') { show('login'); throw new Error(''); }
  // an expired sign-in at an upstream proxy answers with its HTML page
  if (!data) { if (r.redirected || r.ok) location.reload(); throw new Error(t('offline')); }
  if (!r.ok) throw Object.assign(new Error((TEXT[lang]['e_' + data.error] || t('e_')) + (data.detail ? ': ' + data.detail : '')), { code: data.error, detail: data.detail });
  return data;
}
const act = fn => async (...a) => { try { await fn(...a); } catch (e) { if (e.message) toast(e.message); } };
function show(view) { document.body.dataset.view = view; $('login').hidden = view !== 'login'; }
function dialog(id) {
  return new Promise(res => { const d = $(id); d.returnValue = ''; d.addEventListener('close', () => res(d.returnValue), { once: true }); d.showModal(); });
}
async function ask(text, value) {
  $('askText').textContent = text; $('askInput').hidden = value === undefined; $('askInput').value = value ?? ''; $('askInput').ariaLabel = text;
  return (await dialog('askDialog')) === 'ok' ? (value === undefined ? true : $('askInput').value) : null;
}

async function refresh() {
  const s = await api('state'), done = (state?.clones ?? []).filter(c => !c.error && s.projects.some(p => p.name === c.name));
  state = s;
  if (done.length) { localStorage.setItem('project', done[0].name); toast(t('ready') + done.map(c => c.name).join(', ')); }
  renderClones();
  if (!$('login').hidden) route();
  const key = JSON.stringify({ ...s, clones: s.clones.map(c => c.name), chats: s.chats.map(c => ({ ...c, activity: 0 })) });
  if (key === last) return;
  last = key; render();
}
// updated in place: rebuilding a row every second would swallow clicks on its buttons
function renderClones() {
  const list = $('clones'), rows = new Map([...list.children].map(li => [li.dataset.key, li]));
  const post = (c, action) => act(async () => { await api(`clones/${encodeURIComponent(c.name)}/${action}`, {}); await refresh(); });
  const next = state.clones.map(c => {
    const key = c.name + (c.error ? ' failed' : ''), button = (label, action) => el('button', { className: 'quiet', textContent: t(label), ariaLabel: t(label) + ': ' + c.name, onclick: post(c, action) });
    const li = rows.get(key) ?? (c.error
      ? el('li', { className: 'failed' }, statusIcon('failed'), el('div', {}, el('b', { textContent: c.name }), el('small', { className: 's-failed', textContent: t('cloneFailed') }), el('small')), button('dismiss', 'cancel'), button('retry', 'retry'))
      : el('li', {}, el('div', {}, el('b', { textContent: c.name }), el('progress', { max: 100, ariaLabel: c.name }), el('small')),
        el('button', { className: 'quiet icon', title: t('cancel'), ariaLabel: t('cancel') + ': ' + c.name, onclick: post(c, 'cancel') }, icon('end'))));
    li.dataset.key = key;
    if (!c.error) li.querySelector('progress').value = c.percent;
    li.querySelector('div').lastChild.textContent = c.error ? (c.error === 'git_failed' && c.detail ? c.detail : t('e_' + c.error))
      : [t('c_' + c.step), c.step !== 'connect' && c.percent + ' %', c.size, c.speed].filter(Boolean).map(x => x.replaceAll(' ', '\u00a0')).join(' · ');
    return li;
  });
  if (next.length !== list.children.length || next.some((li, i) => li !== list.children[i])) list.replaceChildren(...next);
}
function render() {
  document.title = $('title').textContent = state.title;
  $('logout').hidden = !state.logout;
  $('banner').hidden = state.claude; $('banner').textContent = t('noClaude');
  const chats = state.chats.filter(c => c.kind !== 'server');
  $('empty').hidden = chats.length > 0;
  $('chats').replaceChildren(...chats.map(c => {
    const off = c.status === 'stopped', label = off || c.status === 'failed' ? (c.kind === 'chat' ? 'resume' : 'open') : c.kind === 'chat' ? 'pause' : 'stop';
    const open = el('button', { className: 'open', title: [nameOf(c), stateOf(c), c.project].filter(Boolean).join('\n'), onclick: () => { location.hash = c.id; } }, statusIcon(c.status), el('span', {}, el('b', { textContent: nameOf(c) }),
      el('small', {}, el('span', { className: 's-' + c.status, textContent: stateOf(c) }), c.project ? el('span', { className: 'in' }, el('i', { textContent: ' · ' }), c.project) : '')));
    const toggle = el('button', { className: 'quiet icon', title: t(label), ariaLabel: t(label) + ': ' + nameOf(c), onclick: act(async () => {
      if (label === 'pause' || label === 'stop') { if (!await pause(c)) return; } else await api(`chats/${c.id}/restart`, {});
      await refresh(); if (c.id === current && c.status === 'failed') reloadFrame();
    }) }, icon(label === 'pause' ? 'pause' : label === 'stop' ? 'end' : 'play'));
    return el('li', { className: c.id === current ? 'current' : '' }, open, el('span', { className: 'acts' }, toggle, el('button', { className: 'quiet icon', title: t('actions'), ariaLabel: t('actions') + ': ' + nameOf(c), onclick: () => menu(c.id) }, icon('more'))));
  }));
  $('projects').replaceChildren(...state.projects.map(p => {
    const srv = state.chats.find(c => c.kind === 'server' && c.project === p.name), on = ['running', 'waiting', 'starting'].includes(srv?.status);
    const box = el('input', { type: 'checkbox', checked: on, onchange: act(async () => {
      box.disabled = true;
      try {
        if (on) await api(`chats/${srv.id}/stop`, {}); else location.hash = (await api('chats', { kind: 'server', project: p.name, name: p.name })).id;
      } finally { last = ''; await refresh(); }
    }) });
    const failed = srv?.status === 'failed';
    const li = el('li', {}, el('label', { className: 'switch', title: t('fromApp') }, el('span', {}, el('b', { textContent: p.name }),
      el('small', { className: failed ? 's-failed' : '', textContent: t(failed || srv?.status === 'starting' ? srv.status : 'fromApp') })), box));
    if (failed) li.prepend(statusIcon('failed'));
    const waiting = srv?.status === 'waiting';
    li.append(el('button', { className: 'quiet icon more', title: t('actions'), ariaLabel: t('actions') + ': ' + p.name, onclick: () => projectMenu(p.name) }, icon('more')));
    if (waiting) li.append(el('button', { className: 'quiet confirm', ariaLabel: t('waiting') + ': ' + p.name, onclick: () => { location.hash = srv.id; } }, t('waiting'), icon('next')));
    return li;
  }));
  if ($('newDialog').open) fillProjects($('nProject').value);
  $('version').hidden = !state.version;
  $('version').textContent = `claudebox ${state.version} · ${t('newer')}`; $('version').href = 'https://github.com/maximilian1001/claudebox/releases/tag/v' + state.version;
  if (current) { syncPaused(); termHeader(); }
}
async function pause(c) {
  if (c.busy && !await ask(t('busyQ'))) return false;
  await api(`chats/${c.id}/stop`, {});
  return true;
}

function termHeader() {
  const c = state.chats.find(x => x.id === current);
  $('termName').textContent = c ? nameOf(c) : '';
  $('termStatus').replaceChildren(...(c ? [statusIcon(c.status)] : [])); $('termState').textContent = c ? stateOf(c) : '';
  $('termRemote').hidden = !c || c.kind !== 'chat' || c.remote || paused;
  $('copy').hidden = paused;
  $('termRemote').textContent = t('remote');
  renderNotice();
}
// A paused chat shows its history instead of the terminal, until it is resumed
let paused = false, aside = false;
function syncPaused(off = state.chats.some(c => c.id === current && c.status === 'stopped')) {
  if (off === paused) return;
  paused = off; aside = false; document.body.classList.toggle('paused', off); $('history').replaceChildren();
  if (off) { setLink(''); loadFrame('about:blank'); loadHistory(current); } else if (current) { link.tries = 0; setLink(''); loadFrame(termUrl()); }
}
const loadHistory = act(async id => {
  const h = await api(`chats/${id}/history`);
  if (!paused || current !== id) return;
  const box = $('history');
  box.replaceChildren(...(h.more ? [el('p', { className: 'tool', textContent: t('older') })] : []), ...h.items.map(m => el('p', { className: m.role }, ...rich(m.text))));
  box.scrollTop = box.scrollHeight; box.dataset.top = box.scrollTop; renderNotice();
});
// just enough Markdown to read it well; everything is inserted as text, never as HTML
const rich = text => text.split(/(```[^\n]*\n[\s\S]*?(?:```|(?![\s\S]))\n?|`[^`\n]+`|\*\*[^*\n]+\*\*|^#{1,6} .+$|https?:\/\/[^\s<>"'`)\]]*[^\s<>"'`)\].,;:!?*])/m).map(x =>
  x.startsWith('```') ? el('code', { className: 'block', textContent: x.replace(/^```[^\n]*\n/, '').replace(/\n?```\n?$/, '') })
    : /^`.+`$/.test(x) ? el('code', { textContent: x.slice(1, -1) })
      : /^\*\*.+\*\*$/.test(x) ? el('b', { textContent: x.slice(2, -2) })
        : /^#{1,6} /.test(x) ? el('b', { textContent: x.replace(/^#+ /, '') })
          : /^https?:\/\//.test(x) ? el('a', { href: x, target: '_blank', rel: 'noopener noreferrer', textContent: x }) : x);
function moveAside() { if (paused && !aside && $('history').childElementCount) { aside = true; renderNotice(); } }
$('history').onclick = moveAside;
$('history').onscroll = () => { if (Math.abs($('history').scrollTop - $('history').dataset.top) > 8) moveAside(); };

// The connection of the open terminal. down: '' connected, 'try' reconnecting, 'stuck' gave up, 'ended' session is over
const link = { down: '', tries: 0, timer: 0, since: 0 };
function setLink(down) { link.down = down; link.since ||= Date.now(); if (!down) { clearTimeout(link.timer); link.since = 0; } renderNotice(); }
function renderNotice() {
  const c = state?.chats.find(x => x.id === current), failed = !paused && !link.down && c?.status === 'failed';
  // a short interruption, such as returning from another app, needs no message
  const brief = link.down === 'try' && Date.now() - link.since < 700;
  $('notice').hidden = !current || brief || !(link.down || failed || paused);
  if (brief) setTimeout(renderNotice, 750);
  if ($('notice').hidden) return;
  $('notice').className = failed || aside ? 'bar' : paused ? 'see' : '';
  const over = paused || failed || link.down === 'ended', again = !c ? 'back' : failed ? 'restart' : c.kind === 'chat' ? 'resume' : 'open', kind = paused ? 'paused' : link.down + failed;
  if ($('noticeIcon').dataset.kind !== kind) {
    $('noticeIcon').dataset.kind = kind;
    $('noticeIcon').replaceChildren(link.down === 'try' ? el('div', { className: 'spin' }) : statusIcon(paused || link.down === 'ended' ? 'stopped' : 'failed'));
  }
  $('noticeTitle').textContent = paused ? stateOf(c) : t(failed ? 'failed' : link.down === 'ended' ? 'ended' : 'lost');
  $('noticeHint').textContent = failed || aside || link.down === 'ended' ? '' : paused ? (c.kind !== 'chat' ? '' : t($('history').childElementCount ? 'pausedHint' : 'emptyHint')) : t(link.down === 'try' ? 'lostHint' : 'lostStuck');
  $('noticeButton').textContent = t(over ? again : 'reconnect');
  $('noticeButton').onclick = act(async () => {
    if (!over) { link.tries = 0; return reconnect(); }
    if (!c) { location.hash = ''; return; }
    await api(`chats/${c.id}/restart`, {}); 
    const was = paused; await refresh();
    if (!was) reloadFrame(); // leaving the paused view loads the terminal by itself
  });
}
async function reconnect() {
  clearTimeout(link.timer);
  if (!current || paused) return;
  const id = current;
  setLink('try');
  try { await refresh(); } catch { if (current === id) link.timer = setTimeout(reconnect, 2500); return; }
  if (current !== id || paused) return;
  if (!state.chats.some(x => x.id === id)) return setLink('ended');
  if (link.tries++ >= 4) return setLink('stuck');
  loadFrame(termUrl());
}
// ttyd reports in a plain box of its own; hide that and show the message in our style
function watchLink(win, onLost) {
  const hide = async () => {
    for (let i = 0; i < 100 && !win.term?.element; i++) await new Promise(r => setTimeout(r, 50));
    const root = win.term?.element;
    if (!root) return onLost();
    const check = () => root.querySelectorAll(':scope > div:not([class])').forEach(box => {
      box.style.setProperty('display', 'none', 'important');
      if (box.textContent.startsWith('Press')) onLost(); else if (box.textContent === '✂') toast(t('copied'), 1200);
    });
    new win.MutationObserver(check).observe(root, { childList: true }); check();
  };
  hide();
}
const termUrl = () => `term/?arg=${current}&fontSize=${(state?.font || 13) + (desktop.matches ? 1 : 0)}`;
function route() {
  const id = location.hash.slice(1);
  if (/^[0-9a-f]{8}$/.test(id)) {
    show('term');
    if (current !== id) {
      if (paused) { current = null; syncPaused(false); }
      current = id; link.tries = 0; setLink('');
      if (state?.chats.some(c => c.id === id && c.status === 'stopped')) syncPaused(true); else loadFrame(termUrl());
    }
  } else { current = null; if (paused) syncPaused(false); setLink(''); loadFrame('about:blank'); show('home'); }
  if (state) render();
}
const setRemote = act(async c => {
  if (c.remote && !await ask(t('remoteOffQ'))) return;
  await api(`chats/${c.id}/remote`, { on: !c.remote });
  if (!c.remote && c.status === 'running') toast(t('remoteSent')); else if (current === c.id && !paused) reloadFrame();
  await refresh();
});
function loadFrame(url) { $('frame').classList.remove('ready'); $('frame').src = url; }
function reloadFrame() { if (current) { setLink(''); loadFrame('about:blank'); setTimeout(() => { if (current) loadFrame(termUrl()); }, 400); } }
const menu = act(async id => {
  const c = state.chats.find(x => x.id === id); if (!c) return;
  const items = [], fns = [];
  const add = (label, fn, cls = '') => items.push(el('button', { value: String(items.length), className: cls, textContent: t(label) })) && fns.push(fn);
  const post = (action, body = {}) => api(`chats/${id}/${action}`, body);
  const back = () => { if (current === id) location.hash = ''; };
  if (c.kind === 'chat') add(c.remote ? 'remoteOff' : 'remoteOn', () => setRemote(c));
  add('rename', async () => { const n = await ask(t('rename'), nameOf(c)); if (n) await post('rename', { name: n }); });
  if (c.status !== 'stopped') add('restart', async () => { if (await ask(t('restartQ'))) { await post('restart'); if (current === id) reloadFrame(); } });
  add('remove', async () => { if (await ask(t('removeQ'))) { const r = await post('delete'); back(); if (r.kept) toast(t('kept') + r.kept, 9000); } }, 'danger');
  $('menuTitle').textContent = nameOf(c);
  $('menuInfo').textContent = [stateOf(c), c.project, c.remote && c.kind === 'chat' && t('remote'), c.branch].filter(Boolean).join('\n'); $('menuItems').replaceChildren(...items);
  const v = await dialog('menuDialog');
  if (v !== '') { await fns[+v](); await refresh(); }
});

const projectMenu = act(async name => {
  $('menuTitle').textContent = name; $('menuInfo').textContent = '';
  const srv = state.chats.find(c => c.kind === 'server' && c.project === name && c.status !== 'stopped');
  $('menuItems').replaceChildren(...(srv ? [el('button', { value: 'open', textContent: t('serverShell') })] : []), el('button', { value: 'rename', textContent: t('rename') }), el('button', { value: 'remove', className: 'danger', textContent: t('removeProject') }));
  const what = await dialog('menuDialog');
  if (what === '') return;
  if (what === 'open') { location.hash = srv.id; return; }
  const url = `projects/${encodeURIComponent(name)}/`, { loss, chats, live, server, busy } = await api(url + 'check', {});
  const open = state.chats.some(c => c.id === current && c.project === name);
  if (what === 'rename') {
    const n = (await ask([t('rename'), live && t('q_live'), busy && t('r_busy'), server && t('r_server')].filter(Boolean).join('\n'), name))?.trim();
    if (!n || n === name) return;
    const r = await api(url + 'rename', { name: n });
    if (localStorage.getItem('project') === name) localStorage.setItem('project', r.name);
    await refresh(); if (open && !paused) reloadFrame();
    return toast(t('renamed') + r.name);
  }
  const lost = [...['changes', 'commits', 'stashes'].filter(k => loss[k]).map(k => t('r_' + k)(loss[k])), loss.unknown && t('r_unknown')].filter(Boolean);
  const text = [t('r_folder')(name), [chats && t('r_chats')(chats), busy && t('r_busy'), server && t('r_server')].filter(Boolean).join(' '),
    lost.length ? t('r_lost') + lost.map(x => '\n• ' + x).join('') : t('r_safe'),
    loss.ignored.length && t('r_ignored') + loss.ignored.slice(0, 4).join(', ') + (loss.ignored.length > 4 ? ' …' : ''), lost.length && t('typeName')(name)].filter(Boolean).join('\n\n');
  const answer = await ask(text, lost.length ? '' : undefined);
  if (answer !== true && answer?.trim() !== name) return;
  await api(url + 'remove', { seen: loss });
  if (open) location.hash = '';
  if (localStorage.getItem('project') === name) localStorage.removeItem('project');
  await refresh(); toast(name + t('removed'));
});

function syncWorktree() {
  const p = state.projects.find(x => x.name === $('nProject').value);
  $('nWorktreeRow').hidden = !p?.git;
  $('nWorktree').checked = !!p?.git && state.chats.some(c => c.project === p.name && c.kind === 'chat' && c.status === 'running');
}
function fillProjects(selected) {
  const clones = state.clones.filter(c => !c.error), names = JSON.stringify([state.projects.map(p => p.name), clones.map(c => c.name)]);
  if ($('nProject').dataset.names !== names) {
    $('nProject').dataset.names = names;
    $('nProject').replaceChildren(...state.projects.map(p => new Option(p.name, p.name)), new Option(t('noProject'), ''),
      ...clones.map(c => Object.assign(new Option(`${c.name} (${t('notReady')})`, c.name), { disabled: true })));
  }
  $('nProject').value = state.projects.some(p => p.name === selected) ? selected : selected === '' ? '' : state.projects[0]?.name ?? '';
}
$('new').onclick = act(async () => {
  await refresh();
  fillProjects(localStorage.getItem('project'));
  $('nMode').replaceChildren(...state.modes.map(m => new Option(t('m_' + m), m))); $('nMode').value = state.defaults.mode;
  $('nModel').replaceChildren(...state.models.map(m => new Option(/^[a-z]+$/.test(m) ? m[0].toUpperCase() + m.slice(1) : m, m)), new Option(t('byClaude'), '')); $('nModel').value = state.defaults.model;
  $('nEffort').replaceChildren(...state.efforts.map(e => new Option(t('f_' + e), e)), new Option(t('byClaude'), '')); $('nEffort').value = state.defaults.effort;
  $('nRemote').checked = state.defaults.remote; $('nName').value = ''; syncWorktree();
  if (await dialog('newDialog') !== 'ok') return;
  const project = $('nProject').value;
  localStorage.setItem('project', project);
  const r = await api('chats', { project, name: $('nName').value, mode: $('nMode').value, model: $('nModel').value, effort: $('nEffort').value, remote: $('nRemote').checked, worktree: !$('nWorktreeRow').hidden && $('nWorktree').checked });
  await refresh(); location.hash = r.id;
});
$('nProject').onchange = syncWorktree;
$('addProject').onclick = act(async () => {
  $('pRepo').value = $('pName').value = '';
  if (await dialog('projectDialog') !== 'ok') return;
  const body = { repo: $('pRepo').value, name: $('pName').value };
  let r;
  try { r = await api('projects', body); } catch (e) {
    if (e.code !== 'repo_exists') throw e;
    if (!await ask(t('againQ')(e.detail))) return;
    r = await api('projects', { ...body, again: true });
  }
  if (!r.cloning) { localStorage.setItem('project', r.name); toast(r.name + t('created')); }
  await refresh();
  if (r.cloning) $('clones').scrollIntoView({ block: 'nearest' });
});
$('shell').onclick = act(async () => { const r = await api('chats', { kind: 'shell', name: t('shell') }); await refresh(); location.hash = r.id; });
async function toClipboard(text, button, label) {
  let ok = false;
  try { await navigator.clipboard.writeText(text); ok = true; } catch { // no permission or no HTTPS: the older way
    const box = el('textarea', { value: text, readOnly: true, className: 'offscreen' });
    button.closest('dialog').append(box); box.focus(); box.setSelectionRange(0, text.length);
    ok = document.execCommand('copy'); box.remove(); button.focus();
  }
  button.textContent = t(ok ? 'copied' : 'copyFailed');
  setTimeout(() => { button.textContent = t(label); }, 2500);
}
$('copy').onclick = act(async () => {
  const r = await api(`chats/${current}/text`);
  $('copyText').textContent = r.text;
  $('links').replaceChildren(...r.links.map(l => el('li', {}, el('a', { href: l, target: '_blank', rel: 'noopener noreferrer', textContent: l }),
    el('button', { className: 'quiet', textContent: t('copy'), onclick: e => toClipboard(l, e.target, 'copy') }))));
  $('copyDialog').showModal(); $('copyText').scrollTop = $('copyText').scrollHeight;
});
$('copyAll').onclick = () => toClipboard($('copyText').textContent, $('copyAll'), 'copyAll');
$('back').onclick = () => { location.hash = ''; };
$('termMenu').onclick = () => menu(current);
$('termRemote').onclick = () => setRemote(state.chats.find(c => c.id === current));
$('logout').onclick = act(async () => { await api('logout', {}); location.reload(); });
$('login').onsubmit = act(async e => { e.preventDefault(); await api('login', { password: $('password').value }); $('password').value = ''; await refresh(); route(); });
document.querySelectorAll('[data-key]').forEach(b => {
  b.onpointerdown = e => e.preventDefault(); // keep the on-screen keyboard open
  b.onclick = act(() => api(`chats/${current}/key`, { key: b.dataset.key }));
});
const grow = () => { const x = $('text'); x.style.height = 'auto'; x.style.height = x.scrollHeight + 2 + 'px'; };
$('text').oninput = grow;
$('text').onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && matchMedia('(pointer: fine)').matches) { e.preventDefault(); $('composer').requestSubmit(); } };
$('composer').onsubmit = act(async e => {
  e.preventDefault();
  const text = $('text').value; $('text').value = ''; grow();
  try { await api(`chats/${current}/text`, { text, enter: true }); } catch (err) { $('text').value = text; grow(); throw err; }
});
// The terminal sees only the first line of a broken link: look up the full address before opening it
function completeLinks(win, id) {
  const open = win.open.bind(win);
  win.open = first => {
    const tab = open();
    if (!tab) return null;
    tab.opener = null;
    const go = async url => {
      let full = String(url);
      try {
        const { links } = await api(`chats/${id}/text`);
        if (!links.includes(full)) full = links.find(l => l.startsWith(full)) ?? full;
      } catch { /* open what the terminal found */ }
      if (/^https?:/.test(full)) tab.location.href = full; else tab.close();
    };
    if (first) go(first);
    return { set opener(_) {}, location: { set href(url) { go(url); } } };
  };
}
// The terminal measures its font once, so the bundled one has to be loaded first and then set again.
async function useFont(win) {
  const load = (family, file, weight) => new win.FontFace(family, `url(${new URL(file, location.href)})`, { weight }).load();
  const fonts = await Promise.all([
    load('ClaudeboxMono', 'jetbrains-mono-nerd-3.5.1-regular.woff2', '400'),
    load('ClaudeboxMono', 'jetbrains-mono-nerd-3.5.1-bold.woff2', '700'),
    load('ClaudeboxSymbols', 'claudebox-symbols-1.woff2', '400 700'), // symbols the first one lacks
  ]);
  fonts.forEach(f => win.document.fonts.add(f));
  for (let i = 0; i < 100 && !win.term?.element; i++) await new Promise(r => setTimeout(r, 50));
  let family = win.term?.options.fontFamily;
  if (!family) return;
  if (!family.includes('ClaudeboxSymbols')) family += ', ClaudeboxSymbols'; // another font is configured
  win.term.options.fontFamily = 'monospace'; win.term.options.fontFamily = family; win.term.fit?.();
}
// Android keyboards rewrite whole words (autocorrect), and the terminal then sends everything typed so far once more.
// So it gets another input field there: one that was a password field, which makes keyboards leave the text alone. It is
// emptied after every input, so even a keyboard that ignores this finds nothing to rewrite.
async function plainInput(win) {
  for (let i = 0; i < 100 && !win.term?.textarea; i++) await new Promise(r => setTimeout(r, 50));
  const { term } = win, area = term?.textarea;
  if (!area) return;
  const box = win.document.createElement('input'), FILL = '  '; // something to delete, or backspace goes unnoticed
  let composing = false;
  box.type = 'password'; area.after(box); box.type = 'text';
  Object.entries({ autocomplete: 'off', autocorrect: 'off', autocapitalize: 'none', spellcheck: 'false', enterkeyhint: 'enter', 'aria-label': area.ariaLabel || 'Terminal' }).forEach(a => box.setAttribute(...a));
  box.style.cssText = 'position:absolute;top:0;left:0;width:1px;height:1px;padding:0;border:0;opacity:0;font-size:16px;pointer-events:none';
  const send = text => { if (text) term.input(text, true); };
  const reset = () => { box.value = FILL; box.setSelectionRange(FILL.length, FILL.length); };
  // what is in the field now, compared to the filler
  const flush = () => {
    const v = box.value;
    if (v.startsWith(FILL)) send(v.slice(FILL.length)); else send('\x7f'.repeat(Math.max(1, FILL.length - v.length)) + v.trimStart());
    reset();
  };
  area.focus = () => box.focus({ preventScroll: true });
  area.addEventListener('focus', e => { if (e.isTrusted) box.focus({ preventScroll: true }); });
  box.addEventListener('focus', () => { reset(); area.dispatchEvent(new win.FocusEvent('focus')); });
  box.addEventListener('blur', () => { composing = false; area.dispatchEvent(new win.FocusEvent('blur')); });
  box.addEventListener('compositionstart', () => { composing = true; });
  box.addEventListener('compositionend', () => { composing = false; flush(); });
  box.addEventListener('input', e => { e.stopPropagation(); if (!composing && box.value !== FILL) flush(); });
  box.addEventListener('paste', e => { e.preventDefault(); e.stopPropagation(); term.paste(e.clipboardData.getData('text/plain')); });
  box.addEventListener('keydown', e => {
    e.stopPropagation();
    if (e.isComposing || e.keyCode === 229 || (e.key.length === 1 && !e.ctrlKey && !e.altKey && !e.metaKey)) return; // arrives as input
    e.preventDefault();
    area.dispatchEvent(new win.KeyboardEvent('keydown', { key: e.key, code: e.code, keyCode: e.keyCode, ctrlKey: e.ctrlKey, altKey: e.altKey, shiftKey: e.shiftKey, metaKey: e.metaKey, cancelable: true }));
  });
}
// The terminal only scrolls with a mouse wheel, so turn swipes into wheel events
$('frame').onload = () => {
  const doc = $('frame').contentDocument, id = current; let y = null;
  if (!doc) { if (current) link.timer = setTimeout(reconnect, link.down ? 2500 : 0); return; } // offline, or a sign-in page: the API call notices
  if (!current || doc.URL === 'about:blank') return;
  doc.documentElement.style.colorScheme = 'dark'; // dark scroll bar next to the terminal
  completeLinks($('frame').contentWindow, current);
  if (/Android/.test(navigator.userAgent)) plainInput($('frame').contentWindow);
  const wait = ms => new Promise(r => setTimeout(r, ms));
  // without the font the system font stays; a slow connection must not hide the terminal for long
  Promise.race([useFont($('frame').contentWindow).catch(() => {}).then(() => wait(150)), wait(3000)])
    .then(() => {
      if (current !== id || $('frame').contentWindow.document !== doc) return;
      up = true;
      if (gone) return reconnect();
      $('frame').classList.add('ready'); setLink(''); setTimeout(() => { if (!gone) link.tries = 0; }, 10000);
    });
  let up = false, gone = false;
  watchLink($('frame').contentWindow, () => { if (!gone && $('frame').contentDocument === doc) { gone = true; if (up) reconnect(); } });
  if (matchMedia('(pointer: fine)').matches) $('frame').contentWindow.focus();
  // the terminal would send Ctrl+V as a control character; keep it away so that the browser pastes
  doc.addEventListener('keydown', e => { if (e.ctrlKey && !e.altKey && e.key.toLowerCase() === 'v') e.stopImmediatePropagation(); }, true);
  doc.addEventListener('touchstart', e => { y = e.touches.length === 1 ? e.touches[0].clientY : null; }, { capture: true, passive: true });
  doc.addEventListener('touchmove', e => {
    if (y === null) return;
    e.preventDefault(); e.stopPropagation();
    const p = e.touches[0], target = doc.querySelector('.xterm-screen');
    for (; target && Math.abs(p.clientY - y) >= 30; y += Math.sign(p.clientY - y) * 30)
      target.dispatchEvent(new WheelEvent('wheel', { deltaY: Math.sign(y - p.clientY), deltaMode: 1, clientX: p.clientX, clientY: p.clientY, bubbles: true, cancelable: true }));
  }, { capture: true, passive: false });
};
addEventListener('hashchange', route);
const tick = act(async () => { if (!link.down) await refresh(); }); // while disconnected, reconnect() asks
refresh().then(route, e => { if (e.message) toast(e.message); });
setInterval(() => { if (!document.hidden && $('login').hidden) tick(); }, 4000);
setInterval(() => { if (!document.hidden && $('login').hidden && state?.clones.some(c => !c.error)) tick(); }, 1000); // a clone is running
document.addEventListener('visibilitychange', () => { if (!document.hidden && link.down === 'try') reconnect(); });
document.addEventListener('visibilitychange', () => { if (!document.hidden && $('login').hidden) tick(); });
// A click next to a dialog closes it, unless something was typed. It has to start there too: selecting text may end outside.
document.querySelectorAll('dialog').forEach(d => {
  let started = false, typed = false;
  const outside = e => { const r = d.getBoundingClientRect(); return e.target === d && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom); };
  d.addEventListener('pointerdown', e => { started = outside(e); });
  d.addEventListener('input', e => { typed ||= e.target.matches('input:not([type=checkbox]), textarea'); });
  d.addEventListener('close', () => { typed = false; });
  d.addEventListener('click', e => { if (started && outside(e) && !typed) d.close(''); });
});
document.querySelectorAll('[data-close]').forEach(b => { b.onclick = () => b.closest('dialog').close(''); });
