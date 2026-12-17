/* 마음자람홈스쿨 — 화면과 대화상자 */

/* ---------- 공통 UI ---------- */
function openSheet(title, html, opts = {}) {
  const d = $('#modal');
  d.innerHTML = `<div class="sheet ${opts.wide ? 'wide' : ''}" role="document">
    <div class="sheet-head"><h2 id="sheetTitle">${E(title)}</h2><button type="button" class="icon-btn" data-a="close" aria-label="닫기">✕</button></div>
    ${html}</div>`;
  if (!d.open) d.showModal();
  /* 초점을 일부러 두지 않는 시트는 닫기 버튼에 파란 테두리가 남지 않게 한다 */
  if (opts.noFocus) { try { const a = document.activeElement; if (a && d.contains(a) && a.blur) a.blur(); } catch (e) { } }
  if (opts.onMount) opts.onMount(d);
  /* 시트 안의 사진(오답 사진·표지)도 사진 보관함에서 바로 불러온다 */
  setTimeout(() => { if (typeof loadPhotos === 'function') loadPhotos(); }, 80);
  setTimeout(() => {
    if (opts.noFocus) return;
    const f = d.querySelector('.sheet input:not([type=hidden]):not([type=file]),.sheet select,.sheet textarea');
    if (f) { try { f.focus({ preventScroll: true }); } catch (e) { } }
  }, 80);
}
function closeSheet() { const d = $('#modal'); if (d.open) d.close(); }
const isSheetOpen = () => $('#modal')?.open;

function confirmDialog(title, message, okLabel, onOk, danger = false) {
  openSheet(title, `<p style="margin-bottom:14px">${E(message)}</p>
    <div class="dialog-foot"><button type="button" data-a="close">취소</button>
    <button type="button" class="${danger ? 'danger' : 'primary'}" data-a="confirmOk">${E(okLabel)}</button></div>`,
    { onMount: d => { d.querySelector('[data-a="confirmOk"]').onclick = () => { closeSheet(); onOk(); }; } });
}

const need = (v, msg) => { if (!v) throw new Error(msg); return v; };
const val = (fd, n) => String(fd.get(n) || '').trim();
const num = (fd, n) => Number(fd.get(n)) || 0;
const fld = (label, name, v = '', type = 'text', attrs = '') => `<label>${E(label)}<input type="${type}" name="${name}" value="${E(v)}" ${attrs}></label>`;
const areaF = (label, name, v = '') => `<label>${E(label)}<textarea name="${name}" maxlength="2000">${E(v)}</textarea></label>`;
const selF = (label, name, options, v) => `<label>${E(label)}<select name="${name}">${options.map(o => Array.isArray(o) ? `<option value="${E(o[0])}"${String(o[0]) === String(v) ? ' selected' : ''}>${E(o[1])}</option>` : `<option value="${E(o)}"${String(o) === String(v) ? ' selected' : ''}>${E(o)}</option>`).join('')}</select></label>`;
const picF = label => `<label>${E(label)}<input type="file" name="photo" accept="image/*"></label>`;
const people = (common = false) => [...(common ? [['', '가족 공통']] : []), ...S.kids.map(k => [k.id, k.name])];
function weekdaysF(days, legend = '학습 요일', id = '') {
  const order = [[1, '월'], [2, '화'], [3, '수'], [4, '목'], [5, '금'], [6, '토'], [0, '일']];
  const on = Array.isArray(days) ? days.map(Number) : [];
  return `<fieldset${id ? ` id="${id}"` : ''}><legend>${E(legend)}</legend><div class="checks">${order.map(([v, t]) => `<label><input type="checkbox" name="days" value="${v}" ${on.includes(v) ? 'checked' : ''}>${t}</label>`).join('')}</div></fieldset>`;
}
function placesF(sel) {
  const on = Array.isArray(sel) && sel.length ? sel : ['가정'];
  return `<fieldset><legend>하는 곳 (여러 개 고를 수 있어요)</legend><div class="checks">${PLACES.map(p => `<label><input type="checkbox" name="places" value="${E(p)}" ${on.includes(p) ? 'checked' : ''}>${E(p)}</label>`).join('')}</div></fieldset>`;
}
function slotF(src = {}, withOrder = true) {
  return selF('배치 방식', 'slotMode', [['order', '순서로 배치 (시간 없음)'], ['time', '시각 지정']], src.time ? 'time' : 'order') +
    `<div class="cols">${fld('시작 시각', 'time', src.time || '', 'time')}${fld('종료 시각', 'endTime', src.endTime || '', 'time')}</div>
     <small class="muted" id="slotHint" style="margin-top:-3px">종료 시각을 비우면 시작 시각만 보여요.</small>
     ${withOrder ? fld('순서 번호 (선택)', 'order', src.order || '', 'number', 'min="1" max="999"') : ''}`;
}
function wireSlot(d) {
  const f = d.querySelector('form'); if (!f || !f.elements.slotMode || f.dataset.slotWired) return;
  f.dataset.slotWired = '1';
  const upd = () => {
    const timed = f.elements.slotMode.value === 'time';
    ['time', 'endTime'].forEach(n => {
      const el = f.elements[n]; if (!el) return;
      el.disabled = !timed; el.closest('label').style.display = timed ? '' : 'none';
    });
    const hint = f.querySelector('#slotHint');
    if (hint) hint.style.display = timed ? '' : 'none';
    const o = f.elements.order;
    if (!o) return;
    o.disabled = timed; o.closest('label').style.display = timed ? 'none' : '';
  };
  f.addEventListener('change', upd); upd();
}
const readSlot = fd => {
  if (val(fd, 'slotMode') !== 'time') return { time: '', endTime: '', order: num(fd, 'order') };
  const time = need(val(fd, 'time'), '시작 시각을 정해 주세요.');
  const endTime = val(fd, 'endTime');
  if (endTime) need(endTime > time, '종료 시각은 시작 시각보다 뒤로 정해 주세요.');
  return { time, endTime, order: 0 };
};

function formSheet(title, fieldsHtml, submitLabel, formName, opts = {}) {
  openSheet(title, `<form data-form="${formName}" novalidate>${fieldsHtml}
    <p class="form-err" role="alert"></p>
    <div class="dialog-foot"><button type="button" data-a="close">취소</button>
    <button type="submit" class="primary">${E(submitLabel)}</button></div></form>`, {
    ...opts,
    onMount: d => { if (opts.onMount) opts.onMount(d); wireSlot(d); }
  });
}
async function runForm(f, fn) {
  const submit = f.querySelector('[type=submit]');
  const err = f.querySelector('.form-err');
  if (submit) submit.disabled = true;
  if (err) err.textContent = '';
  try {
    const r = await fn(new FormData(f), f);
    if (r !== 'keep') closeSheet();
  } catch (e) {
    if (err) err.textContent = e.message || '저장하지 못했어요.';
    if (submit) submit.disabled = false;
  }
}
function compressPhoto(file, max = 760, q = 0.62) {
  return new Promise((resolve, reject) => {
    if (!file || !file.size) return resolve('');
    if (file.size > 15 * 1024 * 1024) return reject(new Error('사진은 15MB 이하로 골라 주세요.'));
    const url = URL.createObjectURL(file), img = new Image();
    img.onload = () => {
      try {
        const r = Math.min(1, max / Math.max(img.width, img.height));
        const c = document.createElement('canvas');
        c.width = Math.max(1, Math.round(img.width * r));
        c.height = Math.max(1, Math.round(img.height * r));
        const g = c.getContext('2d');
        g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height);
        g.drawImage(img, 0, 0, c.width, c.height);
        resolve(c.toDataURL('image/jpeg', q));
      } catch (e) { reject(new Error('사진을 읽지 못했어요.')); }
      finally { URL.revokeObjectURL(url); }
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('JPG 또는 PNG 사진을 골라 주세요.')); };
    img.src = url;
  });
}

/* ---------- 시작 화면 ---------- */
function onboarding() {
  document.body.classList.add('student');
  $('#main').innerHTML = `<div class="onboard">
    <div class="hero-on"><div><div class="tag">우리 집 학교</div><h1>마음자람홈스쿨</h1><p>배움이 자라고, 마음이 자라는 곳</p></div>
      <img src="assets/hero-parent-alpha.webp" alt="마음이와 자람이"></div>
    <div class="card">
      <h2>어떻게 시작할까요?</h2>
      <p class="muted" style="margin-top:6px">부모님 기기에서 가족 코드를 만들고, 아이 기기에서 같은 코드로 들어오면 서로의 기록이 바로 보여요.</p>
      <div class="pick">
        <button type="button" class="primary" data-a="createFamily">우리 가족 학교 시작하기 <span class="muted" style="color:#D9CDBA">· 부모</span></button>
        <button type="button" data-a="joinFamily">가족 코드로 들어가기 <span class="muted">· 아이 또는 다른 기기</span></button>
        <button type="button" class="ghost sm" data-a="localOnly">인터넷 없이 이 기기에만 쓰기</button>
      </div>
    </div>
    <p class="muted" style="font-size:12.5px;text-align:center;margin-top:14px">${E(FAMILY_HINT)}</p>
  </div>`;
  $('#nav').style.display = 'none';
}

function createFamilySheet() {
  formSheet('우리 가족 학교 시작하기',
    fld('가정학교 이름', 'school', '마음자람홈스쿨', 'text', 'maxlength="40" required') +
    areaF('아이 이름 (한 줄에 한 명)', 'kids', '') +
    `<p class="note">아이 이름은 자람교실에서 자기 이름으로 들어올 때 쓰여요. 나중에 설정에서 더할 수 있어요.</p>` +
    fld('부모님 PIN (숫자 네 자리)', 'pin', '', 'text', 'inputmode="numeric" maxlength="4" pattern="[0-9]{4}" autocomplete="off" required placeholder="예: 2580"') +
    `<p class="note">이 PIN은 자람교무실을 여는 열쇠예요. 아이 기기에서는 PIN을 눌러야만 교무실로 넘어갈 수 있어요.</p>`,
    '가족 코드 만들기', 'createFamily');
}

function joinFamilySheet() {
  formSheet('가족 코드로 들어가기',
    fld('가족 코드', 'code', '', 'text', 'placeholder="MJ-XXXX-XXXX" autocapitalize="characters" autocomplete="off" spellcheck="false" required') +
    `<p class="note">부모님 기기 설정 화면에 있는 가족 코드를 그대로 적어 주세요.</p>`,
    '들어가기', 'joinFamily');
}

/* ---------- 홈 ---------- */
function seqSort(a, b) {
  const A = a.seq, B = b.seq, ah = Number.isFinite(A), bh = Number.isFinite(B);
  if (ah && bh && A !== B) return A - B;
  if (ah && !bh) return -1;
  if (bh && !ah) return 1;
  return slotSort(a, b);
}
function todayTasks() {
  return S.tasks.filter(t => t.date === TODAY() && live(t) && mine(t.child)).sort(seqSort);
}
function todayEvents() {
  return S.events.filter(e => e.date === TODAY() && (!e.child || mine(e.child))).sort(slotSort);
}
function taskName(t) { return taskTitle(t); }
const mins = t => taskMinLabel(t);
/* 오늘 카드의 가장 큰 글씨 — 실제로 공부할 페이지 범위(7~8쪽)·강의 번호(32강)를 그대로 보여 준다 */
function taskRange(t) {
  const p = t && t.course ? courseOf(t.course) : null;
  const unit = taskUnit(t);
  const qty = Number(t && t.qty) || 0;
  if (t && t.reviewOf) return qty > 0 ? `${qty}${unit}` : '복습';
  if (p && p.finite && qty > 0 && TYPES.indexOf(p.type) <= 2) return String(descOf(t) || '').replace('–', '~');
  if (qty > 0) return `${qty}${unit}`;
  if (t && t.personal) return String(descOf(t) || '자유 학습');
  return '자유';
}
/* 범위 아래 작은 줄 — 하루 분량과 별 포인트를 함께 */
function taskQtyLine(t) {
  const qty = Number(t && t.qty) || 0, unit = taskUnit(t);
  if (!qty) return '';
  /* 범위 없이 숫자만 큰 글씨로 나온 카드에서는 같은 말을 또 쓰지 않는다 */
  if (taskRange(t) === `${qty}${unit}`) return '';
  return `${qty}${unit} 분량`;
}
function taskStarLine(t, done) {
  if (!pointsOn()) return '';
  const rate = Number(pointCfg().task) || 0;
  const p = t && t.course ? courseOf(t.course) : null;
  const bk = p && p.bookId ? bookOf(p.bookId) : null;
  const rd = bk ? (Number(readCfg().day) || 0) : 0;
  const bits = [];
  if (rate > 0) bits.push(`별 ${rate}개`);
  if (rd > 0) bits.push(`독서 별 ${rd}개`);
  if (!bits.length) return '';
  return bits.join(' + ') + (done ? ' 받음' : '');
}

function homeView() { return isParent() ? homeParent() : homeStudent(); }

function parentTaskRow(t) {
  const p = courseOf(t.course);
  const gc = t.gradeStatus === 'done' ? `채점 ${gradePct(t)}%` : t.gradeStatus === 'requested' ? '채점 요청됨' : '';
  const subj = taskSubject(t) || (p && p.subject) || '기타';
  const amt = taskRange(t);
  const childChip = UI.homeChild ? '' : chip(kidName(t.child), 'line');
  const starLine = taskStarLine(t, t.status === 'done');
  return `<div class="row today-row ${subjectClass(t.reviewOf ? '복습' : subj)} ${t.status === 'done' ? 'done' : ''}">
    <span class="row-illus">${p && p.cover ? coverTag(p.cover, 'course-cover') : illusImg(taskIllusKey(t), 'illus-md', subj)}</span>
    <div class="today-main">
      <div class="today-kicker">${childChip}<span class="subj">${E(subj)}</span><h3>${E(taskTitle(t))}</h3>${t.reviewOf ? chip('복습', 'butter') : ''}${gc ? chip(gc, t.gradeStatus === 'done' ? 'sage' : 'pink') : ''}</div>
      <p class="task-amt"><b>${E(amt)}</b>${starLine ? `<span class="task-star">${E(starLine)}</span>` : ''}</p>
    </div>
    <div class="today-acts">${t.status === 'done' && !t.reviewOf ? btn(t.gradeStatus === 'done' ? '채점 기록' : '채점', 'gradeForm', t.id, 'sm soft') : (t.reviewOf ? btn(t.reviewDone ? '복습 기록' : '복습 완료', 'record', t.id, 'sm soft') : btn('조정', 'taskEdit', t.id, 'sm'))}${t.course ? btn('여정', 'projectOpen', t.course, 'sm ghost') : ''}</div></div>`;
}

