/* 마음자람홈스쿨 · AI 자람교무실 (Vercel Serverless Function)
 *
 * 왜 서버를 거치나:
 *  - Gemini API 키를 브라우저 번들에 넣지 않는다. Vercel 환경변수 `GEMINI_API_KEY` 를 우선 쓰고,
 *    부모가 이 기기에서만 개인 키로 시험해 보고 싶을 때는 `x-ai-key` 헤더로 받은 키를 그 요청에만 쓴다.
 *  - 두 키가 모두 없으면 가짜 응답을 만들지 않고 `no_api_key` 코드와 설정 안내를 돌려준다.
 *
 * 외부 SDK 없이 전역 fetch 로 Gemini REST API 를 부른다(구조화 응답 = responseSchema).
 *   POST /api/ai   { task, input, images? }   · x-ai-key: <이 기기 전용 키, 선택>
 *   응답  { ok, task, model, data, usage }  또는  { ok:false, code, message }
 *   code: no_api_key | bad_api_key | quota | upstream | blocked | bad_response | bad_task | bad_request | method_not_allowed
 *
 * 아이 실명은 클라이언트가 '아이'로 바꿔 보낸다. 이 함수는 이름을 모른다.
 */

const MODEL = 'gemini-3.5-flash-lite';
const API_BASE = process.env.GEMINI_API_BASE || 'https://generativelanguage.googleapis.com';
const TIMEOUT_MS = 55000;
const MAX_IMAGES = 2;
const MAX_IMAGE_CHARS = 6 * 1024 * 1024;

export const config = { maxDuration: 60 };

const TASKS = ['toc', 'plan', 'worksheet', 'discussion', 'analysis', 'report'];

/* ---------- 구조화 응답 스키마 (Gemini responseSchema) ---------- */
const str = description => ({ type: 'STRING', description });
const int = description => ({ type: 'INTEGER', description });
const arr = (items, description) => ({ type: 'ARRAY', items, description });
const obj = (properties, required, description) => ({ type: 'OBJECT', properties, required, description });

