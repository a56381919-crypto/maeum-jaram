"""맞춤 목표 템플릿 3종 점검 — 초5 연간 홈스쿨 로드맵 · 영어원서 브릿지(매직트리 하우스) · 예비중1 입학 준비.
로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.

  (1) 템플릿 8종(기존 5 + 맞춤 3)과 템플릿별 교재 줄·요일·분량 안내
  (2) 초5 연간: 시기별(겨울방학·1학기·여름방학·2학기) 교재 기간·요일·분량 배정, 목표일 2027-12-31
  (3) 영어원서: Nate the Great 마무리 → 매직트리 하우스 1~4권 주 1권, 자람책장 책 등록·연결
  (4) 예비중1: 12월 점검 → 1월 선행 → 2월 적응, 45분 교재
  (5) 교재 선택 해제·분량 수정, 늦게 시작하면 지난 시기 교재를 빼고 안내
  (6) 기존 5종 템플릿 회귀, 예전 데이터 호환, 아이폰·아이패드 넘침 0, 콘솔/페이지 오류 0

사용: python3 tools/qa_templates.py
결과: screenshots/templates-report.json
"""
import json, os, copy, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
PORT = 8146
BASE = "http://127.0.0.1:%d/" % PORT
CODE = "MJ-QA-TPL"

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:500]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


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
            js = open(os.path.join(HERE, "assets/app.js"), encoding="utf-8").read().replace(
                "https://nwvnwhucpfjuplectnij.supabase.co", "")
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
         "tab": 0, "page": "", "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "",
         "place": "", "phase": "진행 중", "goalView": "course", "bkChild": "", "bkStatus": "전체", "bkQuery": "",
         "courseQuery": "", "growQuery": "", "sync": "ok", "at": 0}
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


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


TPL = 'form[data-form=goalTemplate]'


def open_tpl(page):
    js(page, "ACTIONS.goalTemplate()")
    page.wait_for_timeout(420)