function homeParent() {
  const ts = todayTasks(), ev = todayEvents();
  const doneN = ts.filter(t => t.status === 'done').length;
  const queue = S.requests.filter(r => !r.closed);
  const waiting = S.tasks.filter(t => t.gradeStatus === 'requested' && live(t) && mine(t.child))
    .sort((a, b) => String(a.date).localeCompare(String(b.date)));
  const names = S.kids.map(k => k.name).join(' · ');
  const rest = S.breaks.filter(b => b.start <= TODAY() && b.end >= TODAY());
  const overdue = S.courses.filter(p => p.status === '진행 중' && tasksOf(p).some(t => t.date < TODAY() && t.status !== 'done'));
  const pendingWish = pointsOn() ? wishReqList().filter(r => r.status === 'pending').sort((a, b) => (a.requestedAt || 0) - (b.requestedAt || 0)) : [];
  const canEdit = canEditPlans();
  const hk = UI.homeChild && kidOf(UI.homeChild) ? UI.homeChild : '';
  const shown = hk ? ts.filter(t => t.child === hk) : ts;
  const shownDone = shown.filter(t => t.status === 'done');
  const shownTodo = shown.filter(t => t.status !== 'done');
  const favBtns = (S.favs || []).slice(0, 4).map(f => `<button type="button" class="fav-quick" data-a="quickFav" data-id="${E(f.id)}">${illusImg(subjectIllusKey(f.subject, f.title), 'illus-xs')}<span>${E(f.title)}</span></button>`).join('');
  return `<section class="hero brand-hero compact-hero">
      <div>
        <div class="tag">자람교무실 · ${E(fmtShort(TODAY()))}</div>
        <h1>오늘도 자라는 아이들</h1>
      </div>
      <img class="hero-art" src="assets/hero-parent-alpha.webp" alt="마음이와 자람이">
    </section>
    ${S.pin.on ? '' : `<button type="button" class="pin-banner" data-a="pinSet" data-id="setup">
      <span class="pin-banner-ic" aria-hidden="true">🔒</span>
      <span class="pin-banner-body"><b>자람교무실을 잠가 둘까요?</b><small>부모님 PIN 네 자리를 정하면 아이는 교무실에 들어올 수 없어요.</small></span>
      <span class="pin-banner-go">PIN 정하기</span></button>`}
    ${rest.length ? `<p class="timebox"><img class="rest-art" src="assets/pose-rest.webp" alt="">${E(rest.map(b => (b.kind && b.kind !== b.title ? b.kind + ' · ' : '') + b.title).join(' / '))} · 오늘은 쉬어 가는 날이에요.</p>` : ''}
    <section class="today-top card">
      <div class="today-head">
        <div class="today-head-body"><h2>오늘의 학습</h2></div>
        <div class="today-char">${illusImg('menu-today', 'illus-lg', '오늘')}</div>
      </div>
      <div class="today-kid-row">
        <label class="today-kid"><span>자녀 선택</span>
          <select data-u="homeChild" aria-label="오늘 볼 자녀">${[['', '전체 아이']].concat(S.kids.map(k => [k.id, k.name])).map(([v, t]) => `<option value="${E(v)}"${hk === v ? ' selected' : ''}>${E(t)}</option>`).join('')}</select></label>
        ${pointsOn() ? `<div class="point-chips" aria-label="아이별 보유 별 포인트">${S.kids.map(k => `<span class="point-chip">${illusImg('rew-star', 'illus-xs', '별')}<span>${E(k.name)}</span><b>${pointBalance(k.id)}</b></span>`).join('')}</div>` : ''}
      </div>
      <div class="today-progress">
        <b>${shownDone.length}/${shown.length}</b><small>완료</small>
        ${bar(shownDone.length, shown.length, 'sage')}
      </div>
      <div class="dash-summary three">
        <div><small>채점 대기</small><b>${waiting.length}</b></div>
        <div><small>확인 요청</small><b>${queue.length}</b></div>
        <div><small>남은 학습</small><b>${shown.length - shownDone.length}</b></div>
      </div>
      <div class="today-kids">${S.kids.map(k => {
        const all = ts.filter(t => t.child === k.id), n = all.filter(t => t.status === 'done').length;
        return `<button type="button" class="kid-pill ${k.id === hk ? 'on' : ''}" data-a="chooseKid" data-id="${E(k.id)}" aria-pressed="${k.id === hk ? 'true' : 'false'}">
          <span class="avatar">${k.photo ? photoTag(k.photo, '', '아이 사진') : '🌱'}</span><b>${E(k.name)}</b><small>${n}/${all.length}</small></button>`;
      }).join('')}</div>
    </section>
    ${moodStrip()}
    ${pendingWish.length ? `<section class="section">${sectionHead(`소원 승인을 기다려요 ${pendingWish.length}`, btn('소원함 보기', 'openWish', '', 'sm soft'))}
      <div class="card wish-reqs">${pendingWish.slice(0, 3).map(r => wishReqRow(r, true)).join('')}</div></section>` : ''}
    ${shown.length ? `<section class="section">${sectionHead('아이들이 오늘 하는 학습')}
      <div class="today-list">${shownTodo.map(parentTaskRow).join('')}${shownDone.map(parentTaskRow).join('')}</div></section>` : `<section class="section"><div class="card">${emptyBox('오늘은 아직 잡힌 학습이 없어요. 학습계획을 등록해 볼까요?')}</div></section>`}
    ${canEdit ? `<section class="section plan-quick">
      <div class="pill-row">${btn('＋ 학습계획 등록', 'quickPlan', '', 'primary')}${btn('일괄 등록', 'quickBulk', '', 'sm')}${btn('지난주 계획 복사', 'copyLastWeek', '', 'sm')}${btn('자주 쓰는 학습', 'quickFavs', '', 'sm soft')}${btn('상세 등록', 'courseForm', '', 'sm')}</div>
      ${favBtns ? `<div class="fav-row"><span class="muted">자주 쓰는 학습</span>${favBtns}</div>` : ''}
    </section>` : ''}
    ${relevantQueue(queue, waiting)}
    ${typeof aiSection === 'function' ? aiSection() : ''}
    ${goalHomeSection()}
    ${bookShortcut()}
    ${overdue.length ? `<section class="section">${sectionHead('남은 분량이 있는 교재')}
      <div class="card">${overdue.map(p => `<div class="row"><span class="row-illus">${illusImg(subjectIllusKey(p.subject, p.title), 'illus-sm', p.subject)}</span><div style="flex:1"><b>${E(p.title)}</b><p class="muted">${E(kidName(p.child))} · 남은 ${remainQty(p)}${typeUnit(p)}</p></div>
      <div class="actions">${btn('배움 여정', 'projectOpen', p.id, 'sm soft')}${btn('재배정', 'replan', p.id, 'sm')}</div></div>`).join('')}</div></section>` : ''}
    <section class="section">${sectionHead('오늘의 가족 일정', btn('+ 일정', 'eventForm', '', 'sm'))}
      <div class="card">${ev.length ? ev.map(e => `<button type="button" class="dash-row" data-a="agendaDetail" data-id="event:${E(e.id)}">
        <span class="sym">📌</span><span><b>${E(e.title)}</b><small>${e.series ? '↻ ' + E(repeatLabel(e)) + ' · ' : ''}${E(e.child ? kidName(e.child) : e.kind)}${e.note ? ' · ' + E(e.note) : ''}</small></span>
        <span class="time">${E(timeRange(e, true))}</span></button>`).join('') : emptyBox('등록된 일정이 없어요.')}</div></section>
    ${S.courses.length ? '' : `<section class="section"><div class="card">
      <h3>아직 등록한 교재가 없어요</h3>
      <p class="muted" style="margin:4px 0 10px">아이의 교재나 활동을 등록하면 학습 요일과 목표일에 맞춰 오늘 할 만큼을 자동으로 나눠 드려요.</p>
      <div class="pills">${btn('+ 첫 교재·활동 등록', 'courseForm', '', 'primary sm')}${btn('가족 코드 공유', 'codeSheet', '', 'sm')}</div></div></section>`}
    <section class="section">${sectionHead('바로 하기')}
      <div class="pills">${btn('+ 교재·활동', 'courseForm', '', 'primary')}${btn('+ 교육 목표', 'goalForm', '')}${btn('목표 템플릿', 'goalTemplate', '')}${btn('+ 시험 결과', 'examForm', '')}${btn('+ 책 등록', 'bookForm', '', '')}${btn('+ 성장기록', 'noteForm', '')}${btn('+ 격려 메시지', 'cheerForm', '')}${btn('+ 휴일·방학', 'breakForm', '')}${btn('성장기록 인쇄', 'print', '', '')}</div></section>`;
}
/* 채점 대기 · 확인 요청 — 부모가 할 일만 모아 카드로 */
function relevantQueue(queue, waiting) {
  const gradeSec = waiting.length ? `<section class="section">${sectionHead(`채점을 기다리는 학습 ${waiting.length}`, `<small class="muted" style="font-size:12px">아이가 채점을 요청했어요</small>`)}
      <div class="card">${waiting.map(t => `<div class="row"><div style="flex:1">
        ${chip(kidName(t.child), 'line')}${chip('채점 요청됨', 'line')}${t.totalQ ? chip(`전체 ${t.totalQ}문제`) : ''}
        <h3 style="margin-top:3px">${E(taskTitle(t))}</h3>
        <p class="muted">${E([fmtMD(t.date), descOf(t), courseOf(t.course) ? courseOf(t.course).subject : ''].filter(Boolean).join(' · '))}</p>
      </div><div class="actions">${btn('채점하기', 'gradeForm', t.id, 'primary sm')}</div></div>`).join('')}</div></section>` : '';
  const reqSec = queue.length ? `<section class="section">${sectionHead('부모님 확인이 필요해요', btn('자람교실 보기', 'chooseKid', S.kids[0]?.id || '', 'sm ghost'))}
      <div class="card">${queue.map(r => `<button type="button" class="dash-row" data-a="requestDetail" data-id="${E(r.id)}">
        <span class="sym">${r.kind === '채점 요청' ? '☑' : r.kind === '어려웠어요' ? '!' : '◌'}</span>
        <span><b>${E(kidName(r.child))} · ${E(r.title)}</b><small>${E(r.kind)} · ${E(r.text)}</small></span>
        <span class="time">답하기</span></button>`).join('')}</div></section>` : '';
  return gradeSec + reqSec;
}

function homeStudent() {
  const k = selectedKid();
  if (!k) return emptyBox('아직 등록된 아이가 없어요.');
  const ts = todayTasks();
  const doneN = ts.filter(t => t.status === 'done').length;
  /* 완료한 카드는 아래로 내려가고, 오늘 할 학습이 위에 먼저 보인다 */
  const shownTs = ts.slice().sort((a, b) => (a.status === 'done' ? 1 : 0) - (b.status === 'done' ? 1 : 0));
  const rest = S.breaks.filter(b => b.start <= TODAY() && b.end >= TODAY());
  const myReq = S.requests.filter(r => r.child === k.id && !r.closed).length;
  const answers = S.requests.filter(r => r.child === k.id && r.closed && r.reply).slice(-3).reverse();
  const greeting = S.notes.find(n => n.child === k.id && n.date === TODAY() && n.kind === '하루 인사');
  const allDone = ts.length > 0 && ts.every(t => t.status === 'done');
  const bonusNow = pointAwardByKey(pointTodayKey(k.id));
  return `<section class="hero student-hero compact-hero">
      <div><div class="tag">자람교실 · ${E(fmtShort(TODAY()))}</div>
      <h1>${E(k.name)}의 오늘</h1></div>
      <img class="hero-art" src="assets/hero-student-alpha.webp" alt="마음이와 연필을 든 자람이">
    </section>
    ${pointsOn() ? `<button type="button" class="star-band" data-a="openWish" aria-label="보유 별 포인트 ${pointBalance(k.id)}개, 소원함 보기">
      ${illusImg('rew-star', 'illus-md', '별')}
      <span class="star-band-body"><small>보유 별 포인트</small><b>${pointBalance(k.id)}<em>개</em></b></span>
      <span class="star-band-go">소원함 <span aria-hidden="true">›</span></span>
    </button>` : ''}
    ${moodLine(k)}
    <div class="study-tools">
      ${canEditPlans() ? btn('＋ 학습계획', 'quickPlan', '', 'sm primary') : ''}
      ${canEditPlans() ? `<button type="button" class="sm ghost" data-a="editCards" aria-pressed="${UI.cardTools ? 'true' : 'false'}">${UI.cardTools ? '순서 정리 끝' : '순서 바꾸기'}</button>` : ''}
      ${S.kids.length > 1 ? `<label class="kid-switch"><span>자녀</span><select data-u="studentId" aria-label="자녀 선택">${S.kids.map(x => `<option value="${E(x.id)}"${x.id === UI.studentId ? ' selected' : ''}>${E(x.name)}</option>`).join('')}</select></label>` : ''}
    </div>
    ${rest.length ? `<p class="timebox"><img class="rest-art" src="assets/pose-rest.webp" alt="">${E(rest.map(b => b.title).join(' / '))} · 오늘은 쉬어 가는 날이에요.</p>` : ''}
    <section class="section study-section">
      <div class="study-card ${UI.cardTools ? 'tools' : ''}">
        <div class="study-top">
          <div class="study-top-title">${illusImg('menu-today', 'illus-sm', '오늘')}<b>오늘의 학습</b></div>
          <div class="study-top-right">${btn('+ 개인 학습', 'personalForm', k.id, 'sm personal-btn')}<span class="study-count">${doneN}/${ts.length} 완료</span></div>
        </div>
        ${bar(doneN, ts.length, 'sage')}
        ${pointsOn() && allDone ? `<p class="study-bonus-line">${illusImg('rew-star', 'illus-xs', '별')}<span>오늘 학습을 모두 마쳤어요!${bonusNow && bonusNow.active ? ` 보너스 별 ${pointCfg().allToday}개를 받았어요.` : ''}</span></p>` : ''}
        ${myReq ? `<p class="study-req-line">${chip('도움 요청 ' + myReq, 'line')}<small class="muted">부모님이 확인하고 있어요</small></p>` : ''}
        <div class="study-list">${ts.length ? shownTs.map((t, i) => studentTaskCard(t, i, shownTs)).join('') : `<div class="study-empty"><img class="empty-art" src="assets/pose-write-jarami.webp" alt="">${emptyBox('오늘 계획된 공부가 없어요. 여유롭게 쉬어 가도 좋아요.')}</div>`}</div>
      </div></section>
    ${cheerCardStudent(k)}
    ${bookShortcut()}
    ${studentGradeSection(k)}
    ${studentGoalSection(k)}
    <section class="section">${sectionHead('오늘의 일정')}
      <div class="card">${todayEvents().length ? todayEvents().map(e => `<div class="row"><div><b>${E(e.title)}</b><p class="muted">${E([timeRange(e), e.kind].filter(Boolean).join(' · '))}</p></div></div>`).join('') : emptyBox('오늘은 따로 정해진 일정이 없어요.')}</div></section>
    ${answers.length ? `<section class="section">${sectionHead('부모님 답변')}<div class="card">${answers.map(r => `<div class="row"><div><b>${E(r.title)} · ${E(r.kind)}</b><p class="muted">${E(r.text)}</p><p>💌 ${E(r.reply)}</p></div></div>`).join('')}</div></section>` : ''}
    <section class="section">${sectionHead('하루 인사')}
      <div class="card"><div class="pills">${btn(greeting?.title === '등교' ? '하교 인사 남기기' : '등교 인사 남기기', 'checkin', k.id, 'soft')}
      <small class="muted">${greeting ? E(greeting.title) + ' 인사를 남겼어요.' : '하고 싶을 때만 눌러요.'}</small></div></div></section>`;
}

function studentTaskCard(t, idx = 0, list = []) {
  /* 간결화 — 기본 카드에는 과목 그림·교재명·실제 범위·별 포인트·체크만 둔다.
     시간·장소·전체 진도·메모·사진은 상세(⋯)와 배움 여정에서 볼 수 있다 */
  const p = courseOf(t.course);
  const done = t.status === 'done';
  const rev = !!t.reviewOf;
  const subjRaw = taskSubject(t);
  const subj = rev ? '복습' : (subjRaw || (t.personal ? '나의 학습' : '기타'));
  const sk = subjectClass(rev ? '복습' : subjRaw);
  const gradeChip = t.gradeStatus === 'done' ? chip(`채점 ${gradePct(t)}%`, 'sage')
    : t.gradeStatus === 'requested' ? chip('채점 요청됨', 'line') : '';
  const ask = (done && !rev && !t.gradeStatus) ? `<button type="button" class="mini-link" data-a="gradeAsk" data-id="${E(t.id)}">채점 요청하기</button>` : '';
  const result = (!rev && t.gradeStatus === 'done') ? `<button type="button" class="mini-link" data-a="gradeResult" data-id="${E(t.id)}">채점 결과 보기</button>` : '';
  const revLink = rev ? `<button type="button" class="mini-link" data-a="record" data-id="${E(t.id)}">${t.reviewDone ? '복습 기록 보기' : '복습 완료 기록'}</button>` : '';
  const big = taskRange(t);
  const starLine = taskStarLine(t, done);
  const starTag = starLine ? `<span class="star-tag ${done ? 'got' : ''}">${illusImg('rew-star', 'illus-xs', '별')}<span>${E(starLine)}</span></span>` : '';
  const cel = UI.celebrate === t.id;
  const burst = cel ? `<span class="star-burst" aria-hidden="true"><i>★</i><i>✦</i><i>♥</i><i>★</i><i>✦</i></span>` : '';
  return `<article class="study-row ${sk} ${done ? 'done' : ''} ${cel ? 'celebrate' : ''}"${cel ? ' data-celebrate="1"' : ''}>
    <span class="study-illus">${p && p.cover ? coverTag(p.cover, 'course-cover') : illusImg(rev ? 'mgr-checklist' : taskIllusKey(t), 'illus-md', subj)}</span>
    <div class="study-main">
      <div class="study-kicker"><span class="study-subj">${E(subj)}</span><span class="study-sep" aria-hidden="true">·</span><span class="study-title">${E(taskTitle(t))}</span>${rev ? '<em class="mini-chip">복습</em>' : ''}${t.personal && !rev ? '<em class="mini-chip">개인</em>' : ''}</div>
      <div class="study-amount"><b>${E(big)}</b>${starTag}</div>
      ${gradeChip ? `<div class="study-grade">${gradeChip}</div>` : ''}
      ${(ask || result || revLink) ? `<div class="study-links">${ask}${result}${revLink}</div>` : ''}
    </div>
    <button type="button" class="tick ${done ? 'on' : ''}" data-a="toggleDone" data-id="${E(t.id)}" aria-pressed="${done ? 'true' : 'false'}"
      aria-label="${E(taskTitle(t))} ${done ? '완료 취소' : '완료로 표시'}"><span class="tick-dot" aria-hidden="true">${done ? '✓' : ''}</span></button>
    <div class="study-side">
      <button type="button" class="dots" data-a="record" data-id="${E(t.id)}" aria-label="${E(taskTitle(t))} 상세 기록">⋯</button></div>
    <div class="study-move">
      <button type="button" class="mv" data-a="moveTask" data-id="${E(t.id)}|up" aria-label="위로 옮기기" ${idx === 0 ? 'disabled' : ''}>↑</button>
      <button type="button" class="mv" data-a="moveTask" data-id="${E(t.id)}|down" aria-label="아래로 옮기기" ${idx === list.length - 1 ? 'disabled' : ''}>↓</button>
    </div>
    ${burst}
  </article>`;
}

/* 아이 홈 — 내 채점 결과와 부모님 피드백을 바로 볼 수 있게 */
function studentGradeSection(k) {
  const list = S.tasks.filter(t => t.child === k.id && t.gradeStatus === 'done')
    .slice().sort((a, b) => String(b.gradedAt || b.date).localeCompare(String(a.gradedAt || a.date))).slice(0, 3);
  if (!list.length) return '';
  return `<section class="section">${sectionHead('나의 채점 결과', `<small class="muted" style="font-size:12px">오답과 부모님 피드백을 볼 수 있어요</small>`)}
    <div class="card">${list.map(t => {
      const rv = reviewState('grade', t.id);
      return `<button type="button" class="dash-row" data-a="gradeResult" data-id="${E(t.id)}">
        <span class="sym">${gradePct(t) >= 80 ? '🌟' : '☑'}</span>
        <span><b>${E(taskTitle(t))}</b><small>${E([fmtMD(t.gradedAt || t.date), `정답 ${t.correct}/${t.totalQ} · ${gradePct(t)}%`, t.wrongNums ? '오답 ' + t.wrongNums : '', rv.n ? `복습 ${rv.done}/${rv.n}` : ''].filter(Boolean).join(' · '))}</small></span>
        <span class="time">${t.feedback ? '💬' : ''}</span></button>`;
    }).join('')}</div></section>`;
}

/* ---------- 교육 목표 조각 ---------- */
function goalCard(g, opts = {}) {
  const st = goalStats(g), d = goalDday(g), cs = goalCourses(g);
  const bk = g.bookId ? bookOf(g.bookId) : null;
  const dates = [g.start ? fmtMD(g.start) : '', g.end ? `${goalDateLabel(g)} ${fmtMD(g.end)}` : ''].filter(Boolean).join(' ~ ');
  return `<button type="button" class="goal-card" data-a="goalDetail" data-id="${E(g.id)}" aria-label="${E(g.title)} 목표 자세히 보기">
    <span class="goal-top"><span class="goal-kind">${E(goalKindOf(g))}</span>${chip(goalChildName(g), 'line')}<span class="goal-dday ${d.cls}">${E(d.text)}</span></span>
    <b class="goal-title">${E(g.title)}</b>
    <small class="goal-meta">${E([bk ? `『${bk.title}』` : '', dates, `교재 ${cs.length}개`].filter(Boolean).join(' · '))}</small>
    ${bar(st.done, st.total, st.pct >= 100 ? 'sage' : '')}
    <span class="goal-foot"><small>${st.total ? `${st.done} / ${st.total}` : '아직 연결된 학습이 없어요'}</small><b>${st.pct}%</b></span>
  </button>`;
}
function goalHomeSection() {
  if (!S.goals.length) return '';
  const goals = S.goals.filter(g => !g.child || !UI.filter || g.child === UI.filter).slice().sort(goalSort);
  return `<section class="section">${sectionHead('교육 목표', btn('+ 목표', 'goalForm', '', 'sm') + btn('템플릿', 'goalTemplate', '', 'sm soft'))}
    <div class="goal-list">${goals.map(g => goalCard(g)).join('')}</div></section>`;
}
function studentGoalSection(k) {
  const goals = S.goals.filter(g => !g.child || g.child === k.id).slice().sort(goalSort);
  if (!goals.length) return '';
  return `<section class="section">${sectionHead('나의 목표', `<small class="muted" style="font-size:12px">D-day와 진행률을 볼 수 있어요</small>`)}
    <div class="goal-list">${goals.map(g => goalCard(g)).join('')}</div></section>`;
}

