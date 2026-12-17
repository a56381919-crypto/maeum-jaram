/* 마음자람홈스쿨 — 대화상자·폼·동작 */

/* ---------- 가족 코드 ---------- */
const CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
function genCode() {
  const pick = n => Array.from({ length: n }, () => CODE_ALPHABET[Math.floor(Math.random() * CODE_ALPHABET.length)]).join('');
  return `MJ-${pick(4)}-${pick(4)}`;
}
async function hashPin(pin, code = UI.code || 'local') {
  const text = `${code}:${pin}`;
  try {
    const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
    return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('');
  } catch (e) {
    let h = 5381;
    for (const c of text) h = ((h * 33) ^ c.charCodeAt(0)) >>> 0;
    return 'd' + h.toString(16);
  }
}
function codeSheet(message = '가족 코드가 만들어졌어요') {
  const code = UI.code;
  openSheet(message, `
    <p class="muted" style="margin-bottom:10px">이 코드를 아이 기기의 <b>가족 코드로 들어가기</b>에 적으면, 같은 우리 집 학교로 이어져요.</p>
    <div class="code-show">${E(code)}</div>
    <div class="pills" style="margin-top:12px">
      <button type="button" class="primary" data-a="copyCode">코드 복사</button>
      <button type="button" data-a="shareCode">카카오톡으로 보내기</button>
    </div>
    <p class="note" style="margin-top:10px">${E(FAMILY_HINT)}</p>
    <div class="dialog-foot" style="margin-top:12px"><button type="button" class="primary" data-a="close">확인</button></div>`);
}
function chooseStudentSheet() {
  openSheet('누구로 들어갈까요?', `<p class="muted" style="margin-bottom:8px">자람교실에서 내 이름을 골라 주세요.</p>
    <div class="pick">${S.kids.map(k => `<button type="button" data-a="beKid" data-id="${E(k.id)}">🌱 <b>${E(k.name)}</b>${k.grade ? `<span class="muted">${E(k.grade)}</span>` : ''}</button>`).join('')}</div>
    <p class="note" style="margin-top:10px">자람교무실은 부모님만 들어가요. 헤더의 이름을 누르면 자람교실과 교무실을 오갈 수 있어요.</p>`);
}

/* ---------- PIN ---------- */
function pinPadSheet(opts) {
  const { title, hint, onDone, allowCancel = true, cancelLabel = '취소', onCancel = null } = opts;
  let entered = '';
  const paint = d => {
    d.querySelectorAll('.pin-dots i').forEach((el, i) => el.classList.toggle('on', i < entered.length));
  };
  openSheet(title, `<div class="pin-pad">
      <p class="muted" style="font-size:13px;text-align:center">${E(hint || '')}</p>
      <div class="pin-dots"><i></i><i></i><i></i><i></i></div>
      <div class="pin-keys">${[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => `<button type="button" data-pin="${n}">${n}</button>`).join('')}
        <button type="button" data-pin="del" aria-label="지우기">⌫</button><button type="button" data-pin="0">0</button>
        <button type="button" data-pin="ok" class="primary" aria-label="확인">✓</button></div>
      <p class="form-err" role="alert"></p>
      ${allowCancel ? `<button type="button" data-a="close" class="sm ghost">${E(cancelLabel)}</button>` : ''}
    </div>`, {
    onMount: d => {
      paint(d);
      const cancelBtn = d.querySelector('.pin-pad [data-a="close"]');
      if (cancelBtn && onCancel) cancelBtn.onclick = () => { closeSheet(); onCancel(); };
      d.querySelectorAll('[data-pin]').forEach(b => b.onclick = async () => {
        const k = b.dataset.pin;
        const err = d.querySelector('.form-err');
        err.textContent = '';
        if (k === 'del') { entered = entered.slice(0, -1); paint(d); return; }
        if (k === 'ok') { if (entered.length < 4) { err.textContent = '네 자리를 모두 눌러 주세요.'; return; } return submit(d); }
        if (entered.length >= 4) return;
        entered += k; paint(d);
        if (entered.length === 4) setTimeout(() => submit(d), 120);
      });
      const submit = async d => {
        const btn = d.querySelector('[data-pin="ok"]');
        if (btn) btn.disabled = true;
        try { await onDone(entered); }
        catch (e) { d.querySelector('.form-err').textContent = e.message || '확인하지 못했어요.'; entered = ''; paint(d); if (btn) btn.disabled = false; }
      };
    }
  });
}
function askPinForParent(then) {
  pinPadSheet({
    title: '자람교무실 들어가기', hint: '부모님 PIN 네 자리를 눌러 주세요.',
    onDone: async pin => {
      const h = await hashPin(pin);
      if (h !== S.pin.hash) throw new Error('PIN이 맞지 않아요.');
      closeSheet();
      parentUnlocked = true;
      UI.role = 'parent'; UI.studentId = '';
      saveLocalOnly(); render({ keepScroll: false });
      if (then) then();
    }
  });
}

/* ---------- 자람교무실 잠금 (부모 PIN) ---------- */
function enterParentRoom() {
  closeSheet();
  parentUnlocked = true;
  UI.role = 'parent'; UI.studentId = '';
  saveLocalOnly(); render({ keepScroll: false });
}
function setParentPinSheet(mode = 'setup', after = null, allowCancel = true) {
  pinPadSheet({
    title: mode === 'change' ? 'PIN 바꾸기' : '부모님 PIN 정하기',
    hint: '부모님만 아는 숫자 네 자리를 눌러 주세요.',
    allowCancel,
    onDone: async pin => {
      S.pin = { on: true, hash: await hashPin(pin) };
      S.stamp = Date.now();
      closeSheet();
      toast('PIN을 정했어요. 이제 아이는 PIN을 알아야 자람교무실에 들어올 수 있어요.');
      save();
      if (after) after();
    }
  });
}
function pinNeededSheet() {
  openSheet('자람교무실은 부모님만', `<p class="muted" style="font-size:13.5px">부모님 기기에서 먼저 교무실 비밀번호(PIN)를 설정해야 들어갈 수 있어요.</p>
    <p class="note" style="margin-top:10px">부모님 기기에서 자람교무실에 들어가 <b>설정 → PIN 잠금</b>에서 숫자 네 자리를 정하면, 그 다음부터는 이 기기에서도 PIN을 눌러 교무실에 들어올 수 있어요.</p>
    <div class="dialog-foot" style="margin-top:12px"><button type="button" class="primary" data-a="close">자람교실로 돌아가기</button></div>`);
}
/* 자람교실 → 자람교무실로 넘어가는 유일한 문 */
function guardParentEntry() {
  if (isParent()) { closeSheet(); return; }
  if (S.pin.on) { closeSheet(); askPinForParent(); return; }
  if (isChildDevice()) { pinNeededSheet(); return; }
  closeSheet();
  if (pinPromptSkipped || UI.pinAsked) { enterParentRoom(); return; }
  setParentPinSheet('setup', enterParentRoom, false);
  const sheet = $('#modal')?.querySelector('.pin-pad');
  if (sheet) {
    const skip = document.createElement('button');
    skip.type = 'button'; skip.className = 'sm ghost';
    skip.textContent = '나중에 정할게요';
    skip.onclick = () => { pinPromptSkipped = true; UI.pinAsked = true; enterParentRoom(); };
    sheet.appendChild(skip);
  }
}

/* ---------- 폼 ---------- */
const FORMS = {};

FORMS.createFamily = f => runForm(f, async (fd, form) => {
  const school = need(val(fd, 'school'), '가정학교 이름을 적어 주세요.');
  const names = String(fd.get('kids') || '').split(/[\n,]/).map(s => s.trim()).filter(Boolean);
  need(names.length, '아이 이름을 한 줄에 한 명씩 적어 주세요.');
  const pin = String(fd.get('pin') || '').trim();
  need(/^\d{4}$/.test(pin), '부모님 PIN은 숫자 네 자리로 정해 주세요.');
  const code = genCode();
  const st = normalize(blankState());
  st.school = school;
  st.kids = names.slice(0, 8).map(n => ({ id: UID(), u: Date.now(), name: n, grade: '', photo: '' }));
  st.pin = { on: true, hash: await hashPin(pin, code) };
  st.stamp = Date.now();
  let res;
  try { res = await rpc('mj_create', { p_code: code, p_name: school, p_data: st }); }
  catch (e) { throw new Error(`가족 코드를 만들지 못했어요 (${e.message}). 인터넷 연결을 확인해 주세요.`); }
  if (!res || !res.ok) throw new Error('가족 코드를 만들지 못했어요. 다시 시도해 주세요.');
  S = st; UI.code = code; UI.rev = Number(res.rev) || 1; UI.role = 'parent'; UI.localOnly = false; UI.device = 'parent'; UI.tab = 0;
  parentUnlocked = true;
  saveLocalOnly(); Sync.start(); UI.sync = 'ok';
  render({ keepScroll: false });
  codeSheet('가족 코드가 만들어졌어요. 부모님 PIN도 함께 정했어요.');
  Sync.pull(true, true);
  return 'keep';
});

FORMS.makeCode = f => runForm(f, async (fd) => {
  const school = need(val(fd, 'school'), '가정학교 이름을 적어 주세요.');
  const pin = String(fd.get('pin') || '').trim();
  need(/^\d{4}$/.test(pin), '부모님 PIN은 숫자 네 자리로 정해 주세요.');
  const code = genCode();
  const data = normalize({ ...S, school, pin: { on: true, hash: await hashPin(pin, code) }, stamp: Date.now() });
  let res;
  try { res = await rpc('mj_create', { p_code: code, p_name: school, p_data: data }); }
  catch (e) { throw new Error(`가족 코드를 만들지 못했어요 (${e.message}). 인터넷 연결을 확인해 주세요.`); }
  if (!res || !res.ok) throw new Error('가족 코드를 만들지 못했어요. 다시 시도해 주세요.');
  S = data; UI.code = code; UI.rev = Number(res.rev) || 1; UI.localOnly = false; UI.device = 'parent';
  parentUnlocked = true;
  saveLocalOnly(); Sync.start(); UI.sync = 'ok';
  render({ keepScroll: false });
  codeSheet('가족 코드가 만들어졌어요. 지금 기록은 그대로 이어져요.');
  Sync.pull(true, true);
  return 'keep';
});

FORMS.joinFamily = f => runForm(f, async (fd) => {
  const code = val(fd, 'code').toUpperCase().replace(/[^A-Z0-9]/g, '').replace(/^MJ/, '');
  const pretty = code.length === 8 ? `MJ-${code.slice(0, 4)}-${code.slice(4)}` : val(fd, 'code').toUpperCase();
  let g;
  try { g = await rpc('mj_get', { p_code: pretty }); }
  catch (e) { throw new Error(`가족을 찾지 못했어요 (${e.message}). 인터넷 연결을 확인해 주세요.`); }
  if (!g || !g.found) throw new Error('그 코드의 가족을 찾지 못했어요. 코드를 다시 확인해 주세요.');
  const data = normalize(g.data || {});
  if (!data.kids.length) throw new Error('아직 아이가 등록되지 않았어요. 부모님 기기에서 아이를 먼저 더해 주세요.');
  S = (S && UI.code === pretty) ? mergeState(S, data) : data;
  UI.code = pretty; UI.rev = Number(g.rev); UI.localOnly = false;
  // 가족 코드로 들어간 기기는 아이 기기 — 자람교실부터 시작하고, 교무실은 PIN으로만 들어간다
  UI.device = 'child'; UI.role = 'student'; UI.tab = 0;
  UI.studentId = data.kids[0] ? data.kids[0].id : '';
  saveLocalOnly(); Sync.start(); render({ keepScroll: false });
  Sync.pull(true, true);
  toast('가족 코드로 연결했어요. 자람교실에서 시작해요.');
  chooseStudentSheet(pick => { });
  return 'keep';
});

FORMS.localStart = f => runForm(f, async (fd) => {
  const school = need(val(fd, 'school'), '가정학교 이름을 적어 주세요.');
  const name = need(val(fd, 'name'), '아이 이름을 적어 주세요.');
  const st = normalize(blankState());
  st.school = school;
  st.kids = [{ id: UID(), u: Date.now(), name, grade: '', photo: '' }];
  st.stamp = Date.now();
  S = st; UI.localOnly = true; UI.code = ''; UI.rev = 0; UI.role = 'parent'; UI.device = 'parent'; UI.tab = 0;
  parentUnlocked = true;
  saveLocalOnly(); render({ keepScroll: false });
  toast('이 기기에만 저장해요. 나중에 설정에서 가족 코드로 이어갈 수 있어요.');
});

FORMS.course = f => runForm(f, async (fd) => {
  const editing = !!f.dataset.id;
  const old = editing ? courseOf(f.dataset.id) : null;
  const o = readCourse(fd, old);
  const file = fd.get('photo');
  const cover = (file && file.size) ? await storePhoto(await compressPhoto(file)) : (old ? old.cover : '');
  if (editing) {
    const prevEnd = old.end;
    Object.assign(old, o, { cover, u: Date.now() });
    // 목표일 기준이 아닌 방식은 끝나는 날을 계산해 두므로, 고칠 때 지우지 않고 그대로 둔다
    if (o.assign !== 'goal') old.end = prevEnd || (tasksOf(old).map(t => t.date).sort().pop() || '');
    tasksOf(old).forEach(t => { t.child = o.child; t.u = Date.now(); });
    if (old.status === '진행 중') syncRepeat(old);
    toast('교재를 고쳤어요.');
  } else {
    const through = o.finite ? planThrough(o, o.start) : addD(o.start, 55);
    const list = planTasks(o, o.start, through);
    if (o.finite && o.total > o.initial) need(list.length, '이 기간에는 배정할 수 있는 학습일이 없어요. 요일이나 기간을 넓혀 주세요.');
    if (o.finite && o.total === o.initial) o.status = '완료';
    if (o.finite && list.length && assignOf(o) !== 'goal') o.end = list[list.length - 1].date;
    S.courses.push(o); pushTasks(o, list);
    if (!o.finite) o.generated = addD(o.start, 55);
    UI.subject = ''; UI.phase = '진행 중';
    toast(list.length ? `${list.length}일치 학습을 배정했어요.` : '교재를 등록했어요.');
  }
  save();
});

FORMS.task = f => runForm(f, async (fd) => {
  const t = S.tasks.find(x => x.id === f.dataset.id); need(t, '학습을 찾지 못했어요.');
  const p = courseOf(t.course), d = val(fd, 'date'), qty = num(fd, 'qty'), slot = readSlot(fd);
  need(!tasksOf(p).some(x => x.id !== t.id && x.date === d), '같은 교재의 학습이 이미 그날 있어요. 다른 날로 골라 주세요.');
  if (d !== t.date) {
    need(!pausedOn(d), '휴일·방학으로 등록한 날이에요.');
    need(t.status !== 'done' && !t.actual, '완료했거나 일부라도 한 날은 기록을 지키려고 옮기지 않아요.');
  }
  need(qty >= (t.actual || 0), '이미 한 분량보다 적게 줄 수 없어요.');
  if (t.status === 'done') need(qty === t.qty, '완료한 날의 분량은 아이의 기록 고치기에서 바꿔 주세요.');
  Object.assign(t, { date: d, qty, label: val(fd, 'label'), ...slot, u: Date.now() });
  UI.day = d;
  toast(d !== t.date ? '이 학습만 옮겼어요.' : '이날 학습을 조정했어요.');
  save();
});

FORMS.record = f => runForm(f, async (fd) => {
  const t = S.tasks.find(x => x.id === f.dataset.id); need(t, '학습을 찾지 못했어요.');
  const wasDone = t.status === 'done';
  const p = courseOf(t.course), unit = typeUnit(p);
  const planned = Number(t.qty) || 0;
  const max = (p && p.finite) ? Math.min(10000, (Number(p.total) || 0) - doneQty(p) + (Number(t.actual) || 0)) : 10000;
  const status = val(fd, 'status');
  const n = status === 'todo' ? 0 : num(fd, 'actual');
  if (status !== 'todo') {
    if (planned > 0) need(n > 0 && n <= max, `실제로 한 분량을 1~${max}${unit} 사이로 적어 주세요.`);
    else need(n >= 0, '실제로 한 분량을 0 이상으로 적어 주세요.');
  }
  if (status === 'partial') need(planned > 0 && n < planned, '계획한 만큼 다 했으면 완료를 골라 주세요.');
  const picked = fd.get('photo');
  const photo = (picked && picked.size) ? await storePhoto(await compressPhoto(picked)) : '';
  Object.assign(t, {
    actual: n, status, minutes: Math.max(0, num(fd, 'minutes')),
    finished: status === 'done' ? TODAY() : '', photo: n ? photo || t.photo : '', started: t.started || 0, u: Date.now()
  });
  if (p) {
    p.u = Date.now();
    if (p.finite) p.status = doneQty(p) >= p.total ? '완료' : (p.status === '완료' ? '진행 중' : p.status);
  }
  const bk = syncBookFromCourse(p);
  syncPointsForTask(t, wasDone);
  syncReadingForTask(t);
  toast(bk && bk.status === '완독' ? `『${bk.title}』 완독! 성장기록에 남겼어요.` : n || status === 'done' ? '오늘의 배움을 기록했어요. 수고했어요!' : '미완료로 되돌렸어요.');
  save();
});

FORMS.request = f => runForm(f, async (fd) => {
  const t = S.tasks.find(x => x.id === f.dataset.id); need(t, '학습을 찾지 못했어요.');
  const kind = val(fd, 'kind');
  const text = need(val(fd, 'text'), '부모님께 남길 내용을 적어 주세요.');
  if (kind === '채점 요청') {
    requestGrade(t, { note: text, totalQ: num(fd, 'totalQ') || t.totalQ });
    toast('자람교무실에 채점을 요청했어요.');
    save();
    return;
  }
  S.requests.push({ id: UID(), u: Date.now(), child: t.child, title: taskName(t), kind, text, date: TODAY(), closed: false, reply: '', taskId: t.id });
  toast('자람교무실에 도움을 요청했어요.');
  save();
});

FORMS.reply = f => runForm(f, async (fd) => {
  const r = S.requests.find(x => x.id === f.dataset.id); need(r, '요청을 찾지 못했어요.');
  r.reply = need(val(fd, 'reply'), '아이에게 남길 답을 적어 주세요.');
  r.closed = true; r.u = Date.now();
  toast('자람교실에 답을 남겼어요.');
  save();
});

FORMS.event = f => runForm(f, async (fd) => {
  const id = f.dataset.id;
  const old = id ? S.events.find(x => x.id === id) : null;
  const series = old && old.series;
  const scope = series ? (val(fd, 'scope') || 'one') : 'all';
  const base = {
    u: Date.now(), child: val(fd, 'child'), kind: val(fd, 'kind'),
    title: need(val(fd, 'title'), '일정 이름을 적어 주세요.'), date: need(val(fd, 'date'), '날짜를 골라 주세요.'),
    note: val(fd, 'note'), ...readSlot(fd)
  };
  base.dom = Number(base.date.slice(8)); // 매달 반복은 '몇 일'을 기억해 두어 말일 보정한 달에도 안내가 맞게
  const picked = [...new Set(fd.getAll('days').map(Number))].filter(n => n >= 0 && n <= 6);
  const chosen = (series && scope === 'one') ? 'none' : (val(fd, 'freq') || 'none');
  const plan = (start, freq, days, until) => {
    need(until >= start, '반복 끝나는 날은 시작일과 같거나 그 뒤여야 해요.');
    need(until <= addD(start, 730), '반복 끝나는 날은 시작일부터 2년 안으로 골라 주세요.');
    const list = repeatDates(start, freq, days, until, 400);
    need(list.length, '이 요일에는 반복할 날이 없어요. 요일을 다시 골라 주세요.');
    need(list.length <= 400, '반복 일정이 너무 많아요. 반복 끝나는 날을 앞당겨 주세요.');
    return list;
  };
  const span = (start, freq, days) => repeatLabel({ freq, days, date: start });

  if (!old) {
    UI.day = base.date;
    if (chosen === 'none') {
      S.events.push({ id: UID(), ...base, freq: 'none', days: [], until: '', series: '' });
      toast('일정을 저장했어요.');
    } else {
      const days = picked.length ? picked : [wdOf(base.date)];
      const until = val(fd, 'until') || addD(base.date, 90);
      const list = plan(base.date, chosen, days, until);
      const sid = UID();
      list.forEach(date => S.events.push({ id: UID(), ...base, date, series: sid, freq: chosen, days, until }));
      toast(`${span(base.date, chosen, days)} · ${list.length}건을 만들었어요.`);
    }
  } else if (!series || scope === 'one') {
    UI.day = base.date;
    if (!series && chosen !== 'none') {
      const days = picked.length ? picked : [wdOf(base.date)];
      const until = val(fd, 'until') || addD(base.date, 90);
      const list = plan(base.date, chosen, days, until);
      const sid = UID();
      const fits = list.includes(base.date);
      Object.assign(old, base, fits
        ? { series: sid, freq: chosen, days, until }
        : { series: '', freq: 'none', days: [], until: '' });
      list.filter(d => d !== base.date).forEach(date => S.events.push({ id: UID(), ...base, date, series: sid, freq: chosen, days, until }));
      toast(`${span(base.date, chosen, days)} · ${list.length}건으로 반복을 시작했어요.`);
    } else {
      Object.assign(old, base);
      if (series) old.detached = 1;
      toast(series ? '이 일정만 고쳤어요.' : '일정을 고쳤어요.');
    }
  } else {
    const anchor = old.date;
    const sib = S.events.filter(e => e.series === old.series);
    const doomed = sib.filter(e => e.date >= anchor && !e.detached);
    const keptDates = new Set(sib.filter(e => !doomed.includes(e)).map(e => e.date));
    const drop = () => doomed.forEach(e => removeRec('events', e.id));
    UI.day = base.date;
    if (chosen === 'none') {
      drop();
      S.events.push({ id: UID(), ...base, series: '', freq: 'none', days: [], until: '' });
      toast(`${fmtMD(anchor)}부터는 반복을 멈췄어요.`);
    } else {
      const days = picked.length ? picked : [wdOf(base.date)];
      const until = val(fd, 'until') || addD(base.date, 90);
      const list = plan(base.date, chosen, days, until).filter(d => !keptDates.has(d));
      need(list.length, '바꾼 조건으로는 생기는 날이 없어요. 요일이나 끝나는 날을 확인해 주세요.');
      drop();
      list.forEach(date => S.events.push({ id: UID(), ...base, date, series: old.series, freq: chosen, days, until }));
      toast(`이후 ${list.length}건을 ${span(base.date, chosen, days)}로 바꿨어요.`);
    }
  }
  save();
});

FORMS.break = f => runForm(f, async (fd) => {
  const start = need(val(fd, 'start'), '시작일을 골라 주세요.'), end = need(val(fd, 'end'), '마지막 날을 골라 주세요.');
  need(end >= start, '마지막 날은 시작일과 같거나 그 뒤여야 해요.');
  S.breaks.push({ id: UID(), u: Date.now(), kind: val(fd, 'kind'), title: val(fd, 'name') || val(fd, 'kind'), start, end });
  UI.day = start;
  toast('휴식 기간을 저장했어요. 새 배정에서 이 기간은 빠져요.');
  save();
});

FORMS.note = f => runForm(f, async (fd) => {
  const id = f.dataset.id;
  const old = id ? S.notes.find(x => x.id === id) : null;
  const child = isParent() ? val(fd, 'child') : UI.studentId;
  const picked = fd.get('photo');
  const photo = (picked && picked.size) ? await storePhoto(await compressPhoto(picked)) : (old ? old.photo : '');
  const o = {
    id: old ? old.id : UID(), u: Date.now(), child, kind: val(fd, 'kind'),
    title: need(val(fd, 'title'), '제목을 적어 주세요.'), date: need(val(fd, 'date'), '날짜를 골라 주세요.'),
    text: val(fd, 'text'), photo, author: old ? old.author : (isParent() ? 'parent' : 'student')
  };
  if (old) Object.assign(old, o); else S.notes.push(o);
  toast('성장기록에 남겼어요.');
  save();
});

FORMS.kid = f => runForm(f, async (fd) => {
  const id = f.dataset.id, old = id ? kidOf(id) : null;
  const v = {
    name: need(val(fd, 'name'), '이름이나 별명을 적어 주세요.'), grade: val(fd, 'grade'),
    photo: (fd.get('photo') && fd.get('photo').size ? await storePhoto(await compressPhoto(fd.get('photo'))) : (old ? old.photo : '')), u: Date.now()
  };
  if (old) Object.assign(old, v);
  else S.kids.push({ id: UID(), ...v });
  toast('아이 정보를 저장했어요.');
  save();
});

FORMS.school = f => runForm(f, async (fd) => {
  const ds = fd.getAll('days').map(Number);
  need(ds.length, '학습 요일을 하나 이상 골라 주세요.');
  S.school = need(val(fd, 'school'), '가정학교 이름을 적어 주세요.');
  S.term = val(fd, 'term');
  S.stamp = Date.now();
  save();
  toast('학교 설정을 저장했어요.');
});