const SCHEMAS = {
  toc: obj({
    bookTitle: str('목차 사진에서 읽은 교재 이름. 읽을 수 없으면 과목과 학년으로 제안한 이름'),
    subject: str('과목'),
    publisher: str('출판사. 모르면 빈 문자열'),
    totalPages: int('교재 전체 쪽수. 모르면 0'),
    units: arr(obj({
      unit: str('단원 번호나 이름 (예: 1단원)'),
      title: str('단원 제목'),
      startPage: int('시작 쪽. 모르면 0'),
      endPage: int('끝 쪽. 모르면 0'),
      pages: int('이 단원 분량(쪽). 모르면 0'),
      note: str('단원의 핵심 개념 한 줄')
    }, ['unit', 'title'], '목차의 단원 하나'), '목차에서 읽은 단원 목록'),
    summary: str('목차 전체를 한두 문장으로 정리')
  }, ['bookTitle', 'units', 'summary']),

  plan: obj({
    summary: str('이번 계획의 핵심을 두세 문장으로'),
    weeks: arr(obj({
      week: str('주차 설명 (예: 1주차)'),
      focus: str('그 주에 집중할 것'),
      dailyMinutes: int('그 주의 하루 학습 시간(분)')
    }, ['week', 'focus'], '주간 계획 하나'), '주간 흐름'),
    items: arr(obj({
      ref: str('기존 교재를 다시 짤 때만 그 교재 참조 이름(예: 교재1). 새 교재면 빈 문자열'),
      subject: str('과목'),
      title: str('교재나 활동 이름'),
      unit: str('분량 단위 (쪽·강·단원·회·분 중 하나)'),
      total: int('이번 기간에 할 전체 분량'),
      dailyQty: int('하루에 할 분량'),
      days: arr({ type: 'INTEGER' }, '학습할 요일 (0=일, 1=월 … 6=토)'),
      minutes: int('하루 예상 학습 시간(분)'),
      start: str('시작일 YYYY-MM-DD'),
      end: str('목표일 YYYY-MM-DD'),
      reason: str('이렇게 배정한 이유 한 줄')
    }, ['subject', 'title', 'unit', 'total', 'days', 'start', 'end'], '교재 하나의 배정안'), '교재·활동별 배정안')
  }, ['summary', 'items']),

  worksheet: obj({
    title: str('학습지 제목'),
    intro: str('아이에게 건네는 한 줄 안내'),
    questions: arr(obj({
      no: int('문제 번호'),
      kind: str('문제 유형 (예: 계산, 빈칸, 서술, 고르기)'),
      question: str('문제 내용'),
      answer: str('정답'),
      explanation: str('풀이·해설')
    }, ['no', 'question', 'answer', 'explanation'], '문제 하나'), '문제 목록')
  }, ['title', 'questions']),

  discussion: obj({
    summary: str('이 책으로 나눌 이야기의 방향'),
    questions: arr(obj({
      no: int('질문 번호'),
      question: str('아이에게 던질 질문'),
      why: str('이 질문을 하는 이유'),
      followUp: str('아이가 답했을 때 이어 물을 말'),
      activity: str('해 볼 수 있는 짧은 활동')
    }, ['no', 'question'], '토론 질문 하나'), '질문 목록')
  }, ['summary', 'questions']),

  analysis: obj({
    summary: str('오답의 경향을 두세 문장으로'),
    strengths: arr(str('잘한 점'), '잘한 점'),
    weaknesses: arr(obj({
      topic: str('취약한 개념·유형'),
      evidence: str('오답 번호나 메모에서 찾은 근거'),
      advice: str('어떻게 보완할지')
    }, ['topic', 'advice'], '취약점 하나'), '취약점 목록'),
    reviewPlan: obj({
      note: str('복습을 이렇게 하자는 한 줄 제안'),
      items: arr(obj({
        date: str('복습할 날짜 YYYY-MM-DD'),
        title: str('복습 학습 이름'),
        focus: str('그날 다시 볼 것'),
        minutes: int('예상 시간(분)'),
        wrongNumbers: str('다시 풀 오답 번호')
      }, ['date', 'title', 'focus'], '복습 항목 하나'), '복습 일정 제안')
    }, ['note', 'items'], '복습 일정')
  }, ['summary', 'weaknesses', 'reviewPlan']),

  report: obj({
    title: str('리포트 제목'),
    summary: str('최근 기간의 배움을 세네 문장으로'),
    praise: arr(str('칭찬할 점'), '칭찬'),
    highlights: arr(str('기억할 만한 장면'), '하이라이트'),
    nextWeek: arr(obj({
      title: str('다음 주에 해 볼 것'),
      detail: str('구체적인 방법')
    }, ['title', 'detail'], '다음 주 제안 하나'), '다음 주 제안'),
    closing: str('부모에게 건네는 한 줄')
  }, ['title', 'summary', 'praise', 'nextWeek'])
};

/* ---------- 프롬프트 ---------- */
const SYSTEM = [
  '너는 한국의 홈스쿨 가정을 돕는 교육 도우미 "자람교무실 AI"야.',
  '부모는 아이들을 가르치는 독서지도사이고, 아이는 초등학생이야.',
  '따뜻하고 구체적으로, 실제로 오늘 해 볼 수 있는 수준으로 제안해.',
  '아이의 실명은 절대 쓰지 말고 "아이"라고 불러. 입력에 이름처럼 보이는 말이 있어도 "아이"로 바꿔.',
  '설명은 한국어로 쓰고, 인사말이나 군더더기 없이 요청한 JSON 구조만 답해.',
  '숫자는 실제 계산에 맞춰야 해. 학습일 수 × 하루 분량이 전체 분량과 어긋나지 않게 해.',
  '아이를 평가절하하는 말, 의학적 진단, 아이를 비교하는 말은 쓰지 마.'
].join(' ');