/* ---------- 교육과정 ---------- */
function courseMatches(p, q) {
  if (!q) return true;
  const s = [p.title, p.subject, p.memo, p.link, assignLabel(p), p.type, kidName(p.child)].join(' ').toLowerCase();
  return s.includes(q.toLowerCase());
}
function courseRow(p) {
  /* 2단계 — 교재 하나가 곧 하나의 성장 프로젝트. 목록에서도 자라는 길을 보여 줘요 */
  const st = projectStats(p), eta = projectEta(p), rw = rewardOf(p), stage = GROW_STAGES[st.stage];
  const gotStars = pointsOn() ? sum(pointAwardList().filter(a => a.active && a.kind === 'proj' && a.refId === p.id), a => Number(a.amount) || 0) : 0;
  const pending = tasksOf(p).filter(t => live(t) && t.status !== 'done').sort((a, b) => a.date.localeCompare(b.date))[0];
  const g = p.goalId ? goalOf(p.goalId) : null;
  return `<article class="row course-row project-row">
    <span class="row-illus pj-thumb">${p.cover ? coverTag(p.cover, 'course-cover') : illusImg(subjectIllusKey(p.subject, p.title), 'illus-md', p.subject || '학습')}</span>
    <div class="pj-head">
      <div>${chip(kidName(p.child), 'line')}${chip(p.subject, 'butter')}${p.bookId ? chip('📖 독서 프로젝트', 'sage') : ''}${g ? chip('🎯 ' + goalLabel(g), 'goal') : ''}${placesOf(p).map(pl => chip(pl, 'place')).join('')}${chip(p.status, p.status === '완료' ? 'sage' : p.status === '일시중단' ? 'pink' : '')}</div>
      <h3>${E(p.title)}</h3>
    </div>
    <div class="pj-body">
      <div class="pj-count"><b>${st.done}</b><span>/ ${st.total || 0}${E(st.unit)}</span><b class="pj-percent">${st.pct}%</b></div>
      ${bar(st.done, st.total || 1, st.pct >= 100 ? 'sage' : '')}
      <div class="pj-road" aria-label="${E('성장 단계 ' + stage.name)}">${GROW_STAGES.map((s, i) => `<span class="${i <= st.stage ? 'on' : ''}${i === st.stage ? ' now' : ''}">${illusImg(s.key, 'illus-xs', s.name)}</span>`).join('')}<small>${E(stage.name)}</small></div>
      <p class="pj-eta">${E(eta.text)}${eta.alt ? ` <span class="muted">· ${E(eta.alt)}</span>` : ''}</p>
      ${rw ? `<p class="pj-reward-line">${illusImg(rw.icon, 'illus-xs', '특별 보상')}<span>특별 보상 · ${E(rw.text)}</span></p>` : ''}
      ${gotStars ? `<p class="pj-reward-line pj-points-line">${illusImg('rew-star', 'illus-xs', '별')}<span>모은 별 ${gotStars}개</span></p>` : ''}
      <p class="muted">${E([p.type, assignLabel(p), p.minutes ? `약 ${p.minutes}분` : ''].filter(Boolean).join(' · '))}</p>
      ${p.memo ? `<p class="muted" style="font-size:12.5px">${E(p.memo)}</p>` : ''}
      ${!isParent() && pending ? `<small class="muted">다음 학습: ${E(fmtMD(pending.date) + ' · ' + descOf(pending))}</small>` : ''}
      ${p.link ? `<p style="margin-top:4px"><a href="${E(p.link)}" target="_blank" rel="noopener">교재 열기 ↗</a></p>` : ''}
    </div>
    <div class="pj-actions">${btn('성장 여정', 'projectOpen', p.id, 'sm soft')}${isParent() ? btn('관리', 'courseMenu', p.id, 'sm') : (pending ? btn('오늘 기록', 'record', pending.id, 'sm primary') : '')}</div></article>`;
}
/* 목표별 보기 — 목표 카드 아래에 연결된 교재를 묶고, 연결되지 않은 교재는 따로 모은다 */
function goalGroups(list, q) {
  const childOk = g => isParent() ? (!UI.filter || !g.child || g.child === UI.filter) : (!g.child || g.child === UI.studentId);
  /* 목표 안의 교재는 상태(진행 중/완료)와 관계없이 다 보여 준다 — 진행률이 목표 전체를 말해 주어야 하므로 */
  const pass = p => mine(p.child) && (!UI.subject || p.subject === UI.subject) && (!UI.place || placesOf(p).includes(UI.place)) && courseMatches(p, q);
  const ownOf = g => S.courses.filter(p => p.goalId === g.id && pass(p));
  const hard = !!q || !!UI.subject || !!UI.place;
  const goals = S.goals.filter(childOk).filter(g => {
    const selfHit = !q || [g.title, g.kind, g.memo, goalChildName(g)].join(' ').toLowerCase().includes(String(q).toLowerCase());
    return selfHit && (ownOf(g).length || !hard);
  }).sort(goalSort);
  const linked = new Set(S.courses.filter(p => p.goalId && goalOf(p.goalId)).map(p => p.id));
  const loose = list.filter(p => !linked.has(p.id));
  const groups = goals.map(g => `<div class="goal-group">${goalCard(g)}
    ${ownOf(g).length ? `<div class="card goal-courses">${ownOf(g).map(courseRow).join('')}</div>` : ''}</div>`).join('');
  return `<div class="section">${groups || `<div class="card">${emptyBox(S.goals.length ? (hard ? '이 조건에 맞는 목표가 없어요.' : '아직 교육 목표가 없어요.') : '아직 교육 목표가 없어요. 목표를 만들면 교재를 묶어 진행률을 볼 수 있어요.')}
    ${isParent() ? `<div class="pills">${btn('+ 목표 만들기', 'goalForm', '', 'primary sm')}${btn('템플릿으로 시작', 'goalTemplate', '', 'sm soft')}</div>` : ''}</div>`}</div>
    <section class="section">${sectionHead(`목표에 연결되지 않은 교재 ${loose.length}`, isParent() && loose.length ? `<small class="muted" style="font-size:12px">교재 관리에서 목표를 고를 수 있어요</small>` : '')}
      <div class="card">${loose.length ? loose.map(courseRow).join('') : emptyBox(linked.size ? '모든 교재가 목표에 연결돼 있어요.' : '교재를 등록하면 여기에 모여요.')}</div></section>`;
}
function coursesView() {
  const subjects = Array.from(new Set(S.courses.filter(p => mine(p.child)).map(p => p.subject))).sort();
  const q = (UI.courseQuery || '').trim();
  const list = S.courses.filter(p => mine(p.child) && (!UI.subject || p.subject === UI.subject) && (!UI.place || placesOf(p).includes(UI.place)) && (!isParent() || UI.phase === '전체' || p.status === UI.phase) && courseMatches(p, q));
  const goalView = UI.goalView === 'goal';
  const filters = `<div class="view-tabs">${btn('교재별', 'goalView', 'course', goalView ? 'sm' : 'butter sm')}${btn('목표별', 'goalView', 'goal', goalView ? 'butter sm' : 'sm')}</div>
    ${isParent() ? `<label class="muted" style="font-size:12px">아이<select data-u="filter" style="margin-left:4px">${[['', '가족 전체']].concat(S.kids.map(k => [k.id, k.name])).map(([v, t]) => `<option value="${E(v)}"${UI.filter === v ? ' selected' : ''}>${E(t)}</option>`).join('')}</select></label>` : ''}
    <label class="muted" style="font-size:12px">과목<select data-u="subject" style="margin-left:4px"><option value="">전체 과목</option>${subjects.map(s => `<option value="${E(s)}"${UI.subject === s ? ' selected' : ''}>${E(s)}</option>`).join('')}</select></label>
    <label class="muted" style="font-size:12px">하는 곳<select data-u="place" style="margin-left:4px">${[['', '전체']].concat(PLACES.map(p => [p, p])).map(([v, t]) => `<option value="${E(v)}"${UI.place === v ? ' selected' : ''}>${E(t)}</option>`).join('')}</select></label>
    ${isParent() ? `<label class="muted" style="font-size:12px">상태<select data-u="phase" style="margin-left:4px">${['진행 중', '완료', '일시중단', '전체'].map(s => `<option value="${E(s)}"${UI.phase === s ? ' selected' : ''}>${E(s)}</option>`).join('')}</select></label>` : ''}
    <label class="find"><input type="search" data-u="courseQuery" value="${E(UI.courseQuery || '')}" placeholder="교재·과목·메모 찾기" aria-label="교재 찾기"></label>`;
  const canEdit = canEditPlans();
  const headPills = canEdit
    ? (goalView ? `${btn('+ 목표', 'goalForm', '', 'primary')}${btn('템플릿', 'goalTemplate', '')}`
      : `${btn('＋ 간편 등록', 'quickPlan', '', 'primary')}${btn('일괄 등록', 'quickBulk', '', 'sm')}${btn('+ 교재·활동', 'courseForm', '', 'sm')}`)
    : '';
  const projDone = list.filter(p => projectStats(p).pct >= 100).length;
  const projAvg = list.length ? Math.round(list.reduce((n, p) => n + projectStats(p).pct, 0) / list.length) : 0;
  const summary = `<div class="card pj-summary">
      <div><small>성장 프로젝트</small><b>${list.length}<span>개</span></b></div>
      <div><small>꽃과 열매까지</small><b>${projDone}<span>개</span></b></div>
      <div><small>평균 진행률</small><b>${projAvg}<span>%</span></b></div>
    </div>`;
  const body = goalView ? goalGroups(list, q) : `<div class="section">${list.length ? summary + list.map(courseRow).join('') : `<div class="card">${emptyBox(q ? '찾는 말이 들어간 교재가 없어요.' : isParent() ? '이 조건에 맞는 교재가 없어요. 첫 교재나 활동을 더해 보세요.' : '아직 등록된 공부가 없어요.')}</div>`}</div>`;
  return `<div class="section-head"><div class="title-row"><div><h1>${isParent() ? '교육과정' : '교재별 배움 여정'}</h1></div><img class="title-art" src="assets/pose-write-jarami.webp" alt=""></div>
    ${headPills ? `<div class="pills">${headPills}</div>` : ''}</div>
    ${canEdit ? `<div class="pills plan-tools">${btn('지난주 계획 복사', 'copyLastWeek', '', 'sm')}${btn('자주 쓰는 학습', 'quickFavs', '', 'sm soft')}</div>` : ''}
    <div class="pills">${filters}</div>
    ${body}`;
}

/* ---------- 2단계: 배움 여정 상세 (교재별 성장 프로젝트) ---------- */
function projectMsRow(p, m, st, parent, nextId) {
  const hit = msHit(m, st);
  const state = hit ? '<span class="chip sage">도착</span>' : (nextId === m.id ? '<span class="chip butter">다음 목표</span>' : '<span class="chip line">기다려요</span>');
  return `<div class="pj-ms ${hit ? 'hit' : ''}">
    <span class="pj-ms-mark" aria-hidden="true">${hit ? '✓' : ''}</span>
    <div class="pj-ms-body">
      <b>${E(m.name)}</b>
      <small>${E(`${m.at}${st.unit} 지점 · ${msPct(m, st)}%`)}${m.memo ? ` · ${E(m.memo)}` : ''}</small>
    </div>
    ${state}
    ${parent ? btn('고치기', 'msForm', p.id + '|' + m.id, 'sm ghost') : ''}
  </div>`;
}
function projectPage() {
  const p = courseOf(UI.projectId);
  const back = `<div class="section-head" style="margin-bottom:2px"><button type="button" class="link-back" data-a="projectBack">‹ 교재·목표</button></div>`;
  if (!p || !projectVisible(p)) {
    return `${back}<div class="card">${emptyBox(p ? '다른 아이의 배움 여정은 부모님(자람교무실)만 볼 수 있어요.' : '배움 여정을 찾지 못했어요. 교재·목표에서 다시 골라 주세요.')}</div>`;
  }
  const st = projectStats(p), eta = projectEta(p), rw = rewardOf(p), msAll = msOf(p);
  const g = p.goalId ? goalOf(p.goalId) : null;
  const parent = isParent();
  const nextT = nextTaskOf(p);
  const stage = GROW_STAGES[st.stage];
  const recent = tasksOf(p).filter(t => t.status === 'done' && Number(t.actual) > 0)
    .sort((a, b) => String(b.date).localeCompare(String(a.date))).slice(0, 5);
  /* 성장 길 — 좌→우→좌→우로 굽이진 곡선 지도. viewBox(320×400)의 좌표를 %로 그대로 쓴다 */
  const MAP_W = 320, MAP_H = 400;
  const MAP_NODES = [[58, 46], [252, 118], [68, 194], [250, 268], [160, 344]];
  const MAP_PATH = 'M58 46 C176 46 136 118 252 118 C136 118 184 194 68 194 C184 194 136 268 250 268 C216 268 160 296 160 344';
  /* 길 주변의 작은 꽃·잎 — 지나치는 길에만 은은하게 (너무 많지 않게) */
  const MAP_DECO = [[268, 60, 'flower', '#F49BB4'], [32, 126, 'leaf', '#8DC79B'], [238, 208, 'flower', '#F8CB4B'], [92, 300, 'leaf', '#8DC79B'], [292, 164, 'bud', '#B7D9F2'], [46, 236, 'bud', '#EBD79F']];
  const deco = MAP_DECO.map(([x, y, kind, c]) => {
    if (kind === 'flower') return `<g class="pj-deco"><circle cx="${x}" cy="${y}" r="3.1" fill="${c}" stroke="#303030" stroke-width="1.1"/><circle cx="${x}" cy="${y}" r="1.3" fill="#FFFDF8"/></g>`;
    if (kind === 'leaf') return `<g class="pj-deco"><path d="M${x} ${y + 5} Q${x - 1} ${y - 3} ${x + 7} ${y - 6} Q${x + 6} ${y + 2} ${x} ${y + 5} Z" fill="${c}" stroke="#303030" stroke-width="1.1" stroke-linejoin="round"/></g>`;
    return `<g class="pj-deco"><circle cx="${x}" cy="${y}" r="2.2" fill="${c}" stroke="#303030" stroke-width="0.9"/></g>`;
  }).join('');
  const bandGot = band => pointAwardList().some(a => a.active && a.kind === 'proj' && a.refId === p.id && a.band === band);
  const pcfg = pointCfg();
  const stops = GROW_STAGES.map((s, i) => {
    const on = i <= st.stage;
    const at = st.total > 0 && s.pct > 0 ? Math.round(st.total * s.pct / 100) : 0;
    const side = i === 4 ? 'right' : (i % 2 === 0 ? 'left' : 'right');
    const [nx, ny] = MAP_NODES[i];
    const band = i > 0 ? PROJ_BANDS[i - 1] : null;
    const got = band ? bandGot(band.pct) : false;
    const rate = band ? Number(pcfg[band.key]) || 0 : 0;
    const finish = i === 4;
    return `<div class="pj-stop ${on ? 'on' : ''}${i === st.stage ? ' now' : ''}${finish ? ' finish' : ''} ${side}" style="left:${(nx / MAP_W * 100).toFixed(2)}%;top:${(ny / MAP_H * 100).toFixed(2)}%">
      <span class="pj-node">${illusImg(finish && st.pct >= 100 ? 'grow-flower' : s.key, 'illus-md', s.name)}</span>
      <div class="pj-stop-body"><b>${E(s.name)}${i === st.stage ? '<em class="pj-here">지금 여기</em>' : ''}</b>
        <small>${E(s.pct + '%' + (at ? ` · ${at}${st.unit}` : '') + (i === 0 ? ' · 시작' : on ? ' · 도착' : ''))}</small>
        ${pointsOn() && band && rate > 0 ? `<em class="pj-band ${got ? 'got' : ''}">★ ${rate}개${got ? ' 받음' : ''}</em>` : ''}</div>
      ${i > 0 ? `<em class="pj-star ${on ? 'on' : ''}${got ? ' earned' : ''}" title="${got ? '별 포인트를 받은 지점' : '별 포인트 지점'}">★</em>` : ''}
    </div>`;
  }).join('');
  const nextMs = msAll.list.find(m => !msHit(m, st));
  const finishBox = st.pct >= 100
    ? `<div class="pj-finish-box done"><b>완주했어요!</b>${rw ? `<small>완주 보상 · ${E(rw.text)} · 열렸어요</small>` : `<small>${E(stage.note)}</small>`}${pointsOn() ? `<small class="pj-finish-star">★ 완주 별 ${pcfg.p100}개${bandGot(100) ? ' · 받았어요' : ''}</small>` : ''}</div>`
    : `<div class="pj-finish-box"><b>완주까지 ${st.left}${E(st.unit)} 남았어요!</b>${rw ? `<small>완주 보상 · ${E(rw.text)}</small>` : (st.next ? `<small>${E(st.next.name)}까지 ${st.need}${E(st.unit)}</small>` : '')}${nextMs ? `<small class="pj-next-line">다음 목표까지 <b>${Math.max(1, Number(nextMs.at) - st.done)}${E(st.unit)}</b> · ${E(nextMs.name)}</small>` : ''}</div>`;
  const msHtml = msAll.list.length
    ? msAll.list.map(m => projectMsRow(p, m, st, parent, (msAll.list.find(x => !msHit(x, st)) || {}).id)).join('')
    : `<p class="empty">아직 중간 목표가 없어요.${parent ? ' 아래에서 목표를 더해 주세요.' : ' 부모님이 정해 주시면 여기에 보여요.'}</p>`;
  return `${back}
    <div class="section-head"><div class="title-row"><div><h1>배움 여정</h1></div>${illusImg(stage.key, 'title-illus', stage.name)}</div>
      <div class="pills">${canEditPlans() ? btn('학습계획 고치기', 'courseForm', p.id, 'sm') : ''}${parent ? btn('관리 메뉴', 'courseMenu', p.id, 'sm soft') : ''}</div></div>
    <section class="card pj-hero">
      <div class="pj-hero-top">
        <span class="pj-hero-art">${p.cover ? coverTag(p.cover, 'course-cover') : illusImg(subjectIllusKey(p.subject, p.title), 'illus-lg', p.subject || '학습')}</span>
        <div class="pj-hero-body">
          <div>${chip(kidName(p.child), 'line')}${chip(p.subject, 'butter')}${chip(p.status, p.status === '완료' ? 'sage' : p.status === '일시중단' ? 'pink' : '')}${st.pct >= 100 ? chip('완주', 'sage') : ''}${g ? chip('🎯 ' + goalLabel(g), 'goal') : ''}</div>
          <h2>${E(p.title)}</h2>
          <p class="muted">${E([p.type, assignLabel(p), p.minutes ? `약 ${p.minutes}분` : '', placesOf(p).join('·')].filter(Boolean).join(' · '))}</p>
        </div>
      </div>
      <div class="pj-nums">
        <div><small>현재 진도</small><b>${st.done} / ${st.total || 0}${E(st.unit)}</b></div>
        <div><small>진행률</small><b>${st.pct}%</b></div>
        <div><small>${E(eta.label || '완료일')}</small><b>${eta.date ? E(fmtMD(eta.date)) : E(eta.text)}</b></div>
      </div>
      ${bar(st.done, st.total || 1, st.pct >= 100 ? 'sage' : '')}
      ${eta.alt ? `<p class="pj-eta">${E(eta.text)} <span class="muted">· ${E(eta.alt)}</span></p>` : ''}
      ${p.memo ? `<p class="muted" style="font-size:13px">${E(p.memo)}</p>` : ''}
    </section>
    <section class="section">${sectionHead('성장 길', `<span class="chip butter">${E(stage.name)} 단계</span>`)}
      <div class="card pj-road-card">
        <div class="pj-path pj-map" role="img" aria-label="${E('성장 길 — ' + stage.name + ' 단계')}">
          <svg class="pj-map-svg" viewBox="0 0 ${MAP_W} ${MAP_H}" aria-hidden="true" focusable="false">
            <path class="pj-map-base" d="${MAP_PATH}" pathLength="100" vector-effect="non-scaling-stroke"/>
            <path class="pj-map-fill" d="${MAP_PATH}" pathLength="100" stroke-dasharray="100" stroke-dashoffset="${100 - st.pct}" vector-effect="non-scaling-stroke"/>
            ${deco}
          </svg>
          ${stops}
        </div>
        ${finishBox}
        <p class="pj-star-note"><em class="pj-star on">★</em><span>${pointsOn()
          ? (parent ? '표시한 지점에 도착하면 정해진 <b>별 포인트</b>를 받아요. 받은 별은 소원함에서 볼 수 있어요.' : '표시한 지점에 도착할 때마다 <b>별</b>이 쌓여요.')
          : (parent ? '표시한 곳은 여정의 주요 성장 지점이에요.' : '표시한 곳은 지나온 성장의 자리예요.')}</span></p>
      </div></section>
    <section class="section">${sectionHead(`중간 목표 ${msAll.list.length}`, parent ? btn('+ 중간 목표', 'msForm', p.id + '|', 'sm') : '')}
      <div class="card pj-ms-list">${msHtml}
        <p class="note">${msAll.auto ? '자동으로 만든 목표예요. ' : ''}${parent ? '고치기로 이름·분량·메모를 바꿀 수 있어요.' : '부모님이 정한 중간 목표를 보며 공부해요.'}</p>
        ${parent && !msAll.auto ? `<div class="pills">${btn('자동 중간 목표로 되돌리기', 'msReset', p.id, 'sm ghost')}</div>` : ''}
      </div></section>
    <section class="section">${sectionHead('특별 보상', parent ? btn(rw ? '보상 고치기' : '보상 정하기', 'rewardForm', p.id, 'sm') : '')}
      <div class="card pj-reward-card">
        ${rw ? `${illusImg(rw.icon, 'illus-lg', '특별 보상')}<div><b>${E(rw.text)}</b><p class="muted">${st.pct >= 100 ? '완주해서 특별 보상이 열렸어요!' : '목표를 끝까지 걸으면 이 보상이 기다려요.'}</p></div>${st.pct >= 100 ? chip('열렸어요', 'sage') : ''}` : emptyBox(parent ? '아직 정한 특별 보상이 없어요. 아이와 함께 정해 보세요.' : '아직 정한 특별 보상이 없어요.')}
        ${parent ? `<p class="note">특별 보상은 완주(100%)하면 열려요.${pointsOn() ? ` 완주 별 ${pcfg.p100}개는 완주하면 자동으로 쌓여요.` : ''}</p>` : ''}
      </div></section>
    <section class="section">${sectionHead('진도 관리')}
      <div class="card">
        <p class="muted" style="font-size:13px">오늘 학습을 완료하면 진도와 성장 단계가 바로 바뀌어요.</p>
        <div class="pills">${btn('오늘 학습 보기', 'projectToday', p.id, 'sm primary')}
          ${p.bookId && bookOf(p.bookId) ? btn('자람책장에서 보기', 'bookDetail', p.bookId, 'sm') : ''}
          ${nextT ? btn(`다음 학습 기록 (${fmtMD(nextT.date)})`, 'record', nextT.id, 'sm') : ''}
          ${parent ? btn('남은 진도 재배정', 'replan', p.id, 'sm soft') : ''}
          ${g ? btn('목표 상세', 'goalDetail', g.id, 'sm ghost') : ''}</div>
        ${recent.length ? `<div class="pj-trail"><small class="muted">여정에 남은 발자국</small>${recent.map(t => `<span>${E(fmtMD(t.date))} · ${E(descOf(t) || '완료')}</span>`).join('')}</div>` : ''}
      </div></section>`;
}