/* ---------- 교재 읽기/미리보기 ---------- */
function readCourse(fd, old) {
  const type = val(fd, 'type');
  const assign = ASSIGN_KEYS.includes(val(fd, 'assign')) ? val(fd, 'assign') : (val(fd, 'finite') === '1' ? 'goal' : 'repeat');
  const total = Math.max(0, num(fd, 'total')), initial = Math.max(0, num(fd, 'initial'));
  const o = {
    id: old ? old.id : UID(), u: Date.now(),
    child: val(fd, 'child'), type, assign, subject: need(val(fd, 'subject'), '과목을 적어 주세요.'),
    title: need(val(fd, 'title'), '교재 이름이나 활동 이름을 적어 주세요.'),
    status: old ? old.status : '진행 중',
    start: need(val(fd, 'start'), '시작일을 골라 주세요.'), end: val(fd, 'end'),
    initial, total, daily: Math.max(1, num(fd, 'daily') || 1), weekly: Math.max(1, num(fd, 'weekly') || 1),
    minutes: Math.max(0, num(fd, 'minutes')), memo: val(fd, 'memo'),
    days: fd.getAll('days').map(Number), link: val(fd, 'link'),
    goalId: goalOf(val(fd, 'goalId')) ? val(fd, 'goalId') : '',
    places: (fd.getAll('places').filter(v => PLACES.includes(v))),
    generated: old ? old.generated : '', ...readSlot(fd)
  };
  if (!o.places.length) o.places = ['가정'];
  need(o.days.length, '학습 요일을 하나 이상 골라 주세요.');
  o.finite = ['goal', 'weekly', 'unit'].includes(assign) || (assign === 'daily' && o.total > 0);
  if (!o.finite) { o.total = 0; o.initial = 0; o.end = ''; }
  if (assign === 'goal') {
    need(o.end >= o.start && o.end <= addD(o.start, 1100), '목표일은 시작일 이후 3년 안으로 골라 주세요.');
    need(o.total >= 1, '전체 분량을 1 이상으로 적어 주세요.');
  }
  if (assign === 'weekly' || assign === 'unit') {
    need(o.total >= 1, assign === 'unit' ? '전체 단원 수를 적어 주세요.' : '전체 분량을 적어 주세요.');
    need(o.weekly >= 1, assign === 'unit' ? '매주 몇 단원씩 할지 적어 주세요.' : '일주일 목표를 1 이상으로 적어 주세요.');
    o.end = '';
  }
  need(o.initial <= o.total, '전체 분량은 이미 마친 분량보다 적을 수 없어요.');
  if (old) need(o.initial + sum(tasksOf(old), t => t.actual) <= (o.total || Infinity), '전체 분량은 이미 마친 분량보다 적을 수 없어요.');
  if (o.link) need(/^https?:\/\//.test(o.link), '링크는 http:// 또는 https://로 시작해야 해요.');
  return o;
}
function skipNote(p, from, to) {
  let holiday = 0, away = 0;
  for (let d = from; d <= to; d = addD(d, 1)) {
    if (!Array.isArray(p.days) || !p.days.includes(wdOf(d))) continue;
    if (pausedOn(d)) holiday++;
    else if (awayOn(p.child, d)) away++;
  }
  return [holiday ? `휴일·방학 ${holiday}일 제외` : '', away ? `외부 일정 ${away}일 제외` : ''].filter(Boolean).join(' · ');
}
function coursePreviewText(o) {
  const from = o.start;
  const through = o.finite ? planThrough(o, from) : addD(from, 55);
  const list = planTasks(o, from, through);
  const unit = typeUnit(o);
  if (assignOf(o) === 'free') {
    return list.length ? `${list.length}일 동안 '자유 학습'으로 잡아 두고, 한 날 실제로 한 만큼만 기록해요.`
      : '이 기간에는 배정할 수 있는 학습일이 없어요. 요일을 넓혀 주세요.';
  }
  if (!list.length) return '이 기간에는 배정할 수 있는 학습일이 없어요. 요일이나 기간을 넓혀 주세요.';
  const qs = list.map(t => t.qty).filter(n => n > 0);
  const hi = qs.length ? Math.max(...qs) : 0, lo = qs.length ? Math.min(...qs) : 0;
  const lastD = list[list.length - 1].date;
  const skip = skipNote(o, from, lastD);
  return `${list.length}일 배정 · ${qs.length ? `하루 ${hi === lo ? hi : lo + '–' + hi}${unit}` : '분량 없이'} · 마지막 ${fmtMD(lastD)}${skip ? ' · ' + skip : ''}`;
}

function courseForm(id, copy = false, preset = {}) {
  const old = id ? courseOf(id) : null;
  const editing = !!old && !copy;
  const p = old || {
    child: !isParent() ? (UI.studentId || S.kids[0]?.id || '') : (preset.child !== undefined ? preset.child : (UI.filter || S.kids[0]?.id || '')), type: TYPES[0], subject: '', title: '', status: '진행 중',
    assign: 'goal', finite: true, start: TODAY(), end: addD(TODAY(), 27), initial: 0, total: 30, daily: 1, weekly: 5,
    days: S.days, link: '', cover: '', time: '', endTime: '', order: 0, places: ['가정'], minutes: 0, memo: '',
    goalId: preset.goalId || '', ...preset
  };
  const assign = assignOf(p);
  const unit = unitOf({ type: p.type });
  const fields = selF('아이', 'child', isParent() ? people(true) : [[UI.studentId, kidName(UI.studentId)]], p.child) +
    `<div class="cols">${fld('과목', 'subject', p.subject, 'text', 'maxlength="40" required placeholder="예: 국어, 수학"')}${selF('학습 유형', 'type', TYPES, p.type)}</div>` +
    fld('교재명 또는 활동 이름', 'title', p.title, 'text', 'maxlength="100" required') +
    selF('교육 목표 (선택)', 'goalId', goalSelectOptions(p.child, p.goalId), p.goalId || '') +
    `<p class="note" id="goalHint" style="margin-top:-4px">${p.goalId && goalOf(p.goalId) ? '이 교재는 「' + E(goalLabel(goalOf(p.goalId))) + '」 목표의 진행률에 함께 들어가요.' : '목표를 고르면 이 교재의 진행률이 그 목표 달성률에 함께 들어가요.'}</p>` +
    placesF(p.places) +
    selF('배정 방식', 'assign', ASSIGNS, assign) +
    `<p class="note" id="assignHint">${E(ASSIGN_HINT[assign] || '')}</p>` +
    `<div class="cols">${fld('시작일', 'start', copy ? TODAY() : p.start, 'date', 'required')}<label id="fEndWrap">목표일<input type="date" name="end" value="${E(copy ? addD(TODAY(), 27) : (p.end || ''))}"></label></div>` +
    `<div class="cols"><label id="fTotalWrap">전체 분량<span class="field-row"><input type="number" name="total" value="${E(p.total || '')}" min="0" max="10000" step="1"><small class="muted" id="fTotalUnit">${E(unit)}</small></span></label>
      <label id="fInitWrap">등록 전에 마친 분량<input type="number" name="initial" value="${E(copy ? 0 : (p.initial || 0))}" min="0" max="9999" step="1"></label></div>` +
    `<label id="fDailyWrap">하루 분량<span class="field-row"><input type="number" name="daily" value="${E(p.daily || 1)}" min="1" max="1000" step="1"><small class="muted" id="fDailyUnit">${E(unit)}</small></span></label>` +
    `<label id="fWeeklyWrap">일주일 목표<span class="field-row"><input type="number" name="weekly" value="${E(p.weekly || 5)}" min="1" max="1000" step="1"><small class="muted" id="fWeeklyUnit">${E(unit)}</small></span></label>` +
    weekdaysF(p.days) + slotF(p, false) +
    `<details class="adv" id="courseAdv"><summary>고급 설정 · 순서 번호 · 예상 학습 시간 · 링크 · 표지</summary>
      <div class="adv-body">
        ${fld('순서 번호 (선택)', 'order', p.order || '', 'number', 'min="1" max="999"')}
        ${fld('예상 학습 시간 (분)', 'minutes', p.minutes || '', 'number', 'min="0" max="600" step="5" placeholder="예: 25"')}
        ${fld('교재·강의 링크 (선택)', 'link', p.link, 'url', 'placeholder="https://"')}
        ${picF('교재 표지 사진 (선택)')}
        ${areaF('교재 메모 (선택)', 'memo', p.memo || '')}
      </div></details>` +
    `<div class="note" id="courseCalc" aria-live="polite">입력한 값으로 배정 결과를 보여 드려요.</div>`;
  formSheet(editing ? '교재·활동 고치기' : copy ? '교재·계획 복제' : '교재·활동 더하기', fields, editing ? '저장' : '계획 등록', 'course', {
    onMount: d => {
      const f = d.querySelector('form');
      if (editing) f.dataset.id = p.id;
      const calc = f.querySelector('#courseCalc'), hint = f.querySelector('#assignHint');
      /* 아이를 바꾸면 그 아이(또는 가족 공용) 목표만 고를 수 있게 한다 */
      const goalEl = f.elements.goalId, goalHint = f.querySelector('#goalHint');
      const syncGoals = () => {
        if (!goalEl) return;
        const cur = goalEl.value;
        const list = goalSelectOptions(f.elements.child.value, cur);
        goalEl.innerHTML = list.map(([v, t]) => `<option value="${E(v)}"${String(v) === String(cur) ? ' selected' : ''}>${E(t)}</option>`).join('');
        goalEl.value = list.some(([v]) => String(v) === String(cur)) ? cur : '';
        if (goalHint) goalHint.textContent = goalEl.value ? '이 교재는 「' + (goalOf(goalEl.value) || {}).title + '」 목표의 진행률에 함께 들어가요.' : '목표를 고르면 이 교재의 진행률이 그 목표 달성률에 함께 들어가요.';
      };
      if (f.elements.child) f.elements.child.addEventListener('change', syncGoals);
      if (goalEl) goalEl.addEventListener('change', syncGoals);
      syncGoals();
      const show = () => {
        const m = f.elements.assign.value;
        const u = unitOf({ type: f.elements.type.value });
        hint.textContent = ASSIGN_HINT[m] || '';
        const hasTotal = m === 'goal' || m === 'daily' || m === 'weekly' || m === 'unit';
        const needEnd = m === 'goal';
        f.querySelector('#fEndWrap').style.display = needEnd ? '' : 'none';
        f.elements.end.disabled = !needEnd;
        f.querySelector('#fTotalWrap').style.display = hasTotal ? '' : 'none';
        f.elements.total.disabled = !hasTotal;
        f.querySelector('#fTotalUnit').textContent = m === 'unit' ? '단원' : u;
        f.querySelector('#fInitWrap').style.display = hasTotal ? '' : 'none';
        f.elements.initial.disabled = !hasTotal;
        f.querySelector('#fDailyWrap').style.display = (m === 'daily' || m === 'repeat') ? '' : 'none';
        f.elements.daily.disabled = !(m === 'daily' || m === 'repeat');
        f.querySelector('#fDailyUnit').textContent = u;
        f.querySelector('#fWeeklyWrap').style.display = (m === 'weekly' || m === 'unit') ? '' : 'none';
        f.elements.weekly.disabled = !(m === 'weekly' || m === 'unit');
        f.querySelector('#fWeeklyUnit').textContent = m === 'unit' ? '단원' : u;
        if (editing) { calc.textContent = '기존 일정과 기록은 그대로 둬요. 남은 분량은 교재 관리 → 남은 진도 재배정에서 다시 나눌 수 있어요.'; return; }
        try { calc.textContent = coursePreviewText(readCourse(new FormData(f), null)); }
        catch (e) { calc.textContent = e.message; }
      };
      f.addEventListener('input', show); f.addEventListener('change', show); show();
    }
  });
}

function taskEditSheet(t) {
  const p = courseOf(t.course), unit = typeUnit(p);
  formSheet('이날 학습 조정', `<p class="muted" style="font-size:13px">${E(p.title)} · ${E(fmtMD(t.date))}</p>` +
    fld('옮길 날짜', 'date', t.date, 'date', 'required') + slotF(t) +
    fld(`이날 학습 분량 (${unit})`, 'qty', t.qty, 'number', 'min="1" max="10000" required') +
    fld('메모', 'label', t.label, 'text', 'maxlength="100"') +
    `<p class="note">고른 하루만 바꿔요. 다른 날과 완료 기록은 그대로예요.</p>`, '저장', 'task', {
    onMount: d => { const f = d.querySelector('form'); f.dataset.id = t.id; wireSlot(d); }
  });
}
function recordSheet(t) {
  const p = courseOf(t.course), unit = typeUnit(p), planned = Number(t.qty) || 0;
  const bk = p && p.bookId ? bookOf(p.bookId) : null;
  const more = [p ? p.subject : (t.personal ? '개인 학습' : ''), p ? placesOf(p).join('·') : '', timeRange(t), taskMinLabel(t), t.label && t.label !== descOf(t) ? t.label : '', (p && p.finite && Number(p.total) > 0) ? `교재 진도 ${Math.min(doneQty(p), Number(p.total))} / ${p.total}${typeUnit(p)}` : ''].filter(Boolean).join(' · ');
  formSheet(t.status === 'done' ? '학습 기록 고치기' : '상세 학습 기록',
    `<p class="muted" style="font-size:13px">${E(taskTitle(t))} · 계획 ${E(descOf(t))}</p>` +
    (more ? `<p class="muted" style="font-size:12.5px">${E(more)}</p>` : '') +
    selF('학습 상태', 'status', [['done', '완료'], ['partial', '일부 완료'], ['todo', '미완료로 되돌리기']], t.status === 'todo' ? 'done' : t.status) +
    fld(`실제로 한 분량 (${unit})`, 'actual', t.actual || planned, 'number', 'min="0" max="10000" step="1"') +
    fld('학습 시간 (분, 선택)', 'minutes', t.minutes || '', 'number', 'min="0" max="600" step="5"') +
    picF('인증 사진 (선택)') +
    `${t.photo ? `<div class="record-photo">${photoTag(t.photo, 'shot', '학습 인증 사진')}</div>` : ''}` +
    `<div class="pills"><button type="button" class="sm soft" data-a="request" data-id="${E(t.id)}">질문 · 도움 요청</button>${t.gradeStatus === 'done' ? `<button type="button" class="sm" data-a="gradeResult" data-id="${E(t.id)}">채점 결과 보기</button>` : (t.status === 'done' ? (isParent() ? `<button type="button" class="sm primary" data-a="gradeForm" data-id="${E(t.id)}">${t.gradeStatus === 'requested' ? '채점하기' : '채점'}</button>` : (t.gradeStatus === 'requested' ? `<span class="chip line">채점 요청됨</span>` : `<button type="button" class="sm primary" data-a="gradeAsk" data-id="${E(t.id)}">채점 요청</button>`)) : '')}${p ? `<button type="button" class="sm ghost" data-a="projectOpen" data-id="${E(p.id)}">성장 여정</button>` : ''}${bk ? `<button type="button" class="sm soft" data-a="bookDetail" data-id="${E(bk.id)}">자람책장 책 보기</button>` : ''}${p && p.link ? `<a class="chip line" href="${E(p.link)}" target="_blank" rel="noopener">교재 열기 ↗</a>` : ''}</div>` +
    (t.started ? `<small class="muted">시작 ${new Date(t.started).toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' })}</small>` : '') +
    `<p class="note">체크 한 번으로도 완료할 수 있어요. 일부만 했거나 인증 사진·학습 시간을 남기고 싶을 때만 여기에서 적어 주세요.</p>`,
    '기록 저장', 'record', {
      onMount: d => {
        const f = d.querySelector('form'); f.dataset.id = t.id;
        const show = () => { f.elements.actual.disabled = f.elements.status.value === 'todo'; };
        f.addEventListener('change', show); show();
      }
    });
}
function requestSheet(t) {
  formSheet('부모님께 도움 요청', `<p class="muted" style="font-size:13px">${E(taskTitle(t))}</p>` +
    selF('무엇을 도와드릴까요?', 'kind', ['질문', '채점 요청', '어려웠어요'], '질문') +
    areaF('질문이나 확인받고 싶은 부분', 'text'), '요청 남기기', 'request', {
    onMount: d => { d.querySelector('form').dataset.id = t.id; }
  });
}
function personalSheet(childId) {
  const k = kidOf(childId) || selectedKid();
  formSheet('개인 학습 추가',
    `<p class="muted" style="font-size:13px">${E(k ? k.name : '')} · 오늘의 학습에 내가 정한 학습을 더해요.</p>` +
    fld('무엇을 공부할까요?', 'title', '', 'text', 'maxlength="60" required placeholder="예: 일기 쓰기, 수학 문제 5개"') +
    `<div class="cols">${fld('예상 시간 (분, 선택)', 'minutes', '', 'number', 'min="0" max="300" step="5"')}${fld('한 날 분량 (선택)', 'qty', '', 'number', 'min="0" max="999" step="1"')}</div>` +
    `<p class="note">추가한 학습은 오늘의 학습에 바로 보이고, 체크하면 오늘 한 것으로 남아요. 부모님 기기에도 함께 보여요.</p>`,
    '추가하기', 'personal', { onMount: d => { d.querySelector('form').dataset.id = childId || (k ? k.id : ''); } });
}
FORMS.personal = f => runForm(f, async (fd) => {
  const child = f.dataset.id || UI.studentId || (S.kids[0] || {}).id;
  need(child, '아이를 먼저 등록해 주세요.');
  const title = need(val(fd, 'title'), '무엇을 공부할지 적어 주세요.');
  const list = todayTasks().filter(t => t.child === child);
  const maxSeq = list.reduce((n, t) => Math.max(n, Number(t.seq) || 0), 0);
  S.tasks.push({
    id: UID(), u: Date.now(), course: '', child, date: TODAY(), qty: Math.max(0, num(fd, 'qty')), actual: 0,
    status: 'todo', time: '', endTime: '', order: 0, seq: maxSeq + 1, label: title, personal: 1,
    minutes: Math.max(0, num(fd, 'minutes')), photo: '', started: 0, finished: ''
  });
  toast('오늘의 학습에 더했어요.');
  save();
});
function replySheet(r) {
  formSheet('아이에게 답하기', `<p class="muted" style="font-size:13px">${E(kidName(r.child))} · ${E(r.title)} · ${E(r.kind)}</p>
    <p style="margin:6px 0 2px">${E(r.text)}</p>` + areaF('답', 'reply'), '답 보내기', 'reply', {
    onMount: d => { d.querySelector('form').dataset.id = r.id; }
  });
}
function eventSheet(id) {
  const old = (id && S.events.find(x => x.id === id)) || null;
  const v = old || {
    child: '', kind: '가족 수업', title: '', date: UI.tab === 2 ? UI.day : TODAY(),
    time: '', endTime: '', order: 0, note: '', freq: 'none', days: [], until: '', series: ''
  };
  const series = !!(old && old.series);
  const freq = series ? (old.freq || 'none') : 'none';
  const days = Array.isArray(old && old.days) && old.days.length ? old.days : [wdOf(v.date)];
  const until = (old && old.until) || addD(v.date, 90);
  const repeatBox = `<div id="repeatBox">
      <div class="cols">${selF('반복', 'freq', FREQS, freq)}${fld('반복 끝나는 날', 'until', until, 'date')}</div>
      <div id="repeatDays">${weekdaysF(days, '반복 요일')}</div>
      <small class="muted" id="repeatHint"></small>
      <p class="note" id="repeatCalc" aria-live="polite"></p>
    </div>`;
  const scopeBox = series ? `<fieldset id="scopeBox"><legend>어디까지 바꿀까요?</legend><div class="checks">
      <label><input type="radio" name="scope" value="one" checked> 이 일정만</label>
      <label><input type="radio" name="scope" value="all"> 이후 반복 일정 모두</label></div>
      <small class="muted">이후 모두를 고르면 반복 요일·주기와 시각도 함께 바꿀 수 있어요.</small></fieldset>` : '';
  formSheet(id ? '일정 고치기' : '가족·외부 일정 더하기',
    selF('대상', 'child', people(true), v.child) + selF('종류', 'kind', ['가족 수업', '학원', '운동', '여행', '체험학습', '기타'], v.kind) +
    fld('일정 이름', 'title', v.title, 'text', 'maxlength="100" required') + fld('날짜', 'date', v.date, 'date', 'required') +
    slotF(v) + repeatBox + scopeBox + areaF('메모', 'note', v.note) +
    (id ? `<div class="dialog-foot" style="justify-content:flex-start"><button type="button" class="danger sm" data-a="deleteEvent" data-id="${E(id)}">이 일정 삭제</button></div>` : ''),
    '저장', 'event', {
      onMount: d => {
        const f = d.querySelector('form'); if (id) f.dataset.id = id;
        const box = f.querySelector('#repeatBox'), rd = f.querySelector('#repeatDays');
        const untilEl = f.elements.until, hint = f.querySelector('#repeatHint'), calc = f.querySelector('#repeatCalc');
        const oneOnly = () => {
          if (!series) return false;
          const sc = f.querySelector('[name=scope]:checked');
          return !sc || sc.value === 'one';
        };
        const paint = () => {
          const one = oneOnly();
          box.style.display = one ? 'none' : '';
          if (one) return;
          const fr = f.elements.freq.value;
          rd.style.display = (fr === 'weekly' || fr === 'biweekly') ? '' : 'none';
          untilEl.closest('label').style.display = fr === 'none' ? 'none' : '';
          hint.textContent = fr === 'none' ? '반복하지 않는 한 번짜리 일정이에요.'
            : fr === 'monthly' ? '매달 같은 날짜에 생겨요. 그 달에 없는 날이면 말일로 맞춰요.'
            : '고른 요일마다 반복해요. 격주는 이번 주를 기준으로 한 주씩 걸러 생겨요.';
          if (fr === 'none') { calc.style.display = 'none'; return; }
          calc.style.display = '';
          const start = f.elements.date.value;
          const u = untilEl.value || (start ? addD(start, 90) : '');
          const ds = [...f.querySelectorAll('[name=days]:checked')].map(x => Number(x.value));
          if (!start || !u) { calc.textContent = '날짜를 고르면 몇 번 반복되는지 알려 드려요.'; return; }
          if (u < start) { calc.textContent = '반복 끝나는 날은 시작일과 같거나 그 뒤여야 해요.'; return; }
          const list = repeatDates(start, fr, ds, u, 400);
          calc.textContent = !list.length ? '이 요일에는 반복할 날이 없어요. 요일을 다시 골라 주세요.'
            : list.length > 400 ? '반복 일정이 너무 많아요. 끝나는 날을 앞당겨 주세요.'
            : `${fmtMD(list[0])}부터 ${fmtMD(list[list.length - 1])}까지 ${list.length}번 생겨요.`;
        };
        f.addEventListener('change', paint); f.addEventListener('input', paint); paint();
      }
    });
}
function deleteEventSheet(e) {
  if (!e) return;
  const later = e.series ? S.events.filter(x => x.series === e.series && x.date >= e.date).length : 0;
  openSheet('일정을 지울까요?', `<p style="margin-bottom:4px"><b>${E(e.title)}</b></p>
    <p class="muted" style="font-size:13px;margin-bottom:12px">${E(fmtKR(e.date))}${timeRange(e) ? ' · ' + E(timeRange(e)) : ''}${e.series ? ' · ' + E(repeatLabel(e) + ' 반복') : ''}</p>
    ${e.series ? `<fieldset><legend>어디까지 지울까요?</legend><div class="pills" style="margin:2px 0 0">
      <button type="button" class="danger sm" data-a="deleteEventOne" data-id="${E(e.id)}">이 일정만</button>
      <button type="button" class="danger sm" data-a="deleteEventAfter" data-id="${E(e.id)}">이후 반복 ${later}건 모두</button></div>
      <small class="muted">이후 모두를 고르면 이 날짜부터 뒤에 생긴 반복 일정이 함께 지워져요.</small></fieldset>` : ''}
    <div class="dialog-foot" style="margin-top:12px"><button type="button" data-a="close">취소</button>
      ${e.series ? '' : `<button type="button" class="danger" data-a="deleteEventOne" data-id="${E(e.id)}">지우기</button>`}</div>`);
}
function breakSheet() {
  formSheet('휴일 · 방학 · 여행 등록',
    selF('종류', 'kind', ['휴일', '방학', '여행'], '휴일') + fld('이름 (선택)', 'name', '', 'text', 'maxlength="60" placeholder="예: 겨울방학"') +
    `<div class="cols">${fld('시작일', 'start', UI.tab === 2 ? UI.day : TODAY(), 'date', 'required')}${fld('마지막 날', 'end', UI.tab === 2 ? UI.day : TODAY(), 'date', 'required')}</div>
     <p class="note" id="breakCalc"></p>`, '저장', 'break', {
    onMount: d => {
      const f = d.querySelector('form'), calc = d.querySelector('#breakCalc');
      const upd = () => {
        const a = f.elements.start.value, b = f.elements.end.value;
        if (!a || !b) { calc.textContent = '기간을 고르면 알려 드려요.'; return; }
        const n = S.tasks.filter(t => t.date >= a && t.date <= b && live(t) && t.status !== 'done').length;
        calc.textContent = `이 기간은 새 자동 배정에서 빠져요. ${n ? `이미 잡힌 학습 ${n}건은 그대로 있고, 시간표에서 옮기거나 재배정할 수 있어요.` : '지금 옮겨야 할 학습은 없어요.'}`;
      };
      f.addEventListener('input', upd); upd();
    }
  });
}
function noteSheet(id) {
  const n = (id && S.notes.find(x => x.id === id)) || { child: isParent() ? (UI.filter || S.kids[0]?.id || '') : UI.studentId, kind: PORTFOLIOS[0], title: '', date: TODAY(), text: '', photo: '' };
  formSheet(id ? '성장기록 고치기' : '성장기록 남기기',
    (isParent() ? selF('아이', 'child', people(), n.child) : '') +
    selF('종류', 'kind', isParent() ? PORTFOLIOS : PORTFOLIOS.filter(x => x !== '관찰·피드백'), n.kind) +
    fld('제목', 'title', n.title, 'text', 'maxlength="100" required') + fld('날짜', 'date', n.date, 'date', 'required') +
    areaF('기록', 'text', n.text) + picF('사진 (선택)') +
    (id ? `<div class="dialog-foot" style="justify-content:flex-start"><button type="button" class="danger sm" data-a="deleteNote" data-id="${E(id)}">이 기록 삭제</button></div>` : ''),
    '저장', 'note', { onMount: d => { const f = d.querySelector('form'); if (id) f.dataset.id = id; } });
}
/* ---------- 6순위: 오늘의 마음 · 격려 메시지 · 인쇄 ---------- */
function moodSheet(childId) {
  const child = childId || (!isParent() ? UI.studentId : (UI.homeChild || (S.kids[0] && S.kids[0].id) || ''));
  if (!isParent() && child !== UI.studentId) { toast('내 마음만 남길 수 있어요.'); return; }
  const k = kidOf(child);
  const m = moodOf(child);
  const opts = MOODS.map(([key, label, icon]) => `<label class="mood-opt">
      <input type="radio" name="mood" value="${key}"${m && m.mood === key ? ' checked' : ''}>
      ${illusImg(icon, 'illus-md', label)}<span>${E(label)}</span></label>`).join('');
  openSheet(`${k ? k.name : ''}의 오늘 마음`, `<form data-form="mood" novalidate>
      ${isParent() && S.kids.length > 1
        ? selF('아이', 'child', people(), child)
        : `<input type="hidden" name="child" value="${E(child)}">`}
      <fieldset class="mood-field"><legend>오늘 기분은 어땠나요?</legend><div class="mood-pick">${opts}</div></fieldset>
      <label>한 줄 메모 (선택)<input type="text" name="note" maxlength="60" value="${E(m ? m.note : '')}" placeholder="예: 수학 문제를 끝까지 풀었어요"></label>
      <p class="form-err" role="alert"></p>
      <div class="dialog-foot">
        <button type="button" data-a="close">취소</button>
        ${m ? `<button type="button" class="danger sm" data-a="moodDelete" data-id="${E(child)}">오늘 마음 지우기</button>` : ''}
        <button type="submit" class="primary">저장</button>
      </div></form>`, { wide: true, noFocus: true });
}
FORMS.mood = f => runForm(f, async (fd) => {
  const child = val(fd, 'child');
  const moodKey = String(fd.get('mood') || '');
  need(moodKey, '오늘의 마음을 골라 주세요.');
  setMood(child, moodKey, val(fd, 'note'));
  save({ keepScroll: true });
  toast('오늘의 마음을 남겼어요. 들여다봐 줘서 고마워요.');
});
function cheerFormSheet(id = '') {
  const cur = id ? cheerList().find(c => c.id === id) : null;
  const child = cur ? cur.child : (UI.rpChild || (S.kids[0] && S.kids[0].id) || '');
  formSheet(cur ? '격려 메시지 고치기' : '격려 메시지 보내기',
    selF('아이', 'child', people(true), child) +
    `<label>격려 한마디<textarea name="text" maxlength="300" rows="4" placeholder="예: 오늘 끝까지 해낸 너를 응원해. 엄마가 다 봤어.">${E(cur ? cur.text : '')}</textarea></label>` +
    fld('날짜', 'date', cur ? cur.date : TODAY(), 'date') +
    `<p class="note">격려 메시지는 부모님만 쓰고 고칠 수 있어요. 아이의 오늘 화면에 가장 최근 한마디가 따뜻하게 보여요.</p>`,
    cur ? '고치기' : '보내기', 'cheer', { wide: true, onMount: d => { if (cur) d.querySelector('form').dataset.id = cur.id; } });
}
FORMS.cheer = f => runForm(f, async (fd) => {
  const id = f.dataset.id || '';
  saveCheer({ id, child: val(fd, 'child'), text: val(fd, 'text'), date: val(fd, 'date') || TODAY() });
  save({ keepScroll: true });
  toast(id ? '격려 메시지를 고쳤어요.' : '격려 메시지를 보냈어요. 아이의 오늘 화면에 보여요.');
});
function cheerManageSheet() {
  parentOnly(() => {
    const list = cheerFor('');
    openSheet('격려 메시지', `<p class="muted" style="font-size:13px">아이의 오늘 화면에 가장 최근 격려가 따뜻하게 보여요. 부모님만 쓰고 고치고 지울 수 있어요.</p>
      <div class="pills" style="margin-top:10px">${btn('+ 격려 메시지 쓰기', 'cheerForm', '', 'primary sm')}</div>
      <div class="card" style="box-shadow:none;margin-top:12px">${list.length ? list.slice(0, 40).map(c => `<div class="row"><div style="flex:1;min-width:0">
        ${chip(kidName(c.child), 'line')}<small class="muted">${E(fmtMD(c.date))}${c.readAt ? ' · 읽음' : ' · 새 메시지'}${c.thanksAt ? ' · 고마워요' : ''}</small>
        <p class="cheer-small">${E(c.text)}</p></div>
        <div class="actions">${btn('수정', 'cheerForm', c.id, 'sm soft')}${btn('삭제', 'cheerDelete', c.id, 'sm ghost')}</div></div>`).join('') : emptyBox('아직 보낸 격려가 없어요.')}</div>`, { wide: true });
  }, '격려 메시지는 부모님(자람교무실)만 볼 수 있어요.');
}
function cheerListSheet() {
  const id = isParent() ? (UI.rpChild || '') : UI.studentId;
  const list = cheerFor(id);
  let changed = false;
  list.forEach(c => { if (!c.readAt) { markCheerRead(c); changed = true; } });
  if (changed) save({ keepScroll: true });
  openSheet('격려 메시지', `<p class="muted" style="font-size:13px">부모님이 남긴 격려를 모았어요.</p>
    <div class="card" style="box-shadow:none;margin-top:12px">${list.length ? list.map(c => `<div class="row"><div style="flex:1;min-width:0">
      ${chip(kidName(c.child), 'line')}<small class="muted">${E(fmtMD(c.date))}${c.thanksAt ? ' · 고마워요' : ''}</small>
      <p class="cheer-small">${E(c.text)}</p></div>
      ${!isParent() && !c.thanksAt ? `<div class="actions">${btn('고마워요 ♥', 'cheerThanks', c.id, 'sm butter')}</div>` : ''}</div>`).join('') : emptyBox('아직 격려 메시지가 없어요.')}</div>`, { wide: true });
}
function printSheet() {
  const range = reportRange(UI.rpKind || 'month', UI.rpAnchor || TODAY());
  formSheet('인쇄 · PDF',
    `<p class="muted" style="font-size:13px">${E(range.short)} 리포트 · ${E(range.label)} (${E(fmtMD(range.from))}~${E(fmtMD(range.to))}) 기록을 A4로 깔끔하게 인쇄해요.</p>` +
    `<div class="cols">${selF('기간', 'kind', REPORT_KINDS, UI.rpKind || 'month')}${isParent()
      ? selF('자녀', 'child', [['', '가족 전체']].concat(S.kids.map(k => [k.id, k.name])), UI.rpChild || '')
      : `<input type="hidden" name="child" value="${E(UI.studentId || '')}">`}</div>` +
    `<fieldset><legend>함께 넣을 내용</legend><div class="checks"><label><input type="checkbox" name="photos" ${UI.printPhotos !== false ? 'checked' : ''}>사진 포트폴리오</label></div></fieldset>` +
    `<p class="note">인쇄 화면에서 ‘PDF로 저장’을 고르면 파일로도 남길 수 있어요.</p>`,
    '인쇄 미리보기', 'print', { wide: true, noFocus: true });
}
FORMS.print = f => runForm(f, async (fd) => {
  const kind = String(fd.get('kind') || '');
  UI.rpKind = REPORT_KINDS.some(k => k[0] === kind) ? kind : (UI.rpKind || 'month');
  UI.rpAnchor = TODAY();
  if (isParent()) UI.rpChild = String(fd.get('child') || '');
  UI.printPhotos = !!fd.get('photos');
  saveLocalOnly();
  render({ keepScroll: true });
  setTimeout(() => doPrint(), 260);
});

function kidSheet(id) {
  const k = (id && kidOf(id)) || { name: '', grade: '', photo: '' };
  formSheet(id ? '아이 정보 고치기' : '아이 더하기',
    fld('이름이나 별명', 'name', k.name, 'text', 'maxlength="24" required') +
    fld('학년 또는 소개 (선택)', 'grade', k.grade, 'text', 'maxlength="24"') + picF('프로필 사진 (선택)'),
    '저장', 'kid', { onMount: d => { const f = d.querySelector('form'); if (id) f.dataset.id = id; } });
}
function schoolSheet() {
  formSheet('우리 집 학교 설정',
    fld('가정학교 이름', 'school', S.school, 'text', 'maxlength="40" required') +
    fld('학기 이름 (선택)', 'term', S.term, 'text', 'maxlength="40" placeholder="예: 2026 2학기"') +
    weekdaysF(S.days) + `<p class="note">기본 학습 요일이에요. 교재마다 따로 정할 수도 있어요.</p>`,
    '저장', 'school');
}

/* ---------- 재배정 ---------- */
const replanUnstarted = t => t.status === 'todo' && !t.actual;
function replanKeep(p) { return new Set(tasksOf(p).filter(t => !replanUnstarted(t)).map(t => t.date)); }
function replanPace(p) {
  const qs = tasksOf(p).filter(t => t.status !== 'done').map(t => t.qty).filter(n => n > 0).sort((a, b) => a - b);
  return Math.max(1, p.finite ? (qs[Math.floor(qs.length / 2)] || p.daily || 1) : (p.daily || 1));
}
/* 배정 방식마다 남은 분량을 다시 나누는 계산 — 목표일을 지키거나, 하루 분량·주간 목표 그대로, 또는 끝나는 날을 직접 */
function replanList(p, mode, from, end, pace) {
  const keep = replanKeep(p), rest = p.finite ? remainQty(p) : 0;
  const sumQ = xs => sum(xs, x => x.qty);
  const lastOf = l => (l.length ? l[l.length - 1].date : '');
  const am = assignOf(p);
  if (!p.finite) return { list: planTasks(p, from, addD(from, 55), keep), goal: addD(from, 55) };
  if (am === 'goal') {
    if (mode === 'fit') {
      if (!p.end || p.end < from) throw new Error('목표일이 이미 지나 이 방식으로는 배정할 수 없어요.');
      const list = planDates(p, from, p.end, 'fit', 1, keep);
      if (sumQ(list) !== rest) throw new Error('목표일까지 배정할 학습일이 모자라요.');
      return { list, goal: p.end };
    }
    if (mode === 'pace') {
      const list = planDates(p, from, p.end, 'pace', pace, keep);
      if (sumQ(list) !== rest) throw new Error('지금 하루 분량으로는 날짜가 모자라요.');
      return { list, goal: lastOf(list) > p.end ? lastOf(list) : p.end };
    }
    if (!end || end < from || end > addD(from, 1100)) throw new Error('새 목표일을 골라 주세요.');
    const list = planDates(p, from, end, 'pace', pace, keep).filter(x => x.date <= end);
    if (sumQ(list) !== rest) throw new Error('이 하루 분량으로는 목표일까지 끝낼 수 없어요.');
    return { list, goal: end };
  }
  if (am === 'daily') {
    const e = end && end >= from ? end : addD(from, 1100);
    const list = planDates(p, from, e, 'pace', pace, keep).filter(x => x.date <= e);
    if (sumQ(list) !== rest) throw new Error('이 하루 분량으로는 남은 분량을 다 나누지 못해요.');
    return { list, goal: lastOf(list) || p.end };
  }
  const list = planTasks(p, from, addD(from, 1100), keep);
  if (!list.length || sumQ(list) !== rest) throw new Error('지금 방식으로는 남은 분량을 다 나누지 못해요. 주간 목표나 요일을 확인해 주세요.');
  return { list, goal: lastOf(list) };
}
function replanSheet(p) {
  const am = assignOf(p), unit = typeUnit(p);
  const pace = replanPace(p);
  const rest = p.finite ? remainQty(p) : 0;
  const late = tasksOf(p).filter(t => t.status !== 'done' && t.date < TODAY()).length;
  const opts = am === 'goal' ? [['fit', '목표일 유지'], ['pace', '하루 분량 유지'], ['manual', '직접 정하기']]
    : am === 'daily' ? [['pace', '하루 분량대로'], ['manual', '끝나는 날 정하기']]
      : [['auto', am === 'weekly' ? '주간 목표대로' : am === 'unit' ? '단원별로 다시' : '지금 방식대로']];
  const describe = r => {
    if (r.error) return r.error;
    if (!r.list || !r.list.length) return '배정할 날이 없어요.';
    const qs = r.list.map(x => x.qty).filter(n => n > 0), lo = qs.length ? Math.min(...qs) : 0, hi = qs.length ? Math.max(...qs) : 0;
    return `${r.list.length}일 · ${qs.length ? `하루 ${lo === hi ? hi : lo + '~' + hi}${unit}` : '분량 없이'} · 마지막 ${fmtMD(r.list[r.list.length - 1].date)}`;
  };
  openSheet('남은 진도 재배정', `<p class="muted" style="font-size:13px">${E(p.title)} · ${E(assignLabel(p))} · ${p.finite ? `남은 분량 ${rest}${unit}` : '기간 없이 이어 가는 학습'}${late ? ` · 지나간 미완료 ${late}건` : ''}</p>
    <form data-form="replan" novalidate style="margin-top:10px">
      ${fld('다시 시작하는 날', 'from', TODAY(), 'date', 'required')}
      <div class="compare" style="display:grid;gap:8px">${opts.map(([v, t], i) => `<label style="border:1px solid var(--line);border-radius:12px;padding:10px"><span><input type="radio" name="mode" value="${v}" ${i === 0 ? 'checked' : ''}> ${E(t)}</span><small class="muted" id="pv-${v}"></small></label>`).join('')}</div>
      <div class="cols" id="manualFields">${fld('목표일 또는 끝나는 날', 'end', p.end || addD(TODAY(), 20), 'date')}${fld('하루 분량', 'pace', pace, 'number', 'min="1" max="10000"')}</div>
      <p class="note" id="replanCalc" aria-live="polite"></p>
      <p class="form-err" role="alert"></p>
      <div class="dialog-foot"><button type="button" data-a="close">취소</button><button type="submit" class="primary">이 계획으로 적용</button></div>
    </form>`, {
    onMount: d => {
      const f = d.querySelector('form');
      f.dataset.id = p.id;
      const calc = d.querySelector('#replanCalc');
      const refresh = () => {
        const fd = new FormData(f);
        const mode = val(fd, 'mode') || opts[0][0];
        const manual = d.querySelector('#manualFields');
        if (manual) manual.style.display = (mode === 'manual' || (mode === 'pace' && am === 'daily')) ? '' : 'none';
        let bad = '';
        opts.forEach(([v]) => {
          let r;
          try { r = replanList(p, v, val(fd, 'from'), val(fd, 'end'), num(fd, 'pace') || pace); }
          catch (e) { r = { error: e.message }; }
          const el = d.querySelector('#pv-' + v); if (el) el.textContent = describe(r);
        });
        try {
          const pick = replanList(p, mode, val(fd, 'from'), val(fd, 'end'), num(fd, 'pace') || pace);
          calc.textContent = `${describe(pick)}. 완료한 기록은 남기고 휴일·외부 일정은 건너뛰어요.`;
          f.querySelector('[type=submit]').disabled = !pick.list.length;
        } catch (e) { bad = e.message; calc.textContent = bad; f.querySelector('[type=submit]').disabled = true; }
      };
      f.addEventListener('input', refresh); f.addEventListener('change', refresh); refresh();
    }
  });
}
FORMS.replan = f => runForm(f, async (fd) => {
  const p = courseOf(f.dataset.id); need(p, '교재를 찾지 못했어요.');
  const from = val(fd, 'from');
  need(from >= TODAY(), '오늘 이후의 날을 골라 주세요.');
  const mode = val(fd, 'mode') || 'auto';
  const pick = replanList(p, mode, from, val(fd, 'end'), num(fd, 'pace') || replanPace(p));
  const meta = new Map(tasksOf(p).filter(replanUnstarted).map(t => [t.date, t]));
  S.tasks = S.tasks.filter(t => t.course !== p.id || !replanUnstarted(t));
  tasksOf(p).filter(t => t.status === 'partial').forEach(t => { t.qty = t.actual; t.u = Date.now(); });
  pushTasks(p, pick.list.map(x => { const o = meta.get(x.date); return o ? { ...x, time: o.time, endTime: o.endTime, order: o.order, label: o.label } : x; }));
  if (p.finite) p.end = pick.goal; else p.generated = pick.goal;
  p.u = Date.now();
  toast('완료한 기록은 남기고 남은 분량을 다시 나눴어요.');
  save();
});

/* ---------- 1단계 리뉴얼: 학습계획 빠른 등록 (오늘만·요일별 반복·완주형) ---------- */
const QUICK_METHODS = [['once', '오늘만 학습'], ['repeat', '요일별 반복 학습'], ['finish', '교재 및 강의 완주형 학습']];
const QUICK_UNITS = ['쪽', '강', '단원', '분', '회', '단계'];
const QUICK_UNIT_TYPE = { '쪽': '페이지형', '강': '강의형', '단원': '단원형', '분': '시간형', '회': '횟수형', '단계': '프로젝트형' };
function countStudyDays(child, start, end, days) {
  if (!start || !end || end < start) return 0;
  const want = (Array.isArray(days) ? days : []).map(Number);
  let n = 0;
  for (let d = start; d <= end && n < 1100; d = addD(d, 1)) {
    if (!want.includes(wdOf(d)) || pausedOn(d) || awayOn(child, d)) continue;
    n++;
  }
  return n;
}
function quickPlanCalc(o) {
  const unit = o.unit || '쪽';
  const days = Array.isArray(o.days) ? o.days : [];
  if (o.method === 'once') return `${fmtShort(o.start)} 하루만 · ${o.qty}${unit}${o.qty ? '' : ' (분량 없이)'}`;
  if (o.method === 'repeat') {
    if (!days.length) return '학습 요일을 하나 이상 골라 주세요.';
    const wd = days.slice().sort((a, b) => wdOrder(a) - wdOrder(b)).map(x => WD[x]).join('·');
    return `${wd} 반복 · 하루 ${o.qty}${unit} · ${fmtMD(o.start)}부터 약 8주치 일정을 만들어 두고 이어서 늘려요`;
  }
  if (!days.length) return '학습 요일을 하나 이상 골라 주세요.';
  if (!(o.total > 0)) return '전체 분량을 적어 주시면 일정을 계산해 드려요.';
  if (o.basis === 'goal') {
    if (!o.end || o.end < o.start) return '목표 완료일은 시작일과 같거나 뒤로 골라 주세요.';
    const n = countStudyDays(o.child, o.start, o.end, days);
    if (!n) return '기간 안에 학습할 수 있는 날이 없어요. 요일이나 목표일을 넓혀 주세요.';
    return `목표일 ${fmtShort(o.end)}까지 학습일 ${n}일 · 하루 약 ${Math.ceil(o.total / n)}${unit}(자동 계산)`;
  }
  if (!(o.daily > 0)) return '하루 학습량을 적어 주시면 일정을 계산해 드려요.';
  let left = o.total, n = 0, last = o.start;
  for (let d = o.start; left > 0 && n < 1100; d = addD(d, 1)) {
    if (!days.includes(wdOf(d)) || pausedOn(d) || awayOn(o.child, d)) continue;
    left -= Math.min(left, o.daily); last = d; n++;
  }
  if (left > 0) return '하루 학습량으로는 3년 안에 끝나지 않아요. 하루 학습량을 늘려 주세요.';
  return `총 ${o.total}${unit} · 하루 ${o.daily}${unit} → ${n}일 · 마지막 ${fmtShort(last)}`;
}
function quickCourseRecord(o) {
  const rec = {
    id: UID(), u: Date.now(), child: o.child || '', type: o.type || '페이지형', subject: o.subject,
    title: o.title, status: '진행 중', assign: o.assign, start: o.start, end: o.end || '',
    initial: 0, total: Math.max(0, Number(o.total) || 0), daily: Math.max(1, Number(o.daily) || 1),
    weekly: Math.max(1, Number(o.weekly) || 1), minutes: Math.max(0, Number(o.minutes) || 0),
    memo: '', days: Array.isArray(o.days) ? o.days.map(Number) : [], link: '', goalId: '',
    places: ['가정'], time: o.time || '', endTime: o.endTime || '', order: 0, generated: '', cover: ''
  };
  rec.finite = ['goal', 'weekly', 'unit'].includes(rec.assign) || (rec.assign === 'daily' && rec.total > 0);
  if (!rec.finite) { rec.total = 0; rec.end = ''; }
  return rec;
}
function registerQuickCourse(rec) {
  const through = rec.finite ? planThrough(rec, rec.start) : addD(rec.start, 55);
  const list = planTasks(rec, rec.start, through);
  if (rec.finite && rec.total > 0 && !list.length) throw new Error('이 기간에는 배정할 수 있는 학습일이 없어요. 요일이나 기간을 넓혀 주세요.');
  S.courses.push(rec); pushTasks(rec, list);
  if (rec.finite && list.length && assignOf(rec) !== 'goal') rec.end = list[list.length - 1].date;
  if (!rec.finite) rec.generated = addD(rec.start, 55);
  rec.u = Date.now();
  return { course: rec, list };
}
function registerQuickOnce(o) {
  const t = {
    id: UID(), u: Date.now(), course: '', child: o.child || '', date: o.date || TODAY(),
    qty: Math.max(0, Number(o.qty) || 0), actual: 0, status: 'todo', time: o.time || '', endTime: o.endTime || '',
    order: 0, seq: null, minutes: Math.max(0, Number(o.minutes) || 0), personal: 1,
    label: o.title, title: o.title, subject: o.subject, unit: o.unit || '회',
    photo: '', started: 0, finished: ''
  };
  S.tasks.push(t);
  return t;
}
function saveQuickFav(o) {
  const same = S.favs.find(f => f.subject === o.subject && f.title === o.title && f.method === o.method);
  const rec = { id: same ? same.id : UID(), u: Date.now(), subject: o.subject, title: o.title, method: o.method, unit: o.unit,
    qty: o.qty, total: o.total, daily: o.daily, basis: o.basis, end: o.end, days: o.days || [], minutes: o.minutes || 0, time: o.time || '', endTime: o.endTime || '' };
  if (same) Object.assign(same, rec); else S.favs.push(rec);
  return rec;
}
function quickDaysF(days) {
  const order = [[1, '월'], [2, '화'], [3, '수'], [4, '목'], [5, '금'], [6, '토'], [0, '일']];
  const on = Array.isArray(days) ? days.map(Number) : [];
  return `<fieldset id="qDaysWrap"><legend>학습 요일</legend><div class="checks">${order.map(([v, t]) => `<label><input type="checkbox" name="days" value="${v}" ${on.includes(v) ? 'checked' : ''}>${t}</label>`).join('')}</div></fieldset>`;
}
function quickPlanSheet(preset = {}, opts = {}) {
  if (!canEditPlans()) throw new Error('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.');
  const selfId = !isParent() ? (UI.studentId || (S.kids[0] || {}).id || '') : '';
  const subj = SUBJECTS.includes(preset.subject) ? preset.subject : '국어';
  const d0 = {
    child: isParent() ? (preset.child !== undefined ? preset.child : (UI.homeChild || (S.kids[0] || {}).id || '')) : selfId,
    subject: subj, title: preset.title || '', unit: QUICK_UNITS.includes(preset.unit) ? preset.unit : '쪽',
    method: ['once', 'repeat', 'finish'].includes(preset.method) ? preset.method : 'once',
    start: preset.start || TODAY(),
    qty: preset.qty != null && preset.qty !== '' ? Math.max(0, Number(preset.qty) || 0) : 1,
    total: preset.total != null && preset.total !== '' ? Math.max(0, Number(preset.total) || 0) : 30,
    daily: preset.daily != null && preset.daily !== '' ? Math.max(0, Number(preset.daily) || 0) : 4,
    basis: preset.basis === 'goal' ? 'goal' : 'daily',
    end: preset.end || addD(TODAY(), 13),
    days: Array.isArray(preset.days) && preset.days.length ? preset.days.map(Number) : S.days.slice(),
    minutes: preset.minutes || '', time: preset.time || '', endTime: preset.endTime || ''
  };
  if (d0.method === 'finish' && d0.qty < 1) d0.qty = 1;
  const kidOpts = isParent() ? [['', '가족 공통']].concat(S.kids.map(k => [k.id, k.name])) : [[selfId, kidName(selfId)]];
  const favs = (S.favs || []).slice(0, 8);
  const favHtml = favs.length
    ? `<div class="fav-pick"><span class="muted">자주 쓰는 학습</span><div class="pills">${favs.map(f => `<button type="button" class="fav-quick" data-a="quickFav" data-id="${E(f.id)}">${illusImg(subjectIllusKey(f.subject, f.title), 'illus-xs')}<span>${E(f.title || f.subject)}</span></button>`).join('')}</div></div>`
    : `<p class="note">아래 <b>자주 쓰는 학습으로 저장</b>을 체크하면 다음부터 한 번에 불러올 수 있어요.</p>`;
  const copyNote = opts.copyFrom ? `<div class="note copy-note">「${E(opts.copyTitle || '')}」 계획을 바탕으로 새 계획을 만들어요. 원래 계획과 기록은 그대로 남아요. <button type="button" class="mini-link" data-a="copyCourseFull" data-id="${E(opts.copyFrom)}">상세 양식으로 복사</button></div>` : '';
  const html = `${copyNote}${favHtml}
  <form data-form="quickPlan" novalidate>
    <div class="cols">${selF('자녀 (대상)', 'child', kidOpts, d0.child)}${selF('과목', 'subject', SUBJECTS, d0.subject)}</div>
    ${fld('학습 이름 (교재·강의·활동)', 'title', d0.title, 'text', 'maxlength="100" placeholder="예: 수학 5-1 개념, 매직트리 하우스 1권" required')}
    <fieldset id="qMethodWrap"><legend>학습 방식</legend><div class="checks method-checks">
      ${QUICK_METHODS.map(([v, t]) => `<label class="method-opt"><input type="radio" name="method" value="${v}" ${d0.method === v ? 'checked' : ''}> ${E(t)}</label>`).join('')}
    </div></fieldset>
    <div class="cols"><label id="qStartWrap"><span id="qStartLabel">시작일</span><input type="date" name="start" value="${E(d0.start)}" required></label>${selF('분량 단위', 'unit', QUICK_UNITS, d0.unit)}</div>
    <label id="qQtyWrap"><span id="qQtyLabel">오늘 분량</span><input type="number" name="qty" value="${E(d0.qty)}" min="0" max="10000" step="1"></label>
    ${quickDaysF(d0.days)}
    <label id="qTotalWrap">전체 분량 (교재·강의 전체)<input type="number" name="total" value="${E(d0.total)}" min="0" max="10000" step="1"></label>
    <fieldset id="qBasisWrap"><legend>일정 만들기</legend><div class="checks method-checks">
      <label class="method-opt"><input type="radio" name="basis" value="daily" ${d0.basis === 'daily' ? 'checked' : ''}> 하루 학습량으로 자동 일정</label>
      <label class="method-opt"><input type="radio" name="basis" value="goal" ${d0.basis === 'goal' ? 'checked' : ''}> 목표 완료일로 하루량 자동 계산</label>
    </div></fieldset>
    <div class="cols"><label id="qDailyWrap">하루 학습량<input type="number" name="daily" value="${E(d0.daily)}" min="1" max="10000" step="1"></label><label id="qEndWrap">목표 완료일<input type="date" name="end" value="${E(d0.end)}"></label></div>
    <div class="note" id="quickCalc" aria-live="polite"></div>
    <details class="adv" id="quickAdv"><summary>시간 지정 · 예상 학습 시간 (선택)</summary><div class="adv-body">
      <div class="cols">${fld('시작 시각 (선택)', 'time', d0.time, 'time')}${fld('종료 시각 (선택)', 'endTime', d0.endTime, 'time')}</div>
      ${fld('예상 학습 시간 (분, 선택)', 'minutes', d0.minutes, 'number', 'min="0" max="600" step="5" placeholder="예: 25"')}
      <small class="muted">비워 두면 시간을 정하지 않은 학습으로 등록돼요.</small>
    </div></details>
    <label class="check-line"><input type="checkbox" name="favSave" value="1"> 자주 쓰는 학습으로 저장</label>
    <p class="form-err" role="alert"></p>
    <div class="dialog-foot"><button type="button" data-a="close">취소</button><button type="submit" class="primary">계획 등록</button></div>
  </form>`;
  openSheet(opts.copyFrom ? '기존 학습계획 복사·수정' : '학습계획 빠른 등록', html, { onMount: d => wireQuickPlan(d) });
}
function wireQuickPlan(d) {
  const f = d.querySelector('form[data-form="quickPlan"]'); if (!f) return;
  const q = n => f.elements[n];
  const showWrap = (id, on) => { const el = d.querySelector('#' + id); if (el) el.style.display = on ? '' : 'none'; };
  const upd = () => {
    const method = (f.querySelector('input[name="method"]:checked') || {}).value || 'once';
    const basis = (f.querySelector('input[name="basis"]:checked') || {}).value || 'daily';
    const unit = q('unit') ? q('unit').value : '쪽';
    showWrap('qQtyWrap', method === 'once' || method === 'repeat');
    showWrap('qDaysWrap', method === 'repeat' || method === 'finish');
    showWrap('qTotalWrap', method === 'finish');
    showWrap('qBasisWrap', method === 'finish');
    showWrap('qDailyWrap', method === 'finish' && basis === 'daily');
    showWrap('qEndWrap', method === 'finish' && basis === 'goal');
    const sl = d.querySelector('#qStartLabel'); if (sl) sl.textContent = method === 'once' ? '오늘 날짜' : '시작일';
    const ql = d.querySelector('#qQtyLabel'); if (ql) ql.textContent = method === 'once' ? `오늘 분량 (${unit})` : `하루 분량 (${unit})`;
    const calc = d.querySelector('#quickCalc');
    if (!calc) return;
    try {
      calc.textContent = quickPlanCalc({
        method, start: (q('start') && q('start').value) || TODAY(), child: q('child').value,
        days: Array.from(f.querySelectorAll('input[name="days"]:checked')).map(x => Number(x.value)),
        unit, qty: Math.max(0, Number(q('qty') && q('qty').value) || 0),
        total: Math.max(0, Number(q('total') && q('total').value) || 0),
        daily: Math.max(0, Number(q('daily') && q('daily').value) || 0),
        basis, end: q('end') ? q('end').value : ''
      });
    } catch (e) { calc.textContent = e.message || ''; }
  };
  f.addEventListener('input', upd); f.addEventListener('change', upd); upd();
}
FORMS.quickPlan = f => runForm(f, async (fd) => {
  if (!canEditPlans()) throw new Error('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.');
  const method = val(fd, 'method') || 'once';
  const child = isParent() ? val(fd, 'child') : (UI.studentId || '');
  const subject = need(SUBJECTS.includes(val(fd, 'subject')) ? val(fd, 'subject') : '', '과목을 골라 주세요.');
  const title = need(val(fd, 'title'), '학습 이름을 적어 주세요.');
  const unit = QUICK_UNITS.includes(val(fd, 'unit')) ? val(fd, 'unit') : '쪽';
  const type = QUICK_UNIT_TYPE[unit] || '페이지형';
  const start = val(fd, 'start') || TODAY();
  const time = val(fd, 'time'), endTime = val(fd, 'endTime');
  if (time && endTime) need(endTime > time, '종료 시각은 시작 시각보다 뒤로 정해 주세요.');
  const minutes = Math.max(0, num(fd, 'minutes'));
  const days = fd.getAll('days').map(Number);
  const o = { subject, title, method, unit, qty: Math.max(0, num(fd, 'qty')), total: Math.max(0, num(fd, 'total')),
    daily: Math.max(0, num(fd, 'daily')), basis: val(fd, 'basis') === 'goal' ? 'goal' : 'daily', end: val(fd, 'end'), days, minutes, time, endTime };
  let msg = '';
  if (method === 'once') {
    registerQuickOnce({ child, subject, title, date: start, qty: o.qty, unit, time, endTime, minutes });
    msg = `${fmtShort(start)} 오늘 할 '${title}'을 더했어요.`;
  } else if (method === 'repeat') {
    need(days.length, '학습 요일을 하나 이상 골라 주세요.');
    need(o.qty >= 1, '하루 분량을 1 이상으로 적어 주세요.');
    registerQuickCourse(quickCourseRecord({ child, subject, title, type, assign: 'repeat', start, daily: o.qty, weekly: 1, minutes, days, time, endTime }));
    msg = `'${title}' 요일별 반복 학습을 등록했어요.`;
  } else {
    need(days.length, '학습 요일을 하나 이상 골라 주세요.');
    need(o.total >= 1, '전체 분량을 1 이상으로 적어 주세요.');
    if (o.basis === 'goal') {
      need(o.end, '목표 완료일을 골라 주세요.');
      need(o.end >= start && o.end <= addD(start, 1100), '목표 완료일은 시작일 이후 3년 안으로 골라 주세요.');
      const n = countStudyDays(child, start, o.end, days);
      need(n > 0, '기간 안에 학습할 수 있는 날이 없어요. 요일이나 목표일을 넓혀 주세요.');
      registerQuickCourse(quickCourseRecord({ child, subject, title, type, assign: 'goal', start, end: o.end, total: o.total, daily: Math.ceil(o.total / n), weekly: 1, minutes, days, time, endTime }));
      msg = `목표일까지 하루 약 ${Math.ceil(o.total / n)}${unit}씩 '${title}' 계획을 만들었어요.`;
    } else {
      need(o.daily >= 1, '하루 학습량을 1 이상으로 적어 주세요.');
      const res = registerQuickCourse(quickCourseRecord({ child, subject, title, type, assign: 'daily', start, total: o.total, daily: o.daily, weekly: 1, minutes, days, time, endTime }));
      msg = `하루 ${o.daily}${unit}씩 ${res.list.length}일 '${title}' 계획을 만들었어요.`;
    }
  }
  if (val(fd, 'favSave') === '1') { saveQuickFav(o); msg += ' 자주 쓰는 학습에도 저장했어요.'; }
  toast(msg);
  save();
});

/* ---------- 여러 과목 일괄 등록 ---------- */
function bulkRowHtml(d = {}) {
  const subj = d.subject || '국어';
  return `<div class="bulk-row">
    <div class="bulk-row-head"><b>과목 ${illusImg(subjectIllusKey(subj), 'illus-xs')}</b><button type="button" class="sm ghost b-del" data-a="bulkDel" aria-label="이 줄 빼기">줄 빼기 ✕</button></div>
    <div class="cols">
      <label>과목<select class="b-subject">${SUBJECTS.map(x => `<option${x === subj ? ' selected' : ''}>${x}</option>`).join('')}</select></label>
      <label>학습 방식<select class="b-method">${QUICK_METHODS.map(([v, t]) => `<option value="${v}"${v === (d.method || 'finish') ? ' selected' : ''}>${E(t)}</option>`).join('')}</select></label>
    </div>
    <label>학습 이름<input class="b-title" type="text" maxlength="80" value="${E(d.title || '')}" placeholder="예: 수학 5-1 개념"></label>
    <div class="cols">
      <label>하루(오늘) 분량<input class="b-qty" type="number" min="0" max="1000" value="${d.qty != null ? d.qty : 4}"></label>
      <label>전체 분량 (완주형)<input class="b-total" type="number" min="0" max="10000" value="${d.total != null ? d.total : 40}"></label>
      <label>단위<select class="b-unit">${QUICK_UNITS.map(u => `<option${u === (d.unit || '쪽') ? ' selected' : ''}>${u}</option>`).join('')}</select></label>
    </div>
  </div>`;
}
function quickBulkSheet() {
  if (!canEditPlans()) throw new Error('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.');
  const selfId = !isParent() ? (UI.studentId || (S.kids[0] || {}).id || '') : '';
  const defChild = isParent() ? (UI.homeChild || (S.kids[0] || {}).id || '') : selfId;
  const kidOpts = isParent() ? [['', '가족 공통']].concat(S.kids.map(k => [k.id, k.name])) : [[selfId, kidName(selfId)]];
  const rows = [{ subject: '국어', method: 'finish', qty: 4, total: 40 }, { subject: '수학', method: 'finish', qty: 4, total: 40 }, { subject: '영어', method: 'repeat', qty: 1, total: 0 }];
  openSheet('여러 과목 한 번에 등록 (일괄 등록)', `<p class="muted" style="font-size:13px">한 화면에서 여러 과목의 학습계획을 함께 등록해요. 학습 이름만 바꿔 넣으면 바로 시작할 수 있어요.</p>
    <form data-form="quickBulk" novalidate>
      <div class="cols">${selF('자녀 (대상)', 'child', kidOpts, defChild)}${fld('시작일', 'start', TODAY(), 'date', 'required')}</div>
      ${weekdaysF(S.days, '학습 요일 (모든 과목 공통)')}
      <div id="bulkRows">${rows.map(bulkRowHtml).join('')}</div>
      <div class="pills"><button type="button" class="sm soft" data-a="bulkAdd">+ 과목 줄 하나 더</button></div>
      <p class="note">완주형은 <b>전체 분량 ÷ 하루 분량</b>으로 일정이 자동 생성돼요. 오늘만은 시작일 하루, 요일별 반복은 기간 없이 이어져요.</p>
      <p class="form-err" role="alert"></p>
      <div class="dialog-foot"><button type="button" data-a="close">취소</button><button type="submit" class="primary">한 번에 등록</button></div>
    </form>`, { wide: true, onMount: d => {
      const wrap = d.querySelector('#bulkRows');
      wrap.addEventListener('change', e => {
        const row = e.target.closest('.bulk-row'); if (!row) return;
        if (e.target.classList.contains('b-subject')) {
          const ic = row.querySelector('.bulk-row-head img');
          if (ic) ic.src = illusSrc(subjectIllusKey(e.target.value));
        }
      });
    } });
}
FORMS.quickBulk = f => runForm(f, async (fd) => {
  if (!canEditPlans()) throw new Error('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.');
  const child = isParent() ? val(fd, 'child') : (UI.studentId || '');
  const start = val(fd, 'start') || TODAY();
  const days = fd.getAll('days').map(Number);
  const rows = Array.from(f.querySelectorAll('.bulk-row'));
  need(rows.length, '등록할 과목 줄을 하나 이상 두세요.');
  need(days.length, '학습 요일을 하나 이상 골라 주세요.');
  const items = rows.map((row, i) => ({
    subject: row.querySelector('.b-subject').value, method: row.querySelector('.b-method').value,
    title: String(row.querySelector('.b-title').value || '').trim(),
    qty: Math.max(0, Number(row.querySelector('.b-qty').value) || 0),
    total: Math.max(0, Number(row.querySelector('.b-total').value) || 0),
    unit: row.querySelector('.b-unit').value
  }));
  items.forEach((it, i) => need(it.title, `${i + 1}번째 과목 줄의 학습 이름을 적어 주세요.`));
  let n = 0;
  items.forEach(it => {
    const type = QUICK_UNIT_TYPE[it.unit] || '페이지형';
    if (it.method === 'once') { registerQuickOnce({ child, subject: it.subject, title: it.title, date: start, qty: it.qty, unit: it.unit }); n++; }
    else if (it.method === 'repeat') {
      need(it.qty >= 1, `'${it.title}'의 하루 분량을 1 이상으로 적어 주세요.`);
      registerQuickCourse(quickCourseRecord({ child, subject: it.subject, title: it.title, type, assign: 'repeat', start, daily: it.qty, weekly: 1, days }));
      n++;
    } else {
      need(it.total >= 1, `'${it.title}'의 전체 분량을 1 이상으로 적어 주세요.`);
      need(it.qty >= 1, `'${it.title}'의 하루 분량을 1 이상으로 적어 주세요.`);
      registerQuickCourse(quickCourseRecord({ child, subject: it.subject, title: it.title, type, assign: 'daily', start, total: it.total, daily: it.qty, weekly: 1, days }));
      n++;
    }
  });
  toast(`${n}개 학습계획을 한 번에 등록했어요.`);
  save();
});

/* ---------- 지난주 학습계획 복사 ---------- */
function lastWeekRange() { const from = addD(weekStart(TODAY()), -7); return { from, to: addD(from, 6) }; }
function lastWeekCandidates(child) {
  const { from, to } = lastWeekRange();
  const have = new Set();
  S.tasks.forEach(t => {
    if (t.course) have.add(t.course + '|' + t.date);
    else if (t.personal) have.add('p|' + (t.child || '') + '|' + taskTitle(t) + '|' + t.date);
  });
  const out = [];
  S.tasks.filter(t => t.date >= from && t.date <= to && live(t) && t.child === child && !t.reviewOf)
    .forEach(t => {
      const target = addD(t.date, 7);
      if (pausedOn(target) || awayOn(t.child, target)) return;
      const key = t.course ? (t.course + '|' + target) : ('p|' + (t.child || '') + '|' + taskTitle(t) + '|' + target);
      if (have.has(key)) return;
      have.add(key);
      out.push({ src: t, target, title: taskTitle(t), subject: taskSubject(t), qty: t.qty });
    });
  return out.sort((a, b) => String(a.target).localeCompare(String(b.target)) || String(a.title).localeCompare(String(b.title)));
}
function copyLastWeekSheet() {
  if (!canEditPlans()) throw new Error('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.');
  const selfId = !isParent() ? (UI.studentId || (S.kids[0] || {}).id || '') : '';
  const defChild = isParent() ? (UI.homeChild || (S.kids[0] || {}).id || '') : selfId;
  const kidOpts = isParent() ? [['', '가족 공통']].concat(S.kids.map(k => [k.id, k.name])) : [[selfId, kidName(selfId)]];
  const { from, to } = lastWeekRange();
  const paint = d => {
    const f = d.querySelector('form'); if (!f) return;
    const child = f.elements.child.value;
    const list = lastWeekCandidates(child);
    d.querySelector('#clwList').innerHTML = list.length
      ? `<div class="clw-list">${list.slice(0, 24).map(c => `<div class="clw-item">${illusImg(subjectIllusKey(c.subject, c.title), 'illus-xs')}<span><b>${E(c.title)}</b><small>${E(fmtMD(c.src.date))} → ${E(fmtMD(c.target))}${Number(c.qty) ? ` · ${c.qty}${taskUnit(c.src)}` : ''}</small></span></div>`).join('')}${list.length > 24 ? `<small class="muted">외 ${list.length - 24}개</small>` : ''}</div>`
      : `<p class="empty">${E(fmtMD(from))}~${E(fmtMD(to))}에 복사할 학습계획이 없어요. (이미 이번 주에 있거나 휴일·여행 날은 빠져요)</p>`;
    const cnt = d.querySelector('#clwCount'); if (cnt) cnt.textContent = list.length ? `${list.length}개 학습을 이번 주 같은 요일로 복사해요.` : '';
    const sub = f.querySelector('[type=submit]'); if (sub) sub.disabled = !list.length;
  };
  openSheet('지난주 학습계획 복사', `<p class="muted" style="font-size:13px">${E(fmtMD(from))} ~ ${E(fmtMD(to))} 지난주의 학습계획을 이번 주 같은 요일로 옮겨 담아요. 이미 있는 학습과 휴일·여행 날은 건너뛰어요.</p>
    <form data-form="copyLastWeek" novalidate class="section">
      ${selF('복사할 아이', 'child', kidOpts, defChild)}
      <div class="note" id="clwCount"></div>
      <div id="clwList"></div>
      <p class="form-err" role="alert"></p>
      <div class="dialog-foot"><button type="button" data-a="close">취소</button><button type="submit" class="primary">지난주 계획 복사</button></div>
    </form>`, { onMount: d => { const f = d.querySelector('form'); f.elements.child.addEventListener('change', () => paint(d)); paint(d); } });
}
FORMS.copyLastWeek = f => runForm(f, async (fd) => {
  const child = isParent() ? val(fd, 'child') : (UI.studentId || '');
  const list = lastWeekCandidates(child);
  need(list.length, '복사할 지난주 학습계획이 없어요.');
  list.forEach(c => {
    const src = c.src;
    S.tasks.push({
      id: UID(), u: Date.now(), course: src.course || '', child: src.child || '', date: c.target,
      qty: src.qty, actual: 0, status: 'todo', time: src.time || '', endTime: src.endTime || '',
      order: src.order || 0, seq: null, label: src.label || '', minutes: src.minutes || 0,
      personal: src.personal ? 1 : 0, subject: src.subject || '', unit: src.unit || '',
      photo: '', started: 0, finished: ''
    });
  });
  toast(`지난주 계획 ${list.length}개를 이번 주에 복사했어요.`);
  save();
});

/* ---------- 기존 계획 복사·수정 / 다른 자녀에게 복사 ---------- */
function copyPlanSheet(id) {
  if (!canEditPlans()) throw new Error('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.');
  const p = courseOf(id); if (!p) return;
  if (!isParent() && p.child && p.child !== UI.studentId) throw new Error('다른 아이의 계획은 부모님만 복사·수정할 수 있어요.');
  const am = assignOf(p);
  if (['weekly', 'unit', 'free'].includes(am)) { courseForm(id, true); return; }
  const unit = typeUnit(p);
  const dur = (p.start && p.end) ? Math.max(0, Math.round((parseD(p.end) - parseD(p.start)) / 86400000)) : 27;
  const preset = {
    child: isParent() ? p.child : UI.studentId,
    subject: SUBJECTS.includes(p.subject) ? p.subject : '기타',
    title: p.title, unit: QUICK_UNITS.includes(unit) ? unit : '쪽', start: TODAY(),
    method: am === 'repeat' ? 'repeat' : 'finish',
    qty: Math.max(1, Number(p.daily) || 1),
    total: p.finite ? Math.max(1, (Number(p.total) || 1) - (Number(p.initial) || 0)) : 30,
    daily: Math.max(1, Number(p.daily) || 1), basis: am === 'goal' ? 'goal' : 'daily',
    end: am === 'goal' ? addD(TODAY(), dur) : addD(TODAY(), 13),
    days: Array.isArray(p.days) && p.days.length ? p.days.slice() : S.days,
    minutes: p.minutes || '', time: p.time || '', endTime: p.endTime || ''
  };
  quickPlanSheet(preset, { copyFrom: p.id, copyTitle: p.title });
}
function copyCourseToChild(p, child, start) {
  const dur = (p.start && p.end) ? Math.max(0, Math.round((parseD(p.end) - parseD(p.start)) / 86400000)) : 0;
  const rec = {
    ...p, id: UID(), u: Date.now(), child: child || '', start, initial: 0, status: '진행 중',
    goalId: '', bookId: '', generated: '', cover: p.cover || '',
    days: Array.isArray(p.days) ? p.days.slice() : [], places: placesOf(p).slice(),
    assign: assignOf(p), end: p.finite && p.end ? addD(start, dur) : '',
    weekly: Math.max(1, Number(p.weekly) || 1), daily: Math.max(1, Number(p.daily) || 1), minutes: Number(p.minutes) || 0,
    // 복사한 계획은 같은 교재의 중간 목표를 이어받되, 특별 보상은 그 아이와의 약속이라 비워 둔다
    milestones: Array.isArray(p.milestones) ? p.milestones.map(m => ({ ...m, id: UID() })) : undefined,
    reward: null
  };
  if (assignOf(p) === 'daily' && !(rec.total > 0)) rec.total = Math.max(1, Number(p.total) || 1);
  return registerQuickCourse(rec);
}
function copyToKidsSheet(id) {
  if (!canEditPlans()) throw new Error('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.');
  const p = courseOf(id); if (!p) return;
  const others = S.kids.filter(k => k.id !== p.child);
  if (!others.length) { toast(p.child ? '복사할 다른 자녀가 없어요.' : '자녀를 먼저 등록해 주세요.'); return; }
  openSheet('다른 자녀에게 같은 계획 복사', `<p class="muted" style="font-size:13px">「${E(p.title)}」 계획을 아래 고른 자녀에게도 똑같이 만들어요. 원래 계획과 기록은 그대로 남아요.</p>
    <form data-form="copyToKids" novalidate>
      <fieldset><legend>복사받을 자녀 (여러 명 고를 수 있어요)</legend><div class="checks">${others.map(k => `<label><input type="checkbox" name="to" value="${E(k.id)}"> ${E(k.name)}</label>`).join('')}${p.child ? `<label><input type="checkbox" name="to" value=""> 가족 공통</label>` : ''}</div></fieldset>
      ${fld('새 시작일', 'start', TODAY(), 'date', 'required')}
      <p class="note">${p.finite ? `기간은 원래 계획과 같은 길이(${p.start ? fmtMD(p.start) : ''}~${p.end ? fmtMD(p.end) : ''})로 새 시작일부터 다시 잡아요.` : '같은 요일·같은 하루 분량으로 다시 시작해요.'}</p>
      <p class="form-err" role="alert"></p>
      <div class="dialog-foot"><button type="button" data-a="close">취소</button><button type="submit" class="primary">복사하기</button></div>
    </form>`);
  const f = $('#modal form'); if (f) f.dataset.id = p.id;
}
FORMS.copyToKids = f => runForm(f, async (fd) => {
  const p = courseOf(f.dataset.id); need(p, '교재를 찾지 못했어요.');
  const targets = fd.getAll('to');
  need(targets.length, '복사받을 자녀를 하나 이상 골라 주세요.');
  const start = val(fd, 'start') || TODAY();
  targets.forEach(child => copyCourseToChild(p, child, start));
  toast(`${targets.length}곳에 같은 계획을 복사했어요.`);
  save();
});

/* ---------- 자람책장: 도서 검색 ---------- */
function normGoogle(r) {
  const v = (r && (r.volumeInfo || r)) || {};
  const ids = Array.isArray(v.industryIdentifiers) ? v.industryIdentifiers : [];
  const isbn13 = (ids.find(x => x.type === 'ISBN_13') || {}).identifier || '';
  const isbn10 = (ids.find(x => x.type === 'ISBN_10') || {}).identifier || '';
  const img = (v.imageLinks && (v.imageLinks.thumbnail || v.imageLinks.smallThumbnail)) || '';
  return {
    title: String(v.title || '') + (v.subtitle ? ' ' + v.subtitle : ''),
    author: (v.authors || []).join(', '), publisher: v.publisher || '',
    isbn: isbn13 || isbn10, pages: Number(v.pageCount) || 0,
    category: (v.categories || [])[0] || '',
    cover: String(img).replace(/^http:\/\//, 'https://').replace(/&edge=curl/, ''),
    link: v.infoLink || ''
  };
}
function normOpen(d) {
  const isbns = d.isbn || [];
  return {
    title: d.title || '', author: (d.author_name || []).slice(0, 3).join(', '), publisher: (d.publisher || [])[0] || '',
    isbn: isbns.find(x => String(x).length === 13) || isbns[0] || '',
    pages: Number(d.number_of_pages_median) || 0, category: '',
    cover: d.cover_i ? `https://covers.openlibrary.org/b/id/${d.cover_i}-M.jpg` : '',
    link: d.key ? `https://openlibrary.org${d.key}` : ''
  };
}
const isbnLike = q => /^(97[89]\d{10}|\d{9}[\dXx])$/.test(String(q || '').replace(/[\s-]/g, ''));
async function searchBooks(q) {
  const term = String(q || '').trim();
  if (!term) return [];
  const isbn = term.replace(/[^0-9Xx]/g, '');
  try {
    const r = await fetch(`api/books?q=${encodeURIComponent(isbnLike(isbn) ? isbn : term)}`, { headers: { accept: 'application/json' } });
    if (r.ok) {
      const j = await r.json();
      if (j && Array.isArray(j.items) && j.items.length) return j.items;
    }
  } catch (e) { /* 이 기기에서 프록시를 못 쓰면 아래 직접 호출로 */ }
  return searchBooksDirect(isbnLike(isbn) ? isbn : term);
}
async function searchBooksDirect(term) {
  const t = String(term).replace(/[\s-]/g, '');
  const gq = isbnLike(t) ? 'isbn:' + t : term;
  const out = [];
  try {
    const r = await fetch(`https://www.googleapis.com/books/v1/volumes?q=${encodeURIComponent(gq)}&maxResults=12&printType=books&country=KR`);
    if (r.ok) { const j = await r.json(); (j.items || []).forEach(it => out.push(normGoogle(it))); }
  } catch (e) { }
  if (!out.length) {
    try {
      const r = await fetch(`https://openlibrary.org/search.json?q=${encodeURIComponent(term)}&limit=12&fields=title,author_name,publisher,number_of_pages_median,isbn,cover_i,key`);
      if (r.ok) { const j = await r.json(); (j.docs || []).forEach(d => out.push(normOpen(d))); }
    } catch (e) { }
  }
  return out.filter(x => x && x.title);
}

/* ---------- 자람책장: 독서 계획 ---------- */
function bookPlanLine(b) {
  const c = bookCourseOf(b), plan = b.plan;
  if (!plan || !plan.mode || plan.mode === 'none') return '독서 계획이 아직 없어요. 계획을 세우면 시간표와 오늘의 학습에 함께 담겨요.';
  if (plan.mode === 'free') return '자유독서 · 정해진 분량 없이 읽어요.';
  const days = (plan.days || []).slice().sort((x, y) => wdOrder(x) - wdOrder(y)).map(d => WD[d]).join('·');
  const unit = bookUnit(b);
  const head = plan.mode === 'goal'
    ? `목표일 ${fmtMD(plan.goal)}까지`
    : `하루 ${plan.perDay}${unit}`;
  const next = c ? tasksOf(c).filter(t => t.status !== 'done' && t.date >= TODAY()).sort((a, b2) => a.date.localeCompare(b2.date))[0] : null;
  return [head, days + '요일', c && c.status === '완료' ? '계획 마침' : '', next ? `다음 ${fmtMD(next.date)} ${descOf(next)}` : ''].filter(Boolean).join(' · ');
}
function bookPlanSpec(b, plan) {
  const mode = plan.mode;
  const clean = {
    mode, start: plan.start || TODAY(), goal: plan.goal || '',
    perDay: Math.max(1, Number(plan.perDay) || 1),
    days: (Array.isArray(plan.days) && plan.days.length ? plan.days : S.days.slice()).map(Number)
  };
  if (mode === 'none' || mode === 'free') return { plan: { ...clean, mode: 'free' }, course: null, list: [] };
  const chapterMode = mode === 'chapters';
  if (chapterMode && !(Number(b.chapters) > 0)) throw new Error('전체 장(챕터) 수를 먼저 책 정보에 적어 주세요.');
  if (!chapterMode && !(Number(b.pages) > 0)) throw new Error('전체 쪽수를 먼저 책 정보에 적어 주세요.');
  if (!clean.days.length) throw new Error('읽는 요일을 하나 이상 골라 주세요.');
  if (mode === 'goal' && !(clean.goal >= clean.start)) throw new Error('목표일은 시작일과 같거나 그 뒤로 골라 주세요.');
  const total = chapterMode ? Number(b.chapters) : Number(b.pages);
  const prev = bookCourseOf(b);
  const pastActual = prev ? sum(tasksOf(prev), t => Number(t.actual) || 0) : 0;
  const readNow = chapterMode ? Number(b.lastChapter) || 0 : Number(b.lastPage) || 0;
  const initial = clamp(readNow - pastActual, 0, total);
  const course = {
    id: prev ? prev.id : UID(), u: Date.now(), child: b.child, bookId: b.id,
    type: chapterMode ? '단원형' : mode === 'minutes' ? '시간형' : '페이지형',
    subject: '독서', title: `${b.title} 읽기`, status: '진행 중',
    finite: mode === 'goal', start: clean.start, end: mode === 'goal' ? clean.goal : '',
    initial, total: mode === 'goal' ? total : 0, daily: clean.perDay, days: clean.days,
    assign: mode === 'goal' ? 'goal' : 'daily', weekly: 0, minutes: 0, memo: '',
    link: '', cover: '', places: ['가정'], generated: '', time: '', endTime: '', order: 0
  };
  let list = [];
  if (course.finite) {
    if (total - initial <= 0) course.status = '완료';
    else {
      list = planDates(course, course.start, course.end);
      if (!list.length) throw new Error('목표일까지 배정할 읽는 날이 없어요. 요일이나 목표일을 넓혀 주세요.');
    }
  } else {
    list = planDates(course, course.start, addD(course.start, 55));
    course.generated = addD(course.start, 55);
  }
  clean.goal = course.end || clean.goal;
  return { plan: clean, course, list };
}
function applyBookPlan(b, plan) {
  const spec = bookPlanSpec(b, plan);
  const existing = bookCourseOf(b);
  const unstarted = t => t.status === 'todo' && !t.actual;
  if (existing) {
    S.tasks = S.tasks.filter(t => t.course !== existing.id || !unstarted(t));
    if (!spec.course) {
      existing.status = '일시중단'; existing.u = Date.now();
    } else {
      Object.assign(existing, spec.course, { id: existing.id, u: Date.now() });
      if (existing.status === '진행 중') pushTasks(existing, spec.list);
    }
    b.courseId = existing.id;
  } else if (spec.course) {
    S.courses.push(spec.course);
    pushTasks(spec.course, spec.list);
    b.courseId = spec.course.id;
  }
  b.plan = spec.plan;
  b.u = Date.now();
  if (b.status === '읽을 예정' && spec.course) b.status = '읽는 중';
  return { course: spec.course || existing, plan: spec.plan, list: spec.list };
}

/* ---------- 자람책장: 등록 · 계획 · 기록 시트 ---------- */
function bookForm(id) {
  const b = id ? bookOf(id) : null;
  const v = b || {
    child: isParent() ? (UI.bkChild && UI.bkChild !== 'common' ? UI.bkChild : (S.kids[0]?.id || '')) : UI.studentId,
    title: '', author: '', publisher: '', isbn: '', pages: '', chapters: '', category: '', cover: '', status: '읽을 예정'
  };
  const plan = b && b.plan ? b.plan : { mode: 'none', start: TODAY(), goal: addD(TODAY(), 20), perDay: 5, days: S.days.slice() };
  const fields = `
    <div class="bk-search">
      <label>도서·ISBN 검색<input type="search" id="bkQ" placeholder="예: 몽실언니 또는 9788936401092" autocomplete="off"></label>
      <button type="button" class="soft" id="bkGo">찾기</button>
    </div>
    <div id="bkResults"></div>
    <p class="note" id="bkHint">제목이나 ISBN으로 찾으면 저자·출판사·쪽수·표지가 저절로 채워져요. 못 찾으면 직접 적어 주세요.</p>
    <div class="cols">${selF('아이', 'child', people(true), v.child)}<label>분야<input type="text" name="category" list="bkCats" value="${E(v.category)}" maxlength="20" placeholder="예: 동화"></label></div>
    <datalist id="bkCats">${BOOK_CATEGORIES.map(c => `<option value="${E(c)}">`).join('')}</datalist>
    ${fld('제목', 'title', v.title, 'text', 'maxlength="120" required')}
    <div class="cols">${fld('저자', 'author', v.author, 'text', 'maxlength="80"')}${fld('출판사', 'publisher', v.publisher, 'text', 'maxlength="60"')}</div>
    <div class="cols">${fld('ISBN', 'isbn', v.isbn, 'text', 'maxlength="20" inputmode="numeric"')}${fld('전체 쪽수', 'pages', v.pages || '', 'number', 'min="0" max="9999" step="1"')}</div>
    ${fld('전체 장(챕터) 수 (선택)', 'chapters', v.chapters || '', 'number', 'min="0" max="999" step="1"')}
    ${selF('책 상태', 'status', ['읽을 예정', '읽는 중'], v.status === '완독' ? '읽는 중' : v.status)}
    ${fld('표지 이미지 URL (선택)', 'cover', /^https?:/.test(v.cover || '') ? v.cover : '', 'url', 'placeholder="검색하거나 직접 붙여 넣어요"')}
    <label>표지 사진 (선택, 파일 또는 촬영)<input type="file" name="photo" accept="image/*"></label>
    <div class="bk-cover-preview" id="bkPreview">${v.cover ? coverTag(v.cover, 'bk-img') : ''}<span class="bk-ph">${E(v.title || '표지')}</span></div>
    ${b ? '' : `<fieldset id="bkPlanBox"><legend>독서 계획 (나중에 정해도 돼요)</legend>
      ${selF('독서 방식', 'mode', BOOK_MODES, plan.mode || 'none')}
      <div id="bkPlanFields">
        <div class="cols">${fld('시작일', 'start', plan.start, 'date')}<label id="bkGoalWrap">목표일<input type="date" name="goal" value="${E(plan.goal || '')}"></label></div>
        <label id="bkPerWrap">하루 분량<input type="number" name="perDay" value="${E(plan.perDay || 1)}" min="1" max="200" step="1"> <small class="muted" id="bkPerUnit">쪽</small></label>
        ${weekdaysF(plan.days && plan.days.length ? plan.days : S.days, '읽는 요일')}
        <p class="note" id="bkPlanCalc" aria-live="polite"></p>
      </div></fieldset>`}
    ${areaF('메모 (선택)', 'memo', v.memo || '')}`;
  formSheet(b ? '책 고치기' : '책장에 책 담기', fields, b ? '저장' : '책장에 담기', 'book', {
    onMount: d => {
      const f = d.querySelector('form');
      if (b) f.dataset.id = b.id;
      const q = d.querySelector('#bkQ'), go = d.querySelector('#bkGo'), box = d.querySelector('#bkResults');
      const preview = d.querySelector('#bkPreview');
      const paintPreview = () => {
        const url = val(new FormData(f), 'cover');
        const title = f.elements.title.value;
        preview.innerHTML = (url ? coverTag(url, 'bk-img') : '') + `<span class="bk-ph">${E(title || '표지')}</span>`;
      };
      const fill = r => {
        const set = (n, val2) => { const el = f.elements[n]; if (el && val2 != null && val2 !== '' && val2 !== 0) el.value = val2; };
        set('title', r.title); set('author', r.author); set('publisher', r.publisher);
        set('isbn', r.isbn); set('pages', r.pages); set('category', r.category); set('cover', /^https?:/.test(r.cover || '') ? r.cover : '');
        paintPreview();
        const hint = d.querySelector('#bkHint');
        if (hint) hint.style.display = 'none';
        box.innerHTML = `<p class="note">『${E(r.title)}』 정보를 채웠어요. 쪽수나 표지가 다르면 고쳐 주세요.</p>`;
      };
      const run = async () => {
        const term = q.value.trim();
        if (!term) { box.innerHTML = '<p class="note">책 제목이나 ISBN을 적어 주세요.</p>'; return; }
        box.innerHTML = '<p class="muted" style="font-size:12.5px">찾는 중이에요…</p>';
        let items = [];
        try { items = await searchBooks(term); } catch (e) { items = []; }
        if (!items.length) { box.innerHTML = '<p class="note">찾지 못했어요. 제목을 짧게 줄이거나 직접 적어 주세요. (ISBN은 하이픈 없이)</p>'; return; }
        box.innerHTML = items.slice(0, 8).map((r, i) => `<button type="button" class="bk-hit" data-i="${i}">
          <span class="bk-hit-cover"><span class="bk-ph">${E(r.title)}</span>${r.cover ? coverTag(r.cover, 'bk-img') : ''}</span>
          <span><b>${E(r.title)}</b><small>${E([r.author, r.publisher, r.published, r.pages ? r.pages + '쪽' : ''].filter(Boolean).join(' · '))}</small>${r.isbn ? `<small class="muted">ISBN ${E(r.isbn)}</small>` : ''}</span></button>`).join('');
        box.querySelectorAll('.bk-hit').forEach(el => { el.onclick = () => fill(items[Number(el.dataset.i)]); });
      };
      go.onclick = run;
      q.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); run(); } });
      f.elements.title.addEventListener('input', paintPreview);
      f.elements.cover.addEventListener('input', paintPreview);
      const box2 = d.querySelector('#bkPlanBox');
      if (box2) {
        const modeEl = f.elements.mode, goalWrap = d.querySelector('#bkGoalWrap'), perWrap = d.querySelector('#bkPerWrap'), unitEl = d.querySelector('#bkPerUnit'), calc = d.querySelector('#bkPlanCalc');
        const show = () => {
          const mode = modeEl.value;
          const off = mode === 'none' || mode === 'free';
          d.querySelector('#bkPlanFields').style.display = off ? 'none' : '';
          if (off) return;
          goalWrap.style.display = mode === 'goal' ? '' : 'none';
          perWrap.style.display = mode === 'goal' ? 'none' : '';
          unitEl.textContent = mode === 'chapters' ? '장' : mode === 'minutes' ? '분' : '쪽';
          const days = [...f.querySelectorAll('[name=days]:checked')].map(x => Number(x.value));
          try {
            const draft = Object.assign({}, b || {}, {
              id: 'draft', title: f.elements.title.value || '책', child: f.elements.child.value,
              pages: Number(f.elements.pages.value) || 0, chapters: Number(f.elements.chapters.value) || 0,
              lastPage: 0, lastChapter: 0, courseId: ''
            });
            const spec = bookPlanSpec(draft, { mode, start: f.elements.start.value, goal: f.elements.goal.value, perDay: Number(f.elements.perDay.value) || 1, days });
            const list = spec.list || [];
            if (!list.length) { calc.textContent = '이 설정으로는 배정할 날이 없어요.'; return; }
            const qs = list.map(x => x.qty), lo = Math.min(...qs), hi = Math.max(...qs);
            calc.textContent = `${list.length}일 배정 · 하루 ${lo === hi ? hi : lo + '~' + hi}${spec.plan.mode === 'chapters' ? '장' : spec.plan.mode === 'minutes' ? '분' : '쪽'} · 마지막 ${fmtMD(list[list.length - 1].date)}`;
          } catch (e) { calc.textContent = e.message; }
        };
        f.addEventListener('change', show); f.addEventListener('input', show);
        modeEl.addEventListener('change', show);
        show();
      }
    }
  });
}
FORMS.book = f => runForm(f, async (fd) => {
  const id = f.dataset.id, old = id ? bookOf(id) : null;
  const title = need(val(fd, 'title'), '책 제목을 적어 주세요.');
  const picked = fd.get('photo');
  const typed = val(fd, 'cover');
  const cover = (picked && picked.size) ? await storePhoto(await compressPhoto(picked, 900, 0.7))
    : (typed.startsWith('p:') ? old?.cover || typed : typed) || (old ? old.cover : '');
  const patch = {
    child: isParent() ? val(fd, 'child') : UI.studentId,
    title, author: val(fd, 'author'), publisher: val(fd, 'publisher'),
    isbn: val(fd, 'isbn').replace(/[^0-9Xx]/g, ''), pages: Math.max(0, num(fd, 'pages')),
    chapters: Math.max(0, num(fd, 'chapters')), category: val(fd, 'category'),
    cover, memo: val(fd, 'memo'), u: Date.now()
  };
  if (old) Object.assign(old, patch);
  else {
    const b = Object.assign({
      id: UID(), status: val(fd, 'status') === '읽는 중' ? '읽는 중' : '읽을 예정',
      lastPage: 0, lastChapter: 0, started: '', finished: '',
      courseId: '', finishNote: '', reviewNote: '', plan: null
    }, patch);
    S.books.push(b);
    if (val(fd, 'mode') && val(fd, 'mode') !== 'none') {
      const plan = { mode: val(fd, 'mode'), start: val(fd, 'start') || TODAY(), goal: val(fd, 'goal'), perDay: num(fd, 'perDay') || 1, days: fd.getAll('days').map(Number) };
      const r = applyBookPlan(b, plan);
      if (r.list.length) toast(`『${title}』 ${r.list.length}일치 독서 계획을 시간표에 담았어요.`);
    }
  }
  if (old) toast('책 정보를 고쳤어요.');
  UI.bkStatus = '전체';
  save();
});

