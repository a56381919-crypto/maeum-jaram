"""4순위 점검 — 학습 평가 및 복습.
로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.

  (1) 아이 채점 요청 → 부모 채점 대기 배지·목록 → 채점 완료 상태
  (2) 정답 수 / 전체 문제 수 입력과 정답률 자동 계산
  (3) 시험 결과(단원평가·모의고사·검정고시·한능검·영어 기출) 기록·조회·목표 연결
  (4) 오답 번호·오답 사진(사진 보관함 p: 참조)
  (5) 부모 피드백 작성·수정, 아이 화면에서 결과·오답·피드백 조회, 교무실 기능 차단
  (6) 채점 완료 시 복습 일정 자동 배정(내일 / 1·3·7일 / 직접 지정)
  (7) 복습 완료 상태·완료 시각·복습 메모, 채점·시험이력의 복습 완료 표시
  + 기존 1~3순위 회귀(PIN·원터치 완료·교육과정 검색·목표·책장·백업) · 예전 데이터 호환 · 기기 병합

사용: python3 tools/qa_exam.py
결과: screenshots/exams-report.json
"""
import base64, json, os, copy, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
PORT = 8143
BASE = "http://127.0.0.1:%d/" % PORT
CODE = "MJ-QA-EXAM"

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra)[:300] if not cond else ""))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


def wd(s):
    return (dt.date.fromisoformat(s).weekday() + 1) % 7


STORE = {}
PHOTOS = {}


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

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAFElEQVR4nGP8z4APMOGVHbHSAEEsAROxAn+E"
    "wpcAAAAASUVORK5CYII=")
PHOTO_PATH = os.path.join(HERE, ".tmp", "qa-exam-photo.png")
os.makedirs(os.path.dirname(PHOTO_PATH), exist_ok=True)
open(PHOTO_PATH, "wb").write(PNG)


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
    page.wait_for_timeout(110)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def snap_text(page, name, needle):
    """화면 아래쪽 새 영역(채점 기록·시험 결과·나의 채점 결과)을 화면 안으로 올려 담는다"""
    page.evaluate("document.getElementById('toast').hidden = true")
    page.evaluate("""(needle) => { const sec = [...document.querySelectorAll('section.section')].find(s => s.innerText.includes(needle));
        if (sec) window.scrollTo(0, sec.getBoundingClientRect().top + window.scrollY - 84); }""", needle)
    page.wait_for_timeout(220)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def js(page, s, *args):
    return page.evaluate(s, *args)


