"""마음자람홈스쿨 2단계 점검 — 배움 여정(교재별 성장 프로젝트).

로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.
  1) 교재 등록(빠른·일괄·상세·복사) → 배움 프로젝트 자동 생성, 기존 교재도 그대로 프로젝트
  2) 프로젝트 목록 6가지 항목(이미지·이름·현재/전체·진행률·예상 완료일·특별 보상)
  3) 상세 성장 여정 5단계(씨앗·새싹·어린잎·꽃봉오리·꽃과 열매) 활성/강조 + 3단계 별 포인트 안내
  4) 중간 목표 자동 생성·부모 수정/추가/삭제/되돌리기, 반복 학습 기본 목표
  5) 특별 보상 문구·아이콘 설정(3단계 연동 예정 안내)
  6) 오늘 완료/취소·진도 수정·재배정 즉시 반영
  7) 엄마(자람교무실)/아이(자람교실) 권한 구분, 예전 데이터 호환·기기 병합
  8) iPhone 375·iPad 768 넘침 0, 콘솔/페이지 오류 0

사용: python3 tools/qa_stage2.py
결과: screenshots/stage2-report.json
"""
import json, os, copy, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
PORT = 8161
BASE = "http://127.0.0.1:%d/" % PORT
CODE = "MJ-QA-STG2"

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra)[:300] if not cond else ""))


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


def snap(page, name):
    try:
        page.evaluate("document.getElementById('toast').hidden = true")
    except Exception:
        pass
    page.wait_for_timeout(140)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def js(page, code):
    code = code.strip()
    if code.startswith("() =>") or code.startswith("async () =>"):
        return page.evaluate(code)
    return page.evaluate("() => (" + code + ")")


def txt(page):
    return page.evaluate("document.getElementById('main').innerText")


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def overflow(page):
    return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


def sheet_overflow(page):
    return page.evaluate("""() => { const d = document.querySelector('#modal'); const s = d && d.querySelector('.sheet');
        return s ? Math.max(0, s.scrollWidth - s.clientWidth) : 0; }""")


# ---------- 0) 파일 검사 ----------
css = open(os.path.join(HERE, "assets", "styles.css"), encoding="utf-8").read()
appjs = open(os.path.join(HERE, "assets", "app.js"), encoding="utf-8").read()
viewsjs = open(os.path.join(HERE, "assets", "views.js"), encoding="utf-8").read()
formsjs = open(os.path.join(HERE, "assets", "forms.js"), encoding="utf-8").read()
ok("성장 단계 일러스트 6종 파일 존재", all(os.path.exists(os.path.join(HERE, "assets", "illus", n + ".svg"))
    for n in ["grow-seed", "grow-sprout", "grow-leaf", "grow-bud", "grow-flower", "grow-fruit"]))