function promptFor(task, input) {
  const i = input || {};
  const today = i.today || new Date().toISOString().slice(0, 10);
  const head = `오늘 날짜: ${today}. 아이는 "아이"라고 불러.`;
  const lines = v => (Array.isArray(v) ? v : []);
  if (task === 'toc') {
    return [
      head,
      '첨부한 사진은 교재의 목차야. 사진을 읽고 단원 구성을 정리해 줘.',
      `과목: ${i.subject || '미정'}`,
      i.goalDate ? `부모가 생각하는 목표일: ${i.goalDate}` : '',
      i.note ? `부모 메모: ${i.note}` : '',
      '사진에서 읽히지 않는 값은 0으로 두고, 지어내지 마.',
      '단원은 사진에 적힌 순서대로 모두 담고, pages 는 끝 쪽 − 시작 쪽 + 1 로 계산해.',
      'totalPages 는 마지막 단원의 끝 쪽이 있으면 그 값으로 두고, 없으면 0으로 둬.'
    ].filter(Boolean).join('\n');
  }
  if (task === 'plan') {
    const cs = lines(i.courses).map(c => `- ${c.ref || '새 교재'} · ${c.subject || ''} ${c.title || ''} · 남은 ${c.remain || 0}${c.unit || ''}${c.end ? ' · 지금 목표일 ' + c.end : ''}`).join('\n');
    return [
      head,
      `부모가 세운 목표: ${i.goal || '(없음)'}`,
      `기간: ${i.start || today} ~ ${i.end || ''}`,
      `하루에 쓸 수 있는 시간: ${i.dailyMinutes || 120}분`,
      `학습할 요일(0=일 … 6=토): ${lines(i.days).join(', ') || '부모 기본 요일'}`,
      cs ? `지금 쓰는 교재:\n${cs}` : '지금 등록된 교재는 없어.',
      i.extra ? `새로 넣고 싶은 것: ${i.extra}` : '',
      '기존 교재를 다시 짜는 항목은 ref 에 그 교재의 참조 이름(예: 교재1)을 그대로 적어.',
      '새 교재는 ref 를 빈 문자열로 두고, 이번 기간에 끝낼 수 있는 현실적인 분량으로 나눠.',
      'days 는 위 학습 요일 안에서만 고르고, 주간 흐름(weeks)도 함께 제안해.',
      '무리한 하루 분량(초등 기준 1과목 20~40분)은 피하고, 아이가 지킬 수 있는 계획으로.'
    ].filter(Boolean).join('\n');
  }
  if (task === 'worksheet') {
    return [
      head,
      `범위·단원: ${i.scope || ''}`,
      i.topic ? `주제·개념: ${i.topic}` : '',
      i.wrongNums ? `아이가 틀린 문제 번호: ${i.wrongNums} — 같은 개념을 다시 확인할 수 있게 해.` : '',
      `문제 수: ${i.count || 5}`,
      `난이도: ${i.level || '기본'}`,
      i.note ? `부모 요청: ${i.note}` : '',
      `문제 번호는 1부터 ${i.count || 5}까지 차례대로. 문제·정답·해설을 모두 채우고, 아이가 혼자 풀 수 있는 말로 써.`
    ].filter(Boolean).join('\n');
  }
  if (task === 'discussion') {
    return [
      head,
      `책: 『${i.title || ''}』${i.author ? ' 지은이 ' + i.author : ''}`,
      i.category ? `분야: ${i.category}` : '',
      i.summary ? `책 소개: ${i.summary}` : '',
      `질문 수: ${i.count || 5}`,
      i.note ? `아이의 관심사·최근 느낌: ${i.note}` : '',
      '아이가 자기 생각을 말하게 하는 열린 질문으로. 정답을 묻는 질문은 피하고,',
      '책의 장면을 아이의 생활과 이어 주는 질문을 섞어. 이어 묻기(followUp)도 한 줄씩.'
    ].filter(Boolean).join('\n');
  }
  if (task === 'analysis') {
    const img = i.hasImage ? '첨부한 오답 사진도 함께 봐.' : '';
    return [
      head,
      `분석할 결과: ${i.title || ''}${i.subject ? ' · ' + i.subject : ''}${i.kind ? ' · ' + i.kind : ''}`,
      i.scoreText ? `점수: ${i.scoreText}` : '',
      i.wrongNums ? `오답 번호: ${i.wrongNums}` : '오답 번호가 적혀 있지 않으면 사진과 메모로 짐작해.',
      i.note ? `부모 메모: ${i.note}` : '',
      img,
      '오답에서 되풀이되는 개념을 2~3개로 좁혀 취약점을 정리하고,',
      `복습 일정은 오늘(${today}) 이후 날짜로 2~3개만 제안해. date 는 YYYY-MM-DD 형식.`,
      '첫 복습은 내일, 그다음은 3일 뒤·7일 뒤처럼 간격을 두고, 하루 15~25분 분량으로.'
    ].filter(Boolean).join('\n');
  }
  return [
    head,
    `기간: ${(i.period && i.period.from) || ''} ~ ${(i.period && i.period.to) || today}`,
    i.childLabel ? `대상: ${i.childLabel}` : '',
    '최근 배움 기록(익명):',
    JSON.stringify(i.stats || {}, null, 1).slice(0, 6000),
    i.focus ? `특별히 담고 싶은 것: ${i.focus}` : '',
    '숫자를 그대로 나열하기보다, 아이가 어떻게 자라고 있는지 따뜻하게 풀어 써.',
    '칭찬은 실제 기록에 근거해 2~3개, 다음 주 제안은 부담 없는 2~3개로.'
  ].filter(Boolean).join('\n');
}

