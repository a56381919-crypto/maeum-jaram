/* 마음자람홈스쿨 — core: 상태·저장·동기화·공통 도우미 */
'use strict';

/* ---------- 작은 도우미 ---------- */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
const E = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const UID = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
const pad2 = n => String(n).padStart(2, '0');
const ymd = d => `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;
const TODAY = () => ymd(new Date());
const parseD = s => new Date(String(s) + 'T12:00:00');
const addD = (s, n) => { const d = parseD(s); d.setDate(d.getDate() + n); return ymd(d); };
const wdOf = s => parseD(s).getDay();
const weekStart = s => addD(s, -((wdOf(s) + 6) % 7));
const WD = ['일', '월', '화', '수', '목', '금', '토'];
const fmtMD = s => `${Number(s.slice(5, 7))}월 ${Number(s.slice(8))}일`;
const fmtShort = s => `${Number(s.slice(5, 7))}월 ${Number(s.slice(8))}일 (${WD[wdOf(s)]})`;
const fmtKR = s => `${Number(s.slice(0, 4))}년 ${Number(s.slice(5, 7))}월 ${Number(s.slice(8))}일 ${WD[wdOf(s)]}요일`;
const clamp = (n, a, b) => Math.max(a, Math.min(b, n));
const sum = (xs, f = x => x) => xs.reduce((n, x) => n + (Number(f(x)) || 0), 0);

const TYPES = ['페이지형', '강의형', '단원형', '시간형', '횟수형', '반복형', '자유형', '프로젝트형'];
const UNITS = ['쪽', '강', '단원', '분', '회', '회', '회', '단계'];
/* 배정 방식 — 목표일·하루 분량·주간 목표·단원별·반복·자유 (예전 교재는 finite 값으로 되돌려 읽는다) */
const ASSIGNS = [['goal', '목표일 기준'], ['daily', '하루 분량 기준'], ['weekly', '주간 목표 기준'], ['unit', '단원별 학습'], ['repeat', '반복 학습'], ['free', '자유 학습']];
const ASSIGN_HINT = {
  goal: '목표일까지 전체 분량을 학습 요일에 나눠요. 예) 3개월 안에 문제집 완복',
  daily: '매일 정한 분량씩 풀어요. 예) 매일 4쪽씩 풀기',
  weekly: '일주일 목표를 학습 요일에 나눠요. 예) 일주일에 강의 5강',
  unit: '매주 단원과 복습을 함께 잡아요. 예) 매주 1단원과 복습',
  repeat: '분량을 정해 두고 기간 없이 계속 반복해요. 예) 매일 설경 읽기',
  free: '분량을 정하지 않고 한 날 기록만 남겨요.'
};
const ASSIGN_KEYS = ASSIGNS.map(a => a[0]);
const assignOf = p => (p && ASSIGN_KEYS.includes(p.assign)) ? p.assign : (p && p.finite ? 'goal' : 'repeat');
const assignLabel = p => (ASSIGNS.find(a => a[0] === assignOf(p)) || ASSIGNS[0])[1];
const PORTFOLIOS = ['독서', '체험학습', '프로젝트', '시험·자격증', '관찰·피드백', '기타'];
const unitOf = p => UNITS[TYPES.indexOf(p?.type)] || '회';

/* ---------- 마음자람 전용 손그림 일러스트 (assets/illus, 외부 링크 없음) ---------- */
const ILLUS_SUBJECTS = ['국어', '영어', '수학', '한국사', '과학', '사회', '독서', '성경', '음악', '미술', '체육', '기타'];
const ILLUS_SUBJECT_KEY = {
  '국어': 'sub-korean', '영어': 'sub-english', '수학': 'sub-math', '한국사': 'sub-history', '과학': 'sub-science',
  '사회': 'sub-social', '독서': 'sub-reading', '성경': 'sub-bible', '음악': 'sub-music', '미술': 'sub-art',
  '체육': 'sub-pe', '기타': 'sub-etc'
};
const ILLUS_GROWTH = [['grow-seed', '씨앗'], ['grow-sprout', '새싹'], ['grow-leaf', '어린잎'], ['grow-bud', '꽃봉오리'], ['grow-flower', '꽃'], ['grow-fruit', '열매']];
const ILLUS_SET = {
  subjects: Object.values(ILLUS_SUBJECT_KEY),
  growth: ILLUS_GROWTH.map(g => g[0]),
  manage: ['mgr-calendar', 'mgr-checklist', 'mgr-pencil', 'mgr-clock', 'mgr-backpack', 'mgr-bookshelf'],
  reward: ['rew-star', 'rew-trophy', 'rew-medal', 'rew-crown', 'rew-gift', 'rew-wishbox'],
  share: ['share-heart', 'share-donate', 'share-meal', 'share-bookgift', 'share-earth', 'share-hands'],
  menu: ['menu-today', 'menu-journey', 'menu-books', 'menu-wish']
};
/* 그림이 없거나 못 불러오면 기본 그림(default.svg)으로 바꿔 보여 준다 */
const ILLUS_FALLBACK = "this.onerror=null;this.src='assets/illus/default.svg'";
const illusSrc = key => `assets/illus/${String(key || 'default').replace(/[^a-z0-9-]/gi, '') || 'default'}.svg`;
const illusImg = (key, cls = '', alt = '') => `<img class="illus ${cls}" src="${illusSrc(key)}" alt="${E(alt)}" data-illus="${E(key)}" onerror="${ILLUS_FALLBACK}" draggable="false">`;
function subjectIllusKey(subject, title = '') {
  const s = String(subject || '').trim();
  if (ILLUS_SUBJECT_KEY[s]) return ILLUS_SUBJECT_KEY[s];
  const t = s + ' ' + String(title || '');
  if (/한국사|역사/.test(t)) return 'sub-history';
  if (/한자|정보|코딩|컴퓨터|기술|제2외국어/.test(t)) return 'sub-etc';
  if (/어휘|문해|논술|말하기|토론/.test(t)) return 'sub-korean';
  if (/단어|파닉스|리스닝/.test(t)) return 'sub-english';
  if (/연산|사고력/.test(t)) return 'sub-math';
  if (/실험|탐구|생물|화학|물리/.test(t)) return 'sub-science';
  return 'sub-etc';
}
const SUBJECTS = ILLUS_SUBJECTS;
/* 과목별 은은한 카드 바탕색 — 오늘의 학습 카드가 한눈에 구분되게 */
const SUBJECT_CLASS = {
  '국어': 'subj-korean', '영어': 'subj-english', '수학': 'subj-math', '한국사': 'subj-history',
  '과학': 'subj-science', '사회': 'subj-social', '독서': 'subj-reading', '성경': 'subj-bible',
  '음악': 'subj-music', '미술': 'subj-art', '체육': 'subj-pe', '복습': 'subj-review'
};
const subjectClass = s => SUBJECT_CLASS[String(s || '').trim()] || 'subj-etc';
const subjOf = (p) => (p && p.subject) ? p.subject : '기타';
function taskSubject(t) {
  if (!t) return '';
  if (t.personal) return t.subject || (t.reviewOf ? '복습' : '기타');
  const p = courseOf(t.course);
  return (p && p.subject) || t.subject || '';
}
function taskIllusKey(t) {
  if (t && t.personal && t.reviewOf) return 'mgr-checklist';
  const p = t ? courseOf(t.course) : null;
  return subjectIllusKey(taskSubject(t), taskTitle(t));
}
/* 학습 카드에 강조해 보여 줄 오늘의 분량 (개인 학습은 단위를 함께 저장) */
function taskUnit(t) {
  if (t && t.personal) return t.unit || '회';
  return typeUnit(courseOf(t && t.course));
}
/* 아이 스스로 학습계획을 등록·수정할 수 있는지 — 부모가 설정에서 허용했을 때만 */
function canEditPlans() {
  return isParent() || (UI.role === 'student' && !!(S && S.perms && S.perms.kidPlan));
}
function kidPlanGuard() {
  if (canEditPlans()) return true;
  throw new Error('학습계획 등록·수정은 부모님(자람교무실)이 허용한 경우에만 할 수 있어요.');
}

/* ---------- 교육 목표 — 연간·학기·검정고시·한능검·영어 시험·프로젝트 ---------- */
const GOAL_KINDS = ['연간 목표', '학기 목표', '검정고시', '한능검', '영어 시험', '프로젝트', '기타'];
/* 시험일이 정해지는 목표 — 날짜 옆에 '시험일'이라고 적어 준다 */
const GOAL_EXAM_KINDS = ['검정고시', '한능검', '영어 시험'];
const goalKindOf = g => (g && GOAL_KINDS.includes(g.kind) ? g.kind : '기타');

/* ---------- 학습 평가 · 복습 · 시험 결과 ---------- */
const EXAM_KINDS = ['단원평가', '모의고사', '검정고시', '한능검', '영어 기출', '기타'];
const REVIEW_WHEN = [['auto', '오답이 있을 때만'], ['always', '항상 배정'], ['none', '배정 안 함']];
const REVIEW_MODES = [['tomorrow', '내일 1회'], ['spaced', '1·3·7일 간격'], ['custom', '직접 지정 날짜']];
const REVIEW_MODE_LABEL = { tomorrow: '내일 1회', spaced: '1·3·7일', custom: '직접 지정' };
const pctOf = (a, b) => { const n = Number(a) || 0, d = Number(b) || 0; return d > 0 ? clamp(Math.round(n / d * 100), 0, 100) : 0; };
const gradePct = t => pctOf(t && t.correct, t && t.totalQ);
const examPct = e => (e && e.mode === 'score') ? pctOf(e.score, e.scoreMax) : pctOf(e && e.correct, e && e.totalQ);
const examProgress = e => (e && e.mode === 'score')
  ? { n: Math.max(0, Number(e.score) || 0), d: Math.max(1, Number(e.scoreMax) || 100), unit: '점' }
  : { n: Math.max(0, Number(e.correct) || 0), d: Math.max(0, Number(e.totalQ) || 0), unit: '문제' };
const examScoreText = e => (e && e.mode === 'score')
  ? `${Number(e.score) || 0} / ${Number(e.scoreMax) || 100}점 (${examPct(e)}%)`
  : `${Number(e.correct) || 0} / ${Number(e.totalQ) || 0} (${examPct(e)}%)`;
const examKindOf = e => (e && EXAM_KINDS.includes(e.kind) ? e.kind : '기타');
const examOf = id => ((S && id) ? S.exams.find(e => e.id === id) : null) || null;
/* 오답 번호 — '3, 7, 12'처럼 쉼표·空格·가운뎃점 무엇으로 적어도 숫자만 모아 정리한다 */
function cleanWrongNums(v) {
  const list = String(v || '').split(/[^0-9]+/).filter(Boolean).map(Number).filter(n => n > 0 && n < 10000);
  return Array.from(new Set(list)).sort((a, b) => a - b).join(', ');
}
/* 복습 일정 — 내일 1회 / 1·3·7일 간격 / 직접 지정 날짜 */
function reviewDatesFor(mode, custom = []) {
  const raw = mode === 'tomorrow' ? [addD(TODAY(), 1)]
    : mode === 'spaced' ? [addD(TODAY(), 1), addD(TODAY(), 3), addD(TODAY(), 7)]
      : mode === 'custom' ? (Array.isArray(custom) ? custom : []).filter(Boolean)
        : [];
  return Array.from(new Set(raw)).filter(d => d >= TODAY()).sort();
}
/* 채점·시험 결과의 오답을 다시 풀도록 아이의 오늘의 학습·시간표에 복습 학습을 만들다 */
function assignReview(o = {}) {
  const key = `${o.kind}:${o.id}`;
  const dates = reviewDatesFor(o.mode, o.dates);
  if (!o.id || !dates.length) return [];
  const have = new Set(S.tasks.filter(t => t.reviewOf === key).map(t => t.date));
  return dates.filter(d => !have.has(d)).map(date => {
    const t = {
      id: UID(), u: Date.now(), course: '', child: o.child || '', date, qty: 0, actual: 0, status: 'todo',
      time: o.time || '', endTime: '', order: 0, seq: null, minutes: 0, personal: 1,
      label: `복습 · ${o.title || '오늘 학습'}`, photo: '', started: 0, finished: '',
      reviewOf: key, reviewKind: o.kind || '', reviewSrc: o.id, reviewTitle: o.title || '',
      reviewNums: o.wrongNums || '', reviewDone: 0, reviewAt: '', reviewMemo: '', reviewPlan: null,
      gradeStatus: '', correct: 0, totalQ: 0, wrongNums: '', gradePhoto: '', feedback: '', gradedAt: '', gradeReqAt: 0
    };
    S.tasks.push(t);
    return t;
  });
}
const reviewTasksOf = (kind, id) => (S ? S.tasks.filter(t => t.reviewOf === `${kind}:${id}`) : []);
function reviewState(kind, id) {
  const list = reviewTasksOf(kind, id).slice().sort((a, b) => String(a.date).localeCompare(String(b.date)));
  const done = list.filter(t => t.reviewDone || t.status === 'done');
  return { list, n: list.length, done: done.length, all: list.length > 0 && done.length === list.length };
}
const reviewAtLabel = t => {
  const d = t && t.reviewAt ? new Date(t.reviewAt) : null;
  if (!d || isNaN(d)) return '';
  return `${d.getMonth() + 1}월 ${d.getDate()}일 ${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
};
const taskDetail = t => (t && t.reviewOf) ? `복습${t.reviewNums ? ' · 오답 ' + t.reviewNums : ''}` : descOf(t);
function completeReview(t, memo) {
  if (!t) return null;
  if (t.status !== 'done') completeTask(t);
  if (!t.reviewDone) { t.reviewDone = 1; t.reviewAt = new Date().toISOString(); }
  if (memo != null) t.reviewMemo = String(memo).slice(0, 1000);
  t.u = Date.now();
  return t;
}
/* 아이가 채점을 요청하면 교무실 대기 목록에 바로 보이게 한다 */
function requestGrade(t, o = {}) {
  if (!t) return null;
  t.gradeStatus = 'requested';
  t.gradeReqAt = Date.now();
  if (Number(o.totalQ) > 0) t.totalQ = Number(o.totalQ);
  t.u = Date.now();
  const dup = S.requests.find(r => r.taskId === t.id && !r.closed);
  if (!dup) S.requests.push({
    id: UID(), u: Date.now(), child: t.child, title: taskTitle(t), kind: '채점 요청',
    text: o.note || '채점을 받고 싶어요.', date: TODAY(), closed: false, reply: '', taskId: t.id
  });
  else if (o.note) { dup.text = o.note; dup.u = Date.now(); }
  return t;
}

/* ---------- 반복 일정 · 하는 곳 · 시각 ---------- */
const FREQS = [['none', '반복 안 함'], ['weekly', '매주'], ['biweekly', '격주'], ['monthly', '매달']];
const FREQ_LABEL = { weekly: '매주', biweekly: '격주', monthly: '매달' };
const wdOrder = n => (Number(n) + 6) % 7;
const repeatLabel = e => {
  const f = e && e.freq;
  if (!f || f === 'none') return '';
  if (f === 'monthly') return `매달 ${Number(e.dom) || Number(String(e.date || TODAY()).slice(8))}일`;
  const days = (Array.isArray(e.days) && e.days.length ? e.days.slice() : [wdOf(e.date || TODAY())]).sort((a, b) => wdOrder(a) - wdOrder(b));
  return (FREQ_LABEL[f] || '') + ' ' + days.map(d => WD[d]).join('·');
};
function repeatDates(start, freq, days, until, limit = 400) {
  const out = [];
  if (!start || !until || until < start || !freq || freq === 'none') return out;
  if (freq === 'monthly') {
    const dom = Number(start.slice(8));
    let y = Number(start.slice(0, 4)), m = Number(start.slice(5, 7));
    while (out.length <= limit) {
      const dim = new Date(y, m, 0).getDate();
      const d = `${y}-${pad2(m)}-${pad2(Math.min(dom, dim))}`;
      if (d > until) break;
      if (d >= start) out.push(d);
      if (++m > 12) { m = 1; y++; }
    }
    return out;
  }
  const want = (Array.isArray(days) && days.length ? days : [wdOf(start)]).map(Number);
  const w0 = weekStart(start), step = freq === 'biweekly' ? 2 : 1;
  for (let d = start; d <= until && out.length <= limit; d = addD(d, 1)) {
    if (!want.includes(wdOf(d))) continue;
    if (step === 2) {
      const weeks = Math.round(Math.abs(parseD(weekStart(d)) - parseD(w0)) / 604800000);
      if (weeks % 2) continue;
    }
    out.push(d);
  }
  return out;
}
const PLACES = ['가정', '학원', '교회', '학교'];
function placesOf(p) {
  const list = (p && Array.isArray(p.places) ? p.places : []).filter(x => PLACES.includes(x));
  return list.length ? list : ['가정'];
}
function timeRange(x, tight = false) {
  const a = x && x.time, b = x && x.endTime;
  if (!a) return '';
  return b && b > a ? `${a}${tight ? '~' : ' ~ '}${b}` : a;
}