ok("2단계 여정 코드·스타일 반영", all(x in appjs for x in ["GROW_STAGES", "autoMilestones(", "function msOf(", "function projectStats(", "function projectEta("])
   and "function projectPage(" in viewsjs and "FORMS.milestone" in formsjs and "FORMS.reward" in formsjs and ".pj-path" in css and ".pj-stop" in css)

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(600)

    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(900)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)
    kids = js(page, "S.kids.map(k => k.id)")
    hamin, jiu = kids[0], kids[1]
    CODE = js(page, "UI.code")
    ok("가족·아이 2명 생성", len(kids) == 2 and str(CODE).startswith("MJ-"), CODE)

    # ---------- 1) 교재 등록 → 프로젝트 자동 생성 ----------
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=quickPlan] select[name=child]', hamin)
    page.select_option('form[data-form=quickPlan] select[name=subject]', "수학")
    page.fill('form[data-form=quickPlan] input[name=title]', "수학 5-1 개념")
    page.click('form[data-form=quickPlan] input[name=method][value=finish]')
    page.wait_for_timeout(200)
    page.fill('form[data-form=quickPlan] input[name=total]', "40")
    page.fill('form[data-form=quickPlan] input[name=daily]', "4")
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(700)
    c1 = js(page, "S.courses.find(c => c.title === '수학 5-1 개념')")
    st1 = js(page, "(() => { const s = projectStats(courseOf('%s')); return { done: s.done, total: s.total, pct: s.pct, stage: s.stage, unit: s.unit }; })()" % (c1 or {}).get("id", ""))
    ok("빠른 등록(완주형) → 배움 프로젝트 자동 생성", bool(c1) and st1["total"] == 40 and st1["done"] == 0 and st1["unit"] == "쪽", st1)
    c1id = c1["id"]

    # 일괄 등록 2과목
    page.evaluate("ACTIONS.quickBulk()")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=quickBulk] select[name=child]', hamin)
    page.evaluate("""() => { const rows = [...document.querySelectorAll('form[data-form=quickBulk] .bulk-row')];
        rows[2].querySelector('[data-a=bulkDel]').click(); }""")
    page.wait_for_timeout(150)
    page.evaluate("""() => { const rows = [...document.querySelectorAll('form[data-form=quickBulk] .bulk-row')];
        const r0 = rows[0]; r0.querySelector('.b-title').value = '국어 독해 기본'; r0.querySelector('.b-subject').value = '국어'; r0.querySelector('.b-method').value = 'finish'; r0.querySelector('.b-qty').value = 4; r0.querySelector('.b-total').value = 20; r0.querySelector('.b-unit').value = '쪽';
        const r1 = rows[1]; r1.querySelector('.b-title').value = '영어 단어'; r1.querySelector('.b-subject').value = '영어'; r1.querySelector('.b-method').value = 'repeat'; r1.querySelector('.b-qty').value = 1; r1.querySelector('.b-unit').value = '회'; }""")
    page.click('form[data-form=quickBulk] [type=submit]')
    page.wait_for_timeout(800)
    ok("일괄 등록한 두 과목도 프로젝트로 생김", js(page, "S.courses.filter(c => ['국어 독해 기본','영어 단어'].includes(c.title)).length") == 2)

    # 상세 등록
    page.evaluate("ACTIONS.courseForm()")
    page.wait_for_timeout(350)
    page.fill('form[data-form=course] input[name=subject]', "과학")
    page.fill('form[data-form=course] input[name=title]', "과학 실험 노트")
    page.fill('form[data-form=course] input[name=total]', "30")
    page.fill('form[data-form=course] input[name=end]', add(TODAY, 20))
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(700)
    ok("상세 등록(교재·활동) 교재도 프로젝트로 생김", bool(js(page, "S.courses.find(c => c.title === '과학 실험 노트')")))

    # 복사
    page.evaluate("ACTIONS.copyCourse('%s')" % c1id)
    page.wait_for_timeout(400)
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(700)
    # 둘째 아이 교재(아이별 여정 권한 확인용)
    page.evaluate("""() => { const rec = quickCourseRecord({ child: '%s', subject: '미술', title: '지우 그림일기', type: '프로젝트형', assign: 'daily', start: TODAY(), total: 10, daily: 2, weekly: 1, days: [1,3,5] }); registerQuickCourse(rec); save(); }""" % jiu)
    page.wait_for_timeout(500)
    n_courses = js(page, "S.courses.length")
    ok("계획 복사도 별도 프로젝트로 생김", n_courses == 6, n_courses)

    # ---------- 2) 목록: 교재 = 프로젝트, 6가지 항목 ----------
    page.evaluate("UI.tab=1; UI.page=''; UI.role='parent'; UI.device='parent'; UI.filter=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    cards = page.evaluate("""() => [...document.querySelectorAll('#main .course-row.project-row')].map(r => ({
        illus: !!r.querySelector('.pj-thumb img, .pj-thumb .course-cover'), title: (r.querySelector('h3') || {}).innerText || '',
        count: !!r.querySelector('.pj-count'), pct: (r.querySelector('.pj-percent') || {}).innerText || '',
        eta: (r.querySelector('.pj-eta') || {}).innerText || '', road: r.querySelectorAll('.pj-road span').length,
        stages: [...r.querySelectorAll('.pj-road span')].map(s => s.className) }))""")
    ok("목록 카드 수 = 교재 수(교재마다 하나의 프로젝트)", len(cards) == n_courses, (len(cards), n_courses))
    ok("카드 6가지 항목: 이미지·이름·현재/전체·진행률·예상 완료일·성장 단계", len(cards) > 0 and all(
        c["illus"] and c["title"] and c["count"] and c["pct"].endswith("%") and ("완료일" in c["eta"] or "완주" in c["eta"]) and c["road"] == 5 for c in cards), cards[:2])
    summary = page.evaluate("""() => ({ n: document.querySelectorAll('.pj-summary > div').length,
        text: (document.querySelector('.pj-summary') || {}).innerText || '' })""")
    ok("목록 상단 요약(프로젝트 수·꽃과 열매·평균 진행률)", summary["n"] == 3 and "성장 프로젝트" in summary["text"] and "평균 진행률" in summary["text"], summary)
    snap(page, "stage2-projects-iphone")

    # ---------- 3) 상세: 5단계 성장 여정 ----------
    page.evaluate("ACTIONS.projectOpen('%s')" % c1id)
    page.wait_for_timeout(500)
    dtl = page.evaluate("""() => ({ page: UI.page, h1: (document.querySelector('#main h1') || {}).innerText || '',
        stops: [...document.querySelectorAll('.pj-stop')].map(s => s.className),
        icons: [...document.querySelectorAll('.pj-stop img')].map(i => i.getAttribute('data-illus')),
        stars: document.querySelectorAll('.pj-stop .pj-star').length,
        text: document.getElementById('main').innerText })""")
    ok("상세 화면 열림(배움 여정)", dtl["page"] == "project" and dtl["h1"] == "배움 여정", dtl["h1"])
    ok("성장 여정 5단계 일러스트(씨앗·새싹·어린잎·꽃봉오리·꽃과 열매)", dtl["icons"] == ["grow-seed", "grow-sprout", "grow-leaf", "grow-bud", "grow-fruit"], dtl["icons"])
    ok("시작 단계만 활성(0%)", sum("on" in c for c in dtl["stops"]) == 1 and "now" in dtl["stops"][0], dtl["stops"])
    ok("5단계 지점 표시 + 도착 지점 별 포인트 안내", all(x in dtl["text"] for x in ["25%", "50%", "75%", "100%", "별 포인트"]) and dtl["stars"] == 4, dtl["stars"])
    ok("상세에 진도·진행률·예상 완료일·중간 목표·특별 보상", all(x in dtl["text"] for x in ["현재 진도", "진행률", "중간 목표", "특별 보상", "진도 관리"]))
    snap(page, "stage2-journey-iphone")
    page.evaluate("window.scrollTo(0, 780)")
    page.wait_for_timeout(250)
    snap(page, "stage2-journey-path-iphone")
    page.evaluate("window.scrollTo(0, 0)")

    # ---------- 4) 중간 목표 자동 생성·수정 ----------
    ms0 = js(page, "msOf(courseOf('%s')).list" % c1id)
    ok("교재 분량 기준 중간 목표 4개 자동 생성(25/50/75/100%)", len(ms0) == 4 and [m["at"] for m in ms0] == [10, 20, 30, 40], ms0)
    ok("중간 목표가 자동 생성임을 안내", "자동으로 만든 목표" in txt(page))

    page.evaluate("ACTIONS.msForm('%s|auto-25')" % c1id)
    page.wait_for_timeout(400)
    f = page.evaluate("""() => { const f = document.querySelector('form[data-form=milestone]'); if (!f) return null;
        return { name: f.elements.name.value, at: f.elements.at.value, del: !!f.querySelector('[data-a=msDelete]'),
                 text: document.querySelector('#modal').innerText }; }""")
    ok("부모: 중간 목표 고치기 양식(이름·목표 분량·메모·삭제)", f and f["name"] == "25% · 새싹" and f["at"] == "10" and f["del"], f and f["name"])
    page.fill('form[data-form=milestone] input[name=name]', "1단원 끝내기")
    page.fill('form[data-form=milestone] input[name=at]', "12")
    page.fill('form[data-form=milestone] textarea[name=memo]', "단원평가 전에 한 번 더")
    snap(page, "stage2-ms-form-iphone")
    page.click('form[data-form=milestone] [type=submit]')
    page.wait_for_timeout(600)
    ms1 = js(page, "courseOf('%s').milestones" % c1id)
    ok("중간 목표 이름·분량·메모 저장", isinstance(ms1, list) and len(ms1) == 4 and ms1[0]["name"] == "1단원 끝내기" and ms1[0]["at"] == 12 and "단원평가" in ms1[0]["memo"], ms1 and ms1[0])

    page.evaluate("ACTIONS.msForm('%s|')" % c1id)
    page.wait_for_timeout(350)
    page.fill('form[data-form=milestone] input[name=name]', "중간 점검")
    page.fill('form[data-form=milestone] input[name=at]', "25")
    page.click('form[data-form=milestone] [type=submit]')
    page.wait_for_timeout(600)
    ms2 = js(page, "courseOf('%s').milestones.map(m => m.at)" % c1id)
    ok("중간 목표 추가(분량 순서로 정렬)", ms2 == [12, 20, 25, 30, 40], ms2)

    page.evaluate("ACTIONS.msForm('%s|auto-75')" % c1id)
    page.wait_for_timeout(350)
    page.click('#modal [data-a=msDelete]')
    page.wait_for_timeout(350)
    page.click('#modal [data-a=confirmOk]')
    page.wait_for_timeout(600)
    ms3 = js(page, "courseOf('%s').milestones.map(m => m.at)" % c1id)
    ok("중간 목표 삭제", ms3 == [12, 20, 25, 40], ms3)

    page.evaluate("ACTIONS.msReset('%s')" % c1id)
    page.wait_for_timeout(350)
    page.click('#modal [data-a=confirmOk]')
    page.wait_for_timeout(600)
    ms4 = js(page, "({ own: courseOf('%s').milestones === undefined, list: msOf(courseOf('%s')).list.map(m => m.at) })" % (c1id, c1id))
    ok("자동 중간 목표로 되돌리기", ms4["own"] is True and ms4["list"] == [10, 20, 30, 40], ms4)

    page.evaluate("ACTIONS.msForm('%s|')" % c1id)
    page.wait_for_timeout(350)
    page.fill('form[data-form=milestone] input[name=name]', "너무 큰 목표")
    page.fill('form[data-form=milestone] input[name=at]', "999")
    page.click('form[data-form=milestone] [type=submit]')
    page.wait_for_timeout(500)
    err = page.evaluate("() => { const e = document.querySelector('form[data-form=milestone] .form-err'); return e ? e.innerText : ''; }")
    ok("전체 분량보다 큰 중간 목표는 거절", "전체 분량" in err, err)
    page.evaluate("ACTIONS.close()")

    # ---------- 5) 특별 보상 ----------
    page.evaluate("ACTIONS.rewardForm('%s')" % c1id)
    page.wait_for_timeout(400)
    rw0 = page.evaluate("""() => ({ picks: document.querySelectorAll('.reward-picks label').length,
        icons: [...document.querySelectorAll('.reward-picks img')].map(i => i.getAttribute('data-illus')), text: document.querySelector('#modal').innerText })""")
    ok("특별 보상 양식: 아이콘 6종 + 문구 + 완주 안내", rw0["picks"] == 6 and "rew-star" in rw0["icons"] and "완주" in rw0["text"] and "3단계" not in rw0["text"], rw0["picks"])
    page.fill('form[data-form=reward] input[name=text]', "가족 영화관 나들이")
    page.click('.reward-picks label:nth-child(2) input')
    page.wait_for_timeout(150)
    snap(page, "stage2-reward-form-iphone")
    page.click('form[data-form=reward] [type=submit]')
    page.wait_for_timeout(600)
    rw1 = js(page, "courseOf('%s').reward" % c1id)
    ok("특별 보상 문구·아이콘 저장", rw1 and rw1["text"] == "가족 영화관 나들이" and rw1["icon"] == "rew-trophy", rw1)
    dtext = txt(page)
    ok("상세에 특별 보상 표시 + 완주 별 포인트 안내", "가족 영화관 나들이" in dtext and "완주" in dtext and "소원함" in dtext and "3단계" not in dtext)
    snap(page, "stage2-reward-iphone")
    page.evaluate("UI.page=''; UI.projectId=''; UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(350)
    ok("목록 카드에도 특별 보상 표시", "가족 영화관 나들이" in txt(page) and js(page, "!!document.querySelector('.course-row .pj-reward-line img')"))

    # ---------- 6) 오늘 완료/취소·진도 수정·재배정 즉시 반영 ----------
    page.evaluate("ACTIONS.projectOpen('%s')" % c1id)
    page.wait_for_timeout(400)
    tasks = js(page, "tasksOf(courseOf('%s')).filter(t => t.qty > 0).sort((a,b) => a.date.localeCompare(b.date)).map(t => t.id)" % c1id)
    ok("학습이 날짜별로 배정됨", len(tasks) == 10, len(tasks))
    page.evaluate("ACTIONS.toggleDone('%s')" % tasks[0])
    page.wait_for_timeout(450)
    a = js(page, "(() => { const s = projectStats(courseOf('%s')); return { done: s.done, pct: s.pct, stage: s.stage }; })()" % c1id)
    ok("오늘 완료 → 진도·진행률 즉시 반영", a["done"] == 4 and a["pct"] == 10, a)
    ok("화면 숫자도 함께 바뀜", js(page, "document.querySelector('.pj-nums b').innerText") == "4 / 40쪽")
    page.evaluate("ACTIONS.toggleDone('%s')" % tasks[0])
    page.wait_for_timeout(400)
    b = js(page, "(() => { const s = projectStats(courseOf('%s')); return { done: s.done, pct: s.pct }; })()" % c1id)
    ok("완료 취소 → 진도 되돌림", b["done"] == 0 and b["pct"] == 0, b)

    for i in (0, 1, 2):
        page.evaluate("ACTIONS.toggleDone('%s')" % tasks[i])
        page.wait_for_timeout(250)
    c = js(page, "(() => { const s = projectStats(courseOf('%s')); return { done: s.done, pct: s.pct, stage: s.stage }; })()" % c1id)
    dom = page.evaluate("""() => ({ on: document.querySelectorAll('.pj-stop.on').length, now: document.querySelectorAll('.pj-stop.now').length,
        hit: document.querySelectorAll('.pj-ms.hit').length, next: (document.querySelector('.pj-ms .chip.butter') || {}).innerText || '' })""")
    ok("25% 넘으면 새싹 단계 활성 + 중간 목표 도착", c["pct"] == 30 and c["stage"] == 1 and dom["on"] == 2 and dom["now"] == 1 and dom["hit"] == 1, (c, dom))
    page.evaluate("ACTIONS.toggleDone('%s')" % tasks[2])
    page.wait_for_timeout(350)
    c2 = js(page, "projectStats(courseOf('%s')).pct" % c1id)
    ok("취소하면 단계·목표도 되돌아감", c2 == 20 and page.evaluate("document.querySelectorAll('.pj-stop.on').length") == 1, c2)
    snap(page, "stage2-journey-live-iphone")

    page.evaluate("ACTIONS.record('%s')" % tasks[2])
    page.wait_for_timeout(350)
    page.select_option('form[data-form=record] select[name=status]', "done")
    page.fill('form[data-form=record] input[name=actual]', "4")
    page.click('form[data-form=record] [type=submit]')
    page.wait_for_timeout(600)
    ok("진도 수정(상세 기록)도 여정에 반영", js(page, "projectStats(courseOf('%s')).pct" % c1id) == 30)

    eta_before = js(page, "projectEta(courseOf('%s'))" % c1id)
    page.evaluate("ACTIONS.replan('%s')" % c1id)
    page.wait_for_timeout(450)
    page.click('form[data-form=replan] [type=submit]')
    page.wait_for_timeout(700)
    eta_after = js(page, "projectEta(courseOf('%s'))" % c1id)
    ok("재배정 뒤에도 진도 유지·예상 완료일 다시 계산", js(page, "projectStats(courseOf('%s')).done" % c1id) == 12 and bool(eta_after["text"]), (eta_before, eta_after))

    # ---------- 7) 반복 학습(분량 없음) 프로젝트 ----------
    rep = js(page, "S.courses.find(c => c.title === '영어 단어')")
    page.evaluate("ACTIONS.projectOpen('%s')" % rep["id"])
    page.wait_for_timeout(450)
    rp = js(page, "(() => { const s = projectStats(courseOf('%s')); return { total: s.total, pct: s.pct, ms: msOf(courseOf('%s')).list.map(m => m.at), unit: s.unit }; })()" % (rep["id"], rep["id"]))
    ok("분량 없는 반복 학습도 기본 마일스톤으로 깨지지 않음", rp["total"] == 100 and rp["ms"] == [10, 30, 60, 100] and rp["unit"] == "회", rp)
    ok("반복 학습 여정 화면 안내", "누적" in txt(page) and "분량을 정하지 않은 학습" in txt(page))
    snap(page, "stage2-journey-repeat-iphone")

    # ---------- 8) 엄마/아이 권한 ----------
    page.evaluate("UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=1; UI.page=''; UI.filter=''; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    kidlist = page.evaluate("""() => ({ rows: document.querySelectorAll('.course-row.project-row').length,
        manage: document.querySelectorAll('[data-a=courseMenu]').length, journey: document.querySelectorAll('[data-a=projectOpen]').length })""")
    ok("아이 배움 여정: 자기 프로젝트 카드 + 관리 버튼 없음", kidlist["rows"] >= 1 and kidlist["manage"] == 0 and kidlist["journey"] >= 1, kidlist)
    page.evaluate("ACTIONS.projectOpen('%s')" % c1id)
    page.wait_for_timeout(400)
    kid = page.evaluate("""() => ({ add: document.querySelectorAll('[data-a=msForm]').length, edit: document.querySelectorAll('[data-a=msForm]').length,
        reward: document.querySelectorAll('[data-a=rewardForm]').length, replan: document.querySelectorAll('[data-a=replan]').length,
        text: document.getElementById('main').innerText })""")
    ok("아이 여정은 읽기 전용(중간 목표·보상·재배정 편집 없음)",
       kid["add"] == 0 and kid["reward"] == 0 and kid["replan"] == 0 and "부모님이 정한 중간 목표" in kid["text"], kid["text"][:160])
    snap(page, "stage2-kid-journey-iphone")
    blocked = page.evaluate("""() => { ACTIONS.close(); ACTIONS.msForm('%s|auto-25'); return { open: !!document.querySelector('#modal').open, toast: document.getElementById('toast').innerText }; }""" % c1id)
    ok("아이가 중간 목표 수정을 직접 불러도 막힘", blocked["open"] is False and "부모님" in blocked["toast"], blocked)
    blocked2 = page.evaluate("""() => { ACTIONS.rewardForm('%s'); return { open: !!document.querySelector('#modal').open, toast: document.getElementById('toast').innerText }; }""" % c1id)
    ok("아이가 특별 보상을 직접 불러도 막힘", blocked2["open"] is False and "부모님" in blocked2["toast"], blocked2)
    other = js(page, "S.courses.find(c => c.child === '%s')" % jiu)
    cross = page.evaluate("""() => { UI.page=''; UI.projectId=''; render({keepScroll:true}); ACTIONS.projectOpen('%s');
        return { page: UI.page, toast: document.getElementById('toast').innerText }; }""" % other["id"])
    ok("아이가 다른 아이의 배움 여정은 볼 수 없음", cross["page"] != "project" and "부모님" in cross["toast"], cross)

    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.page=''; UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(400)
    page.evaluate("ACTIONS.projectOpen('%s')" % c1id)
    page.wait_for_timeout(400)
    par = page.evaluate("""() => ({ add: document.querySelectorAll('[data-a=msForm]').length, reward: document.querySelectorAll('[data-a=rewardForm]').length,
        replan: document.querySelectorAll('[data-a=replan]').length, manage: document.querySelectorAll('[data-a=courseMenu]').length })""")
    ok("부모 여정에는 편집·재배정 버튼", par["add"] >= 1 and par["reward"] == 1 and par["replan"] == 1 and par["manage"] >= 1, par)

    # ---------- 8-2) 오늘의 학습 UI·UX (사용자 요청 11가지) ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; UI.page=''; UI.homeChild=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ui = page.evaluate("""() => {
        const cs = e => getComputedStyle(e);
        const hero = document.querySelector('.hero');
        const rows = [...document.querySelectorAll('.today-row')];
        const b = document.querySelector('.plan-quick button') || document.querySelector('button');
        const amt = rows[0] ? rows[0].querySelector('.task-amt b') : null;
        return { heroH: Math.round(hero.getBoundingClientRect().height),
            heroBorder: cs(hero).borderTopColor, cardBorder: cs(document.querySelector('.today-top')).borderTopColor, btnBorder: cs(b).borderTopColor,
            summaries: document.querySelectorAll('.dash-summary').length, summaryWrap: !!document.querySelector('.today-top .dash-summary'),
            rows: rows.length, subjBgs: [...new Set(rows.map(r => cs(r).backgroundColor))],
            rowIllus: rows[0] ? Math.round((rows[0].querySelector('.row-illus img, .row-illus .course-cover') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width) : 0,
            amtSize: amt ? parseFloat(cs(amt).fontSize) : 0, titleSize: rows[0] ? parseFloat(cs(rows[0].querySelector('h3')).fontSize) : 0,
            heroFirst: hero.getBoundingClientRect().top < 120, firstRowTop: rows[0] ? Math.round(rows[0].getBoundingClientRect().top) : 0 }; }""")
    ok("진한 검은 테두리 대신 부드러운 테두리(히어로·카드·버튼)",
       all(c != "rgb(48, 48, 48)" for c in [ui["heroBorder"], ui["cardBorder"], ui["btnBorder"]]), ui)
    ok("상단 인사 영역 컴팩트(90px 이하)", ui["heroH"] <= 90, ui["heroH"])
    ok("진행률·요약을 '오늘의 배움' 카드 하나로 통합", ui["summaries"] == 1 and ui["summaryWrap"], ui["summaries"])
    ok("과목별 카드 바탕색 구분(3가지 이상)", len(ui["subjBgs"]) >= 3, ui["subjBgs"])
    ok("오늘 분량이 교재명보다 크게", ui["amtSize"] >= 18 and ui["amtSize"] > ui["titleSize"], (ui["amtSize"], ui["titleSize"]))
    ok("과목 일러스트 48px 이상(학부모 화면)", ui["rowIllus"] >= 48, ui["rowIllus"])
    ok("첫 화면에서 오늘의 학습이 보임(첫 줄 700px 이내)", ui["firstRowTop"] > 0 and ui["firstRowTop"] <= 700, ui["firstRowTop"])
    snap(page, "stage2-ui-parent-today-iphone")

    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    kui = page.evaluate("""() => { const rows = [...document.querySelectorAll('.study-row')]; const r = rows[0]; const cs = e => getComputedStyle(e);
        const tick = r.querySelector('.tick'), mv = document.querySelector('.study-row .mv'), dots = r.querySelector('.dots');
        const small = [...document.querySelectorAll('button')].filter(b => { const q = b.getBoundingClientRect(); return q.width > 0 && q.height > 0 && q.height < 32; }).map(b => (b.innerText || b.className).slice(0, 16));
        return { n: rows.length, tick: Math.round(tick.getBoundingClientRect().width), tickRight: tick.getBoundingClientRect().left > r.querySelector('.study-main').getBoundingClientRect().right - 70,
            illus: Math.round((r.querySelector('.study-illus img') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width),
            amt: parseFloat(cs(r.querySelector('.study-amount b')).fontSize), title: parseFloat(cs(r.querySelector('.study-title')).fontSize),
            mvHidden: !mv || mv.offsetParent === null, dots: Math.round(dots.getBoundingClientRect().width),
            bgs: [...new Set(rows.map(x => cs(x).backgroundColor))], text: document.getElementById('main').innerText,
            body: parseFloat(cs(document.body).fontSize), small: small }; }""")
    ok("아이 화면 원터치 체크 44px 이상·카드 오른쪽", kui["tick"] >= 44 and kui["tickRight"], (kui["tick"], kui["tickRight"]))
    ok("아이 화면 순서 변경(위/아래) 기본 숨김", kui["mvHidden"])
    ok("아이 화면 과목 일러스트 46px 이상", kui["illus"] >= 46, kui["illus"])
    ok("아이 화면 분량 강조(18px 이상, 교재명보다 큼)", kui["amt"] >= 18 and kui["amt"] > kui["title"], (kui["amt"], kui["title"]))
    ok("아이 화면 과목별 바탕색 구분", len(kui["bgs"]) >= 2, kui["bgs"])
    ok("아이 화면에 개발 단계 안내 없음(3단계·준비 중)", all(x not in kui["text"] for x in ["3단계", "3~4단계", "준비 중"]), kui["text"][:200])
    ok("본문 글씨 15px·학습 카드 글씨 14px 이상", kui["body"] >= 15 and kui["title"] >= 14, (kui["body"], kui["title"]))
    ok("아이 화면에 32px 미만 작은 버튼 없음", not kui["small"], kui["small"][:5])
    snap(page, "stage2-ui-kid-today-iphone")
    page.evaluate("ACTIONS.editCards()")
    page.wait_for_timeout(350)
    ok("'순서 바꾸기'를 켜면 위/아래 버튼이 보임", page.evaluate("!!document.querySelector('.study-row .mv') && document.querySelector('.study-row .mv').offsetParent !== null"))
    page.evaluate("ACTIONS.editCards()")
    page.wait_for_timeout(250)

    # 모든 화면의 그림이 실제로 그려지는지 (img complete && naturalWidth > 0)
    broken = {}
    def audit(label):
        broken[label] = page.evaluate("""async () => { const imgs = [...document.querySelectorAll('img')];
            await new Promise(r => setTimeout(r, 500));
            return imgs.filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src')); }""")
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(400)
    audit("parent")
    page.evaluate("UI.tab=1; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(400)
    audit("journey")
    page.evaluate("ACTIONS.projectOpen('%s')" % c1id)
    page.wait_for_timeout(450)
    audit("detail")
    page.evaluate("UI.page='books'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    audit("books")
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    audit("wish")
    page.evaluate("UI.page=''; UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(400)
    audit("growth")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(400)
    audit("kid")
    ok("모든 화면의 그림이 실제로 그려짐(깨진 이미지 0)", all(not v for v in broken.values()), broken)
    res["measures"]["broken_images"] = broken

    # ---------- 9) 예전 데이터 호환·기기 병합 ----------
    merge = page.evaluate("""() => {
        const a = normalize(JSON.parse(JSON.stringify(S)));
        const b = JSON.parse(JSON.stringify(a));
        b.stamp = (a.stamp || 0) + 5000;
        b.courses[0].milestones = [{ id: 'm-custom', at: 5, name: '내 목표', memo: '메모' }];
        b.courses[0].reward = { text: '자전거', icon: 'rew-crown' };
        b.courses[0].u = (a.courses[0].u || 0) + 5000;
        const m = mergeState(a, b).courses[0];
        return { ms: m.milestones, reward: m.reward };
    }""")
    ok("기기 병합에도 중간 목표·특별 보상 유지", merge["ms"] and merge["ms"][0]["name"] == "내 목표" and merge["reward"]["text"] == "자전거", merge)

    # ---------- 10) 넘침·오류 (아이폰) ----------
    ov = {}
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=1; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ov["list"] = overflow(page)
    page.evaluate("ACTIONS.projectOpen('%s')" % c1id)
    page.wait_for_timeout(400)
    ov["detail"] = overflow(page)
    page.evaluate("window.scrollTo(0, 900)")
    page.wait_for_timeout(200)
    ov["detail2"] = overflow(page)
    page.evaluate("window.scrollTo(0, 0); ACTIONS.msForm('%s|auto-50')" % c1id)
    page.wait_for_timeout(400)
    ov["ms"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close(); ACTIONS.rewardForm('%s')" % c1id)
    page.wait_for_timeout(400)
    ov["reward"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close()")
    ok("아이폰 375 가로 넘침 0(목록·여정 상세·중간 목표·보상)", all(v == 0 for v in ov.values()), ov)

    # 아이패드
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.tab=1; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ip = {"list": overflow(page)}
    snap(page, "stage2-projects-ipad")
    page.evaluate("ACTIONS.projectOpen('%s')" % c1id)
    page.wait_for_timeout(450)
    ip["detail"] = overflow(page)
    snap(page, "stage2-journey-ipad")
    page.evaluate("window.scrollTo(0, 900)")
    page.wait_for_timeout(250)
    snap(page, "stage2-journey-path-ipad")
    page.evaluate("window.scrollTo(0, 0); ACTIONS.msForm('%s|auto-50')" % c1id)
    page.wait_for_timeout(400)
    ip["ms"] = sheet_overflow(page)
    snap(page, "stage2-ms-form-ipad")
    page.evaluate("ACTIONS.close(); ACTIONS.rewardForm('%s')" % c1id)
    page.wait_for_timeout(400)
    ip["reward"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close()")
    ok("아이패드 768 가로 넘침 0(목록·여정·폼)", all(v == 0 for v in ip.values()), ip)

    # 점검용 가족 데이터 비우기
    page.wait_for_timeout(900)
    if CODE in STORE:
        for k in ("kids", "courses", "tasks", "notes", "books", "events", "breaks", "requests", "favs"):
            STORE[CODE]["data"][k] = []
        STORE[CODE]["data"]["perms"] = {"kidPlan": False}
    ok("점검용 가족 데이터 비움", STORE.get(CODE, {}).get("data", {}).get("courses") == [])
    ctx.close()

    # 예전 데이터(중간 목표·특별 보상 없음)가 여정에서 자동 프로젝트로 열리는지
    ctx2 = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    old = ctx2.new_page()
    errs2 = []
    old.on("pageerror", lambda e: errs2.append(str(e)))
    old.goto(BASE, wait_until="networkidle")
    old.wait_for_timeout(500)
    old.evaluate("""() => {
        const ui = { role: 'parent', device: 'parent', localOnly: true, code: '', tab: 0, page: '', day: TODAY(), view: 'week', layout: 'calendar', filter: '', subject: '', place: '', phase: '진행 중', week: weekStart(TODAY()), goalView: 'course', projectId: '', bkChild: '', bkStatus: '전체', bkQuery: '', courseQuery: '', growQuery: '', homeChild: '', sync: 'off', at: 0, busy: false };
        const d = { v: 3, school: '옛 학교', term: '', days: [1,2,3,4,5], kids: [{ id: 'old-kid', u: 1, name: '옛아이', grade: '', photo: '' }],
          courses: [{ id: 'old-c', u: 1, child: 'old-kid', type: '페이지형', subject: '국어', title: '옛 국어 교재', status: '진행 중', start: TODAY(), end: addD(TODAY(), 10), initial: 2, total: 10, daily: 1, finite: true, assign: 'goal', days: [1,2,3,4,5] }],
          tasks: [{ id: 'old-t', u: 1, course: 'old-c', child: 'old-kid', date: TODAY(), qty: 1, actual: 0, status: 'todo' }],
          events: [], notes: [], requests: [], breaks: [], pins: [], pin: { on: false, hash: '' }, tombstones: {}, stamp: 1 };
        localStorage.setItem('mj-v3-local', JSON.stringify(ui)); localStorage.setItem('mj-v3-data', JSON.stringify(d));
    }""")
    old.reload(wait_until="networkidle")
    old.wait_for_timeout(700)
    old.evaluate("UI.tab=1; render({keepScroll:false})")
    old.wait_for_timeout(400)
    o1 = old.evaluate("""() => ({ rows: document.querySelectorAll('.course-row.project-row').length, eta: (document.querySelector('.pj-eta') || {}).innerText || '',
        ms: msOf(courseOf('old-c')).list.length, reward: courseOf('old-c').reward })""")
    ok("예전 교재도 자동 프로젝트로 보임(중간 목표 자동·보상 없음)", o1["rows"] == 1 and o1["ms"] == 4 and o1["reward"] is None, o1)
    old.evaluate("ACTIONS.projectOpen('old-c')")
    old.wait_for_timeout(450)
    o2 = old.evaluate("""() => ({ page: UI.page, stops: document.querySelectorAll('.pj-stop').length, done: projectStats(courseOf('old-c')).done, text: document.getElementById('main').innerText })""")
    ok("예전 데이터 여정 상세가 정상(5단계·진도 계산)", o2["page"] == "project" and o2["stops"] == 5 and o2["done"] == 2 and "중간 목표" in o2["text"], o2["done"])
    ok("예전 데이터 화면 오류 없음", not errs2, errs2[:2])
    snap(old, "stage2-old-data-iphone")
    ctx2.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "stage2-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
if res["page_errors"]:
    print("PAGE ERRORS:", res["page_errors"][:3])
print("console errors:", res["console_errors"][:5])