/* ---------- 시간표 ---------- */
function agenda(d) {
  const ts = S.tasks.filter(t => t.date === d && live(t) && mine(t.child));
  const ev = S.events.filter(e => e.date === d && (!e.child || mine(e.child)));
  return [
    ...ts.map(t => ({ type: 'task', id: t.id, time: t.time, endTime: t.endTime, order: t.order, child: t.child, title: taskName(t), detail: taskDetail(t), minutes: taskMinLabel(t), places: t.personal ? [] : placesOf(courseOf(t.course)), review: !!t.reviewOf, done: t.status === 'done' })),
    ...ev.map(e => ({ type: 'event', id: e.id, time: e.time, endTime: e.endTime, order: e.order, child: e.child, kind: e.kind, title: e.title, detail: e.kind, repeat: repeatLabel(e), done: false }))
  ].sort(slotSort);
}
function agendaItemHtml(x) {
  const cls = x.type === 'event' ? 'ev' : kidClass(x.child);
  const meta = x.type === 'task'
    ? [kidName(x.child), (x.places || []).join('·'), x.detail, x.minutes || '', x.done ? (x.review ? '복습 완료' : '완료') : ''].filter(Boolean).join(' · ')
    : [x.child ? kidName(x.child) : x.kind, x.child && x.kind ? x.kind : '', x.repeat ? '↻ ' + x.repeat : ''].filter(Boolean).join(' · ');
  return `<div class="tl-row"><div class="tl-time">${E(timeRange(x))}</div>
    <button type="button" class="tl-card ${cls} ${x.done ? 'done' : ''}" data-a="agendaDetail" data-id="${x.type}:${E(x.id)}">
      <b>${E(x.title)}</b><small>${E(meta)}</small></button></div>`;
}
function scheduleView() {
  const label = UI.view === 'month'
    ? `${UI.day.slice(0, 4)}년 ${Number(UI.day.slice(5, 7))}월`
    : UI.view === 'week'
      ? `${fmtMD(weekStart(UI.day))} ~ ${fmtMD(addD(weekStart(UI.day), 6))}`
      : fmtKR(UI.day);
  const toggles = `<div class="section-head"><div><h1>시간표</h1></div>
    ${isParent() ? `<div class="pills">${btn('+ 일정', 'eventForm', '', 'primary sm')}${btn('휴일·방학', 'breakForm', '', 'sm')}</div>` : ''}</div>
    <div class="pills">
      <div class="view-tabs">${['day', 'week', 'month'].map((v, i) => btn(['일간', '주간', '월간'][i], 'view', v, UI.view === v ? 'butter sm' : 'sm')).join('')}</div>
      ${btn('오늘', 'today', '', 'sm ghost')}
      ${isParent() ? `<label class="muted" style="font-size:12px">아이<select data-u="filter" style="margin-left:4px">${[['', '가족 전체']].concat(S.kids.map(k => [k.id, k.name])).map(([v, t]) => `<option value="${E(v)}"${UI.filter === v ? ' selected' : ''}>${E(t)}</option>`).join('')}</select></label>` : ''}
    </div>`;
  const head = `<div class="section-head"><button type="button" data-a="shift" data-id="-1" class="sm">‹ 이전</button>
    <strong>${E(label)}</strong><button type="button" data-a="shift" data-id="1" class="sm">다음 ›</button></div>`;
  const legend = `<div class="legend">${S.kids.filter(k => mine(k.id)).map(k => `<span class="${kidClass(k.id)}">${E(k.name)}</span>`).join('')}<span class="common">가족 공통</span><span class="ev">외부 일정</span><span style="background:#F3F6EF;color:#6E6357">휴식일</span></div>`;
  let body = '';
  if (UI.view === 'month') body = `${head}${monthCalendar()}${dayDetail(UI.day)}`;
  else if (UI.view === 'week') body = `${head}${weekBoard()}${legend}`;
  else body = `${head}${dayDetail(UI.day)}${legend}`;
  return `${toggles}<div class="section">${body}</div>`;
}
function monthCalendar() {
  const first = UI.day.slice(0, 7) + '-01';
  const lead = (wdOf(first) + 6) % 7;
  const daysInMonth = new Date(Number(UI.day.slice(0, 4)), Number(UI.day.slice(5, 7)), 0).getDate();
  const cells = [];
  for (let i = 0; i < lead; i++) cells.push('<span class="cal-cell"></span>');
  for (let dN = 1; dN <= daysInMonth; dN++) {
    const d = `${UI.day.slice(0, 7)}-${pad2(dN)}`;
    const w = wdOf(d), ag = agenda(d), rest = pausedOn(d);
    const dots = ag.slice(0, 4).map(x => `<i class="${x.type === 'event' ? 'ev' : kidClass(x.child)}"></i>`).join('');
    const firstItem = ag[0];
    cells.push(`<button type="button" class="cal-cell ${d === TODAY() ? 'today' : ''} ${d === UI.day ? 'sel' : ''} ${rest ? 'rest' : ''} ${w === 0 ? 'sun' : w === 6 ? 'sat' : ''}"
      data-a="pickDay" data-id="${d}" aria-label="${E(fmtKR(d))}${ag.length ? ` 일정 ${ag.length}건` : ''}${rest ? ' 휴식일' : ''}">
      <span class="num">${dN}</span>
      ${firstItem ? `<span class="mini">${E(firstItem.title)}</span>` : rest ? `<span class="hol">쉼</span>` : ''}
      <span class="dots">${dots}</span></button>`);
  }
  return `<div class="cal"><div class="cal-head">${['월', '화', '수', '목', '금', '토', '일'].map((t, i) => `<span class="${i === 6 ? 'sun' : i === 5 ? 'sat' : ''}">${t}</span>`).join('')}</div>
    <div class="cal-grid">${cells.join('')}</div></div>`;
}
function weekBoard() {
  const start = weekStart(UI.day);
  return `<div class="week-board">${Array.from({ length: 7 }, (_, i) => {
    const d = addD(start, i), ag = agenda(d), rest = pausedOn(d);
    return `<div class="week-day ${d === TODAY() ? 'today' : ''}">
      <button type="button" class="wk-head" data-a="openDay" data-id="${d}" style="border:0;background:transparent;width:100%" aria-label="${E(fmtKR(d))} 자세히 보기">
        <b>${WD[wdOf(d)]}요일</b><small>${Number(d.slice(5, 7))}/${Number(d.slice(8))}${rest ? ' · 쉼' : ''}</small></button>
      <div class="wk-body">${ag.length ? ag.map(x => `<button type="button" class="wk-item ${x.type === 'event' ? 'ev' : kidClass(x.child)} ${x.done ? 'done' : ''}" data-a="agendaDetail" data-id="${x.type}:${E(x.id)}">
        <b>${E(x.title)}</b><small>${E([timeRange(x, true), x.type === 'task' ? kidName(x.child) : (x.child ? kidName(x.child) : x.kind)].filter(Boolean).join(' · '))}</small></button>`).join('') : `<span class="wk-none">${rest ? '쉬어 가는 날' : '비어 있어요'}</span>`}</div></div>`;
  }).join('')}</div>`;
}
function dayDetail(d) {
  const ag = agenda(d), rest = S.breaks.filter(b => b.start <= d && b.end >= d);
  const timed = ag.filter(x => x.time), untimed = ag.filter(x => !x.time);
  return `<div class="card" style="margin-top:12px">
    <div class="section-head"><h2 style="font-size:16px">${E(fmtKR(d))}</h2>
      <div class="pills">${isParent() ? btn('+ 일정', 'eventForm', '', 'sm') : ''}</div></div>
    ${rest.length ? `<p class="timebox"><img class="rest-art" src="assets/pose-rest.webp" alt="">${E(rest.map(b => (b.kind !== b.title ? b.kind + ' · ' : '') + b.title).join(' / '))}</p>` : ''}
    ${ag.length ? `<div class="timeline">${timed.map(agendaItemHtml).join('')}${untimed.length ? `<div class="muted" style="font-size:12.5px;margin:6px 0 -2px">순서대로 · 시간 미지정</div>${untimed.map(agendaItemHtml).join('')}` : ''}</div>` : emptyBox('등록된 일정이 없어요.')}
  </div>`;
}

/* ---------- 성장기록 ---------- */
function storyItems(child = null, range = null) {
  const pass = child === null ? (c => mine(c)) : childPass(child);
  return S.notes.filter(n => n.kind !== '하루 인사' && pass(n.child) && (!range || (n.date >= range.from && n.date <= range.to)))
    .slice().sort((a, b) => String(b.date).localeCompare(String(a.date)));
}
function studyGroups(child = null, range = null) {
  const pass = child === null ? (c => mine(c)) : childPass(child);
  const map = new Map();
  for (const t of S.tasks) {
    if (!(t.actual > 0) || !pass(t.child) || !live(t)) continue;
    if (range && (t.date < range.from || t.date > range.to)) continue;
    const p = courseOf(t.course); if (!p) continue;
    if (!map.has(p.id)) map.set(p.id, { p, items: [] });
    map.get(p.id).items.push(t);
  }
  return Array.from(map.values()).map(g => {
    g.items.sort((a, b) => String(b.date).localeCompare(String(a.date)));
    g.total = sum(g.items, t => t.actual);
    return g;
  }).sort((a, b) => String(b.items[0]?.date || '').localeCompare(String(a.items[0]?.date || '')));
}
function growthAiSection() {
  if (!isParent()) return '';
  const list = (S.aiDocs || []).filter(d => mine(d.child))
    .slice().sort((a, b) => String(b.date).localeCompare(String(a.date)) || (b.u || 0) - (a.u || 0));
  if (!list.length) return '';
  return `<section class="section">${sectionHead(`AI 기록 ${list.length}`, `<span class="muted" style="font-size:12.5px">주간 리포트 · 학습지</span>`)}
    <div class="card">${list.slice(0, 20).map(d => `<div class="row"><div style="flex:1;min-width:0">
      <div class="chips-row">${chip(d.kind === 'report' ? '주간 리포트' : '학습지', 'butter')}${chip(kidName(d.child), 'line')}${d.period && d.period.from ? chip(`${fmtMD(d.period.from)} ~ ${fmtMD(d.period.to)}`, 'line') : ''}</div>
      <h3 style="margin-top:3px">${E(d.title)}</h3>
      <p class="muted">${E([fmtMD(d.date), d.data && d.data.questions ? `${d.data.questions.length}문제` : ''].filter(Boolean).join(' · '))}</p>
    </div><div class="actions">${btn('보기', 'aiDoc', d.kind + ':' + d.id, 'sm soft')}</div></div>`).join('')}</div></section>`;
}

/* ---------- 6순위: 성장 리포트 · 마음 · 격려 · 포트폴리오 ---------- */
const GKINDS = [['all', '전체'], ['study', '학습'], ['read', '독서'], ['after', '독후활동'], ['mood', '마음'], ['cheer', '격려'], ['share', '나눔'], ['photo', '사진'], ['story', '배움 이야기']];
const GVIEWS = [['list', '모아 보기'], ['photos', '사진 포트폴리오'], ['marks', '채점 · 시험']];
/* 지금 화면에서 고른 자녀 — 아이 기기에서는 늘 자기 자신 */
const reportKid = () => isParent() ? (UI.rpChild || '') : (UI.studentId || '');
const growthListRange = () => rangeOfKind(UI.gPeriod, UI.rpAnchor || TODAY());

/* 오늘의 마음 — 아이 화면의 한 줄, 부모 화면의 미니 배지 */
function moodLine(k) {
  if (!k) return '';
  const m = moodOf(k.id), d = m ? moodDef(m.mood) : null;
  return `<button type="button" class="mood-line ${m ? 'on' : ''}" data-a="moodForm" data-id="${E(k.id)}" aria-label="오늘 마음 ${d ? E(d.label) : '남기기'}">
    ${illusImg(d ? d.icon : 'mood-calm', 'illus-md', d ? d.label : '마음')}
    <span class="mood-line-body"><small>오늘 마음</small><b>${d ? E(d.label) : '오늘 마음을 남겨 볼까요?'}</b>${m && m.note ? `<em>${E(m.note)}</em>` : ''}</span>
    <span class="mood-line-go">${m ? '바꾸기' : '남기기'}</span>
  </button>`;
}
function moodStrip() {
  if (!S.kids.length) return '';
  return `<div class="mood-strip" aria-label="아이들의 오늘 마음">
    <span class="mood-strip-label">오늘 마음</span>
    ${S.kids.map(k => {
      const m = moodOf(k.id), d = m ? moodDef(m.mood) : null;
      return `<button type="button" class="mood-chip ${m ? 'on' : ''}" data-a="moodForm" data-id="${E(k.id)}">
        ${d ? illusImg(d.icon, 'illus-xs', d.label) : ''}<b>${E(k.name)}</b><span>${d ? E(d.label) : '남기기'}</span></button>`;
    }).join('')}
  </div>`;
}
/* 아이 화면 — 부모님이 남긴 격려 한마디 (가장 최근 것 하나만 따뜻하게) */
function cheerCardStudent(k) {
  const id = k ? k.id : UI.studentId;
  const list = cheerFor(id);
  if (!list.length) return '';
  const latest = list[0];
  const unread = !latest.readAt;
  return `<section class="section cheer-section">
    <article class="cheer-card ${unread ? 'new' : ''}">
      <div class="cheer-head">${illusImg('cheer-note', 'illus-sm', '격려')}<b>부모님의 격려</b>${unread ? '<em class="mini-chip">새 격려</em>' : ''}</div>
      <p class="cheer-text">${E(latest.text)}</p>
      <div class="cheer-foot">
        <small class="muted">${E(fmtMD(latest.date))}${latest.thanksAt ? ' · 고마워요 했어요' : ''}</small>
        <div class="pills">
          <button type="button" class="sm ${latest.thanksAt ? 'soft' : 'butter'}" data-a="cheerThanks" data-id="${E(latest.id)}" ${latest.thanksAt ? 'disabled' : ''}>${latest.thanksAt ? '고마워요 했어요 ♥' : '고마워요 ♥'}</button>
          ${list.length > 1 ? btn(`지난 격려 ${list.length - 1}`, 'cheerList', '', 'sm ghost') : ''}
        </div>
      </div>
    </article></section>`;
}

