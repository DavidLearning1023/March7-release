"""S18 面板的本地模板和资源。来自库的字符串只经 HTML 转义进入页面。"""

from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any

from March7 import maintenance
from March7.control.conversation import erase_verification_label
from March7.diagnostics import library_identifier
from March7.schemas import Memory
from March7.store import ManagementDetail, MemoryStore

PAGE_SIZE = 25
STATUSES = {"active": "有效", "aging": "较少使用", "archived": "已归档", "superseded": "已被纠正或取代", "merged": "已合并"}
ACTIONS = {"fix": "纠正", "archive": "归档", "restore": "恢复", "erase": "永久擦除"}
PROFILE_FIELDS = {
    "nickname": "昵称", "preferredName": "称呼", "occupation": "职业", "longTermInterests": "长期兴趣",
    "language": "语言", "permanentNote": "长期备注",
}


def e(value: object) -> str:
    return escape("" if value is None else str(value), quote=True)


def hidden(name: str, value: str) -> str:
    return f'<input type="hidden" name="{name}" value="{e(value)}">'


def fmt_time(value: int | None) -> str:
    if value is None:
        return "—"
    try:
        return datetime.fromtimestamp(value, timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
    except (ValueError, OSError, OverflowError):
        return "—"


SHELL = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>March7 记忆面板</title><link rel="stylesheet" href="/panel.css">
<script src="/panel.js" defer></script></head><body>
<header class="top"><div class="frame brand"><span class="mark" aria-hidden="true"><span></span></span>
<h1>March7 <span>记忆面板</span></h1></div></header>
<main class="frame"><nav aria-label="记忆面板导航" id="navigation" hidden>
<div class="nav-group" role="group" aria-label="浏览记忆">
<button data-go="list" data-section="personal">个人记忆</button>
<button data-go="list" data-section="project">项目</button>
<button data-go="profile">画像</button>
<button data-go="list" data-section="history">历史</button>
</div><div class="nav-group" role="group" aria-label="工具与设置">
<button data-go="maintenance">记忆体检</button>
<button data-go="receipts">擦除回执</button>
<button data-go="diagnostics">记忆诊断</button>
<button data-go="settings-view">设置与切换库</button>
</div></nav><div id="feedback" role="alert" tabindex="-1" hidden></div>
<p id="loading" role="status"></p>
<section id="view"><h2>正在打开记忆库</h2>
<p>请从 March7 的桌面入口或宿主重新打开以建立本机会话。</p></section>
<noscript>本机管理会话需要浏览器启用 JavaScript。</noscript></main></body></html>"""


CSS = """
:root {
  color-scheme: light; font: 16px/1.6 "Microsoft YaHei UI", "PingFang SC", system-ui, sans-serif;
  --ink: #192841; --muted: #53627a; --blue: #294b97; --pink: #fbeaf4;
  --sky: #e9f3ff; --line: #dbe4f1; --shadow: 0 10px 32px #233a6a0b;
  color: var(--ink); background: #f6f8fd;
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; min-height: 100vh; background: radial-gradient(ellipse at 92% 0, #faeaf5, transparent 33rem); }
.frame { width: min(100% - 2rem, 66rem); margin-inline: auto; }
.top { background: linear-gradient(102deg, #e5f2ff, #f9e5f2); border-bottom: 1px solid var(--line); }
.brand { display: flex; align-items: center; gap: .85rem; padding-block: 1rem; }
.brand h1 span { font-weight: 550; margin-inline-start: .3rem; }
.mark { display: block; position: relative; flex: none; width: 2.65rem; height: 2.65rem;
        border-radius: .8rem; border: 1px solid #fff; background: #ffffffb3; box-shadow: 0 4px 12px #7653a620; }
/* 一叠照片组成记忆相册，前卡保留照片的留白边。 */
.mark::before, .mark > span { position: absolute; width: 1.3rem; height: 1.48rem;
        border: 1px solid #6280ab; border-radius: .26rem; }
.mark::before { content: ""; top: .4rem; left: .41rem; transform: rotate(-14deg); background: #cce6fb; }
.mark > span { top: .63rem; left: .84rem; transform: rotate(9deg); background: #fff; }
.mark > span::before { content: ""; position: absolute; inset: .17rem .14rem .36rem; border-radius: .12rem;
        background: radial-gradient(circle at 72% 26%, #fff8fc 12%, transparent 14%),
                    linear-gradient(147deg, #f5d4e8 48%, #b9d9f4 49%); }
h1, h2, h3, p { margin: 0; }
h1 { font-size: 1.05rem; }
h2 { font-size: clamp(1.45rem, 3vw, 2.2rem); line-height: 1.25; margin: .55rem 0 .65rem; }
h3 { font-size: 1.05rem; margin-block: .35rem; }
p + p, p + form, form + form, section + section { margin-top: .75rem; }
main { padding-block: 1.2rem 3rem; }
nav, .nav-group, .actions, .pages { display: flex; flex-wrap: wrap; align-items: center; gap: .6rem; }
nav { padding: .4rem; margin-bottom: 1rem; border: 1px solid var(--line);
      border-radius: 1rem; background: #ffffffd9; box-shadow: var(--shadow); }
.nav-group { gap: .18rem; }
.nav-group + .nav-group { border-inline-start: 1px solid var(--line); padding-inline-start: .6rem; }
nav button { background: transparent; border-color: transparent; }
nav button[aria-current="page"] { background: var(--sky); color: var(--blue); font-weight: 700; }
button, input, select, textarea { font: inherit; color: inherit; }
button, .button-link { min-height: 2.75rem; padding: .45rem .8rem; border: 1px solid #c5d2e7;
         border-radius: .65rem; background: #fff; cursor: pointer;
         transition: background-color 160ms, border-color 160ms, box-shadow 160ms, transform 160ms; }
.button-link { display: inline-flex; align-items: center; color: inherit; text-decoration: none; }
button:hover, .button-link:hover { background: var(--sky); border-color: #a4bbdc; }
button:active, .button-link:active { transform: translateY(1px); }
button.primary { background: var(--blue); color: white; border-color: var(--blue); }
button.primary:hover { background: #203d80; }
button.danger { color: #90243e; border-color: #e4b4c0; }
button.danger:hover { background: #fceaf0; border-color: #c67e95; }
button:disabled { opacity: .6; cursor: wait; }
:focus-visible, [tabindex="-1"]:focus { outline: 3px solid #466cc3; outline-offset: 3px; }
[tabindex="-1"] { scroll-margin-block: .8rem; }
h2[tabindex="-1"] { width: fit-content; max-width: 100%; border-radius: .45rem; }
h2[tabindex="-1"]:focus:not(.notice) { outline: 0; text-decoration: underline .1em #6388c5; text-underline-offset: .23em; }
#loading:empty { display: none; }
#loading { color: var(--blue); margin-bottom: .6rem; }
#view { min-width: 0; padding: clamp(.85rem, 2.7vw, 1.8rem);
        background: linear-gradient(125deg, #f9fcff 6%, #e9f3ff 56%, #fbeaf4 100%);
        border: 1px solid var(--line); border-radius: 1.25rem; box-shadow: var(--shadow);
        overflow-wrap: anywhere; }
#view > .page-heading + :is(.card, .stack), #view > h2 + .card { margin-top: 1rem; }
input:not([type=checkbox]), select, textarea { width: 100%; padding: .5rem .65rem; background: #fff;
        border: 1px solid #bacbe4; border-radius: .55rem; min-width: 0; }
textarea { resize: vertical; white-space: pre-wrap; }
label { display: block; font-weight: 600; }
label > input, label > select, label > textarea { margin-top: .25rem; }
.page-heading h2 { margin-top: 0; }
.page-help { color: var(--muted); max-width: 46rem; }
.library { margin-top: .5rem; }
summary { width: fit-content; max-width: 100%; cursor: pointer; color: var(--blue); border-radius: .35rem; }
.library p { margin-top: .25rem; }
.filters { display: grid; grid-template-columns: minmax(10rem, 2fr) minmax(8rem, 1fr) auto;
           align-items: end; gap: .7rem; margin-top: 1.1rem; }
.filters.has-project { grid-template-columns: minmax(10rem, 2fr) repeat(2, minmax(7rem, 1fr)) auto; }
.filters[data-api="maintenance"] { grid-template-columns: minmax(0, 1fr) auto; }
.maintenance-summary { margin-top: .85rem; }
.section-title { margin-top: 1.25rem; }
.card { background: white; border: 1px solid var(--line); border-radius: 1rem; padding: 1rem; box-shadow: var(--shadow); }
.results { display: grid; gap: .75rem; margin-block: .75rem; }
.result { display: flex; align-items: center; justify-content: space-between; gap: .8rem;
          border-left: 4px solid #b8d7f7; transition: border-color 160ms, box-shadow 160ms; }
.result:focus-within, .result:hover { border-color: #96b6e6; box-shadow: 0 8px 24px #294b9715; }
.result > div { min-width: 0; }
.result button { flex: none; }
.result .content { margin-top: .45rem; }
.empty-result p + button { margin-top: .65rem; }
.summary { margin-top: 1.1rem; }
.quiet { color: var(--muted); font-size: .9rem; }
.content, .quote, code, dd, .library, .scope, .notice, .status-row { overflow-wrap: anywhere; }
.content, .quote { white-space: pre-wrap; }
.quote { border-left: .2rem solid #d694be; background: #fff4fa; padding: .7rem .85rem; margin: .4rem 0; }
.pill { display: inline-block; color: #254580; background: var(--sky); padding: .13rem .6rem;
        border-radius: 1rem; margin-right: .45rem; font-size: .86rem; font-weight: 650; }
.pill.history { color: #694060; background: var(--pink); }
.detail { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .3rem .9rem; }
dt { color: var(--muted); } dd { margin: 0; }
.actions, .source, .source-meta { margin-top: .9rem; }
.actions form { margin: 0; }
.warning, #feedback, .notice { border-radius: .7rem; padding: .7rem .9rem; }
.warning, #feedback { background: #fff0f3; color: #84213a; }
#feedback { margin-bottom: .85rem; }
.notice { background: #eaf7f1; color: #155740; margin-bottom: .75rem; border: 1px solid #c7e8da; }
.scope { font-weight: 700; }
.status-row { display: flex; gap: .25rem .6rem; align-items: center; flex-wrap: wrap; }
.stack { display: grid; gap: .8rem; max-width: 40rem; }
.stack form { display: grid; justify-items: start; gap: .6rem; }
.stack label { width: 100%; }
.preview-actions { padding-block: .55rem; border-top: 1px solid var(--line); background: white; }
.notice + .actions { margin-bottom: .9rem; }
@keyframes arrive { from { opacity: .65; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: no-preference) {
  #view.is-current { animation: arrive 180ms cubic-bezier(.2, .7, .2, 1); }
}
@media (prefers-reduced-motion: reduce) {
  button, .button-link, .result { transition: none; }
  button:active, .button-link:active { transform: none; }
}
@media (max-width: 850px) {
  .nav-group { flex-basis: 100%; }
  .nav-group + .nav-group { border-inline-start: 0; border-top: 1px solid var(--line); padding: .35rem 0 0; }
}
@media (max-width: 620px) {
  .frame { width: calc(100% - 1.4rem); }
  .filters, .filters.has-project { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .filters label:first-child { grid-column: 1 / -1; }
  .filters.has-project button { grid-column: 1 / -1; }
  .filters[data-api="maintenance"] label { grid-column: auto; }
  .result { align-items: start; flex-direction: column; }
  .detail { grid-template-columns: minmax(0, 1fr); }
  .detail dd { margin-bottom: .4rem; }
  .preview-text { max-block-size: 9rem; overflow: auto; border-radius: .35rem; }
  .preview-actions { position: sticky; bottom: 0; }
  .preview-actions form { flex: 1; }
  .preview-actions button { width: 100%; }
}
"""


SCRIPT = """
'use strict';
const view = document.querySelector('#view');
const feedback = document.querySelector('#feedback');
const loading = document.querySelector('#loading');
const navigation = document.querySelector('#navigation');
let token = sessionStorage.getItem('March7-panel') || '';
let listSelection = {};
let listResultId = '';
let busy = false;

async function request(route, fields) {
  return fetch('/api/' + route, {
    method: 'POST', cache: 'no-store', credentials: 'omit',
    headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token},
    body: JSON.stringify(fields),
  });
}

function locked() {
  token = '';
  sessionStorage.removeItem('March7-panel');
  navigation.hidden = true;
  view.replaceChildren();
  const title = document.createElement('h2');
  title.textContent = '请重新打开记忆面板';
  const paragraph = document.createElement('p');
  paragraph.textContent = '请使用 March7 的桌面入口，或在宿主里说「打开 March7 记忆面板」。';
  view.append(title, paragraph);
  focusView();
}

function focusView(preferred) {
  const target = preferred || view.querySelector('[data-focus]') || view.querySelector('h2');
  if (!target) return;
  if (!target.matches('button, input, select, textarea, a[href], [tabindex]')) {
    target.tabIndex = -1;
  }
  target.focus({preventScroll: true});
  target.scrollIntoView({block: 'nearest'});
}

function error(message) {
  feedback.textContent = message;
  feedback.hidden = false;
  feedback.focus();
}

async function show(route, fields = {}) {
  if (busy) return;
  const returnToId = route === 'list' && fields === listSelection ? listResultId : '';
  busy = true;
  feedback.hidden = true;
  view.setAttribute('aria-busy', 'true');
  const progress = setTimeout(() => { loading.textContent = '正在处理…'; }, 180);
  try {
    const response = await request(route, fields);
    if (response.ok && route === 'switch') {
      const {url} = await response.json();
      const target = new URL(url);
      if (target.protocol !== 'http:' || target.hostname !== '127.0.0.1' || !target.port ||
          target.username || target.password || target.pathname !== '/' || target.search ||
          !/^#[A-Za-z0-9_-]{43}$/.test(target.hash)) {
        throw new Error('Invalid local panel URL');
      }
      location.assign(target.href);
      return;
    }
    const body = await response.text();
    if (!response.ok) {
      if (response.status === 403) locked();
      error(body);
      return;
    }
    if (route === 'list') {
      listSelection = fields;
      listResultId = '';
    }
    view.innerHTML = body;
    view.classList.remove('is-current');
    requestAnimationFrame(() => view.classList.add('is-current'));
    navigation.hidden = false;
    const current = route === 'list' ? (fields.section || 'personal') : route;
    if (['personal', 'project', 'history', 'profile', 'receipts', 'diagnostics', 'maintenance', 'settings-view'].includes(current)) {
      for (const button of navigation.querySelectorAll('button')) {
        if ((button.dataset.section || button.dataset.go) === current) button.setAttribute('aria-current', 'page');
        else button.removeAttribute('aria-current');
      }
    }
    window.scrollTo(0, 0);
    const original = returnToId
      ? view.querySelector(`.result button[data-id="${CSS.escape(returnToId)}"]`)
      : null;
    focusView(original);
  } catch {
    error('面板连接中断。请先核对记忆列表和擦除回执，再决定是否重试。');
  } finally {
    clearTimeout(progress);
    loading.textContent = '';
    busy = false;
    view.removeAttribute('aria-busy');
  }
}

document.addEventListener('click', (event) => {
  if (event.target.closest('a[href="#memory-source"]')) {
    event.preventDefault();
    document.querySelector('#memory-source')?.focus();
    return;
  }
  const button = event.target.closest('button[data-go]');
  if (!button || busy) return;
  const {go, section, id, project, page} = button.dataset;
  if (go === 'list') show(go, {section, project: listSelection.project || ''});
  else if (go === 'back') show('list', listSelection);
  else if (go === 'clear-filters') show('list', {section, project});
  else if (go === 'page') show('list', {...listSelection, page});
  else if (go === 'scope-history') show('list', {section: 'history', project});
  else if (go === 'detail') {
    if (button.closest('.result')) listResultId = id;
    show(go, {id, section, project});
  }
  else if (go === 'diagnostics') show(go, {project: listSelection.project || ''});
  else if (go === 'maintenance') show(go, {project: project ?? listSelection.project ?? '', page: page || '1'});
  else show(go);
});

document.addEventListener('submit', (event) => {
  const form = event.target;
  if (!form.dataset.api) return;
  event.preventDefault();
  if (busy) return;
  const button = event.submitter;
  const fields = Object.fromEntries(new FormData(form, button));
  if (form.dataset.api === 'settings') {
    fields.fix = fields.fix === 'on';
    fields.erase = fields.erase === 'on';
  }
  if (button) button.disabled = true;
  show(form.dataset.api, fields).finally(() => { if (button) button.disabled = false; });
});

async function bootstrap() {
  const ticket = location.hash.slice(1);
  if (/^[A-Za-z0-9_-]{43}$/.test(ticket)) {
    history.replaceState(null, '', '/');
    try {
      const response = await request('session', {ticket});
      if (response.ok) {
        token = (await response.json()).token;
        sessionStorage.setItem('March7-panel', token);
      } else error('本机打开凭证已使用或过期。请重新打开。');
    } catch {
      error('连接不到本机面板。请重新打开。');
    }
  }
  if (token) show('list');
  else locked();
}

window.addEventListener('hashchange', bootstrap);
bootstrap();
"""


def scope_label(scope: str) -> str:
    return "个人记忆" if scope == "global" else f"项目 · {scope.removeprefix('project:')}"


def library_context(data_dir: Path) -> str:
    return (
        f'<details class="library"><summary>当前库 · <code>{e(library_identifier(data_dir))}</code></summary>'
        f'<p class="quiet">{e(data_dir)}</p></details>'
    )


def page_heading(title: str, help_text: str, data_dir: Path) -> str:
    return (
        f'<header class="page-heading"><h2>{e(title)}</h2><p class="page-help">{e(help_text)}</p>'
        f'{library_context(data_dir)}</header>'
    )


def status_pill(memory: Memory) -> str:
    status = memory.status.value
    style = "" if status in {"active", "aging"} else " history"
    return f'<span class="pill{style}">{e(STATUSES.get(status, status))}</span>'


def panel_list(
    data_dir: Path, section: str, project: str, projects: list[str], labels: dict[str, str],
    search: str, status: str, page: int, total: int, rows: list[Memory],
) -> str:
    title = {"personal": "个人记忆", "project": "项目记忆", "history": "历史"}[section]
    help_text = {
        "personal": "查找跨项目使用的事实与偏好，打开详情可核对原话或更正内容。",
        "project": "先选择项目，再按文字或状态查找该项目的记忆。",
        "history": "选择个人或项目范围，核对被取代、已合并或已归档的条目。",
    }[section]
    needs_project = section == "project" and not project
    options = ['<option value="">个人记忆</option>' if section == "history" else
               '<option value="">请选择项目</option>']
    for item in projects:
        selected = " selected" if item == project else ""
        label = f"{labels[item]} · {item}" if labels.get(item) else item
        options.append(f'<option value="{e(item)}"{selected}>{e(label)}</option>')
    project_input = (
        f'<label>项目范围<select name="project"{" data-focus" if needs_project else ""}>{"".join(options)}</select></label>'
        if section != "personal" else hidden("project", "")
    )
    status_options = ['<option value="">全部状态</option>']
    for value, label in STATUSES.items():
        if (value in {"active", "aging"}) == (section != "history"):
            selected = " selected" if value == status else ""
            status_options.append(f'<option value="{value}"{selected}>{label}</option>')
    parts = [
        page_heading(title, help_text, data_dir),
        f'<form class="filters{" has-project" if section != "personal" else ""}" '
        f'data-api="list">{hidden("section", section)}'
        f'<label>搜索<input name="search" value="{e(search)}" maxlength="300"{" data-focus" if not needs_project else ""} '
        'placeholder="正文、原话或记忆 ID"></label>'
        f'{project_input}<label>状态<select name="status">{"".join(status_options)}</select></label>'
        '<button class="primary">应用筛选</button></form>',
    ]
    if needs_project:
        parts.append('<p class="card">选择项目后，点「应用筛选」。</p>')
        return "".join(parts)
    scope = scope_label(f"project:{project}" if project else "global")
    parts.append(
        f'<p class="summary quiet" role="status"><strong class="scope">{e(scope)}</strong> · '
        f'共 {total} 条 · 第 {page} 页</p><div class="results">'
    )
    if not rows:
        parts.append('<div class="card empty-result"><p>当前条件下没有记忆。</p>')
        if search or status:
            parts.append(
                f'<button data-go="clear-filters" data-section="{section}" data-project="{e(project)}">'
                '清除筛选</button>'
            )
        parts.append('</div>')
    for row in rows:
        text = row.content if len(row.content) <= 260 else row.content[:260] + "…"
        parts.append(
            '<article class="card result"><div>'
            f'<div class="status-row">{status_pill(row)}'
            f'<span class="quiet">{e(fmt_time(row.created_at))} · {e(row.host or "宿主未记录")}</span></div>'
            f'<p class="content">{e(text)}</p></div>'
            f'<button data-go="detail" data-id="{e(row.id)}" data-section="{section}" '
            f'data-project="{e(project)}" aria-label="查看详情，记忆 {e(row.id)}">查看详情</button></article>'
        )
    parts.append('</div><div class="pages">')
    if page > 1:
        parts.append(f'<button data-go="page" data-page="{page - 1}">上一页</button>')
    if page * PAGE_SIZE < total:
        parts.append(f'<button data-go="page" data-page="{page + 1}">下一页</button>')
    parts.append('</div>')
    return "".join(parts)


def maintenance_view(
    store: MemoryStore, report: maintenance.Report, batches: tuple[maintenance.Batch, ...],
    project: str, projects: list[str], labels: dict[str, str], page: int,
    *, drafts: tuple[maintenance.Batch, ...] = (),
) -> str:
    label = "当前项目" if project else "个人"
    options = ['<option value="">个人记忆</option>']
    for item in projects:
        selected = " selected" if project == item else ""
        name = f"{labels[item]} · {item}" if labels.get(item) else item
        options.append(f'<option value="{e(item)}"{selected}>{e(name)}</option>')
    parts = [
        page_heading("记忆体检", "选择范围检查可能重复或需要整理的记忆。可核对草稿和处理回执。", store.data_dir),
        '<form class="filters" data-api="maintenance">'
        f'<label>检查范围<select name="project">{"".join(options)}</select></label>'
        '<button class="primary">检查</button></form>',
        f'<p class="quiet maintenance-summary" role="status">共 {len(report.findings)} 组 · '
        f'本次检查 {report.examined} 条 · 自动体检{"开启" if report.auto else "关闭"}</p>',
    ]
    if drafts:
        parts.append('<h3>待确认草稿</h3>')
    for draft in drafts:
        action = "撤销整理" if draft.kind == "undo" else "整理重复"
        parts.append(
            f'<article class="card"><p>{action} · <code>{e(draft.id)}</code></p>'
            + maintenance_draft_button(project, "batch", draft.id, "核对草稿") + '</article>'
        )
    def record(mid: str) -> str:
        detail = store.management_detail(mid)
        if detail is None or detail.memory.scope != report.scope:
            return ""
        memory = detail.memory
        status = memory.status.value
        section = ("project" if project else "personal") if status in {"active", "aging"} else "history"
        return (
            f'<li data-status="{e(status)}">{e(memory.content[:160])} · {e(STATUSES[status])} '
            f'<button data-go="detail" data-section="{section}" data-project="{e(project)}" data-id="{e(mid)}">'
            f'<code>{e(mid)}</code></button></li>'
        )

    page_size = 8
    start = (page - 1) * page_size
    for finding in report.findings[start:start + page_size]:
        rows = "".join(map(record, finding.ids))
        parts.append(
            f'<article class="card"><h3>{e(maintenance.FINDING_NAMES[finding.kind])}</h3>'
            f'<p>{e(finding.reason)}</p><ul>{rows}</ul>'
        )
        if finding.kind == "duplicate":
            parts.append(maintenance_draft_button(project, "group", finding.key, "预览这组"))
            parts.append(f'<p>在宿主发起预览 <code>预览{label}记忆整理 {finding.key}</code></p>')
        parts.append('</article>')
    for target, title in ((page - 1, "上一页"), (page + 1, "下一页")):
        if 1 <= target <= (len(report.findings) + page_size - 1) // page_size:
            parts.append(f'<button data-go="maintenance" data-project="{e(project)}" data-page="{target}">{title}</button>')
    parts.append('<h3 class="section-title">整理回执</h3>')
    if not batches:
        parts.append('<p class="card quiet">当前范围暂无整理回执。</p>')
    for batch in batches:
        title = "撤销整理" if batch.kind == "undo" else "已撤销" if batch.state == "undone" else "已整理"
        parts.append(
            f'<article class="card"><h3>{title} · {e(fmt_time(batch.applied_at))}</h3><p><code>{e(batch.id)}</code></p><ul>'
        )
        for target in batch.targets:
            parts.append(
                f'<li><code>{e(target.id)}</code> · {e(STATUSES[target.before])} → {e(STATUSES[target.after])}'
                f' <span class="quiet" data-status="{e(target.after)}"></span></li>'
            )
        parts.append('</ul>')
        if batch.kind in {"merge", "plan"} and batch.state == "applied":
            parts.append(maintenance_draft_button(project, "receipt", batch.id, "预览撤销"))
            parts.append(f'<p>在宿主发起撤销预览 <code>预览撤销{label}记忆整理 {e(batch.id)}</code></p>')
        elif batch.parent_id:
            parts.append(f'<p>原批次 <code>{e(batch.parent_id)}</code></p>')
        parts.append('</article>')
    return "".join(parts)


def maintenance_draft_button(project: str, key: str, value: str, label: str) -> str:
    return (
        f'<form data-api="maintenance-draft">{hidden("project", project)}{hidden(key, value)}'
        f'<button>{e(label)}</button></form>'
    )


def maintenance_draft(store: MemoryStore, batch: maintenance.Batch, project: str) -> str:
    title = "撤销整理预览" if batch.kind == "undo" else "记忆整理预览"
    parts = [
        f'<h2>{title}</h2><p class="quiet library">当前库 · {e(store.data_dir)} · {e(project or "个人")}</p>',
        f'<p><code>{e(batch.id)}</code></p><ul>',
    ]
    for target in batch.targets:
        parts.append(
            f'<li class="card"><code>{e(target.id)}</code> · {e(STATUSES[target.before])} → '
            f'{e(STATUSES[target.after])}'
        )
        detail = store.management_detail(target.id)
        if detail is not None and detail.memory.scope == batch.scope:
            quote = (detail.source or {}).get("quote") or detail.memory.source_quote
            parts.append(f'<p>{e(detail.memory.content)}</p><blockquote>{e(quote)}</blockquote>')
        parts.append('</li>')
    parts.append(
        f'</ul><form class="filters" data-api="maintenance-finish">{hidden("batch", batch.id)}'
        f'{hidden("project", project)}<button name="choice" value="confirm" class="primary">确认执行</button>'
        '<button name="choice" value="cancel">取消</button></form>'
    )
    return "".join(parts)


def maintenance_result(batch: maintenance.Batch, project: str) -> str:
    message = {
        "applied": "已撤销整理。" if batch.kind == "undo" else "已整理。",
        "cancelled": "已取消此批预览。",
        "stale": "预览已过期或记录已变化，请重新检查。",
        "undone": "这批已经撤销。",
    }[batch.state]
    return (
        f'<h2>整理结果</h2><p class="card">{message} <code>{e(batch.id)}</code></p>'
        f'<button data-go="maintenance" data-project="{e(project)}">返回记忆体检</button>'
    )


def panel_detail(
    item: ManagementDetail, selection: dict[str, str], snapshot: str,
    *, data_dir: Path, active: bool, archived: bool, message: str = "", previous_id: str = "",
) -> str:
    mem = item.memory
    source = item.source or {}
    fields = {
        "记忆 ID": mem.id, "来源宿主": "记忆面板" if mem.host == "panel" else mem.host,
        "写入时间": fmt_time(mem.created_at),
        "来源会话": source.get("session_id"), "来源消息": source.get("message_id"),
        "来源版本": source.get("revision"), "适用期限": fmt_time(item.expires_at) if item.expires_at else "未设置",
    }
    if mem.trigger_text:
        fields["触发原话"] = mem.trigger_text
    metadata = "".join(f'<dt>{e(key)}</dt><dd>{e(value if value is not None else "未记录")}</dd>' for key, value in fields.items())
    parts = [
        '<header class="page-heading">',
        f'<h2 tabindex="-1"{" data-focus" if not message else ""}>记忆详情</h2>',
        f'<div class="status-row">{status_pill(mem)}<span class="scope">{e(scope_label(mem.scope))}</span></div>',
        library_context(data_dir),
        '<div class="actions"><button data-go="back">返回列表</button>'
        '<a class="button-link" href="#memory-source">查看来源与原话</a>',
    ]
    project = e(selection["project"])
    if previous_id:
        parts.append(
            f'<button data-go="detail" data-id="{e(previous_id)}" data-section="history" '
            f'data-project="{project}">查看旧版本</button>'
        )
    else:
        parts.append(f'<button data-go="scope-history" data-project="{project}">浏览此范围的历史</button>')
    parts.append('</div></header>')
    if message:
        parts.insert(0, f'<p class="notice" tabindex="-1" role="status" data-focus>{e(message)}</p>')
    parts.extend([
        '<section class="card"><h3>记忆正文</h3>',
        f'<p class="content">{e(mem.content)}</p></section>',
    ])
    fields_html = "".join(hidden(key, value) for key, value in selection.items()) + hidden("snapshot", snapshot)
    if active:
        parts.append(
            '<section class="card"><h3>纠正这条记忆</h3>'
            f'<form data-api="action">{fields_html}{hidden("action", "fix")}'
            '<label>用自己的话输入完整的新事实<textarea name="text" rows="4" '
            'maxlength="4000" required></textarea></label>'
            '<p class="quiet">旧条和它的原话会保留在历史中。</p>'
            '<div class="actions"><button class="primary">纠正记忆</button></div></form></section>'
        )
    actions = ["archive", "erase"] if active else ["restore", "erase"] if archived else ["erase"]
    parts.append('<div class="actions">')
    for action in actions:
        style = ' class="danger"' if action == "erase" else ""
        parts.append(
            f'<form data-api="action">{fields_html}{hidden("action", action)}{hidden("text", "")}'
            f'<button{style}>{ACTIONS[action]}这条记忆</button></form>'
        )
    parts.append(
        '</div><section class="card source" id="memory-source" tabindex="-1" aria-labelledby="source-title">'
        '<h3 id="source-title">来源与原话</h3><p class="quiet">存库原话</p>'
        f'<p class="quote">{e(mem.source_quote or "未记录")}</p>'
    )
    if source.get("quote") and source["quote"] != mem.source_quote:
        parts.append(f'<h3>来源记录中的引文</h3><p class="quote">{e(source["quote"])}</p>')
    parts.append(
        '<details class="source-meta"><summary>来源记录详情</summary>'
        f'<dl class="detail">{metadata}</dl></details></section>'
    )
    return "".join(parts)


def preview(action: str, memory: Memory, text: str, ticket: str, data_dir: Path) -> str:
    effect = {
        "fix": "旧条和存库原话会保留在历史中。",
        "archive": "归档后停止普通召回，历史和导出仍会保留这条记忆，可从历史恢复。",
        "restore": "恢复后这条记忆重新参与普通召回，旧截止时间会清除。",
        "erase": "永久擦除无法撤销。回执列出 March7 的清理范围和验证结果。宿主原对话、旧备份及外部副本仍由各自位置管理。",
    }[action]
    style = ' class="danger"' if action == "erase" else ' class="primary"'
    effect_style = ' class="warning"' if action == "erase" else ""
    new = (
        f'<h3 id="preview-new">新事实</h3><p class="quote preview-text" tabindex="0" aria-labelledby="preview-new">{e(text)}</p>'
        if text else ""
    )
    return (
        f'<header class="page-heading"><h2>确认{ACTIONS[action]}</h2>'
        f'<div class="status-row">{status_pill(memory)}<span class="scope">{e(scope_label(memory.scope))}</span></div>'
        f'{library_context(data_dir)}</header><section class="card source">'
        f'<p class="quiet">记忆 ID · <code>{e(memory.id)}</code></p>'
        '<h3 id="preview-target">目标记忆</h3>'
        f'<p class="quote preview-text" tabindex="0" aria-labelledby="preview-target">{e(memory.content)}</p>{new}'
        f'<p{effect_style}>{effect}</p>'
        f'<div class="actions preview-actions"><form data-api="cancel">{hidden("ticket", ticket)}'
        '<button data-focus>取消</button></form>'
        f'<form data-api="confirm">{hidden("ticket", ticket)}'
        f'<button{style}>确认{ACTIONS[action]}</button></form>'
        '</div></section>'
    )


def notice(message: str) -> str:
    return (
        f'<h2 class="notice" tabindex="-1" role="status" data-focus>{e(message)}</h2>'
        '<div class="actions"><button data-go="back">返回列表</button></div>'
    )


def settings(data_dir: Path, reminders: dict[str, bool], *, saved: bool = False) -> str:
    fix = " checked" if reminders["fix"] else ""
    erase = " checked" if reminders["erase"] else ""
    status = '<p role="status">提醒设置已保存。</p>' if saved else ""
    return (
        page_heading("设置与切换库", "设置纠正和擦除前的提醒，或打开另一个已有的本机记忆库。", data_dir)
        + status +
        '<div class="stack"><section class="card"><h3>操作确认</h3>'
        '<p>关闭二次提醒后，点击对应操作会立即提交。</p>'
        f'<form data-api="settings"><label><input name="fix" type="checkbox"{fix}> 纠正前再次确认</label>'
        f'<label><input name="erase" type="checkbox"{erase}> 永久擦除前再次确认</label>'
        '<button class="primary">保存提醒设置</button></form></section>'
        '<section class="card"><h3>打开另一个记忆库</h3>'
        '<form data-api="switch"><label>本机数据目录的绝对路径<input name="directory" required '
        'maxlength="1024" autocomplete="off"></label><button>打开该库</button></form>'
        '<p class="quiet">宿主下次打开时仍使用其安装绑定的库。</p></section></div>'
    )


def profile_view(profile: dict[str, Any], data_dir: Path) -> str:
    values = [(label, profile[key]) for key, label in PROFILE_FIELDS.items() if profile.get(key)]
    text = "".join(f'<dt>{e(label)}</dt><dd>{e(value)}</dd>' for label, value in values)
    body = f'<dl class="detail">{text}</dl>' if text else '<p>当前没有可用的画像字段。</p>'
    return (
        page_heading("画像", "查看目前可用于召回的画像。要修改画像，请在宿主中提供你的原话。", data_dir)
        + f'<section class="card">{body}</section>'
    )


def receipt_view(receipt: dict[str, Any]) -> str:
    verification = receipt.get("verification", {})
    if verification.get("verdict") == "pending":
        return (
            '<section class="card"><h3>擦除待核验</h3>'
            f'<p><code>{e(receipt.get("receipt_id"))}</code></p>'
            f'<p>发起时间 · {e(receipt.get("deleted_at_text"))}</p>'
            '<p class="warning">擦除结果尚未确认，请检查列表和本机面板日志。</p></section>'
        )
    clean = verification.get("verdict") == "clean"
    verdict = erase_verification_label(receipt)
    count = receipt.get("deleted", {}).get("memories", 0)
    limits = receipt.get("honest_limits", "")
    return (
        '<section class="card"><h3>删除回执</h3>'
        f'<p><code>{e(receipt.get("receipt_id"))}</code></p>'
        f'<p>{e(receipt.get("deleted_at_text"))} · 删除 {e(count)} 条</p>'
        f'<p class="{"" if clean else "warning"}">{verdict}</p>'
        f'<p class="quiet">自动核对 {e(verification.get("auto_surfaces", 0))} 处，'
        f'残留 {e(verification.get("auto_residue_total", 0))}，'
        f'扫描错误 {e(len(verification.get("scan_errors", [])))}。</p>'
        f'<p class="quiet">{e(limits)}</p></section>'
    )