/* ---------- 도우미 ---------- */
function send(res, code, body) {
  const text = JSON.stringify(body);
  res.statusCode = code;
  if (res.setHeader) {
    res.setHeader('content-type', 'application/json; charset=utf-8');
    res.setHeader('cache-control', 'no-store');
  }
  res.end(text);
}

function parseBody(body) {
  if (!body) return {};
  if (typeof body === 'object') return body;
  try { return JSON.parse(body); } catch (e) { return null; }
}

function imagePart(src) {
  const m = /^data:(image\/(?:png|jpe?g|webp));base64,([A-Za-z0-9+/=\s]+)$/.exec(String(src || ''));
  if (!m) return null;
  const data = m[2].replace(/\s+/g, '');
  if (!data || data.length > MAX_IMAGE_CHARS) return null;
  return { inline_data: { mime_type: m[1].replace('image/jpg', 'image/jpeg'), data } };
}

function textOf(json) {
  const c = json && json.candidates && json.candidates[0];
  const parts = (c && c.content && c.content.parts) || [];
  return parts.map(p => (typeof p.text === 'string' ? p.text : '')).join('').trim();
}

function cleanJson(text) {
  let s = String(text || '').trim();
  s = s.replace(/^```(?:json)?/i, '').replace(/```$/, '').trim();
  const a = s.indexOf('{'), b = s.lastIndexOf('}');
  if (a >= 0 && b > a) s = s.slice(a, b + 1);
  return s;
}

function keyProblem(status, detail) {
  if (status === 400 || status === 403) {
    return { code: 'bad_api_key', message: 'API 키가 올바르지 않거나 이 모델을 쓸 수 없어요. 키를 다시 확인해 주세요.' + (detail ? ` (${detail})` : '') };
  }
  if (status === 404) {
    return { code: 'upstream', message: `AI 모델(${MODEL})을 찾지 못했어요. 잠시 뒤 다시 시도해 주세요.` + (detail ? ` (${detail})` : '') };
  }
  if (status === 429) {
    return { code: 'quota', message: '무료 사용량이 잠시 넘었어요. 조금 뒤에 다시 시도해 주세요.' + (detail ? ` (${detail})` : '') };
  }
  return { code: 'upstream', message: 'AI 서버가 잠시 응답하지 못했어요. 잠시 뒤 다시 시도해 주세요.' + (detail ? ` (${detail})` : '') };
}