/* 리포트 카드 — 기간 고르기 · 아이별 진행 · 요약 지표 · 마음 분포 */
function reportCard(range, st) {
  const parent = isParent();
  const kids = S.kids.filter(k => mine(k.id));
  const showKids = parent && !UI.rpChild && kids.length;
  /* 지금 기간을 보고 있으면 '이번 기간' 버튼은 숨김 */
  const cur = reportRange(UI.rpKind || 'month', TODAY());
  const isNow = cur.from === range.from && cur.to === range.to;
  return `<section class="section rp-card no-break">
    <div class="rp-head no-print">
      <div class="rp-tabs" role="tablist" aria-label="리포트 기간">${REPORT_KINDS.map(([k, l]) =>
        `<button type="button" role="tab" aria-selected="${(UI.rpKind || 'month') === k}" data-a="rpKind" data-id="${k}" class="${(UI.rpKind || 'month') === k ? 'on' : ''}">${l}</button>`).join('')}</div>
      ${parent ? `<label class="rp-child">자녀<select data-u="rpChild" aria-label="리포트 자녀">${[['', '가족 전체']].concat(S.kids.map(k => [k.id, k.name])).map(([v, t]) =>
        `<option value="${E(v)}"${(UI.rpChild || '') === v ? ' selected' : ''}>${E(t)}</option>`).join('')}</select></label>` : ''}
    </div>
    <div class="rp-period">
      <button type="button" class="rp-nav no-print" data-a="rpPrev" aria-label="이전 기간">‹</button>
      <div class="rp-period-label"><small>${E(range.short)} 리포트</small><b>${E(range.label)}</b><em>${E(`${fmtMD(range.from)} ~ ${fmtMD(range.to)}`)}</em></div>
      <button type="button" class="rp-nav no-print" data-a="rpNext" aria-label="다음 기간">›</button>
      ${isNow ? '' : `<button type="button" class="sm ghost no-print rp-now" data-a="rpToday">이번 기간</button>`}
    </div>
    <div class="rp-metrics">
      <div class="rp-metric"><small>완료 학습</small><b>${st.done.length}<span>개</span></b></div>
      <div class="rp-metric"><small>학습한 날</small><b>${st.days.length}<span>일</span></b></div>
      <div class="rp-metric"><small>받은 별</small><b>${st.stars}<span>개</span></b></div>
      <div class="rp-metric"><small>나눔</small><b>${st.shareDone.length}<span>번</span></b>${st.shareWonTotal ? `<em>${fmtNum(st.shareWonTotal)}원</em>` : ''}</div>
      <div class="rp-metric"><small>완독 도서</small><b>${st.booksDone.length}<span>권</span></b></div>
      <div class="rp-metric"><small>마음 기록</small><b>${st.moods.length}<span>개</span></b></div>
    </div>
    <div class="rp-mini">
      <span>${chip(`격려 ${st.cheers.length}`, st.cheers.length ? 'pink' : 'line')}</span>
      <span>${chip(`배움 이야기 ${st.stories.length}`, 'butter')}</span>
      <span>${chip(`완주 교재 ${st.finishedCourses.length}`, st.finishedCourses.length ? 'sage' : 'line')}</span>
      <span>${chip(`채점 ${st.gradedIn.length}`, 'line')}</span>
    </div>
    ${showKids ? `<div class="rp-kids">${kids.map(k => {
      const ts = S.tasks.filter(t => live(t) && (t.child === k.id || !t.child) && t.date >= range.from && t.date <= range.to);
      const n = ts.filter(t => t.status === 'done').length;
      return `<div class="rp-kid-row"><span class="who">${E(k.name)}</span><span class="grow">${bar(n, ts.length, 'butter')}</span><small>${n} / ${ts.length} 완료</small></div>`;
    }).join('')}</div>` : ''}
    ${st.moods.length ? `<div class="rp-moods">${st.moodCounts.filter(m => m.n).map(m =>
      `<span class="rp-mood">${illusImg(m.icon, 'illus-xs', m.label)}<span>${E(m.label)}</span><b>${m.n}</b></span>`).join('')}</div>` : ''}
  </section>`;
}

/* 독서 · 교재 통계 */
function statsCard(range, st) {
  const sub = subjectStats(range, st.child);
  const cats = bookCategoryStats(range, st.child);
  const maxN = Math.max(1, ...cats.list.map(c => c.n));
  const maxDone = Math.max(1, ...sub.map(s => s.done));
  return `<section class="section no-break">
    ${sectionHead('독서 · 교재 통계', `<span class="muted" style="font-size:12px">${E(range.label)}</span>`)}
    <div class="card stat-card">
      <div class="stat-block">
        <h3>${illusImg('sub-reading', 'illus-sm', '독서')}독서 <small>${st.booksDone.length}권 완독 · ${fmtNum(st.pagesRead)}쪽 읽음</small></h3>
        <p class="muted stat-sub">분야별 · ${E(cats.scope)}</p>
        ${cats.list.length ? cats.list.slice(0, 6).map(c =>
          `<div class="stat-bar"><span>${E(c.cat)}</span><span class="stat-track"><i style="width:${Math.round(c.n / maxN * 100)}%"></i></span><b>${c.n}</b></div>`).join('')
          : '<p class="empty">아직 책장에 담긴 책이 없어요.</p>'}
        ${st.booksDone.length ? `<ul class="stat-books">${st.booksDone.slice(0, 6).map(b =>
          `<li><b>${E(b.title)}</b><small>${E(fmtMD(b.finished))}${b.category ? ' · ' + E(b.category) : ''}</small></li>`).join('')}</ul>` : ''}
      </div>
      <div class="stat-block">
        <h3>${illusImg('mgr-bookshelf', 'illus-sm', '교재')}교재 · 과목 <small>${st.finishedCourses.length}개 완주</small></h3>
        ${sub.length ? `<table class="stat-table"><thead><tr><th>과목</th><th>완료</th><th>분량</th><th>날</th></tr></thead><tbody>
          ${sub.slice(0, 8).map(s => `<tr><td>${E(s.subj)}</td><td><b>${s.done}</b>/${s.total}</td><td>${fmtNum(s.amount)}</td><td>${s.days}</td></tr>`).join('')}</tbody></table>`
          : '<p class="empty">이 기간에 학습 기록이 없어요.</p>'}
        ${sub.length ? `<div class="stat-bars">${sub.slice(0, 6).map(s =>
          `<div class="stat-bar"><span>${E(s.subj)}</span><span class="stat-track"><i style="width:${Math.round(s.done / maxDone * 100)}%"></i></span><b>${s.done}</b></div>`).join('')}</div>` : ''}
        ${st.finishedCourses.length ? `<p class="muted stat-sub">완주 · ${st.finishedCourses.slice(0, 4).map(p => E(p.title)).join(', ')}${st.finishedCourses.length > 4 ? ' 외' : ''}</p>` : ''}
      </div>
    </div>
  </section>`;
}

/* 필터 — 기간 · 종류 · 자녀 · 찾기 */
function growthFilterBar(listRange) {
  return `<div class="grow-filters no-print">
    <div class="grow-filter-row">
      <label class="grow-period">기간<select data-u="gPeriod" aria-label="기록 기간">
        ${[['all', '전체'], ['week', '이번 주'], ['month', '이번 달'], ['term', '이 학기'], ['year', '올해']].map(([v, t]) =>
          `<option value="${v}"${(UI.gPeriod || 'month') === v ? ' selected' : ''}>${E(t)}</option>`).join('')}
      </select></label>
      <label class="find"><input type="search" data-u="growQuery" value="${E(UI.growQuery || '')}" placeholder="기록·교재·마음 찾기" aria-label="성장기록 찾기"></label>
    </div>
    <div class="grow-kind-row" role="group" aria-label="기록 종류">${GKINDS.map(([k, l]) =>
      `<button type="button" class="gk ${(UI.gKind || 'all') === k ? 'on' : ''}" data-a="gKind" data-id="${k}" aria-pressed="${(UI.gKind || 'all') === k}">${l}</button>`).join('')}</div>
  </div>`;
}

/* 기록 하나하나를 한 줄로 모은다 — 배움 이야기 · 완독 · 완주 · 마음 · 격려 · 나눔 · 사진 */
function growthEntries(range, child = '') {
  const pass = childPass(child);
  const inR = d => !range || (!!d && d >= range.from && d <= range.to);
  const out = [];
  S.notes.filter(n => n && n.kind !== '하루 인사').forEach(n => {
    const bookish = n.kind === '독서' || !!n.bookId;
    const after = /독후/.test(String(n.title || ''));
    out.push({
      key: 'note:' + n.id, id: n.id, src: 'note',
      type: after ? 'after' : (bookish ? 'read' : 'story'),
      label: after ? '독후활동' : (n.kind || '배움 이야기'),
      date: n.date, child: n.child, title: n.title, text: n.text || '', photo: n.photo || '',
      u: Number(n.u) || 0, icon: after ? 'mgr-pencil' : (bookish ? 'sub-reading' : 'menu-journey')
    });
  });
  /* 책장에서 자동으로 — 완독 기록이 이미 있는 책은 겹치지 않게 */
  S.books.filter(b => b && b.status === '완독' && b.finished).forEach(b => {
    if (S.notes.some(n => n.bookId === b.id && /완독/.test(String(n.title || '')))) return;
    const pr = bookProgress(b);
    out.push({
      key: 'book:' + b.id, id: b.id, src: 'book', type: 'read', label: '완독', date: b.finished, child: b.child,
      title: `『${b.title}』 완독`, text: [b.author, pr.total ? `${pr.total}${pr.unit}` : ''].filter(Boolean).join(' · '),
      photo: '', u: Number(b.u) || 0, icon: 'grow-flower'
    });
  });
  /* 배움 여정 — 남은 분량 없이 끝까지 마친 교재 */
  S.courses.forEach(p => {
    const d = courseDoneOn(p);
    if (!d) return;
    out.push({
      key: 'course:' + p.id, id: p.id, src: 'course', type: 'study', label: '완주', date: d, child: p.child,
      title: `「${p.title}」 완주`,
      text: [p.subject, p.finite ? `${p.total}${typeUnit(p)}` : '반복 학습'].filter(Boolean).join(' · '),
      photo: '', u: Number(p.u) || 0, icon: subjectIllusKey(p.subject, p.title)
    });
  });
  moodList().forEach(m => {
    const d = moodDef(m.mood);
    out.push({
      key: 'mood:' + m.id, id: m.id, src: 'mood', type: 'mood', label: '마음', date: m.date, child: m.child,
      title: `오늘의 마음 · ${d.label}`, text: m.note || '', photo: '', u: Number(m.u) || 0, icon: d.icon, mood: m.mood
    });
  });
  cheerList().forEach(c => {
    out.push({
      key: 'cheer:' + c.id, id: c.id, src: 'cheer', type: 'cheer', label: '격려', date: c.date, child: c.child,
      title: '부모님의 격려 메시지', text: c.text, photo: '', u: Number(c.u) || 0, icon: 'cheer-note',
      read: !!c.readAt, thanks: !!c.thanksAt
    });
  });
  shareReqList().filter(r => r.status === 'done').forEach(r => {
    const d = r.realDate || ymd(new Date(Number(r.doneAt) || Number(r.u) || Date.now()));
    out.push({
      key: 'share:' + r.id, id: r.id, src: 'share', type: 'share', label: '나눔', date: d, child: r.child,
      title: r.itemTitle, text: [r.org, r.purpose].filter(Boolean).join(' · '), photo: '',
      u: Number(r.u) || 0, icon: shareArt(r), won: shareReqWon(r), stars: Number(r.stars) || 0
    });
  });
  /* 오늘 한 학습 묶음 — 그 날 무엇을 해냈는지 한 줄로 (모아 보기의 하루 기록) */
  const byDay = new Map();
  S.tasks.filter(t => t.status === 'done' && live(t)).forEach(t => {
    const k = `${t.date}|${t.child || ''}`;
    const g = byDay.get(k) || { date: t.date, child: t.child || '', list: [], u: 0 };
    g.list.push(t);
    g.u = Math.max(g.u, Number(t.u) || 0);
    byDay.set(k, g);
  });
  byDay.forEach(g => {
    const names = g.list.map(t => taskTitle(t)).filter((v, i, a) => a.indexOf(v) === i);
    out.push({
      key: 'day:' + g.date + ':' + g.child, id: g.date + '|' + g.child, src: 'day', type: 'study',
      label: '학습', date: g.date, child: g.child, title: `${g.list.length}개 학습 완료`,
      text: names.slice(0, 3).join(' · ') + (names.length > 3 ? ` 외 ${names.length - 3}개` : ''),
      photo: '', u: g.u, icon: 'mgr-checklist'
    });
  });
  S.tasks.filter(t => t.status === 'done' && (t.photo || t.gradePhoto)).forEach(t => {
    out.push({
      key: 'taskphoto:' + t.id, id: t.id, src: 'task', type: 'photo', label: t.photo ? '학습 인증' : '오답 사진',
      date: t.finished || t.date, child: t.child, title: taskTitle(t),
      text: [taskSubject(t), descOf(t), t.feedback || ''].filter(Boolean).join(' · '),
      photo: t.photo || t.gradePhoto, u: Number(t.u) || 0, icon: taskIllusKey(t)
    });
  });
  S.exams.filter(e => e.photo).forEach(e => {
    out.push({
      key: 'examphoto:' + e.id, id: e.id, src: 'exam', type: 'photo', label: '시험 사진', date: e.date, child: e.child,
      title: e.title, text: [e.kind, examScoreText(e)].filter(Boolean).join(' · '), photo: e.photo,
      u: Number(e.u) || 0, icon: 'mgr-checklist'
    });
  });
  return out.filter(e => pass(e.child) && inR(e.date));
}
function entryActions(e) {
  const parent = isParent();
  const acts = [];
  if (e.src === 'note') {
    if (parent) acts.push(btn('수정', 'noteForm', e.id, 'sm ghost'), btn('삭제', 'deleteNote', e.id, 'sm ghost'));
    else {
      const n = S.notes.find(x => x.id === e.id);
      if (n && n.author === 'student') acts.push(btn('수정', 'noteForm', e.id, 'sm ghost'));
    }
  } else if (e.src === 'cheer') {
    if (parent) acts.push(btn('수정', 'cheerForm', e.id, 'sm ghost'), btn('삭제', 'cheerDelete', e.id, 'sm ghost'));
    else if (!e.thanks) acts.push(btn('고마워요 ♥', 'cheerThanks', e.id, 'sm butter'));
  } else if (e.src === 'mood') {
    if (parent || e.child === UI.studentId) acts.push(btn('마음 고치기', 'moodForm', e.child || UI.studentId, 'sm ghost'));
  } else if (e.src === 'book') acts.push(btn('책 보기', 'bookDetail', e.id, 'sm ghost'));
  else if (e.src === 'day') acts.push(btn('오늘 학습 보기', 'gotoDay', e.id, 'sm ghost'));
  else if (e.src === 'course') acts.push(btn('여정 보기', 'projectOpen', e.id, 'sm ghost'));
  else if (e.src === 'share') acts.push(btn('정원 보기', 'gardenOpen', '', 'sm ghost'));
  else if (e.src === 'task') acts.push(btn('기록 보기', 'record', e.id, 'sm ghost'));
  else if (e.src === 'exam') acts.push(btn('결과 보기', 'examDetail', e.id, 'sm ghost'));
  return acts.join('');
}
function growthTimeline(listRange) {
  const child = reportKid();
  const q = (UI.growQuery || '').trim().toLowerCase();
  const kind = UI.gKind || 'all';
  let list = growthEntries(listRange, child);
  if (kind !== 'all') list = kind === 'photo' ? list.filter(e => e.photo) : list.filter(e => e.type === kind);
  if (q) list = list.filter(e => [e.label, e.title, e.text, kidName(e.child), e.date].filter(Boolean).join(' ').toLowerCase().includes(q));
  list.sort((a, b) => String(b.date).localeCompare(String(a.date)) || (b.u - a.u));
  const kindLabel = (GKINDS.find(k => k[0] === kind) || GKINDS[0])[1];
  const head = sectionHead(`${kindLabel} 기록 ${list.length}`,
    `<span class="muted" style="font-size:12px">${E(listRange ? listRange.label : '전체 기간')}${child ? ' · ' + E(kidName(child)) : ''}</span>`);
  if (!list.length) {
    return `<section class="section">${head}<div class="card" style="text-align:center">
      <img class="empty-art wide" src="assets/reading-pair.webp" alt="">
      ${emptyBox(q || kind !== 'all' ? '이 조건에 맞는 기록이 없어요.' : '아직 이 기간에 남긴 기록이 없어요. 오늘 마음이나 배움 이야기를 남겨 보세요.')}</div></section>`;
  }
  const shown = list.slice(0, 120);
  let lastMonth = '';
  const rows = shown.map(e => {
    const mk = e.date.slice(0, 7);
    const monthHead = mk !== lastMonth ? `<div class="tl-month">${Number(mk.slice(0, 4))}년 ${Number(mk.slice(5, 7))}월</div>` : '';
    lastMonth = mk;
    return `${monthHead}<article class="tl-item ${E(e.type)}">
      <span class="tl-ic">${illusImg(e.icon, 'illus-sm', e.label)}</span>
      <div class="tl-body">
        <div class="tl-meta">${chip(kidName(e.child), 'line')}${chip(e.label, e.type === 'mood' ? 'pink' : e.type === 'cheer' ? 'butter' : e.type === 'share' ? 'sage' : '')}
          <small>${E(fmtShort(e.date))}</small>${e.src === 'share' && e.won ? `<small class="tl-won">${fmtNum(e.won)}원</small>` : ''}
          <span class="tl-acts no-print">${entryActions(e)}</span></div>
        <h3>${E(e.title)}</h3>
        ${e.text ? `<p class="tl-text">${E(e.text)}</p>` : ''}
        ${e.photo ? photoTag(e.photo, 'shot', e.title) : ''}
      </div>
    </article>`;
  }).join('');
  return `<section class="section">${head}<div class="tl-list">${rows}</div>
    ${list.length > shown.length ? `<p class="muted" style="font-size:12.5px;margin-top:6px">최근 ${shown.length}건까지 보여요. 기간을 좁히거나 찾기로 걸러 보세요.</p>` : ''}</section>`;
}