/* ---------- 3단계: 성취와 보상 — 별 포인트 · 소원함 ----------
   - 별 포인트는 자녀마다 따로 쌓여요(순위·경쟁 없음, 벌점 없음).
   - 적립 내역은 pointAwards(지급 기록)에 남고, 같은 key 는 다시 지급하지 않아요.
   - 학습 완료를 취소하면 그 학습 포인트와 오늘 모두 완료 보너스만 되돌리고,
     프로젝트 중간 보상은 한 번 받으면 진도가 내려가도 그대로 남아요.
   - 잔액 = (살아 있는 지급 별 합) - (승인·완료한 소원에 쓴 별). 0 아래로는 내려가지 않아요. */
const POINT_DEFAULT = { task: 5, allToday: 10, p25: 20, p50: 30, p75: 50, p100: 100 };
const POINT_KEYS = ['task', 'allToday', 'p25', 'p50', 'p75', 'p100'];
const PROJ_BANDS = [
  { pct: 25, key: 'p25', name: '새싹' },
  { pct: 50, key: 'p50', name: '어린잎' },
  { pct: 75, key: 'p75', name: '꽃봉오리' },
  { pct: 100, key: 'p100', name: '꽃과 열매' }
];
const DEFAULT_WISHES = [
  ['좋아하는 간식', 10, 'rew-snack'],
  ['가족 영화의 날', 30, 'rew-movie'],
  ['갖고 싶은 책', 40, 'rew-book'],
  ['원하는 놀이 활동', 30, 'rew-play'],
  ['가족 나들이', 80, 'rew-trip']
];
const DEFAULT_WISH_SEED = 1796000000000;
function defaultWishes() {
  return DEFAULT_WISHES.map(([title, cost, icon], i) => ({
    id: 'wish-default-' + (i + 1), u: DEFAULT_WISH_SEED + i, title, cost, icon
  }));
}
/* 4단계 — 독서 별 포인트(오늘 독서 완료 / 책 완독). 기존 pointCfg(학습·여정)는 그대로 둔다 */
const READ_DEFAULT = { day: 5, finish: 30 };
function cleanReadCfg(c) {
  const src = c && typeof c === 'object' ? c : {};
  const pick = (k) => {
    const n = Number(src[k]);
    return (src[k] !== undefined && src[k] !== null && src[k] !== '' && Number.isFinite(n) && n >= 0)
      ? Math.min(9999, Math.round(n)) : READ_DEFAULT[k];
  };
  return { day: pick('day'), finish: pick('finish') };
}
const readCfg = () => cleanReadCfg(S && S.readCfg);
/* 4단계 — 이웃을 위한 나눔(기부) 항목·신청·환산·월 한도 */
const SHARE_DEFAULT = { basisStars: 100, basisKrw: 500, monthlyLimit: 0 };
const SHARE_ICONS = [['share-donate', '기부함'], ['share-meal', '따뜻한 식사'], ['share-bookgift', '책 선물'], ['share-earth', '지구'], ['share-heart', '하트'], ['share-hands', '나눔의 손']];
const SHARE_ICON_KEYS = SHARE_ICONS.map(x => x[0]);
const SHARE_HINTS = { 'share-donate': '따뜻한 마음을 전해요', 'share-meal': '한 끼의 온기를 나눠요', 'share-bookgift': '좋은 책을 건네요', 'share-earth': '지구촌 친구를 도와요', 'share-heart': '작은 마음을 담아요', 'share-hands': '함께 손을 보태요' };
const DEFAULT_SHARE_ITEMS = [
  ['어려운 이웃 돕기', 'share-donate', '따뜻한 마음을 전해요'],
  ['따뜻한 한 끼 나누기', 'share-meal', '한 끼의 온기를 나눠요'],
  ['도움이 필요한 친구에게 책 선물하기', 'share-bookgift', '좋은 책을 건네요'],
  ['지구촌 어린이 돕기', 'share-earth', '지구촌 친구를 도와요'],
  ['직접 정한 나눔 활동', 'share-hands', '함께 손을 보태요']
];
const DEFAULT_SHARE_SEED = 1796000001000;
function defaultShareItems() {
  return DEFAULT_SHARE_ITEMS.map(([title, icon, memo], i) => ({
    id: 'share-default-' + (i + 1), u: DEFAULT_SHARE_SEED + i, title, icon, memo
  }));
}
function cleanShareCfg(c) {
  const src = c && typeof c === 'object' ? c : {};
  const int = (v, def, min, max) => {
    const n = Math.round(Number(v));
    return (v !== undefined && v !== null && v !== '' && Number.isFinite(n) && n >= min && n <= max) ? n : def;
  };
  return {
    basisStars: int(src.basisStars, SHARE_DEFAULT.basisStars, 1, 10000),
    basisKrw: int(src.basisKrw, SHARE_DEFAULT.basisKrw, 1, 1000000),
    monthlyLimit: int(src.monthlyLimit, SHARE_DEFAULT.monthlyLimit, 0, 100000000)
  };
}
const shareCfg = () => cleanShareCfg(S && S.shareCfg);
const shareItemList = () => (S && Array.isArray(S.shareItems) ? S.shareItems : []);
const shareReqList = () => (S && Array.isArray(S.shareReqs) ? S.shareReqs : []);
const SHARE_STATUS = ['pending', 'approved', 'done', 'rejected', 'canceled'];
const shareArt = it => (it && SHARE_ICON_KEYS.includes(it.icon)) ? it.icon : 'share-heart';
/* 별 → 예상 기부 금액(원). 1원 아래는 버린다 */
function shareWon(stars, cfg) {
  const c = cfg || shareCfg();
  return Math.floor((Number(stars) || 0) * c.basisKrw / c.basisStars);
}
const shareReqWon = r => {
  if (!r) return 0;
  const a = Number(r.actualWon);
  return (r.status === 'done' && Number.isFinite(a) && a > 0) ? a : (Number(r.estWon) || 0);
};
const shareStatusLabel = s => ({ pending: '승인 대기', approved: '승인 완료', done: '실제 기부 완료', rejected: '반려', canceled: '취소' }[s] || '신청');
/* 실제 기부가 완료된 나눔만 실적·정원에 들어간다 */
function shareDoneList(child) {
  return shareReqList().filter(r => r.status === 'done' && (!child || r.child === child))
    .sort((a, b) => String(b.realDate || '').localeCompare(String(a.realDate || '')) || (Number(b.doneAt) || 0) - (Number(a.doneAt) || 0));
}
const shareDoneCount = child => shareDoneList(child).length;
const shareDoneWon = child => sum(shareDoneList(child), shareReqWon);
const fmtNum = n => (Number(n) || 0).toLocaleString('ko-KR');
function shareMonthKey(ms) { const d = new Date(Number(ms) || Date.now()); return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}`; }
/* 이번 달에 신청·승인·완료된 나눔 금액(반려·취소는 빠진다) — 월 한도 확인에 쓴다 */
function shareMonthCommitted(child, ms) {
  const mk = shareMonthKey(ms || Date.now());
  return sum(shareReqList().filter(r => r.child === child && ['pending', 'approved', 'done'].includes(r.status) && shareMonthKey(r.requestedAt || r.u) === mk),
    r => r.status === 'done' ? shareReqWon(r) : (Number(r.estWon) || 0));
}
/* 승인·완료된 나눔에 쓴 별(hold 해제 후 확정 차감) */
function shareSpent(child) {
  return sum(shareReqList().filter(r => r.charged && (!child || r.child === child)), r => Number(r.stars) || 0);
}
/* 부모 결정을 기다리는 나눔에 묶인 별 */
function sharePending(child) {
  return sum(shareReqList().filter(r => r.status === 'pending' && (!child || r.child === child)), r => Number(r.stars) || 0);
}
function shareItemOf(id) { return shareItemList().find(it => it.id === id) || null; }
function shareReqOf(id) { return shareReqList().find(r => r.id === id) || null; }
/* 정원에 피어나는 그림 순서 — 완료된 나눔 하나마다 꽃·새싹·잎·화분·나비가 차례로 더해진다 */
const GARDEN_ARTS = ['grow-flower', 'grow-sprout', 'garden-flower-pink', 'grow-leaf', 'garden-flower-yellow', 'grow-bud', 'garden-flower-blue', 'garden-pot', 'grow-flower', 'grow-fruit', 'grow-sprout'];
const gardenArtOf = i => GARDEN_ARTS[((i % GARDEN_ARTS.length) + GARDEN_ARTS.length) % GARDEN_ARTS.length];
function cleanPointCfg(c) {
  const src = c && typeof c === 'object' ? c : {};
  const out = {};
  POINT_KEYS.forEach(k => {
    const n = Number(src[k]);
    out[k] = (src[k] !== undefined && src[k] !== null && src[k] !== '' && Number.isFinite(n) && n >= 0)
      ? Math.min(9999, Math.round(n)) : POINT_DEFAULT[k];
  });
  return out;
}
const pointCfg = () => cleanPointCfg(S && S.pointCfg);
const pointsOn = () => !!S && S.pointsEnabled !== false;
const pointAwardList = () => (S && Array.isArray(S.pointAwards) ? S.pointAwards : []);
const pointAwardByKey = key => pointAwardList().find(a => a.key === key) || null;
const wishReqList = () => (S && Array.isArray(S.wishReqs) ? S.wishReqs : []);
/* 그 아이가 지금까지 받은 별(살아 있는 지급 기록의 합) */
function pointEarned(child) {
  return sum(pointAwardList().filter(a => a.active && (!child || a.child === child)), a => Number(a.amount) || 0);
}
/* 승인·완료한 소원에 쓴 별 */
function pointSpent(child) {
  return sum(wishReqList().filter(r => r.charged && (!child || r.child === child)), r => Number(r.cost) || 0);
}
/* 부모님 결정을 기다리는 소원에 묶여 있는 별 */
function pointPending(child) {
  return sum(wishReqList().filter(r => r.status === 'pending' && (!child || r.child === child)), r => Number(r.cost) || 0);
}
/* 보유 별 포인트 — 0 아래로는 내려가지 않아요(소원 + 승인·완료한 나눔에 쓴 별을 뺀다) */
function pointBalance(child) {
  return Math.max(0, pointEarned(child) - pointSpent(child) - shareSpent(child));
}
/* 지금 새 소원·나눔에 쓸 수 있는 별 = 보유 별 - 승인 대기 중인 별(소원·나눔 모두) */
function pointAvailable(child) {
  return Math.max(0, pointBalance(child) - pointPending(child) - sharePending(child));
}
function pointChildForTask(t) {
  if (!t) return '';
  if (t.child) return t.child;
  if (UI.role === 'student' && UI.studentId) return UI.studentId;
  if (S && S.kids && S.kids.length === 1) return S.kids[0].id;
  return '';
}
function pointTodayTasks(child) {
  return S.tasks.filter(t => t.date === TODAY() && live(t) && (t.child === child || !t.child));
}
const pointTodayKey = child => `today:${child}:${TODAY()}`;
/* 같은 key 의 지급 기록이 있으면 다시 만들지 않고, 취소했던 기록만 되살려요 */
function grantPoint(key, o) {
  if (!pointsOn()) return null;
  if (!Array.isArray(S.pointAwards)) S.pointAwards = [];
  const cur = S.pointAwards.find(a => a.key === key);
  if (cur) {
    if (!cur.active) { cur.active = 1; cur.u = Date.now(); }
    return cur;
  }
  const amount = Math.max(0, Number(o.amount) || 0);
  if (amount <= 0) return null;
  const rec = {
    id: UID(), key, child: o.child || '', kind: o.kind || 'task', band: Math.max(0, Number(o.band) || 0),
    amount, title: String(o.title || '').slice(0, 120), date: o.date || TODAY(), refId: o.refId || '',
    active: 1, u: Date.now()
  };
  S.pointAwards.push(rec);
  return rec;
}
function revokePoint(key) {
  const cur = pointAwardList().find(a => a.key === key);
  if (cur && cur.active) { cur.active = 0; cur.u = Date.now(); return true; }
  return false;
}
/* 오늘의 학습 모두 완료 보너스 — 조건이 깨지면 회수, 다시 채우면 같은 기록을 되살려요 */
function syncTodayBonus(child) {
  if (!pointsOn() || !child) return;
  const ts = pointTodayTasks(child);
  const all = ts.length > 0 && ts.every(t => t.status === 'done');
  if (all) {
    grantPoint(pointTodayKey(child), {
      child, kind: 'today', amount: pointCfg().allToday, title: '오늘의 학습 모두 완료', date: TODAY()
    });
  } else revokePoint(pointTodayKey(child));
}
/* 프로젝트 25/50/75/100% 보상 — 한 번 받은 구간은 진도가 내려가도 그대로 남고 다시 지급하지 않아요 */
function syncProjectBands(p, child) {
  if (!pointsOn() || !p || !child) return;
  const st = projectStats(p), cfg = pointCfg();
  PROJ_BANDS.forEach(b => {
    if (st.pct < b.pct) return;
    const rate = cfg[b.key];
    if (!(rate > 0)) return;
    const key = `proj:${p.id}:${b.pct}:${child}`;
    if (pointAwardByKey(key)) return;
    grantPoint(key, {
      child, kind: 'proj', band: b.pct, amount: rate,
      title: `${p.title} · ${b.pct}% ${b.name}`, refId: p.id, date: TODAY()
    });
  });
}
function syncPointsForTask(t, wasDone) {
  if (!t) return;
  const child = pointChildForTask(t);
  if (pointsOn()) {
    if (t.status === 'done') {
      const cfg = pointCfg();
      if (child && cfg.task > 0) grantPoint('task:' + t.id, {
        child, kind: 'task', amount: cfg.task, title: taskTitle(t), refId: t.id, date: TODAY()
      });
    } else if (wasDone) {
      revokePoint('task:' + t.id);
    }
  }
  if (!pointsOn()) return;
  const kidList = child ? [child] : S.kids.map(k => k.id);
  kidList.forEach(c => syncTodayBonus(c));
  const p = courseOf(t.course);
  if (p && (p.child || child)) syncProjectBands(p, p.child || child);
}
/* ---------- 4단계: 독서 별 포인트 — 오늘 독서(책·날짜별 한 번) · 책 완독(책별 한 번) ---------- */
function readingChildOf(b, fallback) {
  if (b && b.child) return b.child;
  return fallback || '';
}
function syncReadingDayPoint(b, date, fallbackChild) {
  if (!pointsOn() || !b || !b.id) return null;
  const rate = Number(readCfg().day) || 0;
  if (!(rate > 0)) return null;
  const child = readingChildOf(b, fallbackChild);
  if (!child) return null;
  const d = date || TODAY();
  return grantPoint(`read:day:${b.id}:${d}`, {
    child, kind: 'read', amount: rate, title: `『${b.title}』 오늘 독서`, refId: b.id, date: d
  });
}
function revokeReadingDayPoint(b, date) {
  if (!b || !b.id) return false;
  return revokePoint(`read:day:${b.id}:${date || TODAY()}`);
}
function syncBookFinishPoint(b, fallbackChild) {
  if (!pointsOn() || !b || !b.id) return null;
  const rate = Number(readCfg().finish) || 0;
  if (!(rate > 0)) return null;
  const child = readingChildOf(b, fallbackChild);
  if (!child) return null;
  return grantPoint(`read:book:${b.id}`, {
    child, kind: 'book', amount: rate, title: `『${b.title}』 완독`, refId: b.id, date: b.finished || TODAY()
  });
}
function revokeBookFinishPoint(b) {
  if (!b || !b.id) return false;
  return revokePoint(`read:book:${b.id}`);
}
const readingFallback = () => (!isParent() && UI.studentId) ? UI.studentId : '';
/* 학습 완료·취소가 책 읽기 학습이면 오늘 독서 별을 함께 맞춘다 — key 가 (책, 날짜)라 중복 지급이 없다 */
function syncReadingForTask(t) {
  if (!t) return;
  const p = courseOf(t.course);
  if (!p || !p.bookId) return;
  const b = bookOf(p.bookId);
  if (!b) return;
  const d = t.date || TODAY();
  const anyDone = tasksOf(p).some(x => x.date === d && x.status === 'done');
  const child = pointChildForTask(t) || (b && b.child) || '';
  if (anyDone) syncReadingDayPoint(b, d, child);
  else revokeReadingDayPoint(b, d);
}
function syncReadingAllPoints() {
  if (!pointsOn()) return;
  S.tasks.filter(t => t.date === TODAY() && t.status === 'done').forEach(t => {
    const p = courseOf(t.course);
    if (p && p.bookId) { const b = bookOf(p.bookId); if (b) syncReadingDayPoint(b, t.date, pointChildForTask(t)); }
  });
  S.books.forEach(b => { if (b && b.status === '완독') syncBookFinishPoint(b); });
}
/* 별 포인트를 다시 켤 때 오늘 완료한 학습과 지금까지 도달한 프로젝트 구간을 맞춰 줘요 */
function syncAllPoints() {
  if (!pointsOn()) return;
  const cfg = pointCfg();
  S.kids.forEach(k => {
    pointTodayTasks(k.id).forEach(t => {
      const c = pointChildForTask(t);
      const key = 'task:' + t.id;
      if (t.status === 'done' && c === k.id) {
        if (cfg.task > 0) grantPoint(key, { child: k.id, kind: 'task', amount: cfg.task, title: taskTitle(t), refId: t.id, date: TODAY() });
      } else if (t.status !== 'done' && c === k.id) revokePoint(key);
    });
    syncTodayBonus(k.id);
  });
  S.courses.forEach(p => { if (p.child) syncProjectBands(p, p.child); });
  syncReadingAllPoints();
}

/* ---------- 6순위: 마음 기록 · 격려 메시지 · 성장 리포트 ----------
   - 오늘의 마음은 아이(또는 부모)가 하루 한 번 가볍게 고르는 기분이에요. 같은 날 다시 고르면 덮어써요.
   - 격려 메시지는 부모님(자람교무실)만 쓰고 고치고 지울 수 있어요. 아이는 읽고 '고마워요'만 남겨요.
   - 리포트 기간은 주간/월간/학기/연간이고, 학기는 3~8월(1학기) · 9~2월(2학기)이에요. */
const MOODS = [
  ['proud', '뿌듯해요', 'mood-proud'],
  ['joy', '즐거워요', 'mood-joy'],
  ['calm', '차분해요', 'mood-calm'],
  ['tired', '조금 힘들어요', 'mood-tired'],
  ['curious', '궁금해요', 'mood-curious'],
  ['thanks', '감사해요', 'mood-thanks']
];
const MOOD_KEYS = MOODS.map(m => m[0]);
const MOOD_BY_KEY = {};
MOODS.forEach(([key, label, icon]) => { MOOD_BY_KEY[key] = { key, label, icon }; });
const moodDef = k => MOOD_BY_KEY[k] || MOOD_BY_KEY.calm;
const moodList = () => (S && Array.isArray(S.moods) ? S.moods : []);
const cheerList = () => (S && Array.isArray(S.cheers) ? S.cheers : []);
/* 그 아이·그 날의 마음 한 줄 (없으면 null) */
const moodOf = (child, date) => moodList().find(m => (m.child || '') === (child || '') && m.date === (date || TODAY())) || null;
const moodCount = (child, range) => moodList().filter(m => (!child || m.child === child) && (!range || (m.date >= range.from && m.date <= range.to))).length;
/* 마음 남기기 — 같은 날 다시 고르면 덮어쓰고, 아이는 자기 마음만 남길 수 있어요 */
function setMood(child, key, note, date) {
  if (!MOOD_KEYS.includes(key)) throw new Error('오늘의 마음을 골라 주세요.');
  if (!isParent() && (child || '') !== (UI.studentId || '')) throw new Error('내 마음만 남길 수 있어요.');
  const d = date || TODAY();
  let rec = moodOf(child, d);
  if (rec) {
    rec.mood = key;
    if (note != null) rec.note = String(note).slice(0, 200);
    rec.by = isParent() ? 'parent' : 'student';
    rec.u = Date.now();
  } else {
    rec = { id: UID(), u: Date.now(), child: child || '', date: d, mood: key, note: String(note || '').slice(0, 200), by: isParent() ? 'parent' : 'student' };
    S.moods.push(rec);
  }
  return rec;
}
function removeMood(child, date) {
  const rec = moodOf(child, date || TODAY());
  if (!rec) return false;
  if (!isParent() && rec.child !== UI.studentId) throw new Error('내 마음만 지울 수 있어요.');
  removeRec('moods', rec.id);
  return true;
}
/* 격려 메시지 — 최근 것부터. 부모만 쓰고 고치고 지운다 */
function cheerFor(child, limit = 0) {
  const list = cheerList().filter(c => !child || !c.child || c.child === child)
    .sort((a, b) => String(b.date).localeCompare(String(a.date)) || (Number(b.u) || 0) - (Number(a.u) || 0));
  return limit ? list.slice(0, limit) : list;
}
function cheerUnread(child) { return cheerFor(child).filter(c => !c.readAt).length; }
function saveCheer(o = {}) {
  if (!isParent()) throw new Error('격려 메시지는 부모님(자람교무실)만 쓸 수 있어요.');
  const text = String(o.text || '').trim();
  if (!text) throw new Error('격려 메시지를 적어 주세요.');
  const child = o.child || '';
  if (o.id) {
    const cur = cheerList().find(c => c.id === o.id);
    if (!cur) throw new Error('격려 메시지를 찾지 못했어요.');
    Object.assign(cur, { child, text: text.slice(0, 300), date: o.date || cur.date, u: Date.now() });
    return cur;
  }
  const rec = { id: UID(), u: Date.now(), child, text: text.slice(0, 300), date: o.date || TODAY(), author: 'parent', readAt: 0, thanksAt: 0 };
  S.cheers.push(rec);
  return rec;
}
function deleteCheer(id) {
  if (!isParent()) throw new Error('격려 메시지는 부모님(자람교무실)만 지울 수 있어요.');
  if (!cheerList().some(c => c.id === id)) return false;
  removeRec('cheers', id);
  return true;
}
const markCheerRead = c => (c && !c.readAt ? (c.readAt = Date.now(), c.u = Date.now(), c) : c);
const thankCheer = c => {
  if (!c) return c;
  if (!c.readAt) c.readAt = Date.now();
  if (!c.thanksAt) c.thanksAt = Date.now();
  c.u = Date.now();
  return c;
};

/* ---------- 성장 리포트 기간 — 주간 · 월간 · 학기 · 연간 ---------- */
const REPORT_KINDS = [['week', '주간'], ['month', '월간'], ['term', '학기'], ['year', '연간']];
const monthLastDay = (y, m) => new Date(y, m, 0).getDate();
/* 3~8월은 그 해 1학기, 9~12월은 그 해 2학기, 1~2월은 지난해 2학기 */
function termOf(date) {
  const y = Number(String(date).slice(0, 4)), m = Number(String(date).slice(5, 7));
  if (m >= 3 && m <= 8) return { y, n: 1 };
  if (m >= 9) return { y, n: 2 };
  return { y: y - 1, n: 2 };
}
function reportRange(kind, anchor) {
  const a = anchor || TODAY();
  const y = Number(a.slice(0, 4)), m = Number(a.slice(5, 7));
  if (kind === 'week') {
    const f = weekStart(a), t = addD(f, 6);
    return { kind, from: f, to: t, label: `${fmtMD(f)} ~ ${fmtMD(t)}`, short: '주간' };
  }
  if (kind === 'month') {
    return { kind, from: `${y}-${pad2(m)}-01`, to: `${y}-${pad2(m)}-${pad2(monthLastDay(y, m))}`, label: `${y}년 ${m}월`, short: '월간' };
  }
  if (kind === 'term') {
    const tt = termOf(a);
    const from = tt.n === 1 ? `${tt.y}-03-01` : `${tt.y}-09-01`;
    const to = tt.n === 1 ? `${tt.y}-08-31` : `${tt.y + 1}-02-${pad2(monthLastDay(tt.y + 1, 2))}`;
    return { kind, from, to, label: `${tt.y}학년도 ${tt.n}학기 (${tt.n === 1 ? '3~8월' : '9~2월'})`, short: '학기', term: tt };
  }
  return { kind: 'year', from: `${y}-01-01`, to: `${y}-12-31`, label: `${y}년`, short: '연간' };
}
/* 목록용 — '전체'는 기간 제한 없음 */
const rangeOfKind = (kind, anchor) => (!kind || kind === 'all') ? null : reportRange(kind, anchor);
function rpShift(n) {
  const kind = UI.rpKind || 'month', a = UI.rpAnchor || TODAY();
  const y = Number(a.slice(0, 4)), m = Number(a.slice(5, 7));
  if (kind === 'week') UI.rpAnchor = addD(a, 7 * Number(n));
  else if (kind === 'month') { const d = new Date(y, m - 1 + Number(n), 1); UI.rpAnchor = ymd(d); }
  else if (kind === 'term') {
    const tt = termOf(a);
    UI.rpAnchor = Number(n) > 0
      ? (tt.n === 1 ? `${tt.y}-09-01` : `${tt.y + 1}-03-01`)
      : (tt.n === 1 ? `${tt.y - 1}-09-01` : `${tt.y}-03-01`);
  } else UI.rpAnchor = `${y + Number(n)}-01-01`;
}
/* 교재를 끝낸 날 — 남은 분량이 없고 마지막 학습을 마친 날 */
function courseDoneOn(p) {
  if (!p) return '';
  const ts = tasksOf(p).filter(t => t.status === 'done');
  if (!ts.length) return '';
  const done = p.finite && Number(p.total) > 0 ? doneQty(p) >= Number(p.total) : false;
  if (!done && p.status !== '완료') return '';
  return ts.map(t => t.date).sort().pop() || '';
}
/* 리포트·목록에서 쓰는 자녀 조건 — 자녀를 고르지 않으면 온 가족(가족 공통 포함) */
const childPass = child => c => (!child || !c || c === child);
function reportStats(range, child) {
  const pass = childPass(child);
  const inR = d => !range || (!!d && d >= range.from && d <= range.to);
  const tasks = S.tasks.filter(t => live(t) && pass(t.child) && inR(t.date));
  const done = tasks.filter(t => t.status === 'done');
  const days = Array.from(new Set(done.map(t => t.date))).sort();
  const stars = sum(pointAwardList().filter(a => a.active && pass(a.child) && inR(a.date)), a => Number(a.amount) || 0);
  const shareDone = shareReqList().filter(r => r.status === 'done' && pass(r.child) && inR(r.realDate || ymd(new Date(Number(r.doneAt) || Date.now()))));
  const booksDone = S.books.filter(b => b.status === '완독' && pass(b.child) && inR(b.finished))
    .sort((a, b) => String(b.finished || '').localeCompare(String(a.finished || '')));
  /* 읽은 쪽수 — 책 읽기 교재(책장에 이어진 책)와 독서 과목의 쪽 학습 기록을 더한다.
     쪽 기록 없이 기간에 완독한 책은 그 책의 전체 쪽수로 센다. */
  const bookTaskDone = done.filter(t => {
    const p = courseOf(t.course);
    if (!p || typeUnit(p) !== '쪽') return false;
    return !!p.bookId || p.subject === '독서';
  });
  const countedBooks = new Set(bookTaskDone.map(t => (courseOf(t.course) || {}).bookId).filter(Boolean));
  const pagesRead = sum(bookTaskDone, t => t.actual)
    + sum(booksDone.filter(b => !countedBooks.has(b.id) && Number(b.pages) > 0), b => b.pages);
  const moodsIn = moodList().filter(m => pass(m.child) && inR(m.date));
  const cheersIn = cheerList().filter(c => pass(c.child) && inR(c.date));
  const stories = S.notes.filter(n => n.kind !== '하루 인사' && pass(n.child) && inR(n.date));
  const finishedCourses = S.courses.filter(p => pass(p.child) && inR(courseDoneOn(p)));
  const gradedIn = S.tasks.filter(t => t.gradeStatus === 'done' && pass(t.child) && inR(String(t.gradedAt || t.date).slice(0, 10)));
  const examsIn = S.exams.filter(e => pass(e.child) && inR(e.date));
  const photos = [];
  stories.forEach(n => { if (n.photo) photos.push(n.photo); });
  done.forEach(t => { if (t.photo) photos.push(t.photo); if (t.gradePhoto) photos.push(t.gradePhoto); });
  S.exams.filter(e => pass(e.child) && inR(e.date) && e.photo).forEach(e => photos.push(e.photo));
  return {
    range, child, tasks, done, days, stars, shareDone, booksDone, pagesRead,
    moods: moodsIn, cheers: cheersIn, stories, finishedCourses, gradedIn, examsIn, photos,
    moodCounts: MOODS.map(([key, label, icon]) => ({ key, label, icon, n: moodsIn.filter(m => m.mood === key).length })),
    shareWonTotal: sum(shareDone, shareReqWon)
  };
}
/* 과목별 완료 통계 — 완료 학습·분량·학습 일수 */
function subjectStats(range, child) {
  const pass = childPass(child);
  const inR = d => !range || (!!d && d >= range.from && d <= range.to);
  const map = new Map();
  S.tasks.filter(t => live(t) && pass(t.child) && inR(t.date)).forEach(t => {
    const subj = taskSubject(t) || '기타';
    const g = map.get(subj) || { subj, done: 0, total: 0, amount: 0, days: new Set() };
    g.total++;
    if (t.status === 'done') { g.done++; g.amount += Number(t.actual) || 0; g.days.add(t.date); }
    map.set(subj, g);
  });
  return Array.from(map.values()).map(g => ({ subj: g.subj, done: g.done, total: g.total, amount: g.amount, days: g.days.size }))
    .sort((a, b) => b.done - a.done || b.total - a.total || a.subj.localeCompare(b.subj));
}
/* 완독 도서 분야 — 기간에 완독한 책이 없으면 책장 전체(읽는 중 + 완독)로 보여 준다 */
function bookCategoryStats(range, child) {
  const pass = childPass(child);
  const inR = d => !range || (!!d && d >= range.from && d <= range.to);
  const doneBooks = S.books.filter(b => b.status === '완독' && pass(b.child) && inR(b.finished));
  const base = doneBooks.length ? doneBooks : S.books.filter(b => pass(b.child) && b.status !== '읽을 예정');
  const map = new Map();
  base.forEach(b => { const c = (b.category || '기타').trim() || '기타'; map.set(c, (map.get(c) || 0) + 1); });
  return {
    doneBooks, scope: doneBooks.length ? '이 기간에 완독' : '책장 전체',
    total: base.length,
    list: Array.from(map.entries()).map(([cat, n]) => ({ cat, n })).sort((a, b) => b.n - a.n || a.cat.localeCompare(b.cat))
  };
}

/* ---------- 저장 키 · 서버 ---------- */
const LKEY = 'mj-v3-data';
const LUI = 'mj-v3-local';
const SB = { url: 'https://nwvnwhucpfjuplectnij.supabase.co', key: 'sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x' };
const FAMILY_HINT = '가족 코드는 가족끼리만 나누는 열쇠예요. 코드를 아는 사람만 우리 집 기록을 볼 수 있어요.';

/* ---------- 상태 ---------- */
function blankState() {
  return {
    v: 3, school: '마음자람홈스쿨', term: '', days: [1, 2, 3, 4, 5],
    kids: [], courses: [], goals: [], exams: [], tasks: [], events: [], notes: [], requests: [], breaks: [], books: [], aiDocs: [],
    favs: [], perms: { kidPlan: false },
    pointsEnabled: true, pointCfg: { ...POINT_DEFAULT },
    pointAwards: [], wishes: [], wishReqs: [], wishSeed: false,
    readCfg: { ...READ_DEFAULT }, shareCfg: { ...SHARE_DEFAULT }, shareItems: [], shareReqs: [], shareSeed: false,
    moods: [], cheers: [],
    pin: { on: false, hash: '' },
    tombstones: {}, stamp: Date.now()
  };
}
const COLLECTIONS = ['kids', 'courses', 'goals', 'exams', 'tasks', 'events', 'notes', 'requests', 'breaks', 'books', 'aiDocs', 'favs', 'pointAwards', 'wishes', 'wishReqs', 'shareItems', 'shareReqs', 'moods', 'cheers'];

let S = null;
let UI = {
  code: '', rev: 0, role: 'parent', studentId: '', localOnly: false, device: '',
  tab: 0, page: '', day: TODAY(), view: 'week', layout: 'calendar',
  filter: '', subject: '', place: '', phase: '진행 중', week: weekStart(TODAY()), goalView: 'course', projectId: '', cardTools: false,
  bkChild: '', bkStatus: '전체', bkQuery: '', courseQuery: '', growQuery: '', homeChild: '', celebrate: '', gardenKid: '',
  rpKind: 'month', rpAnchor: TODAY(), rpChild: '', gPeriod: 'month', gKind: 'all', gView: 'list', printPhotos: true, cheerChild: '',
  sync: 'off', at: 0, busy: false
};
const isParent = () => UI.role === 'parent';
/* 이 기기가 부모 기기인지 아이 기기인지 — '가족 코드로 들어간' 기기는 아이 기기로 본다.
   예전에 저장된 값에는 device 가 없어서, 교실(학생)로 쓰던 기기는 아이 기기로 본다. */
const deviceKind = () => UI.device || (UI.role === 'student' ? 'child' : 'parent');
const isChildDevice = () => deviceKind() === 'child';
/* 이번에 앱을 연 뒤 PIN을 확인했는지 — 아이 기기는 새로 열 때마다 자람교실부터 시작한다. */
let parentUnlocked = false;
let pinPromptSkipped = false;

function loadLocal() {
  try {
    const u = JSON.parse(localStorage.getItem(LUI) || 'null');
    if (u && typeof u === 'object') UI = { ...UI, ...u };
    const d = JSON.parse(localStorage.getItem(LKEY) || 'null');
    if (d && typeof d === 'object' && d.v === 3) S = normalize(d);
  } catch (e) { /* 저장소를 못 읽으면 새로 시작 */ }
  if (UI.role !== 'parent' && UI.role !== 'student') UI.role = 'parent';
  if (!UI.code) UI.rev = 0;
}
function normalize(d) {
  const b = blankState();
  const out = { ...b, ...d };
  out.kids = Array.isArray(out.kids) ? out.kids : [];
  COLLECTIONS.forEach(k => { if (!Array.isArray(out[k])) out[k] = []; });
  // 교육 목표가 없던 예전 가족 데이터도 목표 없이 그대로 이어진다
  out.goals = out.goals.filter(g => g && g.id).map(g => ({
    ...g, child: g.child || '', title: String(g.title || '').trim() || '교육 목표',
    kind: goalKindOf(g), start: g.start || TODAY(), end: g.end || '', memo: g.memo || '', bookId: g.bookId || '',
    u: Number(g.u) || Date.now()
  }));
  if (!Array.isArray(out.days) || !out.days.length) out.days = [1, 2, 3, 4, 5];
  if (!out.pin || typeof out.pin !== 'object') out.pin = { on: false, hash: '' };
  out.pin = { on: !!out.pin.on && !!out.pin.hash, hash: String(out.pin.hash || '') };
  if (!out.tombstones || typeof out.tombstones !== 'object') out.tombstones = {};
  // 예전에 만든 기록도 새 항목(종료 시각·반복·하는 곳)과 어긋나지 않게 채워 둔다
  out.courses = out.courses.map(p => {
    const assign = assignOf(p);
    return {
      ...p, endTime: p.endTime || '', places: placesOf(p), assign,
      goalId: p.goalId || '',
      weekly: Math.max(0, Number(p.weekly) || (assign === 'unit' ? 1 : 0)),
      minutes: Math.max(0, Number(p.minutes) || 0), memo: p.memo || '',
      // 2단계 — 중간 목표는 부모가 고친 적이 있을 때만 저장돼요(없으면 교재 분량으로 자동 생성)
      milestones: Array.isArray(p.milestones) ? p.milestones.filter(m => m && (m.name || m.at)).map(m => ({
        id: String(m.id || UID()), at: Math.max(0, Number(m.at) || 0),
        name: String(m.name || '').slice(0, 60), memo: String(m.memo || '').slice(0, 300)
      })) : undefined,
      // 특별 보상 — 문구와 아이콘만 저장하고, 별 포인트 적립은 3단계에서 이어져요
      reward: (p.reward && String(p.reward.text || '').trim())
        ? { text: String(p.reward.text).trim().slice(0, 80), icon: p.reward.icon || 'rew-gift' } : null
    };
  });
  // 학습 하나하나에 학습 시간·오늘 순서·개인 학습 표시가 더해졌다(없던 기록도 그대로 이어진다)
  // 4순위 — 채점·오답·부모 피드백·복습 표시도 예전 기록에 없으면 빈 값으로 채운다
  out.tasks = out.tasks.map(t => ({
    ...t, endTime: t.endTime || '', minutes: Math.max(0, Number(t.minutes) || 0),
    personal: t.personal ? 1 : 0, seq: (t.seq == null || t.seq === '') ? null : Number(t.seq),
    gradeStatus: (t.gradeStatus === 'done' || t.gradeStatus === 'requested') ? t.gradeStatus : '',
    correct: Math.max(0, Number(t.correct) || 0), totalQ: Math.max(0, Number(t.totalQ) || 0),
    wrongNums: String(t.wrongNums || ''), gradePhoto: t.gradePhoto || '', feedback: t.feedback || '',
    gradedAt: t.gradedAt || '', gradeReqAt: Number(t.gradeReqAt) || 0,
    reviewOf: t.reviewOf || '', reviewKind: t.reviewKind || '', reviewSrc: t.reviewSrc || '',
    reviewTitle: t.reviewTitle || '', reviewNums: t.reviewNums || '',
    reviewDone: t.reviewDone ? 1 : 0, reviewAt: t.reviewAt || '', reviewMemo: t.reviewMemo || '',
    reviewPlan: (t.reviewPlan && typeof t.reviewPlan === 'object') ? t.reviewPlan : null
  }));
  out.events = out.events.map(e => ({
    ...e, endTime: e.endTime || '', freq: e.freq || 'none',
    days: Array.isArray(e.days) ? e.days : [], until: e.until || '', series: e.series || ''
  }));
  // 시험 결과 — exams 가 없는 예전 데이터도 빈 목록으로 이어지고, 목표가 지워진 연결만 풀린다
  out.exams = (Array.isArray(out.exams) ? out.exams : []).filter(e => e && e.id).map(e => ({
    ...e, child: e.child || '', title: String(e.title || '').trim() || '시험 결과',
    kind: examKindOf(e), date: e.date || TODAY(), subject: e.subject || '',
    goalId: out.goals.some(g => g.id === e.goalId) ? e.goalId : '',
    mode: e.mode === 'score' ? 'score' : 'count',
    score: Math.max(0, Number(e.score) || 0), scoreMax: Math.max(1, Number(e.scoreMax) || 100),
    correct: Math.max(0, Number(e.correct) || 0), totalQ: Math.max(0, Number(e.totalQ) || 0),
    wrongNums: String(e.wrongNums || ''), photo: e.photo || '', feedback: e.feedback || '', memo: e.memo || '',
    reviewPlan: (e.reviewPlan && typeof e.reviewPlan === 'object') ? e.reviewPlan : null,
    u: Number(e.u) || Date.now()
  }));
  // 자람책장 — books 가 없는 예전 데이터도 빈 책장으로 자연스럽게 이어진다
  out.books = out.books.filter(b => b && b.id).map(b => ({
    ...b,
    child: b.child || '',
    status: BOOK_STATUS.includes(b.status) ? b.status : (Number(b.lastPage) > 0 ? '읽는 중' : '읽을 예정'),
    pages: Math.max(0, Number(b.pages) || 0), chapters: Math.max(0, Number(b.chapters) || 0),
    lastPage: Math.max(0, Number(b.lastPage) || 0), lastChapter: Math.max(0, Number(b.lastChapter) || 0),
    title: String(b.title || '').trim(), author: b.author || '', publisher: b.publisher || '',
    isbn: String(b.isbn || '').replace(/[^0-9Xx-]/g, ''), category: b.category || '',
    cover: b.cover || '', memo: b.memo || '',
    started: b.started || '', finished: b.finished || '',
    courseId: b.courseId || '', finishNote: b.finishNote || '', reviewNote: b.reviewNote || '',
    plan: b.plan && typeof b.plan === 'object' ? b.plan : null,
    u: Number(b.u) || Date.now()
  }));
  // AI 기록 — 5순위에서 더한 주간 리포트·학습지. 없던 예전 데이터는 빈 목록으로 이어진다
  out.aiDocs = (Array.isArray(out.aiDocs) ? out.aiDocs : []).filter(d => d && d.id).map(d => ({
    ...d, kind: d.kind === 'worksheet' ? 'worksheet' : 'report', child: d.child || '',
    title: String(d.title || 'AI 기록').slice(0, 120), date: d.date || TODAY(),
    text: String(d.text || '').slice(0, 4000),
    data: (d.data && typeof d.data === 'object') ? d.data : null,
    period: (d.period && typeof d.period === 'object') ? d.period : null,
    author: d.author || 'parent', u: Number(d.u) || Date.now()
  }));
  // 1단계 리뉴얼 — 자주 쓰는 학습 빠른 등록과 아이 계획 권한. 없던 예전 데이터는 빈 값으로 이어진다
  out.favs = (Array.isArray(out.favs) ? out.favs : []).filter(f => f && f.id).map(f => ({
    ...f, subject: String(f.subject || '기타'), title: String(f.title || '').trim().slice(0, 100),
    method: ['once', 'repeat', 'finish'].includes(f.method) ? f.method : 'once',
    unit: String(f.unit || '쪽'), qty: Math.max(0, Number(f.qty) || 0), total: Math.max(0, Number(f.total) || 0),
    daily: Math.max(0, Number(f.daily) || 0), basis: f.basis === 'goal' ? 'goal' : 'daily', end: f.end || '',
    days: Array.isArray(f.days) ? f.days.map(Number) : [], minutes: Math.max(0, Number(f.minutes) || 0),
    time: f.time || '', endTime: f.endTime || '', u: Number(f.u) || Date.now()
  }));
  out.perms = { kidPlan: !!(out.perms && out.perms.kidPlan) };
  // 3단계 — 별 포인트 · 소원함. 없던 예전 데이터도 빈 내역과 기본 보상으로 그대로 이어진다
  out.pointsEnabled = out.pointsEnabled !== false;
  out.pointCfg = cleanPointCfg(out.pointCfg);
  out.readCfg = cleanReadCfg(out.readCfg);
  out.pointAwards = (Array.isArray(out.pointAwards) ? out.pointAwards : []).filter(a => a && a.id && a.key).map(a => ({
    ...a, id: String(a.id), key: String(a.key), child: a.child || '',
    kind: ['task', 'today', 'proj', 'read', 'book'].includes(a.kind) ? a.kind : 'task',
    band: Math.max(0, Number(a.band) || 0), amount: Math.max(0, Number(a.amount) || 0),
    title: String(a.title || '').slice(0, 120), date: a.date || TODAY(), refId: a.refId || '',
    active: (a.active === 0 || a.active === false) ? 0 : 1, u: Number(a.u) || Date.now()
  }));
  out.wishes = (Array.isArray(out.wishes) ? out.wishes : []).filter(w => w && w.id).map(w => ({
    ...w, id: String(w.id), u: Number(w.u) || Date.now(),
    title: String(w.title || '').trim().slice(0, 40) || '보상',
    cost: Math.max(1, Math.min(9999, Math.round(Number(w.cost) || 1))),
    icon: WISH_ART_KEYS.includes(w.icon) ? w.icon : 'rew-gift'
  }));
  if (!out.wishSeed) { out.wishes = defaultWishes(); out.wishSeed = true; }
  out.wishReqs = (Array.isArray(out.wishReqs) ? out.wishReqs : []).filter(r => r && r.id).map(r => {
    const status = ['pending', 'approved', 'done', 'rejected', 'canceled'].includes(r.status) ? r.status : 'pending';
    return {
      ...r, id: String(r.id), child: r.child || '', wishId: r.wishId || '',
      title: String(r.title || '').slice(0, 40) || '소원',
      cost: Math.max(0, Math.round(Number(r.cost) || 0)),
      icon: WISH_ART_KEYS.includes(r.icon) ? r.icon : 'rew-gift',
      status, charged: (status === 'approved' || status === 'done') ? 1 : 0,
      memo: String(r.memo || '').slice(0, 300), childNote: String(r.childNote || '').slice(0, 300),
      requestedAt: Number(r.requestedAt) || Number(r.u) || Date.now(), decidedAt: Number(r.decidedAt) || 0,
      doneAt: Number(r.doneAt) || 0, u: Number(r.u) || Date.now()
    };
  });
  // 4단계 — 나눔 항목·신청·나눔의 정원. 없던 예전 데이터도 기본 나눔 항목 5종과 빈 신청 내역으로 이어진다
  out.shareCfg = cleanShareCfg(out.shareCfg);
  out.shareItems = (Array.isArray(out.shareItems) ? out.shareItems : []).filter(it => it && it.id).map(it => ({
    ...it, id: String(it.id), u: Number(it.u) || Date.now(),
    title: String(it.title || '').trim().slice(0, 40) || '나눔 활동',
    icon: SHARE_ICON_KEYS.includes(it.icon) ? it.icon : 'share-heart',
    memo: String(it.memo || '').slice(0, 80)
  }));
  if (!out.shareSeed) { out.shareItems = defaultShareItems(); out.shareSeed = true; }
  out.shareReqs = (Array.isArray(out.shareReqs) ? out.shareReqs : []).filter(r => r && r.id).map(r => {
    const status = SHARE_STATUS.includes(r.status) ? r.status : 'pending';
    return {
      ...r, id: String(r.id), child: r.child || '', itemId: r.itemId || '',
      itemTitle: String(r.itemTitle || '').trim().slice(0, 60) || '나눔 활동',
      icon: SHARE_ICON_KEYS.includes(r.icon) ? r.icon : 'share-heart',
      stars: Math.max(0, Math.round(Number(r.stars) || 0)),
      estWon: Math.max(0, Math.round(Number(r.estWon) || 0)),
      actualWon: Math.max(0, Math.round(Number(r.actualWon) || 0)),
      status, charged: (status === 'approved' || status === 'done') ? 1 : 0,
      childNote: String(r.childNote || '').slice(0, 300), org: String(r.org || '').slice(0, 120),
      purpose: String(r.purpose || '').slice(0, 200), memo: String(r.memo || '').slice(0, 500),
      realDate: r.realDate || '',
      requestedAt: Number(r.requestedAt) || Number(r.u) || Date.now(), decidedAt: Number(r.decidedAt) || 0,
      approvedAt: Number(r.approvedAt) || 0, doneAt: Number(r.doneAt) || 0, u: Number(r.u) || Date.now()
    };
  });
  // 6순위 — 오늘의 마음 · 격려 메시지. 없던 예전 데이터도 빈 기록으로 그대로 이어진다
  out.moods = (Array.isArray(out.moods) ? out.moods : []).filter(m => m && m.id).map(m => ({
    ...m, id: String(m.id), child: m.child || '', date: m.date || TODAY(),
    mood: MOOD_KEYS.includes(m.mood) ? m.mood : 'calm',
    note: String(m.note || '').slice(0, 200),
    by: m.by === 'parent' ? 'parent' : 'student', u: Number(m.u) || Date.now()
  }));
  out.cheers = (Array.isArray(out.cheers) ? out.cheers : []).filter(c => c && c.id).map(c => ({
    ...c, id: String(c.id), child: c.child || '', text: String(c.text || '').slice(0, 300),
    date: c.date || TODAY(), author: 'parent',
    readAt: Number(c.readAt) || 0, thanksAt: Number(c.thanksAt) || 0, u: Number(c.u) || Date.now()
  }));
  return out;
}
function saveLocalOnly() {
  try { localStorage.setItem(LKEY, JSON.stringify(S)); } catch (e) { toast('이 기기에 저장하지 못했어요. 사진이 너무 많으면 백업으로 정리해 주세요.'); }
  try { localStorage.setItem(LUI, JSON.stringify({ ...UI, busy: false })); } catch (e) { }
}
function save(opts = {}) {
  if (!S) return;
  S.stamp = Date.now();
  if (opts.kid) S.stamp = Date.now();
  saveLocalOnly();
  if (UI.code) schedulePush();
  render({ keepScroll: opts.keepScroll !== false });
}
function touch(rec) { if (rec) rec.u = Date.now(); return rec; }
function removeRec(coll, id) {
  S[coll] = S[coll].filter(x => x.id !== id);
  S.tombstones[id] = Date.now();
}

/* ---------- 병합 (기기 사이) ---------- */
function mergeState(a, b) {
  if (!a) return b; if (!b) return a;
  const newer = (a.stamp || 0) >= (b.stamp || 0) ? a : b;
  const older = newer === a ? b : a;
  const out = { ...blankState(), ...older, ...newer };
  const tomb = { ...(older.tombstones || {}) };
  for (const [id, ts] of Object.entries(newer.tombstones || {})) tomb[id] = Math.max(Number(ts) || 0, tomb[id] || 0);
  for (const k of COLLECTIONS) {
    const map = new Map();
    for (const r of [...(older[k] || []), ...(newer[k] || [])]) {
      if (!r || !r.id) continue;
      const prev = map.get(r.id);
      if (!prev || (Number(r.u) || 0) > (Number(prev.u) || 0)) map.set(r.id, r);
    }
    out[k] = Array.from(map.values()).filter(r => !(tomb[r.id] && tomb[r.id] >= (Number(r.u) || 0)));
  }
  const cut = Date.now() - 1000 * 60 * 60 * 24 * 120;
  for (const id of Object.keys(tomb)) if ((tomb[id] || 0) < cut) delete tomb[id];
  out.tombstones = tomb;
  return normalize(out);
}

/* ---------- 서버 호출 ---------- */
async function rpc(fn, body) {
  const res = await fetch(`${SB.url}/rest/v1/rpc/${fn}`, {
    method: 'POST',
    headers: { apikey: SB.key, Authorization: `Bearer ${SB.key}`, 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try { const j = await res.json(); msg = j.message || j.hint || msg; } catch (e) { }
    throw new Error(msg);
  }
  return res.json();
}

const Sync = {
  pushTimer: null, pushing: false, dirty: false, pollTimer: null,
  set(status) { UI.sync = status; paintSync(); },
  schedule(delay = 700) {
    if (!UI.code) return;
    clearTimeout(this.pushTimer);
    this.pushTimer = setTimeout(() => this.push(), delay);
  },
  async push(retry = 1) {
    if (!UI.code || !S) return;
    if (this.pushing) { this.dirty = true; return; }
    this.pushing = true; this.set('busy');
    try {
      const res = await rpc('mj_put', { p_code: UI.code, p_data: S, p_rev: UI.rev, p_name: S.school });
      if (res && res.ok) {
        UI.rev = Number(res.rev); UI.at = Date.now(); UI.sync = 'ok';
        saveLocalOnly();
      } else if (res && res.conflict) {
        const merged = mergeState(S, normalize(res.data || {}));
        S = merged; UI.rev = Number(res.rev);
        saveLocalOnly();
        if (retry > 0) { this.pushing = false; this.set('busy'); return this.push(Math.max(0, retry - 1)); }
      } else if (res && res.error === 'not_found') {
        throw new Error('가족 코드를 찾을 수 없어요');
      }
    } catch (e) {
      UI.sync = navigator.onLine === false ? 'offline' : 'err';
    } finally {
      this.pushing = false;
      paintSync();
      if (this.dirty) { this.dirty = false; this.schedule(400); }
    }
  },
  async pull(force = false, silent = false) {
    if (!UI.code) { this.set('off'); return; }
    try {
      if (!silent) this.set('busy');
      const r = await rpc('mj_rev', { p_code: UI.code });
      if (!r || !r.found) { UI.sync = 'err'; paintSync(); return; }
      if (force || Number(r.rev) > Number(UI.rev)) {
        const g = await rpc('mj_get', { p_code: UI.code });
        if (g && g.found) {
          const before = JSON.stringify(S);
          S = mergeState(S, normalize(g.data || {}));
          UI.rev = Number(g.rev); UI.at = Date.now();
          saveLocalOnly();
          if (JSON.stringify(S) !== before) render({ keepScroll: true });
        }
      }
      UI.sync = 'ok'; UI.at = Date.now();
    } catch (e) {
      UI.sync = navigator.onLine === false ? 'offline' : 'err';
    }
    paintSync();
  },
  start() {
    if (!UI.code) return;
    clearInterval(this.pollTimer);
    this.pollTimer = setInterval(() => {
      if (document.visibilityState === 'visible' && !this.pushing) this.pull(false, true);
    }, 5000);
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') this.pull(false, true); });
    window.addEventListener('online', () => { this.pull(false, true); if (S) this.schedule(200); });
  }
};
const schedulePush = (d) => Sync.schedule(d);

/* ---------- 학습 계산 ---------- */
const kidOf = id => (S ? S.kids.find(k => k.id === id) : null);
const courseOf = id => (S ? S.courses.find(c => c.id === id) : null);
const tasksOf = p => (S && p ? S.tasks.filter(t => t.course === p.id) : []);
const kidName = id => kidOf(id)?.name || '가족 공통';
const doneQty = p => (Number(p.initial) || 0) + sum(tasksOf(p), t => Number(t.actual) || 0);
const remainQty = p => Math.max(0, (Number(p.total) || 0) - doneQty(p));
const selectedKid = () => kidOf(UI.studentId) || (S && S.kids[0]) || null;
const mine = id => !id ? true : (isParent() ? (!UI.filter || UI.filter === id) : UI.studentId === id);
const typeUnit = p => unitOf(p || { type: '횟수형' });
function pausedOn(d) { return S.breaks.some(b => d >= b.start && d <= b.end); }
function openOn(p, d) { return Array.isArray(p.days) && p.days.includes(wdOf(d)) && !pausedOn(d); }
/* 여행·체험학습 같은 바깥 일정이 있는 날은 공부를 잡지 않는다(가족 공통 일정은 모두에게) */
function awayOn(child, d) {
  return S.events.some(e => e.date === d && (e.kind === '체험학습' || e.kind === '여행') && (!e.child || e.child === child));
}
function studyOpen(p, d) { return openOn(p, d) && !awayOn(p.child, d); }
function live(t) {
  if (t && t.personal) return true;
  const p = courseOf(t && t.course);
  return !!p && (t.status === 'done' || p.status === '진행 중');
}
const taskTitle = t => (t && t.personal) ? (t.label || t.title || '개인 학습') : ((t && courseOf(t.course) && courseOf(t.course).title) || (t && t.label) || '학습');
/* 화면에 보이는 시간 — 교재에 적어 둔 '예상 학습 시간'을 먼저, 없으면 기록한 학습 시간 */
const taskMinLabel = t => {
  const p = courseOf(t && t.course);
  if (p && Number(p.minutes)) return `약 ${p.minutes}분`;
  return t && Number(t.minutes) ? `${t.minutes}분` : '';
};

/* ---------- 교육 목표 계산 ---------- */
const goalOf = id => ((S && id) ? S.goals.find(g => g.id === id) : null) || null;
const goalCourses = g => (S && g ? S.courses.filter(p => p.goalId === g.id) : []);
/* 목표에 연결할 수 있는 교재 — 목표 아이가 정해져 있으면 그 아이의 교재와 가족 공용 교재 */
function goalCourseFits(g, p) {
  if (!g || !p) return false;
  return !g.child || p.child === g.child || !p.child;
}
/* 교재 하나의 진행 — 분량이 있는 교재는 쪽(강·단원)으로, 기간 없는 학습은 목표 기간 안의 학습 날로 센다 */
function courseStats(p, goalEnd) {
  const unit = typeUnit(p);
  if (p && p.finite && Number(p.total) > 0) {
    const done = Math.min(doneQty(p), Number(p.total));
    return { done, total: Number(p.total), unit, remain: remainQty(p), pct: clamp(Math.round(done / Number(p.total) * 100), 0, 100) };
  }
  const ts = tasksOf(p).filter(t => !goalEnd || t.date <= goalEnd);
  const done = ts.filter(t => t.status === 'done' || Number(t.actual) > 0).length;
  return { done, total: ts.length, unit: '일', remain: Math.max(0, ts.length - done), pct: ts.length ? clamp(Math.round(done / ts.length * 100), 0, 100) : 0 };
}
/* 목표 달성 진행률 — 연결된 교재·활동의 실제 완료 분량 / 전체 목표 분량 (분량이 없으면 학습 날 비중) */
function goalStats(g) {
  if (!g) return { done: 0, total: 0, pct: 0, courses: 0 };
  const list = goalCourses(g);
  const acc = list.map(p => courseStats(p, g.end));
  const done = sum(acc, s => s.done), total = sum(acc, s => s.total);
  return { done, total, pct: total ? clamp(Math.round(done / total * 100), 0, 100) : 0, courses: list.length };
}
function goalDday(g) {
  const st = goalStats(g);
  if (st.total > 0 && st.pct >= 100) return { text: '달성 완료', cls: 'sage', days: 0 };
  const end = g && g.end;
  if (!end) return { text: '기간 없음', cls: '', days: null };
  const days = Math.round((parseD(end) - parseD(TODAY())) / 86400000);
  if (days === 0) return { text: 'D-Day', cls: 'butter', days };
  if (days > 0) return { text: `D-${days}`, cls: days <= 30 ? 'butter' : '', days };
  return { text: `D+${-days}`, cls: 'pink', days };
}
const goalChildName = g => (g && g.child ? kidName(g.child) : '가족 공용');
const goalLabel = g => (g ? g.title : '');
function goalSort(a, b) {
  const t = TODAY();
  const rank = g => (!g.end ? 2 : g.end >= t ? 0 : 1);
  const ra = rank(a), rb = rank(b);
  if (ra !== rb) return ra - rb;
  /* 지난 목표는 최근 것부터, 앞둔 목표는 가까운 것부터 */
  if (ra === 1) return String(b.end).localeCompare(String(a.end));
  return String(a.end || '9999-12-31').localeCompare(String(b.end || '9999-12-31')) || String(a.title).localeCompare(String(b.title));
}
const goalDateLabel = g => (g && GOAL_EXAM_KINDS.includes(goalKindOf(g)) ? '시험일' : '목표일');

/* ---------- 2단계: 배움 여정 — 교재별 성장 프로젝트 ----------
   교재(교육과정) 하나가 곧 배움 프로젝트 하나예요. 따로 등록하지 않아도
   교재가 생기면 여정이 함께 생기고, 진도는 학습 기록에서 그대로 계산해요. */
const GROW_STAGES = [
  { pct: 0, key: 'grow-seed', name: '씨앗', note: '여정을 시작했어요' },
  { pct: 25, key: 'grow-sprout', name: '새싹', note: '작은 싹이 올라왔어요' },
  { pct: 50, key: 'grow-leaf', name: '어린잎', note: '잎이 넓게 펴졌어요' },
  { pct: 75, key: 'grow-bud', name: '꽃봉오리', note: '꽃이 필 준비를 해요' },
  { pct: 100, key: 'grow-fruit', name: '꽃과 열매', note: '끝까지 걸어 열매를 맺었어요' }
];
const REWARD_ICONS = [['rew-star', '별'], ['rew-trophy', '트로피'], ['rew-medal', '메달'], ['rew-crown', '왕관'], ['rew-gift', '선물'], ['rew-wishbox', '소원함']];
/* 보상 그림 — 보상에 어울리는 구체적인 손그림. 부모가 고른 아이콘이 기본 선물일 때만 이름으로 골라 준다 */
const WISH_ARTS = ['rew-snack', 'rew-movie', 'rew-book', 'rew-play', 'rew-trip', 'share-meal', 'share-bookgift', 'share-donate', 'share-earth'];
const WISH_ART_KEYS = REWARD_ICONS.map(x => x[0]).concat(WISH_ARTS);
function wishArtOf(w) {
  const icon = (w && w.icon) || '';
  const title = String((w && w.title) || '');
  if (icon && icon !== 'rew-gift') return icon;
  if (/간식|과자|아이스크림|팝콘|사탕|초콜릿|디저트/.test(title)) return 'rew-snack';
  if (/영화|극장|애니|만화 영화/.test(title)) return 'rew-movie';
  if (/책|도서|서점|동화|만화/.test(title)) return 'rew-book';
  if (/놀이|게임|장난감|레고|퍼즐|보드|운동|자전거|공원/.test(title)) return 'rew-play';
  if (/나들이|소풍|여행|테마파크|캠핑|외출|놀이공원/.test(title)) return 'rew-trip';
  if (/맛있는|외식|식사|케이크|빵|점심|저녁/.test(title)) return 'share-meal';
  if (/책 선물|책을 선물/.test(title)) return 'share-bookgift';
  if (/기부|나눔|이웃|후원|도움/.test(title)) return 'share-donate';
  return icon || 'rew-gift';
}
const rewardIconOf = p => {
  const ic = p && p.reward && p.reward.icon;
  return REWARD_ICONS.some(x => x[0] === ic) ? ic : 'rew-gift';
};
const rewardOf = p => {
  const t = p && p.reward && String(p.reward.text || '').trim();
  return t ? { text: t.slice(0, 80), icon: rewardIconOf(p) } : null;
};
/* 분량(쪽·강·단원)이 있는 교재는 25/50/75/100% 지점을, 반복 학습은 누적 분량 지점을 기본 중간 목표로 삼아요 */
function autoMilestones(p) {
  const unit = typeUnit(p);
  if (p && p.finite && Number(p.total) > 0) {
    const total = Number(p.total);
    return [[25, '새싹'], [50, '어린잎'], [75, '꽃봉오리'], [100, '꽃과 열매']].map(([pct, stage]) => {
      const at = clamp(Math.max(1, Math.round(total * pct / 100)), 1, total);
      return {
        id: 'auto-' + pct, at, name: `${pct}% · ${stage}`,
        memo: pct === 100 ? `전체 ${total}${unit}를 끝까지` : `${at}${unit}까지 오면 ${stage} 단계`
      };
    });
  }
  const steps = unit === '분' ? [60, 180, 360, 600] : [10, 30, 60, 100];
  const names = ['새싹', '어린잎', '꽃봉오리', '꽃과 열매'];
  return steps.map((at, i) => ({
    id: 'auto-c' + at, at, name: `누적 ${at}${unit} · ${names[i]}`,
    memo: i === 3 ? '여기까지 오면 열매를 맺어요' : '분량을 정하지 않은 학습이라 누적한 만큼으로 세요'
  }));
}
/* 중간 목표 — 부모가 고친 적이 있으면 그 목록을, 아니면 자동 목표를 보여 줘요 */
function msOf(p) {
  if (!p) return { list: [], auto: false };
  if (Array.isArray(p.milestones)) {
    return {
      auto: false,
      list: p.milestones.filter(m => m && (String(m.name || '').trim() || Number(m.at) > 0)).map(m => ({
        id: String(m.id || m.name), at: Math.max(0, Number(m.at) || 0),
        name: String(m.name || `목표 ${m.at}`), memo: String(m.memo || '')
      })).sort((a, b) => a.at - b.at)
    };
  }
  return { auto: true, list: autoMilestones(p) };
}
/* 여정의 전체 학습량 — 분량이 없으면 마지막 중간 목표(또는 지금까지 한 만큼)를 기준으로 삼아요 */
function projectTotal(p) {
  if (!p) return 0;
  if (p.finite && Number(p.total) > 0) return Number(p.total);
  const { list } = msOf(p);
  const last = list.reduce((n, m) => Math.max(n, Number(m.at) || 0), 0);
  return Math.max(last, doneQty(p) || 0);
}
function projectStats(p) {
  const total = projectTotal(p), raw = doneQty(p) || 0;
  const done = total > 0 ? Math.min(raw, total) : raw;
  const pct = total > 0 ? clamp(Math.round(done / total * 100), 0, 100) : 0;
  let stage = 0;
  GROW_STAGES.forEach((g, i) => { if (pct >= g.pct) stage = i; });
  const next = GROW_STAGES[stage + 1] || null;
  return {
    done, raw, total, pct, unit: typeUnit(p), stage, next,
    left: Math.max(0, total - done),
    need: next && total > 0 ? Math.max(0, Math.ceil(total * next.pct / 100) - done) : 0,
    stageKey: pct >= 100 ? 'grow-flower' : GROW_STAGES[stage].key
  };
}
/* 예상 완료일 — 배정된 마지막 날 → 목표일 → 지난 진행 속도 순으로 잡아요 */
function projectEta(p) {
  const st = projectStats(p);
  if (st.total > 0 && st.pct >= 100) return { date: '', label: '완주', text: '끝까지 걸었어요', alt: '' };
  const days = tasksOf(p).filter(t => Number(t.qty) > 0 || t.status === 'done').map(t => t.date).sort();
  const last = days.length ? days[days.length - 1] : '';
  const goal = p && p.end ? p.end : '';
  const future = days.filter(d => d >= TODAY()).pop() || '';
  let pace = '';
  const start = p && p.start && p.start <= TODAY() ? p.start : (days[0] || '');
  const raw = doneQty(p) || 0;
  if (raw > 0 && st.left > 0 && start) {
    let passed = 0;
    for (let d = start; d <= TODAY(); d = addD(d, 1)) if (openOn(p, d)) passed++;
    const per = raw / Math.max(1, passed);
    let need = Math.min(1200, Math.ceil(st.left / per));
    let d = TODAY();
    for (let i = 0; i < 1300 && need > 0; i++) { d = addD(d, 1); if (openOn(p, d)) need--; }
    if (need <= 0) pace = d;
  }
  const pick = future ? { date: future, label: '예정 완료일' }
    : (goal && goal >= TODAY() ? { date: goal, label: '목표 완료일' }
      : (pace ? { date: pace, label: '예상 완료일' } : null));
  if (!pick) return { date: '', label: '', text: st.total > 0 ? '남은 학습을 다시 나눠 볼까요' : '학습을 시작하면 알려 드려요', alt: '' };
  const alt = goal && goal !== pick.date ? `목표일 ${fmtMD(goal)}` : (pace && pace !== pick.date ? `속도대로면 ${fmtMD(pace)}` : '');
  return { date: pick.date, label: pick.label, text: `${pick.label} ${fmtMD(pick.date)} (${WD[wdOf(pick.date)]})`, alt, last };
}
const msHit = (m, st) => (Number(m.at) || 0) <= st.done;
const msPct = (m, st) => st.total > 0 ? clamp(Math.round((Number(m.at) || 0) / st.total * 100), 0, 100) : 0;
const projectVisible = p => !!p && (isParent() || !p.child || p.child === UI.studentId);
const nextTaskOf = p => (p ? tasksOf(p).filter(t => t.status !== 'done').sort((a, b) => a.date.localeCompare(b.date))[0] || null : null);

/* 목표 템플릿 — 템플릿을 고르면 목표와 기본 교재 묶음이 생긴다 */
/* 요일 약어: 0=일 … 6=토 */
const TPL_SCHOOL = [1, 2, 3, 4, 5], TPL_MWF = [1, 3, 5], TPL_TT = [2, 4], TPL_TF = [3, 5], TPL_MW = [1, 3], TPL_FRI = [5];
function goalTemplates() {
  return [
    /* 사용자 맞춤 3종 — 초5 연간 로드맵 · 영어원서 브릿지 · 예비중1 입학 준비 (2027학년도) */
    {
      key: 'g5year', name: '초5 연간 홈스쿨 로드맵', kind: '연간 목표', span: 381, goalEnd: '2027-12-31',
      title: () => '초5 연간 홈스쿨 로드맵',
      memo: '2027년 초5 홈스쿨 연간 계획 — 겨울방학 준비 → 1학기 → 여름방학 보완 → 2학기. 오전 국어·수학, 오후 사회·과학·한국사(용선생 한국사 3~4회독) 번갈아 + 자유독서 리듬.',
      courses: [
        { subject: '국어', title: '초5 국어 독해 기본 (겨울)', type: '페이지형', total: 80, days: TPL_MWF, assign: 'goal', minutes: 30, phase: '겨울방학', end: '2027-02-28', memo: '짧은 지문 1개씩 읽고 문제 풀이' },
        { subject: '수학', title: '초4 연산·분수·소수 총정리와 5-1 예습', type: '페이지형', total: 120, days: TPL_SCHOOL, assign: 'goal', minutes: 30, phase: '겨울방학', end: '2027-02-28', memo: '약수와 배수·약분과 통분 맛보기까지' },
        { subject: '한국사', title: '용선생 한국사 1회독 (기존 포함 총 3~4회독)', type: '페이지형', total: 200, days: TPL_TT, assign: 'goal', minutes: 25, phase: '겨울방학', end: '2027-02-28', memo: '용선생 한국사로 1회독 더 — 기존 읽은 것까지 3~4회독이 되도록' },
        { subject: '국어', title: '초5-1 국어 독해', type: '페이지형', total: 120, days: TPL_MWF, assign: 'goal', minutes: 30, phase: '1학기', start: '2027-03-02', end: '2027-07-16' },
        { subject: '국어', title: '요약·주장하는 글쓰기', type: '횟수형', total: 38, days: TPL_TT, assign: 'weekly', weekly: 2, minutes: 30, phase: '1학기', start: '2027-03-02', end: '2027-07-16', memo: '주 2회 · 한 편 쓰고 소리 내어 읽기' },
        { subject: '수학', title: '초5-1 수학 개념+심화', type: '페이지형', total: 240, days: TPL_SCHOOL, assign: 'goal', minutes: 40, phase: '1학기', start: '2027-03-02', end: '2027-07-16', memo: '개념 1단원 → 익힘 → 심화 순서' },
        { subject: '사회', title: '초5-1 사회 (국토·인권·헌법)', type: '페이지형', total: 120, days: TPL_TT, assign: 'goal', minutes: 25, phase: '1학기', start: '2027-03-02', end: '2027-07-16' },
        { subject: '과학', title: '초5-1 과학 (온도와 열·태양계·용해)', type: '페이지형', total: 100, days: TPL_TF, assign: 'goal', minutes: 25, phase: '1학기', start: '2027-03-02', end: '2027-07-16' },
        { subject: '수학', title: '1학기 보완 + 초5-2 수학 예습', type: '페이지형', total: 80, days: TPL_SCHOOL, assign: 'goal', minutes: 30, phase: '여름방학', start: '2027-07-19', end: '2027-08-31', memo: '틀린 단원 다시 풀고 5-2 맛보기' },
        { subject: '독서', title: '여름 긴 호흡 독서·서평', type: '페이지형', total: 300, days: TPL_SCHOOL, assign: 'goal', minutes: 40, phase: '여름방학', start: '2027-07-19', end: '2027-08-31', memo: '장편 동화·인물전 + 서평 2편' },
        { subject: '국어', title: '초5-2 국어 독해·글쓰기', type: '페이지형', total: 120, days: TPL_MWF, assign: 'goal', minutes: 30, phase: '2학기', start: '2027-09-01', end: '2027-12-31' },
        { subject: '수학', title: '초5-2 수학 (수의 범위·분수 소수 곱셈·합동과 대칭)', type: '페이지형', total: 240, days: TPL_SCHOOL, assign: 'goal', minutes: 40, phase: '2학기', start: '2027-09-01', end: '2027-12-31' },
        { subject: '사회', title: '초5-2 사회 (조선~근현대사 흐름)', type: '페이지형', total: 120, days: TPL_TT, assign: 'goal', minutes: 25, phase: '2학기', start: '2027-09-01', end: '2027-12-31' },
        { subject: '과학', title: '초5-2 과학 (날씨·물체의 운동·산과 염기)', type: '페이지형', total: 100, days: TPL_TF, assign: 'goal', minutes: 25, phase: '2학기', start: '2027-09-01', end: '2027-12-31' },
        { subject: '한자', title: '한자 급수 (연간)', type: '횟수형', total: 150, days: TPL_MWF, assign: 'weekly', weekly: 3, minutes: 15, phase: '연간', memo: '주 3회 · 새 한자 8자 + 복습' }
      ]
    },
    {
      key: 'mth', name: '영어원서 브릿지 (매직트리 하우스)', kind: '프로젝트', span: 47, goalEnd: '2027-01-31',
      title: () => '영어원서 브릿지 (매직트리 하우스)',
      memo: 'Nate the Great 마무리(12월) → Magic Tree House 1~4권 주 1권 완독(1월). 오디오북과 함께 묵독으로 부담을 줄이고, 권마다 한 줄 감상을 남겨요.',
      courses: [
        { subject: '영어', title: 'Nate the Great 마무리 읽기', type: '횟수형', total: 10, days: TPL_SCHOOL, assign: 'goal', minutes: 20, phase: '12월 적응', end: '2026-12-31', memo: '하루 반 권~한 권 · 오디오북 따라 읽기' },
        { subject: '영어', title: '매직트리 하우스 1권 맛보기', type: '횟수형', total: 2, days: TPL_SCHOOL, assign: 'goal', minutes: 20, phase: '12월 맛보기', start: '2026-12-28', end: '2026-12-31', memo: '1~2챕터만 소리 내어 읽기' },
        { subject: '영어', title: '매직트리 하우스 1권 · Dinosaurs Before Dark', type: '페이지형', total: 70, days: TPL_SCHOOL, assign: 'goal', minutes: 30, phase: '1월 1주', start: '2027-01-04', end: '2027-01-10', book: { title: 'Magic Tree House #1 Dinosaurs Before Dark', author: 'Mary Pope Osborne', chapters: 10, category: '외국어' } },
        { subject: '영어', title: '매직트리 하우스 2권 · The Knight at Dawn', type: '페이지형', total: 70, days: TPL_SCHOOL, assign: 'goal', minutes: 30, phase: '1월 2주', start: '2027-01-11', end: '2027-01-17', book: { title: 'Magic Tree House #2 The Knight at Dawn', author: 'Mary Pope Osborne', chapters: 10, category: '외국어' } },
        { subject: '영어', title: '매직트리 하우스 3권 · Mummies in the Morning', type: '페이지형', total: 70, days: TPL_SCHOOL, assign: 'goal', minutes: 30, phase: '1월 3주', start: '2027-01-18', end: '2027-01-24', book: { title: 'Magic Tree House #3 Mummies in the Morning', author: 'Mary Pope Osborne', chapters: 10, category: '외국어' } },
        { subject: '영어', title: '매직트리 하우스 4권 · Pirates Past Noon', type: '페이지형', total: 70, days: TPL_SCHOOL, assign: 'goal', minutes: 30, phase: '1월 4주', start: '2027-01-25', end: '2027-01-31', book: { title: 'Magic Tree House #4 Pirates Past Noon', author: 'Mary Pope Osborne', chapters: 10, category: '외국어' } },
        { subject: '영어', title: '권마다 한 줄 감상 남기기', type: '횟수형', total: 4, days: TPL_FRI, assign: 'goal', minutes: 10, phase: '1월 마무리', start: '2027-01-08', end: '2027-01-31', memo: '제일 재밌었던 장면 한 줄 말하기·그리기' }
      ]
    },
    {
      key: 'premid', name: '예비중1 입학 준비 (2월 말까지)', kind: '학기 목표', span: 75, goalEnd: '2027-02-28',
      title: () => '예비중1 입학 준비',
      memo: '중1-1 핵심 선행 + 45분 수업·노트 필기 리듬 + 중등 서술형 적응. 12월 기초 점검 → 1월 선행 → 2월 실전 적응.',
      courses: [
        { subject: '수학', title: '초6 수학 기초 점검 (분수·소수 혼합계산, 비와 비율)', type: '페이지형', total: 50, days: TPL_SCHOOL, assign: 'goal', minutes: 30, phase: '12월 점검', end: '2026-12-31', memo: '틀린 유형만 표시해 두고 1월에 다시' },
        { subject: '영어', title: '초등 필수 영단어 800 복습', type: '횟수형', total: 12, days: TPL_SCHOOL, assign: 'goal', minutes: 20, phase: '12월 점검', end: '2026-12-31', memo: '하루 70개씩 보고 못 외운 것만 표시' },
        { subject: '국어', title: '비문학 문단 요약 연습', type: '횟수형', total: 10, days: TPL_MWF, assign: 'goal', minutes: 25, phase: '12월 점검', end: '2026-12-31', memo: '문단마다 핵심어 하나 + 한 문장 요약' },
        { subject: '수학', title: '중1-1 소인수분해·정수와 유리수', type: '페이지형', total: 160, days: TPL_SCHOOL, assign: 'goal', minutes: 45, phase: '1월 선행', start: '2027-01-01', end: '2027-01-31', memo: '계산 실수 줄이기 — 검산 습관까지' },
        { subject: '영어', title: '중등 기초 영단어 (매일 15~20개)', type: '횟수형', total: 20, days: TPL_SCHOOL, assign: 'goal', minutes: 20, phase: '1월 선행', start: '2027-01-01', end: '2027-01-31', memo: '매일 15~20개 · 주말에 밀린 것 복습' },
        { subject: '영어', title: 'be동사·일반동사 현재·과거 시제 문장 쓰기', type: '횟수형', total: 16, days: TPL_TT, assign: 'goal', minutes: 30, phase: '1월 선행', start: '2027-01-01', end: '2027-01-31' },
        { subject: '국어', title: '중1 문학 기초 개념어', type: '페이지형', total: 60, days: TPL_MW, assign: 'goal', minutes: 30, phase: '1월 선행', start: '2027-01-01', end: '2027-01-31', memo: '개념어 카드 만들어 예시와 함께' },
        { subject: '국어', title: '400자 주장하는 글쓰기', type: '횟수형', total: 8, days: TPL_FRI, assign: 'goal', minutes: 40, phase: '1월 선행', start: '2027-01-01', end: '2027-01-31', memo: '주제 → 근거 2개 → 결론 구조로' },
        { subject: '정보', title: '문서 작성·발표 자료 기초', type: '프로젝트형', total: 4, days: TPL_FRI, assign: 'goal', minutes: 30, phase: '1월 선행', start: '2027-01-08', end: '2027-01-31' },
        { subject: '수학', title: '중1-1 문자와 식·일차방정식 입문', type: '페이지형', total: 120, days: TPL_SCHOOL, assign: 'goal', minutes: 45, phase: '2월 적응', start: '2027-02-01', end: '2027-02-28' },
        { subject: '영어', title: '중1 1단원 듣기·대화문 따라 말하기', type: '횟수형', total: 12, days: TPL_TT, assign: 'goal', minutes: 25, phase: '2월 적응', start: '2027-02-01', end: '2027-02-28', memo: '듣고 → 따라 말하고 → 받아쓰기' },
        { subject: '국어', title: '학교 리듬 훈련 (45분 집중·노트 필기)', type: '프로젝트형', total: 20, days: TPL_SCHOOL, assign: 'goal', minutes: 45, phase: '2월 적응', start: '2027-02-01', end: '2027-02-28', memo: '45분 공부 + 10분 휴식 타이머 · 제목-핵심-예시 필기' }
      ]
    },
    {
      key: 'ged', name: '초졸·중졸 검정고시', kind: '검정고시', span: 150,
      title: (lv) => `${lv} 검정고시 대비`, levels: ['초졸', '중졸'],
      courses: [
        { subject: '국어', title: '검정고시 국어 문제집', type: '페이지형', total: 400 },
        { subject: '수학', title: '검정고시 수학 문제집', type: '페이지형', total: 360 },
        { subject: '영어', title: '검정고시 영어 문제집', type: '페이지형', total: 320 },
        { subject: '사회', title: '검정고시 사회 문제집', type: '페이지형', total: 280 },
        { subject: '과학', title: '검정고시 과학 문제집', type: '페이지형', total: 280 },
        { subject: '한국사', title: '검정고시 한국사 문제집', type: '페이지형', total: 240 }
      ]
    },
    {
      key: 'hankuk', name: '한국사능력검정시험(한능검)', kind: '한능검', span: 80,
      title: () => '한국사능력검정시험 대비',
      courses: [
        { subject: '한국사', title: '한능검 기출 문제집', type: '페이지형', total: 300 },
        { subject: '한국사', title: '한능검 인강', type: '강의형', total: 40 },
        { subject: '한국사', title: '한능검 요약 노트', type: '페이지형', total: 120 }
      ]
    },
    {
      key: 'term', name: '학기별 기본 교과', kind: '학기 목표', span: 120,
      title: () => '이번 학기 기본 교과',
      courses: [
        { subject: '국어', title: '국어 교과서 읽기', type: '페이지형', total: 200 },
        { subject: '수학', title: '수학 익힘책', type: '페이지형', total: 200 },
        { subject: '영어', title: '영어 워크북', type: '페이지형', total: 160 },
        { subject: '사회', title: '사회 교과서 읽기', type: '페이지형', total: 120 },
        { subject: '과학', title: '과학 실험·관찰 기록', type: '프로젝트형', total: 20 }
      ]
    },
    {
      key: 'eng', name: '영어 시험 대비', kind: '영어 시험', span: 90,
      title: () => '영어 시험 대비',
      courses: [
        { subject: '영어', title: '영어 단어장', type: '횟수형', total: 60 },
        { subject: '영어', title: '영어 독해 문제집', type: '페이지형', total: 240 },
        { subject: '영어', title: '영어 듣기 연습', type: '강의형', total: 30 }
      ]
    },
    {
      key: 'read', name: '독서 프로젝트', kind: '프로젝트', span: 60,
      title: () => '독서 프로젝트',
      courses: [
        { subject: '독서', title: '함께 읽는 책', type: '페이지형', total: 400 },
        { subject: '독서', title: '독서 토론 기록', type: '자유형', total: 0 }
      ]
    }
  ];
}
const goalTemplateOf = key => goalTemplates().find(t => t.key === key) || goalTemplates()[0];
/* 템플릿 교재의 기간 — 템플릿에 정한 시기(절대 날짜)를 목표 기간 안으로 잘라 쓴다. 겹치는 날이 없으면 null */
function tplRange(spec, start, end) {
  const s = spec.start && spec.start > start ? spec.start : start;
  const e = spec.end && spec.end < end ? spec.end : end;
  return s <= e ? [s, e] : null;
}
/* 템플릿 교재의 요일·분량 안내 — 폼에서 고르기 전에 한눈에 보이게 */
function tplWhen(c) {
  const unit = unitOf({ type: c.type });
  const md = s => `${Number(String(s).slice(5, 7))}/${Number(String(s).slice(8))}`;
  const days = Array.isArray(c.days) && c.days.length
    ? c.days.slice().sort((a, b) => wdOrder(a) - wdOrder(b)).map(d => WD[d]).join('·') : '';
  const how = (c.assign === 'weekly' || c.assign === 'unit') ? `주 ${c.weekly || 1}${unit}`
    : c.assign === 'daily' ? `하루 ${c.daily || 1}${unit}`
      : c.assign === 'free' ? '자유 학습' : '';
  const when = c.start && c.end ? `${md(c.start)}~${md(c.end)}` : c.end ? `~${md(c.end)}` : c.start ? `${md(c.start)}~` : '';
  return [when, days, how, c.minutes ? `${c.minutes}분` : ''].filter(Boolean).join(' · ');
}
/* 템플릿의 책 교재 — 자람책장에 같은 책이 있으면 그 책과 잇고, 없으면 읽을 책으로 새로 등록한다 */
function tplBookLink(c, info, child) {
  const title = String(info.title || '').trim();
  const same = S.books.find(b => b.child === child && !b.courseId && b.status !== '완독' && String(b.title).trim() === title);
  const b = same || {
    id: UID(), u: Date.now(), child, title, author: info.author || '', publisher: info.publisher || '', isbn: '',
    pages: 0, chapters: 0, category: info.category || '외국어', cover: '', memo: info.memo || '',
    status: '읽을 예정', lastPage: 0, lastChapter: 0, started: '', finished: '',
    courseId: '', finishNote: '', reviewNote: '', plan: null
  };
  b.pages = Math.max(Number(b.pages) || 0, Number(c.total) || 0);
  b.chapters = Math.max(Number(b.chapters) || 0, Number(info.chapters) || 0);
  if (!b.plan) b.plan = { mode: 'goal', start: c.start, goal: c.end, perDay: Math.max(1, Number(c.daily) || 1), days: c.days.slice() };
  if (b.status === '읽을 예정' && c.start <= TODAY()) b.status = '읽는 중';
  b.courseId = c.id; b.u = Date.now();
  if (!same) S.books.push(b);
  c.bookId = b.id;
  return b;
}

function planDates(p, start, end, mode = 'fit', pace = 1, skip = new Set()) {
  const dates = []; let left = remainQty(p); const limit = addD(start, 1100);
  for (let d = start; d <= (mode === 'pace' && p.finite ? limit : end); d = addD(d, 1)) {
    if (studyOpen(p, d) && !skip.has(d)) dates.push(d);
    if (mode === 'pace' && p.finite && dates.length * pace >= left) break;
  }
  if (!p.finite) return dates.map(d => ({ date: d, qty: Number(p.daily) || 1 }));
  return dates.flatMap((date, i) => {
    const qty = mode === 'pace' ? Math.min(left, pace) : Math.ceil(left / (dates.length - i));
    left -= qty;
    return qty > 0 ? [{ date, qty }] : [];
  });
}
/* 주간 목표·단원별 — 한 주의 학습 요일에 주간 분량을 나누고, 단원별은 마지막 날에 복습을 붙인다 */
function planWeeks(p, from, through, perWeek, withReview, skip = new Set()) {
  const out = [];
  let left = p.finite ? remainQty(p) : Infinity;
  const goal = Math.max(1, Number(perWeek) || 1);
  for (let wk = weekStart(from); wk <= through && left > 0; wk = addD(wk, 7)) {
    const days = Array.from({ length: 7 }, (_, i) => addD(wk, i))
      .filter(d => d >= from && d <= through && studyOpen(p, d) && !skip.has(d));
    if (!days.length) continue;
    const quota = Math.min(left, goal);
    const learn = withReview && days.length > 1 ? days.slice(0, -1) : days;
    let rest = quota;
    learn.forEach((d, i) => {
      const q = Math.ceil(rest / (learn.length - i));
      if (q > 0) { out.push({ date: d, qty: q }); rest -= q; left -= q; }
    });
    if (withReview && days.length > 1) out.push({ date: days[days.length - 1], qty: 0, label: '복습' });
  }
  return out;
}
/* 교재 하나의 배정 방식을 그대로 따라 오늘 이후 학습 목록을 만든다(등록·재배정·이어 만들기 공통) */
function planTasks(p, from, through, skip = new Set()) {
  const mode = assignOf(p);
  if (mode === 'free') {
    const out = [];
    for (let d = from; d <= through; d = addD(d, 1)) {
      if (studyOpen(p, d) && !skip.has(d)) out.push({ date: d, qty: 0, label: '자유 학습' });
    }
    return out;
  }
  if (mode === 'weekly') return planWeeks(p, from, through, Number(p.weekly) || 1, false, skip);
  if (mode === 'unit') return planWeeks(p, from, through, Number(p.weekly) || 1, true, skip);
  if (mode === 'daily') {
    if (p.finite && Number(p.total) > 0 && p.initial < p.total) {
      const end = p.end && p.end >= from ? p.end : addD(from, 1100);
      return planDates(p, from, end, 'pace', Math.max(1, Number(p.daily) || 1), skip);
    }
    return planDates(p, from, through, 'fit', 1, skip);
  }
  if (mode === 'goal') return planDates(p, from, p.end || through, 'fit', 1, skip);
  return planDates(p, from, through, 'fit', 1, skip);
}
function planThrough(p, from) {
  return p.finite ? addD(from, 1100) : addD(from, 55);
}
function pushTasks(p, list) {
  S.tasks.push(...list.map(a => ({
    id: UID(), u: Date.now(), course: p.id, child: p.child, date: a.date, qty: a.qty, actual: 0,
    status: 'todo', time: a.time ?? p.time ?? '', endTime: a.endTime ?? p.endTime ?? '', order: a.order ?? p.order ?? 0,
    label: a.label ?? '', minutes: Number(p.minutes) || 0, personal: 0, seq: null,
    photo: '', started: 0, finished: ''
  })));
}
function syncRepeat(p) {
  if (!p || p.finite || p.status !== '진행 중') return false;
  const through = addD(TODAY(), 55);
  if ((p.generated || '') >= through) return false;
  const start = p.generated ? addD(p.generated, 1) : p.start;
  const have = new Set(tasksOf(p).map(t => t.date));
  const list = start <= through ? planTasks(p, start, through).filter(a => !have.has(a.date)) : [];
  if (!list.length) return false;
  pushTasks(p, list); p.generated = through;
  return true;
}
function descOf(t) {
  if (!t) return '';
  if (t.personal) return t.label || '개인 학습';
  const p = courseOf(t.course); if (!p) return t.label || '';
  const i = TYPES.indexOf(p.type), unit = UNITS[i] || '회';
  if (!(Number(t.qty) > 0)) return t.label || (assignOf(p) === 'free' ? '자유 학습' : '분량 없음');
  if (p.finite && i <= 2) {
    const ordered = tasksOf(p).slice().sort((a, b) => a.date.localeCompare(b.date) || a.id.localeCompare(b.id));
    const before = ordered.slice(0, ordered.findIndex(x => x.id === t.id)).reduce((n, x) => n + (x.status === 'done' ? x.actual : x.qty), Number(p.initial) || 0);
    const n = t.status === 'done' ? t.actual : t.qty;
    return n ? (n === 1 ? `${before + 1}` : `${before + 1}–${before + n}`) + unit : '분량 없음';
  }
  return `${t.qty}${unit}`;
}
function slotSort(a, b) { return (a.time || '99:99').localeCompare(b.time || '99:99') || ((a.order || 9999) - (b.order || 9999)) || String(a.id).localeCompare(String(b.id)); }
function kidClass(child) { const i = S.kids.findIndex(k => k.id === child); return i < 0 ? '' : `k${(i % 3) + 1}`; }

/* ---------- 자람책장 ---------- */
const BOOK_STATUS = ['읽을 예정', '읽는 중', '완독'];
const BOOK_CATEGORIES = ['그림책', '동화', '소설', '시', '역사·인물', '과학·수학', '사회·철학', '예술', '외국어', '교육', '기타'];
/* 독서 방식: 계획 없이 / 목표일까지 나누기 / 하루 쪽수 / 하루 시간 / 하루 장(챕터) / 자유독서 */
const BOOK_MODES = [['none', '계획 없이 등록'], ['goal', '목표일까지 나눠 읽기'], ['pages', '하루 쪽수만큼'], ['minutes', '하루 시간(분)만큼'], ['chapters', '하루 장(챕터)만큼'], ['free', '자유독서 (계획 없이)']];
const MODE_LABEL = { none: '계획 없음', goal: '목표일까지', pages: '하루 쪽수', minutes: '하루 시간', chapters: '하루 장', free: '자유독서' };
const bookOf = id => (S ? S.books.find(b => b.id === id) : null);
const bookCourseOf = b => (b && b.courseId ? courseOf(b.courseId) : null);
function bookVisible(b) {
  if (!b) return false;
  if (!b.child) return true; // 가족 공용 책은 모두의 책장에 보여요
  if (isParent()) return true;
  return b.child === UI.studentId;
}
function bookUnit(b) { return b && b.plan && b.plan.mode === 'chapters' ? '장' : '쪽'; }
function bookProgress(b) {
  const chap = !!(b.plan && b.plan.mode === 'chapters' && Number(b.chapters) > 0);
  const total = chap ? Number(b.chapters) : Number(b.pages) || 0;
  const done = chap ? Math.min(Number(b.lastChapter) || 0, total) : Math.min(Number(b.lastPage) || 0, total);
  return { done, total, unit: chap ? '장' : '쪽', pct: total ? clamp(Math.round(done / total * 100), 0, 100) : 0 };
}
const coverSrc = c => (!c ? '' : (/^https?:\/\//.test(c) ? c : photoRef(c)));
function coverTag(cover, cls = '', alt = '책 표지') {
  if (!cover) return '';
  if (/^https?:\/\//.test(cover)) return `<img class="${cls}" src="${E(cover)}" alt="${E(alt)}" loading="lazy" referrerpolicy="no-referrer">`;
  return photoTag(cover, cls, alt);
}
function bookSort(a, b) {
  if (a.status !== b.status) return BOOK_STATUS.indexOf(a.status) - BOOK_STATUS.indexOf(b.status);
  if (a.status === '완독') return String(b.finished || '').localeCompare(String(a.finished || '')) || (b.u - a.u);
  return (b.u || 0) - (a.u || 0);
}
/* 이 책의 계획에 붙은 교육과정(책 읽기)에서 오늘 날짜 학습을 완료로 표시 */
function markBookTask(course, gained, date) {
  if (!course || !gained) return null;
  const d = date || TODAY();
  const list = tasksOf(course).filter(t => t.date === d);
  let t = list[0];
  if (!t) {
    t = { id: UID(), u: Date.now(), course: course.id, child: course.child, date: d, qty: gained, actual: 0, status: 'todo', time: course.time || '', endTime: course.endTime || '', order: course.order || 0, label: '자람책장 기록', photo: '', started: 0, finished: '' };
    S.tasks.push(t);
  }
  t.actual = (Number(t.actual) || 0) + gained;
  t.status = 'done';
  t.finished = d;
  t.u = Date.now();
  return t;
}
/* 완독 — 성장기록에 책마다 한 번만 남긴다(중복 방지: book.finishNote) */
function finishBookRecord(b, extra = {}) {
  b.status = '완독';
  b.finished = extra.date || b.finished || TODAY();
  if (!(b.plan && b.plan.mode === 'chapters')) {
    if (Number(b.pages) > 0) b.lastPage = Number(b.pages);
  } else if (Number(b.chapters) > 0) {
    b.lastChapter = Number(b.chapters);
  }
  if (!b.started) b.started = b.finished;
  const course = bookCourseOf(b);
  if (course) { course.status = '완료'; course.u = Date.now(); }
  const title = `『${b.title}』 완독`;
  let note = b.finishNote ? S.notes.find(n => n.id === b.finishNote) : null;
  if (note) {
    note.title = title; note.date = b.finished; note.u = Date.now();
    if (extra.text) note.text = extra.text;
  } else {
    note = { id: UID(), u: Date.now(), child: b.child, kind: '독서', title, text: extra.text || '', date: b.finished, photo: '', author: isParent() ? 'parent' : 'student', bookId: b.id };
    S.notes.push(note);
    b.finishNote = note.id;
  }
  b.u = Date.now();
  syncBookFinishPoint(b, readingFallback());
  syncReadingDayPoint(b, b.finished || TODAY(), readingFallback());
  return note;
}
/* 4단계 — 자람책장 책으로 독서 프로젝트(목표) 만들기. 책의 읽기 교재를 목표에 잇는다 */
function bookProjectOf(b) {
  if (!b) return null;
  return S.goals.find(g => g.bookId === b.id) || null;
}
function ensureBookProject(b, o = {}) {
  if (!b) throw new Error('책을 찾지 못했어요.');
  if (b.status === '완독') throw new Error('이미 완독한 책이에요. 읽는 중인 책으로 만들 수 있어요.');
  const title = String(o.title || '').trim() || `『${b.title}』 독서 프로젝트`;
  const start = o.start || TODAY();
  const end = o.end || '';
  if (end && end < start) throw new Error('목표일은 시작일과 같거나 그 뒤로 골라 주세요.');
  let g = bookProjectOf(b);
  if (g) Object.assign(g, { title: title.slice(0, 80), kind: '프로젝트', start, end, memo: String(o.memo || '').slice(0, 300), child: g.child || b.child || '', bookId: b.id, u: Date.now() });
  else {
    g = { id: UID(), u: Date.now(), child: b.child || '', kind: '프로젝트', title: title.slice(0, 80), start, end, memo: String(o.memo || '').slice(0, 300), bookId: b.id };
    S.goals.push(g);
  }
  let c = bookCourseOf(b);
  if (!c) {
    const chap = (b.plan && b.plan.mode === 'chapters') || (!Number(b.pages) && Number(b.chapters) > 0);
    const total = chap ? Number(b.chapters) : Number(b.pages);
    if (!(total > 0)) throw new Error('책 정보에 전체 쪽수(또는 장 수)를 먼저 적어 주세요.');
    const days = (S.days && S.days.length ? S.days : [1, 2, 3, 4, 5]).slice();
    const r = applyBookPlan(b, { mode: chap ? 'chapters' : 'goal', start, goal: end || addD(start, 30), perDay: 1, days });
    c = r.course || bookCourseOf(b);
  }
  if (c) { c.goalId = g.id; c.u = Date.now(); }
  b.u = Date.now();
  return { goal: g, course: c };
}
/* 독후활동 — 책마다 하나(book.reviewNote)로 이어서 고쳐 쓴다 */
function saveBookReview(b, extra = {}) {
  const title = `『${b.title}』 독후활동`;
  let note = b.reviewNote ? S.notes.find(n => n.id === b.reviewNote) : null;
  const text = extra.text != null ? extra.text : '';
  if (note) {
    note.title = title; note.text = text; note.date = extra.date || note.date; note.u = Date.now();
  } else {
    note = { id: UID(), u: Date.now(), child: b.child, kind: '독서', title, text, date: extra.date || TODAY(), photo: '', author: isParent() ? 'parent' : 'student', bookId: b.id };
    S.notes.push(note);
    b.reviewNote = note.id;
  }
  if (b.status === '읽을 예정') b.status = '읽는 중';
  b.u = Date.now();
  return note;
}
/* 책 진도 기록 — 화면과 점검 스크립트가 함께 쓰는 단일 경로 */
function applyReading(b, o = {}) {
  const prevPage = Number(b.lastPage) || 0, prevChap = Number(b.lastChapter) || 0;
  const chapterMode = !!(b.plan && b.plan.mode === 'chapters');
  const pageNow = o.lastPage != null ? clamp(Number(o.lastPage) || 0, 0, Number(b.pages) || 0) : prevPage;
  const chapNow = o.lastChapter != null ? clamp(Number(o.lastChapter) || 0, 0, Number(b.chapters) || 0) : prevChap;
  b.lastPage = Math.max(prevPage, pageNow);
  b.lastChapter = Math.max(prevChap, chapNow);
  const gained = chapterMode ? b.lastChapter - prevChap : b.lastPage - prevPage;
  b.u = Date.now();
  if (b.status === '읽을 예정') b.status = '읽는 중';
  if (!b.started) b.started = o.date || TODAY();
  const course = bookCourseOf(b);
  if (course && gained > 0) {
    const t = markBookTask(course, gained, o.date || TODAY());
    if (o.minutes > 0 && t) t.minutes = Number(o.minutes);
    if (t) {
      syncPointsForTask(t, false);
      syncReadingForTask(t);
    }
  } else if (gained > 0) {
    syncReadingDayPoint(b, o.date || TODAY(), readingFallback());
  }
  let finished = false;
  if (!chapterMode && Number(b.pages) > 0 && b.lastPage >= Number(b.pages) && b.status !== '완독') { finishBookRecord(b, { text: '' }); finished = true; }
  if (chapterMode && Number(b.chapters) > 0 && b.lastChapter >= Number(b.chapters) && b.status !== '완독') { finishBookRecord(b, { text: '' }); finished = true; }
  return { gained, finished };
}

/* 원터치 완료·취소 — 학습 기록 화면과 자람교실 체크가 같은 길을 쓴다 */
function syncBookFromCourse(p) {
  const b = p && p.bookId ? bookOf(p.bookId) : null;
  if (!b || typeUnit(p) !== '쪽') return b;
  const q = doneQty(p), pages = Number(b.pages) || 0;
  b.lastPage = clamp(q, 0, pages || q);
  if (b.status === '읽을 예정' && b.lastPage > 0) b.status = '읽는 중';
  if (pages > 0 && b.lastPage >= pages && b.status !== '완독') finishBookRecord(b, { text: '' });
  else if (b.status === '완독' && b.lastPage < pages) {
    b.status = '읽는 중'; b.finished = '';
    if (b.finishNote) {
      const note = S.notes.find(n => n.id === b.finishNote);
      b.finishNote = '';
      if (note) removeRec('notes', note.id);
    }
    revokeBookFinishPoint(b);
  }
  b.u = Date.now();
  return b;
}
function completeTask(t) {
  if (!t) return null;
  const p = courseOf(t.course);
  const qty = Number(t.qty) || 0;
  t.actual = Math.max(qty, Number(t.actual) || 0);
  t.status = 'done';
  t.finished = TODAY();
  t.started = t.started || Date.now();
  t.u = Date.now();
  if (p) {
    if (p.finite) p.status = doneQty(p) >= p.total ? '완료' : (p.status === '완료' ? '진행 중' : p.status);
    p.u = Date.now();
    syncBookFromCourse(p);
  }
  syncPointsForTask(t, false);
  syncReadingForTask(t);
  return t;
}
function undotask(t) {
  if (!t) return null;
  const p = courseOf(t.course);
  t.actual = 0;
  t.status = 'todo';
  t.finished = '';
  if (t.reviewOf) { t.reviewDone = 0; t.reviewAt = ''; }
  t.u = Date.now();
  if (p) {
    if (p.finite && p.status === '완료') p.status = '진행 중';
    p.u = Date.now();
    syncBookFromCourse(p);
  }
  syncPointsForTask(t, true);
  syncReadingForTask(t);
  return t;
}

/* ---------- 사진 ---------- */
const PHOTO_MEM = new Map();
const imgSrc = s => /^data:image\/(?:png|jpe?g|webp);base64,[A-Za-z0-9+/=]+$/.test(s || '') ? s : '';
const photoRef = p => !p ? '' : (p.startsWith('p:') ? (PHOTO_MEM.get(p.slice(2)) || '') : imgSrc(p));
function photoTag(p, cls = 'shot', alt = '사진') {
  if (!p) return '';
  const url = photoRef(p);
  if (url) return `<img class="${cls}" src="${url}" alt="${E(alt)}">`;
  if (p.startsWith('p:')) return `<img class="${cls}" data-photo="${E(p.slice(2))}" alt="${E(alt)}" style="background:#F4EEE3">`;
  return '';
}
async function loadPhotos() {
  if (!UI.code) return;
  const els = $$('img[data-photo]').filter(el => !el.dataset.busy);
  const ids = Array.from(new Set(els.map(el => el.dataset.photo))).filter(id => id && !PHOTO_MEM.has(id));
  if (!ids.length) return;
  els.forEach(el => { el.dataset.busy = '1'; });
  try {
    const rows = await rpc('mj_photo_get', { p_code: UI.code, p_ids: ids });
    (rows || []).forEach(r => PHOTO_MEM.set(r.id, r.data));
    els.forEach(el => {
      const d = PHOTO_MEM.get(el.dataset.photo);
      if (d) { el.src = d; el.style.background = ''; }
      delete el.dataset.busy;
    });
  } catch (e) { els.forEach(el => { delete el.dataset.busy; }); }
}
async function storePhoto(dataUrl) {
  if (!dataUrl) return '';
  if (!UI.code) return dataUrl;
  const id = UID();
  try {
    const r = await rpc('mj_photo_put', { p_code: UI.code, p_id: id, p_data: dataUrl });
    if (r && r.ok) { PHOTO_MEM.set(id, dataUrl); return 'p:' + id; }
  } catch (e) { }
  return dataUrl;
}
async function prefetchPhotos() {
  if (!UI.code || !S) return;
  const refs = [];
  const add = p => { if (typeof p === 'string' && p.startsWith('p:') && !PHOTO_MEM.has(p.slice(2))) refs.push(p.slice(2)); };
  S.kids.forEach(k => add(k.photo)); S.tasks.forEach(t => add(t.photo));
  S.courses.forEach(c => add(c.cover)); S.notes.forEach(n => add(n.photo));
  S.books.forEach(b => add(b.cover)); S.tasks.forEach(t => add(t.gradePhoto)); S.exams.forEach(e => add(e.photo));
  if (!refs.length) return;
  try {
    const rows = await rpc('mj_photo_get', { p_code: UI.code, p_ids: Array.from(new Set(refs)) });
    (rows || []).forEach(r => PHOTO_MEM.set(r.id, r.data));
  } catch (e) { }
}
function afterRender() {
  loadPhotos();
  if (UI.celebrate) {
    clearTimeout(afterRender.tm);
    afterRender.tm = setTimeout(() => { UI.celebrate = ''; }, 900);
  }
}

/* ---------- 아이콘 ---------- */
const ICON = {
  home: `<svg viewBox="0 0 32 32" aria-hidden="true" fill="none"><path d="M5.8 14.6 16 6.2l10.2 8.4" stroke="#4A3A2C" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/><path d="M8.3 13.4V24.7A1.6 1.6 0 0 0 9.9 26.3h4.3v-4.9a1.9 1.9 0 0 1 3.6 0v4.9h4.3a1.6 1.6 0 0 0 1.6-1.6V13.4" fill="#FFE08A" fill-opacity=".5" stroke="#4A3A2C" stroke-width="1.8" stroke-linejoin="round"/><path d="M16 11.1c.85-1.15 2.75-.66 2.75.95 0 1.35-2.75 2.85-2.75 2.85s-2.75-1.5-2.75-2.85c0-1.61 1.9-2.1 2.75-.95Z" fill="#F3A9B8" stroke="#4A3A2C" stroke-width="1.2" stroke-linejoin="round"/></svg>`,
  book: `<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="6.4" y="7.6" width="19.2" height="5.6" rx="2" fill="#DCEAF9" stroke="#4A3A2C" stroke-width="1.8"/><rect x="6.4" y="13.9" width="19.2" height="5.6" rx="2" fill="#FFF2C4" stroke="#4A3A2C" stroke-width="1.8"/><rect x="6.4" y="20.2" width="19.2" height="5.6" rx="2" fill="#E4EDE0" stroke="#4A3A2C" stroke-width="1.8"/><path d="M10 10.4h4.2M10 16.7h4.2M10 23h4.2" stroke="#4A3A2C" stroke-width="1.2" stroke-linecap="round"/></svg>`,
  cal: `<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="5.4" y="8" width="21.2" height="18" rx="4.2" fill="#FFF2C4" stroke="#4A3A2C" stroke-width="1.8"/><path d="M5.4 13.2h21.2" stroke="#4A3A2C" stroke-width="1.8"/><path d="M11 6.1v3.6M21 6.1v3.6" stroke="#4A3A2C" stroke-width="1.9" stroke-linecap="round"/><circle cx="11" cy="17.9" r="1.45" fill="#4A3A2C"/><circle cx="16" cy="17.9" r="1.45" fill="#EFA7B7"/><circle cx="21" cy="17.9" r="1.45" fill="#4A3A2C"/><circle cx="11" cy="22.4" r="1.45" fill="#4A3A2C"/><circle cx="16" cy="22.4" r="1.45" fill="#4A3A2C"/></svg>`,
  grow: `<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="6" y="17.6" width="5.2" height="8.4" rx="1.7" fill="#DCEAF9" stroke="#4A3A2C" stroke-width="1.7"/><rect x="13.4" y="12.8" width="5.2" height="13.2" rx="1.7" fill="#FFE08A" stroke="#4A3A2C" stroke-width="1.7"/><rect x="20.8" y="8.4" width="5.2" height="17.6" rx="1.7" fill="#E4EDE0" stroke="#4A3A2C" stroke-width="1.7"/><path d="M5 26.4h22" stroke="#4A3A2C" stroke-width="1.9" stroke-linecap="round"/></svg>`,
  gear: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="#4A3A2C" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 14.5a1.7 1.7 0 0 0 .35 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.35 1.7 1.7 0 0 0-1.03 1.56V21a2 2 0 1 1-4 0v-.11a1.7 1.7 0 0 0-1.11-1.56 1.7 1.7 0 0 0-1.87.35l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .35-1.87 1.7 1.7 0 0 0-1.56-1.03H3a2 2 0 1 1 0-4h.11A1.7 1.7 0 0 0 4.67 8.8a1.7 1.7 0 0 0-.35-1.87l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.87.35H9a1.7 1.7 0 0 0 1.03-1.56V3a2 2 0 1 1 4 0v.11a1.7 1.7 0 0 0 1.03 1.56 1.7 1.7 0 0 0 1.87-.35l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.35 1.87V9a1.7 1.7 0 0 0 1.56 1.03H21a2 2 0 1 1 0 4h-.11a1.7 1.7 0 0 0-1.49 1.47Z"/></svg>`,
  plus: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>`,
  print: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="#4A3A2C" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M6.5 9V4.5h11V9"/><rect x="3.5" y="9" width="17" height="7.5" rx="2"/><path d="M6.5 14.5h11V20h-11z"/></svg>`,
  chev: `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="m9 5 7 7-7 7"/></svg>`
};

