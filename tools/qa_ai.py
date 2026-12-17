"""5순위 점검 — AI 자람교무실.
로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내) + **실제 api/ai.js 함수**를 브라우저 안에서 실행하고,
그 함수가 부르는 Gemini REST 를 가짜 응답 서버로 받아 6가지 기능을 끝까지 눌러 본다.

  (1) 교재 목차 사진 인식 → 미리보기 → 교재 폼 자동 채움
  (2) 교육과정 설계 → 항목 선택 → 적용 → 되돌리기
  (3) 학습지·복습 문제 → 저장·인쇄
  (4) 독서 토론 질문 → 독후활동 저장
  (5) 오답 분석·복습 제안 → 복습 일정 적용
  (6) 주간 교육 리포트 → 저장·조회
  + no_api_key·bad_api_key·quota·blocked·bad_response, 동의 안내, 일일 상한,
    아이 실명 익명화, 아이 화면·ACTIONS 차단, 이 기기 키가 가족 기록에 안 담김,
    예전 데이터 호환·기기 병합, 1~4순위 회귀, 넘침 0, 콘솔/페이지 오류 0

사용: python3 tools/qa_ai.py
결과: screenshots/ai-report.json
"""
import base64, copy, functools, http.server, json, os, re, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
PORT = 8155
BASE = "http://127.0.0.1:%d/" % PORT

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:500]})
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra)[:300] if not cond else ""))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


STORE, PHOTOS = {}, {}
AI_MODE = {"mode": "ok"}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("access-control-allow-origin", "*")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/api/books":
            return self._send({"ok": True, "items": []})
        if p == "/assets/app.js":
            js = open(os.path.join(HERE, "assets/app.js"), encoding="utf-8").read().replace("https://nwvnwhucpfjuplectnij.supabase.co", "")
            b = js.encode()
            self.send_response(200)
            self.send_header("content-type", "application/javascript; charset=utf-8")
            self.send_header("content-length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        super().do_GET()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-headers", "*")
        self.end_headers()

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        fn = self.path.split("?")[0].rsplit("/", 1)[-1]
        if fn == "mj_create":
            STORE[body["p_code"]] = {"name": body.get("p_name") or "", "rev": 1, "data": body.get("p_data") or {}}
            return self._send({"ok": True, "code": body["p_code"], "rev": 1})
        if fn in ("mj_get", "mj_rev"):
            row = STORE.get(body["p_code"])
            if not row:
                return self._send({"found": False})
            out = {"found": True, "code": body["p_code"], "name": row["name"], "rev": row["rev"]}
            if fn == "mj_get":
                out["data"] = copy.deepcopy(row["data"])
            return self._send(out)
        if fn == "mj_put":
            row = STORE.get(body["p_code"])
            if not row:
                return self._send({"ok": False, "error": "not_found"})
            if int(body.get("p_rev") or 0) != row["rev"]:
                return self._send({"ok": False, "conflict": True, "rev": row["rev"], "data": row["data"]})
            row["data"] = body.get("p_data") or row["data"]
            row["name"] = body.get("p_name") or row["name"]
            row["rev"] += 1
            return self._send({"ok": True, "code": body["p_code"], "rev": row["rev"]})
        if fn == "mj_photo_get":
            ids = body.get("p_ids") or []
            return self._send([{"id": i, "data": PHOTOS[i]} for i in ids if i in PHOTOS])
        if fn == "mj_photo_put":
            PHOTOS[body.get("p_id")] = body.get("p_data")
            return self._send({"ok": True})
        return self._send({"ok": False, "error": "unknown"}, 404)


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


threading.Thread(target=Srv(("127.0.0.1", PORT), H).serve_forever, daemon=True).start()

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAFElEQVR4nGP8z4APMOGVHbHSAEEsAROxAn+EwpcAAAAASUVORK5CYII=")
PHOTO_PATH = os.path.join(HERE, ".tmp", "qa-ai-toc.png")
os.makedirs(os.path.dirname(PHOTO_PATH), exist_ok=True)
open(PHOTO_PATH, "wb").write(PNG)

# ---------- 실제 api/ai.js 를 브라우저에서 실행하는 다리 ----------
AI_SRC = open(os.path.join(HERE, "api", "ai.js"), encoding="utf-8").read()
AI_SRC = "\n".join(l for l in AI_SRC.splitlines() if not l.startswith("export const config"))
AI_SRC = AI_SRC.replace("export default async function handler", "async function handler")