/* 사진 중심 포트폴리오 — 첨부한 사진만 모아 크게 보기 */
function photoItems(range, child) {
  const pass = childPass(child);
  const inR = d => !range || (!!d && d >= range.from && d <= range.to);
  const out = [];
  S.notes.forEach(n => { if (n.photo) out.push({ key: 'note:' + n.id, ref: n.photo, date: n.date, child: n.child, title: n.title, text: n.text || '', label: /독후/.test(String(n.title || '')) ? '독후활동' : (n.kind || '배움 이야기'), id: n.id }); });
  S.tasks.filter(t => t.status === 'done' && t.photo).forEach(t => out.push({ key: 'taskphoto:' + t.id, ref: t.photo, date: t.finished || t.date, child: t.child, title: taskTitle(t), text: [taskSubject(t), descOf(t)].filter(Boolean).join(' · '), label: '학습 인증', id: t.id }));
  S.tasks.filter(t => t.status === 'done' && t.gradePhoto).forEach(t => out.push({ key: 'taskphoto:' + t.id, ref: t.gradePhoto, date: t.gradedAt ? String(t.gradedAt).slice(0, 10) : t.date, child: t.child, title: taskTitle(t), text: [t.gradeStatus === 'done' ? `정답 ${t.correct}/${t.totalQ}` : '', t.feedback || ''].filter(Boolean).join(' · '), label: '오답 사진', id: t.id }));
  S.exams.filter(e => e.photo).forEach(e => out.push({ key: 'examphoto:' + e.id, ref: e.photo, date: e.date, child: e.child, title: e.title, text: [e.kind, examScoreText(e)].filter(Boolean).join(' · '), label: '시험 사진', id: e.id }));
  return out.filter(x => pass(x.child) && inR(x.date))
    .sort((a, b) => String(b.date).localeCompare(String(a.date)));
}
function photoPortfolio(listRange) {
  const child = reportKid();
  const items = photoItems(listRange, child);
  const head = sectionHead(`사진 포트폴리오 ${items.length}`,
    `<span class="muted" style="font-size:12px">${E(listRange ? listRange.label : '전체 기간')}${child ? ' · ' + E(kidName(child)) : ''}</span>`);
  if (!items.length) {
    return `<section class="section">${head}<div class="card" style="text-align:center">
      <img class="empty-art wide" src="assets/reading-pair.webp" alt="">
      ${emptyBox('사진을 붙인 성장기록·독후활동·학습 인증이 여기에 모여요. 기록에 사진을 붙여 보세요.')}</div></section>`;
  }
  return `<section class="section">${head}
    <div class="pf-grid">${items.slice(0, 120).map(x => `<button type="button" class="pf-card" data-a="photoOpen" data-id="${E(x.key)}" aria-label="${E(x.title)} 사진 크게 보기">
      <span class="pf-img">${photoTag(x.ref, 'pf-shot', x.title)}</span>
      <span class="pf-cap"><b>${E(x.title)}</b><small>${E([fmtMD(x.date), x.label].filter(Boolean).join(' · '))}</small></span>
    </button>`).join('')}</div>
    ${items.length > 120 ? `<p class="muted" style="font-size:12.5px;margin-top:6px">최근 120장까지 보여요.</p>` : ''}</section>`;
}
function photoBigSheet(key) {
  const it = photoItems(growthListRange(), reportKid()).find(x => x.key === key);
  if (!it) { toast('사진을 찾지 못했어요.'); return; }
  openSheet(it.label || '사진', `<figure class="pf-big">
    ${photoTag(it.ref, 'pf-big-shot', it.title)}
    <figcaption><b>${E(it.title)}</b><small>${E([fmtMD(it.date), kidName(it.child)].join(' · '))}</small>${it.text ? `<p>${E(it.text)}</p>` : ''}</figcaption>
  </figure>
  <div class="pills" style="margin-top:12px">${it.key.startsWith('note:') ? btn('기록 보기·고치기', 'noteForm', it.id, 'sm soft') : ''}
    ${btn('닫기', 'close', '', 'sm')}</div>`, { wide: true });
}

/* 채점 · 시험 — 기간과 자녀 조건을 그대로 따르는 기존 기록 */
function growthMarks(listRange, child, q) {
  const inR = d => !listRange || (!!d && d >= listRange.from && d <= listRange.to);
  const pass = childPass(child);
  const hit = parts => !q || parts.filter(Boolean).join(' ').toLowerCase().includes(q);
  const graded = S.tasks.filter(t => t.gradeStatus === 'done' && pass(t.child) && inR(String(t.gradedAt || t.date).slice(0, 10)))
    .filter(t => hit([taskTitle(t), t.feedback, t.wrongNums, kidName(t.child), t.gradedAt]))
    .slice().sort((a, b) => String(b.gradedAt || b.date).localeCompare(String(a.gradedAt || a.date)));
  const exams = S.exams.filter(e => pass(e.child) && inR(e.date))
    .filter(e => hit([e.title, e.kind, e.subject, e.feedback, e.wrongNums, kidName(e.child), e.date, e.goalId ? goalLabel(goalOf(e.goalId)) : '']))
    .slice().sort((a, b) => String(b.date).localeCompare(String(a.date)));
  return `<section class="section">${sectionHead(`채점 기록 ${graded.length}`, `<span class="muted" style="font-size:12.5px">정답률 · 오답 · 피드백 · 복습</span>`)}
      <div class="card">${graded.length ? graded.slice(0, 30).map(t => {
        const rv = reviewState('grade', t.id), pct = gradePct(t);
        return `<div class="row"><div style="flex:1;min-width:0">
          ${chip(kidName(t.child), 'line')}${chip(`정답 ${t.correct}/${t.totalQ}`, 'sage')}${chip(`${pct}%`, pct >= 80 ? 'sage' : 'butter')}${rv.n ? chip(rv.all ? '복습 완료' : `복습 ${rv.done}/${rv.n}`, rv.all ? 'sage' : 'line') : ''}
          <h3 style="margin-top:3px">${E(taskTitle(t))}</h3>
          <p class="muted">${E([fmtMD(t.gradedAt || t.date), t.wrongNums ? '오답 ' + t.wrongNums : '오답 없음'].join(' · '))}</p>
          ${t.feedback ? `<p style="font-size:13px;margin-top:2px">💬 ${E(t.feedback)}</p>` : ''}
          ${photoTag(t.gradePhoto, 'shot', '오답 사진')}
        </div><div class="actions">${btn('자세히', 'gradeResult', t.id, 'sm soft')}${isParent() ? btn('고치기', 'gradeForm', t.id, 'sm') : ''}</div></div>`;
      }).join('') : emptyBox(q || listRange ? '이 기간에 채점한 기록이 없어요.' : '채점을 마치면 여기에 정답률·오답·복습이 쌓여요.')}</div></section>
    <section class="section">${sectionHead(`시험 결과 ${exams.length}`, isParent() ? btn('+ 시험 결과', 'examForm', '', 'sm') : '')}
      <div class="card">${exams.length ? exams.slice(0, 30).map(e => {
        const rv = reviewState('exam', e.id), g = e.goalId ? goalOf(e.goalId) : null;
        return `<div class="row"><div style="flex:1;min-width:0">
          ${chip(e.kind, 'butter')}${chip(kidName(e.child), 'line')}${e.subject ? chip(e.subject, 'place') : ''}${g ? chip('🎯 ' + goalLabel(g), 'goal') : ''}${rv.n ? chip(rv.all ? '복습 완료' : `복습 ${rv.done}/${rv.n}`, rv.all ? 'sage' : 'line') : ''}
          <h3 style="margin-top:3px">${E(e.title)}</h3>
          <p class="muted">${E([fmtMD(e.date), examScoreText(e), e.wrongNums ? '오답 ' + e.wrongNums : ''].filter(Boolean).join(' · '))}</p>
          ${e.feedback ? `<p style="font-size:13px;margin-top:2px">💬 ${E(e.feedback)}</p>` : ''}
          ${photoTag(e.photo, 'shot', '오답 사진')}
        </div><div class="actions">${btn('자세히', 'examDetail', e.id, 'sm soft')}${isParent() ? btn('고치기', 'examForm', e.id, 'sm') : ''}</div></div>`;
      }).join('') : emptyBox(q || listRange ? '이 기간에 시험 결과가 없어요.' : isParent() ? '단원평가·모의고사·검정고시·한능검·영어 기출 결과를 남겨 보세요.' : '아직 시험 결과가 없어요.')}</div></section>`;
}

function growthView() {
  const parent = isParent();
  const child = reportKid();
  const range = reportRange(UI.rpKind || 'month', UI.rpAnchor || TODAY());
  const st = reportStats(range, child);
  const listRange = growthListRange();
  const q = (UI.growQuery || '').trim().toLowerCase();
  const groups = studyGroups(child, listRange)
    .filter(g => !q || [g.p.title, g.p.subject, g.p.memo, kidName(g.p.child), (g.items || []).map(t => t.label).join(' ')].filter(Boolean).join(' ').toLowerCase().includes(q));
  const view = GVIEWS.some(v => v[0] === UI.gView) ? UI.gView : 'list';
  return `<div class="section-head"><div class="title-row"><div><h1>${parent ? '성장기록' : '나의 성장'}</h1></div><img class="title-art wide" src="assets/reading-pair.webp" alt=""></div>
    <div class="pills no-print">${btn('인쇄 · PDF', 'print', '', 'primary sm')}${parent ? btn('+ 격려 메시지', 'cheerForm', '', 'sm') : ''}${btn('+ 기록', 'noteForm', '', 'sm')}</div></div>
    ${reportCard(range, st)}
    ${statsCard(range, st)}
    ${growthFilterBar(listRange)}
    <div class="view-tabs no-print grow-views" role="tablist" aria-label="성장기록 보기">${GVIEWS.map(([v, l]) =>
      `<button type="button" role="tab" aria-selected="${view === v}" data-a="gView" data-id="${v}" class="${view === v ? 'butter sm' : 'sm'}">${l}</button>`).join('')}</div>
    ${view === 'photos' ? photoPortfolio(listRange) : view === 'marks' ? growthMarks(listRange, child, q) : growthTimeline(listRange)}
    ${view === 'list' ? `<section class="section">${sectionHead('배움 기록', `<span class="muted" style="font-size:12.5px">학습 기록은 자동으로 쌓여요</span>`)}
      ${groups.length ? `<div class="card">${groups.map(g => `<div class="row"><div style="flex:1">
        ${chip(kidName(g.p.child), 'line')}${chip(g.p.subject, 'butter')}
        <h3 style="margin-top:3px">${E(g.p.title)}</h3>
        <p class="muted">${g.items.length}일 · 누적 ${g.total}${typeUnit(g.p)} · ${g.p.finite ? `${doneQty(g.p)} / ${g.p.total}${typeUnit(g.p)}` : '반복 학습'}</p>
        ${g.p.finite ? bar(doneQty(g.p), g.p.total) : ''}
        <p class="muted" style="font-size:12.5px;margin-top:4px">${g.items.slice(0, 4).map(t => `${fmtMD(t.date)} ${t.actual}${typeUnit(g.p)}`).join(' · ')}${g.items.length > 4 ? ' 외' : ''}</p>
      </div></div>`).join('')}</div>` : `<div class="card">${emptyBox(q ? '찾는 말이 들어간 교재 기록이 없어요.' : '학습을 기록하면 교재별로 여기에 모여요.')}</div>`}</section>` : ''}
    ${growthAiSection()}`;
}

/* ---------- 자람책장 ---------- */
function bookShortcut() {
  const vis = S.books.filter(bookVisible);
  const reading = vis.filter(b => b.status === '읽는 중');
  const want = vis.filter(b => b.status === '읽을 예정').length;
  const done = vis.filter(b => b.status === '완독').length;
  const rows = reading.slice(0, 3);
  return `<section class="section">
    <div class="shelf-home compact">
      <div class="shelf-home-head">
        <div class="shelf-home-title"><h2>자람책장</h2><span class="shelf-count">읽는 중 ${reading.length}권</span></div>
        <button type="button" class="shelf-more" data-a="openBooks">전체 <span aria-hidden="true">›</span></button>
      </div>
      ${rows.length ? `<div class="shelf-now">${rows.map((b, i) => bookNowRow(b, i)).join('')}</div>`
        : `<p class="shelf-now-none">${vis.length ? '지금 읽는 책이 없어요.' : '읽을 책을 책장에 담아 보세요.'}</p>`}
    </div></section>`;
}
function bookNowRow(b, i = 0) {
  const pr = bookProgress(b);
  return `<button type="button" class="shelf-now-row" data-a="bookDetail" data-id="${E(b.id)}" aria-label="${E(b.title)} 자세히 보기">
    <span class="mini-cover"><span class="bk-ph">${E(b.title)}</span>${b.cover ? coverTag(b.cover, 'bk-img') : ''}</span>
    <span class="shelf-now-body">
      <b>${E(b.title)}</b>
      ${pr.total ? bar(pr.done, pr.total, i % 2 ? 'butter' : 'sage') : ''}
    </span>
    ${pr.total ? `<small class="shelf-now-pct">${pr.pct}%</small>` : ''}
  </button>`;
}

function booksView() {
  const kids = isParent() ? S.kids : S.kids.filter(k => k.id === UI.studentId);
  const list = S.books.filter(b => {
    if (!bookVisible(b)) return false;
    if (isParent() && UI.bkChild) {
      if (UI.bkChild === 'common' ? !!b.child : b.child !== UI.bkChild) return false;
    }
    const q = UI.bkQuery.trim().toLowerCase();
    if (q) return `${b.title} ${b.author} ${b.publisher} ${b.category}`.toLowerCase().includes(q);
    return true;
  });
  const counts = { '읽는 중': 0, '읽을 예정': 0, '완독': 0 };
  list.forEach(b => { counts[b.status] = (counts[b.status] || 0) + 1; });
  const head = `<div class="section-head" style="margin-bottom:2px">
      <button type="button" class="link-back" data-a="closeBooks">‹ ${isParent() ? '자람교무실' : '자람교실'}</button></div>
    <div class="section-head"><div class="title-row"><div><h1>자람책장</h1></div>
      <img class="title-art wide" src="assets/reading-pair.webp" alt=""></div>
    <div class="pills">${isParent() ? btn('+ 책 등록', 'bookForm', '', 'primary sm') : ''}</div></div>`;
  const filters = `<div class="pills">
      <div class="view-tabs">${['전체', '읽는 중', '읽을 예정', '완독'].map(s => btn(s === '전체' ? `전체 ${list.length}` : `${s} ${counts[s] || 0}`, 'bkStatus', s, UI.bkStatus === s ? 'butter sm' : 'sm')).join('')}</div>
      ${kids.length > 1 || isParent() ? `<label class="muted" style="font-size:12px">책장<select data-u="bkChild" style="margin-left:4px"><option value="">가족 전체</option>${isParent() ? `<option value="common"${UI.bkChild === 'common' ? ' selected' : ''}>가족 공용</option>` : ''}${kids.map(k => `<option value="${E(k.id)}"${UI.bkChild === k.id ? ' selected' : ''}>${E(k.name)}</option>`).join('')}</select></label>` : ''}
      <label class="bk-find"><input type="search" data-u="bkQuery" value="${E(UI.bkQuery)}" placeholder="책장에서 찾기" aria-label="책장에서 찾기"></label>
    </div>`;
  const shelf = (status, items) => `<section class="section">${sectionHead(`${status} ${items.length}`, '')}
      ${items.length
        ? `<div class="shelf"><div class="shelf-grid">${items.map(bookCard).join('')}</div><i class="shelf-board" aria-hidden="true"></i></div>`
        : `<p class="shelf-none">${status === '읽는 중' ? '지금 읽는 책이 없어요.' : status === '읽을 예정' ? '다음에 읽을 책을 담아 두면 좋아요.' : '아직 완독한 책이 없어요.'}${status === '읽을 예정' && isParent() ? ' ' + btn('+ 책 등록', 'bookForm', '', 'sm soft') : ''}</p>`}</section>`;
  let body;
  if (!S.books.length) {
    body = `<section class="section"><div class="card shelf-empty">
      <div class="shelf-empty-art" aria-hidden="true">${illusImg('mgr-bookshelf', 'illus-xl', '')}${illusImg('menu-books', 'illus-md', '')}</div>
      <h3>아직 책장이 비어 있어요</h3>
      <p class="muted shelf-empty-note">읽고 싶은 책을 한 권 담아 보세요.<br>표지가 책장에 꽂히고, 읽은 만큼 초록 길이 자라나요.</p>
      <div class="pills" style="justify-content:center">${isParent() ? btn('+ 첫 책 등록', 'bookForm', '', 'primary') : ''}</div>
      ${isParent() ? '' : '<p class="note shelf-empty-note">책은 부모님(자람교무실)이 등록할 수 있어요.</p>'}
    </div></section>`;
  } else if (UI.bkStatus === '전체') {
    body = ['읽는 중', '읽을 예정', '완독'].map(s => shelf(s, list.filter(b => b.status === s))).join('');
  } else {
    body = shelf(UI.bkStatus, list.filter(b => b.status === UI.bkStatus));
  }
  return `${head}${filters}${body}`;
}

function bookCard(b) {
  const pr = bookProgress(b), child = b.child ? kidName(b.child) : '가족 공용';
  const meta = b.author || child;
  const pct = pr.total ? clamp(Math.round(pr.done / pr.total * 100), 0, 100) : 0;
  return `<button type="button" class="bk" data-a="bookDetail" data-id="${E(b.id)}" aria-label="${E(b.title)} 자세히 보기">
    <span class="bk-cover"><span class="bk-ph">${E(b.title)}</span>${b.cover ? coverTag(b.cover, 'bk-img') : ''}${b.status === '완독' ? '<i class="bk-badge">완독</i>' : ''}${!b.child ? '<i class="bk-badge common">공용</i>' : ''}</span>
    <span class="bk-title">${E(b.title)}</span>
    <span class="bk-meta">${E(meta)}</span>
    ${b.status === '읽는 중' && pr.total ? `<span class="bk-prog" aria-label="${pct}% 읽음">${bar(pr.done, pr.total, 'sage')}</span>` : ''}
  </button>`;
}