function bookPlanSheet(b) {
  const plan = b.plan || { mode: 'goal', start: TODAY(), goal: addD(TODAY(), 20), perDay: 5, days: S.days.slice() };
  const mode = plan.mode === 'none' ? 'free' : plan.mode;
  formSheet(b.courseId ? '독서 계획 고치기' : '독서 계획 세우기',
    `<p class="muted" style="font-size:13px">${E(b.title)} · ${bookProgress(b).total ? `전체 ${bookProgress(b).total}${bookProgress(b).unit}` : '쪽수 미입력'}</p>` +
    selF('독서 방식', 'mode', BOOK_MODES.filter(m => m[0] !== 'none'), mode) +
    `<div class="cols">${fld('시작일', 'start', plan.start || TODAY(), 'date')}<label id="bkGoalWrap">목표일<input type="date" name="goal" value="${E(plan.goal || addD(TODAY(), 20))}"></label></div>` +
    `<label id="bkPerWrap">하루 분량<input type="number" name="perDay" value="${E(plan.perDay || 1)}" min="1" max="200" step="1"><small class="muted" id="bkPerUnit">쪽</small></label>` +
    weekdaysF(plan.days && plan.days.length ? plan.days : S.days, '읽는 요일') +
    `<p class="note" id="bkPlanCalc" aria-live="polite"></p>`, '계획 저장', 'bookPlan', {
    onMount: d => {
      const f = d.querySelector('form'); f.dataset.id = b.id;
      const goalWrap = d.querySelector('#bkGoalWrap'), perWrap = d.querySelector('#bkPerWrap'), unitEl = d.querySelector('#bkPerUnit'), calc = d.querySelector('#bkPlanCalc');
      const upd = () => {
        const m = f.elements.mode.value;
        if (m === 'free') { goalWrap.style.display = 'none'; perWrap.style.display = 'none'; calc.textContent = '자유독서로 두면 시간표에 따로 담지 않아요.'; return; }
        goalWrap.style.display = m === 'goal' ? '' : 'none';
        perWrap.style.display = m === 'goal' ? 'none' : '';
        unitEl.textContent = m === 'chapters' ? '장' : m === 'minutes' ? '분' : '쪽';
        try {
          const days = [...f.querySelectorAll('[name=days]:checked')].map(x => Number(x.value));
          const spec = bookPlanSpec(b, { mode: m, start: f.elements.start.value, goal: f.elements.goal.value, perDay: Number(f.elements.perDay.value) || 1, days });
          if (!spec.list.length) { calc.textContent = '이 설정으로는 배정할 날이 없어요.'; return; }
          calc.textContent = `${spec.list.length}일 배정 · 마지막 ${fmtMD(spec.list[spec.list.length - 1].date)} · 시간표와 오늘의 학습에 함께 보여요.`;
        } catch (e) { calc.textContent = e.message; }
      };
      f.addEventListener('change', upd); f.addEventListener('input', upd); upd();
    }
  });
}
FORMS.bookPlan = f => runForm(f, async (fd) => {
  const b = bookOf(f.dataset.id); need(b, '책을 찾지 못했어요.');
  const plan = { mode: val(fd, 'mode') || 'free', start: val(fd, 'start') || TODAY(), goal: val(fd, 'goal'), perDay: num(fd, 'perDay') || 1, days: fd.getAll('days').map(Number) };
  const r = applyBookPlan(b, plan);
  toast(r.plan.mode === 'free' ? '자유독서로 두었어요.' : r.list.length ? `${r.list.length}일치 독서 계획을 담았어요. 완료한 기록은 그대로예요.` : '계획을 저장했어요.');
  save();
});