BRIDGE = r"""
window.process = window.process || { env: {} };
window.__gemini = { mode: 'ok', calls: [] };
window.__aiReqs = [];
(function () {
  const process = window.process;
/*__AI_SRC__*/
  window.__aiHandler = handler;

  function gJson(obj, status) {
    return new Response(JSON.stringify(obj), { status: status || 200, headers: { 'content-type': 'application/json' } });
  }
  window.__gJson = gJson;

  function addDays(base, n) {
    const d = new Date(base + 'T12:00:00'); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10);
  }

  function fakeData(payload, prompt) {
    const props = Object.keys((((payload.generationConfig || {}).responseSchema) || {}).properties || {});
    const today = (prompt.match(/오늘 날짜: (\d{4}-\d{2}-\d{2})/) || [])[1] || '2026-12-13';
    const num1 = (re, dflt) => { const m = prompt.match(re); return m ? Number(m[1]) : dflt; };
    if (props.includes('units')) {
      const subject = (prompt.match(/과목: (.+)/) || [])[1] || '수학';
      return {
        bookTitle: '초등 수학 4-1', subject: subject, publisher: '배움출판', totalPages: 152,
        units: [
          { unit: '1단원', title: '큰 수', startPage: 10, endPage: 45, pages: 36, note: '만·억 단위' },
          { unit: '2단원', title: '각도', startPage: 46, endPage: 79, pages: 34, note: '각의 크기' },
          { unit: '3단원', title: '곱셈과 나눗셈', startPage: 80, endPage: 121, pages: 42, note: '세 자리 수' },
          { unit: '4단원', title: '평면도형', startPage: 122, endPage: 149, pages: 28, note: '사각형' }
        ],
        summary: '모두 네 단원, 140쪽 분량이에요.'
      };
    }
    if (props.includes('weeks')) {
      const start = (prompt.match(/기간: (\d{4}-\d{2}-\d{2}) ~ (\d{4}-\d{2}-\d{2})/) || [])[1] || today;
      const end = (prompt.match(/기간: (\d{4}-\d{2}-\d{2}) ~ (\d{4}-\d{2}-\d{2})/) || [])[2] || addDays(today, 28);
      const dm = prompt.match(/학습할 요일\(0=일 … 6=토\): (.+)/);
      const days = dm ? dm[1].split(',').map(s => Number(s.trim())).filter(n => n >= 0 && n <= 6) : [1, 2, 3, 4, 5];
      const items = [];
      prompt.split('\n').filter(l => l.startsWith('- 교재')).forEach(l => {
        const parts = l.slice(2).split(' · ');
        const ref = (parts[0] || '').trim();
        const st = (parts[1] || '').trim().split(' ');
        const remainPart = (parts[2] || '').replace(/[^0-9]/g, '');
        const title = st.slice(1).join(' ') || '기존 교재';
        const remain = Number(remainPart) || 20;
        items.push({
          ref: ref, subject: st[0] || '수학', title: title, unit: '쪽', total: remain,
          dailyQty: Math.max(1, Math.ceil(remain / 8)), days: days, minutes: 25,
          start: start, end: end, reason: '기존 교재를 목표일에 맞춰 다시 나눴어요.'
        });
      });
      items.push({
        ref: '', subject: '국어', title: 'AI 국어 독해', unit: '쪽', total: 40, dailyQty: 5,
        days: days, minutes: 20, start: start, end: end, reason: '독해를 조금씩 더했어요.'
      });
      return {
        summary: '기존 교재는 목표일에 맞춰 다시 나누고, 국어 독해를 새로 더했어요.',
        weeks: [{ week: '1주차', focus: '진도 적응', dailyMinutes: 60 }, { week: '2주차', focus: '복습과 확인', dailyMinutes: 70 }],
        items: items
      };
    }
    if (props.includes('intro')) {
      const scope = (prompt.match(/범위·단원: (.+)/) || [])[1] || '이번 단원';
      const topic = (prompt.match(/주제·개념: (.+)/) || [])[1] || '개념';
      const n = num1(/문제 수: (\d+)/, 3);
      const qs = [];
      for (let i = 1; i <= n; i++) {
        qs.push({ no: i, kind: '계산', question: scope + ' ' + i + '번: ' + topic + '을 이용해 풀어 보세요.', answer: String(i * 3), explanation: topic + '을 차근차근 계산해요.' });
      }
      return { title: scope + ' 학습지', intro: topic + '을 다시 확인해 보자.', questions: qs };
    }
    if (props.includes('reviewPlan')) {
      const title = (prompt.match(/분석할 결과: (.+)/) || [])[1] || '오답';
      const wrong = (prompt.match(/오답 번호: (.+)/) || [])[1] || '';
      return {
        summary: '곱셈에서 받아올림을 자주 놓쳤어요. 같은 유형을 다시 풀면 좋아질 거예요.',
        strengths: ['계산 속도가 빨라요'],
        weaknesses: [
          { topic: '받아올림', evidence: '오답 ' + wrong, advice: '자리별로 나눠 계산해 보기' },
          { topic: '문장제', evidence: '풀이 과정이 짧아요', advice: '식을 먼저 적는 연습' }
        ],
        reviewPlan: {
          note: '하루 20분씩 세 번 다시 풀어 보세요.',
          items: [
            { date: addDays(today, 1), title: '받아올림 다시 풀기', focus: '오답 ' + wrong + ' 다시 풀기', minutes: 20, wrongNumbers: wrong },
            { date: addDays(today, 3), title: '곱셈 문장제', focus: '식 세우기', minutes: 20, wrongNumbers: wrong },
            { date: addDays(today, 7), title: '곱셈 확인 학습', focus: '전체 다시 풀기', minutes: 20, wrongNumbers: wrong }
          ]
        }
      };
    }
    if (props.includes('praise')) {
      let stats = {};
      const m = prompt.match(/최근 배움 기록\(익명\):\n([\s\S]*?)\n(?:특별히|숫자를)/);
      try { stats = m ? JSON.parse(m[1]) : {}; } catch (e) { stats = {}; }
      const p = stats.taskSummary || { planned: 0, done: 0 };
      const subs = (stats.subjects || []).map(s => s.subject).join('·') || '여러 과목';
      return {
        title: '주간 교육 리포트',
        summary: '이번 주에는 계획한 ' + p.planned + '개 중 ' + p.done + '개를 마쳤어요. ' + subs + '을 꾸준히 이어 갔어요.',
        praise: ['스스로 체크한 날이 늘었어요', '틀린 문제를 다시 본 것이 큰 힘이에요'],
        highlights: ['읽던 책을 끝까지 읽었어요'],
        nextWeek: [{ title: '받아올림 복습', detail: '주 2회 10분씩' }, { title: '책 읽기 이어 가기', detail: '하루 15쪽' }],
        closing: '이번 주도 충분히 잘하고 있어요.'
      };
    }
    const bk = (prompt.match(/책: 『(.+?)』/) || [])[1] || '책';
    const n = num1(/질문 수: (\d+)/, 2);
    const qs = [];
    for (let i = 1; i <= n; i++) {
      qs.push({ no: i, question: bk + '에서 주인공이 ' + i + '번째로 한 선택은 무엇이었나요?', why: '아이의 생각을 듣기 위해', followUp: '너라면 어떻게 했을까?', activity: '장면 그려 보기' });
    }
    return { summary: bk + '로 나눌 이야기', questions: qs };
  }

  window.__fakeGemini = fakeData;

  async function runAiHandler(reqObj) {
    return await new Promise((resolve, reject) => {
      let statusCode = 200;
      const res = {
        setHeader() { },
        getHeader() { return ''; },
        set statusCode(v) { statusCode = v; },
        get statusCode() { return statusCode; },
        end(b) { const noBody = (statusCode === 204 || statusCode === 205 || statusCode === 304); resolve(new Response(noBody ? null : (b || ''), { status: statusCode, headers: { 'content-type': 'application/json' } })); },
        write(b) { },
        send(b) { this.end(b); }
      };
      try { const p = window.__aiHandler(reqObj, res); if (p && p.catch) p.catch(reject); } catch (e) { reject(e); }
    });
  }
  window.__runAi = async (body, headers, method) => {
    const r = await runAiHandler({ method: method || 'POST', headers: headers || {}, body: body == null ? '' : JSON.stringify(body), url: '/api/ai' });
    let json = null;
    try { json = await r.json(); } catch (e) { json = null; }
    return { status: r.status, json: json };
  };

  const origFetch = window.fetch.bind(window);
  window.fetch = async function (input, init) {
    const url = typeof input === 'string' ? input : ((input && input.url) || '');
    const method = String((init && init.method) || (input && input.method) || 'GET').toUpperCase();
    if (/\/api\/ai$/.test(url) || url === 'api/ai') {
      const bodyText = (init && init.body) || '';
      let parsed = {};
      try { parsed = JSON.parse(bodyText || '{}'); } catch (e) { parsed = {}; }
      window.__aiReqs.push(parsed);
      const h = {};
      const hs = (init && init.headers) || {};
      if (hs.forEach) { hs.forEach((v, k) => { h[String(k).toLowerCase()] = v; }); }
      else { Object.keys(hs).forEach(k => { h[String(k).toLowerCase()] = hs[k]; }); }
      return runAiHandler({ method: method, headers: h, body: bodyText, url: url });
    }
    if (url.indexOf('https://generativelanguage.googleapis.com') === 0) {
      const payload = JSON.parse((init && init.body) || '{}');
      window.__gemini.calls.push({ url: url, payload: payload });
      const prompt = (((payload.contents || [])[0] || {}).parts || []).map(p => p.text || '').join('\n');
      const mode = window.__gemini.mode;
      if (mode === '429') return gJson({ error: { message: 'Resource has been exhausted' } }, 429);
      if (mode === '400') return gJson({ error: { message: 'API key not valid. Please pass a valid API key.' } }, 400);
      if (mode === 'block') return gJson({ promptFeedback: { blockReason: 'SAFETY' } });
      if (mode === 'empty') return gJson({ candidates: [{ content: { parts: [] }, finishReason: 'STOP' }] });
      if (mode === 'badjson') return gJson({ candidates: [{ content: { parts: [{ text: '죄송하지만 JSON으로 답할 수 없어요.' }] } }] });
      const data = fakeData(payload, prompt);
      const text = mode === 'fence' ? '```json\n' + JSON.stringify(data) + '\n```' : JSON.stringify(data);
      return gJson({
        candidates: [{ content: { parts: [{ text: text }], role: 'model' }, finishReason: 'STOP' }],
        usageMetadata: { promptTokenCount: 1200, candidatesTokenCount: 480 },
        modelVersion: 'gemini-3.5-flash-lite'
      }, 200);
    }
    return origFetch(input, init);
  };
})();
""".replace("/*__AI_SRC__*/", AI_SRC)


