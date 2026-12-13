/* 마음자람홈스쿨 — 5순위 AI 자람교무실
 *
 * 부모(자람교무실)만 쓰는 AI 도우미. AI가 만든 결과는 언제나 '미리보기 → 부모 확인 → 적용'을 거치고,
 * 적용하면 한 번 되돌릴 수 있다. 아이 기기(자람교실)에서는 카드도, 동작도 열리지 않는다.
 *
 * - 요청에는 아이 실명 대신 '아이'만 보낸다(aiScrub). 로컬 적용 때만 그 아이에게 잇는다.
 * - 이 기기 전용 API 키는 localStorage 에만 두고 가족 기록(mj_families)에는 절대 담지 않는다.
 * - 하루 호출 상한(AI_DAILY_LIMIT)과 무료 티어 데이터 학습 안내·동의를 함께 둔다.
 */

const AI_DAILY_LIMIT = 20;
const AI_KEY_LS = 'mj-ai-key';
const AI_CONSENT_LS = 'mj-ai-consent';
const AI_QUOTA_LS = 'mj-ai-quota';
const AI_FREE_NOTICE = '무료 티어 이용 시 입력 내용이 Google 서비스 개선에 활용될 수 있어요.';
const AI_MODEL_LABEL = 'Gemini · gemini-3.5-flash-lite';

const AI_FEATURES = [
  { key: 'toc', icon: '📷', label: '교재 목차 사진 인식', desc: '목차 사진에서 단원·쪽수를 읽어 교재 폼을 채워요' },
  { key: 'plan', icon: '🗓', label: '교육과정 설계', desc: '목표·기간·가용 시간으로 주간·일일 배정 초안' },
  { key: 'worksheet', icon: '✏️', label: '학습지·복습 문제', desc: '단원·오답으로 연습 문제와 해설을 만들어요' },
  { key: 'discussion', icon: '💬', label: '독서 토론 질문', desc: '책장의 책으로 아이와 나눌 발문을 만들어요' },
  { key: 'analysis', icon: '🔍', label: '오답 분석·복습 제안', desc: '오답 번호·사진·메모로 취약점과 복습 일정' },
  { key: 'report', icon: '📊', label: '주간 교육 리포트', desc: '최근 7일 배움을 요약하고 다음 주를 제안해요' }
];
const AI_TASK_LABEL = AI_FEATURES.reduce((o, f) => (o[f.key] = f.label, o), {});

const AI = { draft: null, undo: null, lastAsk: null, lastPhoto: '', retryPhoto: '', lastWorksheet: '', busy: false };