/* ---------- 공통 조각 ---------- */
function toast(msg) {
  const el = $('#toast'); if (!el) return;
  el.textContent = msg; el.hidden = false;
  clearTimeout(toast.tm); toast.tm = setTimeout(() => { el.hidden = true; }, 3200);
}
function chip(text, cls = '') { return `<span class="chip ${cls}">${E(text)}</span>`; }
function bar(n, d, cls = '') {
  const pct = d ? clamp(Math.round(n / d * 100), 0, 100) : 0;
  return `<div class="progress ${cls}" role="progressbar" aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100"><i style="width:${pct}%"></i></div>`;
}
const btn = (label, action, id = '', cls = '', attrs = '') => `<button type="button" class="${cls}" data-a="${action}" data-id="${E(id)}" ${attrs}>${label}</button>`;
function sectionHead(title, right = '') { return `<div class="section-head"><h2>${E(title)}</h2><div class="pills">${right}</div></div>`; }
const emptyBox = msg => `<p class="empty">${E(msg)}</p>`;

/* ---------- 헤더 · 내비게이션 · 라우터 ---------- */
function paintSync() {
  const dot = $('#syncDot');
  if (dot) dot.className = 'sync-dot ' + ({ ok: 'ok', busy: 'busy', err: 'err', offline: 'err' }[UI.sync] || '');
}
function header() {
  const k = selectedKid();
  const roleLabel = isParent() ? '자람교무실' : '자람교실';
  $('#head').innerHTML = `<div class="bar">
    <div class="brand"><img src="assets/icon-192.png" alt="마음자람홈스쿨"><span class="wordmark"><b>마음자람홈스쿨</b><small>우리 집 학교</small></span></div>
    <div class="tools">
      ${S && S.kids.length ? `<button type="button" class="role-chip" data-a="switch">${E(roleLabel)}<span id="syncDot" class="sync-dot ${({ ok: 'ok', busy: 'busy', err: 'err' }[UI.sync] || '')}" aria-hidden="true"></span></button>` : ''}
      <button type="button" class="icon-btn" data-a="settings" aria-label="설정">${ICON.gear}</button>
    </div>
  </div>`;
}
function navBar() {
  /* 하단 메뉴 4개 — 1. 오늘 / 2. 배움 여정 / 3. 자람책장 / 4. 소원함
     (배움 여정 안에서 교재·목표(교재별 성장 프로젝트) · 시간표 · 성장기록을 오가요) */
  const cur = UI.page === 'books' ? 2 : (UI.page === 'wish' || UI.page === 'garden') ? 3 : (UI.tab === 0 && UI.page !== 'project' ? 0 : 1);
  const items = [[0, '오늘', 'menu-today'], [1, '배움 여정', 'menu-journey'], [2, '자람책장', 'menu-books'], [3, '소원함', 'menu-wish']];
  $('#nav').innerHTML = items.map(([i, label, icon]) =>
    `<button type="button" data-a="nav" data-id="${i}" class="${i === cur ? 'on' : ''}" ${i === cur ? 'aria-current="page"' : ''} aria-label="${label}">${illusImg(icon, 'nav-illus', '')}<span>${label}</span></button>`).join('');
}
function journeyTabs() {
  const cur = UI.tab;
  const tabs = [[1, '교재·목표', 'mgr-bookshelf'], [2, '시간표', 'mgr-calendar'], [3, '성장기록', 'grow-flower']];
  return `<section class="journey-bar" aria-label="배움 여정 안 메뉴">
    <div class="journey-tabs" role="tablist">${tabs.map(([n, label, ic]) =>
      `<button type="button" role="tab" aria-selected="${cur === n}" data-a="goto" data-id="${n}" class="${cur === n ? 'on' : ''}" ${cur === n ? 'aria-current="page"' : ''}>${illusImg(ic, 'illus-xs', '')}<span>${label}</span></button>`).join('')}</div>
  </section>`;
}
function render(opts = {}) {
  if (!S) return;
  const y = window.scrollY;
  document.body.classList.toggle('student', !isParent());
  header(); navBar();
  const navEl = $('#nav'); if (navEl) navEl.style.display = '';
  let body;
  if (UI.page === 'books') body = booksView();
  else if (UI.page === 'wish') body = (typeof wishView === 'function' ? wishView() : '');
  else if (UI.page === 'garden') body = (typeof gardenView === 'function' ? gardenView() : '');
  else if (UI.page === 'project') body = projectPage();
  else if (UI.tab === 0) body = homeView();
  else body = journeyTabs() + ([coursesView, scheduleView, growthView][UI.tab - 1] || coursesView)();
  $('#main').innerHTML = body;
  const foot = $('#foot');
  if (foot) foot.innerHTML = isParent()
    ? `${UI.code ? '가족 코드 ' + E(UI.code) + ' · ' : '이 기기에만 저장 중 · '}${E(S.school)} · 배움으로 자라고, 나눔으로 마음을 키워요`
    : `자람교실 · ${E(S.school)} · 마음이와 자람이가 응원해요`;
  if (opts.keepScroll === false) window.scrollTo(0, 0); else window.scrollTo(0, y);
  paintSync();
  if (typeof afterRender === 'function') afterRender();
}
function goTab(n) { UI.page = ''; UI.tab = clamp(Number(n) || 0, 0, 3); saveLocalOnly(); render({ keepScroll: false }); }

/* ---------- 시작 ---------- */
function boot() {
  loadLocal();
  if (!S || (!UI.code && !UI.localOnly)) {
    header();
    navBar();
    $('#nav').style.display = 'none';
    onboarding();
    return;
  }
  if (!S.kids.length) { onboarding(); return; }
  if (UI.role === 'student' && !kidOf(UI.studentId)) { UI.role = 'parent'; UI.studentId = ''; }
  // 아이 기기는 앱을 새로 열면 늘 자람교실에서 시작한다(PIN을 누르기 전에는 교무실이 열리지 않음)
  if (!parentUnlocked && isChildDevice() && UI.role === 'parent') {
    UI.role = 'student'; UI.tab = 0;
    if (!kidOf(UI.studentId)) UI.studentId = S.kids[0].id;
    saveLocalOnly();
  }
  const grew = S.courses.map(syncRepeat).some(Boolean);
  if (grew) { saveLocalOnly(); if (UI.code) Sync.schedule(900); }
  render();
  Sync.start();
  if (UI.code) Sync.pull(false, true);
  if (!UI.code) UI.sync = 'off';
}