def txt(page):
    return page.evaluate("document.getElementById('main').innerText")


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def fill_all_days(page, form="course"):
    for v in range(7):
        sel = 'form[data-form="%s"] input[name="days"][value="%d"]' % (form, v)
        if not page.is_checked(sel):
            page.check(sel)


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
    ok("새 가족 데이터에는 시험 결과와 채점 기록이 비어 있음",
       js(page, "Array.isArray(S.exams) && S.exams.length === 0 && S.tasks.every(t => !t.gradeStatus)"), js(page, "S.exams"))

    # ---------- 목표·교재 준비 ----------
    js(page, "ACTIONS.goalForm('')")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=goal] select[name=child]', hamin)
    page.select_option('form[data-form=goal] select[name=kind]', "학기 목표")
    page.fill('form[data-form=goal] input[name=title]', "2027 중학교 준비")
    page.fill('form[data-form=goal] input[name=start]', TODAY)
    page.fill('form[data-form=goal] input[name=end]', add(TODAY, 90))
    page.click('form[data-form=goal] [type=submit]')
    page.wait_for_timeout(800)
    gid = js(page, "S.goals[0].id")
    js(page, "ACTIONS.close(); ACTIONS.courseForm('')")
    page.wait_for_timeout(400)
    page.select_option('form[data-form=course] select[name=child]', hamin)
    page.select_option('form[data-form=course] select[name=assign]', "goal")
    page.fill('form[data-form=course] input[name=subject]', "국어")
    page.fill('form[data-form=course] input[name=title]', "중학교 국어 문제집")
    page.fill('form[data-form=course] input[name=start]', TODAY)
    page.fill('form[data-form=course] input[name=end]', add(TODAY, 30))
    page.fill('form[data-form=course] input[name=total]', "30")
    page.select_option('form[data-form=course] select[name=goalId]', gid)
    fill_all_days(page)
    page.wait_for_timeout(150)
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(800)
    course = js(page, "(() => { const c = S.courses.find(c => c.title === '중학교 국어 문제집'); return { id: c.id, goalId: c.goalId, tasks: S.tasks.filter(t => t.course === c.id).length }; })()")
    ok("목표에 연결한 교재와 학습 배정(회귀)", bool(course) and course["goalId"] == gid and course["tasks"] >= 1, course)
    today_task = js(page, "(() => { const t = S.tasks.find(t => t.course === '%s' && t.date === '%s'); return t ? t.id : ''; })()" % (course["id"], TODAY))
    ok("오늘 학습이 있는 교재", bool(today_task), today_task)

    # ---------- (1) 아이가 채점 요청 ----------
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; saveLocalOnly(); render({keepScroll:false})" % hamin)
    page.wait_for_timeout(500)
    rows = js(page, "document.querySelectorAll('.study-row').length")
    ok("아이 오늘의 학습에 학습 줄", rows >= 1, rows)
    page.click('.study-row .tick')
    page.wait_for_timeout(500)
    ok("체크 한 번으로 완료(회귀)", js(page, "S.tasks.find(t => t.id === '%s').status" % today_task) == "done")
    askbtn = js(page, "!!document.querySelector('.study-row [data-a=gradeAsk]')")
    ok("완료한 학습 줄에 '채점 요청하기'", askbtn)
    page.click('.study-row [data-a=gradeAsk]')
    page.wait_for_timeout(400)
    af = js(page, """() => { const f = document.querySelector('form[data-form=gradeAsk]'); if (!f) return null;
        return { totalQ: !!f.elements.totalQ, note: !!f.elements.note, text: document.querySelector('#modal').innerText }; }""")
    ok("채점 요청 시트(전체 문제 수·남길 말)", bool(af) and af["totalQ"] and af["note"], af)
    page.fill('form[data-form=gradeAsk] input[name=totalQ]', "10")
    page.fill('form[data-form=gradeAsk] textarea[name=note]', "10문제 풀었어요")
    page.click('form[data-form=gradeAsk] [type=submit]')
    page.wait_for_timeout(700)
    req = js(page, """(id) => { const t = S.tasks.find(t => t.id === id);
        const r = S.requests.filter(r => r.taskId === id);
        return { grade: t.gradeStatus, at: t.gradeReqAt, totalQ: t.totalQ, requests: r.length,
                 kind: r[0] && r[0].kind, text: r[0] && r[0].text, closed: r[0] && r[0].closed,
                 chip: document.querySelector('.study-row').innerText }; }""", today_task)
    ok("채점 요청이 저장됨(상태·전체 문제 수)", req["grade"] == "requested" and req["at"] > 0 and req["totalQ"] == 10, req)
    ok("자람교무실 요청 목록에 '채점 요청'으로 남음", req["requests"] == 1 and req["kind"] == "채점 요청" and req["text"] == "10문제 풀었어요" and req["closed"] is False, req)
    ok("아이 학습 줄에 '채점 요청됨' 표시", "채점 요청됨" in req["chip"], req["chip"][:120])
    snap_text(page, "exam-child-request-iphone", "오늘의 학습")
    blocked_grade = page.evaluate("""(id) => { ACTIONS.close(); const before = S.tasks.find(t => t.id === id).gradeStatus;
        ACTIONS.gradeForm(id); return { open: document.querySelector('#modal').open,
          toast: document.getElementById('toast').textContent, grade: S.tasks.find(t => t.id === id).gradeStatus, before }; }""", today_task)
    ok("아이 화면에서는 채점하기가 열리지 않음", (not blocked_grade["open"]) and "부모님" in blocked_grade["toast"], blocked_grade)
    ok("아이가 채점을 시도해도 상태는 그대로", blocked_grade["grade"] == blocked_grade["before"], blocked_grade)
    js(page, "ACTIONS.record('%s')" % today_task)
    page.wait_for_timeout(400)
    rqsheet = js(page, """() => ({ text: document.querySelector('#modal').innerText,
        ask: document.querySelectorAll('#modal [data-a=gradeAsk]').length }) """)
    ok("채점을 요청한 학습 상세는 '채점 요청됨'으로 보임", "채점 요청됨" in rqsheet["text"] and rqsheet["ask"] == 0, rqsheet)
    js(page, "ACTIONS.close(); ACTIONS.gradeResult('%s')" % today_task)
    page.wait_for_timeout(400)
    ok("채점 전에 결과를 열면 안내만", "아직 채점 전이에요" in sheet(page), sheet(page)[:120])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (1-2) 부모: 채점 대기 배지·목록 ----------
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; saveLocalOnly(); render({keepScroll:false})")
    page.wait_for_timeout(500)
    home = js(page, """() => ({ summary: [...document.querySelectorAll('.dash-summary > div')].map(d => d.innerText.replace(/\\n/g, ' ')),
        text: document.getElementById('main').innerText,
        waiting: document.querySelectorAll('[data-a=gradeForm]').length,
        chip: [...document.querySelectorAll('.chip')].map(c => c.textContent).filter(t => t.includes('채점')) })""")
    ok("부모 홈 요약에 '채점 대기 1'", any("채점 대기 1" in s for s in home["summary"]), home["summary"])
    ok("부모 홈에 '채점을 기다리는 학습 1' 목록", "채점을 기다리는 학습 1" in home["text"] and home["waiting"] >= 1, home["text"][:200])
    ok("부모 홈에 '채점 요청됨' 배지", "채점 요청됨" in home["text"], home["chip"])
    snap(page, "exam-parent-waiting-iphone")

    # ---------- (2)(4)(5)(6) 부모 채점 ----------
    js(page, "document.querySelector('[data-a=gradeForm]').click()")
    page.wait_for_timeout(450)
    gf = js(page, """() => { const f = document.querySelector('form[data-form=grade]'); if (!f) return null;
        return { correct: !!f.elements.correct, totalQ: !!f.elements.totalQ, wrong: !!f.elements.wrongNums,
                 photo: !!f.elements.photo, feedback: !!f.elements.feedback,
                 when: [...f.elements.reviewWhen.options].map(o => o.value),
                 mode: [...f.elements.reviewMode.options].map(o => o.value),
                 text: document.querySelector('#modal').innerText }; }""")
    ok("채점 시트에 정답·전체·오답 번호·오답 사진·피드백", bool(gf) and all(gf[k] for k in ("correct", "totalQ", "wrong", "photo", "feedback")), gf)
    ok("복습 배정 3가지·방식 3가지", bool(gf) and gf["when"] == ["auto", "always", "none"] and gf["mode"] == ["tomorrow", "spaced", "custom"], gf)
    snap(page, "exam-grade-form-iphone")
    page.fill('form[data-form=grade] input[name=correct]', "7")
    page.fill('form[data-form=grade] input[name=totalQ]', "10")
    page.wait_for_timeout(250)
    ok("정답률 자동 계산 미리보기(70%)", "정답률 70%" in js(page, "document.querySelector('#gradePct').textContent"),
       js(page, "document.querySelector('#gradePct').textContent"))
    page.fill('form[data-form=grade] input[name=wrongNums]', "3,7,12")
    page.set_input_files('form[data-form=grade] input[name=photo]', PHOTO_PATH)
    page.fill('form[data-form=grade] textarea[name=feedback]', "3번은 다시 확인해 보자. 나머지는 아주 잘했어!")
    page.wait_for_timeout(200)
    page.click('form[data-form=grade] [type=submit]')
    page.wait_for_timeout(1000)
    gr = js(page, """(id) => { const t = S.tasks.find(t => t.id === id);
        const rv = reviewState('grade', id);
        return { grade: t.gradeStatus, correct: t.correct, totalQ: t.totalQ, wrong: t.wrongNums, feedback: t.feedback,
                 gradedAt: t.gradedAt, pct: gradePct(t), photo: t.gradePhoto, memPhoto: (PHOTO_MEM.get(String(t.gradePhoto).slice(2)) || '').slice(0, 22),
                 plan: t.reviewPlan, reviews: rv.list.map(x => ({ id: x.id, date: x.date, label: x.label, nums: x.reviewNums, of: x.reviewOf, personal: x.personal, status: x.status })),
                 requests: S.requests.filter(r => r.taskId === id).map(r => ({ closed: r.closed, reply: r.reply })) }; }""", today_task)
    ok("채점 완료 저장(정답 7/전체 10·70%)", gr["grade"] == "done" and gr["correct"] == 7 and gr["totalQ"] == 10 and gr["pct"] == 70, gr)
    ok("오답 번호 정리 저장", gr["wrong"] == "3, 7, 12", gr["wrong"])
    ok("부모 피드백 저장", "다시 확인" in gr["feedback"], gr["feedback"])
    ok("채점일 저장", gr["gradedAt"] == TODAY, gr["gradedAt"])
    ok("오답 사진이 사진 보관함(p: 참조)에 저장", str(gr["photo"]).startswith("p:") and gr["memPhoto"].startswith("data:image"), gr)
    ok("채점 요청이 답과 함께 닫힘", len(gr["requests"]) == 1 and gr["requests"][0]["closed"] and "다시 확인" in gr["requests"][0]["reply"], gr["requests"])
    ok("복습 3일이 1·3·7일 간격으로 자동 배정", len(gr["reviews"]) == 3 and [x["date"] for x in gr["reviews"]] == [add(TODAY, 1), add(TODAY, 3), add(TODAY, 7)], gr["reviews"])
    ok("복습 학습에 원본 교재명·오답 번호", all("중학교 국어 문제집" in x["label"] and x["nums"] == "3, 7, 12" for x in gr["reviews"]), gr["reviews"])
    ok("복습 학습은 개인 학습으로 오늘의 학습·시간표에 붙음", all(x["personal"] == 1 and x["of"] == "grade:" + today_task for x in gr["reviews"]), gr["reviews"])
    ok("복습 계획이 채점 기록에 저장", gr["plan"] and gr["plan"]["mode"] == "spaced" and gr["plan"]["when"] == "auto" and len(gr["plan"]["dates"]) == 3, gr["plan"])
    rv_ids = [x["id"] for x in gr["reviews"]]

    home2 = js(page, """() => ({ text: document.getElementById('main').innerText,
        summary: [...document.querySelectorAll('.dash-summary > div')].map(d => d.innerText.replace(/\\n/g, ' ')) })""")
    ok("채점 뒤 대기 목록이 사라짐", "채점을 기다리는 학습" not in home2["text"] and any("채점 대기 0" in s for s in home2["summary"]), home2["summary"])
    ok("부모 오늘 학습 줄에 '채점 70%' 배지", "채점 70%" in home2["text"], home2["text"][:300])
    snap_text(page, "exam-parent-graded-iphone", "아이들이 오늘 하는 학습")

    js(page, "ACTIONS.gradeResult('%s')" % today_task)
    page.wait_for_timeout(450)
    rs = sheet(page)
    ok("채점 결과 시트에 정답률·오답·피드백", "7 / 10 · 70%" in rs and "3, 7, 12" in rs and "다시 확인" in rs, rs[:260])
    ok("채점 결과 시트에 복습 일정", "복습" in rs and "0/3" in rs, rs[-200:])
    snap(page, "exam-grade-result-iphone")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- (6-2) 아이의 복습 일정 확인 ----------
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=2; UI.view='day'; UI.day='%s'; saveLocalOnly(); render({keepScroll:false})" % (hamin, add(TODAY, 1)))
    page.wait_for_timeout(500)
    day_txt = txt(page)
    ok("아이 시간표(내일)에 복습 학습", "복습 · 중학교 국어 문제집" in day_txt and "오답 3, 7, 12" in day_txt, day_txt[:260])
    snap(page, "exam-child-review-timetable-iphone")
    js(page, "UI.tab=0; UI.day='%s'; render({keepScroll:false})" % TODAY)
    page.wait_for_timeout(450)
    ok("오늘의 학습에는 아직 내일 복습이 없음", "복습 · 중학교 국어 문제집" not in txt(page), txt(page)[:160])

    # ---------- (7) 복습 완료 기록 ----------
    js(page, "ACTIONS.record('%s')" % rv_ids[0])
    page.wait_for_timeout(450)
    rf = js(page, """() => { const f = document.querySelector('form[data-form=review]'); if (!f) return null;
        return { done: !!f.elements.done, memo: !!f.elements.memo, title: document.querySelector('#sheetTitle').textContent,
                 text: document.querySelector('#modal').innerText }; }""")
    ok("복습 완료 기록 시트(상태·메모)", bool(rf) and rf["done"] and rf["memo"] and rf["title"] == "복습 완료 기록", rf)
    page.select_option('form[data-form=review] select[name=done]', "1")
    page.fill('form[data-form=review] textarea[name=memo]', "3번 문제를 다시 풀었어요")
    page.click('form[data-form=review] [type=submit]')
    page.wait_for_timeout(800)
    rd = js(page, """(id) => { const t = S.tasks.find(t => t.id === id); const rv = reviewState('grade', '%s');
        return { status: t.status, done: t.reviewDone, at: t.reviewAt, memo: t.reviewMemo, st: rv }; }""" % today_task, rv_ids[0])
    ok("복습 완료 상태·완료 시각·메모 기록", rd["status"] == "done" and rd["done"] == 1 and len(rd["at"]) >= 16 and "다시 풀었어요" in rd["memo"], rd)
    ok("채점 이력에서 복습 1/3 완료", rd["st"]["done"] == 1 and rd["st"]["n"] == 3, rd["st"])
    js(page, "ACTIONS.gradeResult('%s')" % today_task)
    page.wait_for_timeout(400)
    ok("결과 시트에 복습 완료 시각·메모", "복습 완료" in sheet(page) and "3번 문제를 다시 풀었어요" in sheet(page), sheet(page)[-200:])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # 원터치로 복습 완료/취소
    js(page, "ACTIONS.toggleDone('%s')" % rv_ids[1])
    page.wait_for_timeout(450)
    t1 = js(page, "(id) => { const t = S.tasks.find(t => t.id === id); return { done: t.reviewDone, at: t.reviewAt, status: t.status }; }", rv_ids[1])
    ok("복습도 체크 한 번으로 완료(완료 시각)", t1["done"] == 1 and len(t1["at"]) >= 16 and t1["status"] == "done", t1)
    js(page, "ACTIONS.toggleDone('%s')" % rv_ids[1])
    page.wait_for_timeout(400)
    t2 = js(page, "(id) => { const t = S.tasks.find(t => t.id === id); return { done: t.reviewDone, at: t.reviewAt, status: t.status }; }", rv_ids[1])
    ok("복습 완료를 취소하면 되돌아감", t2["done"] == 0 and t2["at"] == "" and t2["status"] == "todo", t2)
    js(page, "ACTIONS.toggleDone('%s')" % rv_ids[1])
    page.wait_for_timeout(300)
    js(page, "ACTIONS.toggleDone('%s')" % rv_ids[2])
    page.wait_for_timeout(450)
    allrv = js(page, "(id) => reviewState('grade', id)", today_task)
    ok("복습 3일을 모두 마치면 '복습 완료'", allrv["all"] is True and allrv["done"] == 3, allrv)

    # ---------- (3)(4)(5) 시험 결과 ----------
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=3; UI.growQuery=''; saveLocalOnly(); render({keepScroll:false})")
    page.wait_for_timeout(400)
    # 6순위: 채점·시험 기록은 성장기록 안 '채점 · 시험' 보기로 모였다
    js(page, "ACTIONS.gView('marks')")
    page.wait_for_timeout(400)
    gv = js(page, """() => ({ text: document.getElementById('main').innerText,
        add: !!document.querySelector('[data-a=examForm]'),
        graded: document.querySelectorAll('[data-a=gradeResult]').length })""")
    ok("성장기록에 '채점 기록 1'", "채점 기록 1" in gv["text"], gv["text"][:400])
    ok("성장기록에 '시험 결과 0'과 '+ 시험 결과'", "시험 결과 0" in gv["text"] and gv["add"], gv["text"][:400])
    ok("채점 기록 줄에 정답률·오답·복습 완료", "정답 7/10" in gv["text"] and "70%" in gv["text"] and "복습 완료" in gv["text"], gv["text"][:500])
    snap_text(page, "exam-growth-graded-iphone", "채점 기록")

    js(page, "document.querySelector('[data-a=examForm]').click()")
    page.wait_for_timeout(450)
    ef = js(page, """() => { const f = document.querySelector('form[data-form=exam]'); if (!f) return null;
        return { child: !!f.elements.child, kind: !!f.elements.kind, title: !!f.elements.title, date: !!f.elements.date,
                 subject: !!f.elements.subject, goal: !!f.elements.goalId, mode: !!f.elements.mode,
                 correct: !!f.elements.correct, totalQ: !!f.elements.totalQ, score: !!f.elements.score, max: !!f.elements.scoreMax,
                 wrong: !!f.elements.wrongNums, photo: !!f.elements.photo, feedback: !!f.elements.feedback, memo: !!f.elements.memo,
                 kinds: [...f.elements.kind.options].map(o => o.value), text: document.querySelector('#modal').innerText }; }""")
    ok("시험 결과 폼(시험명·날짜·아이·과목·목표·점수)", bool(ef) and all(ef[k] for k in ("child", "kind", "title", "date", "subject", "goal", "mode", "correct", "totalQ", "wrong", "photo", "feedback", "memo")), ef)
    ok("시험 구분 6가지", bool(ef) and ef["kinds"] == ["단원평가", "모의고사", "검정고시", "한능검", "영어 기출", "기타"], ef and ef["kinds"])
    snap(page, "exam-form-iphone")
    page.select_option('form[data-form=exam] select[name=child]', hamin)
    page.wait_for_timeout(200)
    page.select_option('form[data-form=exam] select[name=goalId]', gid)
    page.select_option('form[data-form=exam] select[name=kind]', "모의고사")
    page.fill('form[data-form=exam] input[name=title]', "12월 모의고사")
    page.fill('form[data-form=exam] input[name=date]', TODAY)
    page.fill('form[data-form=exam] input[name=subject]', "수학")
    page.fill('form[data-form=exam] input[name=correct]', "18")
    page.fill('form[data-form=exam] input[name=totalQ]', "25")
    page.wait_for_timeout(200)
    ok("시험 정답률 미리보기(72%)", "정답률 72%" in js(page, "document.querySelector('#examPct').textContent"),
       js(page, "document.querySelector('#examPct').textContent"))
    page.fill('form[data-form=exam] input[name=wrongNums]', "2,9,15")
    page.set_input_files('form[data-form=exam] input[name=photo]', PHOTO_PATH)
    page.fill('form[data-form=exam] textarea[name=feedback]', "계산 실수를 줄이면 더 좋아질 거예요")
    page.fill('form[data-form=exam] textarea[name=memo]', "시간이 모자라 마지막 2문제를 못 읽음")
    page.select_option('form[data-form=exam] select[name=reviewWhen]', "always")
    page.select_option('form[data-form=exam] select[name=reviewMode]', "tomorrow")
    page.click('form[data-form=exam] [type=submit]')
    page.wait_for_timeout(1000)
    ex = js(page, """() => { const e = S.exams[0]; if (!e) return null; const rv = reviewState('exam', e.id);
        return { id: e.id, child: e.child, kind: e.kind, title: e.title, date: e.date, subject: e.subject, goalId: e.goalId,
                 mode: e.mode, correct: e.correct, totalQ: e.totalQ, wrong: e.wrongNums, photo: e.photo,
                 feedback: e.feedback, memo: e.memo, pct: examPct(e), scoreText: examScoreText(e),
                 plan: e.reviewPlan, reviews: rv.list.map(x => ({ id: x.id, date: x.date, label: x.label, of: x.reviewOf, nums: x.reviewNums })),
                 sheet: document.querySelector('#modal').innerText }; }""")
    ok("시험 결과 저장(구분·과목·목표 연결)", bool(ex) and ex["kind"] == "모의고사" and ex["subject"] == "수학" and ex["goalId"] == gid and ex["child"] == hamin, ex)
    ok("시험 정답 수·정답률 72%", bool(ex) and ex["correct"] == 18 and ex["totalQ"] == 25 and ex["pct"] == 72, ex and ex["pct"])
    ok("시험 오답 번호·오답 사진", bool(ex) and ex["wrong"] == "2, 9, 15" and str(ex["photo"]).startswith("p:"), ex and {k: ex[k] for k in ("wrong", "photo")})
    ok("시험 부모 피드백·메모", bool(ex) and "계산 실수" in ex["feedback"] and "시간이 모자라" in ex["memo"], ex)
    ok("시험도 복습 자동 배정(항상·내일 1회)", bool(ex) and len(ex["reviews"]) == 1 and ex["reviews"][0]["date"] == add(TODAY, 1) and "12월 모의고사" in ex["reviews"][0]["label"], ex and ex["reviews"])
    ok("복습이 시험 결과를 가리킴", bool(ex) and ex["reviews"][0]["of"] == "exam:" + ex["id"], ex and ex["reviews"])
    ok("저장 뒤 시험 결과 상세가 열림", bool(ex) and "18 / 25" in ex["sheet"] and "72%" in ex["sheet"] and "오답 번호" in ex["sheet"], ex and ex["sheet"][:220])
    snap(page, "exam-detail-iphone")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    # 사진 보관함을 비운 뒤 시트를 열어도 오답 사진을 불러오는지
    js(page, "PHOTO_MEM.clear()")
    js(page, "ACTIONS.examDetail('%s')" % ex["id"])
    page.wait_for_timeout(900)
    ok("시트를 열면 사진 보관함에서 오답 사진을 불러옴",
       str(js(page, "(document.querySelector('#modal img[alt=\"오답 사진\"]') || {}).src || ''")).startswith("data:image"))
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # 시험 결과 고치기 (점수 방식으로)
    js(page, "ACTIONS.examForm('%s')" % ex["id"])
    page.wait_for_timeout(450)
    ed0 = js(page, """() => { const f = document.querySelector('form[data-form=exam]'); return { title: f.elements.title.value,
        mode: f.elements.mode.value, correct: f.elements.correct.value, totalQ: f.elements.totalQ.value }; }""")
    ok("시험 결과 고치기 폼이 기존 값으로 열림", ed0["title"] == "12월 모의고사" and ed0["mode"] == "count" and ed0["correct"] == "18", ed0)
    page.fill('form[data-form=exam] input[name=title]', "12월 모의고사 (채점표)")
    page.select_option('form[data-form=exam] select[name=mode]', "score")
    page.wait_for_timeout(200)
    boxvis = js(page, """() => ({ score: document.querySelector('#scoreBox').style.display, count: document.querySelector('#countBox').style.display })""")
    ok("점수 방식을 고르면 점수/만점 칸으로 바뀜", boxvis["score"] != "none" and boxvis["count"] == "none", boxvis)
    page.fill('form[data-form=exam] input[name=score]', "85")
    page.fill('form[data-form=exam] input[name=scoreMax]', "100")
    page.wait_for_timeout(200)
    ok("점수 방식 정답률 미리보기(85%)", "85%" in js(page, "document.querySelector('#examPct').textContent"),
       js(page, "document.querySelector('#examPct').textContent"))
    page.click('form[data-form=exam] [type=submit]')
    page.wait_for_timeout(900)
    ex2 = js(page, """(id) => { const e = examOf(id); const rv = reviewState('exam', id);
        return { title: e.title, mode: e.mode, score: e.score, max: e.scoreMax, pct: examPct(e), text: examScoreText(e), n: rv.n }; }""", ex["id"])
    ok("시험 결과 수정(점수 85/100·85%)", ex2["mode"] == "score" and ex2["score"] == 85 and ex2["pct"] == 85, ex2)
    ok("시험을 고쳐도 복습 일정은 중복되지 않음", ex2["n"] == 1, ex2)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # 두 번째 시험(점수 방식·복습 없음)
    js(page, "ACTIONS.examForm('')")
    page.wait_for_timeout(400)
    page.select_option('form[data-form=exam] select[name=child]', jiwoo)
    page.select_option('form[data-form=exam] select[name=kind]', "한능검")
    page.fill('form[data-form=exam] input[name=title]', "한능검 60회 기출")
    page.fill('form[data-form=exam] input[name=date]', add(TODAY, -3))
    page.fill('form[data-form=exam] input[name=subject]', "한국사")
    page.select_option('form[data-form=exam] select[name=mode]', "score")
    page.wait_for_timeout(150)
    page.fill('form[data-form=exam] input[name=score]', "92")
    page.select_option('form[data-form=exam] select[name=reviewWhen]', "none")
    page.click('form[data-form=exam] [type=submit]')
    page.wait_for_timeout(900)
    ex3 = js(page, """() => { const list = S.exams; const e = list[list.length - 1]; const rv = reviewState('exam', e.id);
        return { n: list.length, title: e.title, pct: examPct(e), reviews: rv.n, empty: (e.reviewPlan || {}).when }; }""")
    ok("점수 방식 시험 저장(92/100·92%)", ex3["n"] == 2 and ex3["pct"] == 92, ex3)
    ok("복습 '배정 안 함'이면 복습 일정이 없음", ex3["reviews"] == 0 and ex3["empty"] == "none", ex3)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # 성장기록·목표 상세에서 시험 결과
    js(page, "UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(300)
    js(page, "ACTIONS.gView('marks')")
    page.wait_for_timeout(400)
    gv2 = js(page, """() => ({ text: document.getElementById('main').innerText,
        rows: document.querySelectorAll('[data-a=examDetail]').length })""")
    ok("성장기록 '시험 결과 2'", "시험 결과 2" in gv2["text"] and gv2["rows"] == 2, gv2["text"][:300])
    ok("성장기록에 시험 점수·피드백·목표 배지", "85 / 100점 (85%)" in gv2["text"] and "계산 실수를 줄이면" in gv2["text"] and "2027 중학교 준비" in gv2["text"], gv2["text"][:600])
    snap_text(page, "exam-growth-list-iphone", "시험 결과")
    js(page, "ACTIONS.goalDetail('%s')" % gid)
    page.wait_for_timeout(450)
    gd = sheet(page)
    ok("목표 상세에 '시험 결과 1'과 점수", "시험 결과 1" in gd and "12월 모의고사" in gd and "85 / 100점 (85%)" in gd, gd[-420:])
    ok("목표 상세에서 시험 결과 추가 버튼", "+ 시험 결과" in gd, gd[-260:])
    js(page, "document.querySelector('[data-a=examGoal]').click()")
    page.wait_for_timeout(450)
    pre = js(page, """() => { const f = document.querySelector('form[data-form=exam]'); return { goal: f.elements.goalId.value, child: f.elements.child.value }; }""")
    ok("목표 상세의 '+ 시험 결과'가 목표와 아이를 미리 골라 둠", pre["goal"] == gid and pre["child"] == hamin, pre)
    snap(page, "exam-goal-detail-iphone")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # 삭제: 복습이 걸린 시험을 지우면 안 한 복습만 함께 정리
    js(page, "ACTIONS.examForm('')")
    page.wait_for_timeout(400)
    page.fill('form[data-form=exam] input[name=title]', "지울 단원평가")
    page.fill('form[data-form=exam] input[name=date]', TODAY)
    page.fill('form[data-form=exam] input[name=correct]', "5")
    page.fill('form[data-form=exam] input[name=totalQ]', "10")
    page.fill('form[data-form=exam] input[name=wrongNums]', "1,4")
    page.select_option('form[data-form=exam] select[name=reviewMode]', "custom")
    page.wait_for_timeout(200)
    page.fill('form[data-form=exam] input[name=revDate1]', add(TODAY, 2))
    page.fill('form[data-form=exam] input[name=revDate2]', add(TODAY, 5))
    page.fill('form[data-form=exam] input[name=revDate3]', "")
    page.wait_for_timeout(150)
    page.click('form[data-form=exam] [type=submit]')
    page.wait_for_timeout(900)
    ex4 = js(page, "(() => { const e = S.exams.find(e => e.title === '지울 단원평가'); return e ? { id: e.id, rv: reviewState('exam', e.id).n, dates: reviewState('exam', e.id).list.map(x => x.date) } : null; })()")
    ok("직접 지정 복습(2일·5일 뒤)", bool(ex4) and ex4["rv"] == 2 and ex4["dates"] == [add(TODAY, 2), add(TODAY, 5)], ex4)
    js(page, "ACTIONS.close(); ACTIONS.examDelete('%s')" % ex4["id"])
    page.wait_for_timeout(450)
    ok("시험 결과 삭제 확인 창", "시험 결과를 지울까요" in sheet(page) and "복습" in sheet(page), sheet(page)[:180])
    page.click('[data-a="confirmOk"]')
    page.wait_for_timeout(800)
    dele = js(page, """(id) => ({ gone: !examOf(id), exams: S.exams.length,
        left: S.tasks.filter(t => t.reviewOf === 'exam:' + id).length,
        kept: S.tasks.filter(t => t.reviewOf === 'grade:%s').length })""" % today_task, ex4["id"])
    ok("시험 결과를 지우면 목록에서 사라짐", dele["gone"] and dele["exams"] == 2, dele)
    ok("지운 시험의 복습 일정도 함께 정리(채점 복습은 유지)", dele["left"] == 0 and dele["kept"] == 3, dele)

    # ---------- 복습 배정 옵션 · 요청 시트 경로 ----------
    js(page, "ACTIONS.courseForm('')")
    page.wait_for_timeout(400)
    page.select_option('form[data-form=course] select[name=child]', hamin)
    page.select_option('form[data-form=course] select[name=assign]', "free")
    page.fill('form[data-form=course] input[name=subject]', "수학")
    page.fill('form[data-form=course] input[name=title]', "수학 익힘")
    page.fill('form[data-form=course] input[name=start]', TODAY)
    fill_all_days(page)
    page.wait_for_timeout(150)
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(800)
    t2 = js(page, "(() => { const c = S.courses.find(c => c.title === '수학 익힘'); const t = c && S.tasks.find(t => t.course === c.id && t.date === '%s'); return t ? t.id : ''; })()" % TODAY)
    ok("자유 학습 교재로 두 번째 학습 준비", bool(t2), t2)
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    js(page, "ACTIONS.toggleDone('%s'); ACTIONS.request('%s')" % (t2, t2))
    page.wait_for_timeout(450)
    page.select_option('form[data-form=request] select[name=kind]', "채점 요청")
    page.fill('form[data-form=request] textarea[name=text]', "수학도 채점해 주세요")
    page.click('form[data-form=request] [type=submit]')
    page.wait_for_timeout(700)
    rq2 = js(page, """(id) => ({ grade: S.tasks.find(t => t.id === id).gradeStatus,
        req: S.requests.filter(r => r.taskId === id).map(r => ({ kind: r.kind, text: r.text, closed: r.closed })) })""", t2)
    ok("상세 기록의 '채점 요청'도 대기 상태로 연결", rq2["grade"] == "requested" and rq2["req"] and rq2["req"][0]["kind"] == "채점 요청" and rq2["req"][0]["closed"] is False, rq2)
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    js(page, "ACTIONS.gradeForm('%s')" % t2)
    page.wait_for_timeout(400)
    page.fill('form[data-form=grade] input[name=correct]', "10")
    page.fill('form[data-form=grade] input[name=totalQ]', "10")
    page.wait_for_timeout(200)
    page.click('form[data-form=grade] [type=submit]')
    page.wait_for_timeout(800)
    nr = js(page, "(id) => ({ grade: gradePct(S.tasks.find(t => t.id === id)), wrong: S.tasks.find(t => t.id === id).wrongNums, rv: reviewState('grade', id).n })", t2)
    ok("오답이 없으면 '오답이 있을 때만'은 복습을 만들지 않음", nr["grade"] == 100 and nr["wrong"] == "" and nr["rv"] == 0, nr)
    js(page, "ACTIONS.gradeForm('%s')" % t2)
    page.wait_for_timeout(400)
    page.select_option('form[data-form=grade] select[name=reviewWhen]', "always")
    page.select_option('form[data-form=grade] select[name=reviewMode]', "tomorrow")
    page.wait_for_timeout(200)
    page.click('form[data-form=grade] [type=submit]')
    page.wait_for_timeout(800)
    ar = js(page, "(id) => { const rv = reviewState('grade', id); return { n: rv.n, dates: rv.list.map(x => x.date), when: (S.tasks.find(t => t.id === id).reviewPlan || {}).when }; }", t2)
    ok("'항상 배정'이면 오답이 없어도 내일 복습을 만듦", ar["n"] == 1 and ar["dates"] == [add(TODAY, 1)] and ar["when"] == "always", ar)
    # 아이가 오답 사진을 보는지
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    js(page, "ACTIONS.gradeResult('%s')" % today_task)
    page.wait_for_timeout(500)
    ok("아이 채점 결과에 오답 사진이 보임", js(page, "!!document.querySelector('#modal img[alt=\"오답 사진\"]')"))
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    # 인쇄물에도 시험 결과
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=3; render({keepScroll:false}); buildPrintView();")
    page.wait_for_timeout(300)
    pr = js(page, "document.getElementById('printView').innerText")
    ok("성장기록 인쇄물에 시험 결과 표", "시험 결과" in pr and "12월 모의고사" in pr and "85 / 100점 (85%)" in pr, pr[:300])

    # ---------- (5-2) 아이 화면: 결과·오답·피드백 조회, 교무실 기능 차단 ----------
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; UI.day='%s'; saveLocalOnly(); render({keepScroll:false})" % (hamin, TODAY))
    page.wait_for_timeout(500)
    ch = js(page, """() => ({ text: document.getElementById('main').innerText,
        manage: document.querySelectorAll('#main [data-a=gradeForm],#main [data-a=examForm],#main [data-a=gradeClear],#main [data-a=examDelete]').length })""")
    ok("아이 홈 '나의 채점 결과'에 정답률·오답", "나의 채점 결과" in ch["text"] and "정답 7/10 · 70%" in ch["text"] and "오답 3, 7, 12" in ch["text"], ch["text"][:500])
    ok("아이 홈에 채점·시험 관리 버튼 없음", ch["manage"] == 0, ch["manage"])
    snap_text(page, "exam-child-home-iphone", "나의 채점 결과")
    js(page, "ACTIONS.gradeResult('%s')" % today_task)
    page.wait_for_timeout(400)
    cr = sheet(page)
    ok("아이가 채점 결과·오답·부모 피드백을 봄", "7 / 10 · 70%" in cr and "3, 7, 12" in cr and "다시 확인" in cr and "복습 완료" in cr, cr[:300])
    ok("아이 결과 시트에는 고치기 버튼이 없음", "채점 기록 고치기" not in cr, cr[-160:])
    js(page, "ACTIONS.close(); ACTIONS.examDetail('%s')" % ex["id"])
    page.wait_for_timeout(400)
    ce = sheet(page)
    ok("아이가 시험 결과·피드백·복습 상태를 봄", "85 / 100점" in ce and "계산 실수" in ce and "복습" in ce, ce[:300])
    ok("아이 시험 상세에는 수정·삭제 버튼 없음", "시험 결과 고치기" not in ce and "시험 결과 삭제" not in ce, ce[-160:])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    blocked2 = page.evaluate("""() => { const out = {};
        const call = (name, id) => { ACTIONS.close(); ACTIONS[name](id); return { open: document.querySelector('#modal').open, toast: document.getElementById('toast').textContent }; };
        out.grade = call('gradeForm', '%s'); out.exam = call('examForm', ''); out.del = call('examDelete', '%s'); out.clear = call('gradeClear', '%s');
        out.exams = S.exams.length; out.gradeStatus = S.tasks.find(t => t.id === '%s').gradeStatus;
        return out; }""" % (today_task, ex["id"], today_task, today_task))
    ok("아이가 채점·시험·삭제·채점지우기를 눌러도 열리지 않음",
       (not blocked2["grade"]["open"]) and (not blocked2["exam"]["open"]) and (not blocked2["del"]["open"]) and (not blocked2["clear"]["open"]), blocked2)
    ok("차단 안내는 '부모님' 안내", "부모님" in blocked2["grade"]["toast"] and "부모님" in blocked2["exam"]["toast"], blocked2)
    ok("아이가 눌러도 시험·채점 데이터는 그대로", blocked2["exams"] == 2 and blocked2["gradeStatus"] == "done", blocked2)
    js(page, "UI.tab=3; UI.growQuery=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    cg = js(page, """() => ({ text: document.getElementById('main').innerText,
        edit: document.querySelectorAll('#main [data-a=examForm],#main [data-a=gradeForm]').length })""")
    ok("아이 '나의 성장'에 시험 결과·채점 기록", "시험 결과" in cg["text"] and "12월 모의고사" in cg["text"] and "채점 기록" in cg["text"], cg["text"][:400])
    ok("아이 성장기록에는 고치기 버튼이 없음", cg["edit"] == 0, cg["edit"])
    snap_text(page, "exam-child-growth-iphone", "시험 결과")

    # ---------- 회귀: 목표·템플릿·검색·책장·백업 ----------
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=1; UI.goalView='goal'; UI.courseQuery=''; saveLocalOnly(); render({keepScroll:false})")
    page.wait_for_timeout(450)
    ok("교육과정 목표별 보기(회귀)", "2027 중학교 준비" in txt(page) and "D-" in txt(page), txt(page)[:160])
    js(page, "ACTIONS.goalTemplate()")
    page.wait_for_timeout(400)
    tpl = js(page, "document.querySelectorAll('form[data-form=goalTemplate] #tplCourses .goal-tpl-row').length")
    ok("목표 템플릿 8종 유지(회귀)", js(page, "document.querySelectorAll('form[data-form=goalTemplate] select[name=tplKey] option').length") == 8 and tpl == 15, tpl)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    gdchk = page.evaluate("""(today) => {
      S.goals.push({ id: 'tmpg', u: 1, title: '임시 목표', child: '', kind: '기타', start: today, end: '' });
      S.exams.push({ id: 'tmpe', u: 1, child: '', title: '임시 시험', kind: '단원평가', date: today, mode: 'count', correct: 1, totalQ: 2, goalId: 'tmpg' });
      save();
      ACTIONS.goalDelete('tmpg');
      document.querySelector('[data-a=confirmOk]').click();
      const e = S.exams.find(x => x.id === 'tmpe');
      const out = { goal: !S.goals.some(g => g.id === 'tmpg'), examGoal: e ? e.goalId : 'missing' };
      removeRec('exams', 'tmpe'); save();
      return out; }""", TODAY)
    ok("목표를 지우면 시험 결과의 목표 연결도 풀림", gdchk["goal"] and gdchk["examGoal"] == "", gdchk)
    js(page, "UI.goalView='course'; UI.courseQuery=''; render({keepScroll:false})")
    page.wait_for_timeout(350)
    n_all = js(page, "document.querySelectorAll('#main article.row').length")
    page.fill('input[data-u="courseQuery"]', "국어")
    page.wait_for_timeout(600)
    n_hit = js(page, "document.querySelectorAll('#main article.row').length")
    ok("교육과정 검색 유지(회귀)", n_all >= 1 and n_hit >= 1 and n_hit <= n_all and "중학교 국어 문제집" in txt(page), {"all": n_all, "hit": n_hit})
    page.fill('input[data-u="courseQuery"]', "")
    page.wait_for_timeout(450)
    js(page, "UI.page='books'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("자람책장 화면 유지(회귀)", "자람책장" in txt(page), txt(page)[:80])
    js(page, "ACTIONS.closeBooks(); ACTIONS.settings()")
    page.wait_for_timeout(400)
    ok("설정 화면 유지(회귀)", "가족 코드" in sheet(page) and "PIN 잠금" in sheet(page), sheet(page)[:100])
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    ok("백업 데이터에 시험 결과·채점·복습 포함", js(page, """() => { const s = JSON.parse(JSON.stringify(S)); const n = normalize(s);
        return n.exams.length === S.exams.length && n.tasks.filter(t => t.reviewOf).length === S.tasks.filter(t => t.reviewOf).length &&
               n.tasks.some(t => t.gradeStatus === 'done'); }"""))

    # 원터치 완료 회귀 (일반 교재 학습)
    js(page, "UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    normal = js(page, "(() => { const t = S.tasks.find(t => t.course === '%s' && t.status !== 'done'); return t ? t.id : ''; })()" % course["id"])
    if normal:
        js(page, "ACTIONS.toggleDone('%s')" % normal)
        page.wait_for_timeout(350)
        ok("일반 학습 원터치 완료(회귀)", js(page, "(id) => S.tasks.find(t => t.id === id).status === 'done'", normal))
        js(page, "ACTIONS.toggleDone('%s')" % normal)
        page.wait_for_timeout(300)
        ok("일반 학습 완료 취소(회귀)", js(page, "(id) => S.tasks.find(t => t.id === id).status === 'todo'", normal))
    else:
        ok("일반 학습 원터치 완료(회귀)", True, "남은 학습 없음")

    # ---------- PIN 회귀 ----------
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; parentUnlocked=false; saveLocalOnly(); render({keepScroll:false})" % hamin)
    page.wait_for_timeout(400)
    js(page, "ACTIONS.beParent()")
    page.wait_for_timeout(450)
    ok("아이 기기에서 교무실은 PIN을 물음(회귀)", "PIN" in sheet(page) and js(page, "document.querySelectorAll('[data-pin]').length") >= 10, sheet(page)[:100])
    for d in ["1", "1", "1", "1"]:
        page.click('[data-pin="%s"]' % d)
    page.wait_for_timeout(600)
    ok("틀린 PIN은 막힘(회귀)", "PIN이 맞지 않아요" in sheet(page), sheet(page)[:120])
    for d in ["2", "5", "8", "0"]:
        page.click('[data-pin="%s"]' % d)
    page.wait_for_timeout(800)
    ok("맞는 PIN으로 교무실 입장(회귀)", js(page, "UI.role") == "parent" and js(page, "parentUnlocked === true"), js(page, "UI.role"))

    # ---------- 예전 데이터 호환 · 기기 병합 ----------
    compat = page.evaluate("""(today) => {
      const legacy = normalize({ v: 3, school: 'x', kids: [{ id: 'k1', u: 1, name: '하민' }],
        courses: [{ id: 'c1', u: 1, title: '옛 교재', child: 'k1', type: '페이지형' }],
        tasks: [{ id: 't1', u: 1, course: 'c1', child: 'k1', date: today, qty: 2, actual: 0, status: 'todo' }],
        events: [], notes: [], requests: [], breaks: [], books: [], pin: { on: false, hash: '' }, tombstones: {}, stamp: 1 });
      const a = normalize({ v: 3, kids: [{ id: 'k1', u: 1, name: '하민' }],
        exams: [{ id: 'e1', u: 5, child: 'k1', title: '중간고사', kind: '모의고사', date: today, mode: 'count', correct: 8, totalQ: 10 }],
        tasks: [{ id: 't1', u: 10, course: 'c1', child: 'k1', date: today, qty: 2, actual: 2, status: 'done',
                  gradeStatus: 'done', correct: 8, totalQ: 10, wrongNums: '3, 7', feedback: '좋아요',
                  reviewOf: '', reviewDone: 0 }], stamp: 1000 });
      const b = normalize({ v: 3, kids: [{ id: 'k1', u: 1, name: '하민' }],
        tasks: [{ id: 'r1', u: 3000, course: '', child: 'k1', date: today, qty: 0, actual: 0, status: 'todo', personal: 1,
                  label: '복습 · 옛 교재', reviewOf: 'grade:t1', reviewDone: 0 }], stamp: 2000 });
      const m = mergeState(a, b);
      return { legacyExams: legacy.exams.length, legacyGrade: legacy.tasks[0].gradeStatus, legacyReview: legacy.tasks[0].reviewOf,
               exams: m.exams.length, examTitle: m.exams[0] && m.exams[0].title, examPct: m.exams[0] ? examPct(m.exams[0]) : -1,
               grade: m.tasks.find(t => t.id === 't1').gradeStatus, feedback: m.tasks.find(t => t.id === 't1').feedback,
               review: m.tasks.filter(t => t.reviewOf === 'grade:t1').length };
    }""", TODAY)
    ok("시험 결과가 없던 예전 데이터도 exams: []로 호환", compat["legacyExams"] == 0 and compat["legacyGrade"] == "" and compat["legacyReview"] == "", compat)
    ok("기기 병합에서 시험 결과·채점·복습이 모두 유지", compat["exams"] == 1 and compat["examTitle"] == "중간고사" and compat["examPct"] == 80
       and compat["grade"] == "done" and compat["feedback"] == "좋아요" and compat["review"] == 1, compat)

    # ---------- 아이폰 넘침·콘솔 ----------
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(450)
    m0 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이폰 부모 홈 가로 넘침 0", m0 == 0, m0)
    js(page, "UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(400)
    m1 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이폰 성장기록(채점·시험) 넘침 0", m1 == 0, m1)
    for name, call in [("채점", "ACTIONS.gradeForm('%s')" % today_task), ("채점결과", "ACTIONS.gradeResult('%s')" % today_task),
                       ("시험폼", "ACTIONS.examForm('')"), ("시험상세", "ACTIONS.examDetail('%s')" % ex["id"]),
                       ("복습", "ACTIONS.record('%s')" % rv_ids[0]), ("채점요청", "ACTIONS.gradeAsk('%s')" % today_task)]:
        js(page, call)
        page.wait_for_timeout(400)
        mo = js(page, "document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
        ok("아이폰 %s 시트 넘침 0" % name, mo <= 1, mo)
        js(page, "ACTIONS.close()")
        page.wait_for_timeout(180)
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    m2 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이폰 아이 홈(채점 결과) 넘침 0", m2 == 0, m2)
    js(page, "ACTIONS.gradeResult('%s')" % today_task)
    page.wait_for_timeout(400)
    m3 = js(page, "document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
    ok("아이폰 채점 결과 시트 넘침 0", m3 <= 1, m3)
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- 아이패드 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    js(page, "UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(500)
    i0 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이패드 부모 홈 넘침 0", i0 == 0, i0)
    snap(page, "exam-parent-home-ipad")
    js(page, "UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(450)
    i1 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이패드 성장기록 넘침 0", i1 == 0, i1)
    js(page, "ACTIONS.examForm('')")
    page.wait_for_timeout(450)
    i2 = js(page, "document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
    ok("아이패드 시험 폼 시트 넘침 0", i2 <= 1, i2)
    snap(page, "exam-form-ipad")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "ACTIONS.gradeResult('%s')" % today_task)
    page.wait_for_timeout(450)
    i3 = js(page, "document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
    ok("아이패드 채점 결과 시트 넘침 0", i3 <= 1, i3)
    snap(page, "exam-grade-result-ipad")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "ACTIONS.goalDetail('%s')" % gid)
    page.wait_for_timeout(450)
    i4 = js(page, "document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
    ok("아이패드 목표 상세(시험 결과) 넘침 0", i4 <= 1, i4)
    snap(page, "exam-goal-detail-ipad")
    js(page, "ACTIONS.close()")
    page.wait_for_timeout(200)
    js(page, "UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    i5 = js(page, "document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("아이패드 아이 홈 넘침 0", i5 == 0, i5)
    snap(page, "exam-child-home-ipad")
    page.set_viewport_size({"width": 375, "height": 812})
    js(page, "render({keepScroll:false})")
    page.wait_for_timeout(350)

    # ---------- 서버 저장·정리(가짜 서버 메모리) ----------
    page.wait_for_timeout(1500)
    srv = STORE.get(code, {}).get("data", {})
    ok("시험 결과가 서버 저장에도 함께 감", isinstance(srv.get("exams"), list) and len(srv.get("exams", [])) == 2, len(srv.get("exams", [])))
    ok("서버 학습에 채점·복습 필드가 함께 저장됨",
       any(t.get("gradeStatus") == "done" for t in srv.get("tasks", [])) and any(t.get("reviewOf") for t in srv.get("tasks", [])))
    if code in STORE:
        for k in ("kids", "courses", "goals", "exams", "tasks", "notes", "books", "events", "breaks", "requests"):
            STORE[code]["data"][k] = []
    ok("점검용 가족 데이터 비움", STORE.get(code, {}).get("data", {}).get("exams") == [], "cleared")
    res["family"] = code
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
ok("콘솔 오류 0건", not res["console_errors"], res["console_errors"][:2])
ok("페이지 오류 0건", not res["page_errors"], res["page_errors"][:2])
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "exams-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
if res["page_errors"]:
    print("PAGE ERRORS:", res["page_errors"][:3])
print("console errors:", res["console_errors"][:5])
