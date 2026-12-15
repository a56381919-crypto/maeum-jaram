"""3순위 점검 — 목표 중심 교육과정.
로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.

  (1) 자녀별 연간·학기·시험 목표 등록·수정·삭제, 교육과정 `목표별` 보기(미연결 교재 포함)
  (2) 여러 교재·활동을 한 목표에 연결/해제(교재 폼·목표 상세 양쪽), 교재별 진행률·남은 분량
  (3) 검정고시·한능검·영어 시험·프로젝트 D-day(D-30·D-Day·D+N·달성 완료)와 자동 진행률
  (4) 목표 복제(완료 기록 없이 새 일정), 목표 템플릿(검정고시·한능검·학기 교과·영어·독서)
  (5) 아이 화면 목표 조회만(추가·수정·삭제·복제 차단)
  + 기존 기능 회귀(PIN, 책장, 원터치 완료, 배정 6종, 검색, 백업) · 예전 데이터 호환 · 기기 병합

사용: python3 tools/qa_goals.py
결과: screenshots/goals-report.json
"""
import json, os, copy, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
MS = int(dt.datetime.now().timestamp() * 1000)
PORT = 8141
BASE = "http://127.0.0.1:%d/" % PORT
CODE = "MJ-QA-GOALS"

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


def wd(s):
    return (dt.date.fromisoformat(s).weekday() + 1) % 7


STORE = {}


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
            return self._send([])
        if fn == "mj_photo_put":
            return self._send({"ok": True})
        return self._send({"ok": False, "error": "unknown"}, 404)


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


threading.Thread(target=Srv(("127.0.0.1", PORT), H).serve_forever, daemon=True).start()


def ui_js(code="", role="parent", device="", student="", local=False, **kw):
    d = {"code": code, "rev": 0, "role": role, "studentId": student, "localOnly": local, "device": device,
         "tab": 0, "page": "", "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "", "place": "",
         "phase": "진행 중", "goalView": "course", "bkChild": "", "bkStatus": "전체", "bkQuery": "", "courseQuery": "",
         "growQuery": "", "sync": "ok", "at": 0}
    d.update(kw)
    return d


def ctx_with(br, code="", data=None, role="parent", device="", student="", local=False, w=375, h=812, **kw):
    ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ls = {"mj-v3-local": json.dumps(ui_js(code, role, device, student, local, **kw), ensure_ascii=False)}
    if data is not None:
        ls["mj-v3-data"] = json.dumps(data, ensure_ascii=False)
    ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    return ctx, page


def snap(page, name):
    page.evaluate("document.getElementById('toast').hidden = true")
    page.wait_for_timeout(100)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def js(page, s):
    return page.evaluate(s)


def txt(page):
    return page.evaluate("document.getElementById('main').innerText")


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def pick_all_days(page, form='course'):
    for v in range(7):
        sel = 'form[data-form="%s"] input[name="days"][value="%d"]' % (form, v)
        if not page.is_checked(sel):
            page.check(sel)