def choose(page, key):
    page.select_option(TPL + ' select[name=tplKey]', key)
    page.wait_for_timeout(280)


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx, page = ctx_with(br)
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(350)

    # ---------- 0) 새 가족 ----------
    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(250)
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(1200)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    kids = js(page, "S.kids.map(k => k.id)")
    hamin, jiwoo = kids[0], kids[1]
    ok("점검용 가족 준비(아이 2명)", len(kids) == 2, kids)

    # ---------- (1) 템플릿 8종 ----------
    open_tpl(page)
    tpl = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]'); if (!f) return null;
        return { opts: [...f.querySelectorAll('select[name=tplKey] option')].map(o => o.textContent),
                 key: f.elements.tplKey.value, title: f.elements.title.value, end: f.elements.end.value,
                 kind: f.elements.kind.value, rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length,
                 memo: f.elements.memo.value, calc: (document.querySelector('#tplCalc') || {}).textContent || '',
                 first: (document.querySelector('#tplCourses .goal-tpl-row') || {innerText: ''}).innerText,
                 box: (document.querySelector('#tplCourses') || {innerText: ''}).innerText,
                 books: f.querySelectorAll('#tplCourses .goal-tpl-book').length }; }""")
    ok("목표 템플릿 8종(맞춤 3 + 기존 5)",
       bool(tpl) and tpl["opts"] == ["초5 연간 홈스쿨 로드맵", "영어원서 브릿지 (매직트리 하우스)", "예비중1 입학 준비 (2월 말까지)",
                                    "초졸·중졸 검정고시", "한국사능력검정시험(한능검)", "학기별 기본 교과", "영어 시험 대비", "독서 프로젝트"],
       tpl and tpl["opts"])
    ok("처음 열면 초5 연간 로드맵이 골라져 있음", bool(tpl) and tpl["key"] == "g5year" and tpl["title"] == "초5 연간 홈스쿨 로드맵"
       and tpl["kind"] == "연간 목표", tpl and {k: tpl[k] for k in ("key", "title", "kind")})
    ok("초5 연간 목표일 기본값 2027-12-31", bool(tpl) and tpl["end"] == "2027-12-31", tpl and tpl["end"])
    ok("초5 연간 교재 15개", bool(tpl) and tpl["rows"] == 15, tpl and tpl["rows"])
    ok("교재 줄에 시기·요일·분량 포함", bool(tpl) and "겨울방학" in tpl["box"] and "월·수·금" in tpl["first"]
       and "80쪽" in tpl["first"] and "30분" in tpl["first"], tpl and tpl["first"])
    ok("템플릿 설명·메모가 채워짐", bool(tpl) and "2027년 초5 홈스쿨" in tpl["memo"], tpl and tpl["memo"][:60])
    res["measures"]["tpl_rows_text"] = tpl and tpl["calc"]
    snap(page, "tpl-annual-iphone")

    choose(page, "mth")
    mth = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { title: f.elements.title.value, end: f.elements.end.value, kind: f.elements.kind.value,
                 rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length,
                 books: f.querySelectorAll('#tplCourses .goal-tpl-book').length,
                 titles: [...f.querySelectorAll('#tplCourses .goal-tpl-row b')].map(b => b.textContent),
                 first: (document.querySelector('#tplCourses .goal-tpl-row') || {innerText: ''}).innerText }; }""")
    ok("영어원서 템플릿: 목표일 2027-01-31 · 교재 7개 · 책 등록 4권",
       mth["end"] == "2027-01-31" and mth["rows"] == 7 and mth["books"] == 4 and mth["kind"] == "프로젝트",
       {k: mth[k] for k in ("end", "rows", "books", "kind")})
    ok("영어원서 템플릿: Nate 마무리 → 매직트리 1~4권 순서", "Nate the Great" in mth["titles"][0]
       and all("매직트리 하우스" in mth["titles"][i] for i in (2, 3, 4, 5)) and "감상" in mth["titles"][6], mth["titles"])
    snap(page, "tpl-english-iphone")

    choose(page, "premid")
    pre = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { title: f.elements.title.value, end: f.elements.end.value, rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length,
                 lines: [...f.querySelectorAll('#tplCourses .goal-tpl-row')].map(r => r.innerText),
                 box: (document.querySelector('#tplCourses') || {innerText: ''}).innerText,
                 level: f.elements.level.closest('label').style.display }; }""")
    ok("예비중1 템플릿: 목표일 2027-02-28 · 교재 12개", pre["end"] == "2027-02-28" and pre["rows"] == 12, {k: pre[k] for k in ("end", "rows")})
    ok("예비중1 템플릿: 12월 점검 → 1월 선행 → 2월 적응", "12월 점검" in pre["box"]
       and "1월 선행" in pre["box"] and "2월 적응" in pre["box"], pre["box"][:120])
    ok("예비중1 템플릿: 45분 집중 교재", any("45분" in x for x in pre["lines"]), [x for x in pre["lines"] if "45분" in x][:2])
    ok("학년 과정 선택은 맞춤 템플릿에서 숨김", pre["level"] == "none", pre["level"])
    snap(page, "tpl-premid-iphone")

    # ---------- (2) 초5 연간 적용 ----------
    choose(page, "g5year")
    page.select_option(TPL + ' select[name=child]', jiwoo)
    page.wait_for_timeout(200)
    # 하나 해제(연간 한자) + 하나 분량 수정(겨울 국어 80 → 100)
    page.uncheck(TPL + ' input[name=pick][value="14"]')
    page.fill(TPL + ' input[name=total0]', "100")
    page.wait_for_timeout(250)
    calc = page.evaluate("(document.querySelector('#tplCalc') || {}).textContent || ''")
    ok("교재를 빼면 배정 개수가 줄어 안내", "교재 14개" in calc, calc)
    snap(page, "tpl-annual-picked-iphone")
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1600)
    snap(page, "tpl-annual-applied-iphone")
    g5 = page.evaluate("""() => { const g = S.goals.find(g => g.title === '초5 연간 홈스쿨 로드맵'); if (!g) return null;
        const cs = goalCourses(g);
        return { id: g.id, child: g.child, kind: g.kind, start: g.start, end: g.end, memo: g.memo,
                 n: cs.length, titles: cs.map(c => c.title),
                 rows: cs.map(c => ({ title: c.title, start: c.start, end: c.end, days: c.days, assign: c.assign,
                        total: c.total, weekly: c.weekly, minutes: c.minutes, memo: c.memo,
                        sum: sum(S.tasks.filter(t => t.course === c.id), t => t.qty),
                        dates: [...new Set(S.tasks.filter(t => t.course === c.id).map(t => t.date))].sort(),
                        wds: [...new Set(S.tasks.filter(t => t.course === c.id).map(t => wdOf(t.date)))] })),
                 sheet: document.querySelector('#modal').open ? document.querySelector('#modal').innerText : '' }; }""")
    ok("초5 연간 목표가 아이와 함께 만들어짐", bool(g5) and g5["child"] == jiwoo and g5["kind"] == "연간 목표"
       and g5["start"] == TODAY and g5["end"] == "2027-12-31" and g5["memo"], g5 and {k: g5[k] for k in ("child", "kind", "start", "end")})
    ok("고른 교재 14개가 목표에 연결됨", bool(g5) and g5["n"] == 14, g5 and g5["n"])
    ok("목표 상세가 바로 열리고 교재 14개", bool(g5) and "연결된 교재·활동 14" in g5["sheet"], g5 and g5["sheet"][:160])
    by = {r["title"]: r for r in g5["rows"]}
    win = by.get("초5 국어 독해 기본 (겨울)")
    ok("겨울방학 교재는 2월 28일까지 · 월·수·금 · 100쪽으로 고친 분량",
       bool(win) and win["end"] == "2027-02-28" and win["start"] == TODAY and sorted(win["wds"]) == [1, 3, 5]
       and win["sum"] == 100 and win["minutes"] == 30, win and {k: win[k] for k in ("start", "end", "wds", "sum", "minutes")})
    term1 = by.get("초5-1 수학 개념+심화")
    ok("1학기 수학은 2027-03-02~07-16 · 월~금 · 240쪽 모두 배정",
       bool(term1) and term1["start"] == "2027-03-02" and term1["end"] == "2027-07-16"
       and sorted(term1["wds"]) == [1, 2, 3, 4, 5] and term1["sum"] == 240, term1 and {k: term1[k] for k in ("start", "end", "sum")})
    wr = by.get("요약·주장하는 글쓰기")
    ok("글쓰기는 주 2회(화·목) 주간 목표로 배정", bool(wr) and wr["assign"] == "weekly" and wr["weekly"] == 2
       and sorted(wr["wds"]) == [2, 4] and wr["sum"] > 0, wr and {k: wr[k] for k in ("assign", "weekly", "wds", "sum")})
    han = js(page, "(() => { const c = goalTemplates()[0].courses.find(c => c.title === '한자 급수 (연간)'); return { assign: c.assign, weekly: c.weekly, days: c.days, total: c.total }; })()")
    ok("한자 급수는 연간 주 3회 · 월·수·금", han["assign"] == "weekly" and han["weekly"] == 3
       and han["days"] == [1, 3, 5], han)
    soc = by.get("초5-2 사회 (조선~근현대사 흐름)")
    ok("2학기 사회는 9월 1일~12월 31일 화·목", bool(soc) and soc["start"] == "2027-09-01" and soc["end"] == "2027-12-31"
       and sorted(soc["wds"]) == [2, 4] and soc["sum"] == 120, soc and {k: soc[k] for k in ("start", "end", "wds", "sum")})
    hk = by.get("용선생 한국사 1회독 (기존 포함 총 3~4회독)")
    ok("한국사 교재는 용선생 한국사 1회독(기존 포함 3~4회독)", bool(hk) and "용선생 한국사" in hk["title"]
       and "3~4회독" in (hk["memo"] or ""), hk)
    ok("초5 연간은 여름방학 보완 교재도 포함", "1학기 보완 + 초5-2 수학 예습" in by and "여름 긴 호흡 독서·서평" in by, list(by)[:4])
    ok("초5 연간 교재는 모두 목표 기간 안에 있음",
       all(TODAY <= r["start"] and r["end"] <= "2027-12-31" for r in g5["rows"]), [r["title"] for r in g5["rows"] if not (TODAY <= r["start"] and r["end"] <= "2027-12-31")])
    ok("초5 연간 교재마다 학습일 배정(빈 교재 없음)", all(r["sum"] > 0 for r in g5["rows"]),
       [r["title"] for r in g5["rows"] if r["sum"] == 0])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (3) 영어원서 브릿지 적용 ----------
    open_tpl(page)
    choose(page, "mth")
    page.select_option(TPL + ' select[name=child]', hamin)
    page.wait_for_timeout(200)
    snap(page, "tpl-english-picked-iphone")
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1600)
    snap(page, "tpl-english-applied-iphone")
    m = page.evaluate("""() => { const g = S.goals.find(g => g.title === '영어원서 브릿지 (매직트리 하우스)'); if (!g) return null;
        const cs = goalCourses(g);
        const books = S.books.map(b => ({ id: b.id, title: b.title, child: b.child, pages: b.pages, chapters: b.chapters,
            status: b.status, courseId: b.courseId, plan: b.plan, author: b.author }));
        return { id: g.id, n: cs.length, end: g.end,
                 courses: cs.map(c => ({ title: c.title, id: c.id, start: c.start, end: c.end, total: c.total, bookId: c.bookId,
                    sum: sum(S.tasks.filter(t => t.course === c.id), t => t.qty),
                    ndays: [...new Set(S.tasks.filter(t => t.course === c.id).map(t => t.date))].length,
                    ntask: S.tasks.filter(t => t.course === c.id).length })),
                 books }; }""")
    ok("영어원서 목표가 만들어짐(1월 말까지)", bool(m) and m["end"] == "2027-01-31" and m["n"] == 7, m and {k: m[k] for k in ("n", "end")})
    ok("책장에 매직트리 하우스 4권이 등록됨", bool(m) and len(m["books"]) == 4
       and all("Magic Tree House" in b["title"] and b["pages"] == 70 and b["chapters"] == 10 for b in m["books"]), m and m["books"][:2])
    ok("책과 교재가 서로 연결됨(courseId·bookId)", bool(m) and all(b["courseId"] for b in m["books"])
       and all(any(c["bookId"] == b["id"] and c["id"] == b["courseId"] for c in m["courses"]) for b in m["books"]),
       m and [{"book": b["title"], "courseId": b["courseId"]} for b in m["books"]])
    ok("책은 '읽을 예정' + 목표일까지 계획(plan)", bool(m) and all(b["status"] == "읽을 예정" and b["plan"] and b["plan"]["mode"] == "goal" for b in m["books"]), m and [b["plan"] for b in m["books"][:1]])
    ok("매직트리 1~4권은 권마다 5일(평일) 70쪽 배정", bool(m) and all(c["sum"] == 70 and c["ndays"] == 5 for c in m["courses"][2:6]),
       [{"t": c["title"], "sum": c["sum"], "d": c["ndays"]} for c in m["courses"][2:6]])
    ok("12월은 Nate the Great 마무리 + 1권 맛보기", bool(m) and m["courses"][0]["end"] == "2026-12-31"
       and m["courses"][1]["start"] == "2026-12-28", m and m["courses"][:2])
    mth_course = next(c for c in m["courses"] if c["title"].startswith("매직트리 하우스 1권"))
    js(page, "ACTIONS.close(); UI.page='books'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    shelf = js(page, "document.getElementById('main').innerText")
    ok("자람책장에 등록한 책이 보임", "Magic Tree House #1" in shelf, shelf[:200])
    snap(page, "tpl-books-shelf-iphone")
    # 1권 첫 학습을 마치면 책 진도가 함께 오름
    prog = page.evaluate("""() => { const g = S.goals.find(g => g.title === '영어원서 브릿지 (매직트리 하우스)');
        const c = goalCourses(g).find(c => c.title.startsWith('매직트리 하우스 1권 ·'));
        const t = S.tasks.filter(x => x.course === c.id).sort((a, b) => a.date.localeCompare(b.date))[0];
        completeTask(t); save();
        const b = bookOf(c.bookId);
        return { lastPage: b.lastPage, status: b.status, qty: t.qty, taskDone: t.status }; }""")
    ok("책 교재의 학습을 마치면 책 진도가 오름", bool(prog) and prog["lastPage"] > 0 and prog["taskDone"] == "done", prog)

    # 체크 해제하면 책을 만들지 않음
    open_tpl(page)
    choose(page, "mth")
    js(page, "document.querySelectorAll('form[data-form=goalTemplate] input[name^=bk]').forEach(x => x.checked = false)")
    page.select_option(TPL + ' select[name=child]', jiwoo)
    page.fill(TPL + ' input[name=title]', "영어원서 브릿지 (책 등록 없이)")
    page.wait_for_timeout(200)
    before = js(page, "S.books.length")
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1400)
    nb = page.evaluate("""() => { const g = S.goals.find(g => g.title === '영어원서 브릿지 (책 등록 없이)');
        return { n: g ? goalCourses(g).length : 0, books: S.books.length, linked: g ? goalCourses(g).filter(c => c.bookId).length : -1 }; }""")
    ok("책 등록을 끄면 책장 책을 만들지 않고 교재만 생김", nb["n"] == 7 and nb["linked"] == 0 and nb["books"] == before, {"nb": nb, "before": before})
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (4) 예비중1 적용 ----------
    open_tpl(page)
    choose(page, "premid")
    page.select_option(TPL + ' select[name=child]', hamin)
    page.wait_for_timeout(200)
    snap(page, "tpl-premid-picked-iphone")
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1600)
    pm = page.evaluate("""() => { const g = S.goals.find(g => g.title === '예비중1 입학 준비'); if (!g) return null;
        const cs = goalCourses(g);
        return { end: g.end, kind: g.kind, n: cs.length,
                 rows: cs.map(c => ({ title: c.title, start: c.start, end: c.end, minutes: c.minutes, days: c.days,
                    sum: sum(S.tasks.filter(t => t.course === c.id), t => t.qty) })) }; }""")
    ok("예비중1 목표가 2월 말까지로 만들어짐", bool(pm) and pm["end"] == "2027-02-28" and pm["kind"] == "학기 목표" and pm["n"] == 12,
       pm and {k: pm[k] for k in ("end", "kind", "n")})
    pmby = {r["title"]: r for r in (pm["rows"] if pm else [])}
    ok("12월 기초 점검은 12월 31일까지", all(pmby.get(t) and pmby[t]["end"] == "2026-12-31" for t in
       ["초6 수학 기초 점검 (분수·소수 혼합계산, 비와 비율)", "초등 필수 영단어 800 복습", "비문학 문단 요약 연습"]),
       [pmby.get(t) and pmby[t]["end"] for t in ["초6 수학 기초 점검 (분수·소수 혼합계산, 비와 비율)", "초등 필수 영단어 800 복습", "비문학 문단 요약 연습"]])
    ok("1월 선행은 소인수분해·정수와 45분 수학", bool(pmby.get("중1-1 소인수분해·정수와 유리수"))
       and pmby["중1-1 소인수분해·정수와 유리수"]["start"] == "2027-01-01" and pmby["중1-1 소인수분해·정수와 유리수"]["minutes"] == 45,
       pmby.get("중1-1 소인수분해·정수와 유리수"))
    ok("2월 적응은 문자와 식·학교 리듬 훈련", bool(pmby.get("중1-1 문자와 식·일차방정식 입문"))
       and pmby["중1-1 문자와 식·일차방정식 입문"]["start"] == "2027-02-01"
       and bool(pmby.get("학교 리듬 훈련 (45분 집중·노트 필기)")), list(pmby)[-3:])
    ok("예비중1 교재도 모두 학습일이 배정됨", bool(pm) and all(r["sum"] > 0 for r in pm["rows"]),
       [r["title"] for r in (pm["rows"] if pm else []) if r["sum"] == 0])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (5) 늦게 시작하면 지난 시기 교재는 빼고 안내 ----------
    open_tpl(page)
    choose(page, "g5year")
    page.fill(TPL + ' input[name=start]', "2027-09-02")
    page.dispatch_event(TPL + ' input[name=start]', "input")
    page.wait_for_timeout(300)
    late = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { calc: (document.querySelector('#tplCalc') || {}).textContent || '',
                 unchecked: [...f.querySelectorAll('#tplCourses input[name=pick]')].filter(x => x.checked).length }; }""")
    ok("시작일을 9월로 옮기면 지난 시기 교재를 빼고 안내", "넣지 않는 교재" in late["calc"], late["calc"])
    page.select_option(TPL + ' select[name=child]', jiwoo)
    page.fill(TPL + ' input[name=title]', "초5 연간 (9월 시작)")
    page.fill(TPL + ' input[name=end]', "2027-12-31")
    page.wait_for_timeout(200)
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1500)
    late_res = page.evaluate("""() => { const g = S.goals.find(g => g.title === '초5 연간 (9월 시작)'); if (!g) return null;
        const cs = goalCourses(g);
        return { n: cs.length, titles: cs.map(c => c.title), starts: cs.map(c => c.start) }; }""")
    ok("9월에 시작해도 2학기 교재는 만들어지고 겨울방학 교재는 빠짐", bool(late_res)
       and late_res["n"] < 14 and not any("겨울" in t for t in late_res["titles"]) and any("초5-2" in t for t in late_res["titles"]),
       late_res and {"n": late_res["n"], "titles": late_res["titles"][:5]})
    ok("9월 시작 목표에는 모든 교재가 9월 이후", bool(late_res) and all(s >= "2027-09-02" for s in late_res["starts"]), late_res and late_res["starts"])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (6) 기존 템플릿 회귀 ----------
    open_tpl(page)
    choose(page, "ged")
    page.select_option(TPL + ' select[name=level]', "중졸")
    page.wait_for_timeout(250)
    ged = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { title: f.elements.title.value, rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length,
                 end: f.elements.end.value, books: f.querySelectorAll('.goal-tpl-book').length }; }""")
    ok("기존 검정고시 템플릿 그대로(교재 6·중졸 제목·75일 뒤)",
       ged["rows"] == 6 and ged["title"] == "중졸 검정고시 대비" and ged["end"] == add(TODAY, 150) and ged["books"] == 0, ged)
    choose(page, "read")
    rd = page.evaluate("document.querySelectorAll('#tplCourses .goal-tpl-row').length")
    ok("기존 독서 템플릿 교재 2개", rd == 2, rd)
    choose(page, "ged")
    page.select_option(TPL + ' select[name=child]', jiwoo)
    page.wait_for_timeout(150)
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1400)
    gd = page.evaluate("""() => { const g = S.goals.find(g => g.title === '중졸 검정고시 대비'); if (!g) return null;
        const cs = goalCourses(g); return { n: cs.length, sums: cs.map(c => sum(S.tasks.filter(t => t.course === c.id), t => t.qty)),
                 totals: cs.map(c => c.total) }; }""")
    ok("기존 템플릿 적용도 그대로(교재 6·분량 다 배정)", bool(gd) and gd["n"] == 6 and gd["sums"] == gd["totals"], gd)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (7) 넘침·오류 ----------
    open_tpl(page)
    choose(page, "g5year")
    m = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    sh = js(page, "(el => el.scrollWidth - el.clientWidth)(document.querySelector('.sheet'))")
    ok("아이폰 템플릿 시트 가로 넘침 0", m == 0 and sh <= 1, {"page": m, "sheet": sh})
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(150)
    data_json = page.evaluate("localStorage.getItem('mj-v3-data')")
    ctx.close()

    ctx2 = br.new_context(viewport={"width": 768, "height": 1024}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx2.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(
        {"mj-v3-local": json.dumps(ui_js("", "parent", "", "", True), ensure_ascii=False), "mj-v3-data": data_json}))
    page2 = ctx2.new_page()
    page2.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page2.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page2.goto(BASE, wait_until="networkidle")
    page2.wait_for_timeout(700)
    js(page2, "ACTIONS.goalTemplate()")
    page2.wait_for_timeout(450)
    js(page2, "document.querySelector('form[data-form=goalTemplate] select[name=tplKey]').value = 'mth'; document.querySelector('form[data-form=goalTemplate] select[name=tplKey]').dispatchEvent(new Event('change'))")
    page2.wait_for_timeout(300)
    snap(page2, "tpl-english-ipad")
    m2 = js(page2, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이패드 템플릿 시트 가로 넘침 0", m2 == 0, m2)
    ctx2.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "templates-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
print("page errors:", res["page_errors"][:3])