function readSheet(b) {
  const pr = bookProgress(b);
  const chap = !!(b.plan && b.plan.mode === 'chapters' && b.chapters > 0);
  const cap = chap ? b.chapters : (b.pages || 9999);
  formSheet('오늘 읽은 데까지',
    `<p class="muted" style="font-size:13px">${E(b.title)} · ${pr.total ? `지금 ${pr.done}/${pr.total}${pr.unit}` : '쪽수 미입력'}</p>` +
    (chap
      ? fld('마지막으로 읽은 장', 'lastChapter', b.lastChapter || '', 'number', `min="1" max="${cap}" step="1"`)
      : fld('마지막으로 읽은 쪽', 'lastPage', b.lastPage || '', 'number', `min="1" max="${cap}" step="1"`)) +
    fld('오늘 읽은 시간 (분, 선택)', 'minutes', '', 'number', 'min="1" max="600" step="1"') +
    `<p class="note">${pr.total ? '마지막 쪽(장)을 적으면 오늘 읽은 만큼이 책 진도와 시간표 학습에 함께 담겨요.' : '쪽수를 등록하면 진도가 함께 계산돼요.'}</p>`,
    '기록하기', 'bookRead', { onMount: d => { d.querySelector('form').dataset.id = b.id; } });
}
FORMS.bookRead = f => runForm(f, async (fd) => {
  const b = bookOf(f.dataset.id); need(b, '책을 찾지 못했어요.');
  const chap = !!(b.plan && b.plan.mode === 'chapters' && b.chapters > 0);
  const n = num(fd, chap ? 'lastChapter' : 'lastPage');
  need(n > 0, chap ? '마지막으로 읽은 장을 적어 주세요.' : '마지막으로 읽은 쪽을 적어 주세요.');
  const r = applyReading(b, chap ? { lastChapter: n ? n : null, minutes: num(fd, 'minutes') } : { lastPage: n ? n : null, minutes: num(fd, 'minutes') });
  if (r.finished) toast(`『${b.title}』 완독! 성장기록에 한 번만 남겼어요.`);
  else if (r.gained > 0) toast(`${r.gained}${bookUnit(b)} 읽었어요. 수고했어요!`);
  else toast('이미 기록한 만큼이에요. 지난번보다 뒤쪽으로 적어 주세요.');
  save();
});

function bookDetailSheet(b) {
  if (!b) return;
  const pr = bookProgress(b), c = bookCourseOf(b);
  const bkGoal = bookProjectOf(b), gst = bkGoal ? goalStats(bkGoal) : null;
  openSheet(b.title, `<div class="bk-detail">
      <div class="bk-detail-cover"><span class="bk-ph">${E(b.title)}</span>${b.cover ? coverTag(b.cover, 'bk-img') : ''}</div>
      <div class="bk-detail-body">
        <div class="chips-row">${chip(b.status, b.status === '완독' ? 'sage' : b.status === '읽는 중' ? 'butter' : '')}${chip(b.child ? kidName(b.child) : '가족 공용', 'line')}${b.category ? chip(b.category, 'place') : ''}</div>
        <p class="muted" style="font-size:13px;margin-top:4px">${E([b.author, b.publisher, b.isbn ? 'ISBN ' + b.isbn : ''].filter(Boolean).join(' · ') || '저자·출판사 미입력')}</p>
        <p style="margin-top:8px;font-size:13px">${pr.total ? `<b>${pr.done} / ${pr.total}${pr.unit}</b> · ${pr.pct}%` : '쪽수 미입력'}</p>
        ${pr.total ? bar(pr.done, pr.total, b.status === '완독' ? 'sage' : 'butter') : ''}
        <p class="muted" style="font-size:12.5px;margin-top:6px">${E(bookPlanLine(b))}</p>
        ${bkGoal ? `<div class="bk-project-line"><span class="chip sage">📖 독서 프로젝트</span><b>${E(bkGoal.title)}</b><small>${gst ? `${gst.pct}%${gst.total ? ` · ${gst.done}/${gst.total}` : ''}` : ''}</small></div>` : ''}
      </div></div>
    ${b.memo ? `<p class="note" style="margin-top:10px">${E(b.memo)}</p>` : ''}
    <div class="pills" style="margin-top:14px">
      ${b.status !== '완독' ? btn('읽은 데까지 기록', 'bookRead', b.id, 'primary') : ''}
      ${isParent() ? btn(c ? '독서 계획 고치기' : '독서 계획 세우기', 'bookPlan', b.id, 'soft') : ''}
      ${b.status !== '완독' ? btn('완독으로', 'bookFinish', b.id, '') : btn('완독 취소', 'bookUnfinish', b.id, 'sm ghost')}
      ${btn(b.reviewNote ? '독후활동 고치기' : '독후활동 남기기', 'bookReview', b.id, '')}
    </div>
    <div class="pills">${isParent() && b.status !== '완독' ? btn(bkGoal ? '독서 프로젝트 고치기' : '독서 프로젝트 만들기', 'bookProject', b.id, 'sm soft') : ''}${c ? btn('배움 여정 보기', 'projectOpen', c.id, 'sm') : ''}${isParent() ? btn('책 고치기', 'bookForm', b.id, 'sm') : ''}${isParent() ? btn('책장에서 빼기', 'bookDelete', b.id, 'danger sm') : ''}</div>
    <p class="note" style="margin-top:12px">${E(b.finishNote && S.notes.some(n => n.id === b.finishNote) ? '성장기록에 완독 기록이 함께 남아 있어요.' : '완독으로 표시하면 성장기록에 이 책의 완독이 한 번만 남아요.')}</p>`);
}

function finishBookSheet(b) {
  const pr = bookProgress(b);
  formSheet('완독으로 표시할까요?',
    `<p class="muted" style="font-size:13px">${E(b.title)} · ${pr.total ? `${pr.done}/${pr.total}${pr.unit}` : '쪽수 미입력'}</p>` +
    fld('완독한 날', 'date', TODAY(), 'date', 'required') +
    areaF('한 줄 감상 (선택)', 'text', '') +
    `<p class="note">성장기록에 『${E(b.title)}』 완독이 한 번만 남아요. 같은 책을 다시 완독해도 기록이 늘어나지 않아요.</p>`,
    '완독!', 'bookFinish', { onMount: d => { d.querySelector('form').dataset.id = b.id; } });
}
FORMS.bookFinish = f => runForm(f, async (fd) => {
  const b = bookOf(f.dataset.id); need(b, '책을 찾지 못했어요.');
  const wasDone = b.status === '완독';
  finishBookRecord(b, { date: need(val(fd, 'date'), '완독한 날을 골라 주세요.'), text: val(fd, 'text') });
  toast(wasDone ? '완독 기록을 중복 없이 다시 정리했어요.' : `『${b.title}』 완독! 성장기록에 남겼어요.`);
  save();
});

function bookReviewSheet(b) {
  const note = b.reviewNote ? S.notes.find(n => n.id === b.reviewNote) : null;
  formSheet(note ? '독후활동 고치기' : '독후활동 남기기',
    `<p class="muted" style="font-size:13px">${E(b.title)}${b.author ? ' · ' + E(b.author) : ''}</p>` +
    fld('날짜', 'date', note ? note.date : TODAY(), 'date', 'required') +
    areaF('독후활동 (느낀 점, 기억나는 장면, 한 줄 평)', 'text', note ? note.text : '') +
    `<p class="note">독후활동은 성장기록에 책마다 하나로 남아요. 고쳐 쓸 수 있어요.</p>`,
    '성장기록에 남기기', 'bookReview', { onMount: d => { d.querySelector('form').dataset.id = b.id; } });
}
FORMS.bookReview = f => runForm(f, async (fd) => {
  const b = bookOf(f.dataset.id); need(b, '책을 찾지 못했어요.');
  const text = need(val(fd, 'text'), '독후활동 내용을 적어 주세요.');
  saveBookReview(b, { text, date: need(val(fd, 'date'), '날짜를 골라 주세요.') });
  toast('독후활동을 성장기록에 남겼어요.');
  save();
});