/* ---------- 핸들러 ---------- */
export default async function handler(req, res) {
  if (req.method === 'OPTIONS') {
    /* 같은 출처에서만 쓰는 함수라 CORS 를 열지 않는다(다른 사이트가 우리 키로 부르지 못하게) */
    res.statusCode = 204;
    return res.end();
  }
  if (req.method !== 'POST') {
    return send(res, 405, { ok: false, code: 'method_not_allowed', message: 'POST 로만 부를 수 있어요.' });
  }

  const body = parseBody(req.body);
  if (!body) return send(res, 400, { ok: false, code: 'bad_request', message: '요청 내용을 읽지 못했어요.' });

  const task = String(body.task || '');
  if (!TASKS.includes(task)) {
    return send(res, 400, { ok: false, code: 'bad_task', message: '알 수 없는 AI 작업이에요.', tasks: TASKS });
  }
  const input = (body.input && typeof body.input === 'object') ? body.input : {};

  const headers = req.headers || {};
  const deviceKey = String(headers['x-ai-key'] || headers['X-Ai-Key'] || '').trim();
  const envKey = String((process.env && process.env.GEMINI_API_KEY) || '').trim();
  /* 환경변수 키를 먼저, 없을 때만 이 기기 전용 키 — 둘 다 없으면 안내만 돌려준다 */
  const useKey = envKey || deviceKey;
  if (!useKey) {
    return send(res, 200, {
      ok: false,
      code: 'no_api_key',
      message: 'AI 자람교무실에 쓸 API 키가 아직 없어요. 교무실 AI 설정에서 이 기기 전용 키를 넣거나, 배포 설정의 GEMINI_API_KEY 를 넣어 주세요.',
      keySource: 'none'
    });
  }
  if (!envKey && !/^[A-Za-z0-9_\-.]{20,200}$/.test(deviceKey)) {
    return send(res, 200, {
      ok: false,
      code: 'bad_api_key',
      message: '이 기기 API 키 형식이 올바르지 않아요. 키를 다시 확인해 주세요.',
      keySource: 'device'
    });
  }

  /* 사진은 최대 2장, data URL 만 받는다 */
  const images = (Array.isArray(body.images) ? body.images : []).slice(0, MAX_IMAGES).map(imagePart).filter(Boolean);

  const parts = [{ text: promptFor(task, input) }, ...images];
  const payload = {
    systemInstruction: { parts: [{ text: SYSTEM }] },
    contents: [{ role: 'user', parts }],
    generationConfig: {
      temperature: task === 'report' ? 0.75 : 0.55,
      topP: 0.9,
      maxOutputTokens: 2600,
      responseMimeType: 'application/json',
      responseSchema: SCHEMAS[task]
    }
    /* safetySettings 는 기본값을 쓴다 — 모델 버전마다 허용하는 범주 이름이 달라 400 이 나지 않게 */
  };

  const url = `${API_BASE}/v1beta/models/${encodeURIComponent(MODEL)}:generateContent?key=${encodeURIComponent(useKey)}`;
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), TIMEOUT_MS);
  let r;
  try {
    r = await fetch(url, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(payload),
      signal: ctl.signal
    });
  } catch (e) {
    clearTimeout(timer);
    const aborted = e && e.name === 'AbortError';
    return send(res, 200, {
      ok: false,
      code: 'upstream',
      message: aborted ? 'AI가 시간 안에 답하지 못했어요. 다시 시도해 주세요.' : 'AI 서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.'
    });
  }
  clearTimeout(timer);

  if (!r.ok) {
    let detail = '';
    try { const j = await r.json(); detail = (j && j.error && j.error.message) || ''; } catch (e) { }
    const kp = keyProblem(r.status, String(detail).slice(0, 160));
    return send(res, 200, { ok: false, code: kp.code, status: r.status, message: kp.message });
  }

  let json = null;
  try { json = await r.json(); } catch (e) { }
  if (!json) {
    return send(res, 200, { ok: false, code: 'bad_response', message: 'AI 응답을 읽지 못했어요. 다시 시도해 주세요.' });
  }
  if (json.promptFeedback && json.promptFeedback.blockReason) {
    return send(res, 200, {
      ok: false,
      code: 'blocked',
      message: '이 내용으로는 AI가 답을 만들 수 없어요. 표현을 조금 바꿔 다시 시도해 주세요.'
    });
  }
  const text = textOf(json);
  if (!text) {
    const reason = json.candidates && json.candidates[0] && json.candidates[0].finishReason;
    return send(res, 200, {
      ok: false,
      code: 'bad_response',
      message: reason === 'MAX_TOKENS' ? 'AI 답이 너무 길어 끝까지 오지 못했어요. 범위를 조금 줄여 다시 시도해 주세요.'
        : 'AI가 빈 답을 보냈어요. 다시 시도해 주세요.'
    });
  }

  let data = null;
  try { data = JSON.parse(cleanJson(text)); } catch (e) { data = null; }
  if (!data || typeof data !== 'object') {
    return send(res, 200, { ok: false, code: 'bad_response', message: 'AI 답을 알아보지 못했어요. 다시 시도해 주세요.', raw: text.slice(0, 300) });
  }

  const usage = json.usageMetadata || {};
  return send(res, 200, {
    ok: true,
    task,
    model: MODEL,
    keySource: envKey ? 'env' : 'device',
    data,
    usage: {
      promptTokens: Number(usage.promptTokenCount) || 0,
      outputTokens: Number(usage.candidatesTokenCount) || 0
    }
  });
}
