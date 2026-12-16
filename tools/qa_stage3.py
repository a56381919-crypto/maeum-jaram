"""마음자람홈스쿨 3단계 점검 — 성취와 보상(별 포인트 · 소원함).

로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.
  1) 별 포인트 기본 지급량(5/10/20/30/50/100), 학습 완료·오늘 모두 완료·프로젝트 25/50/75/100% 적립
  2) 완료 체크 반복에도 중복 지급 없음(같은 key 는 하나만), 취소 시 그 학습·오늘 보너스만 회수
  3) 프로젝트 보상은 진도가 내려갔다 다시 올라와도 이미 받은 구간 재지급 없음
  4) 자녀별 포인트 독립(순위·경쟁 없음), 벌점 없음, 음수 방어
  5) 포인트 비활성화 토글 시 오늘 화면·소원함의 포인트 UI 숨김, 다시 켜면 오늘 완료 학습 반영
  6) 배움 여정 상세의 도착 지점 별 표시·획득 여부·특별 보상 열림 연동
  7) 소원함 기본 보상 5종, 부모 추가·수정·삭제, 아이 신청·취소, 부모 승인·보상 완료·반려(사유 메모)
  8) 중복 신청·잔액 초과 차단, 신청 시 예약(hold) 후 반려 시 반환, 승인 시 확정 차감
  9) 아이 권한 차단(보상 편집·승인·반려·완료·포인트 설정·토글)
 10) 적립 내역(받은 별·쓴 별) 표시, 지급량 설정 수정
 11) 예전 데이터 호환·기기 병합, iPhone 375·iPad 768 넘침 0, 깨진 이미지 0, 콘솔·페이지 오류 0

사용: python3 tools/qa_stage3.py
결과: screenshots/stage3-report.json, screenshots/stage3-*.png
"""
import json, os, copy, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
PORT = 8162
BASE = "http://127.0.0.1:%d/" % PORT
CODE = "MJ-QA-STG3"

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
ok("3단계 별 포인트·소원함 코드 반영",
   all(x in appjs for x in ["POINT_DEFAULT", "function grantPoint(", "function revokePoint(", "function syncPointsForTask(", "function syncProjectBands(", "function pointBalance(", "function pointAvailable("])
   and all(x in viewsjs for x in ["function wishView(", "function wishItemHtml(", "function wishReqRow(", "function pointLogHtml(", "class=\"star-band\"", "pj-band"])
   and all(x in formsjs for x in ["FORMS.wish =", "FORMS.wishAsk =", "FORMS.wishReject =", "FORMS.pointCfg =", "wishApprove:", "wishReject:", "wishDone:", "wishCancel:", "pointToggle:"])
   and ".star-wallet" in css and ".wish-item" in css and ".pj-band" in css)