def new_course(page, **kw):
    js(page, "ACTIONS.courseForm('')")
    page.wait_for_timeout(330)
    f = 'form[data-form="course"]'
    page.select_option(f + ' select[name=assign]', kw.get("assign", "goal"))
    page.wait_for_timeout(130)
    page.fill(f + ' input[name=subject]', kw.get("subject", "국어"))
    page.fill(f + ' input[name=title]', kw["title"])
    page.fill(f + ' input[name=start]', kw.get("start", TODAY))
    if kw.get("end"):
        page.fill(f + ' input[name=end]', kw["end"])
    if kw.get("total") is not None:
        page.fill(f + ' input[name=total]', str(kw["total"]))
    if kw.get("daily") is not None:
        page.fill(f + ' input[name=daily]', str(kw["daily"]))
    if kw.get("goal"):
        page.select_option(f + ' select[name=goalId]', kw["goal"])
    pick_all_days(page)
    page.wait_for_timeout(150)
    page.click(f + ' [type=submit]')
    page.wait_for_timeout(700)


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx, page = ctx_with(br)
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(350)

    # ---------- 0) 새 가족 만들기 (회귀) ----------
    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(250)
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(1200)
    code = js(page, "UI.code")
    ok("가족 코드 발급(회귀)", bool(code) and code.startswith("MJ-"), code)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(250)
    kids = js(page, "S.kids.map(k => k.id)")
    hamin, jiwoo = kids[0], kids[1]
    ok("새 가족 데이터에는 목표 배열이 비어 있음", js(page, "Array.isArray(S.goals) && S.goals.length === 0"), js(page, "S.goals"))

    # ---------- (1) 목표 등록 폼 ----------
    js(page, "ACTIONS.goalForm('')")
    page.wait_for_timeout(380)
    form = page.evaluate("""() => { const f = document.querySelector('form[data-form=goal]'); if (!f) return null;
        return { kinds: [...f.querySelectorAll('select[name=kind] option')].map(o => o.value),
                 child: !!f.elements.child, title: !!f.elements.title, start: !!f.elements.start,
                 end: !!f.elements.end, memo: !!f.elements.memo,
                 calc: (document.querySelector('#goalCalc') || {}).textContent || '' }; }""")
    ok("목표 폼에 아이·구분·제목·시작일·목표일·메모", bool(form) and all(form[k] for k in ("child", "title", "start", "end", "memo")), form)
    ok("목표 구분 7가지", bool(form) and form["kinds"] == ["연간 목표", "학기 목표", "검정고시", "한능검", "영어 시험", "프로젝트", "기타"], form and form["kinds"])
    ok("목표일을 고르면 D-day 미리보기", bool(form) and "D-" in form["calc"], form and form["calc"])
    snap(page, "goals-form-iphone")
    page.select_option('form[data-form=goal] select[name=child]', hamin)
    page.select_option('form[data-form=goal] select[name=kind]', "학기 목표")
    page.fill('form[data-form=goal] input[name=title]', "2027 중학교 준비")
    page.fill('form[data-form=goal] input[name=start]', TODAY)
    page.fill('form[data-form=goal] input[name=end]', add(TODAY, 90))
    page.fill('form[data-form=goal] textarea[name=memo]', "빛가람동 중학교 배정 대비")
    page.click('form[data-form=goal] [type=submit]')
    page.wait_for_timeout(800)
    g = page.evaluate("""() => { const g = S.goals[0] || null; if (!g) return null;
        return { id: g.id, child: g.child, kind: g.kind, title: g.title, start: g.start, end: g.end, memo: g.memo,
                 sheet: document.querySelector('#modal').open ? document.querySelector('#modal').innerText : '' }; }""")
    ok("목표가 저장됨(아이·구분·날짜·메모)", bool(g) and g["child"] == hamin and g["kind"] == "학기 목표" and g["start"] == TODAY and g["end"] == add(TODAY, 90) and g["memo"], g and {k: g[k] for k in ("child", "kind", "start", "end", "memo")})
    ok("등록 뒤 목표 상세가 바로 열림", bool(g) and "목표 달성 진행률" in g["sheet"] and "연결된 교재·활동 0" in g["sheet"], g and g["sheet"][:140])
    gid = g["id"]
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (2) 여러 교재를 한 목표에 연결 ----------
    js(page, "ACTIONS.goalNewCourse('%s')" % gid)
    page.wait_for_timeout(400)
    pre = page.evaluate("""() => { const f = document.querySelector('form[data-form=course]');
        return { goal: f.elements.goalId ? f.elements.goalId.value : '', opts: [...f.querySelectorAll('select[name=goalId] option')].map(o => o.value) }; }""")
    ok("목표 상세의 '새 교재 만들기'가 목표를 미리 골라 둠", pre["goal"] == gid, pre)
    page.fill('form[data-form=course] input[name=subject]', "국어")
    page.fill('form[data-form=course] input[name=title]', "중학교 국어 문제집")
    page.fill('form[data-form=course] input[name=start]', TODAY)
    page.fill('form[data-form=course] input[name=end]', add(TODAY, 90))
    page.fill('form[data-form=course] input[name=total]', "100")
    pick_all_days(page)
    page.wait_for_timeout(150)
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(750)
    c1 = page.evaluate("""() => { const c = S.courses.find(c => c.title === '중학교 국어 문제집'); if (!c) return null;
        const ts = S.tasks.filter(t => t.course === c.id);
        return { id: c.id, goalId: c.goalId, n: ts.length, sum: ts.reduce((a, t) => a + t.qty, 0), total: c.total }; }""")
    ok("교재 폼에서 고른 목표가 저장됨", bool(c1) and c1["goalId"] == gid and c1["total"] == 100 and c1["sum"] == 100, c1)

    new_course(page, title="수학 익힘", subject="수학", assign="goal", start=TODAY, end=add(TODAY, 90), total=20, goal=gid)
    c2 = page.evaluate("""() => { const c = S.courses.find(c => c.title === '수학 익힘'); if (!c) return null;
        return { id: c.id, goalId: c.goalId, sum: S.tasks.filter(t => t.course === c.id).reduce((a, t) => a + t.qty, 0) }; }""")
    ok("교재 등록 폼에서도 목표를 골라 연결", bool(c2) and c2["goalId"] == gid and c2["sum"] == 20, c2)
    st0 = page.evaluate("""(gid) => { const g = goalOf(gid); const s = goalStats(g); return { ...s, d: goalDday(g).text }; }""", gid)
    ok("한 목표에 교재 2개가 묶임", st0["courses"] == 2 and st0["total"] == 120 and st0["pct"] == 0, st0)

    # 목표별 보기
    js(page, "UI.role='parent'; UI.filter=''; UI.tab=1; UI.goalView='goal'; UI.courseQuery=''; saveLocalOnly(); render({keepScroll:false})")
    page.wait_for_timeout(450)
    gv = page.evaluate("""() => { const el = document.querySelector('.goal-card');
        return { cards: document.querySelectorAll('.goal-card').length,
                 text: el ? el.innerText : '',
                 groups: document.querySelectorAll('.goal-group').length,
                 rows: [...document.querySelectorAll('.goal-courses article.row h3')].map(e => e.textContent) }; }""")
    ok("교육과정 `목표별` 보기에 목표 카드", gv["cards"] >= 1 and "2027 중학교 준비" in gv["text"], gv["text"][:120])
    ok("목표 카드에 D-day·진행률·교재 수", "D-90" in gv["text"] and "0%" in gv["text"] and "교재 2개" in gv["text"], gv["text"])
    ok("목표 아래에 연결된 교재 2개가 묶여 보임", gv["groups"] == 1 and sorted(gv["rows"]) == sorted(["중학교 국어 문제집", "수학 익힘"]), gv["rows"])
    chipText = page.evaluate("document.querySelector('.goal-courses').innerText")
    ok("교재 줄에 목표 이름 배지", "🎯 2027 중학교 준비" in chipText and "undefined" not in chipText, chipText[:160])
    snap(page, "goals-goalview-iphone")

    # 목표 상세의 교재별 진행률·남은 분량
    js(page, "ACTIONS.goalDetail('%s')" % gid)
    page.wait_for_timeout(400)
    ds = page.evaluate("""() => ({ text: document.querySelector('#modal').innerText,
        rows: [...document.querySelectorAll('#modal .row')].map(r => r.innerText) })""")
    ok("목표 상세에 교재별 진행률·남은 분량", "남은 100쪽" in ds["text"] and "남은 20쪽" in ds["text"] and ds["text"].count("쪽") >= 4, ds["text"][:260])
    ok("목표 상세에 연결 해제·복제·삭제 버튼", all(k in ds["text"] for k in ["연결 해제", "이 목표 복제", "목표 삭제", "기존 교재 연결"]), ds["text"][-220:])
    snap(page, "goals-detail-iphone")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (3) 학습 완료에 따른 자동 진행률·D-day ----------
    js(page, """() => { const c = S.courses.find(c => c.title === '수학 익힘');
        S.tasks.filter(t => t.course === c.id).forEach(t => completeTask(t)); save(); }""")
    page.wait_for_timeout(400)
    st1 = page.evaluate("(gid) => { const s = goalStats(goalOf(gid)); return s; }", gid)
    ok("수학 교재를 다 하면 진행률이 17%로 오름", st1["done"] == 20 and st1["total"] == 120 and st1["pct"] == 17, st1)
    js(page, """() => { const c = S.courses.find(c => c.title === '중학교 국어 문제집');
        S.tasks.filter(t => t.course === c.id).forEach(t => completeTask(t)); save(); }""")
    page.wait_for_timeout(450)
    stat = page.evaluate("""(gid) => { const g = goalOf(gid); return { pct: goalStats(g).pct, d: goalDday(g).text }; }""", gid)
    ok("모든 교재를 마치면 진행률 100% · 달성 완료 배지", stat["pct"] == 100 and stat["d"] == "달성 완료", stat)
    js(page, "UI.tab=1; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(350)
    ok("목표 카드에 '달성 완료' 배지", "달성 완료" in page.evaluate("document.querySelector('.goal-card').innerText"), page.evaluate("document.querySelector('.goal-card').innerText")[:120])
    js(page, """() => { const c = S.courses.find(c => c.title === '중학교 국어 문제집');
        const t = S.tasks.filter(t => t.course === c.id)[0]; undotask(t); save(); }""")
    page.wait_for_timeout(400)
    undo = page.evaluate("""(gid) => { const g = goalOf(gid); return { pct: goalStats(g).pct, d: goalDday(g).text,
        badge: document.querySelector('.goal-card .goal-dday').textContent }; }""", gid)
    ok("완료를 하나 취소하면 진행률이 다시 내려감", undo["pct"] < 100 and undo["d"] != "달성 완료" and undo["badge"] != "달성 완료", undo)

    # D-30 / D-Day / D+N
    js(page, """() => {
      const push = (id, title, end, kind) => S.goals.push({ id, u: Date.now(), child: '', kind: kind || '기타', title,
        start: addD(TODAY(), -10), end, memo: '' });
      push('gDday', '오늘 시험', TODAY(), '영어 시험');
      push('gPast', '지난 시험', addD(TODAY(), -5), '한능검');
      push('gSoon', '곧 시험', addD(TODAY(), 20), '검정고시');
      push('gLater', '먼 시험', addD(TODAY(), 200), '프로젝트');
      save(); }""")
    page.wait_for_timeout(450)
    days = page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('.goal-card')].map(el => {
        const title = el.querySelector('.goal-title').textContent;
        return [title, el.querySelector('.goal-dday').textContent]; }))""")
    ok("D-Day 배지", days.get("오늘 시험") == "D-Day", days)
    ok("D+N 배지(지난 목표)", days.get("지난 시험") == "D+5", days)
    ok("D-30 안쪽은 강조 배지", days.get("곧 시험") == "D-20", days)
    ok("D-30 밖은 기본 배지", days.get("먼 시험") == "D-200", days)
    ok("시험 종류는 '시험일'로 표시", "시험일" in page.evaluate("""() => { const el = [...document.querySelectorAll('.goal-card')].find(e => e.innerText.includes('오늘 시험')); return el ? el.innerText : ''; }"""))

    # 미연결 교재도 기존처럼 보인다
    new_course(page, title="체험 활동", subject="체험", assign="free", start=TODAY)
    page.wait_for_timeout(300)
    js(page, "UI.tab=1; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    loose = page.evaluate("""() => { const t = document.getElementById('main').innerText;
        return { text: t, row: !!document.querySelector('.goal-courses') }; }""")
    ok("목표에 연결되지 않은 교재도 따로 보임", "목표에 연결되지 않은 교재 1" in loose["text"] and "체험 활동" in loose["text"], loose["text"][-200:])

    # ---------- (2-2) 목표 상세에서 연결/해제 ----------
    js(page, "ACTIONS.goalLink('%s')" % gid)
    page.wait_for_timeout(400)
    lk = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalLink]'); if (!f) return null;
        return { boxes: f.querySelectorAll('input[name=courses]').length,
                 checked: f.querySelectorAll('input[name=courses]:checked').length,
                 text: document.querySelector('#modal').innerText }; }""")
    ok("목표 상세의 교재 연결 시트", bool(lk) and lk["boxes"] == 3 and lk["checked"] == 2, lk)
    snap(page, "goals-link-iphone")
    loose_id = js(page, "S.courses.find(c => c.title === '체험 활동').id")
    page.check('form[data-form=goalLink] input[name=courses][value="%s"]' % loose_id)
    page.click('form[data-form=goalLink] [type=submit]')
    page.wait_for_timeout(700)
    lk2 = page.evaluate("""(args) => { const c = S.courses.find(c => c.id === args[0]); const g = goalOf(args[1]);
        return { goalId: c.goalId, courses: goalCourses(g).length, sheet: document.querySelector('#modal').innerText }; }""", [loose_id, gid])
    ok("교재를 목표에 연결하면 상세에 바로 반영", lk2["goalId"] == gid and lk2["courses"] == 3, lk2)
    js(page, "ACTIONS.goalUnlink('%s|%s')" % (loose_id, gid))
    page.wait_for_timeout(600)
    ul = page.evaluate("""(args) => ({ goalId: S.courses.find(c => c.id === args[0]).goalId,
        exists: !!S.courses.find(c => c.id === args[0]), sheet: document.querySelector('#modal').innerText } )""", [loose_id, gid])
    ok("연결을 풀어도 교재는 그대로 남음", ul["goalId"] == "" and ul["exists"], ul)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (4) 목표 복제 ----------
    before = page.evaluate("""(gid) => { const g = goalOf(gid);
        return { goals: S.goals.length, courses: goalCourses(g).length,
                 done: goalCourses(g).map(c => doneQty(c)), ids: goalCourses(g).map(c => c.id) }; }""", gid)
    js(page, "ACTIONS.goalCopy('%s')" % gid)
    page.wait_for_timeout(420)
    cp = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalCopy]'); if (!f) return null;
        return { title: f.elements.title.value, child: f.elements.child.value, start: f.elements.start.value,
                 end: f.elements.end.value, text: document.querySelector('#modal').innerText }; }""")
    ok("복제 시트에 새 제목·대상·시작일·목표일", bool(cp) and cp["title"].endswith("(복제)") and cp["child"] == hamin and cp["start"] == TODAY and cp["end"] == add(TODAY, 90), cp)
    ok("복제 시트가 완료 기록은 복사하지 않는다고 안내", "완료 기록은 복사하지 않" in cp["text"], cp["text"][:200])
    snap(page, "goals-copy-iphone")
    page.click('form[data-form=goalCopy] [type=submit]')
    page.wait_for_timeout(900)
    dup = page.evaluate("""(old) => { const gs = S.goals.filter(g => g.id !== old && g.title.endsWith('(복제)'));
        if (!gs.length) return null; const g = gs[gs.length - 1];
        const cs = goalCourses(g);
        return g && { id: g.id, title: g.title, child: g.child, start: g.start, end: g.end, courses: cs.length,
                 done: cs.map(c => doneQty(c)), actual: cs.map(c => sum(S.tasks.filter(t => t.course === c.id), t => Number(t.actual) || 0)),
                 status: cs.map(c => c.status), firstDate: cs.length ? Math.min(...S.tasks.filter(t => t.course === cs[0].id).map(t => t.date)) : '',
                 goals: S.goals.length, sheet: document.querySelector('#modal').innerText }; }""", gid)
    ok("목표를 복제하면 새 목표와 교재 구성이 생김", bool(dup) and dup["courses"] == before["courses"] and dup["goals"] == before["goals"] + 1, dup and {k: dup[k] for k in ("courses", "goals")})
    ok("복제본은 완료 기록 없이 새 일정으로 시작", bool(dup) and all(x == 0 for x in dup["done"]) and all(x == 0 for x in dup["actual"]) and dup["start"] == TODAY, dup and {k: dup[k] for k in ("done", "actual", "start")})
    ok("복제 뒤 새 목표 상세가 열림", bool(dup) and "목표 달성 진행률" in dup["sheet"], dup and dup["sheet"][:120])
    orig = page.evaluate("""(gid) => { const g = goalOf(gid); return { courses: goalCourses(g).length,
        done: goalCourses(g).map(c => doneQty(c)) }; }""", gid)
    ok("원래 목표의 학습 기록은 그대로", orig["courses"] == before["courses"] and orig["done"] == before["done"], orig)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (1-2) 목표 수정·삭제 ----------
    js(page, "ACTIONS.goalForm('%s')" % dup["id"])
    page.wait_for_timeout(400)
    ed0 = page.evaluate("""() => { const f = document.querySelector('form[data-form=goal]');
        return { title: f.elements.title.value, kind: f.elements.kind.value, start: f.elements.start.value, end: f.elements.end.value }; }""")
    ok("목표 고치기 폼이 기존 값으로 열림", ed0["title"].endswith("(복제)") and ed0["start"] == TODAY, ed0)
    page.fill('form[data-form=goal] input[name=title]', "복제한 목표 (고침)")
    page.select_option('form[data-form=goal] select[name=kind]', "프로젝트")
    page.fill('form[data-form=goal] input[name=end]', add(TODAY, 120))
    page.click('form[data-form=goal] [type=submit]')
    page.wait_for_timeout(750)
    ed1 = page.evaluate("(id) => { const g = goalOf(id); return { title: g.title, kind: g.kind, end: g.end }; }", dup["id"])
    ok("목표를 고치면 제목·구분·날짜가 바뀜", ed1["title"] == "복제한 목표 (고침)" and ed1["kind"] == "프로젝트" and ed1["end"] == add(TODAY, 120), ed1)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "ACTIONS.goalDelete('%s')" % dup["id"])
    page.wait_for_timeout(400)
    ok("목표 삭제 확인 창(교재는 남는다고 안내)", "목표를 지울까요" in sheet(page) and "교재" in sheet(page), sheet(page)[:160])
    page.click('[data-a="confirmOk"]')
    page.wait_for_timeout(800)
    dele = page.evaluate("""(id) => { const g = S.goals.find(g => g.id === id);
        const cs = S.courses.filter(c => c.title === '중학교 국어 문제집' || c.title === '수학 익힘');
        return { gone: !g, courses: cs.length, goalIds: cs.map(c => c.goalId), tasks: S.tasks.length }; }""", dup["id"])
    ok("목표를 지우면 목록에서 사라지고 교재 연결만 풀림", dele["gone"] and dele["courses"] >= 2, dele)
    ok("삭제해도 교재·학습 기록은 남음", dele["tasks"] > 0 and dele["courses"] >= 2, {k: dele[k] for k in ("courses", "tasks")})

    js(page, "ACTIONS.goalForm('gLater')")
    page.wait_for_timeout(380)
    ok("지난 목표도 고치기로 열림", page.evaluate("document.querySelector('form[data-form=goal] input[name=title]').value") == "먼 시험")
    page.fill('form[data-form=goal] input[name=title]', "먼 시험 (고침)")
    page.click('form[data-form=goal] [type=submit]')
    page.wait_for_timeout(700)
    ok("고친 목표 제목이 저장됨", js(page, "(goalOf('gLater')||{}).title") == "먼 시험 (고침)", js(page, "(goalOf('gLater')||{}).title"))
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (4-2) 목표 템플릿 ----------
    js(page, "ACTIONS.goalTemplate()")
    page.wait_for_timeout(450)
    tpl = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]'); if (!f) return null;
        return { opts: [...f.querySelectorAll('select[name=tplKey] option')].map(o => o.textContent),
                 rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length, title: f.elements.title.value,
                 kind: f.elements.kind.value, level: !f.elements.level.closest('label').style.display }; }""")
    ok("목표 템플릿 8가지(맞춤 3 + 기존 5)", bool(tpl) and tpl["opts"] == ["초5 연간 홈스쿨 로드맵", "영어원서 브릿지 (매직트리 하우스)", "예비중1 입학 준비 (2월 말까지)",
                                                                     "초졸·중졸 검정고시", "한국사능력검정시험(한능검)", "학기별 기본 교과", "영어 시험 대비", "독서 프로젝트"], tpl and tpl["opts"])
    page.select_option('form[data-form=goalTemplate] select[name=tplKey]', "ged")
    page.wait_for_timeout(280)
    tpl = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]'); if (!f) return null;
        return { rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length, title: f.elements.title.value,
                 kind: f.elements.kind.value, level: !f.elements.level.closest('label').style.display }; }""")
    ok("검정고시 템플릿은 기본 교재 6개를 채움", bool(tpl) and tpl["rows"] == 6 and tpl["kind"] == "검정고시", tpl)
    snap(page, "goals-template-iphone")
    page.select_option('form[data-form=goalTemplate] select[name=tplKey]', "hankuk")
    page.wait_for_timeout(300)
    tpl2 = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length, title: f.elements.title.value,
                 kind: f.elements.kind.value, level: f.elements.level.closest('label').style.display }; }""")
    ok("템플릿을 바꾸면 교재 묶음이 바뀜(한능검 3개)", tpl2["rows"] == 3 and "한국사" in tpl2["title"] and tpl2["kind"] == "한능검" and tpl2["level"] == "none", tpl2)
    page.select_option('form[data-form=goalTemplate] select[name=tplKey]', "ged")
    page.wait_for_timeout(250)
    page.select_option('form[data-form=goalTemplate] select[name=level]', "초졸")
    page.wait_for_timeout(200)
    page.select_option('form[data-form=goalTemplate] select[name=child]', jiwoo)
    page.wait_for_timeout(150)
    page.fill('form[data-form=goalTemplate] input[name=end]', add(TODAY, 150))
    page.wait_for_timeout(200)
    snap(page, "goals-template-ged-iphone")
    page.click('form[data-form=goalTemplate] [type=submit]')
    page.wait_for_timeout(1200)
    tp = page.evaluate("""() => { const g = S.goals.find(g => g.title === '초졸 검정고시 대비'); if (!g) return null;
        const cs = goalCourses(g);
        return { id: g.id, title: g.title, child: g.child, start: g.start, end: g.end, courses: cs.length,
                 sums: cs.map(c => sum(S.tasks.filter(t => t.course === c.id), t => t.qty)),
                 totals: cs.map(c => c.total), titles: cs.map(c => c.title),
                 sheet: document.querySelector('#modal').innerText }; }""")
    ok("템플릿으로 목표와 교재 6개가 생김", bool(tp) and tp["courses"] == 6 and tp["child"] == jiwoo and tp["title"] == "초졸 검정고시 대비", tp and {k: tp[k] for k in ("title", "child", "courses")})
    ok("템플릿 교재가 목표일까지 분량을 다 나눔", bool(tp) and tp["sums"] == tp["totals"], tp and {"sums": tp["sums"], "totals": tp["totals"]})
    ok("템플릿 뒤 목표 상세에서 바로 고칠 수 있음", bool(tp) and "목표 고치기" in tp["sheet"] and "연결된 교재·활동 6" in tp["sheet"], tp and tp["sheet"][:150])
    tcid = js(page, "goalCourses(goalOf('%s'))[0].id" % tp["id"])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "ACTIONS.courseForm('%s')" % tcid)
    page.wait_for_timeout(380)
    page.fill('form[data-form=course] input[name=title]', "초졸 국어 문제집 (수정)")
    page.fill('form[data-form=course] input[name=total]', "300")
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(750)
    edited = page.evaluate("(id) => { const c = courseOf(id); return { title: c.title, total: c.total, goalId: c.goalId }; }", tcid)
    ok("템플릿으로 만든 교재를 바로 수정·적용", edited["title"] == "초졸 국어 문제집 (수정)" and edited["total"] == 300 and edited["goalId"] == tp["id"], edited)

    # ---------- (5) 아이 화면: 목표 조회만 ----------
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; UI.page=''; saveLocalOnly(); render({keepScroll:false})" % hamin)
    page.wait_for_timeout(500)
    sv = page.evaluate("""() => { const sec = [...document.querySelectorAll('section.section')].find(s => s.innerText.includes('나의 목표'));
        return { text: document.getElementById('main').innerText,
                 section: sec ? sec.innerText : '',
                 cards: document.querySelectorAll('.goal-card').length,
                 manage: document.querySelectorAll('#main [data-a=goalForm],#main [data-a=goalTemplate],#main [data-a=goalDelete],#main [data-a=goalCopy],#main [data-a=goalLink]').length }; }""")
    ok("아이 홈에 나의 목표(D-day·진행률)", bool(sv["section"]) and "나의 목표" in sv["section"] and "D-" in sv["section"] and "%" in sv["section"], sv["section"][:200])
    ok("아이 화면에는 목표 관리 버튼이 없음", sv["manage"] == 0, sv["manage"])
    snap(page, "goals-student-home-iphone")
    js(page, "ACTIONS.goalDetail('%s')" % gid)
    page.wait_for_timeout(400)
    sd = sheet(page)
    ok("아이도 목표 상세를 볼 수 있음", "2027 중학교 준비" in sd and "목표 달성 진행률" in sd, sd[:140])
    ok("아이 목표 상세는 읽기만(관리 버튼·안내)", "부모님(자람교무실)만" in sd and "목표 삭제" not in sd and "이 목표 복제" not in sd, sd[-220:])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    blocked = page.evaluate("""() => { const out = {};
        const call = (name) => { ACTIONS.close(); ACTIONS[name](''); return { open: document.querySelector('#modal').open,
            toast: document.getElementById('toast').textContent }; };
        out.form = call('goalForm'); out.tpl = call('goalTemplate'); out.copy = call('goalCopy');
        ACTIONS.close(); ACTIONS.goalDelete('gDday'); out.del = { open: document.querySelector('#modal').open,
            toast: document.getElementById('toast').textContent, goals: S.goals.length };
        return out; }""")
    ok("아이가 목표 추가·템플릿·복제를 눌러도 열리지 않음", (not blocked["form"]["open"]) and (not blocked["tpl"]["open"]) and (not blocked["copy"]["open"]), blocked)
    ok("아이 화면에서 목표 관리 시도는 안내만", "부모님" in blocked["form"]["toast"], blocked["form"]["toast"])
    ok("아이가 목표 삭제를 눌러도 지워지지 않음", (not blocked["del"]["open"]) and blocked["del"]["goals"] == js(page, "S.goals.length"), blocked["del"])
    js(page, "UI.tab=1; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    sgv = page.evaluate("""() => ({ cards: document.querySelectorAll('.goal-card').length,
        add: document.querySelectorAll('#main [data-a=goalForm],#main [data-a=goalTemplate]').length,
        text: document.getElementById('main').innerText })""")
    ok("아이 '나의 공부' 목표별 보기", sgv["cards"] >= 1 and sgv["add"] == 0 and "목표에 연결되지 않은 교재" in sgv["text"], {k: sgv[k] for k in ("cards", "add")})
    snap(page, "goals-student-goalview-iphone")

    # ---------- 회귀: 원터치 완료 ----------
    js(page, "UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    row = page.evaluate("""() => { const r = document.querySelector('.study-row'); return r ? { n: document.querySelectorAll('.study-row').length,
        id: r.querySelector('.tick').dataset.id, count: document.querySelector('.study-count').textContent } : null; }""")
    ok("오늘의 학습에 원터치 체크(회귀)", bool(row) and row["n"] > 0, row)
    if row:
        page.click('.study-row .tick')
        page.wait_for_timeout(450)
        d1 = page.evaluate("(id) => ({ status: S.tasks.find(t => t.id === id).status, count: document.querySelector('.study-count').textContent })", row["id"])
        ok("체크 한 번으로 완료(회귀)", d1["status"] == "done" and d1["count"] != row["count"], d1)
        page.click('.study-row .tick.on')
        page.wait_for_timeout(400)
        ok("다시 누르면 완료 취소(회귀)", js(page, "S.tasks.find(t => t.id === '%s').status" % row["id"]) == "todo")

    # ---------- 회귀: PIN ----------
    js(page, "ACTIONS.close(); ACTIONS.beParent()")
    page.wait_for_timeout(400)
    ok("아이 기기에서 교무실은 PIN을 물음(회귀)", "PIN" in sheet(page) and js(page, "document.querySelectorAll('[data-pin]').length") >= 10, sheet(page)[:100])
    for d in ["1", "1", "1", "1"]:
        page.click('[data-pin="%s"]' % d)
    page.wait_for_timeout(600)
    ok("틀린 PIN은 막힘(회귀)", "PIN이 맞지 않아요" in sheet(page), sheet(page)[:120])
    for d in ["2", "5", "8", "0"]:
        page.click('[data-pin="%s"]' % d)
    page.wait_for_timeout(800)
    ok("맞는 PIN으로 교무실 입장(회귀)", js(page, "UI.role") == "parent" and js(page, "parentUnlocked === true"), js(page, "UI.role"))

    # ---------- 회귀: 배정 6종·검색·책장·백업·설정 ----------
    js(page, "ACTIONS.courseForm('')")
    page.wait_for_timeout(350)
    opts = js(page, "[...document.querySelectorAll('form[data-form=course] select[name=assign] option')].map(o => o.value)")
    ok("배정 방식 6가지 유지(회귀)", opts == ["goal", "daily", "weekly", "unit", "repeat", "free"], opts)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "UI.tab=1; UI.goalView='course'; UI.courseQuery=''; render({keepScroll:false})")
    page.wait_for_timeout(350)
    n_all = js(page, "document.querySelectorAll('#main article.row').length")
    page.fill('input[data-u="courseQuery"]', "수학")
    page.wait_for_timeout(600)
    n_hit = js(page, "document.querySelectorAll('#main article.row').length")
    ok("교육과정 검색 유지(회귀)", n_all > n_hit and n_hit >= 1 and "수학" in txt(page), {"all": n_all, "hit": n_hit})
    page.fill('input[data-u="courseQuery"]', "")
    page.wait_for_timeout(450)
    js(page, "UI.page='books'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("자람책장 화면 유지(회귀)", "자람책장" in txt(page), txt(page)[:100])
    js(page, "ACTIONS.closeBooks()")
    page.wait_for_timeout(250)
    ok("백업 데이터에 목표 포함", js(page, "JSON.stringify(S).includes('goals') && normalize(JSON.parse(JSON.stringify(S))).goals.length === S.goals.length"))
    js(page, "ACTIONS.settings()")
    page.wait_for_timeout(350)
    ok("설정 화면(회귀)", "가족 코드" in sheet(page) and "PIN" in sheet(page), sheet(page)[:100])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- 예전 데이터 호환 · 기기 병합 ----------
    compat = page.evaluate("""(args) => {
      const [today, ms] = args;
      const legacy = normalize({ v: 3, school: 'x', kids: [{ id: 'k1', u: 1, name: '하민' }],
        courses: [{ id: 'c1', u: 1, title: '옛 교재', child: 'k1', type: '페이지형' }], tasks: [], events: [], notes: [],
        requests: [], breaks: [], books: [], pin: { on: false, hash: '' }, tombstones: {}, stamp: 1 });
      const a = normalize({ v: 3, kids: [{ id: 'k1', u: 1, name: '하민' }],
        goals: [{ id: 'g1', u: 1, title: '가족 목표', child: '', kind: '연간 목표', start: today, end: '2027-03-01' }],
        courses: [{ id: 'c1', u: 1, title: '국어', child: 'k1', goalId: 'g1' }], stamp: 1000 });
      const b = normalize({ v: 3, kids: [{ id: 'k1', u: 1, name: '하민' }],
        courses: [{ id: 'c1', u: 2000, title: '국어 고침', child: 'k1', goalId: 'g1' }, { id: 'c2', u: 2000, title: '수학', child: 'k1' }], stamp: 2000 });
      const m = mergeState(a, b);
      return { legacyGoals: legacy.goals.length, legacyGoalId: legacy.courses[0].goalId,
               goals: m.goals.length, gid: m.courses.find(c => c.id === 'c1').goalId,
               c2: m.courses.find(c => c.id === 'c2').goalId, title: m.courses.find(c => c.id === 'c1').title,
               mergedGoals: m.goals.length === 1 && m.goals[0].id === 'g1' };
    }""", [TODAY, MS])
    ok("목표가 없던 예전 데이터도 goals: []로 호환", compat["legacyGoals"] == 0 and compat["legacyGoalId"] == "", compat)
    ok("기기 병합에서 목표와 교재의 goalId가 유지됨", compat["mergedGoals"] and compat["gid"] == "g1" and compat["c2"] == "" and compat["title"] == "국어 고침", compat)

    # ---------- 아이폰 넘침·콘솔 ----------
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; UI.filter=''; UI.goalView='course'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    m1 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이폰 홈 가로 넘침 0", m1 == 0, m1)
    snap(page, "goals-parent-home-iphone")
    js(page, "UI.tab=1; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    m2 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이폰 목표별 보기 넘침 0", m2 == 0, m2)
    for name, call in [("상세", "ACTIONS.goalDetail('%s')" % gid), ("폼", "ACTIONS.goalForm('')"), ("템플릿", "ACTIONS.goalTemplate()"), ("복제", "ACTIONS.goalCopy('%s')" % gid)]:
        js(page, call)
        page.wait_for_timeout(380)
        mo = js(page, "document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
        ok("아이폰 목표 %s 시트 넘침 0" % name, mo <= 1, mo)
        js(page, "ACTIONS.close()")
        page.wait_for_timeout(180)

    # ---------- 아이패드 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    js(page, "UI.tab=1; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(500)
    i1 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이패드 목표별 보기 넘침 0", i1 == 0, i1)
    snap(page, "goals-goalview-ipad")
    js(page, "ACTIONS.goalDetail('%s')" % tp["id"])
    page.wait_for_timeout(450)
    i2 = js(page, "document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
    ok("아이패드 목표 상세 넘침 0", i2 <= 1, i2)
    snap(page, "goals-detail-ipad")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "ACTIONS.goalTemplate()")
    page.wait_for_timeout(450)
    i3 = js(page, "document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
    ok("아이패드 템플릿 시트 넘침 0", i3 <= 1, i3)
    snap(page, "goals-template-ipad")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    i4 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이패드 아이 홈(목표 카드) 넘침 0", i4 == 0, i4)
    snap(page, "goals-student-home-ipad")
    page.set_viewport_size({"width": 375, "height": 812})
    js(page, "render({keepScroll:false})")
    page.wait_for_timeout(350)
    ok("아이폰 아이 홈 넘침 0", js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)

    # ---------- 서버 저장·정리(가짜 서버 메모리) ----------
    page.wait_for_timeout(1400)
    srv = STORE.get(code, {}).get("data", {})
    ok("목표가 서버 저장에도 함께 감", isinstance(srv.get("goals"), list) and len(srv.get("goals", [])) >= 2, len(srv.get("goals", [])))
    ok("서버 교재에 goalId가 함께 저장됨", any("goalId" in c for c in srv.get("courses", [])), [c.get("goalId") for c in srv.get("courses", [])][:5])
    if code in STORE:
        for k in ("kids", "courses", "goals", "tasks", "notes", "books", "events", "breaks", "requests"):
            STORE[code]["data"][k] = []
    ok("점검용 가족 데이터 비움", STORE.get(code, {}).get("data", {}).get("courses") == [], "cleared")
    res["family"] = code
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "goals-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
if res["page_errors"]:
    print("PAGE ERRORS:", res["page_errors"][:3])
print("console errors:", res["console_errors"][:5])