/* ---------- 이 기기 설정(키·동의·호출 수) ---------- */
function aiAllowed() {
  return typeof isParent === 'function' && isParent() && !isChildDevice();
}
function aiGuard() {
  if (!aiAllowed()) {
    const e = new Error('AI 자람교무실은 부모님 기기(자람교무실)에서만 쓸 수 있어요.');
    e.code = 'child_blocked';
    throw e;
  }
}
function aiGet(k) { try { return localStorage.getItem(k) || ''; } catch (e) { return ''; } }
function aiPut(k, v) { try { if (v == null || v === '') localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { } }
function aiKey() { return aiGet(AI_KEY_LS); }
function aiSetKey(v) { aiPut(AI_KEY_LS, String(v || '').trim()); }
function aiConsented() { return aiGet(AI_CONSENT_LS) === '1'; }
function aiSetConsent(on) { aiPut(AI_CONSENT_LS, on ? '1' : ''); }
function aiQuota() {
  let q = null;
  try { q = JSON.parse(aiGet(AI_QUOTA_LS) || 'null'); } catch (e) { q = null; }
  if (!q || q.date !== TODAY() || typeof q.n !== 'number') q = { date: TODAY(), n: 0 };
  return q;
}
function aiQuotaLeft() { return Math.max(0, AI_DAILY_LIMIT - aiQuota().n); }
function aiQuotaBump() {
  const q = aiQuota(); q.n += 1;
  try { localStorage.setItem(AI_QUOTA_LS, JSON.stringify(q)); } catch (e) { }
  return q;
}

/* ---------- 아이 이름 익명화 ---------- */
function aiScrub(value) {
  const names = ((S && S.kids) || []).map(k => String(k.name || '').trim()).filter(n => n.length >= 1 && n !== '아이');
  const walk = v => {
    if (typeof v === 'string') {
      let s = v;
      for (const n of names) s = s.split(n).join('아이');
      return s;
    }
    if (Array.isArray(v)) return v.map(walk);
    if (v && typeof v === 'object') {
      const o = {};
      for (const k of Object.keys(v)) o[k] = walk(v[k]);
      return o;
    }
    return v;
  };
  return walk(value);
}

/* ---------- AI 호출 ---------- */
async function aiCall(task, input, images) {
  aiGuard();
  const q = aiQuota();
  if (q.n >= AI_DAILY_LIMIT) {
    const e = new Error(`오늘 AI 호출 ${AI_DAILY_LIMIT}회를 다 썼어요. 내일 다시 쓸 수 있어요.`);
    e.code = 'quota_local';
    throw e;
  }
  const key = aiKey();
  let res;
  try {
    res = await fetch('api/ai', {
      method: 'POST',
      headers: Object.assign({ 'content-type': 'application/json' }, key ? { 'x-ai-key': key } : {}),
      body: JSON.stringify({ task, input, images: images || [] })
    });
  } catch (e) {
    const err = new Error('AI 서버에 연결하지 못했어요. 인터넷 연결을 확인해 주세요.');
    err.code = 'network';
    throw err;
  }
  let j = null;
  try { j = await res.json(); } catch (e) { j = null; }
  if (!j || typeof j !== 'object') {
    const err = new Error('AI 응답을 읽지 못했어요. 잠시 뒤 다시 시도해 주세요.');
    err.code = 'bad_response';
    throw err;
  }
  if (!j.ok) {
    /* Google 까지 갔다 온 요청(오류 포함)은 사용 횟수에 센다. 키 안내만 한 경우는 세지 않는다 */
    if (!['no_api_key', 'bad_api_key', 'bad_task', 'bad_request', 'method_not_allowed'].includes(j.code)) aiQuotaBump();
    const err = new Error(j.message || 'AI가 답을 만들지 못했어요.');
    err.code = j.code || 'error';
    err.payload = j;
    throw err;
  }
  aiQuotaBump();
  return j;
}

/* ---------- 화면 조각 ---------- */
const aiChildLabel = id => (id ? kidName(id) : '가족 전체');
const aiLeftText = () => `오늘 ${aiQuota().n}/${AI_DAILY_LIMIT}회 · 남은 ${aiQuotaLeft()}회`;

function aiSection() {
  if (!aiAllowed()) return '';
  const q = aiQuota();
  const docs = (S.aiDocs || []).filter(d => d.kind === 'report').slice().sort((a, b) => (b.u || 0) - (a.u || 0));
  const ws = (S.aiDocs || []).filter(d => d.kind === 'worksheet');
  return `<section class="section ai-home">
    <div class="ai-card">
      <div class="ai-head">
        <div class="ai-head-body"><div class="tag">AI 자람교무실</div>
          <h2>선생님의 계획을 AI가 거들어요</h2>
          <p>목차 읽기부터 주간 리포트까지, AI가 만든 초안은 <b>부모가 확인한 뒤에만</b> 교재·일정·기록에 들어가요.</p>
        </div>
        <img src="assets/pose-write-jarami.webp" alt="">
      </div>
      <div class="ai-grid">${AI_FEATURES.map(f => `<button type="button" class="ai-tile" data-a="aiForm" data-id="${f.key}">
        <span class="ai-ic" aria-hidden="true">${f.icon}</span>
        <span class="ai-tx"><b>${E(f.label)}</b><small>${E(f.desc)}</small></span></button>`).join('')}</div>
      <div class="ai-foot">
        <span class="ai-stat">오늘 <b>${q.n}</b>/${AI_DAILY_LIMIT}회</span>
        <span class="ai-stat ${aiKey() ? 'on' : ''}">${aiKey() ? '이 기기 키 사용 중' : '키 미설정'}</span>
        ${docs.length ? `<button type="button" class="mini-link" data-a="aiDoc" data-id="report:${E(docs[0].id)}">최근 리포트 · ${E(fmtMD(docs[0].date))}</button>` : ''}
        ${ws.length ? `<button type="button" class="mini-link" data-a="aiDocs">학습지 ${ws.length}장</button>` : ''}
        <button type="button" class="mini-link" data-a="aiSettings">AI 설정</button>
      </div>
    </div>
  </section>`;
}

function aiSettingsInline() {
  const q = aiQuota();
  return `<section class="section">${sectionHead('AI 자람교무실', btn(aiKey() ? '키·설정 바꾸기' : 'AI 설정', 'aiSettings', '', 'sm soft'))}
    <div class="card" style="box-shadow:none">
      <div class="row"><div><b>${aiKey() ? '이 기기 키가 있어요' : 'AI 키를 아직 넣지 않았어요'}</b>
        <p class="muted" style="font-size:12.5px">${AI_FREE_NOTICE} 서버에 키(GEMINI_API_KEY)가 있으면 이 기기 키 없이도 써요.</p></div>
        <div class="actions">${btn('설정', 'aiSettings', '', 'sm')}</div></div>
      <div class="row"><div><b>오늘 사용</b><p class="muted">${E(aiLeftText())} · 하루 ${AI_DAILY_LIMIT}회까지</p></div></div>
      <div class="row"><div><b>데이터 학습 안내 동의</b><p class="muted">${aiConsented() ? '동의한 기록이 있어요(이 기기).' : '아직 동의하지 않았어요.'}</p></div></div>
    </div></section>`;
}

function aiSettingsSheet() {
  try { aiGuard(); } catch (e) { toast(e.message); return; }
  const q = aiQuota();
  const key = aiKey();
  openSheet('AI 자람교무실 설정', `
    <div class="chips-row">${chip(`오늘 ${q.n}/${AI_DAILY_LIMIT}회`, q.n >= AI_DAILY_LIMIT ? 'pink' : 'line')}${chip(key ? '이 기기 키 저장됨' : '이 기기 키 없음', key ? 'sage' : 'line')}</div>
    <p class="note" style="margin-top:10px">${AI_FREE_NOTICE} AI가 만든 결과는 부모가 확인한 뒤에만 적용돼요.</p>
    <form data-form="aiKey">
      ${fld('이 기기 전용 Gemini API 키', 'key', '', 'password', 'autocomplete="off" spellcheck="false" placeholder="AIza..."')}
      <p class="note" style="margin-top:-2px">이 키는 이 브라우저(localStorage)에만 저장되고, 가족 기록·서버에는 담기지 않아요. 서버에 GEMINI_API_KEY 가 있으면 그 키를 먼저 써요.</p>
      <p class="form-err" role="alert"></p>
      <div class="dialog-foot"><button type="button" data-a="aiKeyClear" class="danger sm">이 기기 키 지우기</button><button type="submit" class="primary sm">이 기기 키 저장</button></div>
    </form>
    <section class="section">${sectionHead('안내·동의')}
      <div class="card" style="box-shadow:none">
        <p class="muted" style="font-size:13px">${aiConsented() ? '무료 티어 데이터 학습 안내에 동의한 기록이 있어요.' : '아직 동의 기록이 없어요. AI를 처음 쓸 때 한 번 확인해요.'}</p>
        <div class="pills">${btn(aiConsented() ? '동의 기록 지우기' : '동의하지 않은 상태로 두기', 'aiConsentClear', '', 'sm' + (aiConsented() ? ' danger' : ' ghost'))}
          <a class="chip line" href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">API 키 발급 안내 ↗</a></div>
      </div></section>
    ${AI.lastAsk ? `<div class="pills">${btn('방금 요청 다시 시도', 'aiRetry', '', 'primary sm')}</div>` : ''}
    <div class="dialog-foot" style="margin-top:12px"><button type="button" class="primary" data-a="close">확인</button></div>`);
}

function aiLimitSheet() {
  openSheet('오늘 AI 사용을 다 했어요', `<p>AI 호출은 하루 ${AI_DAILY_LIMIT}회까지예요. 오늘은 ${aiQuota().n}회를 썼어요.</p>
    <p class="muted" style="font-size:13px;margin-top:8px">내일 다시 쓸 수 있어요. 급하면 교무실에서 직접 계획을 세우거나, 기다리는 동안 다른 기능을 써 보세요.</p>
    <div class="dialog-foot" style="margin-top:12px"><button type="button" class="primary" data-a="close">알겠어요</button></div>`);
}

function aiErrorSheet(e) {
  const code = e.code || 'error';
  const keyNeeded = code === 'no_api_key' || code === 'bad_api_key';
  const titles = {
    no_api_key: 'AI 키를 먼저 설정해 주세요',
    bad_api_key: 'AI 키를 확인해 주세요',
    quota: '무료 사용량이 잠시 넘었어요',
    quota_local: '오늘 AI 사용을 다 했어요',
    blocked: '이 내용으로는 답을 만들기 어려워요',
    bad_response: 'AI 답을 알아보지 못했어요',
    network: 'AI 서버에 연결하지 못했어요',
    upstream: 'AI가 잠시 쉬고 있어요',
    child_blocked: '부모님만 쓸 수 있어요'
  };
  openSheet(titles[code] || 'AI가 답을 만들지 못했어요', `
    <p style="margin-bottom:6px">${E(e.message || '')}</p>
    <p class="chip line" style="margin-top:6px">${E(code)}</p>
    ${keyNeeded ? `<p class="note" style="margin-top:10px">이 기기에서만 쓸 개인 API 키를 넣거나, 배포 설정에 <b>GEMINI_API_KEY</b> 를 넣어 주세요. 키는 이 브라우저에만 저장되고 가족 기록에는 담기지 않아요.</p>
      <div class="pills">${btn('이 기기 키 넣기', 'aiSettings', '', 'primary sm')}${AI.lastAsk ? btn('다시 시도', 'aiRetry', '', 'sm') : ''}
        <a class="chip line" href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">키 발급 안내 ↗</a></div>` : ''}
    ${code === 'quota_local' || code === 'quota' ? `<p class="note" style="margin-top:8px">${AI_FREE_NOTICE} 잠시 뒤 다시 시도하거나 내일 이어서 써 주세요.</p>` : ''}
    <div class="dialog-foot" style="margin-top:12px"><button type="button" class="primary" data-a="close">닫기</button></div>`);
}

/* ---------- 요청 만들기 ---------- */
function aiCoursesFor(childId) {
  return (S.courses || [])
    .map((p, i) => ({ ref: `교재${i + 1}`, p }))
    .filter(x => x.p.status === '진행 중' && (!childId ? !x.p.child : (x.p.child === childId || !x.p.child)));
}

function aiReportStats(childId, from, to) {
  const inRange = t => t.date >= from && t.date <= to && live(t) && (!childId || t.child === childId);
  const ts = S.tasks.filter(inRange);
  const done = ts.filter(t => t.status === 'done');
  const subj = {};
  ts.forEach(t => {
    const p = courseOf(t.course);
    const k = t.reviewOf ? '복습' : (t.personal ? '개인 학습' : (p ? (p.subject || '기타') : '기타'));
    if (!subj[k]) subj[k] = { subject: k, planned: 0, done: 0 };
    subj[k].planned += 1;
    if (t.status === 'done') subj[k].done += 1;
  });
  const days = [];
  for (let d = from; d <= to; d = addD(d, 1)) {
    days.push({ date: d, planned: ts.filter(t => t.date === d).length, done: ts.filter(t => t.date === d && t.status === 'done').length });
  }
  const books = S.books.filter(b => !childId || b.child === childId || !b.child);
  const exams = S.exams.filter(e => e.date >= from && e.date <= to && (!childId || e.child === childId))
    .map(e => ({ title: e.title, subject: e.subject, score: examScoreText(e), pct: examPct(e) }));
  const notes = S.notes.filter(n => n.date >= from && n.date <= to && n.kind !== '하루 인사' && (!childId || n.child === childId))
    .map(n => ({ kind: n.kind, title: n.title }));
  const reviews = ts.filter(t => t.reviewOf);
  return {
    period: { from, to },
    taskSummary: { planned: ts.length, done: done.length, minutes: sum(done, t => Number(t.minutes) || 0) },
    days,
    subjects: Object.values(subj),
    books: {
      reading: books.filter(b => b.status === '읽는 중').map(b => ({ title: b.title, pct: bookProgress(b).pct })),
      finished: books.filter(b => b.status === '완독' && b.finished && b.finished >= from && b.finished <= to).map(b => ({ title: b.title }))
    },
    exams,
    reviews: { planned: reviews.length, done: reviews.filter(t => t.reviewDone || t.status === 'done').length },
    notes
  };
}

async function aiBuild(kind, fd) {
  const childId = val(fd, 'child') || '';
  const images = [];
  const meta = { child: childId, kind };
  let input = { childLabel: childId ? '아이' : '아이들', today: TODAY() };

  if (kind === 'toc') {
    const file = fd.get('photo');
    let dataUrl = '';
    if (file && file.size) {
      dataUrl = await compressPhoto(file, 1280, 0.72);
      AI.lastPhoto = dataUrl;
    } else if (AI.retryPhoto) {
      /* 키를 넣고 '다시 시도'할 때는 방금 고른 사진을 그대로 다시 쓴다 */
      dataUrl = AI.retryPhoto;
      AI.retryPhoto = '';
    }
    need(dataUrl, '목차 사진을 골라 주세요.');
    images.push(dataUrl);
    Object.assign(input, {
      subject: need(val(fd, 'subject'), '과목을 적어 주세요.'),
      goalDate: val(fd, 'goalDate'),
      note: val(fd, 'note')
    });
    meta.subject = input.subject;
    meta.goalDate = input.goalDate;
  } else if (kind === 'plan') {
    const refs = aiCoursesFor(childId);
    const picked = fd.getAll('courseRef').map(String);
    Object.assign(input, {
      goal: need(val(fd, 'goal'), '이번에 이루고 싶은 목표를 적어 주세요.'),
      start: need(val(fd, 'start'), '시작일을 골라 주세요.'),
      end: need(val(fd, 'end'), '목표일을 골라 주세요.'),
      dailyMinutes: Math.max(20, num(fd, 'dailyMinutes') || 120),
      days: [...new Set(fd.getAll('days').map(Number))].filter(n => n >= 0 && n <= 6),
      courses: refs.filter(r => picked.includes(r.ref)).map(r => ({
        ref: r.ref, subject: r.p.subject, title: r.p.title, unit: typeUnit(r.p),
        remain: r.p.finite ? remainQty(r.p) : 0, end: r.p.end || ''
      })),
      extra: val(fd, 'extra')
    });
    need(input.end >= input.start, '목표일은 시작일과 같거나 그 뒤로 골라 주세요.');
    need(input.days.length, '학습할 요일을 하나 이상 골라 주세요.');
    meta.map = {};
    refs.forEach(r => { meta.map[r.ref] = r.p.id; });
    meta.goal = input.goal;
    meta.start = input.start;
    meta.end = input.end;
  } else if (kind === 'worksheet') {
    Object.assign(input, {
      scope: need(val(fd, 'scope'), '범위나 단원을 적어 주세요.'),
      topic: val(fd, 'topic'),
      wrongNums: cleanWrongNums(val(fd, 'wrongNums')),
      count: clamp(num(fd, 'count') || 5, 1, 10),
      level: val(fd, 'level') || '기본',
      note: val(fd, 'note')
    });
    meta.scope = input.scope;
  } else if (kind === 'discussion') {
    const bookId = String(val(fd, 'book') || '').replace(/^b:/, '');
    const b = bookId ? bookOf(bookId) : null;
    Object.assign(input, {
      title: need(val(fd, 'title') || (b && b.title) || '', '책 제목을 적어 주세요.'),
      author: val(fd, 'author') || (b && b.author) || '',
      category: (b && b.category) || '',
      summary: (b && b.memo) || '',
      count: clamp(num(fd, 'count') || 5, 1, 10),
      note: val(fd, 'note')
    });
    meta.bookId = b ? b.id : '';
    meta.title = input.title;
  } else if (kind === 'analysis') {
    const source = val(fd, 'source') || 'manual';
    const [type, id] = source.split(':');
    let rec = null;
    if (type === 'grade') rec = S.tasks.find(t => t.id === id) || null;
    if (type === 'exam') rec = examOf(id);
    const scoreText = rec ? (type === 'grade' ? `${rec.correct}/${rec.totalQ} (${gradePct(rec)}%)` : examScoreText(rec)) : '';
    Object.assign(input, {
      title: need(val(fd, 'title'), '분석할 결과의 이름을 적어 주세요.'),
      subject: val(fd, 'subject'),
      kind: type === 'exam' ? examKindOf(rec) : (type === 'grade' ? '채점' : ''),
      scoreText,
      wrongNums: cleanWrongNums(val(fd, 'wrongNums')),
      note: val(fd, 'note')
    });
    const file = fd.get('photo');
    const dataUrl = (file && file.size) ? await compressPhoto(file, 1100, 0.7) : (rec ? coverSrc(type === 'grade' ? rec.gradePhoto : rec.photo) : '');
    if (dataUrl) { images.push(dataUrl); input.hasImage = true; }
    meta.source = source;
    meta.sourceId = rec ? rec.id : '';
    meta.title = input.title;
    meta.wrongNums = input.wrongNums;
    meta.child = childId || (rec ? rec.child : '');
  } else {
    const from = need(val(fd, 'from'), '기간 시작일을 골라 주세요.');
    const to = need(val(fd, 'to'), '기간 끝날을 골라 주세요.');
    need(to >= from, '기간 끝날은 시작일과 같거나 그 뒤로 골라 주세요.');
    input = Object.assign(input, {
      period: { from, to },
      stats: aiReportStats(childId, from, to),
      focus: val(fd, 'focus')
    });
    meta.from = from;
    meta.to = to;
  }
  return { input: aiScrub(input), images, meta };
}

/* ---------- 폼 ---------- */
function aiForm(kind, prefill) {
  try { aiGuard(); } catch (e) { toast(e.message); return; }
  if (!AI_TASK_LABEL[kind]) return;
  if (aiQuota().n >= AI_DAILY_LIMIT) { aiLimitSheet(); return; }
  if (!S.kids.length) { toast('아이를 먼저 등록해 주세요.'); return; }

  const kids = S.kids.map(k => [k.id, k.name]);
  const childSel = selF('아이', 'child', kids, UI.filter || kids[0][0]);
  const consent = aiConsented()
    ? `<input type="hidden" name="consent" value="1"><p class="note ai-note">${AI_FREE_NOTICE} 부모 확인 뒤 적용에 동의한 기록이 이 기기에 있어요.</p>`
    : `<label class="ai-consent"><input type="checkbox" name="consent"> ${AI_FREE_NOTICE}<br>이 내용을 확인했고, AI가 만든 초안을 제가 확인한 뒤에만 적용하는 데 동의해요.</label>`;

  let fields = '';
  if (kind === 'toc') {
    fields = `<label>목차 사진<input type="file" name="photo" accept="image/*"></label>
      <p class="muted" style="font-size:12.5px;margin-top:-4px">목차 두 쪽이 한 장에 담기게 찍으면 가장 잘 읽어요.</p>` +
      childSel +
      `<div class="cols">${fld('과목', 'subject', '', 'text', 'required maxlength="30" placeholder="예: 수학"')}${fld('목표일 (선택)', 'goalDate', addD(TODAY(), 56), 'date')}</div>` +
      areaF('부모 메모 (선택)', 'note', '');
  } else if (kind === 'plan') {
    const refs = aiCoursesFor(UI.filter || kids[0][0]);
    fields = childSel +
      fld('이번에 이루고 싶은 목표', 'goal', '', 'text', 'required maxlength="80" placeholder="예: 2월까지 초4 수학 1학기 마치기"') +
      `<div class="cols">${fld('시작일', 'start', TODAY(), 'date', 'required')}${fld('목표일', 'end', addD(TODAY(), 28), 'date', 'required')}</div>` +
      fld('하루에 쓸 수 있는 시간 (분)', 'dailyMinutes', 120, 'number', 'min="20" max="600" step="10"') +
      weekdaysF(S.days, '학습할 요일') +
      `<fieldset><legend>지금 쓰는 교재 (고르면 그 교재 일정을 다시 짜요)</legend>
        <div class="checks" id="aiCourseRefs">${aiCourseRefBoxes(refs)}</div></fieldset>` +
      areaF('새로 넣고 싶은 교재·교과 (선택)', 'extra', '');
  } else if (kind === 'worksheet') {
    fields = childSel +
      fld('범위·단원', 'scope', '', 'text', 'required maxlength="80" placeholder="예: 3단원 곱셈, 22~35쪽"') +
      fld('주제·개념 (선택)', 'topic', '', 'text', 'maxlength="60" placeholder="예: 세 자리 수 곱셈"') +
      fld('오답 번호 (선택)', 'wrongNums', '', 'text', 'inputmode="numeric" placeholder="예: 3, 7"') +
      `<div class="cols">${fld('문제 수', 'count', 5, 'number', 'min="1" max="10"')}${selF('난이도', 'level', ['기본', '쉬움', '조금 어려움'], '기본')}</div>` +
      areaF('부모 요청 (선택)', 'note', '');
  } else if (kind === 'discussion') {
    const books = S.books.filter(bookVisible);
    fields = `<label>책장에서 고르기<select name="book"><option value="">직접 입력</option>${books.map(b => `<option value="b:${E(b.id)}">『${E(b.title)}』${b.child ? ' · ' + E(kidName(b.child)) : ''}</option>`).join('')}</select></label>` +
      fld('책 제목', 'title', '', 'text', 'required maxlength="80"') +
      fld('지은이 (선택)', 'author', '', 'text', 'maxlength="60"') +
      childSel +
      fld('질문 수', 'count', 5, 'number', 'min="1" max="10"') +
      areaF('아이의 관심사·최근 느낌 (선택)', 'note', '');
  } else if (kind === 'analysis') {
    const opts = [['manual', '직접 입력']];
    S.tasks.filter(t => t.gradeStatus === 'done').slice().sort((a, b) => String(b.gradedAt || b.date).localeCompare(String(a.gradedAt || a.date))).slice(0, 20)
      .forEach(t => opts.push([`grade:${t.id}`, `채점 · ${taskTitle(t)} (${fmtMD(t.gradedAt || t.date)})`]));
    S.exams.slice().sort((a, b) => String(b.date).localeCompare(String(a.date))).slice(0, 20)
      .forEach(e => opts.push([`exam:${e.id}`, `시험 · ${e.title} (${fmtMD(e.date)})`]));
    fields = selF('분석할 결과', 'source', opts, 'manual') + childSel +
      fld('분석 이름', 'title', '', 'text', 'required maxlength="80" placeholder="예: 수학 3단원 채점"') +
      fld('과목 (선택)', 'subject', '', 'text', 'maxlength="30"') +
      fld('오답 번호 (선택)', 'wrongNums', '', 'text', 'inputmode="numeric" placeholder="예: 3, 7, 12"') +
      areaF('점수·부모 메모 (선택)', 'note', '') +
      picF('오답 사진 (선택)');
  } else {
    fields = `<div class="cols">${selF('아이', 'child', [['', '가족 전체']].concat(kids), UI.filter || '')}${fld('기간 시작', 'from', addD(TODAY(), -6), 'date', 'required')}</div>` +
      fld('기간 끝', 'to', TODAY(), 'date', 'required') +
      areaF('특별히 담고 싶은 것 (선택)', 'focus', '');
  }

  formSheet(AI_TASK_LABEL[kind],
    `<div class="ai-sheet-top"><span class="chip butter">${E(AI_TASK_LABEL[kind])}</span><span class="chip line">${E(aiLeftText())}</span></div>
     <p class="muted" style="font-size:12.5px">AI가 만든 초안은 바로 저장되지 않아요. 미리보기에서 확인하고 <b>적용</b>을 눌러야 반영돼요.</p>` +
    fields + consent,
    'AI에게 물어보기', 'aiAsk', {
    onMount: d => {
      const f = d.querySelector('form');
      f.dataset.kind = kind;
      if (prefill) aiApplyPrefill(f, prefill);
      if (kind === 'plan') {
        const box = f.querySelector('#aiCourseRefs');
        f.elements.child.addEventListener('change', () => { if (box) box.innerHTML = aiCourseRefBoxes(aiCoursesFor(f.elements.child.value)); });
      }
      if (kind === 'discussion') {
        f.elements.book.addEventListener('change', () => {
          const b = bookOf(String(f.elements.book.value).replace(/^b:/, ''));
          if (b) { f.elements.title.value = b.title; f.elements.author.value = b.author || ''; }
        });
      }
      if (kind === 'analysis') {
        const fill = () => {
          const v = String(f.elements.source.value || '');
          const [type, id] = v.split(':');
          const rec = type === 'grade' ? S.tasks.find(t => t.id === id) : type === 'exam' ? examOf(id) : null;
          if (!rec) return;
          if (type === 'grade') {
            f.elements.title.value = taskTitle(rec);
            f.elements.subject.value = (courseOf(rec.course) || {}).subject || '';
            f.elements.wrongNums.value = rec.wrongNums || '';
            f.elements.note.value = rec.feedback || '';
            if (rec.child) f.elements.child.value = rec.child;
          } else {
            f.elements.title.value = rec.title;
            f.elements.subject.value = rec.subject || '';
            f.elements.wrongNums.value = rec.wrongNums || '';
            f.elements.note.value = rec.memo || rec.feedback || '';
            if (rec.child) f.elements.child.value = rec.child;
          }
        };
        f.elements.source.addEventListener('change', fill);
      }
    }
  });
}

function aiCourseRefBoxes(refs) {
  if (!refs.length) return '<small class="muted">아직 등록된 교재가 없어요. 새 교재는 아래에 적어 주세요.</small>';
  return refs.map(r => `<label><input type="checkbox" name="courseRef" value="${E(r.ref)}">${E(r.p.title)}<small class="muted"> · ${E(r.p.subject)}${r.p.finite ? ` · 남은 ${remainQty(r.p)}${typeUnit(r.p)}` : ''}</small></label>`).join('');
}

function aiApplyPrefill(f, prefill) {
  Object.keys(prefill).forEach(name => {
    if (name === 'photo') return;
    const vals = Array.isArray(prefill[name]) ? prefill[name] : [prefill[name]];
    const els = [...f.querySelectorAll(`[name="${name}"]`)];
    els.forEach(el => {
      if (el.type === 'checkbox' || el.type === 'radio') el.checked = vals.includes(el.value);
      else if (vals.length) el.value = vals[0];
    });
  });
}

FORMS.aiAsk = f => runForm(f, async (fd) => {
  aiGuard();
  const kind = f.dataset.kind;
  const consentEl = f.elements.consent;
  if (consentEl && consentEl.type === 'checkbox') {
    need(consentEl.checked, '무료 티어 안내를 확인하고 동의에 체크해 주세요.');
  }
  const values = {};
  for (const [k, v] of fd.entries()) {
    if (k === 'photo') continue;
    if (!values[k]) values[k] = [];
    values[k].push(String(v));
  }
  AI.lastAsk = { kind, values };
  const req = await aiBuild(kind, fd);
  aiSetConsent(true);
  openSheet(AI_TASK_LABEL[kind], `<div class="ai-busy" role="status" aria-live="polite">
      <img src="assets/pose-write-jarami.webp" alt="">
      <p><b>AI가 초안을 만들고 있어요…</b></p>
      <p class="muted" style="font-size:13px">목차를 읽고 계획을 정리하는 데 몇 초 걸려요. 잠시만 기다려 주세요.</p>
      <div class="ai-dots" aria-hidden="true"><i></i><i></i><i></i></div></div>`);
  try {
    const j = await aiCall(kind, req.input, req.images);
    AI.draft = { kind, data: j.data || {}, meta: req.meta, model: j.model || '', at: Date.now() };
    aiPreviewSheet();
  } catch (e) {
    aiErrorSheet(e);
  }
  return 'keep';
});

/* ---------- 미리보기 ---------- */
function aiPreviewSheet() {
  const d = AI.draft;
  if (!d) return;
  try { aiGuard(); } catch (e) { toast(e.message); return; }
  const p = aiPreviewBody(d);
  openSheet(`AI 초안 · ${AI_TASK_LABEL[d.kind] || ''}`, `
    <div class="chips-row">${chip('부모 확인 필요', 'butter')}${chip(aiChildLabel(d.meta.child), 'line')}${d.model ? chip(d.model, 'line') : ''}</div>
    <p class="muted" style="font-size:12.5px;margin-top:6px">쓸 항목만 남기고 <b>적용</b>을 누르면 실제 데이터에 반영돼요. 적용하면 바로 한 번 되돌릴 수 있어요.</p>
    ${p.html}
    ${p.note ? `<p class="note" style="margin-top:10px">${E(p.note)}</p>` : ''}
    <p class="note" style="margin-top:8px">${AI_FREE_NOTICE}</p>
    <p class="form-err" role="alert"></p>
    <div class="dialog-foot"><button type="button" data-a="close">취소</button>
      <button type="button" class="primary" data-a="aiApply">${E(p.applyLabel || '적용')}</button></div>`, { wide: true, noFocus: true });
}

function aiPickRow(idx, title, meta, extra = '') {
  return `<label class="ai-pick"><input type="checkbox" name="pick" value="${idx}" checked>
    <span><b>${E(title)}</b><small>${E(meta)}</small>${extra}</span></label>`;
}

function aiPreviewBody(d) {
  const data = d.data || {};
  if (d.kind === 'toc') {
    const units = Array.isArray(data.units) ? data.units : [];
    const html = `<div class="cols">${fld('교재 이름', 'a_title', data.bookTitle || '', 'text', 'maxlength="100"')}${fld('과목', 'a_subject', data.subject || d.meta.subject || '', 'text', 'maxlength="30"')}</div>
      <p class="muted" style="font-size:13px">${E(data.summary || '')}${data.totalPages ? ` · 전체 ${data.totalPages}쪽` : ''}${data.publisher ? ` · ${E(data.publisher)}` : ''}</p>
      <div class="ai-list">${units.length ? units.map((u, i) => aiPickRow(i,
        [u.unit, u.title].filter(Boolean).join(' '),
        [u.startPage && u.endPage ? `${u.startPage}~${u.endPage}쪽` : '', u.pages ? `${u.pages}쪽` : '', u.note || ''].filter(Boolean).join(' · '))).join('')
        : '<p class="empty">단원을 읽지 못했어요. 사진을 더 밝게 다시 찍어 주세요.</p>'}</div>`;
    return { html, count: units.length, applyLabel: units.length ? `교재 폼에 채우기 (${units.length}단원)` : '적용할 단원 없음' };
  }
  if (d.kind === 'plan') {
    const items = Array.isArray(data.items) ? data.items : [];
    const weeks = Array.isArray(data.weeks) ? data.weeks : [];
    const html = `<p style="font-size:13.5px">${E(data.summary || '')}</p>
      ${weeks.length ? `<div class="ai-weeks">${weeks.map(w => `<span class="ai-week"><b>${E(w.week || '')}</b>${E(w.focus || '')}${w.dailyMinutes ? ` · ${w.dailyMinutes}분` : ''}</span>`).join('')}</div>` : ''}
      <div class="ai-list">${items.length ? items.map((it, i) => aiPickRow(i,
        `${it.subject || ''} · ${it.title || ''}`,
        [`${it.total || 0}${it.unit || ''}`, it.dailyQty ? `하루 ${it.dailyQty}${it.unit || ''}` : '', `${(it.days || []).map(n => WD[n]).join('·')}`, `${it.start || ''} ~ ${it.end || ''}`, it.minutes ? `${it.minutes}분` : ''].filter(Boolean).join(' · '),
        `${it.ref ? `<i class="ai-badge">기존 교재 ${E(it.ref)}</i>` : '<i class="ai-badge new">새 교재</i>'}${it.reason ? `<small class="muted">${E(it.reason)}</small>` : ''}`)).join('')
        : '<p class="empty">배정안을 만들지 못했어요. 기간을 넓혀 다시 물어보세요.</p>'}</div>`;
    return { html, count: items.length, applyLabel: items.length ? `이 계획으로 적용 (${items.length}개)` : '적용할 계획 없음' };
  }
  if (d.kind === 'worksheet') {
    const qs = Array.isArray(data.questions) ? data.questions : [];
    const html = `<label>학습지 제목<input name="a_title" value="${E(data.title || 'AI 학습지')}" maxlength="80"></label>
      ${data.intro ? `<p class="muted" style="font-size:13px">${E(data.intro)}</p>` : ''}
      <div class="ai-list">${qs.length ? qs.map((q, i) => aiPickRow(i, `${q.no || i + 1}. ${q.question || ''}`,
        [q.kind || '', q.answer ? `정답 ${q.answer}` : ''].filter(Boolean).join(' · '),
        q.explanation ? `<small class="muted ai-expl">${E(q.explanation)}</small>` : '')).join('')
        : '<p class="empty">문제를 만들지 못했어요. 범위를 다시 적어 주세요.</p>'}</div>`;
    return { html, count: qs.length, applyLabel: qs.length ? `학습지 저장 (${qs.length}문제)` : '적용할 문제 없음' };
  }
  if (d.kind === 'discussion') {
    const qs = Array.isArray(data.questions) ? data.questions : [];
    const html = `<p style="font-size:13.5px">${E(data.summary || '')}</p>
      <div class="ai-list">${qs.length ? qs.map((q, i) => aiPickRow(i, `${q.no || i + 1}. ${q.question || ''}`,
        [q.why || '', q.followUp ? `이어 묻기: ${q.followUp}` : '', q.activity ? `활동: ${q.activity}` : ''].filter(Boolean).join(' · '))).join('')
        : '<p class="empty">질문을 만들지 못했어요.</p>'}</div>
      <p class="note">${d.meta.bookId ? '고른 책의 독후활동으로 저장해요(성장기록에 함께 남아요).' : '성장기록의 독서 메모로 저장해요.'}</p>`;
    return { html, count: qs.length, applyLabel: qs.length ? `독후활동으로 저장 (${qs.length}개)` : '적용할 질문 없음' };
  }
  if (d.kind === 'analysis') {
    const weak = Array.isArray(data.weaknesses) ? data.weaknesses : [];
    const plan = (data.reviewPlan && data.reviewPlan) || { items: [] };
    const items = Array.isArray(plan.items) ? plan.items : [];
    const html = `<p style="font-size:13.5px">${E(data.summary || '')}</p>
      ${Array.isArray(data.strengths) && data.strengths.length ? `<p class="muted" style="font-size:13px">잘한 점 · ${data.strengths.map(E).join(' / ')}</p>` : ''}
      <div class="ai-list">${weak.map((w, i) => `<div class="ai-weak"><b>${E(w.topic || '')}</b><small>${E([w.evidence, w.advice].filter(Boolean).join(' · '))}</small></div>`).join('')}</div>
      <h3 style="font-size:14px;margin-top:12px">복습 일정 제안</h3>
      ${plan.note ? `<p class="muted" style="font-size:12.5px">${E(plan.note)}</p>` : ''}
      <div class="ai-list">${items.length ? items.map((it, i) => aiPickRow(i, `${fmtShort(it.date)} · ${it.title || '복습'}`,
        [it.focus || '', it.wrongNumbers ? `오답 ${it.wrongNumbers}` : '', it.minutes ? `${it.minutes}분` : ''].filter(Boolean).join(' · '))).join('')
        : '<p class="empty">복습 일정을 만들지 못했어요.</p>'}</div>
      <label class="ai-consent" style="margin-top:8px"><input type="checkbox" name="keepSummary" checked> 분석 요약도 성장기록에 남기기</label>`;
    return { html, count: items.length, applyLabel: items.length ? `복습 일정 적용 (${items.length}일)` : '적용할 복습 없음' };
  }
  const praise = Array.isArray(data.praise) ? data.praise : [];
  const highlights = Array.isArray(data.highlights) ? data.highlights : [];
  const next = Array.isArray(data.nextWeek) ? data.nextWeek : [];
  const html = `<h3 style="font-size:16px">${E(data.title || '주간 교육 리포트')}</h3>
    <p style="font-size:13.5px;margin-top:4px">${E(data.summary || '')}</p>
    ${praise.length ? `<div class="ai-block"><b>칭찬</b><ul class="ai-lines">${praise.map(x => `<li>${E(x)}</li>`).join('')}</ul></div>` : ''}
    ${highlights.length ? `<div class="ai-block"><b>기억할 장면</b><ul class="ai-lines">${highlights.map(x => `<li>${E(x)}</li>`).join('')}</ul></div>` : ''}
    ${next.length ? `<div class="ai-block"><b>다음 주 제안</b><ul class="ai-lines">${next.map(x => `<li><b>${E(x.title || '')}</b> ${E(x.detail || '')}</li>`).join('')}</ul></div>` : ''}
    ${data.closing ? `<p class="note">${E(data.closing)}</p>` : ''}`;
  return { html, count: 1, applyLabel: '리포트 저장' };
}

/* ---------- 적용·되돌리기 ---------- */
function aiSnapshot(keys) {
  const snap = {};
  keys.forEach(k => { snap[k] = JSON.parse(JSON.stringify(S[k] || [])); });
  return snap;
}
function aiRestore(snap) {
  Object.keys(snap).forEach(k => { S[k] = snap[k]; });
}

function aiApply() {
  try { aiGuard(); } catch (e) { toast(e.message); return; }
  const d = AI.draft;
  if (!d) return;
  const m = $('#modal');
  const picks = m ? [...m.querySelectorAll('input[name="pick"]:checked')].map(x => Number(x.value)) : [];
  const errEl = m ? m.querySelector('.form-err') : null;
  const fail = msg => { if (errEl) errEl.textContent = msg; else toast(msg); };
  const data = d.data || {};

  if (d.kind === 'toc') {
    const units = (Array.isArray(data.units) ? data.units : []).filter((u, i) => picks.includes(i));
    if (!units.length) return fail('적용할 단원을 하나 이상 골라 주세요.');
    const title = String((m.querySelector('[name="a_title"]') || {}).value || data.bookTitle || '').trim() || '교재';
    const subject = String((m.querySelector('[name="a_subject"]') || {}).value || d.meta.subject || '').trim() || '기타';
    const total = Math.max(1, sum(units, u => u.pages) || Number(data.totalPages) || 1);
    const end = (d.meta.goalDate && d.meta.goalDate >= TODAY()) ? d.meta.goalDate : addD(TODAY(), 56);
    const memo = units.map(u => [u.unit, u.title].filter(Boolean).join(' ') + (u.startPage && u.endPage ? ` (${u.startPage}~${u.endPage}쪽)` : '')).join('\n').slice(0, 900);
    closeSheet();
    toast('AI가 읽은 목차로 교재 폼을 채웠어요. 확인하고 저장해 주세요.');
    courseForm('', false, { title, subject, child: d.meta.child, type: '페이지형', assign: 'goal', total, end, memo, days: S.days.slice() });
    return;
  }

  if (d.kind === 'plan') {
    const items = (Array.isArray(data.items) ? data.items : []).filter((it, i) => picks.includes(i));
    if (!items.length) return fail('적용할 계획을 하나 이상 골라 주세요.');
    const snap = aiSnapshot(['courses', 'tasks']);
    const made = [], replanned = [], skipped = [];
    items.forEach(it => {
      const days = (Array.isArray(it.days) && it.days.length ? it.days : S.days).map(Number).filter(n => n >= 0 && n <= 6);
      if (!days.length) { skipped.push(it.title); return; }
      const end = (it.end && it.end >= TODAY()) ? it.end : addD(TODAY(), 28);
      const minutes = Math.max(0, Number(it.minutes) || 0);
      const cid = (d.meta.map || {})[it.ref];
      const c = cid ? courseOf(cid) : null;
      if (c) {
        /* 기존 교재 — 아직 시작하지 않은 앞으로의 학습만 새 계획으로 다시 짠다 */
        S.tasks = S.tasks.filter(t => !(t.course === c.id && t.status === 'todo' && !t.actual && t.date >= TODAY()));
        c.days = days; c.end = end; c.minutes = minutes; c.status = '진행 중'; c.u = Date.now();
        const list = planTasks(c, TODAY(), end);
        if (!list.length) { skipped.push(c.title); return; }
        pushTasks(c, list);
        replanned.push(c.title);
      } else {
        const total = Math.max(1, Number(it.total) || 1);
        const type = it.unit === '강' ? '강의형' : it.unit === '단원' ? '단원형' : '페이지형';
        const nc = {
          id: UID(), u: Date.now(), child: d.meta.child, type, assign: 'goal',
          subject: it.subject || '기타', title: String(it.title || 'AI 교재').slice(0, 100), status: '진행 중',
          start: TODAY(), end, initial: 0, total, daily: Math.max(1, Number(it.dailyQty) || 1), weekly: 1,
          minutes, memo: it.reason || '', days, link: '', cover: '', places: ['가정'], generated: '',
          time: '', endTime: '', order: 0, finite: true, goalId: ''
        };
        const list = planTasks(nc, TODAY(), end);
        if (!list.length) { skipped.push(nc.title); return; }
        S.courses.push(nc); pushTasks(nc, list);
        made.push(nc.title);
      }
    });
    if (!made.length && !replanned.length) { aiRestore(snap); return fail('적용할 수 있는 계획이 없어요. 기간이나 요일을 넓혀 다시 물어보세요.'); }
    AI.undo = { snap, label: '교육과정 설계', at: Date.now() };
    save();
    closeSheet();
    aiAppliedSheet({
      title: '교육과정 설계를 반영했어요',
      lines: [
        made.length ? `새 교재 ${made.length}개 · ${made.join(', ')}` : '',
        replanned.length ? `기존 교재 ${replanned.length}개 일정 다시 짬 · ${replanned.join(', ')}` : '',
        `학습일은 오늘부터 목표일까지 휴일·외부 일정을 빼고 배정했어요.`,
        skipped.length ? `배정하지 못한 항목: ${skipped.join(', ')}` : ''
      ].filter(Boolean),
      undo: true
    });
    return;
  }

  if (d.kind === 'worksheet') {
    const qs = (Array.isArray(data.questions) ? data.questions : []).filter((q, i) => picks.includes(i));
    if (!qs.length) return fail('저장할 문제를 하나 이상 골라 주세요.');
    const title = String((m.querySelector('[name="a_title"]') || {}).value || data.title || 'AI 학습지').trim().slice(0, 100);
    const snap = aiSnapshot(['aiDocs']);
    const doc = {
      id: UID(), u: Date.now(), kind: 'worksheet', child: d.meta.child, title, date: TODAY(),
      text: qs.map((q, i) => `${q.no || i + 1}. ${q.question || ''}`).join('\n'),
      data: { intro: data.intro || '', questions: qs }, author: 'parent'
    };
    S.aiDocs.push(doc);
    AI.undo = { snap, label: '학습지', at: Date.now() };
    AI.lastWorksheet = doc.id;
    save();
    closeSheet();
    aiAppliedSheet({
      title: '학습지를 저장했어요',
      lines: [`${doc.title} · ${qs.length}문제`, '성장기록의 AI 기록에서 다시 보고 인쇄할 수 있어요.'],
      undo: true,
      extra: `<div class="pills">${btn('인쇄 · PDF', 'aiPrint', doc.id, 'primary sm')}${btn('학습지 보기', 'aiDoc', 'worksheet:' + doc.id, 'sm')}</div>`
    });
    return;
  }

  if (d.kind === 'discussion') {
    const qs = (Array.isArray(data.questions) ? data.questions : []).filter((q, i) => picks.includes(i));
    if (!qs.length) return fail('저장할 질문을 하나 이상 골라 주세요.');
    const text = qs.map((q, i) => `${q.no || i + 1}. ${q.question || ''}${q.followUp ? `\n   → 이어 묻기: ${q.followUp}` : ''}`).join('\n').slice(0, 1800);
    const snap = aiSnapshot(['notes', 'books']);
    const b = d.meta.bookId ? bookOf(d.meta.bookId) : null;
    if (b) saveBookReview(b, { text, date: TODAY() });
    else {
      S.notes.push({
        id: UID(), u: Date.now(), child: d.meta.child || '', kind: '독서',
        title: `『${d.meta.title || '책'}』 독서 토론 질문`, text, date: TODAY(), photo: '', author: 'parent'
      });
    }
    AI.undo = { snap, label: '독서 토론 질문', at: Date.now() };
    save();
    closeSheet();
    aiAppliedSheet({
      title: '독후활동으로 저장했어요',
      lines: [`${d.meta.title || '책'} · 질문 ${qs.length}개`, b ? '책의 독후활동과 성장기록에 함께 남았어요.' : '성장기록의 독서 메모로 남았어요.'],
      undo: true
    });
    return;
  }

  if (d.kind === 'analysis') {
    const plan = (data.reviewPlan && data.reviewPlan) || { items: [] };
    const items = (Array.isArray(plan.items) ? plan.items : []).filter((it, i) => picks.includes(i));
    if (!items.length) return fail('적용할 복습 날짜를 하나 이상 골라 주세요.');
    const snap = aiSnapshot(['tasks', 'notes']);
    let made = 0;
    items.forEach(it => {
      const date = it.date && it.date >= TODAY() ? it.date : '';
      if (!date) return;
      S.tasks.push({
        id: UID(), u: Date.now(), course: '', child: d.meta.child || '', date, qty: 0, actual: 0, status: 'todo',
        time: '', endTime: '', order: 0, seq: null, minutes: Math.max(0, Number(it.minutes) || 0), personal: 1,
        label: `복습 · ${it.title || d.meta.title || '오답'}`, photo: '', started: 0, finished: '',
        reviewOf: `ai:${d.meta.source || 'manual'}`, reviewKind: 'ai', reviewSrc: d.meta.sourceId || '',
        reviewTitle: it.title || d.meta.title || '', reviewNums: it.wrongNumbers || d.meta.wrongNums || '',
        reviewDone: 0, reviewAt: '', reviewMemo: it.focus || '', reviewPlan: null,
        gradeStatus: '', correct: 0, totalQ: 0, wrongNums: '', gradePhoto: '', feedback: '', gradedAt: '', gradeReqAt: 0
      });
      made += 1;
    });
    if (!made) { aiRestore(snap); return fail('복습 날짜가 모두 지난 날이에요. 다시 물어보세요.'); }
    const keepSummary = m && m.querySelector('[name="keepSummary"]');
    if (!keepSummary || keepSummary.checked) {
      const weak = (Array.isArray(data.weaknesses) ? data.weaknesses : []).map(w => `· ${w.topic || ''} — ${[w.evidence, w.advice].filter(Boolean).join(' / ')}`).join('\n');
      S.notes.push({
        id: UID(), u: Date.now(), child: d.meta.child || '', kind: '관찰·피드백',
        title: `AI 오답 분석 · ${d.meta.title || '오답'}`,
        text: [data.summary || '', weak].filter(Boolean).join('\n').slice(0, 1800),
        date: TODAY(), photo: '', author: 'parent'
      });
    }
    AI.undo = { snap, label: '오답 분석·복습 일정', at: Date.now() };
    save();
    closeSheet();
    aiAppliedSheet({
      title: '복습 일정을 넣었어요',
      lines: [`복습 ${made}일을 아이의 오늘의 학습·시간표에 넣었어요.`, '아이 화면의 오늘의 학습에 바로 보여요.'],
      undo: true
    });
    return;
  }

  /* report */
  const snap = aiSnapshot(['aiDocs']);
  const doc = {
    id: UID(), u: Date.now(), kind: 'report', child: d.meta.child || '',
    title: String(data.title || '주간 교육 리포트').slice(0, 100), date: TODAY(),
    period: { from: d.meta.from, to: d.meta.to },
    text: [data.summary || '', ...(data.praise || []), ...(data.highlights || [])].filter(Boolean).join('\n').slice(0, 3000),
    data: {
      summary: data.summary || '', praise: data.praise || [], highlights: data.highlights || [],
      nextWeek: data.nextWeek || [], closing: data.closing || ''
    },
    author: 'parent'
  };
  S.aiDocs.push(doc);
  AI.undo = { snap, label: '주간 리포트', at: Date.now() };
  save();
  closeSheet();
  aiAppliedSheet({
    title: '주간 리포트를 저장했어요',
    lines: [`${doc.title} · ${fmtMD(d.meta.from)} ~ ${fmtMD(d.meta.to)}`, '성장기록의 AI 기록에서 언제든 다시 볼 수 있어요.'],
    undo: true,
    extra: `<div class="pills">${btn('리포트 보기', 'aiDoc', 'report:' + doc.id, 'primary sm')}${btn('인쇄 · PDF', 'aiPrint', doc.id, 'sm')}</div>`
  });
}

function aiAppliedSheet(opts) {
  openSheet(opts.title, `<div class="ai-done"><span aria-hidden="true">✓</span><p>적용했어요.</p></div>
    <ul class="ai-lines">${(opts.lines || []).map(l => `<li>${E(l)}</li>`).join('')}</ul>
    ${opts.extra || ''}
    ${opts.undo ? `<p class="note" style="margin-top:10px">잘못 됐다면 지금 <b>한 번</b> 되돌릴 수 있어요. 되돌리면 적용 전 상태로 돌아가요.</p>` : ''}
    <div class="dialog-foot">${opts.undo ? '<button type="button" class="danger" data-a="aiUndo">되돌리기</button>' : ''}
      <button type="button" class="primary" data-a="close">확인</button></div>`);
}

function aiUndo() {
  try { aiGuard(); } catch (e) { toast(e.message); return; }
  const u = AI.undo;
  if (!u) { toast('되돌릴 적용이 없어요.'); return; }
  aiRestore(u.snap);
  AI.undo = null;
  closeSheet();
  toast('AI 적용을 되돌렸어요.');
  save();
}

/* ---------- 저장한 AI 기록 보기·인쇄 ---------- */
const aiDocOf = key => {
  const [kind, id] = String(key || '').split(':');
  return (S.aiDocs || []).find(d => d.id === id && d.kind === kind) || (S.aiDocs || []).find(d => d.id === id) || null;
};

function aiDocSheet(key) {
  try { aiGuard(); } catch (e) { toast(e.message); return; }
  const doc = aiDocOf(key);
  if (!doc) return;
  if (doc.kind === 'worksheet') {
    const qs = (doc.data && doc.data.questions) || [];
    openSheet(doc.title, `<div class="chips-row">${chip('AI 학습지', 'butter')}${chip(kidName(doc.child), 'line')}${chip(fmtMD(doc.date), 'line')}</div>
      <p class="muted" style="font-size:13px;margin-top:6px">${E((doc.data && doc.data.intro) || '')}</p>
      <div class="ai-list">${qs.map((q, i) => `<div class="ai-q"><b>${q.no || i + 1}. ${E(q.question)}</b>
        <small>정답 ${E(q.answer)}</small><small class="muted">${E(q.explanation || '')}</small></div>`).join('')}</div>
      <div class="pills" style="margin-top:12px">${btn('인쇄 · PDF', 'aiPrint', doc.id, 'primary sm')}</div>`);
    return;
  }
  const d = doc.data || {};
  openSheet(doc.title, `<div class="chips-row">${chip('주간 리포트', 'butter')}${chip(kidName(doc.child), 'line')}${doc.period ? chip(`${fmtMD(doc.period.from)} ~ ${fmtMD(doc.period.to)}`, 'line') : ''}</div>
    <p style="font-size:13.5px;margin-top:8px">${E(d.summary || '')}</p>
    ${(d.praise || []).length ? `<div class="ai-block"><b>칭찬</b><ul class="ai-lines">${d.praise.map(x => `<li>${E(x)}</li>`).join('')}</ul></div>` : ''}
    ${(d.highlights || []).length ? `<div class="ai-block"><b>기억할 장면</b><ul class="ai-lines">${d.highlights.map(x => `<li>${E(x)}</li>`).join('')}</ul></div>` : ''}
    ${(d.nextWeek || []).length ? `<div class="ai-block"><b>다음 주 제안</b><ul class="ai-lines">${d.nextWeek.map(x => `<li><b>${E(x.title || '')}</b> ${E(x.detail || '')}</li>`).join('')}</ul></div>` : ''}
    ${d.closing ? `<p class="note">${E(d.closing)}</p>` : ''}
    <div class="pills" style="margin-top:12px">${btn('인쇄 · PDF', 'aiPrint', doc.id, 'primary sm')}</div>`);
}

function aiDocsSheet() {
  try { aiGuard(); } catch (e) { toast(e.message); return; }
  const list = (S.aiDocs || []).slice().sort((a, b) => String(b.date).localeCompare(String(a.date)) || (b.u || 0) - (a.u || 0));
  openSheet('AI 기록', `<p class="muted" style="font-size:13px">AI로 만든 주간 리포트와 학습지예요. 부모가 확인하고 저장한 것만 모여 있어요.</p>
    <div class="card" style="box-shadow:none;margin-top:8px">${list.length ? list.map(d => `<div class="row"><div style="flex:1">
      <div class="chips-row">${chip(d.kind === 'report' ? '주간 리포트' : '학습지', 'butter')}${chip(kidName(d.child), 'line')}</div>
      <h3 style="margin-top:3px">${E(d.title)}</h3>
      <p class="muted">${E([fmtMD(d.date), d.data && d.data.questions ? `${d.data.questions.length}문제` : ''].filter(Boolean).join(' · '))}</p></div>
      <div class="actions">${btn('보기', 'aiDoc', d.kind + ':' + d.id, 'sm soft')}</div></div>`).join('') : emptyBox('아직 저장한 AI 기록이 없어요.')}</div>`);
}

function buildAiDocPrint(doc) {
  if (!doc) return;
  const d = doc.data || {};
  const foot = `<p class="p-foot">${E(S.school)} · 마음자람홈스쿨 AI ${doc.kind === 'worksheet' ? '학습지' : '주간 리포트'}</p>`;
  if (doc.kind === 'worksheet') {
    const qs = d.questions || [];
    $('#printView').innerHTML = `<h1>${E(doc.title)}</h1>
      <p class="p-sub">${E(kidName(doc.child))} · ${E(fmtKR(doc.date))}${d.intro ? ' · ' + E(d.intro) : ''}</p>
      <table><tr><th style="width:12mm">번호</th><th>문제</th></tr>
      ${qs.map((q, i) => `<tr><td>${E(q.no || i + 1)}</td><td>${E(q.question)}</td></tr>`).join('')}</table>
      <h2>정답과 해설</h2>
      <table><tr><th style="width:12mm">번호</th><th style="width:30mm">정답</th><th>해설</th></tr>
      ${qs.map((q, i) => `<tr><td>${E(q.no || i + 1)}</td><td>${E(q.answer)}</td><td>${E(q.explanation || '')}</td></tr>`).join('')}</table>
      ${foot}`;
    return;
  }
  $('#printView').innerHTML = `<h1>${E(doc.title)}</h1>
    <p class="p-sub">${E(kidName(doc.child))} · ${E(doc.period ? `${fmtKR(doc.period.from)} ~ ${fmtKR(doc.period.to)}` : fmtKR(doc.date))}</p>
    <h2>이번 주 배움</h2><p>${E(d.summary || '')}</p>
    ${(d.praise || []).length ? `<h2>칭찬</h2><ul>${d.praise.map(x => `<li>${E(x)}</li>`).join('')}</ul>` : ''}
    ${(d.highlights || []).length ? `<h2>기억할 장면</h2><ul>${d.highlights.map(x => `<li>${E(x)}</li>`).join('')}</ul>` : ''}
    ${(d.nextWeek || []).length ? `<h2>다음 주 제안</h2><table><tr><th style="width:40mm">무엇을</th><th>어떻게</th></tr>
      ${d.nextWeek.map(x => `<tr><td><b>${E(x.title || '')}</b></td><td>${E(x.detail || '')}</td></tr>`).join('')}</table>` : ''}
    ${d.closing ? `<p>${E(d.closing)}</p>` : ''}
    ${foot}`;
}
function aiPrint(id) {
  try { aiGuard(); } catch (e) { toast(e.message); return; }
  const doc = aiDocOf(id);
  if (!doc) return;
  buildAiDocPrint(doc);
  window.print();
}

/* ---------- 동작 등록 ---------- */
Object.assign(ACTIONS, {
  aiForm: kind => aiForm(kind),
  aiApply: () => aiApply(),
  aiUndo: () => aiUndo(),
  aiDoc: key => aiDocSheet(key),
  aiDocs: () => aiDocsSheet(),
  aiSettings: () => aiSettingsSheet(),
  aiKeyClear: () => { if (!aiAllowed()) { toast('AI 자람교무실은 부모님 기기에서만 쓸 수 있어요.'); return; } aiSetKey(''); toast('이 기기 API 키를 지웠어요.'); aiSettingsSheet(); },
  aiConsentClear: () => { if (!aiAllowed()) { toast('AI 자람교무실은 부모님 기기에서만 쓸 수 있어요.'); return; } aiSetConsent(false); toast('데이터 학습 안내 동의 기록을 지웠어요.'); aiSettingsSheet(); },
  aiRetry: () => { const a = AI.lastAsk; AI.retryPhoto = a && a.kind === 'toc' ? (AI.lastPhoto || '') : ''; closeSheet(); if (a) aiForm(a.kind, a.values); },
  aiPrint: id => aiPrint(id)
});

FORMS.aiKey = f => runForm(f, async (fd) => {
  const key = need(val(fd, 'key'), 'API 키를 붙여 넣어 주세요.');
  need(key.length >= 20 && /^[A-Za-z0-9_\-.]{20,200}$/.test(key), 'API 키 형식이 올바르지 않아요. Google AI Studio에서 받은 키를 그대로 붙여 넣어 주세요.');
  aiSetKey(key);
  toast('이 기기에만 키를 저장했어요. 가족 기록에는 담기지 않아요.');
  setTimeout(() => aiSettingsSheet(), 60);
  return 'keep';
});

/* AI 설정은 교무실 설정 화면에도 한 줄로 보여 준다(forms.js settingsSheet 에서 부른다) */
window.aiSettingsInline = aiSettingsInline;