ok("기본 보상 예시 5종 코드", all(x in appjs for x in ["좋아하는 간식", "가족 영화의 날", "갖고 싶은 책", "원하는 놀이 활동", "가족 나들이"]))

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
    ok("가족·아이 2명 생성", len(kids) == 2, kids)
    ok("포인트 기본 설정: 켜짐 + 지급량 5/10/20/30/50/100 + 기본 보상 5종",
       js(page, "({on: pointsOn(), cfg: pointCfg(), wishes: S.wishes.map(w => w.title), n: S.wishes.length})") ==
       {"on": True, "cfg": {"task": 5, "allToday": 10, "p25": 20, "p50": 30, "p75": 50, "p100": 100},
        "wishes": ["좋아하는 간식", "가족 영화의 날", "갖고 싶은 책", "원하는 놀이 활동", "가족 나들이"], "n": 5},
       js(page, "S.wishes.map(w => w.title)"))

    # ---------- 교재 등록: 하민 수학·국어, 지우 영어 (각 total 8 / daily 2 → 25% 단위 확인 쉬움) ----------
    def quick(child, subject, title, total=8, daily=2):
        page.evaluate("ACTIONS.quickPlan()")
        page.wait_for_timeout(300)
        page.select_option('form[data-form=quickPlan] select[name=child]', child)
        page.select_option('form[data-form=quickPlan] select[name=subject]', subject)
        page.fill('form[data-form=quickPlan] input[name=title]', title)
        page.click('form[data-form=quickPlan] input[name=method][value=finish]')
        page.wait_for_timeout(150)
        page.fill('form[data-form=quickPlan] input[name=total]', str(total))
        page.fill('form[data-form=quickPlan] input[name=daily]', str(daily))
        page.click('form[data-form=quickPlan] [type=submit]')
        page.wait_for_timeout(600)

    quick(hamin, "수학", "수학 5-1 개념")
    quick(hamin, "국어", "국어 독해 기본")
    quick(jiu, "영어", "영어 단어")
    cids = js(page, "Object.fromEntries(S.courses.map(c => [c.title, c.id]))")
    ok("교재 3개 등록(하민 2·지우 1)", len(cids) == 3, cids)

    # 특별 보상 먼저 정해 둠
    page.evaluate("ACTIONS.rewardForm('%s')" % cids["수학 5-1 개념"])
    page.wait_for_timeout(350)
    page.fill('form[data-form=reward] input[name=text]', "가족 영화관 나들이")
    page.click('.reward-picks label:nth-child(2) input')
    page.click('form[data-form=reward] [type=submit]')
    page.wait_for_timeout(500)
    ok("특별 보상 저장", js(page, "courseOf('%s').reward.text" % cids["수학 5-1 개념"]) == "가족 영화관 나들이")

    math_tasks = js(page, "tasksOf(courseOf('%s')).slice().sort((a,b)=>a.date.localeCompare(b.date)).map(t => t.id)" % cids["수학 5-1 개념"])
    kor_tasks = js(page, "tasksOf(courseOf('%s')).slice().sort((a,b)=>a.date.localeCompare(b.date)).map(t => t.id)" % cids["국어 독해 기본"])
    eng_tasks = js(page, "tasksOf(courseOf('%s')).slice().sort((a,b)=>a.date.localeCompare(b.date)).map(t => t.id)" % cids["영어 단어"])
    ok("교재마다 오늘 포함 4일 학습 생성", len(math_tasks) == 4 and len(kor_tasks) == 4 and len(eng_tasks) == 4, (len(math_tasks), len(kor_tasks), len(eng_tasks)))

    # ---------- 1) 학습 완료 · 25% 프로젝트 보상 · 취소·재완료 중복 방지 ----------
    page.evaluate("ACTIONS.toggleDone('%s')" % math_tasks[0])
    page.wait_for_timeout(450)
    st = js(page, """({earned: pointEarned('%s'), bal: pointBalance('%s'), awards: S.pointAwards.map(a => ({key:a.key, kind:a.kind, amount:a.amount, active:a.active})), toast: document.getElementById('toast').innerText})""" % (hamin, hamin))
    ok("학습 1개 완료 → 별 5개 + 25% 도달 → 별 20개 적립(합 25)",
       st["earned"] == 25 and st["bal"] == 25 and sum(1 for a in st["awards"] if a["kind"] == "task" and a["amount"] == 5 and a["active"]) == 1
       and any(a["kind"] == "proj" and a["amount"] == 20 and a["active"] for a in st["awards"]), st)
    ok("완료 알림에 받은 별 안내", "별 25개" in st["toast"], st["toast"])

    # 여정 상세에 별 포인트 획득 표시(25% 하나만)
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=1; UI.page=''; render({keepScroll:false}); ACTIONS.projectOpen('%s')" % cids["수학 5-1 개념"])
    page.wait_for_timeout(500)
    jd1 = page.evaluate("""() => ({ bands: [...document.querySelectorAll('.pj-band')].map(e => e.innerText.trim()),
        got: document.querySelectorAll('.pj-band.got').length, earnedStars: document.querySelectorAll('.pj-stop .pj-star.earned').length,
        stars: document.querySelectorAll('.pj-stop .pj-star').length, text: document.getElementById('main').innerText })""")
    ok("여정 상세: 도착 지점 별 4곳 + 25% 한 곳 '20개 받음' + 별 획득 표시",
       jd1["stars"] == 4 and jd1["got"] == 1 and jd1["earnedStars"] == 1
       and jd1["bands"] == ["★ 20개 받음", "★ 30개", "★ 50개", "★ 100개"], jd1["bands"])
    ok("여정 상세에 별 포인트 안내(3단계 문구 없음)", "별 포인트" in jd1["text"] and "3단계" not in jd1["text"])
    snap(page, "stage3qa-journey-points-iphone")

    # 완료 취소 → 학습 포인트만 회수, 프로젝트 25% 보상은 유지
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false}); ACTIONS.toggleDone('%s')" % math_tasks[0])
    page.wait_for_timeout(450)
    st2 = js(page, """({earned: pointEarned('%s'), bal: pointBalance('%s'), task: pointAwardByKey('task:%s').active, proj: pointAwardByKey('proj:%s:25:%s').active, negative: S.pointAwards.some(a => a.amount < 0)})""" % (hamin, hamin, math_tasks[0], cids["수학 5-1 개념"], hamin))
    ok("완료 취소: 학습 별만 회수(25→20), 프로젝트 25% 보상은 유지·음수 없음", st2["earned"] == 20 and st2["task"] == 0 and st2["proj"] == 1 and not st2["negative"], st2)

    # 다시 완료 → 같은 기록을 되살릴 뿐 중복 지급 없음
    page.evaluate("ACTIONS.toggleDone('%s')" % math_tasks[0])
    page.wait_for_timeout(450)
    st3 = js(page, """({earned: pointEarned('%s'), taskRecs: S.pointAwards.filter(a => a.key === 'task:%s').length, proj25Recs: S.pointAwards.filter(a => a.kind === 'proj' && a.band === 25).length})""" % (hamin, math_tasks[0]))
    ok("재완료해도 중복 지급 없음(같은 학습·25% 기록 각 1개, 합 25)", st3["earned"] == 25 and st3["taskRecs"] == 1 and st3["proj25Recs"] == 1, st3)

    # already-done task completeTask 반복 호출에도 중복 없음
    dup = js(page, """() => { const t = S.tasks.find(x => x.id === '%s'); completeTask(t); completeTask(t); return pointEarned('%s'); }""" % (math_tasks[0], hamin))
    ok("이미 완료한 학습을 다시 완료 처리해도 중복 지급 없음", dup == 25, dup)

    # 두 번째 학습 완료 → 오늘 모두 완료 보너스 10 + 국어 25% 20
    page.evaluate("ACTIONS.toggleDone('%s')" % kor_tasks[0])
    page.wait_for_timeout(450)
    st4 = js(page, """({earned: pointEarned('%s'), today: pointAwardByKey('today:%s:' + TODAY()), task2: pointAwardByKey('task:%s'), projKor: pointAwardByKey('proj:%s:25:%s')})""" % (hamin, hamin, kor_tasks[0], cids["국어 독해 기본"], hamin))
    ok("오늘의 학습 모두 완료 → 보너스 별 10개 + 국어 25% 20개(합 60)",
       st4["earned"] == 60 and st4["today"] and st4["today"]["active"] == 1 and st4["today"]["amount"] == 10
       and st4["projKor"] and st4["projKor"]["active"] == 1 and st4["projKor"]["amount"] == 20, st4)

    # 오늘 보너스 조건이 깨지면 회수, 다시 채우면 되살아남(중복 없음)
    page.evaluate("ACTIONS.toggleDone('%s')" % kor_tasks[0])
    page.wait_for_timeout(400)
    st5 = js(page, """({earned: pointEarned('%s'), todayActive: pointAwardByKey('today:%s:' + TODAY()).active, korTask: pointAwardByKey('task:%s').active})""" % (hamin, hamin, kor_tasks[0]))
    ok("오늘 모두 완료 조건이 깨지면 학습 별 + 보너스만 회수(60→45, 프로젝트 25% 유지)", st5["earned"] == 45 and st5["todayActive"] == 0 and st5["korTask"] == 0, st5)
    page.evaluate("ACTIONS.toggleDone('%s')" % kor_tasks[0])
    page.wait_for_timeout(400)
    st6 = js(page, """({earned: pointEarned('%s'), todayRecs: S.pointAwards.filter(a => a.kind === 'today').length, taskRecs: S.pointAwards.filter(a => a.key === 'task:%s').length})""" % (hamin, kor_tasks[0]))
    ok("다시 모두 완료해도 같은 날짜 보너스·학습 기록 재사용(중복 없음, 60)", st6["earned"] == 60 and st6["todayRecs"] == 1 and st6["taskRecs"] == 1, st6)

    # ---------- 2) 프로젝트 50·75·100% 보상 + 역행 후 재도달 중복 방지 ----------
    def complete_task(tid):
        page.evaluate("() => { const t = S.tasks.find(x => x.id === '%s'); completeTask(t); save({keepScroll:true}); }" % tid)
        page.wait_for_timeout(120)

    complete_task(math_tasks[1])  # 4/8 = 50%
    s50 = js(page, "({earned: pointEarned('%s'), rec: S.pointAwards.filter(a => a.kind === 'proj' && a.band === 50).length, amt: (pointAwardByKey('proj:%s:50:%s') || {}).amount})" % (hamin, cids["수학 5-1 개념"], hamin))
    ok("프로젝트 50% 달성 → 별 30개 적립", s50["earned"] == 95 and s50["rec"] == 1 and s50["amt"] == 30, s50)
    complete_task(math_tasks[2])  # 6/8 = 75%
    s75 = js(page, "({earned: pointEarned('%s'), rec: S.pointAwards.filter(a => a.kind === 'proj' && a.band === 75).length, amt: (pointAwardByKey('proj:%s:75:%s') || {}).amount})" % (hamin, cids["수학 5-1 개념"], hamin))
    ok("프로젝트 75% 달성 → 별 50개 적립", s75["earned"] == 150 and s75["rec"] == 1 and s75["amt"] == 50, s75)
    complete_task(math_tasks[3])  # 8/8 = 100%
    s100 = js(page, "({earned: pointEarned('%s'), rec: S.pointAwards.filter(a => a.kind === 'proj' && a.band === 100).length, amt: (pointAwardByKey('proj:%s:100:%s') || {}).amount, status: courseOf('%s').status, pct: projectStats(courseOf('%s')).pct})" % (hamin, cids["수학 5-1 개념"], hamin, cids["수학 5-1 개념"], cids["수학 5-1 개념"]))
    ok("프로젝트 완주(100%) → 별 100개 적립·교재 완료", s100["earned"] == 255 and s100["rec"] == 1 and s100["amt"] == 100 and s100["pct"] == 100, s100)

    # 진도 내려갔다가 다시 올라와도 재지급 없음
    page.evaluate("() => { const t = S.tasks.find(x => x.id === '%s'); undotask(t); }" % math_tasks[3])
    page.wait_for_timeout(300)
    back = js(page, "({earned: pointEarned('%s'), pct: projectStats(courseOf('%s')).pct, p100: pointAwardByKey('proj:%s:100:%s').active, task4: pointAwardByKey('task:%s').active})" % (hamin, cids["수학 5-1 개념"], cids["수학 5-1 개념"], hamin, math_tasks[3]))
    ok("진도가 75%로 내려가도 완주 보상은 유지(학습 별만 회수)", back["earned"] == 250 and back["pct"] == 75 and back["p100"] == 1 and back["task4"] == 0, back)
    page.evaluate("() => { const t = S.tasks.find(x => x.id === '%s'); completeTask(t); }" % math_tasks[3])
    page.wait_for_timeout(300)
    again = js(page, "({earned: pointEarned('%s'), rec100: S.pointAwards.filter(a => a.kind === 'proj' && a.band === 100 && a.refId === '%s').length, rec25: S.pointAwards.filter(a => a.kind === 'proj' && a.band === 25 && a.refId === '%s').length})" % (hamin, cids["수학 5-1 개념"], cids["수학 5-1 개념"]))
    ok("다시 100%로 올라와도 받은 구간 재지급 없음(255 유지·기록 각 1개)", again["earned"] == 255 and again["rec100"] == 1 and again["rec25"] == 1, again)

    # 여정 상세 최종: 4구간 모두 획득 + 완주 보상 열림
    page.evaluate("ACTIONS.projectOpen('%s')" % cids["수학 5-1 개념"])
    page.wait_for_timeout(500)
    jd2 = page.evaluate("""() => ({ bands: [...document.querySelectorAll('.pj-band')].map(e => e.innerText.trim()),
        got: document.querySelectorAll('.pj-band.got').length, earnedStars: document.querySelectorAll('.pj-stop .pj-star.earned').length,
        finish: (document.querySelector('.pj-finish-box') || {}).innerText || '', text: document.getElementById('main').innerText })""")
    ok("여정 상세: 네 지점 모두 '받음' 표시·별 획득 표시 4개",
       jd2["got"] == 4 and jd2["earnedStars"] == 4 and all("받음" in b for b in jd2["bands"])
       and any("20개" in b for b in jd2["bands"]) and any("30개" in b for b in jd2["bands"]) and any("50개" in b for b in jd2["bands"]) and any("100개" in b for b in jd2["bands"]), jd2["bands"])
    ok("완주 상자: 완주했어요 + 완주 별 100개 받았어요 + 특별 보상 열림",
       "완주했어요" in jd2["finish"] and "완주 별 100개" in jd2["finish"] and "받았어요" in jd2["finish"]
       and "열렸어요" in jd2["text"] and "가족 영화관 나들이" in jd2["text"], jd2["finish"])
    snap(page, "stage3qa-journey-complete-iphone")
    page.evaluate("ACTIONS.projectBack(); UI.phase='전체'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    card = page.evaluate("""() => { const r = [...document.querySelectorAll('.course-row.project-row')].find(x => x.innerText.includes('수학 5-1 개념'));
        return { text: r ? r.innerText : '', star: r ? !!r.querySelector('.pj-points-line img') : false }; }""")
    ok("배움 여정 목록 카드에 모은 별 표시(프로젝트에서 받은 200개)", card["star"] and "모은 별 200개" in card["text"], card["text"][:120])
    snap(page, "stage3qa-journey-list-iphone")

    # ---------- 3) 자녀별 독립 · 순위/경쟁 없음 · 벌점 없음 ----------
    ok("지우는 아직 0개(하민과 독립)", js(page, "pointBalance('%s') === 0 && pointBalance('%s') === 255" % (jiu, hamin)))
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % jiu)
    page.wait_for_timeout(450)
    page.evaluate("ACTIONS.toggleDone('%s')" % eng_tasks[0])
    page.wait_for_timeout(450)
    ind = js(page, "({jiu: pointBalance('%s'), hamin: pointBalance('%s'), jToday: !!(pointAwardByKey('today:%s:' + TODAY()) && pointAwardByKey('today:%s:' + TODAY()).active), hToday: !!(pointAwardByKey('today:%s:' + TODAY()) && pointAwardByKey('today:%s:' + TODAY()).active)})" % (jiu, hamin, jiu, jiu, hamin, hamin))
    ok("지우 학습 완료 → 지우는 자기 몫(5+25% 20+오늘 모두 10=35)만, 하민 255 그대로(자녀별 독립)",
       ind["jiu"] == 35 and ind["hamin"] == 255 and ind["jToday"] and ind["hToday"], ind)
    # 지우 비활성화 테스트를 위해 하민·지우 모두 오늘 할 일이 남아있는지 확인: 지우는 영어 1개뿐이라 오늘 모두 완료 아님 (4일 중 1일차 하나만 오늘?)
    # (영어 단어 course 는 오늘 할 학습 1개만 있고 나머지는 다른 날 → 지우의 오늘 학습 1개가 모두 완료되어 보너스가 붙을 수도 있음)
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    par0 = page.evaluate("""() => ({ chips: [...document.querySelectorAll('.point-chip')].map(e => e.innerText.replace(/\\s+/g, ' ').trim()),
        text: document.getElementById('main').innerText, bal: S.kids.map(k => [k.name, pointBalance(k.id)]) })""")
    ok("부모 오늘 화면: 아이별 보유 별 포인트 각각 표시·순위 문구 없음",
       any("하민" in c and "255" in c for c in par0["chips"]) and any("지우" in c for c in par0["chips"])
       and all(x not in par0["text"] for x in ["순위", "등수", "1위"]), (par0["chips"], par0["bal"]))
    snap(page, "stage3qa-today-parent-iphone")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    kidhome = page.evaluate("""() => ({ band: (document.querySelector('.star-band') || {}).innerText || '', stars: document.querySelectorAll('.star-tag').length,
        bonus: (document.querySelector('.study-bonus-line') || {}).innerText || '', text: document.getElementById('main').innerText })""")
    ok("아이 오늘 화면: 보유 별 포인트 띠 + 학습 카드 별 표시(3단계 안내 없음)",
       "보유 별 포인트" in kidhome["band"] and "255" in kidhome["band"] and kidhome["stars"] >= 2 and "3단계" not in kidhome["text"], kidhome["band"][:80])
    ok("오늘 학습 모두 마침 안내 표시", "모두 마쳤어요" in kidhome["bonus"] and "10개" in kidhome["bonus"], kidhome["bonus"])
    snap(page, "stage3qa-today-kid-iphone")

    # ---------- 4) 포인트 비활성화 토글 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.settings()")
    page.wait_for_timeout(400)
    stext = sheet(page)
    ok("설정에 별 포인트 영역(사용 토글·지급량 고치기·기본값 안내)",
       "별 포인트" in stext and "사용 켜짐" in stext and "지급량 고치기" in stext and "학습 1개 5" in stext and "완주 100" in stext, stext[:120])
    snap(page, "stage3qa-settings-points-iphone")
    page.evaluate("ACTIONS.pointToggle()")
    page.wait_for_timeout(500)
    ok("별 포인트 끄기 → pointsEnabled=false, 잔액 기록은 유지", js(page, "S.pointsEnabled === false && pointBalance('%s') === 255 && pointBalance('%s') > 0" % (hamin, jiu)))
    page.evaluate("ACTIONS.close(); UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    off_par = page.evaluate("""() => ({ chips: document.querySelectorAll('.point-chip').length, text: document.getElementById('main').innerText })""")
    ok("꺼진 부모 오늘 화면: 별 포인트 UI 숨김", off_par["chips"] == 0 and "보유 별 포인트" not in off_par["text"], off_par["chips"])
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    off_wish_par = page.evaluate("""() => ({ wallet: !!document.querySelector('.star-wallet'), items: document.querySelectorAll('.wish-item').length,
        reqs: !!document.querySelector('.wish-reqs'), groups: document.querySelectorAll('.wish-group').length,
        tiles: document.querySelectorAll('.wish-tile').length, text: document.getElementById('main').innerText })""")
    ok("꺼진 소원함(부모): 별 지갑·보상 카드·신청 관리 숨김, 2열 카드 틀 유지",
       not off_wish_par["wallet"] and off_wish_par["items"] == 0 and not off_wish_par["reqs"] and off_wish_par["groups"] == 2 and off_wish_par["tiles"] == 4, off_wish_par)
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    off_kid = page.evaluate("""() => ({ band: !!document.querySelector('.star-band'), star: document.querySelectorAll('.star-tag').length, text: document.getElementById('main').innerText })""")
    ok("꺼진 아이 오늘 화면: 별 띠·별 표시 숨김(문구 없음)", not off_kid["band"] and off_kid["star"] == 0 and "별 포인트" not in off_kid["text"], off_kid["band"])

    # 꺼진 동안 완료한 개인 학습은 적립되지 않았다가, 다시 켜면 오늘 완료분이 반영됨
    page.evaluate("""() => { const k = S.kids.find(x => x.id === '%s');
        S.tasks.push({ id: UID(), u: Date.now(), course: '', child: k.id, date: TODAY(), qty: 1, actual: 0, status: 'todo', time: '', endTime: '', order: 0, seq: 99, label: '꺼진 동안 개인 학습', personal: 1, minutes: 0, photo: '', started: 0, finished: '' });
        save({keepScroll:true}); }""" % jiu)
    page.wait_for_timeout(300)
    tid_off = js(page, "S.tasks.find(t => t.label === '꺼진 동안 개인 학습').id")
    before_off = js(page, "pointEarned('%s')" % jiu)
    page.evaluate("ACTIONS.toggleDone('%s')" % tid_off)
    page.wait_for_timeout(400)
    mid_off = js(page, "({earned: pointEarned('%s'), rec: S.pointAwards.filter(a => a.refId === '%s').length})" % (jiu, tid_off))
    ok("꺼져 있는 동안 완료한 학습에는 별을 주지 않음", mid_off["earned"] == before_off and mid_off["rec"] == 0, mid_off)
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.pointToggle()")
    page.wait_for_timeout(500)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(300)
    on_again = js(page, "({on: S.pointsEnabled, earned: pointEarned('%s'), rec: S.pointAwards.filter(a => a.refId === '%s').length, bal: pointBalance('%s')})" % (jiu, tid_off, jiu))
    ok("다시 켜면 오늘 완료한 학습의 별도 함께 챙김(+5)", on_again["on"] is True and on_again["rec"] == 1 and on_again["earned"] == before_off + 5, on_again)
    page.evaluate("UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    ok("다시 켜면 아이 오늘 화면에 별 띠가 돌아옴", page.evaluate("!!document.querySelector('.star-band') && document.querySelector('.star-band').innerText.includes('255')"))

    # ---------- 5) 지급량 설정 수정 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; render({keepScroll:false}); ACTIONS.pointCfgForm()")
    page.wait_for_timeout(450)
    cfgform = page.evaluate("""() => { const f = document.querySelector('form[data-form=pointCfg]'); if (!f) return null;
        return { v: { task: f.elements.task.value, allToday: f.elements.allToday.value, p25: f.elements.p25.value, p50: f.elements.p50.value, p75: f.elements.p75.value, p100: f.elements.p100.value } }; }""")
    ok("지급량 양식: 기본값 6칸 표시", cfgform and cfgform["v"] == {"task": "5", "allToday": "10", "p25": "20", "p50": "30", "p75": "50", "p100": "100"}, cfgform)
    page.fill('form[data-form=pointCfg] input[name=task]', "-1")
    page.click('form[data-form=pointCfg] [type=submit]')
    page.wait_for_timeout(300)
    err = page.evaluate("() => (document.querySelector('form[data-form=pointCfg] .form-err') || {}).innerText || ''")
    ok("지급량에 음수는 거절", "0~9999" in err and js(page, "pointCfg().task === 5"), err[:80])
    for k, v in (("task", "7"), ("allToday", "12"), ("p25", "22"), ("p50", "32"), ("p75", "52"), ("p100", "102")):
        page.fill('form[data-form=pointCfg] input[name=%s]' % k, v)
    page.click('form[data-form=pointCfg] [type=submit]')
    page.wait_for_timeout(500)
    ok("지급량 수정 저장(7/12/22/32/52/102)", js(page, "pointCfg()") == {"task": 7, "allToday": 12, "p25": 22, "p50": 32, "p75": 52, "p100": 102}, js(page, "pointCfg()"))

    # 새 지급량은 다음에 받는 별부터(이미 받은 255는 그대로)
    ok("이미 받은 별은 지급량을 바꿔도 그대로(255)", js(page, "pointBalance('%s') === 255" % hamin))
    tp = js(page, "(() => { const t = { id: UID(), u: Date.now(), course: '', child: '%s', date: TODAY(), qty: 1, actual: 0, status: 'todo', personal: 1, label: '새 지급량 확인' }; S.tasks.push(t); completeTask(t); return { amt: pointAwardByKey('task:' + t.id).amount, earned: pointEarned('%s') }; })()" % (jiu, jiu))
    ok("새 지급량 적용: 새로 완료한 학습은 별 7개", tp["amt"] == 7, tp)

    # ---------- 6) 소원함: 기본 보상 · 부모 추가/수정/삭제 ----------
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    wp = page.evaluate("""() => ({ items: document.querySelectorAll('.wish-item').length, titles: [...document.querySelectorAll('.wish-item-title')].map(e => e.innerText),
        costs: [...document.querySelectorAll('.wish-item-cost')].map(e => e.innerText.replace(/\\s+/g, ' ').trim()),
        wallet: (document.querySelector('.star-wallet') || {}).innerText || '', editBtns: document.querySelectorAll('.wish-item [data-a=wishForm]').length,
        delBtns: document.querySelectorAll('.wish-item [data-a=wishDelete]').length, addBtn: !!document.querySelector('[data-a=wishForm]'),
        askBtns: document.querySelectorAll('[data-a=wishAsk]').length, groups: document.querySelectorAll('.wish-group').length })""")
    ok("부모 소원함: 기본 보상 5장 + 고치기/지우기/보상 추가 버튼, 신청 버튼은 없음",
       wp["items"] == 5 and wp["editBtns"] == 5 and wp["delBtns"] == 5 and wp["addBtn"] and wp["askBtns"] == 0 and wp["groups"] == 2, wp)
    ok("부모 소원함: 아이별 보유 별 포인트 카드 표시(하민 255, 지우)", "255" in wp["wallet"] and "하민" in wp["wallet"] and "지우" in wp["wallet"], wp["wallet"][:120])
    snap(page, "stage3qa-wish-parent-iphone")

    # 추가
    page.evaluate("ACTIONS.wishForm()")
    page.wait_for_timeout(400)
    wform = page.evaluate("() => ({ icons: document.querySelectorAll('.reward-picks label').length, title: !!document.querySelector('form[data-form=wish]') })")
    ok("부모 보상 양식: 아이콘 6종 + 이름·별 포인트", wform["icons"] == 6 and wform["title"], wform)
    page.fill('form[data-form=wish] input[name=title]', "테마파크 가기")
    page.fill('form[data-form=wish] input[name=cost]', "30")
    page.click('.reward-picks label:nth-child(4) input')
    snap(page, "stage3qa-wish-form-iphone")
    page.click('form[data-form=wish] [type=submit]')
    page.wait_for_timeout(500)
    wid_new = js(page, "(S.wishes.find(w => w.title === '테마파크 가기') || {}).id")
    ok("부모 보상 추가", bool(wid_new) and js(page, "S.wishes.length === 6"))
    # 수정
    page.evaluate("ACTIONS.wishForm('%s')" % wid_new)
    page.wait_for_timeout(400)
    page.fill('form[data-form=wish] input[name=title]', "테마파크 나들이")
    page.fill('form[data-form=wish] input[name=cost]', "35")
    page.click('form[data-form=wish] [type=submit]')
    page.wait_for_timeout(500)
    wedit = js(page, "(() => { const w = (S.wishes || []).find(x => x.id === '%s'); return { t: w.title, c: w.cost, i: w.icon }; })()" % wid_new)
    ok("부모 보상 수정(이름·별 포인트·아이콘)", wedit["t"] == "테마파크 나들이" and wedit["c"] == 35 and wedit["i"] == "rew-crown", wedit)
    # 삭제(임시 보상)
    page.evaluate("ACTIONS.wishForm()")
    page.wait_for_timeout(350)
    page.fill('form[data-form=wish] input[name=title]', "지울 보상")
    page.fill('form[data-form=wish] input[name=cost]', "15")
    page.click('form[data-form=wish] [type=submit]')
    page.wait_for_timeout(450)
    wid_del = js(page, "(S.wishes.find(w => w.title === '지울 보상') || {}).id")
    page.evaluate("ACTIONS.wishDelete('%s')" % wid_del)
    page.wait_for_timeout(350)
    page.click('#modal [data-a=confirmOk]')
    page.wait_for_timeout(450)
    ok("부모 보상 삭제(지운 보상은 목록에서 빠지고 나머지 유지)", js(page, "!S.wishes.some(w => w.id === '%s') && S.wishes.length === 6" % wid_del))

    # ---------- 7) 아이 소원 신청 · 중복/잔액 초과 차단 · 취소 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    wc = page.evaluate("""() => ({ wallet: (document.querySelector('.star-wallet') || {}).innerText || '', items: document.querySelectorAll('.wish-item').length,
        edit: document.querySelectorAll('.wish-item [data-a=wishForm]').length, ask: document.querySelectorAll('[data-a=wishAsk]').length,
        disabled: [...document.querySelectorAll('[data-a=wishAsk]')].filter(b => b.disabled).length,
        mine: !!document.querySelector('.wish-reqs'), balance: (document.querySelector('.star-balance') || {}).innerText || '' })""")
    ok("아이 소원함: 보유 별·보상 카드·신청 버튼만 있고 편집 버튼은 없음",
       "보유 별 포인트" in wc["wallet"] and "255" in wc["balance"] and wc["items"] == 6 and wc["ask"] == 6 and wc["edit"] == 0, wc)
    ok("아이 소원함: 지금 잔액으로 모두 신청 가능(비활성 없음)", wc["disabled"] == 0, wc["disabled"])
    ok("아이 화면에 개발 단계 안내 없음(소원함)", all(x not in txt(page) for x in ["3단계", "3~4단계", "준비 중", "다음 단계"]), txt(page)[:120])
    snap(page, "stage3qa-wish-kid-iphone")

    # 신청 (좋아하는 간식 10개)
    w_snack = js(page, "(S.wishes.find(w => w.title === '좋아하는 간식') || {}).id")
    page.evaluate("ACTIONS.wishAsk('%s')" % w_snack)
    page.wait_for_timeout(400)
    asktxt = sheet(page)
    ok("소원 신청 양식: 필요한 별·쓸 수 있는 별 안내 + 메모", "필요한 별 10개" in asktxt and "지금 쓸 수 있는 별 255개" in asktxt and "부모님 승인" in asktxt, asktxt[:120])
    page.fill('form[data-form=wishAsk] textarea[name=note]', "가족이랑 같이 먹고 싶어요")
    snap(page, "stage3qa-wish-ask-sheet-iphone")
    page.click('form[data-form=wishAsk] [type=submit]')
    page.wait_for_timeout(550)
    rq1 = js(page, "(() => { const r = S.wishReqs[S.wishReqs.length - 1]; return { status: r.status, charged: r.charged, cost: r.cost, child: r.child, note: r.childNote, bal: pointBalance('%s'), avail: pointAvailable('%s'), pend: pointPending('%s'), earned: pointEarned('%s') }; })()" % (hamin, hamin, hamin, hamin))
    ok("소원 신청 → 승인 대기 등록(신청 시 차감 없음, 10개 홀드)",
       rq1["status"] == "pending" and rq1["charged"] == 0 and rq1["cost"] == 10 and rq1["child"] == hamin and rq1["note"] == "가족이랑 같이 먹고 싶어요"
       and rq1["bal"] == 255 and rq1["avail"] == 245 and rq1["pend"] == 10 and rq1["earned"] == 255, rq1)
    req1 = js(page, "S.wishReqs[S.wishReqs.length - 1].id")
    page.wait_for_timeout(200)
    kidreq = page.evaluate("""() => ({ text: document.getElementById('main').innerText, cancel: !!document.querySelector('[data-a=wishCancel]'), chip: (document.querySelector('.wish-req .chip') || {}).innerText || '' })""")
    ok("아이 소원함에 내 신청(승인 대기·신청 취소) 표시", "승인 대기" in kidreq["text"] and kidreq["cancel"] and "가족이랑 같이 먹고 싶어요" in kidreq["text"], kidreq["chip"])

    # 같은 소원 중복 신청 차단
    page.evaluate("ACTIONS.wishAsk('%s')" % w_snack)
    page.wait_for_timeout(400)
    dup_ask = page.evaluate("() => ({ disabled: (document.querySelector('form[data-form=wishAsk] [type=submit]') || {}).disabled || false, text: document.querySelector('#modal').innerText })")
    if page.evaluate("!!document.querySelector('form[data-form=wishAsk]')"):
        page.evaluate("document.querySelector('form[data-form=wishAsk] [type=submit]').disabled = false")
        page.click('form[data-form=wishAsk] [type=submit]')
        page.wait_for_timeout(300)
    dup_err = page.evaluate("() => (document.querySelector('form[data-form=wishAsk] .form-err') || {}).innerText || ''")
    ok("같은 소원 중복 신청 차단", js(page, "S.wishReqs.filter(r => r.status === 'pending').length") == 1 and "이미 신청" in dup_err, dup_err)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    # 잔액 초과 보상(테마파크 나들이 35는 가능하지만 30→ 잔액 255로 충분; 모자란 보상은 지우로 확인)
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % jiu)
    page.wait_for_timeout(450)
    jbal = js(page, "pointBalance('%s')" % jiu)
    # 지우 잔액보다 큰 보상 추가해서 차단 확인
    page.evaluate("UI.role='parent'; UI.device='parent'; render({keepScroll:false}); ACTIONS.wishForm()")
    page.wait_for_timeout(350)
    page.fill('form[data-form=wish] input[name=title]', "자전거")
    page.fill('form[data-form=wish] input[name=cost]', "9000")
    page.click('form[data-form=wish] [type=submit]')
    page.wait_for_timeout(450)
    w_big = js(page, "(S.wishes.find(w => w.title === '자전거') || {}).id")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % jiu)
    page.wait_for_timeout(450)
    bigbtn = page.evaluate("""() => { const card = [...document.querySelectorAll('.wish-item')].find(c => c.innerText.includes('자전거'));
        const b = card ? card.querySelector('[data-a=wishAsk]') : null;
        return { disabled: b ? b.disabled : null, need: card ? card.innerText : '', note: card ? (card.querySelector('.wish-need') || {}).innerText || '' : '' }; }""")
    ok("잔액보다 큰 보상은 신청 버튼 비활성 + 부족한 별 안내", bigbtn["disabled"] is True and ("9000" in bigbtn["need"] or "자전거" in bigbtn["need"]) and "더 모으면" in bigbtn["note"], bigbtn)
    direct = page.evaluate("""async () => { const w = (S.wishes || []).find(x => x.id === '%s'); const before = S.wishReqs.length;
        const f = document.createElement('form'); f.dataset.form = 'wishAsk'; f.dataset.id = w.id; f.dataset.child = '%s';
        f.innerHTML = '<textarea name="note"></textarea><p class="form-err"></p><button type="submit"></button>';
        document.body.appendChild(f); f.requestSubmit ? f.requestSubmit() : f.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        await new Promise(r => setTimeout(r, 250));
        const err = (f.querySelector('.form-err') || {}).innerText || ''; f.remove();
        return { err, added: S.wishReqs.length - before }; }""" % (w_big, jiu))
    ok("잔액 초과 소원은 로직에서도 거절(신청 기록 없음)", direct["added"] == 0 and "부족" in direct["err"], direct)

    # 신청 취소 → 홀드 해제
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false}); ACTIONS.wishCancel('%s')" % (hamin, req1))
    page.wait_for_timeout(450)
    canc = js(page, "(() => { const r = S.wishReqs.find(x => x.id === '%s'); return { status: r.status, charged: r.charged, bal: pointBalance('%s'), avail: pointAvailable('%s'), pend: pointPending('%s') }; })()" % (req1, hamin, hamin, hamin))
    ok("아이 신청 취소 → 대기 해제·별 그대로(홀드 없음)", canc["status"] == "canceled" and canc["charged"] == 0 and canc["bal"] == 255 and canc["avail"] == 255 and canc["pend"] == 0, canc)

    # 다시 신청
    page.evaluate("ACTIONS.wishAsk('%s')" % w_snack)
    page.wait_for_timeout(350)
    page.fill('form[data-form=wishAsk] textarea[name=note]', "이번 주말에 먹고 싶어요")
    page.click('form[data-form=wishAsk] [type=submit]')
    page.wait_for_timeout(500)
    req2 = js(page, "S.wishReqs.filter(r => r.status === 'pending')[0].id")
    ok("취소 뒤 같은 소원 다시 신청 가능(대기 1건)", bool(req2) and js(page, "S.wishReqs.filter(r => r.child === '%s' && r.status === 'pending').length === 1" % hamin), req2)

    # ---------- 8) 아이 권한 차단 (승인·반려·완료·보상 편집·포인트 설정·토글) ----------
    blocked = page.evaluate("""() => {
        const wid = S.wishes[0].id, req = S.wishReqs.find(r => r.status === 'pending').id;
        const snap = () => JSON.stringify({ w: S.wishes.length, r: S.wishReqs.map(r => r.status + ':' + r.charged), on: S.pointsEnabled, cfg: S.pointCfg });
        const before = snap();
        const outs = [];
        for (const [name, fn] of [['wishForm', () => ACTIONS.wishForm()], ['wishDelete', () => ACTIONS.wishDelete(wid)],
            ['wishApprove', () => ACTIONS.wishApprove(req)], ['wishReject', () => ACTIONS.wishReject(req)], ['wishDone', () => ACTIONS.wishDone(req)],
            ['pointToggle', () => ACTIONS.pointToggle()], ['pointCfgForm', () => ACTIONS.pointCfgForm()]]) {
            try { fn(); } catch (e) { outs.push(name + ':' + e.message); }
        }
        const after = snap();
        return { same: before === after, reqStatus: S.wishReqs.find(r => r.id === req).status, reqCharged: S.wishReqs.find(r => r.id === req).charged,
            toast: document.getElementById('toast').innerText, sheetOpen: document.querySelector('#modal').open };
    }""")
    ok("아이 권한 차단: 보상 편집·승인·반려·완료·포인트 설정·토글 모두 막힘(상태 불변)",
       blocked["same"] and blocked["reqStatus"] == "pending" and blocked["reqCharged"] == 0 and not blocked["sheetOpen"], blocked)

    # ---------- 9) 부모 승인 → 차감 → 보상 완료 / 반려(사유 메모) → 반환 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    phome = page.evaluate("""() => ({ text: document.getElementById('main').innerText, approve: !!document.querySelector('[data-a=wishApprove]'), reject: !!document.querySelector('[data-a=wishReject]') })""")
    ok("부모 오늘 화면: 승인 기다리는 소원 카드 + 승인·반려 버튼", "소원 승인을 기다려요" in phome["text"] and "이번 주말에 먹고 싶어요" in phome["text"] and phome["approve"] and phome["reject"], phome["text"][:120])
    snap(page, "stage3qa-today-parent-wish-iphone")
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ok("부모 소원함: 소원 신청 관리에 승인 대기 표시", "소원 신청 관리" in txt(page) and "승인 대기" in txt(page) and "이번 주말에 먹고 싶어요" in txt(page))
    snap(page, "stage3qa-wish-parent-pending-iphone")

    # 승인
    page.evaluate("ACTIONS.wishApprove('%s')" % req2)
    page.wait_for_timeout(500)
    apr = js(page, "(() => { const r = S.wishReqs.find(x => x.id === '%s'); return { status: r.status, charged: r.charged, bal: pointBalance('%s'), avail: pointAvailable('%s'), pend: pointPending('%s'), earned: pointEarned('%s'), spent: pointSpent('%s'), decided: r.decidedAt > 0, toast: document.getElementById('toast').innerText }; })()" % (req2, hamin, hamin, hamin, hamin, hamin))
    ok("부모 승인 → 승인 완료·확정 차감(255→245)·대기 해제",
       apr["status"] == "approved" and apr["charged"] == 1 and apr["bal"] == 245 and apr["avail"] == 245 and apr["pend"] == 0 and apr["spent"] == 10 and apr["earned"] == 255 and apr["decided"], apr)
    # 승인 후 화면에 '보상 완료' 버튼
    donebtn = page.evaluate("""() => [...document.querySelectorAll('.wish-req')].map(r => ({ t: r.innerText.slice(0, 60), done: !!r.querySelector('[data-a=wishDone]') }))""")
    ok("승인한 소원에 '보상 완료' 버튼 표시", any(d["done"] for d in donebtn), donebtn[:2])
    page.evaluate("ACTIONS.wishDone('%s')" % req2)
    page.wait_for_timeout(450)
    done = js(page, "(() => { const r = S.wishReqs.find(x => x.id === '%s'); return { status: r.status, doneAt: r.doneAt > 0, charged: r.charged, bal: pointBalance('%s') }; })()" % (req2, hamin))
    ok("보상 완료 기록 → status done·완료 시각·잔액 유지", done["status"] == "done" and done["doneAt"] and done["charged"] == 1 and done["bal"] == 245, done)

    # 반려 흐름: 아이가 '갖고 싶은 책'(40개) 신청 → 부모 반려(사유 메모) → 별 반환
    w_book = js(page, "(S.wishes.find(w => w.title === '갖고 싶은 책') || {}).id")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(400)
    page.evaluate("ACTIONS.wishAsk('%s')" % w_book)
    page.wait_for_timeout(350)
    page.click('form[data-form=wishAsk] [type=submit]')
    page.wait_for_timeout(500)
    req3 = js(page, "S.wishReqs.find(r => r.status === 'pending').id")
    hold = js(page, "({avail: pointAvailable('%s'), pend: pointPending('%s'), bal: pointBalance('%s')})" % (hamin, hamin, hamin))
    ok("두 번째 소원 신청 → 40개 홀드(잔액 245·쓸 수 있는 별 205)", hold["avail"] == 205 and hold["pend"] == 40 and hold["bal"] == 245, hold)

    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    page.evaluate("ACTIONS.wishReject('%s')" % req3)
    page.wait_for_timeout(400)
    rejtxt = sheet(page)
    ok("반려 양식: 사유 메모 + 별 반환 안내", "사유 메모" in rejtxt and "반려" in rejtxt and "그대로" in rejtxt, rejtxt[:100])
    page.fill('form[data-form=wishReject] textarea[name=memo]', "이번 달은 다음에 사자")
    snap(page, "stage3qa-wish-reject-sheet-iphone")
    page.click('form[data-form=wishReject] [type=submit]')
    page.wait_for_timeout(500)
    rej = js(page, "(() => { const r = S.wishReqs.find(x => x.id === '%s'); return { status: r.status, memo: r.memo, charged: r.charged, bal: pointBalance('%s'), avail: pointAvailable('%s'), pend: pointPending('%s'), text: document.getElementById('main').innerText }; })()" % (req3, hamin, hamin, hamin))
    ok("반려 처리 + 사유 메모 저장 + 홀드 해제(별 그대로 245·쓸 수 있는 별 245)",
       rej["status"] == "rejected" and rej["memo"] == "이번 달은 다음에 사자" and rej["charged"] == 0 and rej["bal"] == 245 and rej["avail"] == 245 and rej["pend"] == 0, rej)
    page.evaluate("() => { const d = document.querySelector('.wish-req-log'); if (d) d.open = true; }")
    page.wait_for_timeout(150)
    rejlog = txt(page)
    ok("부모 소원함 지난 신청 로그에 반려·사유 표시", "지난 소원 신청" in rejlog and "반려" in rejlog and "이번 달은 다음에 사자" in rejlog, rejlog[:120])

    # 승인 후 취소 불가·이미 처리한 신청 재처리 불가
    again2 = js(page, """() => { const r = S.wishReqs.find(x => x.id === '%s'); ACTIONS.wishApprove('%s'); const a = r.status; ACTIONS.wishReject('%s'); return { status: r.status, same: a === r.status }; }""" % (req2, req2, req2))
    ok("이미 처리한 소원은 다시 승인·반려되지 않음", again2["status"] == "done", again2)

    # ---------- 10) 적립 내역(받은 별·쓴 별) 표시 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    plog = page.evaluate("""() => { const d = document.querySelector('.point-log'); if (d) d.open = true;
        const items = [...document.querySelectorAll('.plog-list li')].map(li => li.innerText.replace(/\\s+/g, ' ').trim());
        return { summary: (document.querySelector('.point-log summary') || {}).innerText || '', items, logItems: pointLogItems('%s').map(x => x.label) }; }""" % hamin)
    ok("아이 소원함 적립 내역: 학습 완료·오늘 모두 완료·배움 여정·소원 사용 표시",
       any("학습 완료" in i and "+5" in i for i in plog["items"]) and any("오늘 모두 완료" in i and "+10" in i for i in plog["items"])
       and any("배움 여정" in i and "+100" in i for i in plog["items"]) and any("소원 사용" in i and "-10" in i for i in plog["items"]), plog["items"][:4])
    snap(page, "stage3qa-wish-kid-log-iphone")

    # ---------- 11) 음수 방어: 잔액을 다 쓴 뒤 학습을 취소해도 0 아래로 내려가지 않음 ----------
    # 하민 잔액(245)을 정확히 쓰는 소원을 만들어 승인 → 잔액 0, 그 뒤 학습 하나 취소
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(300)
    bal_before = js(page, "pointBalance('%s')" % hamin)
    page.evaluate("ACTIONS.wishForm()")
    page.wait_for_timeout(300)
    page.fill('form[data-form=wish] input[name=title]', "큰 소원")
    page.fill('form[data-form=wish] input[name=cost]', str(bal_before))
    page.click('form[data-form=wish] [type=submit]')
    page.wait_for_timeout(400)
    w_all = js(page, "(S.wishes.find(w => w.title === '큰 소원') || {}).id")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false}); ACTIONS.wishAsk('%s')" % (hamin, w_all))
    page.wait_for_timeout(350)
    page.click('form[data-form=wishAsk] [type=submit]')
    page.wait_for_timeout(450)
    req_all = js(page, "S.wishReqs.find(r => r.status === 'pending').id")
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false}); ACTIONS.wishApprove('%s')" % req_all)
    page.wait_for_timeout(450)
    zero = js(page, "({bal: pointBalance('%s'), spent: pointSpent('%s'), earned: pointEarned('%s')})" % (hamin, hamin, hamin))
    ok("잔액 전부 사용 승인 → 잔액 0", zero["bal"] == 0 and zero["spent"] == zero["earned"], zero)
    # 이제 완료한 학습 하나를 취소하면 지급 별이 쓴 별보다 적어짐(원시값 음수) → 잔액은 0 유지
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.toggleDone('%s')" % math_tasks[2])
    page.wait_for_timeout(450)
    neg = js(page, "({bal: pointBalance('%s'), raw: pointEarned('%s') - pointSpent('%s'), earned: pointEarned('%s'), spent: pointSpent('%s'), anyNeg: S.pointAwards.some(a => a.amount < 0)})" % (hamin, hamin, hamin, hamin, hamin))
    ok("쓴 별보다 받은 별이 적어져도 잔액은 0 아래로 내려가지 않음(음수 방어)",
       neg["bal"] == 0 and neg["raw"] < 0 and not neg["anyNeg"], neg)

    # ---------- 12) 예전 데이터 호환·기기 병합 ----------
    merge = page.evaluate("""() => {
        const a = normalize(JSON.parse(JSON.stringify(S)));
        const b = JSON.parse(JSON.stringify(a));
        b.stamp = (a.stamp || 0) + 5000;
        b.pointAwards.push({ id: 'pa-x', key: 'task:x', child: a.kids[0].id, kind: 'task', amount: 5, title: '병합 확인', date: TODAY(), active: 1, u: Date.now() + 9000 });
        b.wishes.push({ id: 'w-x', title: '병합 보상', cost: 12, icon: 'rew-gift', u: Date.now() + 9000 });
        const m = mergeState(a, b);
        return { awards: m.pointAwards.some(x => x.id === 'pa-x'), wishes: m.wishes.some(x => x.id === 'w-x'), cfg: m.pointCfg, on: m.pointsEnabled, reqs: m.wishReqs.length };
    }""")
    ok("기기 병합에도 별 포인트 지급 기록·보상·설정 유지", merge["awards"] and merge["wishes"] and merge["cfg"]["task"] == 7 and merge["on"] is True and merge["reqs"] >= 3, merge)

    # 넘침·오류 (아이폰)
    ov = {}
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(400); ov["parent_home"] = overflow(page)
    page.evaluate("UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(400); ov["journey"] = overflow(page)
    page.evaluate("ACTIONS.projectOpen('%s')" % cids["국어 독해 기본"])
    page.wait_for_timeout(400); ov["detail"] = overflow(page)
    page.evaluate("window.scrollTo(0, 800)"); page.wait_for_timeout(200); ov["detail2"] = overflow(page)
    page.evaluate("window.scrollTo(0, 0); UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450); ov["wish_parent"] = overflow(page)
    page.evaluate("ACTIONS.wishForm()")
    page.wait_for_timeout(350); ov["wish_form_sheet"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close(); ACTIONS.wishForm('%s')" % w_snack)
    page.wait_for_timeout(350); ov["wish_edit_sheet"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close(); ACTIONS.settings()")
    page.wait_for_timeout(350); ov["settings_sheet"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close(); ACTIONS.pointCfgForm()")
    page.wait_for_timeout(350); ov["cfg_sheet"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close()")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450); ov["kid_home"] = overflow(page)
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450); ov["wish_kid"] = overflow(page)
    page.evaluate("ACTIONS.wishAsk('%s')" % w_snack)
    page.wait_for_timeout(350); ov["wish_ask_sheet"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close()")
    ok("아이폰 375 가로 넘침 0(부모·여정·상세·소원함·아이·폼)", all(v == 0 for v in ov.values()), ov)

    # 모든 화면 그림 점검 (깨진 이미지 0)
    broken = {}

    def audit(label, code):
        page.evaluate(code)
        page.wait_for_timeout(350)
        broken[label] = page.evaluate("""async () => { const imgs = [...document.querySelectorAll('img')]; await new Promise(r => setTimeout(r, 450));
            return imgs.filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src')); }""")

    audit("parent_home", "UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    audit("kid_home", "UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin)
    audit("wish_parent", "UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})")
    audit("wish_kid", "UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    audit("journey_detail", "UI.role='parent'; UI.device='parent'; UI.page=''; UI.tab=1; render({keepScroll:false}); ACTIONS.projectOpen('%s')" % cids["수학 5-1 개념"])
    audit("journey_list", "UI.page=''; UI.tab=1; render({keepScroll:false})")
    ok("모든 화면에서 깨진 이미지 0", all(not v for v in broken.values()), broken)

    # ---------- 13) 아이패드 768 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ip = {"parent_home": overflow(page)}
    snap(page, "stage3qa-today-parent-ipad")
    page.evaluate("ACTIONS.projectOpen('%s')" % cids["수학 5-1 개념"])
    page.wait_for_timeout(450); ip["detail"] = overflow(page)
    snap(page, "stage3qa-journey-ipad")
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450); ip["wish_parent"] = overflow(page)
    snap(page, "stage3qa-wish-parent-ipad")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450); ip["wish_kid"] = overflow(page)
    snap(page, "stage3qa-wish-kid-ipad")
    page.evaluate("UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450); ip["kid_home"] = overflow(page)
    snap(page, "stage3qa-today-kid-ipad")
    ok("아이패드 768 가로 넘침 0(부모·여정 상세·소원함·아이)", all(v == 0 for v in ip.values()), ip)
    ctx.close()

    # ---------- 14) 예전 데이터(포인트·소원함 필드 없음) 호환 ----------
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
          events: [], notes: [], requests: [], breaks: [], pin: { on: false, hash: '' }, tombstones: {}, stamp: 1 };
        localStorage.setItem('mj-v3-local', JSON.stringify(ui)); localStorage.setItem('mj-v3-data', JSON.stringify(d));
    }""")
    old.reload(wait_until="networkidle")
    old.wait_for_timeout(700)
    olddata = old.evaluate("""() => ({ on: pointsOn(), cfg: pointCfg(), awards: S.pointAwards.length, reqs: S.wishReqs.length, wishes: S.wishes.length,
        bal: pointBalance('old-kid'), tasks: S.tasks.length, courses: S.courses.length, seed: S.wishSeed })""")
    ok("예전 데이터: 별 포인트 기본 켜짐·기본 보상 5종·내역 비어 있음·기존 학습 유지",
       olddata["on"] and olddata["cfg"]["task"] == 5 and olddata["wishes"] == 5 and olddata["awards"] == 0 and olddata["bal"] == 0
       and olddata["tasks"] == 1 and olddata["courses"] == 1 and olddata["seed"] is True, olddata)
    old.evaluate("UI.tab=0; render({keepScroll:false})")
    old.wait_for_timeout(400)
    ok("예전 데이터 부모 오늘 화면에 아이 별 포인트 표시", old.evaluate("!!document.querySelector('.point-chip') && document.querySelector('.point-chip').innerText.includes('0')"))
    old.evaluate("UI.role='student'; UI.device='child'; UI.studentId='old-kid'; UI.tab=0; render({keepScroll:false})")
    old.wait_for_timeout(400)
    ok("예전 데이터 아이 오늘 화면에 별 포인트 띠 표시", old.evaluate("!!document.querySelector('.star-band') && document.querySelector('.star-band').innerText.includes('0')"))
    old.evaluate("UI.page='wish'; render({keepScroll:false})")
    old.wait_for_timeout(400)
    ok("예전 데이터 소원함에 기본 보상 5종 표시", old.evaluate("document.querySelectorAll('.wish-item').length === 5"))
    ok("예전 데이터 화면 오류 없음", not errs2, errs2[:2])
    ctx2.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "stage3-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
if res["page_errors"]:
    print("PAGE ERRORS:", res["page_errors"][:3])
print("console errors:", res["console_errors"][:5])