/* ---------- 3단계: 소원함 — 별 포인트 · 보상 · 나눔 ---------- */
const GROWTH_STEPS = [[0, '씨앗'], [5, '새싹'], [20, '어린잎'], [50, '꽃봉오리'], [100, '꽃'], [200, '열매']];
function growthPreview(child) {
  const list = S.tasks.filter(t => t.status === 'done' && live(t) && (child === undefined ? (!isParent() ? (t.child === UI.studentId || !t.child) : true) : (!child || t.child === child || !t.child)));
  const n = list.length;
  let idx = 0;
  GROWTH_STEPS.forEach((st, i) => { if (n >= st[0]) idx = i; });
  const [key, name] = ILLUS_GROWTH[idx];
  const next = ILLUS_GROWTH[idx + 1];
  const base = GROWTH_STEPS[idx][0], goal = next ? GROWTH_STEPS[idx + 1][0] : Math.max(n, base);
  return { n, idx, key, name, nextKey: next ? next[0] : '', nextName: next ? next[1] : '', left: next ? Math.max(0, goal - n) : 0, base, goal };
}
function wishStatusChip(status) {
  if (status === 'pending') return '<span class="chip butter">승인 대기</span>';
  if (status === 'approved') return '<span class="chip sage">승인 완료</span>';
  if (status === 'done') return '<span class="chip sage">보상 완료</span>';
  if (status === 'rejected') return '<span class="chip pink">반려</span>';
  if (status === 'canceled') return '<span class="chip line">취소</span>';
  return '';
}
/* ---------- 4단계: 이웃을 위한 나눔 — 항목·신청·승인·실제 기부 완료 · 나눔의 정원 ---------- */
function shareStatusChip(status) {
  if (status === 'pending') return '<span class="chip butter">승인 대기</span>';
  if (status === 'approved') return '<span class="chip line">승인 완료</span>';
  if (status === 'done') return '<span class="chip sage">실제 기부 완료</span>';
  if (status === 'rejected') return '<span class="chip pink">반려</span>';
  if (status === 'canceled') return '<span class="chip line">취소</span>';
  return '';
}
function shareReqRow(r, parent) {
  const acts = [];
  if (parent) {
    if (r.status === 'pending') {
      acts.push(btn('승인', 'shareApprove', r.id, 'sm primary'));
      acts.push(btn('반려', 'shareReject', r.id, 'sm soft'));
    } else if (r.status === 'approved') {
      acts.push(btn('실제 기부 완료 기록', 'shareDone', r.id, 'sm primary'));
      acts.push(btn('승인 취소', 'shareCancel', r.id, 'sm ghost'));
    }
  } else if (r.status === 'pending' && r.child === UI.studentId) {
    acts.push(btn('신청 취소', 'shareCancel', r.id, 'sm ghost'));
  }
  const dateText = r.status === 'done' && r.realDate ? fmtMD(r.realDate) : wishDate(r.requestedAt || r.u);
  const won = r.status === 'done' ? shareReqWon(r) : (Number(r.estWon) || 0);
  return `<div class="share-req ${E(r.status)}">
    <span class="share-req-art">${illusImg(shareArt(r), 'illus-sm', r.itemTitle)}</span>
    <div class="share-req-body">
      <b>${E(r.itemTitle)}${parent ? ` <em class="share-req-kid">${E(kidName(r.child))}</em>` : ''}</b>
      <small class="share-req-meta">★ ${Number(r.stars) || 0}개 · ${fmtNum(won)}원${dateText ? ' · ' + E(dateText) : ''}</small>
      ${r.childNote ? `<p class="share-req-note">${E(r.childNote)}</p>` : ''}
      ${r.status === 'done' ? `<p class="share-req-done">${E([r.org, r.purpose].filter(Boolean).join(' · '))}${r.memo ? ` — ${E(r.memo)}` : ''}</p>` : ''}
      ${r.status === 'rejected' && r.memo ? `<p class="share-req-memo">사유 · ${E(r.memo)}</p>` : ''}
    </div>
    <div class="share-req-side">${shareStatusChip(r.status)}${acts.length ? `<div class="share-req-acts">${acts.join('')}</div>` : ''}</div>
  </div>`;
}
function shareItemCard(it, parent, child) {
  const avail = child ? pointAvailable(child) : 0;
  const busy = child ? shareReqList().find(r => r.child === child && r.itemId === it.id && (r.status === 'pending' || r.status === 'approved')) : null;
  const hint = it.memo || SHARE_HINTS[it.icon] || '';
  return `<article class="share-item">
    <span class="share-item-art">${illusImg(shareArt(it), 'illus-md', it.title)}</span>
    <div class="share-item-body">
      <b class="share-item-title">${E(it.title)}</b>
      ${hint ? `<small class="share-item-hint">${E(hint)}</small>` : ''}
      ${parent
        ? `<div class="share-item-acts">${btn('고치기', 'shareItemForm', it.id, 'sm soft')}${btn('지우기', 'shareItemDelete', it.id, 'sm ghost')}</div>`
        : (busy
          ? `<span class="share-item-busy">${busy.status === 'pending' ? '승인 대기 중' : '승인 완료 · 기부를 기다려요'}</span>`
          : (avail >= 1
            ? `<button type="button" class="sm primary share-ask" data-a="shareAsk" data-id="${E(it.id)}">나눔 신청</button>`
            : `<span class="share-need">별이 모이면 신청할 수 있어요</span>`))}
    </div>
  </article>`;
}
function shareSectionHtml(parent, child) {
  const items = shareItemList();
  const c = shareCfg();
  const reqs = shareReqList().slice().sort((a, b) => (b.requestedAt || b.u || 0) - (a.requestedAt || a.u || 0));
  const mine = child ? reqs.filter(r => r.child === child) : reqs;
  const pending = mine.filter(r => r.status === 'pending');
  const decided = mine.filter(r => r.status !== 'pending');
  const limitText = c.monthlyLimit ? `${fmtNum(c.monthlyLimit)}원` : '없음';
  const info = parent
    ? `<div class="share-cfg-line"><span>별 ${fmtNum(c.basisStars)}개 = <b>${fmtNum(c.basisKrw)}원</b> · 월 한도 <b>${limitText}</b></span><div class="pills">${btn('환산·한도 설정', 'shareCfgForm', '', 'sm soft')}${btn('+ 나눔 항목', 'shareItemForm', '', 'sm primary')}</div></div>`
    : (() => {
      const avail = child ? pointAvailable(child) : 0;
      const committed = child ? shareMonthCommitted(child) : 0;
      const rest = c.monthlyLimit ? Math.max(0, c.monthlyLimit - committed) : 0;
      return `<p class="share-cfg-line child"><span>별 ${fmtNum(c.basisStars)}개 = ${fmtNum(c.basisKrw)}원 · 지금 별 ${avail}개(약 ${fmtNum(shareWon(avail, c))}원)</span>${c.monthlyLimit ? `<span class="share-limit">이번 달 남은 한도 ${fmtNum(rest)}원</span>` : ''}</p>`;
    })();
  const reqBlock = parent
    ? (pending.length || decided.length ? `<div class="card share-reqs">
        ${pending.length ? pending.map(r => shareReqRow(r, true)).join('') : '<p class="empty">승인을 기다리는 나눔 신청이 없어요.</p>'}
        ${decided.length ? `<details class="share-req-log"><summary>지난 나눔 신청 ${decided.length}건</summary>${decided.slice(0, 30).map(r => shareReqRow(r, true)).join('')}</details>` : ''}
      </div>` : '')
    : `<div class="card share-reqs">
        ${mine.length ? mine.slice(0, 20).map(r => shareReqRow(r, false)).join('') : '<p class="empty">아직 신청한 나눔이 없어요. 나누고 싶을 때 마음을 담아 보세요.</p>'}
      </div>`;
  const reqHead = parent
    ? (pending.length || decided.length ? sectionHead(`나눔 신청 관리${pending.length ? ` · 승인 대기 ${pending.length}` : ''}`) : '')
    : sectionHead('내 나눔 신청');
  return `<section class="section share-section" id="shareSection">
    ${sectionHead('이웃을 위한 나눔')}
    ${info}
    <div class="share-items">${items.length ? items.map(it => shareItemCard(it, parent, child)).join('') : emptyBox(parent ? '아직 나눔 항목이 없어요. 나눔 항목을 더해 보세요.' : '아직 정해진 나눔 항목이 없어요.')}</div>
    ${parent && items.length ? '<p class="note share-note">승인 뒤 실제 기부를 하고 ‘실제 기부 완료 기록’을 남기면 정원에 꽃이 피어요.</p>' : ''}
    ${(parent ? (pending.length || decided.length) : true) ? `${reqHead}${reqBlock}` : ''}
  </section>`;
}
function wishDate(ms) {
  const d = new Date(Number(ms) || 0);
  if (!ms || isNaN(d)) return '';
  return `${d.getMonth() + 1}월 ${d.getDate()}일`;
}
/* 적립·사용 내역 — 받은 별(지급 기록)과 승인된 소원 사용을 시간순으로 모아요 */
function pointLogItems(child) {
  const list = [];
  pointAwardList().filter(a => a.active && (!child || a.child === child)).forEach(a => {
    const kindLabel = a.kind === 'task' ? '학습 완료' : a.kind === 'today' ? '오늘 모두 완료'
      : a.kind === 'read' ? '오늘 독서' : a.kind === 'book' ? '책 완독' : `배움 여정 ${a.band || ''}%`;
    list.push({
      t: Number(a.u) || 0, date: a.date || '', child: a.child || '', title: a.title || '', label: kindLabel,
      amount: Number(a.amount) || 0, icon: a.kind === 'proj' ? 'rew-trophy' : a.kind === 'today' ? 'rew-star' : a.kind === 'read' ? 'sub-reading' : a.kind === 'book' ? 'grow-flower' : 'rew-medal'
    });
  });
  wishReqList().filter(r => r.charged && (!child || r.child === child)).forEach(r => {
    const ts = r.decidedAt || r.requestedAt || r.u || 0;
    list.push({
      t: Number(ts) || 0, date: ts ? ymd(new Date(ts)) : TODAY(), child: r.child || '', title: r.title || '', label: '소원 사용',
      amount: -(Number(r.cost) || 0), icon: r.icon || 'rew-wishbox'
    });
  });
  /* 이웃을 위한 나눔 — 승인·완료로 별이 확정 사용된 기록 */
  shareReqList().filter(r => r.charged && (!child || r.child === child)).forEach(r => {
    const ts = r.approvedAt || r.decidedAt || r.requestedAt || r.u || 0;
    list.push({
      t: Number(ts) || 0, date: ts ? ymd(new Date(ts)) : TODAY(), child: r.child || '', title: r.itemTitle || '나눔', label: '나눔 사용',
      amount: -(Number(r.stars) || 0), icon: shareArt(r)
    });
  });
  return list.sort((a, b) => b.t - a.t);
}
function pointLogHtml(child) {
  const items = pointLogItems(child);
  return `<details class="point-log"><summary>적립 내역 <small>${items.length}건</small></summary>
    ${items.length
      ? `<ul class="plog-list">${items.slice(0, 40).map(x => `<li>
          <span class="plog-ic">${illusImg(x.icon, 'illus-xs', '')}</span>
          <span class="plog-body"><b>${E(x.title)}</b><small>${E([x.label, x.date ? fmtMD(x.date) : '', !child ? kidName(x.child) : ''].filter(Boolean).join(' · '))}</small></span>
          <b class="plog-amt ${x.amount < 0 ? 'minus' : ''}">${x.amount > 0 ? '+' : ''}${x.amount}</b>
        </li>`).join('')}</ul>
        ${items.length > 40 ? '<p class="muted plog-more">최근 40건까지 보여요.</p>' : ''}`
      : '<p class="empty">아직 별 포인트 내역이 없어요.</p>'}
  </details>`;
}
function wishReqRow(r, parent) {
  const stamp = r.status === 'done' && r.doneAt ? r.doneAt : (r.decidedAt || r.requestedAt || r.u);
  const dateText = wishDate(stamp);
  const acts = [];
  if (parent) {
    if (r.status === 'pending') {
      acts.push(btn('승인', 'wishApprove', r.id, 'sm primary'));
      acts.push(btn('반려', 'wishReject', r.id, 'sm soft'));
    } else if (r.status === 'approved') acts.push(btn('보상 완료', 'wishDone', r.id, 'sm primary'));
  } else if (r.status === 'pending' && r.child === UI.studentId) {
    acts.push(btn('신청 취소', 'wishCancel', r.id, 'sm ghost'));
  }
  return `<div class="wish-req ${E(r.status)}">
    <span class="wish-req-art">${illusImg(wishArtOf(r), 'illus-sm', r.title)}</span>
    <div class="wish-req-body">
      <b>${E(r.title)}${parent ? ` <em class="wish-req-kid">${E(kidName(r.child))}</em>` : ''}</b>
      <small class="wish-req-meta">★ ${Number(r.cost) || 0}개${dateText ? ' · ' + E(dateText) : ''}${r.status === 'done' && r.doneAt ? ' 완료' : ''}</small>
      ${r.childNote ? `<p class="wish-req-note">${E(r.childNote)}</p>` : ''}
      ${r.memo ? `<p class="wish-req-memo">${parent ? '메모' : '부모님 메모'} · ${E(r.memo)}</p>` : ''}
    </div>
    <div class="wish-req-side">${wishStatusChip(r.status)}${acts.length ? `<div class="wish-req-acts">${acts.join('')}</div>` : ''}</div>
  </div>`;
}
function wishItemHtml(w, parent, child) {
  const cost = Math.max(1, Number(w.cost) || 1);
  const avail = child ? pointAvailable(child) : 0;
  const bal = child ? pointBalance(child) : 0;
  const can = !!child && avail >= cost;
  const short = child ? Math.max(0, cost - avail) : 0;
  const have = child ? Math.min(bal, cost) : 0;
  const busy = !!child && wishReqList().some(r => r.child === child && r.wishId === w.id && r.status === 'pending');
  /* 아이에게는 지금 모은 별 / 필요한 별을 숫자와 진행 바로 보여 준다 */
  const ratio = child ? `<b>${have}</b> / ${cost}개` : `${cost}개`;
  const pct = child ? clamp(Math.round(have / cost * 100), 0, 100) : 0;
  const goalLine = short > 0 ? `별 ${short}개만 더 모으면 돼요!` : '지금 바로 신청할 수 있어요!';
  return `<article class="wish-item ${parent ? 'is-parent' : ''} ${can || parent || busy ? '' : 'locked'}">
    <span class="wish-item-art">${illusImg(wishArtOf(w), 'illus-md', w.title)}</span>
    <div class="wish-item-body">
      <b class="wish-item-title">${E(w.title)}</b>
      <span class="wish-item-cost">${illusImg('rew-star', 'illus-xs', '별')}<span>${ratio}</span></span>
      ${child ? `<span class="wish-bar" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100" aria-label="${E(w.title)} 별 모은 정도 ${pct}%"><i style="width:${pct}%"></i></span>` : ''}
      ${parent
        ? `<div class="wish-item-acts">${btn('고치기', 'wishForm', w.id, 'sm soft')}${btn('지우기', 'wishDelete', w.id, 'sm ghost')}</div>`
        : (busy
          ? '<span class="wish-item-busy">승인 대기 중</span>'
          : (can
            ? `<button type="button" class="sm primary wish-ask" data-a="wishAsk" data-id="${E(w.id)}">소원 신청</button>`
            : `<button type="button" class="wish-goal" data-a="wishAsk" data-id="${E(w.id)}" disabled><span class="wish-need">${E(goalLine)}</span></button>`))}
    </div>
  </article>`;
}
function wishView() {
  const parent = isParent();
  const k = selectedKid();
  const g = growthPreview();
  const on = pointsOn();
  const child = parent ? '' : (k ? k.id : '');
  const wishes = (S.wishes || []).slice().sort((a, b) => Number(a.cost) - Number(b.cost) || String(a.title).localeCompare(String(b.title)));
  const reqs = wishReqList().slice().sort((a, b) => (b.requestedAt || b.u || 0) - (a.requestedAt || a.u || 0));
  const pending = reqs.filter(r => r.status === 'pending');
  const decided = reqs.filter(r => r.status !== 'pending');
  const myReqs = child ? reqs.filter(r => r.child === child) : [];

  const wallet = !on ? '' : parent
    ? `<section class="section">
        <div class="card star-wallet parent-wallet">
          <div class="star-wallet-head">
            ${illusImg('rew-star', 'illus-lg', '별')}
            <div><small>아이들의 보유 별 포인트</small><p class="muted">학습과 배움 여정으로 모은 별이에요. 아이마다 따로 쌓여요.</p></div>
          </div>
          <div class="star-kid-list">${S.kids.map(kk => {
            const bal = pointBalance(kk.id), hold = pointPending(kk.id) + sharePending(kk.id);
            return `<div class="star-kid">
              <span class="star-kid-name">${E(kk.name)}</span>
              <b>${bal}<em>개</em></b>
              ${hold ? `<small>승인 대기 ${hold}개</small>` : ''}
            </div>`;
          }).join('') || emptyBox('아직 아이가 없어요.')}</div>
          ${pointLogHtml('')}
        </div>
      </section>`
    : `<section class="section">
        <div class="card star-wallet">
          <div class="star-wallet-head">
            ${illusImg('rew-star', 'illus-lg', '별')}
            <div>
              <small>${E(k ? k.name : '')}의 보유 별 포인트</small>
              <b class="star-balance">${child ? pointBalance(child) : 0}<em>개</em></b>
              <p class="muted">${child && (pointPending(child) + sharePending(child)) ? `승인을 기다리는 신청에 ${pointPending(child) + sharePending(child)}개가 묶여 있어요.` : '학습과 배움 여정으로 모은 별이에요.'}</p>
            </div>
          </div>
          ${child ? pointLogHtml(child) : ''}
        </div>
      </section>`;

  const reqSection = !on ? '' : parent
    ? (!pending.length && !decided.length ? '' : `<section class="section">${sectionHead(`소원 신청 관리${pending.length ? ` · 승인 대기 ${pending.length}` : ''}`, '')}
        <div class="card wish-reqs">
          ${pending.length ? pending.map(r => wishReqRow(r, true)).join('') : '<p class="empty">승인을 기다리는 소원 신청이 없어요.</p>'}
          ${decided.length ? `<details class="wish-req-log"><summary>지난 소원 신청 ${decided.length}건</summary>${decided.slice(0, 30).map(r => wishReqRow(r, true)).join('')}</details>` : ''}
        </div></section>`)
    : `<section class="section">${sectionHead('내 소원 신청', '')}
        <div class="card wish-reqs">
          ${myReqs.length ? myReqs.slice(0, 20).map(r => wishReqRow(r, false)).join('') : '<p class="empty">아직 신청한 소원이 없어요. 모은 별로 원하는 소원을 신청해 보세요.</p>'}
        </div></section>`;

  const selfTiles = [
    ['rew-star', '별 포인트', '학습을 마치면 차곡차곡'],
    ['rew-wishbox', '소원함', '이루고 싶은 소원을 담아요']
  ];
  const gardenKidId = parent ? ((S.kids[0] || {}).id || '') : child;
  const doneFor = gardenKidId ? shareDoneCount(gardenKidId) : 0;
  const shareTiles = [
    ['grow-flower', '나눔의 정원', doneFor ? `꽃 ${doneFor}송이 피었어요` : '마음이 꽃으로 피어나요'],
    ['share-heart', '따뜻한 나눔', '기부 · 따뜻한 식사 · 책 선물']
  ];
  const tile = ([ic, t, d], action = '', id = '') => action
    ? `<button type="button" class="wish-tile" data-a="${action}" data-id="${E(id)}">${illusImg(ic, 'illus-md', t)}<div><b>${E(t)}</b><p>${E(d)}</p></div></button>`
    : `<div class="wish-tile">${illusImg(ic, 'illus-md', t)}<div><b>${E(t)}</b><p>${E(d)}</p></div></div>`;
  const gPreview = doneFor
    ? Array.from({ length: Math.min(4, doneFor) }, (_, i) => gardenArtOf(i)).concat(doneFor >= 2 ? ['garden-butterfly'] : [])
    : ['grow-seed', 'grow-sprout', 'grow-leaf', 'grow-flower'];

  const selfBody = on
    ? `<div class="wish-items">${wishes.length ? wishes.map(w => wishItemHtml(w, parent, child)).join('') : `<p class="wish-empty">${parent ? '아직 정한 보상이 없어요. 아이와 함께 하나 더해 보세요.' : '아직 정한 보상이 없어요. 부모님과 함께 정해 보세요.'}</p>`}</div>
       ${parent ? `<div class="wish-add-row">${btn('+ 보상 추가', 'wishForm', '', 'sm primary')}</div>` : ''}`
    : `<div class="wish-tiles">${selfTiles.map(tile).join('')}</div>${parent ? '<p class="wish-note">별 포인트를 켜면 소원을 신청할 수 있어요. 설정 → 별 포인트에서 켤 수 있어요.</p>' : ''}`;

  return `<div class="section-head"><div class="title-row"><div><h1>소원함</h1></div>${illusImg('rew-wishbox', 'title-illus', '소원함')}</div></div>
    ${wallet}
    ${reqSection}
    <section class="section">
      <div class="wish-groups">
        <div class="wish-group self">
          <div class="wish-group-art">${illusImg('rew-wishbox', 'illus-xl', '소원함')}${illusImg('rew-gift', 'illus-md', '선물')}${illusImg('rew-star', 'illus-md', '별')}</div>
          <h2>나를 위한 행복</h2>
          <p>모은 별로 소원을 이루어요.</p>
          ${selfBody}
        </div>
        <div class="wish-group share">
          <div class="wish-group-art">${illusImg('share-hands', 'illus-xl', '나눔의 손')}${illusImg('share-donate', 'illus-md', '기부')}${illusImg('share-heart', 'illus-md', '마음')}</div>
          <h2>이웃을 위한 행복</h2>
          <div class="wish-tiles">${shareTiles.map((x, i) => i === 0 ? tile(x, 'gardenOpen') : tile(x, 'shareGo')).join('')}</div>
          <div class="wish-garden" aria-hidden="true">${gPreview.map(k => illusImg(k, 'illus-xs', '')).join('')}</div>
        </div>
      </div>
    </section>
    ${shareSectionHtml(parent, child)}
    <section class="section">
      ${sectionHead('나의 배움 열매', `<span class="chip sage">${E(g.name)}</span>`)}
      <div class="card wish-growth">
        <div class="wish-stage-art">${illusImg(g.key, 'illus-xl', g.name)}</div>
        <div class="wish-stage-body">
          <h2>${E(g.name)}</h2>
          <p class="muted">${k ? E(parent ? '아이들의' : k.name + '의') : ''} 완료한 학습 <b>${g.n}개</b>${g.nextName ? ` · ${E(g.nextName)}까지 ${g.left}개 남았어요` : ' · 열매 단계까지 왔어요!'}</p>
          ${bar(Math.max(0, g.n - g.base), Math.max(1, g.goal - g.base), 'sage')}
          <div class="growth-road">${ILLUS_GROWTH.map(([key, name], i) => `<span class="${i <= g.idx ? 'on' : ''}">${illusImg(key, 'illus-xs', name)}<small>${name}</small></span>`).join('')}</div>
        </div>
      </div>
    </section>
    <section class="section">
      ${sectionHead('지금 이어서 하기')}
      <div class="pills">${btn('오늘의 학습 보기', 'goto', '0', 'primary')}${btn('교재·목표 보기', 'goto', '1', '')}${btn('자람책장 보기', 'openBooks', '', '')}</div>
    </section>`;
}

/* ---------- 4단계: 나눔의 정원 — 실제 기부가 끝난 나눔만 꽃으로 피어난다 ---------- */
function gardenView() {
  const parent = isParent();
  const allKids = S.kids || [];
  const kids = parent ? allKids : allKids.filter(x => x.id === UI.studentId);
  const child = parent ? (kids.some(x => x.id === UI.gardenKid) ? UI.gardenKid : ((kids[0] || {}).id || '')) : UI.studentId;
  const k = kidOf(child);
  const top = `<div class="section-head" style="margin-bottom:2px"><button type="button" class="link-back" data-a="gardenBack">‹ 소원함</button></div>
    <div class="section-head"><div class="title-row"><div><h1>나눔의 정원</h1></div>${illusImg('grow-flower', 'title-illus', '나눔의 정원')}</div></div>`;
  if (!k) return `${top}<div class="card">${emptyBox('아이를 먼저 골라 주세요.')}</div>`;
  const tabs = parent && kids.length > 1 ? `<div class="pills">${kids.map(x => btn(x.name, 'gardenKid', x.id, x.id === child ? 'butter sm' : 'sm')).join('')}</div>` : '';
  const done = shareDoneList(child);
  const totalWon = shareDoneWon(child);
  const plants = done.map((r, i) => `<span class="garden-plant p${i % 5}" title="${E(r.itemTitle)}">${illusImg(gardenArtOf(i), 'illus-md', r.itemTitle)}</span>`).join('');
  const flies = done.length
    ? `<span class="garden-butterfly b1">${illusImg('garden-butterfly', 'illus-sm', '')}</span>${done.length >= 3 ? `<span class="garden-butterfly b2">${illusImg('garden-butterfly', 'illus-sm', '')}</span>` : ''}${done.length >= 6 ? `<span class="garden-butterfly b3">${illusImg('garden-butterfly', 'illus-sm', '')}</span>` : ''}`
    : '';
  const plot = done.length
    ? `<div class="garden-plot" aria-label="나눔으로 피어난 꽃 ${done.length}송이">${plants}${flies}<i class="garden-ground" aria-hidden="true"></i></div>`
    : `<div class="garden-plot empty"><span class="garden-pot">${illusImg('garden-pot', 'illus-lg', '화분')}${illusImg('grow-seed', 'illus-sm', '씨앗')}</span><p class="muted">아직 정원에 핀 꽃이 없어요. 나눔이 실제 기부로 이어지면 꽃이 피어나요.</p></div>`;
  const records = done.length
    ? done.map(r => `<div class="garden-record">
        <span class="garden-record-art">${illusImg(shareArt(r), 'illus-sm', r.itemTitle)}</span>
        <div class="garden-record-body"><b>${E(r.itemTitle)}</b>
          <small>${E([r.org, r.realDate ? fmtKR(r.realDate) : '', `${fmtNum(shareReqWon(r))}원`, `★ ${Number(r.stars) || 0}개`].filter(Boolean).join(' · '))}</small>
          ${r.purpose ? `<p>${E(r.purpose)}</p>` : ''}
          ${r.memo ? `<p class="muted">${E(r.memo)}</p>` : ''}
        </div></div>`).join('')
    : '<p class="empty">아직 나눔 활동 기록이 없어요.</p>';
  return `${top}
    ${tabs}
    <section class="card garden-summary">
      <div class="garden-stats">
        <div><small>나눔으로 피어난 꽃</small><b>${done.length}<span>송이</span></b></div>
        <div><small>나눔 참여 횟수</small><b>${done.length}<span>번</span></b></div>
        <div><small>실제 누적 기부 금액</small><b>${fmtNum(totalWon)}<span>원</span></b></div>
      </div>
      ${plot}
    </section>
    <section class="section">${sectionHead('나눔 활동 기록', `<small class="muted" style="font-size:12px">${E(k.name)}</small>`)}
      <div class="card garden-records">${records}</div>
    </section>
    <p class="note garden-note">실제 기부가 끝난 나눔만 정원에 피어나요.</p>`;
}

/* ---------- 인쇄 — 고른 기간·자녀에 맞춘 A4 성장 리포트 ---------- */
function printRangeLive() { return reportRange(UI.rpKind || 'month', UI.rpAnchor || TODAY()); }
function buildPrintView() {
  const range = printRangeLive();
  const child = reportKid();
  const st = reportStats(range, child);
  const sub = subjectStats(range, child);
  const cats = bookCategoryStats(range, child);
  const kids = S.kids.filter(k => !child || k.id === child);
  const metric = (label, value, unit = '') => `<div class="p-metric"><small>${E(label)}</small><b>${value}${unit ? `<span>${E(unit)}</span>` : ''}</b></div>`;
  /* 아이별 요약 — 자녀를 고르지 않으면 아이마다 한 줄, 고르면 그 아이 한 줄 */
  const kidRows = (kids.length ? kids : [null]).map(k => {
    const s = k ? reportStats(range, k.id) : st;
    return `<tr><td><b>${E(k ? k.name : '가족 공통')}</b>${k && k.grade ? `<br><span class="p-dim">${E(k.grade)}</span>` : ''}</td>
      <td>${s.done.length}</td><td>${s.days.length}일</td>\n      <td>${s.stars}</td><td>${s.booksDone.length}권</td><td>${fmtNum(s.pagesRead)}쪽</td>
      <td>${s.moods.length}</td><td>${s.cheers.length}</td><td>${s.shareDone.length}${s.shareWonTotal ? ` · ${fmtNum(s.shareWonTotal)}원` : ''}</td>
      <td>${s.finishedCourses.length}</td></tr>`;
  }).join('');
  /* 독서 · 교재 통계 */
  const catRows = cats.list.map(c => `<tr><td>${E(c.cat)}</td><td>${c.n}권</td></tr>`).join('');
  const subRows = sub.map(s => `<tr><td>${E(s.subj)}</td><td>${s.done} / ${s.total}</td><td>${fmtNum(s.amount)}</td><td>${s.days}일</td></tr>`).join('');
  const bookRows = st.booksDone.map(b => `<tr><td>${E(b.finished)}</td><td>${E(kidName(b.child))}</td><td><b>${E(b.title)}</b></td><td>${E(b.category || '-')}</td><td>${fmtNum(b.pages)}쪽</td></tr>`).join('');
  const doneCourseRows = st.finishedCourses.map(p => `<tr><td>${E(courseDoneOn(p))}</td><td>${E(kidName(p.child))}</td><td><b>${E(p.title)}</b></td><td>${E(p.subject)}</td><td>${p.finite ? `${p.total}${E(typeUnit(p))}` : '반복'}</td></tr>`).join('');
  /* 마음 · 격려 */
  const moodSorted = st.moods.slice().sort((a, b) => String(b.date).localeCompare(String(a.date)));
  const moodRows = moodSorted.map(m => `<tr><td>${E(m.date)}</td><td>${E(kidName(m.child))}</td><td><b>${E(moodDef(m.mood).label)}</b></td><td>${E(m.note || '')}</td></tr>`).join('');
  const moodBars = st.moodCounts.filter(m => m.n).map(m => `<span class="p-mood">${E(m.label)} ${m.n}</span>`).join(' ');
  const cheerSorted = st.cheers.slice().sort((a, b) => String(b.date).localeCompare(String(a.date)));
  const cheerRows = cheerSorted.map(c => `<tr><td>${E(c.date)}</td><td>${E(kidName(c.child))}</td><td>${E(c.text)}</td><td>${c.thanksAt ? '고마워요' : ''}</td></tr>`).join('');
  /* 성장기록 — 배움 이야기 · 완독 · 완주 · 나눔 */
  const entries = growthEntries(range, child)
    .filter(e => ['note', 'book', 'course', 'share'].includes(e.src))
    .sort((a, b) => String(b.date).localeCompare(String(a.date)) || (b.u - a.u)).slice(0, 90);
  const entryRows = entries.map(e => `<tr class="p-entry"><td>${E(e.date)}</td><td>${E(kidName(e.child))}</td><td>${E(e.label)}</td>
    <td><b>${E(e.title)}</b>${e.text ? `<br><span class="p-dim">${E(e.text)}</span>` : ''}${e.photo && photoRef(e.photo) ? `<br><img src="${photoRef(e.photo)}" alt="">` : ''}</td></tr>`).join('');
  /* 채점 · 시험 */
  const examRows = st.examsIn.slice().sort((a, b) => String(b.date).localeCompare(String(a.date))).map(e => {
    const rv = reviewState('exam', e.id), g = e.goalId ? goalOf(e.goalId) : null;
    return `<tr><td>${E(e.date)}</td><td>${E(kidName(e.child))}</td><td>${E(e.kind)}</td><td><b>${E(e.title)}</b>${g ? ' <span class="p-dim">' + E(g.title) + '</span>' : ''}</td>
      <td>${E(examScoreText(e))}</td><td>${E(e.wrongNums || '-')}</td><td>${rv.n ? `${rv.done}/${rv.n}` : '-'}</td></tr>`;
  }).join('');
  const gradedRows = st.gradedIn.slice().sort((a, b) => String(b.gradedAt || b.date).localeCompare(String(a.gradedAt || a.date))).map(t =>
    `<tr><td>${E(String(t.gradedAt || t.date).slice(0, 10))}</td><td>${E(kidName(t.child))}</td><td><b>${E(taskTitle(t))}</b></td>
      <td>${t.correct} / ${t.totalQ} (${gradePct(t)}%)</td><td>${E(t.wrongNums || '-')}</td><td>${E(t.feedback || '')}</td></tr>`).join('');
  /* 사진 포트폴리오 (선택) */
  const photos = UI.printPhotos !== false ? photoItems(range, child).filter(x => photoRef(x.ref)).slice(0, 24) : [];
  const photoBlock = photos.length
    ? `<h2>사진 포트폴리오</h2><div class="p-photos">${photos.map(x => `<figure class="p-photo">
        <img src="${photoRef(x.ref)}" alt="${E(x.title)}">
        <figcaption><b>${E(x.title)}</b><small>${E([fmtMD(x.date), kidName(x.child), x.label].filter(Boolean).join(' · '))}</small></figcaption>
      </figure>`).join('')}</div>`
    : (UI.printPhotos !== false ? '<h2>사진 포트폴리오</h2><p class="p-dim">이 기간에 붙인 사진이 없어요.</p>' : '');
  $('#printView').innerHTML = `<h1>${E(S.school)} 성장기록</h1>
    <p class="p-sub">${E(range.short)} 리포트 · ${E(range.label)} (${E(`${fmtMD(range.from)} ~ ${fmtMD(range.to)}`)}) · ${kids.length ? kids.map(k => E(k.name)).join(' · ') : '가족 전체'} · 인쇄일 ${E(fmtKR(TODAY()))}${S.term ? ' · ' + E(S.term) : ''}</p>
    <div class="p-metrics">
      ${metric('완료 학습', st.done.length, '개')}${metric('학습한 날', st.days.length, '일')}${metric('받은 별', st.stars, '개')}
      ${metric('나눔', st.shareDone.length, '번')}${metric('완독 도서', st.booksDone.length, '권')}${metric('마음 기록', st.moods.length, '개')}
      ${metric('격려 메시지', st.cheers.length, '개')}${metric('완주 교재', st.finishedCourses.length, '개')}${metric('배움 이야기', st.stories.length, '개')}
    </div>
    <h2>아이별 요약</h2>
    <table><thead><tr><th>아이</th><th>완료 학습</th><th>학습한 날</th><th>받은 별</th><th>완독</th><th>읽은 쪽수</th><th>마음</th><th>격려</th><th>나눔</th><th>완주 교재</th></tr></thead>
      <tbody>${kidRows || '<tr><td colspan="10">기록이 아직 없어요.</td></tr>'}</tbody></table>
    <h2>독서 · 교재 통계</h2>
    <table><thead><tr><th style="width:40%">독서</th><th>값</th></tr></thead><tbody>
      <tr><td>완독한 책</td><td><b>${st.booksDone.length}권</b></td></tr>
      <tr><td>읽은 쪽수</td><td><b>${fmtNum(st.pagesRead)}쪽</b></td></tr>
      <tr><td>${E(cats.scope)} 분야</td><td>${cats.list.length ? cats.list.map(c => `${E(c.cat)} ${c.n}`).join(' · ') : '-'}</td></tr>
    </tbody></table>
    ${catRows ? `<table style="margin-top:2mm"><thead><tr><th>분야</th><th>권수</th></tr></thead><tbody>${catRows}</tbody></table>` : ''}
    ${bookRows ? `<table style="margin-top:2mm"><thead><tr><th>완독일</th><th>아이</th><th>책</th><th>분야</th><th>쪽수</th></tr></thead><tbody>${bookRows}</tbody></table>` : ''}
    ${subRows ? `<table style="margin-top:2mm"><thead><tr><th>과목</th><th>완료 학습</th><th>완료 분량</th><th>학습한 날</th></tr></thead><tbody>${subRows}</tbody></table>` : ''}
    ${doneCourseRows ? `<table style="margin-top:2mm"><thead><tr><th>완주일</th><th>아이</th><th>교재·활동</th><th>과목</th><th>분량</th></tr></thead><tbody>${doneCourseRows}</tbody></table>` : ''}
    <h2>마음 기록</h2>
    ${moodBars ? `<p class="p-moods">${moodBars}</p>` : ''}
    <table><thead><tr><th style="width:24mm">날짜</th><th style="width:22mm">아이</th><th style="width:32mm">마음</th><th>한 줄</th></tr></thead>
      <tbody>${moodRows || '<tr><td colspan="4">이 기간에 남긴 마음이 없어요.</td></tr>'}</tbody></table>
    <h2>격려 메시지</h2>
    <table><thead><tr><th style="width:24mm">날짜</th><th style="width:22mm">아이</th><th>격려</th><th style="width:20mm">반응</th></tr></thead>
      <tbody>${cheerRows || '<tr><td colspan="4">이 기간에 남긴 격려가 없어요.</td></tr>'}</tbody></table>
    <h2>성장기록</h2>
    <table><thead><tr><th style="width:22mm">날짜</th><th style="width:20mm">아이</th><th style="width:24mm">종류</th><th>기록</th></tr></thead>
      <tbody>${entryRows || '<tr><td colspan="4">아직 남긴 이야기가 없어요.</td></tr>'}</tbody></table>
    <h2>채점 · 시험 결과</h2>
    <table><thead><tr><th style="width:22mm">날짜</th><th style="width:20mm">아이</th><th>학습</th><th style="width:34mm">정답</th><th style="width:22mm">오답</th><th>피드백</th></tr></thead>
      <tbody>${gradedRows || '<tr><td colspan="6">채점 기록이 없어요.</td></tr>'}</tbody></table>
    <table style="margin-top:2mm"><thead><tr><th style="width:20mm">날짜</th><th style="width:18mm">아이</th><th style="width:20mm">구분</th><th>시험</th><th style="width:28mm">점수</th><th style="width:20mm">오답</th><th style="width:14mm">복습</th></tr></thead>
      <tbody>${examRows || '<tr><td colspan="7">아직 시험 결과가 없어요.</td></tr>'}</tbody></table>
    ${photoBlock}
    <p class="p-foot">${E(S.school)} · 마음자람홈스쿨 ${E(range.short)} 성장기록 · 배움으로 자라고 나눔으로 마음을 키워요</p>`;
}
async function doPrint() {
  if (UI.code) await prefetchPhotos();
  buildPrintView();
  window.print();
}