/* ---------- 2단계: 중간 목표 · 특별 보상 (배움 여정) ---------- */
function msFormSheet(id, editId) {
  const p = courseOf(id);
  if (!p) return;
  if (!isParent()) throw new Error('중간 목표는 부모님(자람교무실)만 고칠 수 있어요.');
  const { list, auto } = msOf(p);
  const old = editId ? list.find(m => String(m.id) === String(editId)) : null;
  const st = projectStats(p), unit = typeUnit(p), max = (p.finite && Number(p.total) > 0) ? Number(p.total) : 9999;
  formSheet(old ? '중간 목표 고치기' : '중간 목표 더하기',
    `<p class="muted" style="font-size:13px">${E(p.title)} · ${E(kidName(p.child))} · 지금 ${st.done} / ${st.total}${E(unit)}</p>` +
    fld('목표 이름', 'name', old ? old.name : '', 'text', 'maxlength="40" required placeholder="예: 1단원 끝내기"') +
    fld(`목표 분량 (${unit})`, 'at', old ? old.at : '', 'number', `min="1" max="${max}" step="1" required`) +
    areaF('메모 (선택)', 'memo', old ? old.memo : '') +
    `<p class="note">${auto ? '지금은 교재 분량으로 자동 만든 목표예요. 고치면 부모님이 정한 목표 목록으로 바뀌어요. ' : ''}아이 화면에서는 읽기만 해요.</p>` +
    (old ? `<div class="dialog-foot" style="justify-content:flex-start"><button type="button" class="danger sm" data-a="msDelete" data-id="${E(id + '|' + old.id)}">이 중간 목표 지우기</button></div>` : ''),
    old ? '저장' : '더하기', 'milestone', {
      onMount: d => { d.querySelector('form').dataset.id = id + '|' + (old ? old.id : ''); }
    });
}
function rewardFormSheet(id) {
  const p = courseOf(id);
  if (!p) return;
  if (!isParent()) throw new Error('특별 보상은 부모님(자람교무실)만 정할 수 있어요.');
  const rw = rewardOf(p);
  formSheet('특별 보상 정하기',
    `<p class="muted" style="font-size:13px">${E(p.title)} · ${E(kidName(p.child))}</p>` +
    `<fieldset><legend>보상 아이콘</legend><div class="reward-picks">${REWARD_ICONS.map(([k, n]) => `<label><input type="radio" name="icon" value="${E(k)}"${(rw ? rw.icon : 'rew-gift') === k ? ' checked' : ''}><span>${illusImg(k, 'illus-sm', n)}<small>${E(n)}</small></span></label>`).join('')}</div></fieldset>` +
    fld('보상 내용', 'text', rw ? rw.text : '', 'text', 'maxlength="80" placeholder="예: 가족 영화관 나들이, 원하는 책 한 권"') +
    `<p class="note">보상 문구는 이 배움 여정과 아이 화면에 보여요. 완주(100%)하면 특별 보상이 열려요. 내용을 비우고 저장하면 보상을 지워요.</p>`,
    '저장', 'reward', { onMount: d => { d.querySelector('form').dataset.id = id; } });
}

/* ---------- 3단계: 별 포인트 설정 · 소원함 보상 · 소원 신청 ---------- */
function pointCfgSheet() {
  if (!isParent()) throw new Error('별 포인트 지급량은 부모님(자람교무실)만 바꿀 수 있어요.');
  const c = pointCfg();
  formSheet('별 포인트 지급량',
    `<p class="muted" style="font-size:13px">학습과 배움 여정을 마쳤을 때 주는 별의 양이에요. 0을 넣으면 그 항목은 주지 않아요. 이미 받은 별은 그대로 남고, 바꾼 지급량은 다음에 받는 별부터 적용돼요.</p>` +
    `<div class="cols">${fld('학습 1개 완료', 'task', c.task, 'number', 'min="0" max="9999" step="1" required')}${fld('오늘 모두 완료 보너스', 'allToday', c.allToday, 'number', 'min="0" max="9999" step="1" required')}</div>` +
    `<div class="cols">${fld('프로젝트 25% 달성', 'p25', c.p25, 'number', 'min="0" max="9999" step="1" required')}${fld('프로젝트 50% 달성', 'p50', c.p50, 'number', 'min="0" max="9999" step="1" required')}</div>` +
    `<div class="cols">${fld('프로젝트 75% 달성', 'p75', c.p75, 'number', 'min="0" max="9999" step="1" required')}${fld('프로젝트 완주(100%)', 'p100', c.p100, 'number', 'min="0" max="9999" step="1" required')}</div>` +
    `<p class="note">기본값: 학습 5 · 모두 완료 10 · 25% 20 · 50% 30 · 75% 50 · 완주 100</p>`,
    '저장', 'pointCfg');
}
FORMS.pointCfg = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('별 포인트 지급량은 부모님(자람교무실)만 바꿀 수 있어요.');
  const cfg = {};
  POINT_KEYS.forEach(k => {
    const raw = val(fd, k);
    const n = Math.round(Number(raw));
    need(raw !== '' && Number.isFinite(n) && n >= 0 && n <= 9999, '지급량은 0~9999 사이 숫자로 적어 주세요.');
    cfg[k] = n;
  });
  S.pointCfg = cfg;
  S.stamp = Date.now();
  toast('별 포인트 지급량을 저장했어요.');
  save();
});
function wishFormSheet(id) {
  if (!isParent()) throw new Error('보상 항목은 부모님(자람교무실)만 정할 수 있어요.');
  const old = id ? (S.wishes || []).find(w => w.id === id) : null;
  const w = old || { title: '', cost: 20, icon: 'rew-gift' };
  formSheet(old ? '보상 고치기' : '보상 더하기',
    `<fieldset><legend>보상 아이콘</legend><div class="reward-picks">${REWARD_ICONS.map(([k, n]) => `<label><input type="radio" name="icon" value="${E(k)}"${w.icon === k ? ' checked' : ''}><span>${illusImg(k, 'illus-sm', n)}<small>${E(n)}</small></span></label>`).join('')}</div></fieldset>` +
    fld('보상 이름', 'title', w.title, 'text', 'maxlength="40" required placeholder="예: 가족 영화의 날"') +
    fld('필요한 별 포인트', 'cost', w.cost, 'number', 'min="1" max="9999" step="1" required') +
    `<p class="note">아이 화면 소원함에 이 보상이 보여요. 아이가 신청하면 부모님(자람교무실)이 승인한 뒤 별 포인트가 차감돼요.</p>` +
    (old ? `<div class="dialog-foot" style="justify-content:flex-start"><button type="button" class="danger sm" data-a="wishDelete" data-id="${E(old.id)}">이 보상 지우기</button></div>` : ''),
    old ? '저장' : '보상 추가', 'wish', { onMount: d => { if (old) d.querySelector('form').dataset.id = old.id; } });
}
FORMS.wish = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('보상 항목은 부모님(자람교무실)만 정할 수 있어요.');
  const title = need(val(fd, 'title'), '보상 이름을 적어 주세요.').slice(0, 40);
  const cost = Math.round(Number(val(fd, 'cost')));
  need(Number.isFinite(cost) && cost >= 1 && cost <= 9999, '필요한 별 포인트를 1~9999 사이로 적어 주세요.');
  const icon = REWARD_ICONS.some(x => x[0] === val(fd, 'icon')) ? val(fd, 'icon') : 'rew-gift';
  const old = f.dataset.id ? (S.wishes || []).find(w => w.id === f.dataset.id) : null;
  if (old) { Object.assign(old, { title, cost, icon, u: Date.now() }); toast('보상 항목을 고쳤어요.'); }
  else { S.wishes.push({ id: UID(), u: Date.now(), title, cost, icon }); toast('보상 항목을 더했어요.'); }
  save();
});
function wishAskSheet(id) {
  const w = (S.wishes || []).find(x => x.id === id);
  if (!w) return;
  if (!pointsOn()) { toast('지금은 별 포인트를 쓰지 않아요.'); return; }
  const child = isParent() ? (UI.homeChild || (S.kids[0] || {}).id || '') : UI.studentId;
  const k = kidOf(child);
  if (!k) { toast('아이를 먼저 골라 주세요.'); return; }
  const avail = pointAvailable(child);
  const ok = avail >= Number(w.cost);
  formSheet('소원 신청',
    `<p class="muted" style="font-size:13px">${E(k.name)} · ${E(w.title)}</p>` +
    `<div class="wish-ask-box">${illusImg(w.icon, 'illus-lg', w.title)}<div><b>${E(w.title)}</b><p class="muted">필요한 별 ${Number(w.cost) || 0}개 · 지금 쓸 수 있는 별 ${avail}개</p></div></div>` +
    (ok ? '' : `<p class="note">별이 ${Number(w.cost) - avail}개 더 모이면 신청할 수 있어요.</p>`) +
    areaF('부모님께 남길 말 (선택)', 'note', '') +
    `<p class="note">신청하면 부모님 승인을 기다려요. 승인되면 별 ${Number(w.cost) || 0}개가 차감되고, 반려하거나 신청을 취소하면 별은 그대로 남아요.</p>`,
    ok ? '소원 신청하기' : '별이 부족해요', 'wishAsk', {
      onMount: d => {
        const f = d.querySelector('form'); f.dataset.id = w.id; f.dataset.child = child;
        if (!ok) { const s = f.querySelector('[type=submit]'); if (s) s.disabled = true; }
      }
    });
}
FORMS.wishAsk = f => runForm(f, async (fd) => {
  if (!pointsOn()) throw new Error('지금은 별 포인트를 쓰지 않아요.');
  const w = (S.wishes || []).find(x => x.id === f.dataset.id);
  need(w, '보상 항목을 찾지 못했어요.');
  const child = f.dataset.child || (isParent() ? (UI.homeChild || (S.kids[0] || {}).id) : UI.studentId);
  need(kidOf(child), '아이를 먼저 골라 주세요.');
  const avail = pointAvailable(child);
  need(avail >= Number(w.cost), `쓸 수 있는 별이 ${Number(w.cost) - avail}개 부족해요.`);
  const dup = wishReqList().some(r => r.child === child && r.wishId === w.id && r.status === 'pending');
  need(!dup, '같은 소원은 이미 신청해서 부모님 결정을 기다리고 있어요.');
  S.wishReqs.push({
    id: UID(), u: Date.now(), child, wishId: w.id, title: w.title, cost: Number(w.cost) || 0, icon: w.icon || 'rew-gift',
    status: 'pending', charged: 0, memo: '', childNote: val(fd, 'note').slice(0, 300),
    requestedAt: Date.now(), decidedAt: 0, doneAt: 0
  });
  toast('소원을 신청했어요. 부모님 승인을 기다려요.');
  save();
});
function wishRejectSheet(id) {
  const r = wishReqList().find(x => x.id === id);
  if (!r) return;
  if (!isParent()) throw new Error('소원 승인·반려는 부모님(자람교무실)만 할 수 있어요.');
  formSheet('소원 반려하기',
    `<p class="muted" style="font-size:13px">${E(kidName(r.child))} · ${E(r.title)} · 별 ${Number(r.cost) || 0}개</p>` +
    areaF('사유 메모 (선택)', 'memo', r.memo || '') +
    `<p class="note">반려하면 신청에 묶여 있던 별은 그대로 아이가 쓸 수 있어요.</p>`,
    '반려하기', 'wishReject', { onMount: d => { d.querySelector('form').dataset.id = r.id; } });
}
FORMS.wishReject = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('소원 승인·반려는 부모님(자람교무실)만 할 수 있어요.');
  const r = wishReqList().find(x => x.id === f.dataset.id);
  need(r, '소원 신청을 찾지 못했어요.');
  need(r.status === 'pending', '이미 처리한 소원 신청이에요.');
  Object.assign(r, { status: 'rejected', charged: 0, memo: val(fd, 'memo').slice(0, 300), decidedAt: Date.now(), u: Date.now() });
  toast('소원 신청을 반려했어요. 별 포인트는 그대로 남아 있어요.');
  save();
});

/* ---------- 4단계: 이웃을 위한 나눔 · 나눔의 정원 · 독서 프로젝트 ---------- */
function shareItemFormSheet(id) {
  if (!isParent()) throw new Error('나눔 항목은 부모님(자람교무실)만 정할 수 있어요.');
  const old = id ? shareItemOf(id) : null;
  const it = old || { title: '', icon: 'share-heart', memo: '' };
  formSheet(old ? '나눔 항목 고치기' : '나눔 항목 더하기',
    `<fieldset><legend>나눔 그림</legend><div class="reward-picks">${SHARE_ICONS.map(([k, n]) => `<label><input type="radio" name="icon" value="${E(k)}"${(it.icon || 'share-heart') === k ? ' checked' : ''}><span>${illusImg(k, 'illus-sm', n)}<small>${E(n)}</small></span></label>`).join('')}</div></fieldset>` +
    fld('나눔 이름', 'title', it.title, 'text', 'maxlength="40" required placeholder="예: 어려운 이웃 돕기"') +
    fld('짧은 설명 (선택)', 'memo', it.memo || '', 'text', 'maxlength="80" placeholder="예: 따뜻한 마음을 전해요"') +
    (old ? `<div class="dialog-foot" style="justify-content:flex-start"><button type="button" class="danger sm" data-a="shareItemDelete" data-id="${E(old.id)}">이 나눔 항목 지우기</button></div>` : ''),
    old ? '저장' : '나눔 항목 추가', 'shareItem', { onMount: d => { if (old) d.querySelector('form').dataset.id = old.id; } });
}
FORMS.shareItem = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('나눔 항목은 부모님(자람교무실)만 정할 수 있어요.');
  const title = need(val(fd, 'title'), '나눔 이름을 적어 주세요.').slice(0, 40);
  const icon = SHARE_ICON_KEYS.includes(val(fd, 'icon')) ? val(fd, 'icon') : 'share-heart';
  const memo = val(fd, 'memo').slice(0, 80);
  const old = f.dataset.id ? shareItemOf(f.dataset.id) : null;
  if (old) { Object.assign(old, { title, icon, memo, u: Date.now() }); toast('나눔 항목을 고쳤어요.'); }
  else { S.shareItems.push({ id: UID(), u: Date.now(), title, icon, memo }); toast('나눔 항목을 더했어요.'); }
  save();
});
function shareCfgSheet() {
  if (!isParent()) throw new Error('기부 환산·월 한도는 부모님(자람교무실)만 바꿀 수 있어요.');
  const c = shareCfg();
  const preset = c.basisStars === 100 && [500, 1000, 2000].includes(c.basisKrw) ? String(c.basisKrw) : 'custom';
  formSheet('나눔 환산 · 월 한도',
    `<p class="muted" style="font-size:13px">아이가 나눔에 쓴 별 포인트를 실제 기부 금액으로 바꾸는 기준이에요.</p>` +
    `<fieldset><legend>별 ${E(c.basisStars)}개 기준 금액</legend><div class="checks">${[500, 1000, 2000].map(v => `<label><input type="radio" name="preset" value="${v}"${preset === String(v) ? ' checked' : ''}>${fmtNum(v)}원</label>`).join('')}<label><input type="radio" name="preset" value="custom"${preset === 'custom' ? ' checked' : ''}>직접 입력</label></div></fieldset>` +
    `<div class="cols">${fld('기준 별 포인트', 'basisStars', c.basisStars, 'number', 'min="1" max="10000" step="1" required')}<label id="shareCustomWrap">직접 입력 금액(원)<input type="number" name="customKrw" value="${E(preset === 'custom' ? c.basisKrw : '')}" min="1" max="1000000" step="10"></label></div>` +
    fld('월별 기부 한도 (원, 0 = 제한 없음)', 'monthlyLimit', c.monthlyLimit, 'number', 'min="0" max="100000000" step="100" required') +
    `<p class="note" id="shareCfgCalc" aria-live="polite"></p>`,
    '저장', 'shareCfg', { onMount: d => {
      const f = d.querySelector('form'); const calc = d.querySelector('#shareCfgCalc'); const cw = d.querySelector('#shareCustomWrap');
      const upd = () => {
        const p = f.elements.preset.value;
        cw.style.display = p === 'custom' ? '' : 'none';
        const krw = p === 'custom' ? Number(f.elements.customKrw.value) : Number(p);
        const stars = Number(f.elements.basisStars.value) || 1;
        calc.textContent = `예: 별 ${fmtNum(stars)}개 = ${fmtNum(krw)}원 · 별 50개는 약 ${fmtNum(Math.floor(50 * krw / Math.max(1, stars)))}원`;
      };
      f.addEventListener('input', upd); f.addEventListener('change', upd); upd();
    } });
}
FORMS.shareCfg = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('기부 환산·월 한도는 부모님(자람교무실)만 바꿀 수 있어요.');
  const stars = Math.round(Number(val(fd, 'basisStars')));
  const preset = val(fd, 'preset') || '500';
  const krw = Math.round(Number(preset === 'custom' ? val(fd, 'customKrw') : preset));
  const limit = Math.round(Number(val(fd, 'monthlyLimit')));
  need(Number.isFinite(stars) && stars >= 1 && stars <= 10000, '기준 별 포인트는 1~10000 사이로 적어 주세요.');
  need(Number.isFinite(krw) && krw >= 1 && krw <= 1000000, '환산 금액을 1~1,000,000원 사이로 적어 주세요.');
  need(Number.isFinite(limit) && limit >= 0 && limit <= 100000000, '월 한도는 0~100,000,000원 사이로 적어 주세요.');
  S.shareCfg = { basisStars: stars, basisKrw: krw, monthlyLimit: limit };
  S.stamp = Date.now();
  toast('나눔 환산과 월 한도를 저장했어요.');
  save();
});
function readCfgSheet() {
  if (!isParent()) throw new Error('독서 별 포인트는 부모님(자람교무실)만 바꿀 수 있어요.');
  const c = readCfg();
  formSheet('독서 별 포인트',
    `<p class="muted" style="font-size:13px">책 읽기를 마치면 주는 별이에요. 0을 넣으면 그 항목은 주지 않아요.</p>` +
    `<div class="cols">${fld('오늘 독서 완료 (책·날짜마다 한 번)', 'day', c.day, 'number', 'min="0" max="9999" step="1" required')}${fld('책 완독 (책마다 한 번)', 'finish', c.finish, 'number', 'min="0" max="9999" step="1" required')}</div>` +
    `<p class="note">같은 날 같은 책을 여러 번 기록해도 오늘 독서 별은 한 번만, 완독 별은 책마다 한 번만 쌓여요. 기본값은 오늘 독서 5 · 완독 30이에요.</p>`,
    '저장', 'readCfg');
}
FORMS.readCfg = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('독서 별 포인트는 부모님(자람교무실)만 바꿀 수 있어요.');
  const day = Math.round(Number(val(fd, 'day'))), finish = Math.round(Number(val(fd, 'finish')));
  need(Number.isFinite(day) && day >= 0 && day <= 9999 && Number.isFinite(finish) && finish >= 0 && finish <= 9999, '별 포인트는 0~9999 사이 숫자로 적어 주세요.');
  S.readCfg = { day, finish };
  S.stamp = Date.now();
  toast('독서 별 포인트를 저장했어요.');
  save();
});
function shareAskSheet(itemId) {
  const it = shareItemOf(itemId);
  if (!it) return;
  if (!pointsOn()) { toast('지금은 별 포인트를 쓰지 않아요.'); return; }
  const child = isParent() ? (UI.homeChild || (S.kids[0] || {}).id || '') : UI.studentId;
  const k = kidOf(child);
  if (!k) { toast('아이를 먼저 골라 주세요.'); return; }
  const c = shareCfg();
  const avail = pointAvailable(child);
  const restLimit = c.monthlyLimit ? Math.max(0, c.monthlyLimit - shareMonthCommitted(child)) : null;
  const canByLimit = restLimit === null || restLimit >= shareWon(1, c);
  const busy = shareReqList().some(r => r.child === child && r.itemId === it.id && (r.status === 'pending' || r.status === 'approved'));
  const ok = avail >= 1 && canByLimit && !busy;
  const def = Math.min(avail, c.basisStars) || 1;
  formSheet('나눔 신청',
    `<p class="muted" style="font-size:13px">${E(k.name)} · ${E(it.title)}</p>` +
    `<div class="wish-ask-box">${illusImg(shareArt(it), 'illus-lg', it.title)}<div><b>${E(it.title)}</b><p class="muted">쓸 수 있는 별 ${avail}개 · 별 ${fmtNum(c.basisStars)}개 = ${fmtNum(c.basisKrw)}원</p></div></div>` +
    (busy ? '<p class="note">같은 나눔 항목은 이미 신청해서 처리 중이에요.</p>' : '') +
    (avail < 1 ? '<p class="note">별 포인트가 모이면 신청할 수 있어요.</p>' : '') +
    (restLimit !== null ? `<p class="note">이번 달 남은 나눔 한도는 ${fmtNum(restLimit)}원이에요.</p>` : '') +
    fld('사용할 별 포인트', 'stars', def, 'number', `min="1" max="${Math.max(1, avail)}" step="1" required`) +
    `<p class="note" id="shareAskCalc" aria-live="polite"></p>` +
    areaF('나눔에 담고 싶은 마음 (선택)', 'note', '') +
    `<p class="note">신청하면 부모님 승인을 기다려요. 승인 전까지는 쓴 별이 묶여 있고, 반려하거나 취소하면 바로 풀려요.</p>`,
    ok ? '부모님께 승인 요청' : (busy ? '이미 신청했어요' : '지금은 신청할 수 없어요'), 'shareAsk', {
      onMount: d => {
        const f = d.querySelector('form'); f.dataset.id = it.id; f.dataset.child = child;
        if (!ok) { const s = f.querySelector('[type=submit]'); if (s) s.disabled = true; }
        const calc = d.querySelector('#shareAskCalc');
        const upd = () => {
          const n = Math.max(0, Math.round(Number(f.elements.stars.value) || 0));
          const won = shareWon(n, c);
          const over = restLimit !== null && won > restLimit;
          calc.textContent = `예상 기부 금액 ${fmtNum(won)}원${over ? ` · 이번 달 남은 한도(${fmtNum(restLimit)}원)를 넘어요` : restLimit !== null ? ` · 신청 뒤 남은 한도 ${fmtNum(Math.max(0, restLimit - won))}원` : ''}`;
          calc.style.color = over ? '#B0543E' : '';
        };
        f.addEventListener('input', upd); upd();
      }
    });
}
FORMS.shareAsk = f => runForm(f, async (fd) => {
  if (!pointsOn()) throw new Error('지금은 별 포인트를 쓰지 않아요.');
  const it = shareItemOf(f.dataset.id);
  need(it, '나눔 항목을 찾지 못했어요.');
  const child = f.dataset.child || (isParent() ? (UI.homeChild || (S.kids[0] || {}).id) : UI.studentId);
  need(kidOf(child), '아이를 먼저 골라 주세요.');
  const stars = Math.round(Number(val(fd, 'stars')));
  need(Number.isFinite(stars) && stars >= 1, '사용할 별 포인트를 1개 이상 적어 주세요.');
  const avail = pointAvailable(child);
  need(stars <= avail, `쓸 수 있는 별이 ${stars - avail}개 부족해요. 지금 쓸 수 있는 별은 ${avail}개예요.`);
  const dup = shareReqList().some(r => r.child === child && r.itemId === it.id && (r.status === 'pending' || r.status === 'approved'));
  need(!dup, '같은 나눔 항목은 이미 신청해서 처리 중이에요.');
  const c = shareCfg();
  const estWon = shareWon(stars, c);
  need(estWon > 0, '환산하면 1원이 안 돼요. 별을 조금 더 담아 주세요.');
  if (c.monthlyLimit > 0) {
    const committed = shareMonthCommitted(child);
    need(committed + estWon <= c.monthlyLimit, `이번 달 나눔 한도(${fmtNum(c.monthlyLimit)}원)를 넘어 신청할 수 없어요. 남은 한도는 ${fmtNum(Math.max(0, c.monthlyLimit - committed))}원이에요.`);
  }
  S.shareReqs.push({
    id: UID(), u: Date.now(), child, itemId: it.id, itemTitle: it.title, icon: shareArt(it),
    stars, estWon, actualWon: 0, status: 'pending', charged: 0,
    childNote: val(fd, 'note').slice(0, 300), org: '', purpose: '', memo: '', realDate: '',
    requestedAt: Date.now(), decidedAt: 0, approvedAt: 0, doneAt: 0
  });
  toast('나눔을 신청했어요. 부모님 승인을 기다려요.');
  save();
});
function shareRejectSheet(id) {
  const r = shareReqOf(id);
  if (!r) return;
  if (!isParent()) throw new Error('나눔 승인·반려는 부모님(자람교무실)만 할 수 있어요.');
  formSheet('나눔 신청 반려하기',
    `<p class="muted" style="font-size:13px">${E(kidName(r.child))} · ${E(r.itemTitle)} · ★ ${Number(r.stars) || 0}개</p>` +
    areaF('사유 메모 (선택)', 'memo', '') +
    `<p class="note">반려하면 신청에 묶여 있던 별은 바로 아이가 쓸 수 있어요.</p>`,
    '반려하기', 'shareReject', { onMount: d => { d.querySelector('form').dataset.id = r.id; } });
}
FORMS.shareReject = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('나눔 승인·반려는 부모님(자람교무실)만 할 수 있어요.');
  const r = shareReqOf(f.dataset.id);
  need(r, '나눔 신청을 찾지 못했어요.');
  need(r.status === 'pending', '이미 처리한 나눔 신청이에요.');
  Object.assign(r, { status: 'rejected', charged: 0, memo: val(fd, 'memo').slice(0, 300), decidedAt: Date.now(), u: Date.now() });
  toast('나눔 신청을 반려했어요. 묶여 있던 별 포인트는 바로 풀려요.');
  save();
});
function shareDoneSheet(id) {
  const r = shareReqOf(id);
  if (!r) return;
  if (!isParent()) throw new Error('실제 기부 완료 기록은 부모님(자람교무실)만 할 수 있어요.');
  if (r.status !== 'approved') { toast('승인한 나눔만 실제 기부 완료로 기록할 수 있어요.'); return; }
  formSheet('실제 기부 완료 기록',
    `<p class="muted" style="font-size:13px">${E(kidName(r.child))} · ${E(r.itemTitle)} · ★ ${Number(r.stars) || 0}개 · 예상 ${fmtNum(r.estWon)}원</p>` +
    fld('기부처', 'org', '', 'text', 'maxlength="120" required placeholder="예: 나주시 사회복지공동모금회"') +
    fld('기부 목적', 'purpose', r.itemTitle, 'text', 'maxlength="200" required') +
    `<div class="cols">${fld('실제 기부 날짜', 'realDate', TODAY(), 'date', 'required')}${fld('실제 기부 금액 (원)', 'actualWon', r.estWon, 'number', 'min="0" max="100000000" step="10"')}</div>` +
    areaF('나눔 활동 메모', 'memo', '') +
    `<p class="note">기록하면 상태가 ‘실제 기부 완료’로 바뀌고, 누적 기부 금액과 나눔의 정원에 반영돼요.</p>`,
    '실제 기부 완료로 기록', 'shareDone', { onMount: d => { d.querySelector('form').dataset.id = r.id; } });
}
FORMS.shareDone = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('실제 기부 완료 기록은 부모님(자람교무실)만 할 수 있어요.');
  const r = shareReqOf(f.dataset.id); need(r, '나눔 신청을 찾지 못했어요.');
  need(r.status === 'approved', '승인한 나눔만 실제 기부 완료로 기록할 수 있어요.');
  const org = need(val(fd, 'org'), '기부처를 적어 주세요.').slice(0, 120);
  const purpose = need(val(fd, 'purpose'), '기부 목적을 적어 주세요.').slice(0, 200);
  const realDate = need(val(fd, 'realDate'), '실제 기부 날짜를 골라 주세요.');
  const aw = Math.round(Number(val(fd, 'actualWon')));
  const actualWon = (Number.isFinite(aw) && aw > 0) ? aw : Number(r.estWon) || 0;
  Object.assign(r, { status: 'done', doneAt: Date.now(), decidedAt: r.decidedAt || Date.now(), realDate, org, purpose, memo: val(fd, 'memo').slice(0, 500), actualWon, charged: 1, u: Date.now() });
  toast(`『${r.itemTitle}』 실제 기부 완료를 기록했어요. 나눔의 정원에 꽃이 피었어요!`);
  save();
});
function bookProjectSheet(b) {
  if (!b) return;
  if (!isParent()) throw new Error('독서 프로젝트는 부모님(자람교무실)만 만들 수 있어요.');
  const old = bookProjectOf(b);
  const pr = bookProgress(b);
  const chap = !!(b.plan && b.plan.mode === 'chapters') || (!Number(b.pages) && Number(b.chapters) > 0);
  const total = chap ? Number(b.chapters) : Number(b.pages);
  const g = old || { title: `『${b.title}』 독서 프로젝트`, start: TODAY(), end: addD(TODAY(), 30), memo: '' };
  formSheet(old ? '독서 프로젝트 고치기' : '독서 프로젝트 만들기',
    `<p class="muted" style="font-size:13px">${E(b.title)} · ${pr.total ? `전체 ${pr.total}${pr.unit} · 지금 ${pr.done}${pr.unit}` : '쪽수 미입력'}</p>` +
    (!(total > 0) ? '<p class="note">책 정보에 전체 쪽수(또는 장 수)를 먼저 적어 주세요. 책 고치기에서 적을 수 있어요.</p>' : '') +
    fld('프로젝트 이름', 'title', g.title, 'text', 'maxlength="80" required') +
    `<div class="cols">${fld('시작일', 'start', g.start || TODAY(), 'date', 'required')}${fld('목표일', 'end', g.end || addD(TODAY(), 30), 'date', 'required')}</div>` +
    areaF('메모 (선택)', 'memo', g.memo || '') +
    `<p class="note">배움 여정에 독서 목표와 진행률이 함께 보이고, 책 읽기 교재가 이 목표에 이어져요.</p>`,
    old ? '저장' : '독서 프로젝트 만들기', 'bookProject', { onMount: d => { const f = d.querySelector('form'); f.dataset.id = b.id; if (!(total > 0)) { const s = f.querySelector('[type=submit]'); if (s) s.disabled = true; } } });
}
FORMS.bookProject = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('독서 프로젝트는 부모님(자람교무실)만 만들 수 있어요.');
  const b = bookOf(f.dataset.id); need(b, '책을 찾지 못했어요.');
  const title = need(val(fd, 'title'), '프로젝트 이름을 적어 주세요.').slice(0, 80);
  const start = need(val(fd, 'start'), '시작일을 골라 주세요.');
  const end = need(val(fd, 'end'), '목표일을 골라 주세요.');
  need(end >= start, '목표일은 시작일과 같거나 그 뒤로 골라 주세요.');
  ensureBookProject(b, { title, start, end, memo: val(fd, 'memo').slice(0, 300) });
  toast('독서 프로젝트를 만들었어요. 배움 여정에서 목표와 진행률을 볼 수 있어요.');
  save();
});