def ui_js(code="", role="parent", device="", student="", local=False, **kw):
    d = {"code": code, "rev": 0, "role": role, "studentId": student, "localOnly": local, "device": device,
         "tab": 0, "page": "", "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "", "place": "",
         "phase": "진행 중", "goalView": "course", "bkChild": "", "bkStatus": "전체", "bkQuery": "", "courseQuery": "",
         "growQuery": "", "sync": "ok", "at": 0}
    d.update(kw)
    return d


def ctx_with(br, code="", data=None, role="parent", device="", student="", local=False, w=375, h=812, extra_ls=None, **kw):
    ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ls = {"mj-v3-local": json.dumps(ui_js(code, role, device, student, local, **kw), ensure_ascii=False)}
    if data is not None:
        ls["mj-v3-data"] = json.dumps(data, ensure_ascii=False)
    if extra_ls:
        ls.update(extra_ls)
    ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    return ctx, page


def snap(page, name):
    page.evaluate("document.getElementById('toast').hidden = true")
    page.wait_for_timeout(120)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def js(page, s, *args):
    return page.evaluate(s, *args)


def txt(page):
    return page.evaluate("document.getElementById('main').innerText")


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def overflow(page):
    return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def sheet_overflow(page):
    return page.evaluate("(() => { const s = document.querySelector('.sheet'); return s ? s.scrollWidth - s.clientWidth : -1; })()")


def ai_reqs(page):
    return js(page, "window.__aiReqs.length")


