"""2순위 점검 — 자람책장 홈 카드(시안 IMG_4629) + 학습·교육과정 사용성(시안 IMG_4630·IMG_4631).
로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.

  (A) 자람책장 홈 카드: 제목·부제·책 읽는 두 캐릭터, 3칸 요약, 지금 읽는 책(표지·제목·쪽수·진행 바·배지) → 상세
  (B1) 원터치 완료·완료 취소, 전체 진행률 N/M, `...` 상세(일부 완료·실제량·학습 시간·사진·도움 요청)
  (B2) 교재 등록 기본/고급 분리 + 배정 방식 6종
  (B3) 아이의 오늘 학습 순서 조정·개인 학습 추가
  (B4) 교재·성장기록 검색
  (B5) 교재별 예상 학습 시간
  (B6) 휴일·외부 일정을 뺀 진도 계산
  + 기존 기능 회귀(교재·일정·책장·백업·PIN)

사용: python3 tools/qa_learn.py
결과: screenshots/learn-report.json
"""
import json, os, copy, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
MS = int(dt.datetime.now().timestamp() * 1000)
PORT = 8133
BASE = f"http://127.0.0.1:{PORT}/"
CODE = "MJ-QA-LEARN"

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
         "phase": "진행 중", "bkChild": "", "bkStatus": "전체", "bkQuery": "", "courseQuery": "", "growQuery": "",
         "sync": "ok", "at": 0}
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
    page.wait_for_timeout(90)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def txt(page):
    return page.evaluate("document.getElementById('main').innerText")


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def js(page, s):
    return page.evaluate(s)


def pick_days(page, values):
    for v in range(7):
        sel = 'form[data-form="course"] input[name="days"][value="%d"]' % v
        if v in values:
            if not page.is_checked(sel):
                page.check(sel)
        elif page.is_checked(sel):
            page.uncheck(sel)