/* ---------- 교육 목표 ---------- */
function parentOnly(fn, msg) {
  if (!isParent()) { toast(msg || '교육 목표는 부모님(자람교무실)만 만들고 고칠 수 있어요.'); return; }
  fn();
}
function goalSelectOptions(child, current) {
  const list = S.goals.filter(g => !g.child || (!!child && g.child === child) || g.id === current);
  return [['', '목표 없이 등록']].concat(list.map(g => [g.id, `${g.title} · ${goalChildName(g)}`]));
}
function goalFormSheet(id, preset = {}) {
  const old = id ? goalOf(id) : null;
  const g = old || {
    child: preset.child !== undefined ? preset.child : (UI.filter || ''),
    kind: preset.kind || '연간 목표', title: preset.title || '', start: TODAY(), end: addD(TODAY(), 180), memo: '',
    ...preset
  };
  formSheet(old ? '교육 목표 고치기' : '교육 목표 더하기',
    selF('아이', 'child', people(true), g.child) +
    selF('구분', 'kind', GOAL_KINDS, goalKindOf(g)) +
    fld('목표 제목', 'title', g.title, 'text', 'maxlength="80" required placeholder="예: 2027학년도 중학교 준비"') +
    `<div class="cols">${fld('시작일', 'start', g.start, 'date', 'required')}${fld('목표일·시험일', 'end', g.end, 'date')}</div>` +
    areaF('목표 설명·메모 (선택)', 'memo', g.memo) +
    `<p class="note" id="goalCalc" aria-live="polite"></p>`,
    old ? '저장' : '목표 등록', 'goal', {
      onMount: d => {
        const f = d.querySelector('form'); if (old) f.dataset.id = old.id;
        const el = d.querySelector('#goalCalc');
        const upd = () => {
          const fd = new FormData(f);
          const start = val(fd, 'start'), end = val(fd, 'end');
          const label = GOAL_EXAM_KINDS.includes(val(fd, 'kind')) ? '시험일' : '목표일';
          if (!end) { el.textContent = '목표일을 비우면 D-day 없이 기간만 남겨 둘 수 있어요.'; return; }
          if (start && end < start) { el.textContent = '목표일은 시작일과 같거나 그 뒤로 골라 주세요.'; return; }
          const days = Math.round((parseD(end) - parseD(TODAY())) / 86400000);
          el.textContent = `${label} ${fmtKR(end)} · ${days > 0 ? 'D-' + days : days === 0 ? 'D-Day' : 'D+' + (-days)}`;
        };
        f.addEventListener('input', upd); f.addEventListener('change', upd); upd();
      }
    });
}
FORMS.goal = f => runForm(f, async (fd) => {
  const old = f.dataset.id ? goalOf(f.dataset.id) : null;
  const o = {
    child: val(fd, 'child'),
    kind: GOAL_KINDS.includes(val(fd, 'kind')) ? val(fd, 'kind') : '기타',
    title: need(val(fd, 'title'), '목표 제목을 적어 주세요.'),
    start: need(val(fd, 'start'), '시작일을 골라 주세요.'),
    end: val(fd, 'end'), memo: val(fd, 'memo')
  };
  if (o.end) need(o.end >= o.start, '목표일·시험일은 시작일과 같거나 그 뒤로 골라 주세요.');
  if (old) {
    Object.assign(old, o, { u: Date.now() });
    toast('교육 목표를 고쳤어요.');
    save();
    goalDetailSheet(old);
    return 'keep';
  }
  const g = { id: UID(), u: Date.now(), ...o };
  S.goals.push(g);
  toast('목표를 등록했어요. 이제 교재를 연결해 보세요.');
  save();
  goalDetailSheet(g);
  return 'keep';
});
function goalDetailSheet(g) {
  if (!g) return;
  const st = goalStats(g), d = goalDday(g), cs = goalCourses(g);
  const exs = S.exams.filter(e => e.goalId === g.id && mine(e.child)).slice().sort((a, b) => String(b.date).localeCompare(String(a.date)));
  const rows = cs.length ? cs.map(p => {
    const s = courseStats(p, g.end);
    return `<div class="row"><div style="flex:1">
      ${chip(p.subject, 'butter')}${chip(assignLabel(p))}${chip(p.status, p.status === '완료' ? 'sage' : p.status === '일시중단' ? 'pink' : '')}
      <b style="display:block;margin-top:2px">${E(p.title)}</b>
      <p class="muted">${E(`${s.done} / ${s.total}${s.unit}`)}${s.remain ? ` · 남은 ${s.remain}${s.unit}` : ' · 모두 마쳤어요'}</p>
      ${bar(s.done, s.total, s.pct >= 100 ? 'sage' : '')}
    </div>
    <div class="actions">${isParent() ? btn('연결 해제', 'goalUnlink', p.id + '|' + g.id, 'sm ghost') : ''}</div></div>`;
  }).join('') : emptyBox(isParent() ? '아직 연결된 교재·활동이 없어요. 아래에서 교재를 연결해 보세요.' : '아직 연결된 교재가 없어요.');
  openSheet(g.title, `<div class="goal-head"><span class="goal-kind">${E(goalKindOf(g))}</span>${chip(goalChildName(g), 'line')}<span class="goal-dday ${d.cls}">${E(d.text)}</span></div>
    <p class="muted" style="font-size:13px">${E([`${fmtKR(g.start)} 시작`, g.end ? `${goalDateLabel(g)} ${fmtKR(g.end)}` : '목표일 없음'].join(' · '))}</p>
    ${g.memo ? `<p class="note" style="margin-top:9px">${E(g.memo)}</p>` : ''}
    <div class="goal-foot" style="margin-top:12px"><small>목표 달성 진행률</small><b>${st.pct}%${st.total ? ` · ${st.done} / ${st.total}` : ''}</b></div>
    ${bar(st.done, st.total, st.pct >= 100 ? 'sage' : '')}
    <section class="section">${sectionHead(`연결된 교재·활동 ${cs.length}`)}<div class="card" style="box-shadow:none">${rows}</div></section>
    <section class="section">${sectionHead(`시험 결과 ${exs.length}`, isParent() ? btn('+ 시험 결과', 'examGoal', g.id, 'sm') : '')}
      <div class="card" style="box-shadow:none">${exs.length ? exs.map(e => `<div class="row"><div style="flex:1;min-width:0">
        ${chip(e.kind, 'butter')}${chip(kidName(e.child), 'line')}
        <b style="display:block;margin-top:2px">${E(e.title)}</b>
        <p class="muted">${E([fmtMD(e.date), examScoreText(e), e.wrongNums ? '오답 ' + e.wrongNums : ''].filter(Boolean).join(' · '))}</p>
      </div><div class="actions">${btn('자세히', 'examDetail', e.id, 'sm ghost')}</div></div>`).join('') : emptyBox(isParent() ? '이 목표의 시험 결과를 남겨 진행을 함께 볼 수 있어요.' : '아직 시험 결과가 없어요.')}</div></section>
    ${isParent() ? `<div class="pills">${btn('+ 기존 교재 연결', 'goalLink', g.id, 'primary')}${btn('+ 새 교재 만들기', 'goalNewCourse', g.id, 'soft')}${btn('목표 고치기', 'goalForm', g.id)}</div>
    <div class="pills">${btn('이 목표 복제', 'goalCopy', g.id, '')}${btn('목표 삭제', 'goalDelete', g.id, 'danger sm')}</div>`
      : `<p class="note" style="margin-top:12px">목표 추가·수정·삭제·복제는 부모님(자람교무실)만 할 수 있어요. 오늘의 학습을 체크하면 진행률이 올라가요.</p>`}`);
}
function goalLinkSheet(g) {
  if (!g) return;
  const list = S.courses.filter(p => goalCourseFits(g, p))
    .sort((a, b) => (a.goalId === g.id ? 0 : 1) - (b.goalId === g.id ? 0 : 1) || String(a.subject).localeCompare(String(b.subject)) || String(a.title).localeCompare(String(b.title)));
  const rows = list.map(p => {
    const other = p.goalId && p.goalId !== g.id ? goalOf(p.goalId) : null;
    return `<label class="goal-pick"><input type="checkbox" name="courses" value="${E(p.id)}" ${p.goalId === g.id ? 'checked' : ''}>
      <span><b>${E(p.title)}</b><small>${E([kidName(p.child), p.subject, p.type, other ? `지금 「${other.title}」 목표` : ''].filter(Boolean).join(' · '))}</small></span></label>`;
  }).join('');
  openSheet('교재·활동 연결', `<p class="muted" style="font-size:13px">${E(g.title)} · 목표에 묶을 교재를 골라 주세요. 여러 개를 한 번에 골라도 돼요.</p>
    <form data-form="goalLink" novalidate style="margin-top:10px">
      ${list.length ? `<div class="goal-picks">${rows}</div>` : `<p class="note">이 목표에 연결할 수 있는 교재가 없어요. 먼저 교재를 등록해 주세요.</p>`}
      <p class="form-err" role="alert"></p>
      <div class="dialog-foot"><button type="button" data-a="close">취소</button><button type="submit" class="primary"${list.length ? '' : ' disabled'}>연결 저장</button></div>
    </form>`, { onMount: d => { d.querySelector('form').dataset.id = g.id; } });
}
FORMS.goalLink = f => runForm(f, async (fd) => {
  const g = goalOf(f.dataset.id); need(g, '목표를 찾지 못했어요.');
  const picked = new Set(fd.getAll('courses'));
  S.courses.filter(p => goalCourseFits(g, p)).forEach(p => {
    const was = p.goalId === g.id, now = picked.has(p.id);
    if (now && !was) { p.goalId = g.id; p.u = Date.now(); }
    else if (!now && was) { p.goalId = ''; p.u = Date.now(); }
  });
  toast(`목표에 교재 ${picked.size}개를 연결했어요.`);
  save();
  goalDetailSheet(g);
  return 'keep';
});
function goalCopySheet(g) {
  if (!g) return;
  const span = Math.max(1, g.end && g.end > g.start ? Math.round((parseD(g.end) - parseD(g.start)) / 86400000) : 90);
  formSheet('이 목표 복제',
    `<p class="muted" style="font-size:13px">「${E(g.title)}」의 교재 ${goalCourses(g).length}개 구성을 그대로 복제해요. 학습 완료 기록은 복사하지 않고 새 일정으로 깨끗하게 시작해요.</p>` +
    selF('대상 아이', 'child', people(true), g.child) +
    fld('새 목표 제목', 'title', `${g.title} (복제)`, 'text', 'maxlength="80" required') +
    `<div class="cols">${fld('새 시작일', 'start', TODAY(), 'date', 'required')}${fld('새 목표일·시험일', 'end', addD(TODAY(), span), 'date')}</div>` +
    `<p class="note" id="copyCalc" aria-live="polite"></p>`,
    '이 목표 복제', 'goalCopy', {
      onMount: d => {
        const f = d.querySelector('form'); f.dataset.id = g.id;
        const el = d.querySelector('#copyCalc');
        const upd = () => {
          const fd = new FormData(f);
          const s = val(fd, 'start'), e = val(fd, 'end');
          if (s && e && e < s) { el.textContent = '새 목표일은 시작일과 같거나 그 뒤로 골라 주세요.'; return; }
          const fin = goalCourses(g).filter(p => p.finite).length;
          el.textContent = `교재 ${goalCourses(g).length}개를 새 일정으로 다시 배정해요.${fin ? ` 분량이 있는 교재 ${fin}개는 새 목표일까지 나눠요.` : ''} 학습 완료 기록은 복사하지 않아요.`;
        };
        f.addEventListener('input', upd); f.addEventListener('change', upd); upd();
      }
    });
}
FORMS.goalCopy = f => runForm(f, async (fd) => {
  const g = goalOf(f.dataset.id); need(g, '목표를 찾지 못했어요.');
  const start = need(val(fd, 'start'), '새 시작일을 골라 주세요.');
  const end = val(fd, 'end');
  if (end) need(end >= start, '새 목표일은 시작일과 같거나 그 뒤로 골라 주세요.');
  const child = val(fd, 'child'), title = need(val(fd, 'title'), '새 목표 제목을 적어 주세요.');
  const plans = [];
  for (const p of goalCourses(g)) {
    const c = {
      ...p, id: UID(), u: Date.now(), goalId: '', child, start, end: p.finite ? end : '', initial: 0,
      status: '진행 중', generated: '', bookId: '',
      cover: p.cover && String(p.cover).startsWith('p:') ? p.cover : ''
    };
    const list = c.finite ? planTasks(c, start, end || addD(start, 1100)) : planTasks(c, start, addD(start, 55));
    if (c.finite && Number(c.total) > 0 && !list.length) throw new Error(`「${p.title}」을(를) 새 기간에 배정할 학습일이 없어요. 목표일을 더 넓혀 주세요.`);
    if (!c.finite) c.generated = addD(start, 55);
    plans.push({ c, list });
  }
  const ng = { id: UID(), u: Date.now(), child, title, kind: goalKindOf(g), start, end, memo: g.memo || '' };
  S.goals.push(ng);
  plans.forEach(({ c, list }) => { c.goalId = ng.id; S.courses.push(c); pushTasks(c, list); });
  toast(`목표와 교재 ${plans.length}개를 새 일정으로 복제했어요.`);
  save();
  goalDetailSheet(ng);
  return 'keep';
});
/* 목표 템플릿 — 목표와 기본 교재 묶음을 한 번에 만들고 바로 고쳐 쓸 수 있다 */
function goalTemplateSheet() {
  const tpls = goalTemplates();
  const t0 = tpls[0];
  const courseHtml = t => {
    let phase = null;
    return t.courses.map((c, i) => {
      const unit = unitOf({ type: c.type });
      const head = c.phase && c.phase !== phase ? `<div class="goal-tpl-phase">${E(c.phase)}</div>` : '';
      phase = c.phase || phase;
      const book = c.book ? `<label class="goal-tpl-book"><input type="checkbox" name="bk${i}" value="1" checked> 자람책장에도 책으로 등록</label>` : '';
      return head + `<div class="goal-tpl-row">
      <input type="checkbox" name="pick" value="${i}" checked aria-label="${E(c.title)}">
      <span><b>${E(c.title)}</b><small>${E([c.subject, c.type, c.total ? `${c.total}${unit}` : '분량 없이'].join(' · '))}</small><em>${E(tplWhen(c))}</em>${book}</span>
      <input type="number" name="total${i}" value="${E(c.total || '')}" min="0" max="10000" step="1" aria-label="${E(c.title)} 전체 분량">
    </div>`;
    }).join('');
  };
  formSheet('목표 템플릿으로 시작',
    `<p class="muted" style="font-size:13px">템플릿을 고르면 목표와 기본 교재 묶음이 생겨요. 지금 바로 고쳐 쓸 수 있어요.</p>` +
    selF('템플릿', 'tplKey', tpls.map(t => [t.key, t.name]), t0.key) +
    selF('아이', 'child', people(true), UI.filter || '') +
    `<div class="cols">${selF('학년 과정', 'level', ['초졸', '중졸'], '초졸')}${fld('시작일', 'start', TODAY(), 'date', 'required')}</div>` +
    fld('목표 제목', 'title', t0.title('초졸'), 'text', 'maxlength="80" required') +
    fld('목표일·시험일', 'end', tplEnd(t0, TODAY()), 'date', 'required') +
    `<input type="hidden" name="kind" value="${E(t0.kind)}">
    <div class="goal-tpl" id="tplCourses">${courseHtml(t0)}</div>` +
    areaF('목표 설명·메모 (선택)', 'memo', t0.memo || '') +
    `<p class="note" id="tplCalc" aria-live="polite"></p>`,
    '목표와 교재 만들기', 'goalTemplate', {
      onMount: d => {
        const f = d.querySelector('form');
        const box = d.querySelector('#tplCourses'), el = d.querySelector('#tplCalc');
        const sync = (fresh) => {
          const t = goalTemplateOf(f.elements.tplKey.value);
          f.elements.kind.value = t.kind;
          f.elements.level.closest('label').style.display = t.levels ? '' : 'none';
          if (fresh) {
            const start = f.elements.start.value || TODAY();
            f.elements.title.value = t.title(t.levels ? f.elements.level.value : '');
            f.elements.end.value = tplEnd(t, start);
            f.elements.memo.value = t.memo || '';
            box.innerHTML = courseHtml(t);
          }
          const start = f.elements.start.value || TODAY(), end = f.elements.end.value || start;
          const picks = [...box.querySelectorAll('input[name=pick]')];
          /* 템플릿을 바꾸는 중에는 예전 줄이 잠깐 남아 있을 수 있어, 그 템플릿에 있는 교재만 센다 */
          const on = picks.filter(x => x.checked && t.courses[Number(x.value)]);
          const fit = on.filter(x => tplRange(t.courses[Number(x.value)], start, end));
          const out = on.length - fit.length;
          el.textContent = `${t.name} · 교재 ${fit.length}개를 목표일에 맞춰 배정해요.`
            + (out ? ` 시작일이 지나 이번 목표에 넣지 않는 교재 ${out}개가 있어요.` : '')
            + ' 필요하면 만든 뒤 교재를 고쳐 주세요.';
        };
        f.elements.tplKey.addEventListener('change', () => sync(true));
        f.elements.level.addEventListener('change', () => sync(true));
        f.addEventListener('change', () => sync(false));
        f.addEventListener('input', () => sync(false));
        sync(true);
      }
    });
}
/* 템플릿의 기본 목표일 — 템플릿에 정한 학사일(goalEnd)을 먼저 쓰고, 없으면 기간(span)만큼 */
function tplEnd(t, start) {
  const lim = addD(start, 1100);
  const end = (t.goalEnd && t.goalEnd >= start) ? t.goalEnd : addD(start, t.span || 60);
  return end <= lim ? end : lim;
}
FORMS.goalTemplate = f => runForm(f, async (fd) => {
  const t = goalTemplateOf(val(fd, 'tplKey'));
  const start = need(val(fd, 'start'), '시작일을 골라 주세요.');
  const end = need(val(fd, 'end'), '목표일·시험일을 골라 주세요.');
  need(end >= start, '목표일은 시작일과 같거나 그 뒤로 골라 주세요.');
  need(end <= addD(start, 1100), '목표일은 시작일 이후 3년 안으로 골라 주세요.');
  const child = val(fd, 'child');
  const level = t.levels ? val(fd, 'level') : '';
  const g = {
    id: UID(), u: Date.now(), child, kind: GOAL_KINDS.includes(t.kind) ? t.kind : '기타',
    title: need(val(fd, 'title'), '목표 제목을 적어 주세요.'), start, end,
    memo: val(fd, 'memo') || (level ? `${level} 과정` : '')
  };
  const picks = fd.getAll('pick').map(Number);
  need(picks.length, '만들 교재를 하나 이상 골라 주세요.');
  const plans = [];
  picks.forEach(i => {
    const spec = t.courses[i];
    if (!spec) return;
    /* 템플릿에 정한 시기를 목표 기간 안으로 잘라 쓴다. 이미 지난 시기(예: 학기가 지난 뒤 겨울방학 교재)는 건너뛴다 */
    const range = tplRange(spec, start, end);
    if (!range) return;
    const [cs, ce] = range;
    const total = Math.max(0, Number(fd.get('total' + i)) || 0);
    const assign = ASSIGN_KEYS.includes(spec.assign) ? spec.assign : (total > 0 ? 'goal' : 'free');
    const c = {
      id: UID(), u: Date.now(), goalId: g.id, child, type: spec.type, subject: spec.subject, title: spec.title,
      status: '진행 중', start: cs, end: ce, initial: 0, total,
      daily: Math.max(1, Number(spec.daily) || 1), weekly: Math.max(1, Number(spec.weekly) || 1),
      minutes: Math.max(0, Number(spec.minutes) || 0), memo: spec.memo || '',
      days: (Array.isArray(spec.days) && spec.days.length ? spec.days : S.days).slice(),
      link: '', cover: '', places: ['가정'], generated: '', time: '', endTime: '', order: 0,
      assign, finite: false, bookId: ''
    };
    c.finite = ['goal', 'weekly', 'unit'].includes(assign) || (assign === 'daily' && c.total > 0);
    if (['goal', 'weekly', 'unit'].includes(assign)) need(c.total >= 1, `「${spec.title}」 전체 분량을 1 이상으로 적어 주세요.`);
    if (!c.finite) { c.end = ''; c.total = 0; }
    const list = c.finite ? planTasks(c, cs, ce) : planTasks(c, cs, ce <= addD(cs, 55) ? ce : addD(cs, 55));
    if (!list.length) throw new Error(`「${spec.title}」을(를) 배정할 학습일이 없어요. 기간이나 학습 요일을 넓혀 주세요.`);
    if (!c.finite) c.generated = list[list.length - 1].date;
    plans.push({ c, list, spec, i });
  });
  need(plans.length, '이 기간에 배정할 교재가 없어요. 시작일을 앞당기거나 목표일을 늘려 주세요.');
  S.goals.push(g);
  const books = [];
  plans.forEach(({ c, list, spec, i }) => {
    S.courses.push(c);
    pushTasks(c, list);
    if (spec.book && fd.get('bk' + i)) books.push(tplBookLink(c, spec.book, child));
  });
  toast(`${t.name} 템플릿으로 목표와 교재 ${plans.length}개${books.length ? `, 책장에 책 ${books.length}권` : ''}을 만들었어요.`);
  save();
  goalDetailSheet(g);
  return 'keep';
});

/* ---------- 학습 평가 — 채점 요청·채점·복습 ---------- */
function gradeAskSheet(t) {
  if (!t) return;
  const p = courseOf(t.course);
  formSheet('채점 요청',
    `<p class="muted" style="font-size:13px">${E(taskTitle(t))} · ${E(fmtMD(t.date))}${p ? ' · ' + E(p.subject) : ''}</p>` +
    fld('전체 문제 수 (선택)', 'totalQ', t.totalQ || '', 'number', 'min="1" max="1000" step="1" inputmode="numeric" placeholder="예: 20"') +
    areaF('부모님께 남길 말 (선택)', 'note', '') +
    `<p class="note">채점을 요청하면 자람교무실의 채점 대기 목록에 바로 보여요. 정답 수는 부모님이 채점하면서 적어 주세요.</p>`,
    '채점 요청 보내기', 'gradeAsk', { onMount: d => { d.querySelector('form').dataset.id = t.id; } });
}
FORMS.gradeAsk = f => runForm(f, async (fd) => {
  const t = S.tasks.find(x => x.id === f.dataset.id); need(t, '학습을 찾지 못했어요.');
  need(!t.reviewOf, '복습은 채점 요청 없이 바로 기록해요.');
  const q = num(fd, 'totalQ');
  if (q) need(q >= 1, '전체 문제 수를 1 이상으로 적어 주세요.');
  requestGrade(t, { totalQ: q || t.totalQ, note: val(fd, 'note') });
  toast('자람교무실에 채점을 요청했어요.');
  save();
});

/* 복습 배정 칸 — '배정 안 함 / 오답이 있을 때만 / 항상'과 복습 방식(내일·1·3·7일·직접)을 서로 맞춰 준다 */
function wireReviewFields(d) {
  const f = d.querySelector('form'); if (!f) return;
  const whenSel = f.elements.reviewWhen, modeSel = f.elements.reviewMode;
  const box = d.querySelector('#revCustom'), hint = d.querySelector('#reviewHint');
  if (!whenSel || !modeSel) return;
  const paint = () => {
    const when = whenSel.value, mode = modeSel.value;
    const show = when !== 'none';
    const modeLabel = modeSel.closest('label');
    if (modeLabel) modeLabel.style.display = show ? '' : 'none';
    if (box) box.style.display = show && mode === 'custom' ? '' : 'none';
    if (hint) hint.textContent = !show ? '복습 일정을 배정하지 않아요.'
      : when === 'auto' ? '오답 번호가 있을 때만 복습을 배정해요.'
        : '오답이 없어도 복습을 배정해요.';
  };
  f.addEventListener('change', paint);
  paint();
}
function wireGradeSheet(d) {
  const f = d.querySelector('form'); if (!f) return;
  const pct = d.querySelector('#gradePct');
  const paint = () => {
    if (!pct) return;
    const c = Number(f.elements.correct.value) || 0, n = Number(f.elements.totalQ.value) || 0;
    pct.textContent = n > 0 ? `정답률 ${pctOf(c, n)}% · ${c} / ${n}문제` : '전체 문제 수를 적으면 정답률을 바로 계산해요.';
  };
  ['correct', 'totalQ'].forEach(n => f.elements[n] && f.elements[n].addEventListener('input', paint));
  paint();
  wireReviewFields(d);
}
function gradeFormSheet(t) {
  if (!t) return;
  const p = courseOf(t.course);
  const graded = t.gradeStatus === 'done';
  const plan = t.reviewPlan || null;
  const planDates = (plan && Array.isArray(plan.dates) && plan.dates.length) ? plan.dates : [addD(TODAY(), 1), addD(TODAY(), 3), addD(TODAY(), 7)];
  formSheet(graded ? '채점 기록 고치기' : '채점하기',
    `<p class="muted" style="font-size:13px">${E(kidName(t.child))} · ${E(taskTitle(t))} · ${E(fmtMD(t.date))}${p ? ' · 계획 ' + E(descOf(t) || '-') : ''}</p>` +
    `<div class="cols">${fld('정답 수', 'correct', graded ? t.correct : '', 'number', 'min="0" max="1000" step="1" inputmode="numeric" required')}${fld('전체 문제 수', 'totalQ', graded ? t.totalQ : (t.totalQ || ''), 'number', 'min="1" max="1000" step="1" inputmode="numeric" required')}</div>` +
    `<p class="note" id="gradePct" aria-live="polite"></p>` +
    fld('오답 번호 (쉼표로 구분)', 'wrongNums', graded ? t.wrongNums : '', 'text', 'placeholder="예: 3, 7, 12" inputmode="numeric"') +
    picF('오답 사진 (선택)') +
    (t.gradePhoto ? `<div>${photoTag(t.gradePhoto, 'shot', '오답 사진')}</div>` : '') +
    areaF('부모 피드백 (격려·보완점)', 'feedback', graded ? t.feedback : '') +
    `<fieldset><legend>복습 일정</legend>
      ${selF('배정', 'reviewWhen', REVIEW_WHEN, (plan && plan.when) || 'auto')}
      ${selF('복습 방식', 'reviewMode', REVIEW_MODES, (plan && plan.mode) || 'spaced')}
      <div id="revCustom" style="display:grid;gap:8px;margin-top:8px">
        <div class="cols">${fld('1차 복습', 'revDate1', planDates[0] || addD(TODAY(), 1), 'date')}${fld('2차 복습 (선택)', 'revDate2', planDates[1] || addD(TODAY(), 3), 'date')}</div>
        ${fld('3차 복습 (선택)', 'revDate3', planDates[2] || '', 'date')}
      </div>
      <small class="muted" id="reviewHint"></small></fieldset>` +
    `<p class="note">복습은 그 아이의 오늘의 학습과 시간표에 원본 교재명·오답 번호와 함께 자동으로 들어가요.</p>` +
    (graded ? `<div class="dialog-foot" style="justify-content:flex-start"><button type="button" class="danger sm" data-a="gradeClear" data-id="${E(t.id)}">채점 기록 지우기</button></div>` : ''),
    graded ? '채점 기록 저장' : '채점 완료', 'grade', {
      onMount: d => { d.querySelector('form').dataset.id = t.id; wireGradeSheet(d); }
    });
}
FORMS.grade = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('채점은 부모님(자람교무실)만 할 수 있어요.');
  const t = S.tasks.find(x => x.id === f.dataset.id); need(t, '학습을 찾지 못했어요.');
  const totalQ = num(fd, 'totalQ'), correct = num(fd, 'correct');
  need(totalQ >= 1, '전체 문제 수를 1 이상으로 적어 주세요.');
  need(correct >= 0 && correct <= totalQ, '정답 수는 0부터 전체 문제 수 사이로 적어 주세요.');
  const wrongNums = cleanWrongNums(val(fd, 'wrongNums'));
  const picked = fd.get('photo');
  const photo = (picked && picked.size) ? await storePhoto(await compressPhoto(picked)) : (t.gradePhoto || '');
  const when = val(fd, 'reviewWhen') || 'auto', mode = val(fd, 'reviewMode') || 'spaced';
  const dates = [val(fd, 'revDate1'), val(fd, 'revDate2'), val(fd, 'revDate3')].filter(Boolean);
  const useReview = when === 'always' || (when === 'auto' && !!wrongNums);
  if (useReview && mode === 'custom') need(reviewDatesFor('custom', dates).length, '복습 날짜는 오늘 이후로 하나 이상 골라 주세요.');
  Object.assign(t, {
    gradeStatus: 'done', correct, totalQ, wrongNums, gradePhoto: photo,
    feedback: val(fd, 'feedback'), gradedAt: TODAY(), u: Date.now()
  });
  t.reviewPlan = useReview ? { when, mode, dates: reviewDatesFor(mode, dates) } : { when: 'none', mode: '', dates: [] };
  S.requests.filter(r => r.taskId === t.id && !r.closed).forEach(r => {
    r.closed = true; r.reply = t.feedback || '채점을 마쳤어요.'; r.u = Date.now();
  });
  const made = useReview ? assignReview({ kind: 'grade', id: t.id, child: t.child, title: taskTitle(t), wrongNums, mode, dates }) : [];
  toast(made.length ? `채점을 마치고 복습 ${made.length}일을 배정했어요.` : '채점을 마쳤어요. 수고한 아이를 안아 주세요.');
  save();
});

/* 채점 결과 — 아이도 오답·피드백·복습 상태를 볼 수 있다(고치기는 부모님만) */
function gradeResultSheet(t) {
  if (!t) return;
  if (t.gradeStatus !== 'done') {
    openSheet('아직 채점 전이에요', `<h3>${E(taskTitle(t))}</h3>
      <p class="muted" style="font-size:13px;margin-top:6px">${t.gradeStatus === 'requested' ? '부모님께 채점을 요청했어요. 채점이 끝나면 정답률·오답·부모님 피드백이 여기에 보여요.' : '아직 채점 기록이 없어요. 학습을 마치고 채점을 요청해 보세요.'}</p>
      <div class="dialog-foot" style="margin-top:12px"><button type="button" class="primary" data-a="close">알겠어요</button></div>`);
    return;
  }
  const rv = reviewState('grade', t.id), pct = gradePct(t);
  openSheet('채점 결과', `<div class="chips-row">${chip(kidName(t.child), 'line')}${chip('채점 완료', 'sage')}${rv.n ? chip(rv.all ? '복습 완료' : `복습 ${rv.done}/${rv.n}`, rv.all ? 'sage' : 'butter') : chip('복습 없음', 'line')}</div>
    <h3 style="margin-top:6px">${E(taskTitle(t))}</h3>
    <p class="muted" style="font-size:13px">${E(fmtKR(t.gradedAt || t.date))} 채점 · 계획 ${E(descOf(t) || '-')}</p>
    <div class="goal-foot" style="margin-top:10px"><small>정답 · 정답률</small><b>${t.correct} / ${t.totalQ} · ${pct}%</b></div>
    ${bar(t.correct, t.totalQ, pct >= 80 ? 'sage' : 'butter')}
    <p style="margin-top:8px"><b>오답 번호</b> ${t.wrongNums ? E(t.wrongNums) : '오답 없이 다 맞았어요'}</p>
    ${t.gradePhoto ? photoTag(t.gradePhoto, 'shot', '오답 사진') : ''}
    ${t.feedback ? `<p class="note" style="margin-top:10px">💬 ${E(t.feedback)}</p>` : `<p class="muted" style="margin-top:8px;font-size:13px">아직 부모님 피드백이 없어요.</p>`}
    ${rv.n ? `<div class="card" style="box-shadow:none;margin-top:10px">${rv.list.map(x => `<div class="row"><div><b>${E(fmtMD(x.date))} 복습</b>
      <p class="muted">${E(x.reviewDone ? '복습 완료' + (reviewAtLabel(x) ? ' · ' + reviewAtLabel(x) : '') : '아직 안 했어요')}${x.reviewMemo ? ' · ' + E(x.reviewMemo) : ''}</p></div></div>`).join('')}</div>` : ''}
    <div class="pills" style="margin-top:12px">${isParent() ? btn('채점 기록 고치기', 'gradeForm', t.id, 'primary') : ''}${rv.n ? btn('시간표에서 보기', 'goto', 2, 'sm') : ''}</div>`);
}

/* 복습 완료 기록 — 완료 시각과 복습 메모 남기기 */
function reviewSheet(t) {
  if (!t) return;
  formSheet(t.reviewDone ? '복습 기록 고치기' : '복습 완료 기록',
    `<p class="muted" style="font-size:13px">${E(kidName(t.child))} · ${E(t.reviewTitle || t.label)}${t.reviewNums ? ` · 오답 ${E(t.reviewNums)}` : ''} · ${E(fmtKR(t.date))}</p>` +
    selF('복습 상태', 'done', [['1', '복습 완료'], ['0', '아직 안 함']], t.reviewDone ? '1' : '0') +
    areaF('복습 메모 (어떻게 다시 풀었나요?)', 'memo', t.reviewMemo || '') +
    `<p class="note">복습을 마치면 완료한 시각이 함께 남고, 채점·시험 이력에서도 복습 완료를 확인할 수 있어요.</p>`,
    '저장', 'review', {
      onMount: d => {
        const f = d.querySelector('form'); f.dataset.id = t.id;
      }
    });
}
FORMS.review = f => runForm(f, async (fd) => {
  const t = S.tasks.find(x => x.id === f.dataset.id); need(t, '복습 일정을 찾지 못했어요.');
  const done = val(fd, 'done') === '1';
  if (done) completeReview(t, val(fd, 'memo'));
  else {
    undotask(t);
    t.reviewDone = 0; t.reviewAt = ''; t.reviewMemo = val(fd, 'memo'); t.u = Date.now();
  }
  toast(done ? '복습 완료로 기록했어요.' : '복습을 아직 안 한 것으로 되돌렸어요.');
  save();
});