def gemini_calls(page):
    return js(page, "window.__gemini.calls.length")


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx, page = ctx_with(br)
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(300)
    page.evaluate(BRIDGE)
    page.wait_for_timeout(100)
    ok("api/ai.js 핸들러를 브라우저에서 실행할 수 있음", js(page, "typeof window.__aiHandler") == "function")

    # ---------- A. api/ai.js 단위 점검 ----------
    n0 = gemini_calls(page)
    r = js(page, "window.__runAi({ task: 'report', input: {} })")
    ok("키가 없으면 no_api_key 로 안내(가짜 응답 없음)",
       r["json"] and r["json"]["ok"] is False and r["json"]["code"] == "no_api_key", r)
    ok("키가 없을 때 Gemini 는 부르지 않음", gemini_calls(page) == n0, gemini_calls(page) - n0)
    ok("키 없음 안내 문구에 설정 방법이 담김", "API 키" in (r["json"] or {}).get("message", ""), (r["json"] or {}).get("message", "")[:120])

    r = js(page, "window.__runAi({ task: 'report', input: {} }, {}, 'GET')")
    ok("GET 은 405 method_not_allowed", r["status"] == 405 and r["json"]["code"] == "method_not_allowed", r)
    r = js(page, "window.__runAi(null, {}, 'OPTIONS')")
    ok("OPTIONS 는 204", r["status"] == 204, r)
    r = js(page, "window.__runAi({ task: 'nope', input: {} }, { 'x-ai-key': 'abcdefghijklmnopqrstuvwx' })")
    ok("모르는 작업은 bad_task", r["status"] == 400 and r["json"]["code"] == "bad_task", r)
    r = js(page, "window.__runAi({ task: 'report', input: {} }, { 'x-ai-key': 'short' })")
    ok("형식이 틀린 이 기기 키는 bad_api_key", r["json"]["code"] == "bad_api_key", r["json"])

    js(page, "window.process.env.GEMINI_API_KEY = 'env-key-0123456789abcdef'")
    n1 = gemini_calls(page)
    r = js(page, "window.__runAi({ task: 'report', input: { today: '%s' } }, { 'x-ai-key': 'device-key-0123456789abcdef' })" % TODAY)
    c = js(page, "window.__gemini.calls[window.__gemini.calls.length - 1]")
    ok("환경변수 키를 먼저 씀(keySource env)", r["json"] and r["json"].get("keySource") == "env", r["json"] and r["json"].get("keySource"))
    ok("Gemini 요청 URL 에 환경변수 키·모델 이름", "env-key-0123456789abcdef" in (c or {}).get("url", "") and "gemini-3.5-flash-lite" in (c or {}).get("url", ""), (c or {}).get("url", "")[:160])
    ok("Gemini 요청 본문에 JSON 스키마·시스템 지시", (c or {})["payload"]["generationConfig"]["responseMimeType"] == "application/json"
       and (c or {})["payload"]["generationConfig"]["responseSchema"]["type"] == "OBJECT"
       and "systemInstruction" in (c or {})["payload"], list((c or {}).get("payload", {}).keys()))
    ok("성공 응답에 data·model·usage", r["json"]["ok"] and r["json"]["model"] == "gemini-3.5-flash-lite" and r["json"]["usage"]["promptTokens"] == 1200, r["json"].get("usage"))

    js(page, "window.process.env.GEMINI_API_KEY = ''")
    r = js(page, "window.__runAi({ task: 'worksheet', input: { today: '%s', scope: '3단원', count: 2 } }, { 'x-ai-key': 'device-key-0123456789abcdef' })" % TODAY)
    c = js(page, "window.__gemini.calls[window.__gemini.calls.length - 1]")
    ok("환경변수가 없으면 이 기기 키로 부름(keySource device)", r["json"].get("keySource") == "device" and "device-key-0123456789abcdef" in c["url"], r["json"].get("keySource"))
    ok("문제 수만큼 문제를 돌려줌", len(r["json"]["data"]["questions"]) == 2, r["json"]["data"].get("questions"))

    r = js(page, "window.__runAi({ task: 'toc', input: { today: '%s', subject: '수학' }, images: ['data:image/png;base64,%s'] }, { 'x-ai-key': 'device-key-0123456789abcdef' })" % (TODAY, base64.b64encode(PNG).decode()))
    c = js(page, "window.__gemini.calls[window.__gemini.calls.length - 1]")
    parts = c["payload"]["contents"][0]["parts"]
    ok("사진은 inline_data 로 Gemini 에 전달", any("inline_data" in x for x in parts), [list(x.keys()) for x in parts])
    ok("사진과 함께 목차 스키마 응답", len(r["json"]["data"]["units"]) == 4, r["json"]["data"].get("units") and len(r["json"]["data"]["units"]))

    js(page, "window.__gemini.mode = 'fence'")
    r = js(page, "window.__runAi({ task: 'report', input: { today: '%s' } }, { 'x-ai-key': 'device-key-0123456789abcdef' })" % TODAY)
    ok("```json 울타리가 있어도 JSON 을 읽음", r["json"]["ok"] and r["json"]["data"]["title"] == '주간 교육 리포트', r["json"].get("code"))
    js(page, "window.__gemini.mode = '429'")
    r = js(page, "window.__runAi({ task: 'report', input: {} }, { 'x-ai-key': 'device-key-0123456789abcdef' })")
    ok("Gemini 429 → quota", r["json"]["code"] == "quota" and r["json"]["status"] == 429, r["json"])
    js(page, "window.__gemini.mode = '400'")
    r = js(page, "window.__runAi({ task: 'report', input: {} }, { 'x-ai-key': 'device-key-0123456789abcdef' })")
    ok("Gemini 400 → bad_api_key", r["json"]["code"] == "bad_api_key", r["json"])
    js(page, "window.__gemini.mode = 'block'")
    r = js(page, "window.__runAi({ task: 'report', input: {} }, { 'x-ai-key': 'device-key-0123456789abcdef' })")
    ok("차단된 요청 → blocked", r["json"]["code"] == "blocked", r["json"])
    js(page, "window.__gemini.mode = 'empty'")
    r = js(page, "window.__runAi({ task: 'report', input: {} }, { 'x-ai-key': 'device-key-0123456789abcdef' })")
    ok("빈 답 → bad_response", r["json"]["code"] == "bad_response", r["json"])
    js(page, "window.__gemini.mode = 'badjson'")
    r = js(page, "window.__runAi({ task: 'report', input: {} }, { 'x-ai-key': 'device-key-0123456789abcdef' })")
    ok("JSON 이 아닌 답 → bad_response", r["json"]["code"] == "bad_response", r["json"])
    js(page, "window.__gemini.mode = 'ok'")

    # ---------- B. 가족 만들기·기본 자료 ----------
    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(250)
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(900)
    code = js(page, "UI.code")
    hamin, jiwoo = js(page, "S.kids[0].id"), js(page, "S.kids[1].id")
    ok("점검용 가족 준비", bool(code) and bool(hamin), code)
    # 부모가 이 기기 키를 넣어 둔 상태(가짜 Gemini 로 응답) — 키 저장 UI 는 뒤에서 따로 점검
    js(page, "localStorage.setItem('mj-ai-key', 'AIzaSyTESTdeviceKey0123456789abcdef')")

    page.evaluate("ACTIONS.close()")
    page.evaluate("ACTIONS.courseForm('')")
    page.wait_for_timeout(400)
    page.select_option('form[data-form=course] select[name=assign]', "goal")
    page.fill('form[data-form=course] input[name=subject]', "수학")
    page.fill('form[data-form=course] input[name=title]', "검정고시 수학")
    page.fill('form[data-form=course] input[name=start]', TODAY)
    page.fill('form[data-form=course] input[name=end]', add(TODAY, 30))
    page.fill('form[data-form=course] input[name=total]', "20")
    for v in range(7):
        sel = 'form[data-form="course"] input[name="days"][value="%d"]' % v
        if not page.is_checked(sel):
            page.check(sel)
    page.wait_for_timeout(150)
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(700)
    course_id = js(page, "S.courses[0].id")
    ok("점검용 교재·오늘 학습 준비", bool(course_id) and js(page, "S.tasks.filter(t => t.course === '%s').length" % course_id) > 0)

    page.evaluate("ACTIONS.bookForm('')")
    page.wait_for_timeout(350)
    page.fill('form[data-form=book] input[name=title]', "몽실언니")
    page.fill('form[data-form=book] input[name=author]', "권정생")
    page.fill('form[data-form=book] input[name=pages]', "200")
    page.fill('form[data-form=book] input[name=category]', "소설")
    page.click('form[data-form=book] [type=submit]')
    page.wait_for_timeout(700)
    book_id = js(page, "S.books[0] && S.books[0].id")
    ok("점검용 책장 책 준비", bool(book_id), book_id)

    task_id = js(page, "(() => { const t = S.tasks.find(t => t.course === '%s'); return t ? t.id : ''; })()" % course_id)
    js(page, "ACTIONS.toggleDone('%s')" % task_id)
    page.wait_for_timeout(300)
    js(page, "ACTIONS.gradeForm('%s')" % task_id)
    page.wait_for_timeout(350)
    page.fill('form[data-form=grade] input[name=correct]', "8")
    page.fill('form[data-form=grade] input[name=totalQ]', "10")
    page.fill('form[data-form=grade] input[name=wrongNums]', "3, 7")
    page.select_option('form[data-form=grade] select[name=reviewWhen]', "none")
    page.click('form[data-form=grade] [type=submit]')
    page.wait_for_timeout(700)
    ok("점검용 채점 기록(오답 3, 7) 준비", js(page, "S.tasks.find(t => t.id === '%s').gradeStatus" % task_id) == "done")

    # ---------- C. AI 카드·설정 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(500)
    home = txt(page)
    ok("부모 홈에 AI 자람교무실 카드", "AI 자람교무실" in home and "선생님의 계획을 AI가 거들어요" in home, home[:120])
    ok("부모 홈에 6가지 기능 버튼", js(page, "document.querySelectorAll('[data-a=aiForm]').length") == 6, js(page, "document.querySelectorAll('[data-a=aiForm]').length"))
    ok("부모 홈 AI 카드 넘침 0", overflow(page) == 0, overflow(page))
    snap(page, "ai-home-iphone")

    js(page, "ACTIONS.settings()")
    page.wait_for_timeout(350)
    ok("설정에 AI 키·사용량 안내", "AI 자람교무실" in sheet(page) and "오늘 사용" in sheet(page))
    js(page, "ACTIONS.close(); ACTIONS.aiSettings()")
    page.wait_for_timeout(350)
    st = sheet(page)
    ok("AI 설정 시트: 이 기기 키 입력·무료 티어 안내",
       "이 기기 전용 Gemini API 키" in st and "Google 서비스 개선" in st and "localStorage" in st, st[:200])
    snap(page, "ai-settings-iphone")
    js(page, "ACTIONS.close()")

    # ---------- D. 동의 안내 ----------
    n_req = ai_reqs(page)
    js(page, "ACTIONS.aiForm('worksheet')")
    page.wait_for_timeout(350)
    form_txt = sheet(page)
    ok("AI 폼에 무료 티어 데이터 학습 안내", "Google 서비스 개선" in form_txt, form_txt[:200])
    ok("처음에는 동의 체크가 비어 있음", js(page, "!document.querySelector('form[data-form=aiAsk] input[name=consent]').checked"))
    page.fill('form[data-form=aiAsk] input[name=scope]', "3단원 곱셈")
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(400)
    err = js(page, "document.querySelector('form[data-form=aiAsk] .form-err').textContent")
    ok("동의 없이 보내면 요청하지 않고 안내", "동의" in err and ai_reqs(page) == n_req, err)
    page.check('form[data-form=aiAsk] input[name=consent]')
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(700)
    ok("동의하고 보내면 요청이 나감", ai_reqs(page) == n_req + 1)
    ok("동의 기록을 이 기기에 저장", js(page, "localStorage.getItem('mj-ai-consent')") == "1")
    js(page, "ACTIONS.close()")

    # ---------- E. 기능 1 — 목차 사진 ----------
    js(page, "ACTIONS.aiForm('toc')")
    page.wait_for_timeout(350)
    ok("목차 폼에 사진 칸·과목", js(page, "!!document.querySelector('form[data-form=aiAsk] input[name=photo]') && !!document.querySelector('form[data-form=aiAsk] input[name=subject]')"))
    page.fill('form[data-form=aiAsk] input[name=subject]', "수학")
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(300)
    ok("사진 없이 보내면 안내", "목차 사진" in js(page, "document.querySelector('form[data-form=aiAsk] .form-err').textContent"))
    page.set_input_files('form[data-form=aiAsk] input[name=photo]', PHOTO_PATH)
    page.wait_for_timeout(300)
    n_req = ai_reqs(page)
    snap(page, "ai-form-toc-iphone")
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1200)
    pv = sheet(page)
    ok("목차 미리보기: 4단원·쪽수·요약", "1단원" in pv and "3단원" in pv and "쪽" in pv and "네 단원" in pv, pv[:200])
    ok("목차 요청에 사진·과목이 담김", js(page, "window.__aiReqs[%d].task" % n_req) == "toc" and js(page, "window.__aiReqs[%d].images.length" % n_req) == 1)
    snap(page, "ai-preview-toc-iphone")
    js(page, "ACTIONS.aiApply()")
    page.wait_for_timeout(500)
    cf = js(page, """(() => { const f = document.querySelector('form[data-form=course]'); if (!f) return null;
        return { title: f.elements.title.value, subject: f.elements.subject.value, total: f.elements.total.value, memo: f.elements.memo.value }; })()""")
    ok("적용하면 교재 폼이 목차로 채워짐", cf and cf["title"] == "초등 수학 4-1" and cf["subject"] == "수학" and cf["total"] == "140", cf)
    ok("교재 폼 메모에 단원 표", cf and "1단원" in cf["memo"] and "10~45쪽" in cf["memo"], cf and cf["memo"][:80])
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(800)
    ok("목차로 만든 교재가 저장됨", js(page, "S.courses.some(c => c.title === '초등 수학 4-1' && c.total === 140)"))

    # ---------- F. 기능 2 — 교육과정 설계 ----------
    before = js(page, "({ courses: S.courses.length, tasks: S.tasks.length })")
    js(page, "ACTIONS.aiForm('plan')")
    page.wait_for_timeout(400)
    ok("교육과정 폼: 기존 교재 고르기", "검정고시 수학" in sheet(page) and js(page, "document.querySelectorAll('form[data-form=aiAsk] input[name=courseRef]').length") >= 1)
    page.fill('form[data-form=aiAsk] input[name=goal]', "2월까지 수학 마치고 독해 늘리기")
    page.fill('form[data-form=aiAsk] input[name=start]', TODAY)
    page.fill('form[data-form=aiAsk] input[name=end]', add(TODAY, 21))
    page.fill('form[data-form=aiAsk] input[name=dailyMinutes]', "90")
    page.check('form[data-form=aiAsk] input[name=courseRef]')
    snap(page, "ai-form-plan-iphone")
    n_req = ai_reqs(page)
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1400)
    req = js(page, "window.__aiReqs[%d]" % n_req)
    body_txt = json.dumps(req, ensure_ascii=False)
    ok("교육과정 요청에 목표·기간·가용 시간·요일",
       req["input"]["goal"].startswith("2월까지") and req["input"]["start"] == TODAY and req["input"]["end"] == add(TODAY, 21)
       and req["input"]["dailyMinutes"] == 90 and req["input"]["days"] == [1, 2, 3, 4, 5],
       {k: req["input"].get(k) for k in ("goal", "start", "end", "dailyMinutes", "days")})
    ok("교육과정 요청에 기존 교재 참조·남은 분량", req["input"]["courses"] and req["input"]["courses"][0]["ref"].startswith("교재") and req["input"]["courses"][0]["remain"] >= 0, req["input"].get("courses"))
    ok("요청 본문에 아이 실명이 없고 '아이'로 바뀜", "하민" not in body_txt and "지우" not in body_txt and "아이" in body_txt)
    pv = sheet(page)
    ok("교육과정 미리보기: 기존·새 교재 구분", "기존 교재" in pv and "새 교재" in pv and "검정고시 수학" in pv, pv[:200])
    ok("미리보기: 주간 흐름·하루 분량", "1주차" in pv and "하루" in pv, pv[:200])
    snap(page, "ai-preview-plan-iphone")
    # 모두 해제하고 적용 → 안내
    js(page, "document.querySelectorAll('#modal input[name=pick]').forEach(x => x.checked = false)")
    js(page, "ACTIONS.aiApply()")
    page.wait_for_timeout(300)
    ok("항목을 모두 빼면 적용하지 않고 안내", "골라" in js(page, "document.querySelector('#modal .form-err').textContent") and js(page, "S.courses.length") == before["courses"], js(page, "document.querySelector('#modal .form-err').textContent"))
    js(page, "document.querySelectorAll('#modal input[name=pick]').forEach(x => x.checked = true)")
    snap_json = js(page, "JSON.stringify({ c: S.courses, t: S.tasks })")
    js(page, "ACTIONS.aiApply()")
    page.wait_for_timeout(900)
    after = js(page, "({ courses: S.courses.length, tasks: S.tasks.length, newCourse: S.courses.find(c => c.title === 'AI 국어 독해') ? { total: S.courses.find(c => c.title === 'AI 국어 독해').total, end: S.courses.find(c => c.title === 'AI 국어 독해').end } : null })")
    ok("적용: 새 교재가 실제 교육과정에 생김", after["courses"] == before["courses"] + 1 and after["newCourse"] and after["newCourse"]["total"] == 40, after)
    ok("적용: 기존 교재 일정이 목표일로 다시 짜임", js(page, "S.courses.find(c => c.title === '검정고시 수학').end") == add(TODAY, 21), js(page, "S.courses.find(c => c.title === '검정고시 수학').end"))
    ok("적용: 학습(태스크)이 함께 배정됨", after["tasks"] > before["tasks"], [before["tasks"], after["tasks"]])
    ok("적용 결과에 되돌리기 버튼", "되돌리기" in sheet(page))
    snap(page, "ai-applied-plan-iphone")
    js(page, "ACTIONS.aiUndo()")
    page.wait_for_timeout(600)
    ok("되돌리기: 교재·학습이 적용 전과 똑같아짐", js(page, "JSON.stringify({ c: S.courses, t: S.tasks })") == snap_json)
    ok("되돌리기는 1회만", js(page, "AI.undo === null"))
    js(page, "ACTIONS.aiUndo()")
    page.wait_for_timeout(200)
    ok("되돌릴 것이 없으면 안내만", "되돌릴 적용이 없어요" in js(page, "document.getElementById('toast').textContent"))

    # ---------- G. 기능 3 — 학습지 ----------
    n_req = ai_reqs(page)
    js(page, "ACTIONS.aiForm('worksheet')")
    page.wait_for_timeout(350)
    page.fill('form[data-form=aiAsk] input[name=scope]', "3단원 곱셈")
    page.fill('form[data-form=aiAsk] input[name=topic]', "받아올림")
    page.fill('form[data-form=aiAsk] input[name=wrongNums]', "3, 7")
    page.fill('form[data-form=aiAsk] input[name=count]', "3")
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1200)
    req = js(page, "window.__aiReqs[%d]" % n_req)
    ok("학습지 요청에 범위·주제·오답·문제 수", req["input"]["scope"] == "3단원 곱셈" and req["input"]["wrongNums"] == "3, 7" and req["input"]["count"] == 3, req["input"])
    pv = sheet(page)
    ok("학습지 미리보기: 3문제·정답·해설", "1번" in pv and "3번" in pv and "정답" in pv and "계산해요" in pv, pv[:200])
    snap(page, "ai-preview-worksheet-iphone")
    js(page, "ACTIONS.aiApply()")
    page.wait_for_timeout(700)
    ok("학습지 저장(AI 기록 1)", js(page, "S.aiDocs.filter(d => d.kind === 'worksheet').length") == 1)
    ok("저장 시트에 인쇄 버튼", "인쇄" in sheet(page))
    wid = js(page, "S.aiDocs.find(d => d.kind === 'worksheet').id")
    js(page, "buildAiDocPrint(aiDocOf('worksheet:%s'))" % wid)
    pv = js(page, "document.getElementById('printView').textContent")
    ok("학습지 인쇄물에 문제·정답과 해설", "정답과 해설" in pv and "3단원 곱셈 1번" in pv, pv[:160])
    js(page, "ACTIONS.aiDoc('worksheet:%s')" % wid)
    page.wait_for_timeout(300)
    ok("저장한 학습지를 다시 볼 수 있음", "3단원 곱셈" in sheet(page))
    snap(page, "ai-doc-worksheet-iphone")
    js(page, "ACTIONS.close()")
    js(page, "ACTIONS.aiUndo()")
    page.wait_for_timeout(500)
    ok("학습지 되돌리기", js(page, "S.aiDocs.filter(d => d.kind === 'worksheet').length") == 0)

    # ---------- H. 기능 4 — 독서 토론 ----------
    n_req = ai_reqs(page)
    js(page, "ACTIONS.aiForm('discussion')")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=aiAsk] select[name=book]', "b:" + book_id)
    page.wait_for_timeout(200)
    ok("책장 책을 고르면 제목이 채워짐", js(page, "document.querySelector('form[data-form=aiAsk] input[name=title]').value") == "몽실언니")
    page.fill('form[data-form=aiAsk] input[name=count]', "2")
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1100)
    req = js(page, "window.__aiReqs[%d]" % n_req)
    ok("토론 요청에 책 제목·질문 수", req["input"]["title"] == "몽실언니" and req["input"]["count"] == 2, req["input"])
    ok("토론 미리보기 2질문", "몽실언니에서" in sheet(page) and "이어 묻기" in sheet(page), sheet(page)[:160])
    js(page, "ACTIONS.aiApply()")
    page.wait_for_timeout(700)
    ok("독후활동으로 저장", js(page, "!!(bookOf('%s') || {}).reviewNote" % book_id))
    note_txt = js(page, "(() => { const b = bookOf('%s'); const n = S.notes.find(x => x.id === b.reviewNote); return n ? n.text : ''; })()" % book_id)
    ok("독후활동 노트에 질문이 담김", "몽실언니에서" in note_txt, note_txt[:80])
    js(page, "UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(500)
    ok("성장기록 배움 이야기에 토론 노트", "독후활동" in txt(page) and "몽실언니" in txt(page))
    js(page, "ACTIONS.aiUndo()")
    page.wait_for_timeout(500)
    ok("토론 되돌리기: 독후활동 연결 해제", js(page, "!(bookOf('%s') || {}).reviewNote" % book_id))

    # ---------- I. 기능 5 — 오답 분석·복습 ----------
    n_req = ai_reqs(page)
    js(page, "ACTIONS.aiForm('analysis')")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=aiAsk] select[name=source]', "grade:" + task_id)
    page.wait_for_timeout(250)
    ok("채점 기록을 고르면 오답 번호가 채워짐", js(page, "document.querySelector('form[data-form=aiAsk] input[name=wrongNums]').value") == "3, 7", js(page, "document.querySelector('form[data-form=aiAsk] input[name=wrongNums]').value"))
    ok("채점 기록을 고르면 분석 이름·과목", js(page, "document.querySelector('form[data-form=aiAsk] input[name=subject]').value") == "수학", js(page, "document.querySelector('form[data-form=aiAsk] input[name=subject]').value"))
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1200)
    req = js(page, "window.__aiReqs[%d]" % n_req)
    ok("오답 요청에 오답 번호·점수", req["input"]["wrongNums"] == "3, 7" and "8/10" in req["input"]["scoreText"], req["input"].get("scoreText"))
    ok("오답 미리보기: 취약점·복습 3일", "받아올림" in sheet(page) and "복습 일정 제안" in sheet(page) and js(page, "document.querySelectorAll('#modal input[name=pick]').length") == 3, sheet(page)[:160])
    snap(page, "ai-preview-analysis-iphone")
    notes_before = js(page, "S.notes.length")
    js(page, "ACTIONS.aiApply()")
    page.wait_for_timeout(700)
    rv = js(page, "S.tasks.filter(t => String(t.reviewOf || '').indexOf('ai:') === 0)")
    ok("복습 일정 3일이 실제 학습으로 들어감", len(rv) == 3 and sorted(x["date"] for x in rv) == [add(TODAY, 1), add(TODAY, 3), add(TODAY, 7)], [x["date"] for x in rv])
    ok("복습 학습에 오답 번호가 붙음", all(x["reviewNums"] == "3, 7" for x in rv), [x["reviewNums"] for x in rv])
    ok("분석 요약이 성장기록에 남음", js(page, "S.notes.length") == notes_before + 1 and "AI 오답 분석" in js(page, "S.notes[S.notes.length-1].title"))
    js(page, "UI.tab=2; UI.view='day'; UI.day='%s'; UI.filter=''; render({keepScroll:false})" % add(TODAY, 1))
    page.wait_for_timeout(500)
    ok("시간표에 복습 학습이 보임", "복습 · 받아올림" in txt(page), txt(page)[:160])
    snap(page, "ai-review-timetable-iphone")
    js(page, "ACTIONS.aiUndo()")
    page.wait_for_timeout(500)
    ok("오답 분석 되돌리기: 복습·요약이 사라짐", js(page, "S.tasks.filter(t => String(t.reviewOf || '').indexOf('ai:') === 0).length") == 0 and js(page, "S.notes.length") == notes_before)

    # ---------- J. 기능 6 — 주간 리포트 ----------
    n_req = ai_reqs(page)
    js(page, "UI.tab=0; render(); ACTIONS.aiForm('report')")
    page.wait_for_timeout(350)
    page.fill('form[data-form=aiAsk] textarea[name=focus]', "읽기 습관")
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1200)
    req = js(page, "window.__aiReqs[%d]" % n_req)
    st = req["input"]["stats"]
    ok("리포트 요청에 최근 7일 통계(계획·완료·과목·책)", st["taskSummary"]["planned"] >= 1 and st["taskSummary"]["done"] >= 1 and st["subjects"] and "reading" in st["books"], st.get("taskSummary"))
    ok("리포트 요청에 채점·시험·복습 요약", "exams" in st and "reviews" in st, list(st.keys()))
    pv = sheet(page)
    ok("리포트 미리보기: 요약·칭찬·다음 주", "이번 주에는" in pv and "칭찬" in pv and "다음 주 제안" in pv, pv[:160])
    snap(page, "ai-preview-report-iphone")
    js(page, "ACTIONS.aiApply()")
    page.wait_for_timeout(700)
    rid = js(page, "S.aiDocs.find(d => d.kind === 'report').id")
    ok("리포트 저장", bool(rid) and js(page, "S.aiDocs.filter(d => d.kind === 'report').length") == 1)
    js(page, "UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(500)
    ok("성장기록에 AI 기록", "AI 기록 1" in txt(page), txt(page)[:120])
    snap(page, "ai-growth-report-iphone")
    js(page, "ACTIONS.aiDoc('report:%s')" % rid)
    page.wait_for_timeout(350)
    ok("저장한 리포트 다시 보기", "주간 리포트" in sheet(page) and "이번 주에는" in sheet(page))
    snap(page, "ai-doc-report-iphone")
    js(page, "ACTIONS.close(); buildAiDocPrint(aiDocOf('report:%s'))" % rid)
    pv = js(page, "document.getElementById('printView').textContent")
    ok("리포트 인쇄물", "이번 주 배움" in pv and "다음 주 제안" in pv, pv[:120])
    js(page, "ACTIONS.aiUndo()")
    page.wait_for_timeout(500)
    ok("리포트 되돌리기", js(page, "S.aiDocs.filter(d => d.kind === 'report').length") == 0)

    # ---------- K. 오류 처리·키 설정·상한 ----------
    js(page, "window.process.env.GEMINI_API_KEY = ''")
    # 1) 이 기기 키를 저장 — 상태·서버 기록에 담기지 않아야 한다
    js(page, "ACTIONS.aiSettings()")
    page.wait_for_timeout(300)
    page.fill('form[data-form=aiKey] input[name=key]', "AIzaSyTESTdeviceKey0123456789abcdef")
    page.click('form[data-form=aiKey] [type=submit]')
    page.wait_for_timeout(500)
    ok("이 기기 키 저장", js(page, "localStorage.getItem('mj-ai-key')") == "AIzaSyTESTdeviceKey0123456789abcdef")
    ok("키는 가족 상태(S)에 담기지 않음", "AIzaSyTESTdeviceKey" not in js(page, "JSON.stringify(S)"))
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(1400)
    srv_json = json.dumps(STORE.get(code, {}).get("data", {}), ensure_ascii=False)
    ok("키는 서버(가족 JSON)에도 담기지 않음", "AIzaSyTESTdeviceKey" not in srv_json)
    n_req = ai_reqs(page)
    js(page, "ACTIONS.aiForm('report')")
    page.wait_for_timeout(350)
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1100)
    ok("이 기기 키로 AI 호출 성공", ai_reqs(page) == n_req + 1 and "주간 교육 리포트" in sheet(page), sheet(page)[:120])
    js(page, "ACTIONS.close()")

    # 2) 무료 사용량 초과(429)
    js(page, "window.__gemini.mode = '429'")
    js(page, "ACTIONS.aiForm('report')")
    page.wait_for_timeout(350)
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(900)
    ok("무료 사용량 초과(429)를 부모에게 안내", "무료 사용량이 잠시 넘었어요" in sheet(page) and "quota" in sheet(page), sheet(page)[:160])
    snap(page, "ai-error-quota-iphone")
    js(page, "ACTIONS.close()")

    # 3) 잘못된 키(400) · JSON 이 아닌 답
    js(page, "window.__gemini.mode = '400'")
    js(page, "ACTIONS.aiForm('report')")
    page.wait_for_timeout(300)
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(900)
    ok("키가 틀리면(400) bad_api_key 안내", "AI 키를 확인해 주세요" in sheet(page) and "bad_api_key" in sheet(page), sheet(page)[:160])
    js(page, "ACTIONS.close(); window.__gemini.mode = 'badjson'")
    js(page, "ACTIONS.aiForm('report')")
    page.wait_for_timeout(300)
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(900)
    ok("JSON 이 아닌 답은 bad_response 안내", "알아보지 못했어요" in sheet(page), sheet(page)[:160])
    js(page, "ACTIONS.close(); window.__gemini.mode = 'ok'")

    # 4) 키가 없을 때(no_api_key) 안내 + 다시 시도
    js(page, "localStorage.removeItem('mj-ai-key'); ACTIONS.aiForm('report')")
    page.wait_for_timeout(350)
    page.fill('form[data-form=aiAsk] textarea[name=focus]', "읽기 습관")
    n_req = ai_reqs(page)
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(900)
    ok("키가 없으면 no_api_key 안내(가짜 답 없음)", "AI 키를 먼저 설정해 주세요" in sheet(page) and ai_reqs(page) == n_req + 1, sheet(page)[:120])
    snap(page, "ai-error-nokey-iphone")
    ok("키 없음 시트에 키 넣기·발급 안내", "이 기기 키 넣기" in sheet(page)
       and js(page, "!!document.querySelector('#modal a[href*=\"aistudio.google.com/apikey\"]')"))
    js(page, "ACTIONS.close(); ACTIONS.aiSettings()")
    page.wait_for_timeout(300)
    ok("설정에 방금 요청 다시 시도", "방금 요청 다시 시도" in sheet(page), sheet(page)[:120])
    # 키를 넣고 '다시 시도'하면 같은 요청이 다시 나간다
    page.fill('form[data-form=aiKey] input[name=key]', "AIzaSyTESTdeviceKey0123456789abcdef")
    page.click('form[data-form=aiKey] [type=submit]')
    page.wait_for_timeout(500)
    n_req = ai_reqs(page)
    js(page, "ACTIONS.aiRetry()")
    page.wait_for_timeout(400)
    ok("키를 넣은 뒤 다시 시도하면 이전 입력이 채워짐", js(page, "document.querySelector('form[data-form=aiAsk] textarea[name=focus]').value") == "읽기 습관", js(page, "document.querySelector('form[data-form=aiAsk] textarea[name=focus]').value"))
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1100)
    ok("다시 시도로 AI 호출 성공", ai_reqs(page) == n_req + 1 and "주간 교육 리포트" in sheet(page), sheet(page)[:120])
    js(page, "ACTIONS.close()")

    # 일일 상한
    js(page, "localStorage.setItem('mj-ai-quota', JSON.stringify({ date: '%s', n: 20 }))" % TODAY)
    n_req = ai_reqs(page)
    js(page, "ACTIONS.aiForm('report')")
    page.wait_for_timeout(300)
    ok("상한을 다 쓰면 폼 대신 안내", "오늘 AI 사용을 다 했어요" in sheet(page) and ai_reqs(page) == n_req, sheet(page)[:120])
    ok("상한에서 요청은 나가지 않음", ai_reqs(page) == n_req)
    js(page, "ACTIONS.close()")
    js(page, "localStorage.setItem('mj-ai-quota', JSON.stringify({ date: '%s', n: 20 }))" % add(TODAY, -1))
    js(page, "ACTIONS.aiForm('report')")
    page.wait_for_timeout(300)
    ok("날짜가 바뀌면 사용 횟수가 새로 시작", js(page, "!document.querySelector('#modal').innerText.includes('오늘 AI 사용을 다 했어요')"), sheet(page)[:80])
    js(page, "ACTIONS.close(); localStorage.setItem('mj-ai-quota', JSON.stringify({ date: '%s', n: 3 }))" % TODAY)

    # ---------- L. 아이 화면 차단 ----------
    js(page, "UI.role='parent'; UI.device='parent'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("부모 기기에는 AI 카드", "AI 자람교무실" in txt(page))
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    child_home = txt(page)
    ok("아이 화면에 AI 카드가 없음", "AI 자람교무실" not in child_home and "AI가" not in child_home, child_home[:120])
    ok("아이 화면에 AI 버튼 없음", js(page, "document.querySelectorAll('[data-a=aiForm]').length") == 0)
    js(page, "ACTIONS.aiForm('report')")
    page.wait_for_timeout(250)
    ok("아이는 ACTIONS.aiForm 차단", (not js(page, "document.querySelector('#modal').open")) and "부모님" in js(page, "document.getElementById('toast').textContent"))
    js(page, "ACTIONS.aiApply(); ACTIONS.aiDoc('report:x')")
    page.wait_for_timeout(250)
    ok("아이는 ACTIONS.aiApply 차단", not js(page, "document.querySelector('#modal').open"))
    ok("아이 기기에서는 aiSection() 이 비어 있음", js(page, "aiSection()") == "")
    ok("아이 성장기록에 AI 기록 없음", js(page, "(() => { UI.tab=3; render({keepScroll:false}); return !document.getElementById('main').innerText.includes('AI 기록'); })()"))
    snap(page, "ai-child-home-iphone")
    ok("아이 화면 넘침 0", overflow(page) == 0, overflow(page))
    # 아이 기기에서 PIN 으로 교무실에 들어와도 AI 는 열리지 않는다
    js(page, "parentUnlocked = true; UI.role='parent'; UI.device='child'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("아이 기기에서 교무실을 열어도 AI 카드는 없음", "AI 자람교무실" not in txt(page), txt(page)[:100])
    js(page, "ACTIONS.aiForm('report')")
    page.wait_for_timeout(250)
    ok("아이 기기 교무실에서도 ACTIONS 차단", not js(page, "document.querySelector('#modal').open"))

    # ---------- M. 예전 데이터·병합·백업 ----------
    js(page, "UI.role='parent'; UI.device='parent'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(300)
    old = js(page, """(() => { const o = JSON.parse(JSON.stringify(S)); delete o.aiDocs; o.stamp = Date.now() - 5000; return o; })()""")
    ok("예전 데이터(aiDocs 없음)도 그대로 읽힘",
       page.evaluate("(d) => { const n = normalize(d); return Array.isArray(n.aiDocs) && n.aiDocs.length === 0; }", old))
    merged = page.evaluate("""(today) => { const a = JSON.parse(JSON.stringify(S)); const b = JSON.parse(JSON.stringify(S));
        a.aiDocs = [{ id: 'docA', kind: 'report', title: 'A 리포트', date: today, u: 1 }];
        b.aiDocs = [{ id: 'docB', kind: 'worksheet', title: 'B 학습지', date: today, u: 2 }];
        const m = mergeState(a, b); return m.aiDocs.map(d => d.id).sort(); }""", TODAY)
    ok("기기 병합에서 AI 기록이 보존됨", merged == ["docA", "docB"], merged)
    ok("백업 JSON 에 AI 기록 포함", "aiDocs" in js(page, "JSON.stringify(S)"))

    # ---------- N. 1~4순위 회귀 ----------
    ok("PIN 잠금 상태 유지", js(page, "S.pin.on === true"))
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(300)
    t2 = js(page, "(() => { const c = S.tasks.find(t => t.course === '%s' && t.date === '%s'); return c ? c.id : ''; })()" % (course_id, TODAY))
    if t2:
        js(page, "ACTIONS.toggleDone('%s')" % t2)
        page.wait_for_timeout(200)
        js(page, "ACTIONS.toggleDone('%s')" % t2)
        page.wait_for_timeout(200)
    ok("원터치 완료/취소 회귀", js(page, "document.querySelectorAll('.study-row .tick').length") >= 1)
    ok("아이 오늘의 학습·시간표 회귀", "오늘의 학습" in txt(page))
    js(page, "UI.role='parent'; UI.device='parent'; UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("교육과정·교재 카드 회귀", "검정고시 수학" in txt(page))
    ok("교육과정 검색 회귀", js(page, "(() => { UI.courseQuery='검정'; render({keepScroll:true}); const t = document.getElementById('main').innerText; UI.courseQuery=''; render(); return t.includes('검정고시 수학') && !t.includes('초등 수학 4-1'); })()"))
    js(page, "UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(300)
    js(page, "ACTIONS.gView('marks')")
    page.wait_for_timeout(400)
    ok("성장기록 채점 기록 회귀", "채점 기록 1" in txt(page))

    # ---------- O. 화면 폭·오류 ----------
    js(page, "UI.role='parent'; UI.device='parent'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("아이폰 부모 홈 넘침 0", overflow(page) == 0, overflow(page))
    js(page, "ACTIONS.aiForm('plan')")
    page.wait_for_timeout(350)
    ok("아이폰 AI 폼 시트 넘침 0", sheet_overflow(page) <= 1, sheet_overflow(page))
    js(page, "ACTIONS.close(); ACTIONS.aiForm('report')")
    page.wait_for_timeout(250)
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1000)
    ok("아이폰 미리보기 시트 넘침 0", sheet_overflow(page) <= 1, sheet_overflow(page))
    js(page, "ACTIONS.close()")

    page.set_viewport_size({"width": 768, "height": 1024})
    js(page, "UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(500)
    ok("아이패드 부모 홈 넘침 0", overflow(page) == 0, overflow(page))
    snap(page, "ai-home-ipad")
    js(page, "ACTIONS.aiForm('plan')")
    page.wait_for_timeout(400)
    ok("아이패드 AI 폼 넘침 0", sheet_overflow(page) <= 1, sheet_overflow(page))
    snap(page, "ai-form-plan-ipad")
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(1100)
    ok("아이패드 미리보기 넘침 0", sheet_overflow(page) <= 1, sheet_overflow(page))
    snap(page, "ai-preview-plan-ipad")
    js(page, "ACTIONS.aiApply()")
    page.wait_for_timeout(800)
    snap(page, "ai-applied-plan-ipad")
    js(page, "ACTIONS.aiUndo()")
    page.wait_for_timeout(500)
    page.set_viewport_size({"width": 375, "height": 812})
    js(page, "render({keepScroll:false})")
    page.wait_for_timeout(300)

    # ---------- P. 서버 저장·정리 ----------
    page.wait_for_timeout(1600)
    srv = STORE.get(code, {}).get("data", {})
    ok("AI 기록이 서버 저장에도 함께 감", isinstance(srv.get("aiDocs"), list), type(srv.get("aiDocs")).__name__)
    if code in STORE:
        for k in ("kids", "courses", "goals", "exams", "tasks", "notes", "books", "events", "breaks", "requests", "aiDocs"):
            STORE[code]["data"][k] = []
    ok("점검용 가족 데이터 비움", STORE.get(code, {}).get("data", {}).get("aiDocs") == [], "cleared")
    res["family"] = code
    ctx.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
ok("콘솔 오류 0건", not res["console_errors"], res["console_errors"][:2])
ok("페이지 오류 0건", not res["page_errors"], res["page_errors"][:2])
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "ai-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
if res["page_errors"]:
    print("PAGE ERRORS:", res["page_errors"][:3])
print("console errors:", res["console_errors"][:5])