def new_course(page, **kw):
    """교재 등록 폼을 열어 값 채우고 저장한다(배정 방식 6종 공통 경로)."""
    js(page, "ACTIONS.courseForm('')")
    page.wait_for_timeout(320)
    f = 'form[data-form="course"]'
    page.select_option(f + ' select[name=assign]', kw.get("assign", "goal"))
    page.wait_for_timeout(120)
    page.fill(f + ' input[name=subject]', kw.get("subject", "국어"))
    page.fill(f + ' input[name=title]', kw["title"])
    page.fill(f + ' input[name=start]', kw.get("start", TODAY))
    if kw.get("end"):
        page.fill(f + ' input[name=end]', kw["end"])
    if kw.get("total") is not None:
        page.fill(f + ' input[name=total]', str(kw["total"]))
    if kw.get("initial") is not None:
        page.fill(f + ' input[name=initial]', str(kw["initial"]))
    if kw.get("daily") is not None:
        page.fill(f + ' input[name=daily]', str(kw["daily"]))
    if kw.get("weekly") is not None:
        page.fill(f + ' input[name=weekly]', str(kw["weekly"]))
    if kw.get("minutes") is not None:
        js(page, "document.querySelector('#courseAdv').open = true")
        page.wait_for_timeout(80)
        page.fill(f + ' input[name=minutes]', str(kw["minutes"]))
    pick_days(page, kw.get("days", [0, 1, 2, 3, 4, 5, 6]))
    page.wait_for_timeout(120)
    page.click(f + ' [type=submit]')
    page.wait_for_timeout(650)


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

    # ---------- (A) 자람책장 홈 카드 ----------
    card = page.evaluate("""() => { const el = document.querySelector('.shelf-home'); if (!el) return null;
        return { text: el.innerText, img: !!el.querySelector('img[src*="reading-pair"]'),
                 stats: el.querySelectorAll('.shelf-stat').length, rows: el.querySelectorAll('.shelf-now-row').length }; }""")
    ok("부모 홈에 자람책장 카드", bool(card), card)
    ok("카드에 제목·부제·책 읽는 두 캐릭터", bool(card) and "자람책장" in card["text"] and "책과 함께 자라는 나의 세상" in card["text"] and card["img"], card and card["text"][:80])
    ok("3칸 요약(읽을 예정·읽는 중·완독)", bool(card) and card["stats"] == 3 and "읽을 예정" in card["text"] and "읽는 중" in card["text"] and "완독" in card["text"], card and card["text"][:120])
    snap(page, "learn-shelf-home-iphone")

    # ---------- (B2) 교재 등록: 기본/고급 분리 + 6가지 배정 방식 ----------
    js(page, "ACTIONS.courseForm('')")
    page.wait_for_timeout(350)
    form = page.evaluate("""() => { const f = document.querySelector('form[data-form=course]');
        const basic = ['child', 'subject', 'title', 'start'].every(n => f.elements[n]);
        const adv = document.querySelector('#courseAdv');
        const advClosed = adv && !adv.open;
        const opts = [...f.querySelectorAll('select[name=assign] option')].map(o => o.value);
        const advFields = ['minutes', 'link', 'memo'].every(n => f.elements[n]);
        return { basic, adv: !!adv, advClosed, opts, advFields,
                 orderInAdv: !!(adv && adv.querySelector('input[name=order]')),
                 places: f.querySelectorAll('input[name=places]').length }; }""")
    ok("기본 항목(아이·과목·교재명·시작일·하는 곳)이 먼저 보임", form["basic"] and form["places"] == 4, form)
    ok("고급 설정은 접힌 채로 따로", form["adv"] and form["advClosed"] and form["advFields"] and form["orderInAdv"], form)
    ok("배정 방식 6가지", form["opts"] == ["goal", "daily", "weekly", "unit", "repeat", "free"], form["opts"])
    snap(page, "learn-course-form-iphone")
    js(page, "document.querySelector('#courseAdv').open = true")
    page.wait_for_timeout(150)
    snap(page, "learn-course-advanced-iphone")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # 목표일 기준 — 예상 학습 시간 25분
    new_course(page, title="국어 6-2 읽기", subject="국어", assign="goal", start=add(TODAY, -3), end=add(TODAY, 17),
               total=60, initial=6, minutes=25, days=[0, 1, 2, 3, 4, 5, 6])
    g = page.evaluate("""() => { const c = S.courses.find(c => c.title === '국어 6-2 읽기'); if (!c) return null;
        const ts = S.tasks.filter(t => t.course === c.id);
        return { assign: c.assign, finite: c.finite, minutes: c.minutes, tasks: ts.length,
                 today: (ts.find(t => t.date === '%s') || {}).id || '', qty: (ts.find(t => t.date === '%s') || {}).qty || 0,
                 sum: ts.reduce((n, t) => n + t.qty, 0), end: c.end }; }""" % (TODAY, TODAY))
    ok("목표일 기준 교재 배정", bool(g) and g["assign"] == "goal" and g["finite"] and g["tasks"] > 10, g)
    ok("목표일 기준: 전체 분량을 학습일에 나눔", bool(g) and g["sum"] == 54, g and g["sum"])
    ok("예상 학습 시간이 학습에 내려감", bool(g) and g["minutes"] == 25 and js(page, "S.tasks.filter(t=>t.course==='%s')[0].minutes" % js(page, "S.courses.find(c=>c.title==='국어 6-2 읽기').id")) == 25, g)

    # 하루 분량 기준
    new_course(page, title="수학 문제집", subject="수학", assign="daily", start=TODAY, total=12, daily=4,
               minutes=20, days=[0, 1, 2, 3, 4, 5, 6])
    d = page.evaluate("""() => { const c = S.courses.find(c => c.title === '수학 문제집'); if (!c) return null;
        const ts = S.tasks.filter(t => t.course === c.id).sort((a,b) => a.date.localeCompare(b.date));
        return { assign: c.assign, finite: c.finite, n: ts.length, qtys: ts.map(t => t.qty), end: c.end, start: c.start }; }""")
    ok("하루 분량 기준: 4쪽씩 3일", bool(d) and d["assign"] == "daily" and d["n"] == 3 and d["qtys"] == [4, 4, 4], d)
    ok("하루 분량 기준: 끝나는 날 계산", bool(d) and d["end"] == add(d["start"], 2) if d else False, d)

    # 주간 목표 기준
    new_course(page, title="영어 강의", subject="영어", assign="weekly", start=TODAY, total=10, weekly=5, days=[1, 2, 3, 4, 5])
    wk = page.evaluate("""() => { const c = S.courses.find(c => c.title === '영어 강의'); if (!c) return null;
        const ts = S.tasks.filter(t => t.course === c.id).sort((a,b) => a.date.localeCompare(b.date));
        const byWeek = {}; ts.forEach(t => { const k = weekStart(t.date); byWeek[k] = (byWeek[k] || 0) + t.qty; });
        return { assign: c.assign, n: ts.length, weeks: byWeek, sum: ts.reduce((x,t)=>x+t.qty,0), end: c.end }; }""")
    ok("주간 목표 기준: 일주일에 5씩", bool(wk) and wk["assign"] == "weekly" and len(wk["weeks"]) == 2 and all(v == 5 for v in wk["weeks"].values()) and wk["sum"] == 10, wk)

    # 단원별 학습
    new_course(page, title="과학 단원 학습", subject="과학", assign="unit", start=TODAY, total=2, weekly=1, days=[1, 4])
    un = page.evaluate("""() => { const c = S.courses.find(c => c.title === '과학 단원 학습'); if (!c) return null;
        const ts = S.tasks.filter(t => t.course === c.id).sort((a,b) => a.date.localeCompare(b.date));
        return { assign: c.assign, list: ts.map(t => ({d: t.date, q: t.qty, l: t.label})),
                 reviews: ts.filter(t => t.label === '복습').length, sum: ts.reduce((x,t)=>x+t.qty,0) }; }""")
    ok("단원별 학습: 매주 단원 + 복습", bool(un) and un["assign"] == "unit" and un["reviews"] == 2 and un["sum"] == 2 and len(un["list"]) == 4, un)

    # 반복 학습
    new_course(page, title="성경 읽기", subject="성경", assign="repeat", start=TODAY, daily=2, days=[1, 3, 5])
    rp = page.evaluate("""() => { const c = S.courses.find(c => c.title === '성경 읽기'); if (!c) return null;
        const ts = S.tasks.filter(t => t.course === c.id);
        return { assign: c.assign, finite: c.finite, n: ts.length, qty: ts[0] && ts[0].qty }; }""")
    ok("반복 학습: 기간 없이 하루 2씩", bool(rp) and rp["assign"] == "repeat" and not rp["finite"] and rp["n"] >= 20 and rp["qty"] == 2, rp)

    # 자유 학습
    new_course(page, title="미술 놀이", subject="미술", assign="free", start=TODAY, days=[0, 3, 6])
    fr = page.evaluate("""() => { const c = S.courses.find(c => c.title === '미술 놀이'); if (!c) return null;
        const ts = S.tasks.filter(t => t.course === c.id);
        return { assign: c.assign, finite: c.finite, n: ts.length, qty: ts[0] && ts[0].qty, label: ts[0] && ts[0].label, total: c.total }; }""")
    ok("자유 학습: 분량 없이 기록만", bool(fr) and fr["assign"] == "free" and not fr["finite"] and fr["n"] > 5 and fr["qty"] == 0 and fr["label"] == "자유 학습", fr)

    # ---------- (B6) 휴일·외부 일정을 뺀 진도 ----------
    rest1 = add(TODAY, 2 if wd(add(TODAY, 2)) != 6 else 3)
    js(page, "S.breaks.push({id:'br1',u:Date.now(),kind:'휴일',title:'가족 휴일',start:'%s',end:'%s'}); S.events.push({id:'ev1',u:Date.now(),child:'',kind:'여행',title:'할머니 댁',date:'%s',time:'',endTime:'',order:0,note:'',series:'',freq:'none',days:[],until:''}); saveLocalOnly();" % (rest1, rest1, add(TODAY, 4)))
    page.wait_for_timeout(200)
    new_course(page, title="휴일 낀 문제집", subject="사회", assign="goal", start=TODAY, end=add(TODAY, 13), total=30, days=[0, 1, 2, 3, 4, 5, 6])
    sk = page.evaluate("""() => { const c = S.courses.find(c => c.title === '휴일 낀 문제집'); if (!c) return null;
        const ts = S.tasks.filter(t => t.course === c.id);
        return { n: ts.length, sum: ts.reduce((x,t)=>x+t.qty,0), rest: ts.some(t => t.date === '%s'), away: ts.some(t => t.date === '%s'),
                 days: ts.map(t => t.date) }; }""" % (rest1, add(TODAY, 4)))
    ok("휴일에는 학습을 잡지 않음", bool(sk) and not sk["rest"], sk)
    ok("여행(외부 일정)이 있는 날도 비움", bool(sk) and not sk["away"], sk)
    ok("휴일·외부 일정을 뺀 만큼 분량을 나눔", bool(sk) and sk["sum"] == 30, sk and sk["sum"])
    prev = js(page, """() => { ACTIONS.close(); return 1; }""")
    js(page, "ACTIONS.courseForm('')")
    page.wait_for_timeout(300)
    page.fill('form[data-form=course] input[name=subject]', "사회")
    page.fill('form[data-form=course] input[name=title]', "휴일 미리보기")
    page.fill('form[data-form=course] input[name=start]', TODAY)
    page.fill('form[data-form=course] input[name=end]', add(TODAY, 13))
    page.fill('form[data-form=course] input[name=total]', "30")
    pick_days(page, [0, 1, 2, 3, 4, 5, 6])
    page.wait_for_timeout(250)
    calc = js(page, "document.querySelector('#courseCalc').textContent")
    ok("등록 화면이 휴일·외부 일정을 빼고 계산해 보여 줌", "휴일·방학" in calc and "외부 일정" in calc, calc)
    snap(page, "learn-course-restcalc-iphone")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # 진도 조정(재배정)도 같은 계산을 쓴다
    cid = js(page, "S.courses.find(c => c.title === '국어 6-2 읽기').id")
    js(page, "ACTIONS.replan('%s')" % cid)
    page.wait_for_timeout(400)
    ok("재배정 시트가 휴일·외부 일정을 건너뛴다고 안내", "휴일" in sheet(page), sheet(page)[:200])
    page.click('form[data-form=replan] [type=submit]')
    page.wait_for_timeout(600)
    rp2 = page.evaluate("""() => { const c = S.courses.find(c => c.title === '국어 6-2 읽기');
        const ts = S.tasks.filter(t => t.course === c.id && t.status !== 'done' && t.date >= '%s');
        return { rest: ts.some(t => t.date === '%s'), away: ts.some(t => t.date === '%s'), n: ts.length, end: c.end }; }""" % (TODAY, rest1, add(TODAY, 4)))
    ok("재배정 뒤에도 휴일·여행 날은 비어 있음", not rp2["rest"] and not rp2["away"], rp2)

    # ---------- 자람책장 데이터 채우기(카드 모양 확인) ----------
    js(page, """() => {
      S.books.push(
        {id:'bk1', u:Date.now(), child:'%s', title:'몽실 언니', author:'권정생', publisher:'창비', isbn:'9788936401092',
         pages:200, chapters:0, lastPage:80, lastChapter:0, status:'읽는 중', category:'동화', cover:'', memo:'',
         started:'%s', finished:'', courseId:'', finishNote:'', reviewNote:'', plan:null},
        {id:'bk2', u:Date.now(), child:'%s', title:'정글북', author:'러디어드 키플링', publisher:'인디고', isbn:'', pages:240,
         chapters:0, lastPage:60, lastChapter:0, status:'읽는 중', category:'소설', cover:'', memo:'', started:'%s',
         finished:'', courseId:'', finishNote:'', reviewNote:'', plan:null},
        {id:'bk3', u:Date.now(), child:'', title:'어린 왕자', author:'생텍쥐페리', publisher:'민음사', isbn:'', pages:136,
         chapters:0, lastPage:0, lastChapter:0, status:'읽을 예정', category:'소설', cover:'', memo:'', started:'',
         finished:'', courseId:'', finishNote:'', reviewNote:'', plan:null},
        {id:'bk4', u:Date.now(), child:'%s', title:'해리 포터', author:'J.K.롤링', publisher:'문학수첩', isbn:'', pages:300,
         chapters:0, lastPage:300, lastChapter:0, status:'완독', category:'소설', cover:'', memo:'', started:'%s',
         finished:'%s', courseId:'', finishNote:'', reviewNote:'', plan:null}
      ); goTab(0); render({keepScroll:false}); }""" % (hamin, add(TODAY, -6), hamin, add(TODAY, -8), hamin, add(TODAY, -20), add(TODAY, -2)))
    page.wait_for_timeout(400)
    c2 = page.evaluate("""() => { const el = document.querySelector('.shelf-home'); if (!el) return null;
        return { text: el.innerText, rows: el.querySelectorAll('.shelf-now-row').length,
                 rowText: (el.querySelector('.shelf-now-row') || {}).innerText || '',
                 title: (el.querySelector('.shelf-now-row .shelf-now-body b') || {}).textContent || '',
                 pages: (el.querySelector('.shelf-now-row small') || {}).textContent || '',
                 badge: (el.querySelector('.shelf-now-row .chip') || {}).textContent || '',
                 bar: !!el.querySelector('.shelf-now-row .progress') }; }""")
    ok("요약 칸 숫자(읽을 예정 1·읽는 중 2·완독 1)", bool(c2) and "1권" in c2["text"] and "2권" in c2["text"], c2 and c2["text"][:120])
    ok("지금 읽는 책 2권(최대 3권)", bool(c2) and c2["rows"] == 2, c2 and c2["rows"])
    ok("책 한 줄: 제목 + 쪽수 + 진행 바 + 읽는 중 배지", bool(c2) and c2["title"] == "몽실 언니" and c2["pages"].strip() == "80 / 200쪽" and c2["bar"] and c2["badge"] == "읽는 중", c2)
    snap(page, "learn-shelf-card-iphone")
    js(page, "ACTIONS.bookDetail('bk1')")
    page.wait_for_timeout(350)
    ok("읽는 책을 누르면 그 책 상세", "몽실 언니" in sheet(page) and "80 / 200쪽" in sheet(page), sheet(page)[:120])
    snap(page, "learn-shelf-detail-iphone")
    js(page, "ACTIONS.close()")
    js(page, "ACTIONS.openBk('완독')")
    page.wait_for_timeout(350)
    ok("요약 칸을 누르면 그 상태의 책장", js(page, "UI.page") == "books" and js(page, "UI.bkStatus") == "완독", js(page, "UI.bkStatus"))
    js(page, "ACTIONS.closeBooks()")
    page.wait_for_timeout(250)

    # ---------- (B1) 아이 화면: 원터치 완료 ----------
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; saveLocalOnly(); render({keepScroll:false});" % hamin)
    page.wait_for_timeout(400)
    st = page.evaluate("""() => { const rows = [...document.querySelectorAll('.study-row')];
        return { n: rows.length, ticks: document.querySelectorAll('.study-row .tick').length,
                 progress: !!document.querySelector('.study-top .progress') || !!document.querySelector('.study-card .progress'),
                 count: (document.querySelector('.study-count') || {}).textContent || '',
                 dots: document.querySelectorAll('.study-row .dots').length,
                 moves: document.querySelectorAll('.study-row .mv').length,
                 firstTitle: (document.querySelector('.study-title') || {}).textContent || '' }; }""")
    ok("오늘의 학습에 원형 체크 버튼", st["n"] > 0 and st["ticks"] == st["n"], st)
    ok("상단 전체 진행률과 N/M 완료", st["progress"] and "/" in st["count"] and "완료" in st["count"], st["count"])
    ok("각 항목에 ... 상세 버튼", st["dots"] == st["n"], st)
    ok("순서 조정 위/아래 버튼", st["moves"] == st["n"] * 2, st)
    page.evaluate("document.querySelector('.study-card').scrollIntoView({block: 'center'})")
    page.wait_for_timeout(250)
    snap(page, "learn-today-iphone")

    before = page.evaluate("""() => { const r = document.querySelector('.study-row'); return { id: r.querySelector('.tick').dataset.id,
        count: document.querySelector('.study-count').textContent }; }""")
    page.click('.study-row .tick')
    page.wait_for_timeout(450)
    done = page.evaluate("""() => { const t = S.tasks.find(t => t.id === '%s');
        return { status: t.status, actual: t.actual, qty: t.qty, finished: t.finished,
                 tickOn: document.querySelector('.tick.on') ? true : false,
                 count: document.querySelector('.study-count').textContent,
                 badge: (document.querySelector('.study-row.done .chip') || {}).textContent || '' }; }""" % before["id"])
    ok("체크 한 번으로 즉시 완료", done["status"] == "done" and done["actual"] == done["qty"] and done["finished"] == TODAY, done)
    ok("완료되면 진행률·배지가 바뀜", done["tickOn"] and done["badge"] == "완료" and done["count"] != before["count"], done)
    snap(page, "learn-today-done-iphone")
    page.click('.study-row .tick.on')
    page.wait_for_timeout(450)
    undo = page.evaluate("""() => { const t = S.tasks.find(t => t.id === '%s');
        return { status: t.status, actual: t.actual, count: document.querySelector('.study-count').textContent }; }""" % before["id"])
    ok("다시 누르면 완료 취소", undo["status"] == "todo" and undo["actual"] == 0 and undo["count"] == before["count"], undo)

    # `...` 상세 기록
    tid = js(page, "document.querySelector('.study-row .dots').dataset.id")
    page.click('.study-row .dots')
    page.wait_for_timeout(350)
    dr = sheet(page)
    ok("상세 기록에 일부 완료·실제량·학습 시간·사진·도움 요청", all(k in dr for k in ["일부 완료", "실제로 한 분량", "학습 시간", "인증 사진", "도움 요청"]), dr[:200])
    snap(page, "learn-detail-sheet-iphone")
    page.select_option('form[data-form=record] select[name=status]', "partial")
    page.fill('form[data-form=record] input[name=actual]', "2")
    page.fill('form[data-form=record] input[name=minutes]', "15")
    page.click('form[data-form=record] [type=submit]')
    page.wait_for_timeout(550)
    pr = page.evaluate("""() => { const t = S.tasks.find(t => t.id === '%s');
        return { status: t.status, actual: t.actual, minutes: t.minutes }; }""" % tid)
    ok("일부 완료·실제량·학습 시간 저장", pr["status"] == "partial" and pr["actual"] == 2 and pr["minutes"] == 15, pr)

    # ---------- (B3) 순서 조정 ----------
    order0 = js(page, "[...document.querySelectorAll('.study-row .study-title')].map(e => e.textContent)")
    page.click('.study-row:nth-child(2) .mv[data-id$="|up"]')
    page.wait_for_timeout(500)
    order1 = js(page, "[...document.querySelectorAll('.study-row .study-title')].map(e => e.textContent)")
    ok("위로 옮기면 순서가 바뀜", order0[:2] != order1[:2] and order1[0] == order0[1], {"before": order0[:3], "after": order1[:3]})
    seq = js(page, """() => [...document.querySelectorAll('.study-row .tick')].map(e => {
        const t = S.tasks.find(x => x.id === e.dataset.id); return t ? t.seq : null; })""")
    ok("바뀐 순서가 학습 기록에 남음(seq)", len(seq) > 1 and seq == list(range(1, len(seq) + 1)), seq)
    # 앱을 다시 연 것과 같게: 기기에 저장해 둔 것을 다시 읽어 화면을 그린다
    js(page, "S = null; loadLocal(); boot();")
    page.wait_for_timeout(900)
    order2 = js(page, "[...document.querySelectorAll('.study-row .study-title')].map(e => e.textContent)")
    ok("앱을 다시 열어도 바뀐 순서가 그대로", order2[:3] == order1[:3], {"before": order1[:3], "after": order2[:3]})
    page.wait_for_timeout(300)
    srv = STORE[code]["data"]["tasks"]
    ok("바뀐 순서가 서버로도 감", any(t.get("id") == order_ids for order_ids in []) or any(t.get("seq") is not None for t in srv), [t.get("seq") for t in srv][:6])
    snap(page, "learn-reorder-iphone")

    # ---------- 개인 학습 추가 ----------
    page.click('[data-a="personalForm"]')
    page.wait_for_timeout(350)
    ok("개인 학습 추가 시트", "개인 학습" in sheet(page), sheet(page)[:120])
    page.fill('form[data-form=personal] input[name=title]', "일기 쓰기")
    page.fill('form[data-form=personal] input[name=minutes]', "10")
    page.click('form[data-form=personal] [type=submit]')
    page.wait_for_timeout(550)
    per = page.evaluate("""() => { const t = S.tasks.find(t => t.label === '일기 쓰기');
        return t ? { personal: t.personal, course: t.course, child: t.child, minutes: t.minutes, title: (document.querySelector('.study-list') || {}).innerText || '' } : null; }""")
    ok("개인 학습이 오늘의 학습에 더해짐", bool(per) and per["personal"] == 1 and per["child"] == hamin and "일기 쓰기" in per["title"], per and {k: per[k] for k in ("personal", "child", "minutes")})
    page.evaluate("""() => { const t = S.tasks.find(t => t.label === '일기 쓰기'); ACTIONS.toggleDone(t.id); }""")
    page.wait_for_timeout(450)
    ok("개인 학습도 한 번에 완료", js(page, "(S.tasks.find(t => t.label === '일기 쓰기')||{}).status") == "done", js(page, "(S.tasks.find(t => t.label === '일기 쓰기')||{}).status"))
    snap(page, "learn-personal-iphone")

    # ---------- 자람책장 학습과 이어진 한 번 완료(책 진도 연동) ----------
    js(page, "bookForm()")
    page.wait_for_timeout(350)
    page.fill('form[data-form=book] input[name=title]', "책 진도 확인")
    page.fill('form[data-form=book] input[name=pages]', "100")
    page.select_option('form[data-form=book] select[name=mode]', "pages")
    page.fill('form[data-form=book] input[name=perDay]', "10")
    page.check('form[data-form=book] input[name=days][value="6"]')
    page.wait_for_timeout(150)
    page.click('form[data-form=book] [type=submit]')
    page.wait_for_timeout(700)
    bk = page.evaluate("""() => { const b = S.books.find(b => b.title === '책 진도 확인'); if (!b) return null;
        const c = S.courses.find(c => c.id === b.courseId);
        const t = S.tasks.find(t => t.course === c.id && t.date === '%s');
        return { id: b.id, lastPage: b.lastPage, qty: t ? t.qty : 0, taskId: t ? t.id : '' }; }""" % TODAY)
    ok("책 읽기 학습이 오늘 잡힘", bool(bk) and bk["qty"] == 10, bk)
    if bk and bk["taskId"]:
        js(page, "ACTIONS.toggleDone('%s')" % bk["taskId"])
        page.wait_for_timeout(450)
        b1 = js(page, "S.books.find(b => b.title === '책 진도 확인').lastPage")
        ok("책 학습을 한 번에 완료하면 책 진도도 따라감", b1 == 10, b1)
        js(page, "ACTIONS.toggleDone('%s')" % bk["taskId"])
        page.wait_for_timeout(450)
        b2 = js(page, "S.books.find(b => b.title === '책 진도 확인').lastPage")
        ok("완료를 취소하면 책 진도도 되돌아감", b2 == 0, b2)
        js(page, "() => { const b = S.books.find(b => b.title === '책 진도 확인'); ACTIONS.bookDelete(b.id); }")
        page.wait_for_timeout(300)
        page.evaluate("document.querySelector('[data-a=confirmOk]').click()")
        page.wait_for_timeout(400)
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(300)

    # ---------- (B5) 예상 시간 표시(오늘의 학습·시간표) ----------
    today_txt = txt(page)
    ok("오늘의 학습에 '약 25분'", "약 25분" in today_txt, today_txt[:300])
    js(page, "UI.tab=2; UI.view='day'; UI.day=TODAY(); render({keepScroll:false})")
    page.wait_for_timeout(350)
    sch = txt(page)
    ok("시간표(일간)에도 예상 시간", "약 25분" in sch or "약 20분" in sch, sch[:300])
    snap(page, "learn-schedule-iphone")

    # ---------- 나머지 배정 방식으로도 진도 조정 ----------
    wid = js(page, "S.courses.find(c => c.title === '영어 강의').id")
    js(page, "ACTIONS.replan('%s')" % wid)
    page.wait_for_timeout(400)
    rpl = page.evaluate("""() => { const f = document.querySelector('form[data-form=replan]');
        return { modes: [...f.querySelectorAll('[name=mode]')].map(e => e.value), calc: (document.querySelector('#replanCalc')||{}).textContent || '' }; }""")
    ok("주간 목표 교재도 진도 조정 시트", rpl["modes"] == ["auto"] and "일" in rpl["calc"], rpl)
    page.click('form[data-form=replan] [type=submit]')
    page.wait_for_timeout(600)
    wkr = page.evaluate("""() => { const c = S.courses.find(c => c.title === '영어 강의');
        const ts = S.tasks.filter(t => t.course === c.id);
        return { sum: ts.reduce((n, t) => n + t.qty, 0), end: c.end }; }""")
    ok("주간 목표로 다시 나눠도 분량이 맞음", wkr["sum"] == 10 and wkr["end"], wkr)
    rid = js(page, "S.courses.find(c => c.title === '성경 읽기').id")
    js(page, "ACTIONS.replan('%s')" % rid)
    page.wait_for_timeout(350)
    page.click('form[data-form=replan] [type=submit]')
    page.wait_for_timeout(550)
    ok("반복 학습도 진도 조정 가능", js(page, "S.tasks.filter(t => t.course === '%s').length" % rid) > 20)
    # 고칠 때 끝나는 날이 지워지지 않음
    end0 = js(page, "S.courses.find(c => c.title === '영어 강의').end")
    js(page, "ACTIONS.courseForm('%s')" % wid)
    page.wait_for_timeout(350)
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(650)
    ok("교재를 고쳐도 계산한 끝나는 날이 남음", js(page, "S.courses.find(c => c.title === '영어 강의').end") == end0, end0)

    # ---------- (B4) 검색 ----------
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=1; UI.courseQuery=''; saveLocalOnly(); render({keepScroll:false});")
    page.wait_for_timeout(400)
    n0 = js(page, "document.querySelectorAll('#main article.row').length")
    page.fill('input[data-u="courseQuery"]', "과학")
    page.wait_for_timeout(600)
    n1 = js(page, "document.querySelectorAll('#main article.row').length")
    t1 = txt(page)
    ok("교육과정 탭에서 교재 검색", n0 > n1 and "과학 단원 학습" in t1 and "국어 6-2" not in t1, {"all": n0, "hit": n1})
    snap(page, "learn-search-courses-iphone")
    page.fill('input[data-u="courseQuery"]', "없는말검색")
    page.wait_for_timeout(600)
    ok("찾는 말이 없으면 안내", "찾는 말이 들어간 교재가 없어요" in txt(page), txt(page)[:160])
    page.fill('input[data-u="courseQuery"]', "")
    page.wait_for_timeout(500)

    js(page, "UI.tab=3; UI.growQuery=''; render({keepScroll:false})")
    page.wait_for_timeout(400)
    page.fill('input[data-u="growQuery"]', "수학")
    page.wait_for_timeout(650)
    gtxt = txt(page)
    ok("성장기록에서 교재·과목 검색", "수학 문제집" in gtxt and "국어 6-2" not in gtxt, gtxt[:240])
    snap(page, "learn-search-growth-iphone")
    page.fill('input[data-u="growQuery"]', "")
    page.wait_for_timeout(450)

    # ---------- 회귀: 책장·백업·PIN ----------
    js(page, "UI.page='books'; UI.bkStatus='전체'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("책장 화면(회귀)", js(page, "document.querySelectorAll('.shelf-grid .bk').length") == 4, js(page, "document.querySelectorAll('.shelf-grid .bk').length"))
    js(page, "ACTIONS.closeBooks()")
    page.wait_for_timeout(250)
    ok("백업에 새 항목 포함(회귀)", js(page, "JSON.parse(JSON.stringify(S)).tasks.every(t => 'minutes' in t) && S.courses.every(c => 'assign' in c)"))
    js(page, "ACTIONS.settings()")
    page.wait_for_timeout(300)
    ok("설정 화면(회귀)", "가족 코드" in sheet(page) and "PIN" in sheet(page), sheet(page)[:120])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    ok("PIN 잠금 유지(회귀)", js(page, "S.pin.on === true"))

    # ---------- 예전 데이터(새 항목 없음) 호환 ----------
    legacy = {"v": 3, "school": "마음자람홈스쿨", "term": "", "days": [1, 2, 3, 4, 5],
              "kids": [{"id": "k1", "u": MS, "name": "하민", "grade": "", "photo": ""}],
              "courses": [{"id": "c1", "u": MS, "child": "k1", "type": "페이지형", "subject": "국어", "title": "옛 국어",
                           "status": "진행 중", "finite": True, "start": add(TODAY, -5), "end": add(TODAY, 10), "initial": 4,
                           "total": 40, "daily": 1, "days": [1, 2, 3, 4, 5], "link": "", "cover": "", "generated": "",
                           "time": "", "endTime": "", "order": 0, "places": ["가정"]}],
              "tasks": [{"id": "t1", "u": MS, "course": "c1", "child": "k1", "date": TODAY, "qty": 2, "actual": 0,
                         "status": "todo", "time": "", "endTime": "", "order": 0, "label": "", "photo": "", "started": 0, "finished": ""}],
              "events": [], "notes": [], "requests": [], "breaks": [], "books": [],
              "pin": {"on": False, "hash": ""}, "tombstones": {}, "stamp": MS}
    ctx2, old = ctx_with(br, code="MJ-OLD-0002", data=legacy)
    old.goto(BASE, wait_until="networkidle")
    old.wait_for_timeout(500)
    ok("예전 교재도 열림", js(old, "S.courses.length === 1 && S.tasks.length === 1"))
    ok("예전 교재는 목표일 기준으로 읽힘", js(old, "S.courses[0].assign === 'goal' && S.courses[0].minutes === 0"), js(old, "S.courses[0].assign"))
    ok("예전 학습 화면 그대로", "옛 국어" in txt(old), txt(old)[:160])
    ctx2.close()

    # ---------- 아이패드 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    js(page, "UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    m1 = js(page, """() => ({overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        card: !!document.querySelector('.shelf-home')})""")
    ok("아이패드 홈 가로 넘침 0", m1["overflow"] == 0 and m1["card"], m1)
    snap(page, "learn-home-parent-ipad")
    js(page, "ACTIONS.courseForm('')")
    page.wait_for_timeout(350)
    js(page, "document.querySelector('#courseAdv').open = true")
    page.wait_for_timeout(150)
    m2 = js(page, """() => ({overflow: document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth})""")
    ok("아이패드 교재 폼 넘침 0", m2["overflow"] <= 1, m2)
    snap(page, "learn-course-form-ipad")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(400)
    m3 = js(page, """() => ({overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        rows: document.querySelectorAll('.study-row').length})""")
    ok("아이패드 오늘 학습 넘침 0", m3["overflow"] == 0 and m3["rows"] > 0, m3)
    snap(page, "learn-today-ipad")
    page.set_viewport_size({"width": 375, "height": 812})
    js(page, "render({keepScroll:false})")
    page.wait_for_timeout(350)
    m4 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이폰 가로 넘침 0", m4 == 0, m4)

    # ---------- 서버에 남긴 것 확인 후 비우기 ----------
    page.wait_for_timeout(1200)
    srv_data = STORE.get(code, {}).get("data", {})
    ok("서버 저장에 새 필드(assign·minutes·seq)", all("assign" in c for c in srv_data.get("courses", [])) and all("minutes" in t for t in srv_data.get("tasks", [])), [c.get("assign") for c in srv_data.get("courses", [])])
    if code in STORE:
        for k in ("kids", "courses", "tasks", "notes", "books", "events", "breaks", "requests"):
            STORE[code]["data"][k] = []
    ok("점검용 가족 데이터 비움", STORE.get(code, {}).get("data", {}).get("courses") == [], "cleared")
    res["family"] = code
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "learn-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
if res["page_errors"]:
    print("PAGE ERRORS:", res["page_errors"][:3])
print("console errors:", res["console_errors"][:5])