/* ---------- 시험 결과 ---------- */
function wireExamSheet(d) {
  const f = d.querySelector('form'); if (!f) return;
  const pct = d.querySelector('#examPct');
  const countBox = d.querySelector('#countBox'), scoreBox = d.querySelector('#scoreBox');
  const paint = () => {
    const scoreMode = f.elements.mode.value === 'score';
    if (countBox) countBox.style.display = scoreMode ? 'none' : '';
    if (scoreBox) scoreBox.style.display = scoreMode ? '' : 'none';
    if (!pct) return;
    if (scoreMode) {
      const s = Number(f.elements.score.value) || 0, m = Number(f.elements.scoreMax.value) || 100;
      pct.textContent = m > 0 ? `성적 ${pctOf(s, m)}% · ${s} / ${m}점` : '만점을 1 이상으로 적어 주세요.';
    } else {
      const c = Number(f.elements.correct.value) || 0, n = Number(f.elements.totalQ.value) || 0;
      pct.textContent = n > 0 ? `정답률 ${pctOf(c, n)}% · ${c} / ${n}문제` : '정답 수와 전체 문제 수를 적으면 정답률을 바로 계산해요.';
    }
  };
  ['mode', 'correct', 'totalQ', 'score', 'scoreMax'].forEach(n => f.elements[n] && f.elements[n].addEventListener('input', paint));
  f.addEventListener('change', paint);
  paint();
  wireReviewFields(d);
}
function examFormSheet(id, preset = {}) {
  const old = id ? examOf(id) : null;
  const e = old || {
    child: preset.child !== undefined ? preset.child : (UI.filter || S.kids[0]?.id || ''),
    kind: preset.kind || '단원평가', title: '', date: preset.date || TODAY(), subject: preset.subject || '',
    goalId: preset.goalId || '', mode: 'count', correct: '', totalQ: '', score: '', scoreMax: 100,
    wrongNums: '', photo: '', feedback: '', memo: '', reviewPlan: null
  };
  const plan = e.reviewPlan || null;
  const planDates = (plan && Array.isArray(plan.dates) && plan.dates.length) ? plan.dates : [addD(TODAY(), 1), addD(TODAY(), 3), addD(TODAY(), 7)];
  formSheet(old ? '시험 결과 고치기' : '시험 결과 남기기',
    selF('아이', 'child', people(true), e.child) +
    selF('시험 구분', 'kind', EXAM_KINDS, examKindOf(e)) +
    fld('시험명', 'title', e.title, 'text', 'maxlength="80" required placeholder="예: 2학기 중간 모의고사"') +
    `<div class="cols">${fld('시험 날짜', 'date', e.date, 'date', 'required')}${fld('과목', 'subject', e.subject, 'text', 'maxlength="30" placeholder="예: 수학"')}</div>` +
    selF('교육 목표 (선택)', 'goalId', goalSelectOptions(e.child, e.goalId), e.goalId || '') +
    selF('점수 방식', 'mode', [['count', '정답 수 / 전체 문제 수'], ['score', '점수 / 만점']], e.mode) +
    `<div class="cols" id="countBox">${fld('정답 수', 'correct', old ? e.correct : (e.correct ?? ''), 'number', 'min="0" max="1000" step="1" inputmode="numeric"')}${fld('전체 문제 수', 'totalQ', old ? e.totalQ : (e.totalQ ?? ''), 'number', 'min="1" max="1000" step="1" inputmode="numeric"')}</div>` +
    `<div class="cols" id="scoreBox">${fld('점수', 'score', old ? e.score : (e.score ?? ''), 'number', 'min="0" max="1000" step="1" inputmode="numeric"')}${fld('만점', 'scoreMax', e.scoreMax || 100, 'number', 'min="1" max="1000" step="1"')}</div>` +
    `<p class="note" id="examPct" aria-live="polite"></p>` +
    fld('오답 번호 (쉼표로 구분)', 'wrongNums', e.wrongNums, 'text', 'placeholder="예: 2, 9, 15" inputmode="numeric"') +
    picF('오답 사진 (선택)') +
    (e.photo ? `<div>${photoTag(e.photo, 'shot', '오답 사진')}</div>` : '') +
    areaF('부모 피드백 (격려·보완점)', 'feedback', e.feedback) +
    areaF('메모 (선택)', 'memo', e.memo) +
    `<fieldset><legend>복습 일정</legend>
      ${selF('배정', 'reviewWhen', REVIEW_WHEN, (plan && plan.when) || 'auto')}
      ${selF('복습 방식', 'reviewMode', REVIEW_MODES, (plan && plan.mode) || 'spaced')}
      <div id="revCustom" style="display:grid;gap:8px;margin-top:8px">
        <div class="cols">${fld('1차 복습', 'revDate1', planDates[0] || addD(TODAY(), 1), 'date')}${fld('2차 복습 (선택)', 'revDate2', planDates[1] || addD(TODAY(), 3), 'date')}</div>
        ${fld('3차 복습 (선택)', 'revDate3', planDates[2] || '', 'date')}
      </div>
      <small class="muted" id="reviewHint"></small></fieldset>` +
    (old ? `<div class="dialog-foot" style="justify-content:flex-start"><button type="button" class="danger sm" data-a="examDelete" data-id="${E(old.id)}">시험 결과 삭제</button></div>` : ''),
    old ? '저장' : '시험 결과 등록', 'exam', {
      onMount: d => {
        const f = d.querySelector('form'); if (old) f.dataset.id = old.id;
        const goalEl = f.elements.goalId;
        const syncGoals = () => {
          const cur = goalEl.value;
          const list = goalSelectOptions(f.elements.child.value, cur);
          goalEl.innerHTML = list.map(([v, t]) => `<option value="${E(v)}"${String(v) === String(cur) ? ' selected' : ''}>${E(t)}</option>`).join('');
          goalEl.value = list.some(([v]) => String(v) === String(cur)) ? cur : '';
        };
        if (f.elements.child) f.elements.child.addEventListener('change', syncGoals);
        syncGoals();
        wireExamSheet(d);
      }
    });
}
FORMS.exam = f => runForm(f, async (fd) => {
  if (!isParent()) throw new Error('시험 결과는 부모님(자람교무실)만 기록할 수 있어요.');
  const old = f.dataset.id ? examOf(f.dataset.id) : null;
  const mode = val(fd, 'mode') === 'score' ? 'score' : 'count';
  const o = {
    child: val(fd, 'child'),
    kind: EXAM_KINDS.includes(val(fd, 'kind')) ? val(fd, 'kind') : '기타',
    title: need(val(fd, 'title'), '시험명을 적어 주세요.'),
    date: need(val(fd, 'date'), '시험 날짜를 골라 주세요.'),
    subject: val(fd, 'subject'),
    goalId: goalOf(val(fd, 'goalId')) ? val(fd, 'goalId') : '',
    mode, wrongNums: cleanWrongNums(val(fd, 'wrongNums')),
    feedback: val(fd, 'feedback'), memo: val(fd, 'memo'),
    score: 0, scoreMax: Math.max(1, num(fd, 'scoreMax') || 100), correct: 0, totalQ: 0
  };
  if (mode === 'score') {
    o.score = Math.max(0, num(fd, 'score'));
    need(o.score <= o.scoreMax, `점수는 만점(${o.scoreMax}점)보다 클 수 없어요.`);
  } else {
    o.totalQ = num(fd, 'totalQ'); o.correct = num(fd, 'correct');
    need(o.totalQ >= 1, '전체 문제 수를 1 이상으로 적어 주세요.');
    need(o.correct >= 0 && o.correct <= o.totalQ, '정답 수는 0부터 전체 문제 수 사이로 적어 주세요.');
  }
  const picked = fd.get('photo');
  o.photo = (picked && picked.size) ? await storePhoto(await compressPhoto(picked)) : (old ? old.photo : '');
  let rec;
  if (old) { Object.assign(old, o, { u: Date.now() }); rec = old; }
  else { rec = { id: UID(), u: Date.now(), ...o }; S.exams.push(rec); }
  const when = val(fd, 'reviewWhen') || 'auto', rmode = val(fd, 'reviewMode') || 'spaced';
  const rdates = [val(fd, 'revDate1'), val(fd, 'revDate2'), val(fd, 'revDate3')].filter(Boolean);
  const useReview = when === 'always' || (when === 'auto' && !!o.wrongNums);
  if (useReview && rmode === 'custom') need(reviewDatesFor('custom', rdates).length, '복습 날짜는 오늘 이후로 하나 이상 골라 주세요.');
  rec.reviewPlan = useReview ? { when, mode: rmode, dates: reviewDatesFor(rmode, rdates) } : { when: 'none', mode: '', dates: [] };
  const made = useReview ? assignReview({ kind: 'exam', id: rec.id, child: rec.child, title: rec.title, wrongNums: rec.wrongNums, mode: rmode, dates: rdates }) : [];
  toast(made.length ? `시험 결과를 남기고 복습 ${made.length}일을 배정했어요.` : '시험 결과를 남겼어요.');
  save();
  examDetailSheet(rec);
  return 'keep';
});
function examDetailSheet(e) {
  if (!e) return;
  const rv = reviewState('exam', e.id), pr = examProgress(e), g = e.goalId ? goalOf(e.goalId) : null;
  openSheet(e.title, `<div class="chips-row">${chip(e.kind, 'butter')}${chip(kidName(e.child), 'line')}${e.subject ? chip(e.subject, 'place') : ''}${g ? chip('🎯 ' + g.title, 'goal') : ''}${rv.n ? chip(rv.all ? '복습 완료' : `복습 ${rv.done}/${rv.n}`, rv.all ? 'sage' : 'line') : ''}</div>
    <p class="muted" style="font-size:13px;margin-top:4px">${E(fmtKR(e.date))}</p>
    <div class="goal-foot" style="margin-top:10px"><small>${e.mode === 'score' ? '점수' : '정답'}</small><b>${E(examScoreText(e).replace(/ \(\d+%\)$/, ''))} · ${examPct(e)}%</b></div>
    ${bar(pr.n, pr.d, examPct(e) >= 80 ? 'sage' : 'butter')}
    <p style="margin-top:8px"><b>오답 번호</b> ${e.wrongNums ? E(e.wrongNums) : '오답 없이 다 맞았어요'}</p>
    ${e.photo ? photoTag(e.photo, 'shot', '오답 사진') : ''}
    ${e.feedback ? `<p class="note" style="margin-top:10px">💬 ${E(e.feedback)}</p>` : ''}
    ${e.memo ? `<p class="muted" style="font-size:13px;margin-top:8px">${E(e.memo)}</p>` : ''}
    ${rv.n ? `<div class="card" style="box-shadow:none;margin-top:10px">${rv.list.map(x => `<div class="row"><div><b>${E(fmtMD(x.date))} 복습</b>
      <p class="muted">${E(x.reviewDone ? '복습 완료' + (reviewAtLabel(x) ? ' · ' + reviewAtLabel(x) : '') : '아직 안 했어요')}${x.reviewMemo ? ' · ' + E(x.reviewMemo) : ''}</p></div></div>`).join('')}</div>` : ''}
    <div class="pills" style="margin-top:14px">${isParent() ? btn('시험 결과 고치기', 'examForm', e.id, 'primary') : ''}${isParent() ? btn('시험 결과 삭제', 'examDelete', e.id, 'danger sm') : ''}</div>`);
}

FORMS.reward = f => runForm(f, async (fd) => {
  const p = courseOf(f.dataset.id); need(p, '교재를 찾지 못했어요.');
  need(isParent(), '특별 보상은 부모님(자람교무실)만 정할 수 있어요.');
  const text = val(fd, 'text').slice(0, 80);
  const icon = REWARD_ICONS.some(x => x[0] === val(fd, 'icon')) ? val(fd, 'icon') : 'rew-gift';
  p.reward = text ? { text, icon } : null;
  p.u = Date.now();
  toast(text ? '특별 보상을 정했어요.' : '특별 보상을 지웠어요.');
  save();
});
FORMS.milestone = f => runForm(f, async (fd) => {
  const [cid, mid] = String(f.dataset.id || '').split('|');
  const p = courseOf(cid); need(p, '교재를 찾지 못했어요.');
  need(isParent(), '중간 목표는 부모님(자람교무실)만 고칠 수 있어요.');
  const name = need(val(fd, 'name'), '목표 이름을 적어 주세요.');
  const at = Math.floor(num(fd, 'at'));
  need(at >= 1, '목표 분량을 1 이상으로 적어 주세요.');
  const unit = typeUnit(p);
  if (p.finite && Number(p.total) > 0) need(at <= Number(p.total), `전체 분량(${p.total}${unit})보다 많을 수 없어요.`);
  if (!Array.isArray(p.milestones)) p.milestones = msOf(p).list.map(m => ({ ...m }));
  const memo = val(fd, 'memo');
  if (mid) {
    const m = p.milestones.find(x => String(x.id) === String(mid));
    need(m, '중간 목표를 찾지 못했어요.');
    Object.assign(m, { name, at, memo });
  } else {
    p.milestones.push({ id: UID(), name, at, memo });
  }
  p.milestones.sort((a, b) => a.at - b.at);
  p.u = Date.now();
  toast(mid ? '중간 목표를 고쳤어요.' : '중간 목표를 더했어요.');
  save();
});

/* ---------- 관리 메뉴·설정 ---------- */
function courseMenuSheet(p) {
  const pending = tasksOf(p).filter(t => t.status !== 'done').length;
  const g = p.goalId ? goalOf(p.goalId) : null;
  const parent = isParent();
  openSheet(p.title, `<div class="sheet-title-row">${illusImg(subjectIllusKey(p.subject, p.title), 'illus-md', p.subject)}<p class="muted" style="font-size:13px">${E(kidName(p.child))} · ${E(p.subject)} · ${E(assignLabel(p))} · ${p.finite ? `남은 ${remainQty(p)}${typeUnit(p)}` : (assignOf(p) === 'free' ? '자유 학습' : '반복 학습')} · 예정 ${pending}건${p.minutes ? ` · 약 ${p.minutes}분` : ''}</p></div>
    ${g ? `<p class="muted" style="font-size:13px">🎯 목표 「${E(g.title)}」에 연결돼 있어요 · <b>${goalStats(g).pct}%</b></p>` : ''}
    <div class="pills" style="margin-top:14px">
      ${btn('배움 여정 보기', 'projectOpen', p.id, 'primary')}${btn('고치기', 'courseForm', p.id, 'soft')}${btn('복사·수정', 'copyCourse', p.id)}
      ${parent ? btn('다른 자녀에게 복사', 'copyToKids', p.id) : ''}
      ${parent ? btn('남은 진도 재배정', 'replan', p.id) : ''}${parent ? btn(p.status === '일시중단' ? '다시 진행' : '일시중단', 'pause', p.id) : ''}
      ${parent ? btn(p.status === '완료' ? '진행 중으로' : '완료로 보관', 'archive', p.id) : ''}
    </div>
    <div class="pills" style="margin-top:16px">${g ? btn('목표 상세', 'goalDetail', g.id, 'sm soft') : ''}${parent && g ? btn('목표 연결 해제', 'goalUnlink', p.id + '|' + g.id, 'sm ghost') : ''}${parent ? btn('이 교재 삭제', 'removeCourse', p.id, 'danger sm') : ''}</div>
    <p class="note" style="margin-top:12px">${parent ? `삭제하면 이 교재의 일정과 학습 기록도 함께 지워져요.${g ? ' 목표는 그대로 남고 연결만 풀려요.' : ''}` : '내 학습계획을 고치거나 같은 계획을 새로 복사할 수 있어요.'}</p>`);
}

function settingsSheet() {
  const last = UI.at ? new Date(UI.at) : null;
  const syncLabel = { ok: '동기화됨', busy: '동기화 중', err: '연결 문제', offline: '오프라인' }[UI.sync] || '가족 코드 없음';
  const parent = isParent();
  openSheet('설정', `
    <p class="muted" style="font-size:13.5px">${E(S.school)}${S.term ? ' · ' + E(S.term) : ''}</p>
    <div class="pills" style="margin-top:12px">
      ${parent ? btn('학교 이름·학기', 'schoolForm', '', 'soft sm') : ''}
      ${parent ? btn('+ 아이', 'kidForm', '', 'sm') : ''}
      ${parent ? btn('+ 휴일·방학', 'breakForm', '', 'sm') : ''}
    </div>
    <section class="section">${sectionHead('가족 코드 · 기기 연결')}
      <div class="card" style="box-shadow:none">
        ${UI.code ? `<div class="row"><div><b>${E(UI.code)}</b><p class="muted">${E(syncLabel)}${last ? ' · ' + last.toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit' }) : ''}</p></div>
          <div class="actions">${btn('공유', 'codeSheet', '', 'sm')}${btn('지금 동기화', 'syncNow', '', 'sm soft')}</div></div>`
        : `<p class="muted" style="font-size:13px">이 기기에만 저장하고 있어요. 가족 코드로 이으면 아이 기기와 함께 써요.</p>
           <div class="pills">${btn('가족 코드 만들기', 'makeCode', 'soft sm')}${btn('가족 코드로 연결', 'joinFamily', 'sm')}</div>`}
      </div></section>
    ${parent ? `<section class="section">${sectionHead('아이')}
      <div class="card" style="box-shadow:none">${S.kids.map(k => `<div class="row"><div><b>${E(k.name)}</b>${k.grade ? `<span class="muted"> · ${E(k.grade)}</span>` : ''}</div>
        <div class="actions">${btn('고치기', 'kidForm', k.id, 'sm')}</div></div>`).join('') || emptyBox('아직 아이가 없어요.')}</div></section>
    <section class="section">${sectionHead('아이 학습계획 권한')}
      <div class="card" style="box-shadow:none">
        <div class="row"><div><b>아이가 스스로 학습계획 등록·수정</b>
          <p class="muted" style="font-size:12.5px">켜면 자람교실에서도 간편 등록·일괄 등록·계획 복사와 수정을 쓸 수 있어요. 다른 아이의 계획·채점·설정은 그대로 부모님만 바꿀 수 있어요.</p></div>
        <div class="actions"><button type="button" data-a="kidPlanToggle" aria-pressed="${S.perms.kidPlan ? 'true' : 'false'}" class="${S.perms.kidPlan ? 'butter sm' : 'sm'}">${S.perms.kidPlan ? '허용 켜짐' : '허용 꺼짐'}</button></div></div>
      </div></section>
    <section class="section">${sectionHead('별 포인트')}
      <div class="card" style="box-shadow:none">
        <div class="row"><div><b>별 포인트 사용</b>
          <p class="muted" style="font-size:12.5px">${pointsOn() ? `학습 1개 ${pointCfg().task} · 오늘 모두 완료 ${pointCfg().allToday} · 25% ${pointCfg().p25} / 50% ${pointCfg().p50} / 75% ${pointCfg().p75} / 완주 ${pointCfg().p100}` : '꺼 두면 오늘 화면과 소원함의 별 포인트가 숨겨져요. 기록은 그대로 남아요.'}</p></div>
        <div class="actions"><button type="button" data-a="pointToggle" aria-pressed="${pointsOn() ? 'true' : 'false'}" class="${pointsOn() ? 'butter sm' : 'sm'}">${pointsOn() ? '사용 켜짐' : '사용 꺼짐'}</button></div></div>
        ${pointsOn() ? `<div class="row"><div><b>지급량 고치기</b>
          <p class="muted" style="font-size:12.5px">기본값은 학습 5 · 모두 완료 10 · 25% 20 · 50% 30 · 75% 50 · 완주 100이에요. 아이와 함께 정해 보세요.</p></div>
        <div class="actions">${btn('지급량 고치기', 'pointCfgForm', '', 'sm soft')}</div></div>
        <div class="row"><div><b>독서 별 포인트</b>
          <p class="muted" style="font-size:12.5px">오늘 독서 ${readCfg().day}개 · 책 완독 ${readCfg().finish}개</p></div>
        <div class="actions">${btn('고치기', 'readCfgForm', '', 'sm soft')}</div></div>
        <div class="row"><div><b>이웃을 위한 나눔</b>
          <p class="muted" style="font-size:12.5px">별 ${fmtNum(shareCfg().basisStars)}개 = ${fmtNum(shareCfg().basisKrw)}원 · 월 한도 ${shareCfg().monthlyLimit ? fmtNum(shareCfg().monthlyLimit) + '원' : '없음'}</p></div>
        <div class="actions">${btn('환산·한도', 'shareCfgForm', '', 'sm soft')}</div></div>` : ''}
      </div></section>
    <section class="section">${sectionHead('PIN 잠금')}
      <div class="card" style="box-shadow:none"><p class="muted" style="font-size:13px">${S.pin.on ? '자람교실에서 자람교무실로 넘어갈 때 PIN 네 자리를 물어요. 아이가 PIN을 모르면 교무실에 들어올 수 없어요.' : '아직 PIN이 없어요. 부모님 PIN을 정하면 아이 기기에서는 PIN을 알아야 자람교무실에 들어올 수 있어요.'}</p>
        <div class="pills">${S.pin.on ? btn('PIN 바꾸기', 'pinSet', 'change', 'sm soft') : btn('부모님 PIN 정하기', 'pinSet', 'setup', 'sm primary')}</div></div></section>
    <section class="section">${sectionHead('휴일 · 방학')}
      <div class="card" style="box-shadow:none">${S.breaks.map(b => `<div class="row"><div><b>${E((b.kind !== b.title ? b.kind + ' · ' : '') + b.title)}</b><p class="muted">${E(b.start)} ~ ${E(b.end)}</p></div>
        <div class="actions">${btn('삭제', 'deleteBreak', b.id, 'danger sm')}</div></div>`).join('') || emptyBox('등록된 휴일이 없어요.')}</div></section>
    ${typeof aiSettingsInline === 'function' ? aiSettingsInline() : ''}` : ''}
    <section class="section">${sectionHead('백업 · 복원')}
      <div class="card" style="box-shadow:none"><p class="muted" style="font-size:13px">사진까지 담아 JSON 파일로 내려받아요. 기기를 바꿀 때 이 파일로 되살릴 수 있어요.</p>
        <div class="pills">${btn('백업 저장', 'backup', '', 'sm')}${parent ? `<label class="sm" style="font-size:13px;font-weight:700">백업 파일로 되살리기<input id="restoreFile" type="file" accept=".json,application/json"></label>` : ''}</div></div></section>
    <p class="note" style="margin-top:12px">마음자람홈스쿨 · 가족만 쓰는 우리 집 학교 앱이에요.${UI.code ? '' : ' 지금은 이 브라우저에만 저장돼요.'}</p>`);
}

function syncInfoSheet() {
  const t = UI.at ? new Date(UI.at).toLocaleString('ko-KR', { month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit' }) : '아직 없음';
  const label = { ok: '잘 연결돼 있어요', busy: '동기화하는 중', err: '연결에 문제가 있어요', offline: '오프라인 — 이 기기에 저장해 두고 있어요', off: '가족 코드가 없어 이 기기에만 저장해요' }[UI.sync] || '';
  openSheet('기기 연결', `<p class="muted" style="font-size:13px">${E(label)}</p>
    ${UI.code ? `<div class="card" style="box-shadow:none;margin-top:10px"><div class="row"><div><small class="muted">가족 코드</small><b>${E(UI.code)}</b></div></div>
      <div class="row"><div><small class="muted">마지막 동기화</small><b style="font-size:14px">${E(t)}</b></div></div>
      <div class="row"><div><small class="muted">서버 버전</small><b style="font-size:14px">${UI.rev}</b></div></div></div>
      <div class="pills" style="margin-top:12px">${btn('지금 동기화', 'syncNow', '', 'primary sm')}${btn('코드 공유', 'codeSheet', '', 'sm')}</div>` : `<div class="pills" style="margin-top:12px">${btn('가족 코드 만들기', 'makeCode', 'soft sm')}</div>`}
    <p class="note" style="margin-top:12px">바뀐 내용은 몇 초 안에 다른 기기로 넘어가요. 잠깐 인터넷이 끊겨도 이 기기에 저장해 두었다가 다시 이어요.</p>`);
}

function roleSwitchSheet() {
  openSheet('어디로 들어갈까요?', `<div class="card" style="box-shadow:none">
      ${S.kids.map(k => `<div class="row"><div><b>🌱 ${E(k.name)}</b><p class="muted">자람교실 · ${E(k.grade || '내 학습')}</p></div>
        <div class="actions">${btn(UI.role === 'student' && UI.studentId === k.id ? '지금 여기' : '들어가기', 'beKid', k.id, 'sm' + (UI.role === 'student' && UI.studentId === k.id ? ' butter' : ''))}</div></div>`).join('')}
      <div class="row"><div><b>🏫 자람교무실</b><p class="muted">부모님 · 계획과 기록 관리</p></div>
        <div class="actions">${btn(isParent() ? '지금 여기' : '들어가기', 'beParent', '', 'sm' + (isParent() ? ' butter' : ' soft'))}</div></div>
    </div>
    ${S.pin.on ? '<p class="note">자람교무실로 들어갈 때는 부모님 PIN 네 자리가 필요해요.</p>' : isChildDevice() ? '<p class="note">부모님 기기에서 PIN을 정하기 전에는 자람교무실에 들어갈 수 없어요.</p>' : '<p class="note">부모님 PIN을 아직 정하지 않았어요. 설정 → PIN 잠금에서 정하면 아이가 교무실에 들어오지 못해요.</p>'}`);
}

/* ---------- 백업 ---------- */
function doBackup() {
  const blob = new Blob([JSON.stringify(S, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = `마음자람홈스쿨-백업-${TODAY()}.json`; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
  toast('백업 파일을 내려받았어요.');
}
function validBackup(o) {
  return !!o && typeof o === 'object' && Array.isArray(o.kids) && Array.isArray(o.courses) && Array.isArray(o.tasks) &&
    o.kids.every(k => k && typeof k.id === 'string' && typeof k.name === 'string');
}

/* ---------- 동작 ---------- */
const ACTIONS = {
  close: () => closeSheet(),
  goto: id => goTab(id),
  nav: id => {
    const n = Number(id);
    if (n === 0) { UI.page = ''; UI.tab = 0; }
    else if (n === 1) { UI.page = ''; if (UI.tab === 0) UI.tab = 1; }
    else if (n === 2) { UI.page = 'books'; UI.bkQuery = ''; }
    else if (n === 3) { UI.page = 'wish'; }
    closeSheet();
    saveLocalOnly(); render({ keepScroll: false });
  },
  quickPlan: () => { quickPlanSheet(); },
  quickBulk: () => { quickBulkSheet(); },
  copyLastWeek: () => { copyLastWeekSheet(); },
  quickFavs: () => { quickPlanSheet(); },
  quickFav: id => {
    const f = (S.favs || []).find(x => x.id === id); if (!f) return;
    const preset = { ...f, start: TODAY() };
    if (preset.end && preset.end < TODAY()) preset.end = addD(TODAY(), 13);
    quickPlanSheet(preset, { favId: f.id });
  },
  bulkAdd: () => {
    const wrap = $('#bulkRows'); if (!wrap) return;
    const n = wrap.querySelectorAll('.bulk-row').length;
    const defs = [{ subject: '수학', method: 'finish', qty: 4, total: 40 }, { subject: '과학', method: 'finish', qty: 4, total: 40 }, { subject: '사회', method: 'finish', qty: 4, total: 40 }, { subject: '한국사', method: 'finish', qty: 4, total: 40 }, { subject: '독서', method: 'repeat', qty: 1, total: 0 }];
    wrap.insertAdjacentHTML('beforeend', bulkRowHtml(defs[n % defs.length]));
    const rows = wrap.querySelectorAll('.bulk-row'); const last = rows[rows.length - 1];
    if (last) { const inp = last.querySelector('.b-title'); if (inp) inp.focus({ preventScroll: true }); }
  },
  bulkDel: (id, btn) => {
    const row = btn && btn.closest ? btn.closest('.bulk-row') : null; if (!row) return;
    const wrap = row.parentElement;
    if (wrap && wrap.querySelectorAll('.bulk-row').length <= 1) { toast('과목 줄은 하나 이상 있어야 해요.'); return; }
    row.remove();
  },
  kidPlanToggle: () => {
    if (!isParent()) throw new Error('이 설정은 부모님(자람교무실)만 바꿀 수 있어요.');
    S.perms = { kidPlan: !(S.perms && S.perms.kidPlan) };
    S.stamp = Date.now();
    saveLocalOnly();
    toast(S.perms.kidPlan ? '아이가 스스로 학습계획을 등록·수정할 수 있게 열었어요.' : '아이 학습계획 권한을 닫았어요.');
    save();
    settingsSheet();
  },
  switch: () => roleSwitchSheet(),
  settings: () => settingsSheet(),
  syncInfo: () => syncInfoSheet(),
  syncNow: async () => { closeSheet(); await Sync.pull(true); toast(UI.sync === 'ok' ? '동기화했어요.' : '동기화하지 못했어요. 연결을 확인해 주세요.'); },
  createFamily: () => createFamilySheet(),
  joinFamily: () => joinFamilySheet(),
  localOnly: () => formSheet('이 기기에만 쓰기', fld('가정학교 이름', 'school', '마음자람홈스쿨', 'text', 'maxlength="40" required') + fld('아이 이름', 'name', '', 'text', 'maxlength="24" required'), '시작하기', 'localStart'),
  copyCode: async () => {
    try { await navigator.clipboard.writeText(UI.code); toast('가족 코드를 복사했어요.'); }
    catch (e) { toast('복사가 안 되면 코드를 길게 눌러 복사해 주세요.'); }
  },
  shareCode: async () => {
    const text = `마음자람홈스쿨 가족 코드: ${UI.code}\n아이 기기에서 앱을 열고 '가족 코드로 들어가기'에 적어 주세요.`;
    if (navigator.share) { try { await navigator.share({ text }); } catch (e) { } }
    else { try { await navigator.clipboard.writeText(text); toast('코드를 복사했어요. 카카오톡에 붙여 넣어 주세요.'); } catch (e) { toast(text); } }
  },
  codeSheet: () => codeSheet('우리 가족 코드'),
  makeCode: () => formSheet('가족 코드 만들기', `<p class="muted" style="font-size:13px">지금 기록은 그대로 두고 가족 코드만 새로 만들어요. 아이 기기와 이어지면 부모님 PIN도 함께 정해요.</p>` + fld('가정학교 이름', 'school', S.school, 'text', 'maxlength="40" required') +
    fld('부모님 PIN (숫자 네 자리)', 'pin', '', 'text', 'inputmode="numeric" maxlength="4" pattern="[0-9]{4}" autocomplete="off" required placeholder="예: 2580"'), '가족 코드 만들기', 'makeCode'),
  beKid: id => { UI.role = 'student'; UI.studentId = id; UI.tab = 0; UI.filter = ''; saveLocalOnly(); closeSheet(); render({ keepScroll: false }); toast(`${kidName(id)}의 자람교실이에요.`); },
  beParent: () => guardParentEntry(),
  chooseKid: id => { UI.filter = id; UI.tab = 2; UI.view = 'week'; UI.layout = 'calendar'; UI.day = TODAY(); saveLocalOnly(); render({ keepScroll: false }); },
  view: id => { UI.view = id; saveLocalOnly(); render(); },
  today: () => { UI.day = TODAY(); saveLocalOnly(); render(); },
  shift: n => {
    n = Number(n);
    if (UI.view === 'month') { const d = new Date(Number(UI.day.slice(0, 4)), Number(UI.day.slice(5, 7)) - 1 + n, 1); UI.day = ymd(d); }
    else UI.day = addD(UI.day, n * (UI.view === 'week' ? 7 : 1));
    saveLocalOnly(); render();
  },
  pickDay: id => { UI.day = id; saveLocalOnly(); render(); },
  openDay: id => { UI.day = id; UI.view = 'day'; saveLocalOnly(); render({ keepScroll: true }); },
  week: n => { UI.week = addD(UI.week, 7 * Number(n)); saveLocalOnly(); render(); },
  print: () => printSheet(),
  printNow: () => doPrint(),
  courseForm: id => courseForm(id),
  courseMenu: id => courseMenuSheet(courseOf(id)),
  copyCourse: id => copyPlanSheet(id),
  /* ---- 2단계: 배움 여정 (교재별 성장 프로젝트) ---- */
  projectOpen: id => {
    const p = courseOf(id);
    if (!p) return;
    if (!projectVisible(p)) { toast('다른 아이의 배움 여정은 부모님(자람교무실)만 볼 수 있어요.'); return; }
    closeSheet();
    UI.page = 'project'; UI.projectId = id; UI.tab = 1;
    saveLocalOnly(); render({ keepScroll: false });
  },
  projectBack: () => { closeSheet(); UI.page = ''; UI.projectId = ''; saveLocalOnly(); render({ keepScroll: false }); },
  projectToday: id => {
    const p = courseOf(id);
    if (p && p.child) UI.homeChild = p.child;
    closeSheet(); UI.page = ''; UI.tab = 0;
    saveLocalOnly(); render({ keepScroll: false });
  },
  msForm: id => parentOnly(() => { const [cid, mid] = String(id || '').split('|'); msFormSheet(cid, mid); }, '중간 목표는 부모님(자람교무실)만 고칠 수 있어요.'),
  msDelete: id => parentOnly(() => {
    const [cid, mid] = String(id || '').split('|');
    const p = courseOf(cid); if (!p) return;
    const cur = msOf(p).list.find(m => String(m.id) === String(mid));
    if (!cur) return;
    confirmDialog('중간 목표를 지울까요?', `「${cur.name}」 목표를 지워요. 학습 기록과 진도는 그대로 남아요.`, '지우기', () => {
      if (!Array.isArray(p.milestones)) p.milestones = msOf(p).list.map(m => ({ ...m }));
      p.milestones = p.milestones.filter(m => String(m.id) !== String(mid));
      p.u = Date.now();
      toast('중간 목표를 지웠어요.');
      save();
    }, true);
  }, '중간 목표는 부모님(자람교무실)만 지울 수 있어요.'),
  msReset: id => parentOnly(() => {
    const p = courseOf(id); if (!p) return;
    confirmDialog('자동 중간 목표로 되돌릴까요?', '부모님이 고친 중간 목표가 지워지고 교재 분량에 맞춘 기본 목표(25·50·75·100%)로 다시 보여요. 학습 기록과 진도는 그대로예요.', '되돌리기', () => {
      delete p.milestones;
      p.u = Date.now();
      toast('자동 중간 목표로 되돌렸어요.');
      save();
    }, true);
  }, '중간 목표는 부모님(자람교무실)만 바꿀 수 있어요.'),
  rewardForm: id => parentOnly(() => rewardFormSheet(id), '특별 보상은 부모님(자람교무실)만 정할 수 있어요.'),
  /* ---- 3단계: 별 포인트 · 소원함 ---- */
  openWish: () => { closeSheet(); UI.page = 'wish'; saveLocalOnly(); render({ keepScroll: false }); },
  /* ---- 4단계: 나눔 · 나눔의 정원 · 독서 프로젝트 ---- */
  gardenOpen: () => { closeSheet(); UI.page = 'garden'; saveLocalOnly(); render({ keepScroll: false }); },
  gardenBack: () => { UI.page = 'wish'; saveLocalOnly(); render({ keepScroll: false }); },
  gardenKid: id => { UI.gardenKid = id; saveLocalOnly(); render({ keepScroll: true }); },
  shareGo: () => {
    closeSheet();
    const el = document.getElementById('shareSection');
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    else { UI.page = 'wish'; saveLocalOnly(); render({ keepScroll: false }); }
  },
  shareItemForm: id => parentOnly(() => shareItemFormSheet(id), '나눔 항목은 부모님(자람교무실)만 정할 수 있어요.'),
  shareItemDelete: id => parentOnly(() => {
    const it = shareItemOf(id); if (!it) return;
    confirmDialog('나눔 항목을 지울까요?', `「${it.title}」 나눔 항목을 지워요. 이미 신청·완료한 나눔 기록은 그대로 남아요.`, '지우기', () => {
      removeRec('shareItems', id);
      toast('나눔 항목을 지웠어요.');
      save();
    }, true);
  }, '나눔 항목은 부모님(자람교무실)만 지울 수 있어요.'),
  shareCfgForm: () => parentOnly(() => shareCfgSheet(), '기부 환산·월 한도는 부모님(자람교무실)만 바꿀 수 있어요.'),
  readCfgForm: () => parentOnly(() => readCfgSheet(), '독서 별 포인트는 부모님(자람교무실)만 바꿀 수 있어요.'),
  shareAsk: id => shareAskSheet(id),
  shareApprove: id => parentOnly(() => {
    const r = shareReqOf(id);
    if (!r) return;
    if (r.status !== 'pending') { toast('이미 처리한 나눔 신청이에요.'); return; }
    const stars = Number(r.stars) || 0;
    const bal = pointBalance(r.child);
    if (bal < stars) { toast(`남은 별이 ${stars - bal}개 부족해 승인할 수 없어요.`); return; }
    Object.assign(r, { status: 'approved', charged: 1, approvedAt: Date.now(), decidedAt: Date.now(), u: Date.now() });
    toast(`나눔을 승인했어요. 별 ${stars}개를 썼어요. 실제 기부 뒤 완료 기록을 남겨 주세요.`);
    save();
  }, '나눔 승인은 부모님(자람교무실)만 할 수 있어요.'),
  shareReject: id => parentOnly(() => shareRejectSheet(id), '나눔 승인·반려는 부모님(자람교무실)만 할 수 있어요.'),
  shareCancel: id => {
    const r = shareReqOf(id);
    if (!r) return;
    if (!isParent()) {
      if (r.child !== UI.studentId) { toast('내 나눔 신청만 취소할 수 있어요.'); return; }
      if (r.status !== 'pending') { toast('승인을 기다리는 신청만 취소할 수 있어요.'); return; }
    } else if (r.status !== 'pending' && r.status !== 'approved') {
      toast('승인 전이거나 승인한 나눔 신청만 취소할 수 있어요.'); return;
    }
    const wasCharged = !!r.charged;
    Object.assign(r, { status: 'canceled', charged: 0, decidedAt: Date.now(), u: Date.now() });
    toast(wasCharged ? '나눔 신청을 취소했어요. 별 포인트를 돌려드렸어요.' : '나눔 신청을 취소했어요. 묶여 있던 별은 그대로 남아 있어요.');
    save();
  },
  shareDone: id => parentOnly(() => shareDoneSheet(id), '실제 기부 완료 기록은 부모님(자람교무실)만 할 수 있어요.'),
  bookProject: id => parentOnly(() => bookProjectSheet(bookOf(id)), '독서 프로젝트는 부모님(자람교무실)만 만들 수 있어요.'),
  pointToggle: () => parentOnly(() => {
    S.pointsEnabled = !(S.pointsEnabled !== false);
    if (S.pointsEnabled) syncAllPoints();
    S.stamp = Date.now();
    toast(S.pointsEnabled ? '별 포인트를 켰어요. 오늘 완료한 학습의 별도 함께 챙겨요.' : '별 포인트를 껐어요. 기록은 그대로 남고 화면에서만 숨겨져요.');
    save();
    settingsSheet();
  }, '별 포인트 설정은 부모님(자람교무실)만 바꿀 수 있어요.'),
  pointCfgForm: () => parentOnly(() => pointCfgSheet(), '별 포인트 지급량은 부모님(자람교무실)만 바꿀 수 있어요.'),
  wishForm: id => parentOnly(() => wishFormSheet(id), '보상 항목은 부모님(자람교무실)만 정할 수 있어요.'),
  wishDelete: id => parentOnly(() => {
    const w = (S.wishes || []).find(x => x.id === id);
    if (!w) return;
    confirmDialog('보상을 지울까요?', `「${w.title}」 보상을 소원함에서 지워요. 이미 신청한 소원 기록은 그대로 남아요.`, '지우기', () => {
      removeRec('wishes', id);
      toast('보상을 지웠어요.');
      save();
    }, true);
  }, '보상 항목은 부모님(자람교무실)만 지울 수 있어요.'),
  wishAsk: id => wishAskSheet(id),
  wishApprove: id => parentOnly(() => {
    const r = wishReqList().find(x => x.id === id);
    if (!r) return;
    if (r.status !== 'pending') { toast('이미 처리한 소원 신청이에요.'); return; }
    const bal = pointBalance(r.child);
    if (bal < Number(r.cost)) { toast(`남은 별이 ${Number(r.cost) - bal}개 부족해 승인할 수 없어요. 반려하거나 별이 모일 때까지 기다려 주세요.`); return; }
    Object.assign(r, { status: 'approved', charged: 1, decidedAt: Date.now(), u: Date.now() });
    toast(`소원을 승인했어요. 별 ${Number(r.cost) || 0}개를 썼어요.`);
    save();
  }, '소원 승인은 부모님(자람교무실)만 할 수 있어요.'),
  wishReject: id => parentOnly(() => wishRejectSheet(id), '소원 승인·반려는 부모님(자람교무실)만 할 수 있어요.'),
  wishDone: id => parentOnly(() => {
    const r = wishReqList().find(x => x.id === id);
    if (!r) return;
    if (r.status !== 'approved') { toast('승인한 소원만 보상 완료로 기록할 수 있어요.'); return; }
    Object.assign(r, { status: 'done', doneAt: Date.now(), u: Date.now() });
    toast('보상 완료로 기록했어요.');
    save();
  }, '보상 완료 기록은 부모님(자람교무실)만 할 수 있어요.'),
  wishCancel: id => {
    const r = wishReqList().find(x => x.id === id);
    if (!r) return;
    if (!isParent() && r.child !== UI.studentId) { toast('내 소원 신청만 취소할 수 있어요.'); return; }
    if (r.status !== 'pending') { toast('승인을 기다리는 신청만 취소할 수 있어요.'); return; }
    Object.assign(r, { status: 'canceled', decidedAt: Date.now(), u: Date.now() });
    toast('소원 신청을 취소했어요. 별은 그대로 남아 있어요.');
    save();
  },
  copyCourseFull: id => courseForm(id, true),
  copyToKids: id => copyToKidsSheet(id),
  replan: id => replanSheet(courseOf(id)),
  /* ---- 교육 목표 ---- */
  goalView: id => { UI.goalView = id === 'goal' ? 'goal' : 'course'; saveLocalOnly(); render({ keepScroll: true }); },
  goalForm: id => parentOnly(() => goalFormSheet(id)),
  goalDetail: id => goalDetailSheet(goalOf(id)),
  goalLink: id => parentOnly(() => goalLinkSheet(goalOf(id))),
  goalNewCourse: id => parentOnly(() => { const g = goalOf(id); courseForm('', false, { goalId: id, child: g ? g.child : '' }); }),
  goalCopy: id => parentOnly(() => goalCopySheet(goalOf(id))),
  goalTemplate: () => parentOnly(() => goalTemplateSheet()),
  goalUnlink: id => {
    const [cid, gid] = String(id).split('|');
    parentOnly(() => {
      const p = courseOf(cid), g = goalOf(gid);
      if (!p || !g) return;
      const inGoal = isSheetOpen() && (($('#sheetTitle') || {}).textContent || '') === g.title;
      p.goalId = ''; p.u = Date.now();
      toast('목표 연결을 풀었어요. 교재와 학습 기록은 그대로예요.');
      save();
      if (inGoal) goalDetailSheet(g); else closeSheet();
    });
  },
  goalDelete: id => parentOnly(() => {
    const g = goalOf(id); if (!g) return;
    const n = goalCourses(g).length;
    confirmDialog('목표를 지울까요?', `「${g.title}」 목표를 지워요.${n ? ` 연결된 교재 ${n}개는 그대로 남고 목표 연결만 풀려요.` : ''} 학습 기록은 지우지 않아요.`, '지우기', () => {
      goalCourses(g).forEach(p => { p.goalId = ''; p.u = Date.now(); });
      S.exams.filter(e => e.goalId === id).forEach(e => { e.goalId = ''; e.u = Date.now(); });
      removeRec('goals', id);
      toast('목표를 지웠어요.');
      save();
    }, true);
  }),
  pause: id => { const p = courseOf(id); p.status = p.status === '일시중단' ? '진행 중' : '일시중단'; p.u = Date.now(); if (p.status === '진행 중') syncRepeat(p); closeSheet(); toast(p.status === '일시중단' ? '잠시 멈췄어요.' : '다시 진행해요.'); save(); },
  archive: id => { const p = courseOf(id); p.status = p.status === '완료' ? '진행 중' : '완료'; p.u = Date.now(); closeSheet(); toast(p.status === '완료' ? '완료로 보관했어요.' : '진행 중으로 되돌렸어요.'); save(); },
  removeCourse: id => { const p = courseOf(id); if (!p) return; confirmDialog('교재를 지울까요?', `「${p.title}」의 일정과 학습 기록이 함께 지워져요. 되돌릴 수 없어요.`, '지우기', () => { const bk = p.bookId ? bookOf(p.bookId) : null; removeRec('courses', id); S.tasks = S.tasks.filter(t => t.course !== id); if (bk) { bk.courseId = ''; bk.u = Date.now(); } toast('교재를 지웠어요.'); save(); }, true); },
  taskEdit: id => taskEditSheet(S.tasks.find(t => t.id === id)),
  record: id => { const t = S.tasks.find(x => x.id === id); if (t && t.reviewOf) return reviewSheet(t); recordSheet(t); },
  request: id => requestSheet(S.tasks.find(x => x.id === id)),
  /* ---- 학습 평가 · 복습 ---- */
  gradeAsk: id => gradeAskSheet(S.tasks.find(t => t.id === id)),
  gradeForm: id => parentOnly(() => gradeFormSheet(S.tasks.find(t => t.id === id)), '채점은 부모님(자람교무실)만 할 수 있어요.'),
  gradeResult: id => gradeResultSheet(S.tasks.find(t => t.id === id)),
  gradeClear: id => parentOnly(() => {
    const t = S.tasks.find(x => x.id === id); if (!t) return;
    confirmDialog('채점 기록을 지울까요?', '채점 결과·오답·피드백이 지워져요. 아직 하지 않은 복습 일정도 함께 사라지고, 이미 남긴 복습 기록은 그대로 남아요.', '지우기', () => {
      Object.assign(t, { gradeStatus: '', correct: 0, totalQ: 0, wrongNums: '', gradePhoto: '', feedback: '', gradedAt: '', gradeReqAt: 0, reviewPlan: null, u: Date.now() });
      S.tasks.filter(x => x.reviewOf === `grade:${t.id}` && !x.reviewDone).forEach(x => removeRec('tasks', x.id));
      closeSheet(); toast('채점 기록을 지웠어요.'); save();
    }, true);
  }, '채점 기록은 부모님(자람교무실)만 지울 수 있어요.'),
  /* ---- 시험 결과 ---- */
  examForm: id => parentOnly(() => examFormSheet(id), '시험 결과는 부모님(자람교무실)만 기록할 수 있어요.'),
  examGoal: id => parentOnly(() => { const g = goalOf(id); examFormSheet('', { goalId: id, child: g ? g.child : '' }); }, '시험 결과는 부모님(자람교무실)만 기록할 수 있어요.'),
  examDetail: id => examDetailSheet(examOf(id)),
  examDelete: id => parentOnly(() => {
    const e = examOf(id); if (!e) return;
    const rv = reviewState('exam', e.id);
    confirmDialog('시험 결과를 지울까요?', `「${e.title}」 결과를 지워요.${rv.n ? ' 아직 하지 않은 복습 일정도 함께 사라져요.' : ''}`, '지우기', () => {
      S.tasks.filter(x => x.reviewOf === `exam:${e.id}` && !x.reviewDone).forEach(x => removeRec('tasks', x.id));
      removeRec('exams', id);
      closeSheet(); toast('시험 결과를 지웠어요.'); save();
    }, true);
  }, '시험 결과는 부모님(자람교무실)만 지울 수 있어요.'),
  start: id => { const t = S.tasks.find(x => x.id === id); t.started = Date.now(); t.u = Date.now(); toast('학습 시작! 화이팅이에요.'); save({ keepScroll: true }); },
  /* 원터치 완료·완료 취소 */
  toggleDone: id => {
    const t = S.tasks.find(x => x.id === id); if (!t) return;
    const wasDone = t.status === 'done';
    const pc = pointChildForTask(t);
    const beforeEarn = (pointsOn() && pc) ? pointEarned(pc) : 0;
    UI.celebrate = '';
    let msg;
    if (wasDone) { undotask(t); msg = t.reviewOf ? '복습 완료를 취소했어요.' : '완료를 취소했어요.'; }
    else if (t.reviewOf) {
      completeReview(t);
      UI.celebrate = t.id;
      msg = '복습 완료로 기록했어요. 수고했어요!';
    }
    else {
      completeTask(t);
      UI.celebrate = t.id;
      const bk = t.course ? bookOf(courseOf(t.course)?.bookId) : null;
      msg = bk && bk.status === '완독' ? `『${bk.title}』 완독! 성장기록에 남겼어요.` : '완료! 오늘도 수고했어요.';
    }
    if (pointsOn() && pc) {
      const delta = pointEarned(pc) - beforeEarn;
      if (delta > 0) msg += ` 별 ${delta}개를 받았어요.`;
      else if (delta < 0) msg += ` 별 ${-delta}개도 함께 되돌렸어요.`;
    }
    toast(msg);
    save({ keepScroll: true });
  },
  /* 오늘의 학습 순서 바꾸기 — 아이가 누르는 위/아래 */
  moveTask: id => {
    const [tid, dir] = String(id).split('|');
    const list = todayTasks().map(t => t.id);
    const i = list.indexOf(tid), j = dir === 'up' ? i - 1 : i + 1;
    if (i < 0 || j < 0 || j >= list.length) return;
    [list[i], list[j]] = [list[j], list[i]];
    list.forEach((xid, k) => { const t = S.tasks.find(x => x.id === xid); if (t) { t.seq = k + 1; t.u = Date.now(); } });
    toast(dir === 'up' ? '위로 옮겼어요.' : '아래로 옮겼어요.');
    save({ keepScroll: true });
  },
  editCards: () => { UI.cardTools = !UI.cardTools; saveLocalOnly(); render({ keepScroll: true }); },
  personalForm: id => personalSheet(id),
  openBk: id => { UI.page = 'books'; UI.bkStatus = BOOK_STATUS.includes(id) ? id : '전체'; UI.bkQuery = ''; saveLocalOnly(); render({ keepScroll: false }); },
  requestDetail: id => {
    const r = S.requests.find(x => x.id === id); if (!r) return;
    const t = r.taskId ? S.tasks.find(x => x.id === r.taskId) : null;
    const grading = r.kind === '채점 요청' && t;
    openSheet(`${kidName(r.child)} · ${r.kind}`, `<h3>${E(r.title)}</h3><p style="margin:8px 0 4px">${E(r.text)}</p><small class="muted">${E(r.date)}</small>
      ${t && t.gradeStatus === 'done' ? `<p class="note" style="margin-top:10px">이미 채점을 마쳤어요 · 정답 ${t.correct}/${t.totalQ} · ${gradePct(t)}%</p>` : ''}
      <div class="pills" style="margin-top:14px">${grading && t.gradeStatus !== 'done' && isParent() ? btn('채점하기', 'gradeForm', t.id, 'primary sm') : ''}
      ${grading && t.gradeStatus === 'done' ? btn('채점 결과 보기', 'gradeResult', t.id, 'primary sm') : ''}
      ${btn('답 남기기', 'replyReq', r.id, 'sm')}${btn('확인 완료', 'closeReq', r.id, 'sm')}</div>`);
  },
  replyReq: id => { const r = S.requests.find(x => x.id === id); if (r) replySheet(r); },
  closeReq: id => { const r = S.requests.find(x => x.id === id); if (r) { r.closed = true; r.u = Date.now(); closeSheet(); toast('확인했어요.'); save(); } },
  agendaDetail: key => {
    const [type, id] = key.split(':');
    if (type === 'task') { const t = S.tasks.find(x => x.id === id); if (t) { const p = courseOf(t.course);
      const btns = t.reviewOf
        ? btn(t.reviewDone ? '복습 기록 보기' : '복습 완료 기록', 'record', t.id, 'primary sm')
        : (isParent() ? btn('이날 학습 조정', 'taskEdit', t.id, 'sm') + (t.status === 'done' ? btn(t.gradeStatus === 'done' ? '채점 기록' : '채점', 'gradeForm', t.id, 'sm soft') : '') : (t.gradeStatus === 'done' ? btn('채점 결과 보기', 'gradeResult', t.id, 'sm soft') : btn('학습 기록', 'record', t.id, 'primary sm')));
      openSheet(t.reviewOf ? '복습 자세히' : '학습 자세히', `<article class="task"><div class="task-title">${E(taskName(t))}</div><div class="task-meta">${E([kidName(t.child), timeRange(t), t.reviewOf ? '' : placesOf(p).join('·'), taskDetail(t), taskMinLabel(t), t.reviewDone ? '복습 완료' : t.status === 'done' ? '완료' : '예정'].filter(Boolean).join(' · '))}</div>${t.reviewMemo ? `<p class="muted" style="font-size:13px;margin-top:6px">복습 메모 · ${E(t.reviewMemo)}</p>` : ''}</article><div class="pills" style="margin-top:12px">${btns}${t.reviewOf ? '' : btn('기록 보기', 'goto', 3, 'sm ghost')}</div>`); } }
    else { const e = S.events.find(x => x.id === id); if (e) openSheet('일정 자세히', `<h3>${E(e.title)}</h3><p class="muted">${E([fmtKR(e.date), timeRange(e), e.child ? kidName(e.child) : e.kind, e.note].filter(Boolean).join(' · '))}</p>${e.series ? `<p class="muted" style="font-size:13px">↻ ${E(repeatLabel(e))} 반복 · ${E(e.until)}까지</p>` : ''}<div class="pills" style="margin-top:12px">${isParent() ? btn('고치기', 'eventForm', e.id, 'sm') : ''}</div>`); }
  },
  eventForm: id => eventSheet(id),
  deleteEvent: id => deleteEventSheet(S.events.find(x => x.id === id)),
  deleteEventOne: id => {
    removeRec('events', id); closeSheet();
    toast('일정을 지웠어요.'); save();
  },
  deleteEventAfter: id => {
    const e = S.events.find(x => x.id === id); if (!e) { closeSheet(); return; }
    const list = S.events.filter(x => x.series === e.series && x.date >= e.date);
    list.forEach(x => removeRec('events', x.id));
    closeSheet();
    toast(`이후 반복 ${list.length}건을 지웠어요.`); save();
  },
  breakForm: () => breakSheet(),
  deleteBreak: id => { removeRec('breaks', id); toast('휴일을 지웠어요.'); save(); },
  noteForm: id => noteSheet(id),
  deleteNote: id => confirmDialog('기록을 지울까요?', '고른 기록만 지워져요.', '지우기', () => { removeRec('notes', id); toast('기록을 지웠어요.'); save(); }, true),
  /* ---- 6순위: 성장 리포트 · 마음 · 격려 · 포트폴리오 ---- */
  rpKind: id => {
    UI.rpKind = REPORT_KINDS.some(k => k[0] === id) ? id : 'month';
    UI.rpAnchor = TODAY();
    saveLocalOnly(); render({ keepScroll: true });
  },
  rpPrev: () => { rpShift(-1); saveLocalOnly(); render({ keepScroll: true }); },
  rpNext: () => { rpShift(1); saveLocalOnly(); render({ keepScroll: true }); },
  rpToday: () => { UI.rpAnchor = TODAY(); saveLocalOnly(); render({ keepScroll: true }); },
  gKind: id => { UI.gKind = GKINDS.some(k => k[0] === id) ? id : 'all'; saveLocalOnly(); render({ keepScroll: true }); },
  gView: id => { UI.gView = GVIEWS.some(v => v[0] === id) ? id : 'list'; saveLocalOnly(); render({ keepScroll: true }); },
  moodForm: id => moodSheet(id || (isParent() ? (UI.homeChild || '') : UI.studentId)),
  moodDelete: id => {
    const child = id || (isParent() ? (UI.homeChild || '') : UI.studentId);
    if (!moodOf(child)) { closeSheet(); return; }
    confirmDialog('오늘 마음을 지울까요?', '오늘 남긴 마음만 지워요. 지난 날의 마음 기록은 그대로 남아요.', '지우기', () => {
      try { removeMood(child); toast('오늘 마음을 지웠어요.'); save(); } catch (e) { toast(e.message); }
    }, true);
  },
  cheerForm: id => parentOnly(() => cheerFormSheet(id || ''), '격려 메시지는 부모님(자람교무실)만 쓸 수 있어요.'),
  cheerDelete: id => parentOnly(() => {
    const c = cheerList().find(x => x.id === id);
    if (!c) return;
    confirmDialog('격려 메시지를 지울까요?', `「${c.text.slice(0, 40)}${c.text.length > 40 ? '…' : ''}」 메시지를 지워요. 되돌릴 수 없어요.`, '지우기', () => {
      try { deleteCheer(id); toast('격려 메시지를 지웠어요.'); save(); } catch (e) { toast(e.message); }
    }, true);
  }, '격려 메시지는 부모님(자람교무실)만 지울 수 있어요.'),
  cheerThanks: id => {
    const c = cheerList().find(x => x.id === id);
    if (!c) return;
    if (!isParent() && c.child && c.child !== UI.studentId) { toast('내게 온 격려에만 마음을 전할 수 있어요.'); return; }
    thankCheer(c);
    toast('고마운 마음을 전했어요. ♥');
    save({ keepScroll: true });
  },
  cheerList: () => cheerListSheet(),
  cheerManage: () => cheerManageSheet(),
  photoOpen: id => photoBigSheet(id),
  gotoDay: id => {
    const [date, child] = String(id || '').split('|');
    if (!date) return;
    closeSheet();
    UI.page = ''; UI.tab = 2; UI.view = 'day'; UI.day = date;
    if (isParent() && child) UI.filter = child;
    saveLocalOnly(); render({ keepScroll: false });
  },
  /* ---- 자람책장 ---- */
  openBooks: () => { UI.page = 'books'; UI.bkQuery = ''; saveLocalOnly(); render({ keepScroll: false }); },
  closeBooks: () => { UI.page = ''; saveLocalOnly(); render({ keepScroll: false }); },
  bkStatus: id => { UI.bkStatus = BOOK_STATUS.includes(id) ? id : '전체'; saveLocalOnly(); render({ keepScroll: true }); },
  bookForm: id => bookForm(id),
  bookDetail: id => bookDetailSheet(bookOf(id)),
  bookPlan: id => bookPlanSheet(bookOf(id)),
  bookRead: id => readSheet(bookOf(id)),
  bookFinish: id => finishBookSheet(bookOf(id)),
  bookUnfinish: id => {
    const b = bookOf(id); if (!b) return;
    confirmDialog('완독을 취소할까요?', '다시 읽는 중으로 돌아가요. 이 책으로 자동 남긴 완독 기록도 성장기록에서 함께 빠져요(독후활동은 그대로 남아요).', '완독 취소', () => {
      b.status = '읽는 중'; b.finished = ''; b.u = Date.now();
      const note = b.finishNote ? S.notes.find(n => n.id === b.finishNote) : null;
      if (note) { b.finishNote = ''; removeRec('notes', note.id); }
      const c = bookCourseOf(b);
      if (c && c.status === '완료') { c.status = '진행 중'; c.u = Date.now(); }
      revokeBookFinishPoint(b);
      toast('다시 읽는 중으로 돌렸어요.'); save();
    }, true);
  },
  bookReview: id => bookReviewSheet(bookOf(id)),
  bookDelete: id => {
    const b = bookOf(id); if (!b) return;
    const c = bookCourseOf(b);
    confirmDialog('책장에서 뺄까요?', `「${b.title}」의 독서 계획과 시간표 학습도 함께 빠져요. 성장기록에 남긴 완독·독후활동은 그대로 남아요.`, '빼기', () => {
      if (c) { S.tasks = S.tasks.filter(t => t.course !== c.id); removeRec('courses', c.id); }
      const pg = bookProjectOf(b); if (pg) { pg.bookId = ''; pg.u = Date.now(); }
      removeRec('books', id);
      toast('책장에서 뺐어요.'); save();
    }, true);
  },
  kidForm: id => kidSheet(id),
  schoolForm: () => schoolSheet(),
  checkin: id => {
    const n = S.notes.find(x => x.child === id && x.date === TODAY() && x.kind === '하루 인사');
    if (n) { n.title = n.title === '등교' ? '하교' : '등교'; n.u = Date.now(); }
    else S.notes.push({ id: UID(), u: Date.now(), child: id, date: TODAY(), kind: '하루 인사', title: '등교', text: '', photo: '', author: 'student' });
    save({ keepScroll: true });
  },
  backup: () => doBackup(),
  pinSet: mode => {
    setParentPinSheet(mode === 'change' ? 'change' : 'setup');
  }
};

/* ---------- 이벤트 연결 ---------- */
/* 아이 화면에서 부모가 허용하지 않은 학습계획 등록·수정 버튼은 눌러도 열리지 않는다 */
const PLAN_GUARD = new Set(['courseForm', 'courseMenu', 'copyCourse', 'copyCourseFull', 'copyToKids', 'replan', 'quickPlan', 'quickBulk', 'copyLastWeek', 'quickFavs', 'quickFav', 'pause', 'archive', 'removeCourse']);
document.addEventListener('click', e => {
  const b = e.target.closest('[data-a]');
  if (!b) return;
  const a = b.dataset.a;
  if (!ACTIONS[a]) return;
  e.preventDefault();
  if (PLAN_GUARD.has(a) && !canEditPlans()) { toast('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.'); return; }
  if (PLAN_GUARD.has(a) && !isParent()) {
    const cid = (a === 'courseMenu' || a === 'copyCourse') ? b.dataset.id : '';
    if (cid) { const p = courseOf(cid); if (p && p.child && p.child !== UI.studentId) { toast('다른 아이의 계획은 부모님만 고칠 수 있어요.'); return; } }
  }
  try { ACTIONS[a](b.dataset.id || '', b, e); }
  catch (err) { toast(err.message || '처리하지 못했어요.'); }
});
document.addEventListener('submit', e => {
  const f = e.target;
  if (!(f instanceof HTMLFormElement)) return;
  const handler = FORMS[f.dataset.form];
  if (!handler) return;
  e.preventDefault();
  handler(f);
});
/* 찾기 칸은 글자를 칠 때마다 바로 걸러 준다(포커스는 그대로) */
let findTimer = null;
document.addEventListener('input', e => {
  const t = e.target;
  if (!t || !t.dataset || !t.dataset.u || t.type !== 'search') return;
  const key = t.dataset.u, v = t.value;
  clearTimeout(findTimer);
  findTimer = setTimeout(() => {
    UI[key] = v;
    saveLocalOnly();
    render({ keepScroll: true });
    const el = document.querySelector(`input[data-u="${key}"]`);
    if (el) { el.focus({ preventScroll: true }); try { el.setSelectionRange(v.length, v.length); } catch (err) { } }
  }, 220);
});
document.addEventListener('change', async e => {
  const t = e.target;
  if (t.dataset.u) {
    if (t.dataset.u === 'filter') { UI.filter = t.value; UI.subject = ''; }
    else UI[t.dataset.u] = t.value;
    saveLocalOnly(); render({ keepScroll: true });
    return;
  }
  if (t.id === 'restoreFile' && t.files && t.files[0]) {
    try {
      need(t.files[0].size <= 20 * 1024 * 1024, '백업 파일이 너무 커요.');
      const o = JSON.parse(await t.files[0].text());
      need(validBackup(o), '마음자람홈스쿨 백업 파일인지 확인해 주세요.');
      confirmDialog('백업으로 되살릴까요?', '지금 이 기기의 기록이 백업 내용으로 바뀌어요. 가족 코드로 연결돼 있으면 다른 기기에도 이어져요.', '되살리기', () => {
        S = normalize(o); S.stamp = Date.now(); closeSheet(); toast('백업 내용을 되살렸어요.'); save();
      });
    } catch (err) { toast(err instanceof SyntaxError ? 'JSON 백업 파일을 열 수 없어요.' : err.message); }
    t.value = '';
  }
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && isSheetOpen()) closeSheet(); });
/* 표지 이미지가 없거나 인터넷에서 못 받으면 제목 글씨로 대신 보여 준다 */
document.addEventListener('error', e => {
  const t = e.target;
  if (t && t.tagName === 'IMG' && t.classList.contains('bk-img')) { t.remove(); }
}, true);
/* 구글 북스의 'image not available' 자리 그림(1x 128×170, 2x 575×750)은 걸러 낸다 */
document.addEventListener('load', e => {
  const t = e.target;
  if (!t || t.tagName !== 'IMG' || !t.classList.contains('bk-img')) return;
  const ph = (t.naturalWidth === 128 && t.naturalHeight === 170) || (t.naturalWidth === 575 && t.naturalHeight === 750);
  if (ph && /books\.google\.com/.test(t.src)) t.remove();
}, true);
window.addEventListener('DOMContentLoaded', () => {
  const modal = $('#modal');
  if (modal) modal.addEventListener('click', e => { if (e.target === modal) closeSheet(); });
  boot();
});
