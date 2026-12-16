"""배포본 최종 점검 — 4단계 나눔과 독서 + 화면 간결화.

- 배포 URL(https://maeum-jaram.vercel.app)에서 그대로 내려받은 파일이 저장소와 같은지(SHA-256) 확인(deploy_copy.py)
- **반드시 '이 기기에만 쓰기'(로컬 전용)로만 진행 — Supabase(mj_families)에 아무것도 쓰지 않음**
- 배포본에서 실제로: 나눔 항목 5종·환산/월 한도·승인 대기/승인 완료/실제 기부 완료 구분·누적 실적 미포함·
  취소/반려 반환·중복/잔액/한도 차단·아이 권한 차단·나눔의 정원(꽃·나비·기록·자녀별 독립)·하단 메뉴 4개 유지,
  독서 별 포인트(오늘/완독)·중복 기록/중복 지급 방지·독서 프로젝트·배움 여정 목표/진행률,
  화면 간결화(오늘 카드 최소 정보·체크 원 26px/터치 48px·별 칩·책장 홈 간결·슬로건 축소)
- 바깥(서버) 요청 0, 콘솔/페이지 오류 0, 깨진 이미지 0, 가로 넘침 0 (iPhone 375 · iPad 768)

사용: LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu python3 tools/qa_deploy_stage4_final.py (배포가 끝난 뒤)
결과: screenshots/deploy-stage4-final-report.json, screenshots/deploy-stage4-final-*.png
"""
import os, json, hashlib, threading, socketserver, http.server, functools, datetime as dt, subprocess
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(HERE, ".tmp", "deploy")

r = subprocess.run(["python3", os.path.join(HERE, "tools", "deploy_copy.py")], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode != 0:
    print(r.stderr.strip()[:400])
COPY = json.load(open(os.path.join(ROOT, "manifest-copy.json"), encoding="utf-8"))

TODAY = dt.date.today().isoformat()
res = {"step": [], "console": [], "page_errors": [], "requests": [], "shots": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]


def snap(page, name):
    try:
        page.evaluate("document.getElementById('toast').hidden = true")
    except Exception:
        pass
    page.wait_for_timeout(120)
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


def modal_open(page):
    return page.evaluate("!!document.querySelector('#modal') && document.querySelector('#modal').open")


def overflow(page):
    return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


def sheet_overflow(page):
    return page.evaluate("""() => { const d = document.querySelector('#modal'); const s = d && d.querySelector('.sheet');
        return s ? Math.max(0, s.scrollWidth - s.clientWidth) : 0; }""")


def broken(page):
    page.wait_for_timeout(400)
    return page.evaluate("""() => [...document.querySelectorAll('img')].filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src'))""")


# ---------- 1) 해시 일치 ----------
sha = COPY.get("sha256", {})
ok("배포본 app.js 가 저장소와 같음(SHA-256)", COPY.get("local_app_matches_deploy") is True, COPY.get("base"))
ok("배포본 주요 코드·일러스트·정원 SVG 모두 저장소와 같음", COPY.get("mismatched") == [], COPY.get("mismatched"))
local_ok = True
for rel in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html", "assets/illus/garden-butterfly.svg", "assets/illus/garden-pot.svg", "assets/illus/garden-flower-pink.svg", "assets/illus/garden-flower-yellow.svg", "assets/illus/garden-flower-blue.svg"]:
    loc = hashlib.sha256(open(os.path.join(HERE, rel), "rb").read()).hexdigest()
    if loc != sha.get(rel):
        local_ok = False
ok("직접 계산한 SHA-256 도 배포본과 일치(정원 손그림 포함)", local_ok)
res["sha256"] = {k: sha.get(k) for k in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html"]}
res["sha256"]["assets/illus/garden-butterfly.svg"] = sha.get("assets/illus/garden-butterfly.svg")

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.on("request", lambda q: res["requests"].append(q.url))
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(600)
    ok("배포본이 4단계 나눔·독서 코드를 불러옴",
       page.evaluate("typeof shareCfg === 'function' && typeof shareWon === 'function' && typeof syncReadingDayPoint === 'function' && typeof ensureBookProject === 'function' && typeof gardenView === 'function'"))

    # '이 기기에만 쓰기' 로컬 전용 모드로 시작
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(600)
    ok("'이 기기에만 쓰기'(로컬 전용)으로 시작 — 가족 코드 없음", page.evaluate("UI.localOnly === true && UI.code === ''"))
    page.evaluate("S.kids.push({ id:'k2', u:1, name:'지우', grade:'초4', photo:'' }); S.stamp = Date.now(); saveLocalOnly(); render({keepScroll:false});")
    page.wait_for_timeout(300)
    kid = js(page, "S.kids[0].id")
    jiu = js(page, "S.kids[1].id")
    ok("배포본 기본값: 나눔 항목 5종·별 100개=500원·월 한도 없음·독서 별 5/30·기본 보상 5종·기존 지급량 유지",
       js(page, "({items: shareItemList().map(i => i.title), cfg: shareCfg(), read: readCfg(), wishes: S.wishes.length, pcfg: pointCfg()})") ==
       {"items": ["어려운 이웃 돕기", "따뜻한 한 끼 나누기", "도움이 필요한 친구에게 책 선물하기", "지구촌 어린이 돕기", "직접 정한 나눔 활동"],
        "cfg": {"basisStars": 100, "basisKrw": 500, "monthlyLimit": 0}, "read": {"day": 5, "finish": 30}, "wishes": 5,
        "pcfg": {"task": 5, "allToday": 10, "p25": 20, "p50": 30, "p75": 50, "p100": 100}},
       js(page, "({items: shareItemList().length, cfg: shareCfg(), read: readCfg(), wishes: S.wishes.length})"))

    # 별 모으기(수학 4개 완료 → 230개)
    page.evaluate("""() => { const rec = quickCourseRecord({ child: S.kids[0].id, subject: '수학', title: '수학 기초', type: '페이지형', assign: 'daily', start: TODAY(), total: 8, daily: 2, weekly: 1, days: [0,1,2,3,4,5,6], minutes: 20 });
        registerQuickCourse(rec); const c = S.courses.find(c => c.title === '수학 기초');
        S.tasks.filter(t => t.course === c.id).forEach(t => { if (t.status !== 'done') completeTask(t); });
        S.stamp = Date.now(); saveLocalOnly(); render({keepScroll:false}); }""")
    page.wait_for_timeout(400)
    earned0 = js(page, "pointEarned('%s')" % kid)
    ok("배포본: 학습 완료 별 포인트 적립(230개)", earned0 == 230, earned0)

    # ---------- 부모: 환산·월 한도 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    w0 = page.evaluate("""() => ({ groups: document.querySelectorAll('.wish-group').length, tiles: document.querySelectorAll('.wish-tile').length, items: document.querySelectorAll('.share-item').length,
        garden: !!document.querySelector('[data-a=gardenOpen]'), shareGo: !!document.querySelector('[data-a=shareGo]'), nav: document.querySelectorAll('#nav button').length,
        text: document.getElementById('main').innerText })""")
    ok("배포본 소원함: 나눔의 정원 카드(버튼)·이웃 영역 5종·하단 메뉴 4개 유지",
       w0["groups"] == 2 and w0["tiles"] == 2 and w0["items"] == 5 and w0["garden"] and w0["shareGo"] and w0["nav"] == 4 and "어려운 이웃 돕기" in w0["text"], w0)
    snap(page, "deploy-stage4-final-wish-parent-iphone")
    page.evaluate("document.getElementById('shareSection').scrollIntoView({block:'start'})")
    page.wait_for_timeout(300)
    snap(page, "deploy-stage4-final-share-parent-iphone")
    page.evaluate("window.scrollTo(0,0); ACTIONS.shareCfgForm()")
    page.wait_for_timeout(300)
    page.check('form[data-form=shareCfg] input[name=preset][value="1000"]')
    page.fill('form[data-form=shareCfg] input[name=monthlyLimit]', "1500")
    page.click('form[data-form=shareCfg] [type=submit]')
    page.wait_for_timeout(400)
    ok("배포본: 별 100개=1,000원·월 한도 1,500원 설정", js(page, "shareCfg()") == {"basisStars": 100, "basisKrw": 1000, "monthlyLimit": 1500})

    # ---------- 아이: 나눔 신청·hold·중복/한도 차단 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page='wish'; render({keepScroll:false})" % kid)
    page.wait_for_timeout(400)
    items = js(page, "shareItemList().map(i => i.id)")
    page.evaluate("ACTIONS.shareAsk('%s')" % items[0])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "80")
    page.wait_for_timeout(120)
    ok("배포본: 나눔 신청 양식 예상 기부 금액 800원", "예상 기부 금액 800원" in page.inner_text("#shareAskCalc"))
    snap(page, "deploy-stage4-final-share-ask-iphone")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(400)
    reqA = js(page, "shareReqList()[0]")
    ok("배포본: 승인 요청 → 승인 대기·80개 hold·잔액 유지·누적 0",
       reqA["status"] == "pending" and reqA["charged"] == 0 and reqA["estWon"] == 800 and js(page, "sharePending('%s') === 80 && pointBalance('%s') === 230 && pointAvailable('%s') === 150 && shareDoneWon('%s') === 0" % (kid, kid, kid, kid)), reqA)
    page.evaluate("ACTIONS.shareAsk('%s')" % items[1])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "80")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(350)
    err = page.evaluate("() => (document.querySelector('form[data-form=shareAsk] .form-err') || {}).innerText || ''")
    ok("배포본: 월 한도(1,500원) 초과 신청 차단", "한도" in err and js(page, "shareReqList().length === 1"), err)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(150)
    page.evaluate("ACTIONS.shareAsk('%s')" % items[1])
    page.wait_for_timeout(250)
    page.fill('form[data-form=shareAsk] input[name=stars]', "40")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(350)
    reqB = js(page, "shareReqList().find(r => r.itemId === '%s' && r.status === 'pending')" % items[1])
    page.evaluate("ACTIONS.shareCancel('%s')" % reqB["id"])
    page.wait_for_timeout(350)
    ok("배포본: 아이 신청 취소 → 별 즉시 반환",
       js(page, "shareReqOf('%s').status === 'canceled' && sharePending('%s') === 80 && pointAvailable('%s') === 150" % (reqB["id"], kid, kid)))
    # 같은 항목 중복 신청 버튼 잠김
    page.evaluate("ACTIONS.shareAsk('%s')" % items[0])
    page.wait_for_timeout(250)
    ok("배포본: 같은 나눔 항목 중복 신청 잠김", page.evaluate("document.querySelector('form[data-form=shareAsk] [type=submit]').disabled"))
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(150)

    # ---------- 부모: 승인 → 승인 완료(누적 0) → 반려 → 실제 기부 완료 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    page.evaluate("ACTIONS.shareApprove('%s')" % reqA["id"])
    page.wait_for_timeout(350)
    ok("배포본: 부모 승인 → 승인 완료·차감·아직 누적 0·정원 0",
       js(page, "shareReqOf('%s').status === 'approved' && shareReqOf('%s').charged === 1 && pointBalance('%s') === 150 && shareDoneWon('%s') === 0 && shareDoneCount('%s') === 0" % (reqA["id"], reqA["id"], kid, kid, kid)))
    page.evaluate("ACTIONS.shareDone('%s')" % reqA["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareDone] input[name=org]', '나주시사회복지협의회')
    page.fill('form[data-form=shareDone] input[name=purpose]', '어려운 이웃 겨울나기')
    page.fill('form[data-form=shareDone] input[name=realDate]', TODAY)
    page.fill('form[data-form=shareDone] input[name=actualWon]', "375")
    page.fill('form[data-form=shareDone] textarea[name=memo]', '함께 마음을 모았어요')
    page.click('form[data-form=shareDone] [type=submit]')
    page.wait_for_timeout(400)
    ok("배포본: 실제 기부 완료 기록 → 누적 375원·정원 1송이·기부처/목적/날짜/메모 저장",
       js(page, "shareReqOf('%s').status === 'done' && shareReqOf('%s').org === '나주시사회복지협의회' && shareReqOf('%s').realDate === '%s' && shareDoneWon('%s') === 375 && shareDoneCount('%s') === 1" % (reqA["id"], reqA["id"], reqA["id"], TODAY, kid, kid)))
    # 반려 반환(40개=400원 신청 → 반려)
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page='wish'; render({keepScroll:false})" % kid)
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.shareAsk('%s')" % items[1])
    page.wait_for_timeout(250)
    page.fill('form[data-form=shareAsk] input[name=stars]', "40")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(350)
    reqC = js(page, "shareReqList().find(r => r.itemId === '%s' && r.status === 'pending')" % items[1])
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.shareReject('%s')" % reqC["id"])
    page.wait_for_timeout(250)
    page.fill('form[data-form=shareReject] textarea[name=memo]', '다음에 함께해요')
    page.click('form[data-form=shareReject] [type=submit]')
    page.wait_for_timeout(350)
    ok("배포본: 부모 반려 → 예약 별 즉시 반환(쓸 수 있는 별 150으로 회복)",
       js(page, "shareReqOf('%s').status === 'rejected' && shareReqOf('%s').charged === 0 && pointAvailable('%s') === 150" % (reqC["id"], reqC["id"], kid)))

    # ---------- 나눔의 정원 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page='garden'; render({keepScroll:false})" % kid)
    page.wait_for_timeout(450)
    g = page.evaluate("""() => ({ h1: (document.querySelector('#main h1') || {}).innerText || '', stats: (document.querySelector('.garden-stats') || {}).innerText || '',
        plants: document.querySelectorAll('.garden-plant').length, flies: document.querySelectorAll('.garden-butterfly').length,
        records: document.querySelectorAll('.garden-record').length, back: !!document.querySelector('[data-a=gardenBack]'),
        ball: [...document.querySelectorAll('.garden-plot img')].every(i => i.complete && i.naturalWidth > 0), text: document.getElementById('main').innerText })""")
    ok("배포본 나눔의 정원: 꽃 1송이·참여 1번·누적 375원·활동 기록 1건·나비·이미지 정상",
       g["h1"] == "나눔의 정원" and g["back"] and "1송이" in g["stats"] and "1번" in g["stats"] and "375원" in g["stats"] and g["plants"] == 1 and g["flies"] == 1 and g["records"] == 1 and g["ball"] and "나주시사회복지협의회" in g["text"] and "함께 마음을 모았어요" in g["text"], g)
    ok("배포본 정원: 비교·순위 문구 없음", all(x not in g["text"] for x in ["순위", "등수", "1위"]))
    snap(page, "deploy-stage4-final-garden-kid-iphone")
    page.evaluate("ACTIONS.gardenBack()")
    page.wait_for_timeout(250)
    ok("배포본 정원 뒤로 가기 → 소원함", js(page, "UI.page === 'wish'"))

    # ---------- 아이 권한 차단 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % kid)
    page.wait_for_timeout(300)
    before = js(page, "JSON.stringify({c: shareCfg(), r: shareReqList().map(x => [x.id, x.status]), i: shareItemList().length, d: readCfg(), g: S.goals.length})")
    attempted = []
    for name, arg in [("shareApprove", reqA["id"]), ("shareReject", reqA["id"]), ("shareDone", reqA["id"]), ("shareCfgForm", ""), ("shareItemForm", items[0]), ("readCfgForm", ""), ("bookProject", "x")]:
        page.evaluate("ACTIONS.close(); ACTIONS.%s('%s')" % (name, arg))
        page.wait_for_timeout(150)
        attempted.append((name, modal_open(page), page.inner_text("#toast")))
    after = js(page, "JSON.stringify({c: shareCfg(), r: shareReqList().map(x => [x.id, x.status]), i: shareItemList().length, d: readCfg(), g: S.goals.length})")
    ok("배포본 아이 역할: 승인·반려·완료·환산/한도·항목 편집·독서 별·독서 프로젝트 모두 차단",
       all(not m and "부모님" in t for _, m, t in attempted) and before == after, attempted)

    # ---------- 독서 연동: 오늘 독서 별·완독 별·중복 방지 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.bookForm()")
    page.wait_for_timeout(300)
    page.fill('form[data-form=book] input[name=title]', '몽실 언니')
    page.fill('form[data-form=book] input[name=pages]', '100')
    page.select_option('form[data-form=book] select[name=child]', label='하민')
    page.select_option('form[data-form=book] select[name=mode]', 'pages')
    page.wait_for_timeout(120)
    page.fill('form[data-form=book] input[name=perDay]', '10')
    page.evaluate("() => { document.querySelectorAll('form[data-form=book] input[name=days]').forEach(c => { c.checked = true; }); }")
    page.click('form[data-form=book] [type=submit]')
    page.wait_for_timeout(500)
    b1 = js(page, "S.books.find(b => b.title === '몽실 언니')")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % kid)
    page.wait_for_timeout(400)
    ok("배포본 아이 오늘: 책 읽기 카드에 '독서 별 5개' 표시", "몽실 언니 읽기" in txt(page) and "독서 별 5개" in txt(page))
    before_read = js(page, "pointEarned('%s')" % kid)
    page.evaluate("ACTIONS.bookRead('%s')" % b1["id"])
    page.wait_for_timeout(250)
    page.fill('form[data-form=bookRead] input[name=lastPage]', '10')
    page.click('form[data-form=bookRead] [type=submit]')
    page.wait_for_timeout(400)
    a1 = js(page, "({e: pointEarned('%s'), b: bookOf('%s'), day: pointAwardByKey('read:day:%s:' + TODAY()), task: S.tasks.filter(t => t.course === '%s' && t.date === TODAY())[0]})" % (kid, b1["id"], b1["id"], b1["courseId"]))
    ok("배포본: 책 읽기 기록 → 오늘 독서 학습 완료·오늘 독서 별 5 + 학습 별 5",
       a1["b"]["lastPage"] == 10 and a1["b"]["status"] == "읽는 중" and a1["task"]["status"] == "done" and a1["day"] and a1["day"]["active"] == 1 and a1["day"]["amount"] == 5 and a1["e"] == before_read + 10, (a1["e"], before_read, a1["day"]))
    dup = page.evaluate("""() => { const b = bookOf('%s');
        const nonProj = () => sum(pointAwardList().filter(a => a.active && a.kind !== 'proj'), a => Number(a.amount) || 0);
        const before = { aw: pointAwardList().length, e: pointEarned('%s'), n: S.tasks.filter(t => t.course === b.courseId && t.date === TODAY()).length, np: nonProj() };
        const r1 = applyReading(b, { lastPage: 10 }); const r2 = applyReading(b, { lastPage: 25 });
        const t = S.tasks.find(t => t.course === b.courseId && t.date === TODAY());
        return { g1: r1.gained, g2: r2.gained, before, npDelta: nonProj() - before.np, e: pointEarned('%s'), n: S.tasks.filter(t => t.course === b.courseId && t.date === TODAY()).length,
                 dayN: pointAwardList().filter(a => a.key === 'read:day:' + b.id + ':' + TODAY()).length, taskN: pointAwardList().filter(a => a.key === 'task:' + t.id).length }; }""" % (b1["id"], kid, kid))
    ok("배포본: 같은 기록 재입력 중복 없음·같은 날 더 읽어도 독서 별 1회만",
       dup["g1"] == 0 and dup["g2"] == 15 and dup["before"]["n"] == dup["n"] == 1 and dup["dayN"] == 1 and dup["taskN"] == 1 and dup["npDelta"] == 0, dup)
    before_fin = js(page, "pointEarned('%s')" % kid)
    page.evaluate("ACTIONS.bookFinish('%s')" % b1["id"])
    page.wait_for_timeout(250)
    page.fill('form[data-form=bookFinish] input[name=date]', TODAY)
    page.fill('form[data-form=bookFinish] textarea[name=text]', '좋은 책')
    page.click('form[data-form=bookFinish] [type=submit]')
    page.wait_for_timeout(400)
    fin = js(page, "({b: bookOf('%s'), aw: pointAwardByKey('read:book:%s'), e: pointEarned('%s'), notes: S.notes.filter(n => n.bookId === '%s' && n.title.includes('완독')).length})" % (b1["id"], b1["id"], kid, b1["id"]))
    ok("배포본: 완독 → 완독 별 30개·성장기록 1건", fin["b"]["status"] == "완독" and fin["aw"]["active"] == 1 and fin["aw"]["amount"] == 30 and fin["e"] == before_fin + 30 and fin["notes"] == 1, (fin["aw"], fin["e"], before_fin, fin["notes"]))
    again = page.evaluate("""() => { const b = bookOf('%s'); finishBookRecord(b, { date: TODAY(), text: '' }); finishBookRecord(b, { date: TODAY(), text: '' });
        return { e: pointEarned('%s'), n: pointAwardList().filter(a => a.key === 'read:book:' + b.id).length, notes: S.notes.filter(n => n.bookId === b.id && n.title.includes('완독')).length }; }""" % (b1["id"], kid))
    ok("배포본: 완독 다시 기록해도 완독 별·기록 중복 없음", again["e"] == fin["e"] and again["n"] == 1 and again["notes"] == 1, again)

    # ---------- 독서 프로젝트 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.bookForm()")
    page.wait_for_timeout(250)
    page.fill('form[data-form=book] input[name=title]', '정글북')
    page.fill('form[data-form=book] input[name=pages]', '80')
    page.select_option('form[data-form=book] select[name=child]', label='하민')
    page.click('form[data-form=book] [type=submit]')
    page.wait_for_timeout(450)
    b2 = js(page, "S.books.find(b => b.title === '정글북')")
    page.evaluate("ACTIONS.bookProject('%s')" % b2["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=bookProject] input[name=end]', add(TODAY, 20))
    page.click('form[data-form=bookProject] [type=submit]')
    page.wait_for_timeout(450)
    proj = js(page, "({g: bookProjectOf(bookOf('%s')), c: courseOf(bookOf('%s').courseId), st: goalStats(bookProjectOf(bookOf('%s')))})" % (b2["id"], b2["id"], b2["id"]))
    ok("배포본: 책으로 독서 프로젝트 등록 → 목표·읽기 교재 연결·진행률 0%",
       proj["g"] and proj["g"]["kind"] == "프로젝트" and proj["g"]["bookId"] == b2["id"] and proj["c"] and proj["c"]["goalId"] == proj["g"]["id"] and proj["st"]["total"] == 80 and proj["st"]["pct"] == 0, proj)
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.bookRead('%s')" % (kid, b2["id"]))
    page.wait_for_timeout(250)
    page.fill('form[data-form=bookRead] input[name=lastPage]', '20')
    page.click('form[data-form=bookRead] [type=submit]')
    page.wait_for_timeout(400)
    page.evaluate("UI.tab=1; UI.page=''; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    gt = txt(page)
    ok("배포본 배움 여정: 독서 프로젝트 목표 25%·20/80 표시", "『정글북』 독서 프로젝트" in gt and "25%" in gt and "20 / 80" in gt, gt[:200])
    snap(page, "deploy-stage4-final-goal-view-iphone")
    page.evaluate("ACTIONS.projectOpen('%s')" % proj["c"]["id"])
    page.wait_for_timeout(400)
    ok("배포본 배움 여정 상세: 독서 목표·진행률·자람책장에서 보기", "정글북 읽기" in txt(page) and "20 / 80" in txt(page) and "자람책장에서 보기" in txt(page))
    page.evaluate("ACTIONS.close(); ACTIONS.bookProject('%s')" % b2["id"])
    page.wait_for_timeout(200)
    ok("배포본 아이 역할: 독서 프로젝트 등록 차단", not modal_open(page) and "부모님" in page.inner_text("#toast"))

    # ---------- 화면 간결화 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % kid)
    page.wait_for_timeout(450)
    ku = page.evaluate("""() => { const rows = [...document.querySelectorAll('.study-row')]; const r = rows[0];
        const dot = r.querySelector('.tick-dot'), tick = r.querySelector('.tick'), band = document.querySelector('.star-band'), shelf = document.querySelector('.shelf-home');
        const small = [...document.querySelectorAll('#main button')].filter(b => { const q = b.getBoundingClientRect(); return q.width > 0 && q.height > 0 && q.height < 32; }).map(b => (b.innerText || b.className).slice(0, 16));
        return { rows: rows.length, extra: rows.some(r => !!r.querySelector('.study-meta, .study-total, .study-qty, .progress')),
            illus: Math.round(r.querySelector('.study-illus img').getBoundingClientRect().width), titleSize: parseFloat(getComputedStyle(r.querySelector('.study-title')).fontSize),
            amtSize: parseFloat(getComputedStyle(r.querySelector('.study-amount b')).fontSize),
            dot: dot ? Math.round(dot.getBoundingClientRect().width) : 0, tick: Math.round(tick.getBoundingClientRect().width), tickH: Math.round(tick.getBoundingClientRect().height),
            bandH: band ? Math.round(band.getBoundingClientRect().height) : 0, bandText: band ? band.innerText : '',
            shelfHasStats: shelf ? !!shelf.querySelector('.shelf-stats') : null, shelfText: shelf ? shelf.innerText : '', header: document.querySelector('header.app').innerText,
            text: document.getElementById('main').innerText, small }; }""")
    ok("배포본 간결화(아이): 카드에 그림·교재명·범위·별·체크만·중복 분량/진도율/메타 없음",
       ku["rows"] >= 1 and not ku["extra"] and "분량" not in ku["text"] and ku["illus"] >= 46 and ku["titleSize"] >= 14 and ku["amtSize"] >= 18 and ku["amtSize"] > ku["titleSize"] and not ku["small"], ku)
    ok("배포본 간결화: 체크 원 24~28px·터치 48px 이상", 24 <= ku["dot"] <= 28 and ku["tick"] >= 48 and ku["tickH"] >= 48, (ku["dot"], ku["tick"], ku["tickH"]))
    ok("배포본 간결화: 별 포인트 한 줄 칩(≤44px)·책장 홈 간결·헤더 슬로건 없음",
       ku["bandH"] <= 44 and "보유 별 포인트" in ku["bandText"] and not ku["shelfHasStats"] and "읽는 중" in ku["shelfText"] and "배움으로 자라고" not in ku["header"], (ku["bandH"], ku["shelfHasStats"], ku["header"]))
    snap(page, "deploy-stage4-final-today-kid-iphone")
    page.evaluate("document.querySelector('.shelf-home').scrollIntoView({block:'center'})")
    page.wait_for_timeout(250)
    snap(page, "deploy-stage4-final-shelf-home-iphone")
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(400)
    pu = page.evaluate("""() => { const rows = [...document.querySelectorAll('.today-row')]; return { rows: rows.length, extra: rows.some(r => !!r.querySelector('.task-total, .today-meta, .progress, .task-sub')),
        illus: rows[0] ? Math.round(rows[0].querySelector('.row-illus img, .row-illus .course-cover').getBoundingClientRect().width) : 0, text: document.getElementById('main').innerText }; }""")
    ok("배포본 간결화(부모): 학습 카드 부가 정보 없음·그림 48px 이상", pu["rows"] >= 1 and not pu["extra"] and pu["illus"] >= 48 and "분량" not in pu["text"], pu)
    snap(page, "deploy-stage4-final-today-parent-iphone")

    # ---------- iPad 768 · 넘침/이미지/오류 ----------
    ipad = br.new_context(viewport={"width": 768, "height": 1024}, device_scale_factor=2, has_touch=True)
    p2 = ipad.new_page()
    p2.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    p2.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    p2.on("request", lambda q: res["requests"].append(q.url))
    saved = page.evaluate("({d: localStorage.getItem('mj-v3-data'), u: localStorage.getItem('mj-v3-local')})")
    p2.goto(BASE, wait_until="networkidle", timeout=60000)
    p2.evaluate("([d, u]) => { localStorage.setItem('mj-v3-data', d); localStorage.setItem('mj-v3-local', u); }", [saved["d"], saved["u"]])
    p2.reload(wait_until="networkidle")
    p2.wait_for_timeout(500)
    p2.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    p2.wait_for_timeout(400)
    snap(p2, "deploy-stage4-final-today-parent-ipad")
    p2.evaluate("UI.page='wish'; render({keepScroll:false})")
    p2.wait_for_timeout(350)
    snap(p2, "deploy-stage4-final-wish-parent-ipad")
    p2.evaluate("UI.page='garden'; UI.gardenKid='%s'; render({keepScroll:false})" % kid)
    p2.wait_for_timeout(350)
    snap(p2, "deploy-stage4-final-garden-kid-ipad")

    ov, brk = {}, {}
    for label, pg in [("iphone", page), ("ipad", p2)]:
        pg.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; UI.homeChild=''; render({keepScroll:false})"); pg.wait_for_timeout(350)
        ov[label + "_p_today"] = overflow(pg); brk[label + "_p_today"] = broken(pg)
        pg.evaluate("UI.tab=1; UI.goalView='goal'; render({keepScroll:false})"); pg.wait_for_timeout(350)
        ov[label + "_goal"] = overflow(pg)
        pg.evaluate("UI.goalView='course'; render({keepScroll:false})"); pg.wait_for_timeout(250)
        ov[label + "_journey"] = overflow(pg)
        pg.evaluate("ACTIONS.projectOpen('%s')" % proj["c"]["id"]); pg.wait_for_timeout(350)
        ov[label + "_project"] = overflow(pg)
        pg.evaluate("UI.page='books'; render({keepScroll:false})"); pg.wait_for_timeout(350)
        ov[label + "_books"] = overflow(pg); brk[label + "_books"] = broken(pg)
        pg.evaluate("ACTIONS.bookDetail('%s')" % b2["id"]); pg.wait_for_timeout(300)
        ov[label + "_book_sheet"] = sheet_overflow(pg)
        pg.evaluate("ACTIONS.close(); UI.page='wish'; render({keepScroll:false})"); pg.wait_for_timeout(350)
        ov[label + "_wish_p"] = overflow(pg); brk[label + "_wish_p"] = broken(pg)
        pg.evaluate("UI.page='garden'; UI.gardenKid='%s'; render({keepScroll:false})" % kid); pg.wait_for_timeout(350)
        ov[label + "_garden_p"] = overflow(pg); brk[label + "_garden_p"] = broken(pg)
        pg.evaluate("ACTIONS.shareCfgForm()"); pg.wait_for_timeout(250)
        ov[label + "_cfg_sheet"] = sheet_overflow(pg)
        pg.evaluate("ACTIONS.close(); UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % kid); pg.wait_for_timeout(350)
        ov[label + "_kid_today"] = overflow(pg); brk[label + "_kid_today"] = broken(pg)
        pg.evaluate("UI.page='wish'; render({keepScroll:false})"); pg.wait_for_timeout(350)
        ov[label + "_wish_k"] = overflow(pg); brk[label + "_wish_k"] = broken(pg)
        pg.evaluate("ACTIONS.shareAsk('%s')" % items[0]); pg.wait_for_timeout(250)
        ov[label + "_ask_sheet"] = sheet_overflow(pg)
        pg.evaluate("ACTIONS.close(); UI.page='garden'; render({keepScroll:false})"); pg.wait_for_timeout(350)
        ov[label + "_garden_k"] = overflow(pg); brk[label + "_garden_k"] = broken(pg)
        pg.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    ov_bad = {k: v for k, v in ov.items() if v != 0}
    br_bad = {k: v for k, v in brk.items() if v}
    ok("배포본 iPhone 375 · iPad 768 가로 넘침 0", not ov_bad, ov_bad)
    ok("배포본 모든 화면에서 깨진 이미지 0(정원 꽃·나비 포함)", not br_bad, br_bad)
    sb = [u for u in res["requests"] if "supabase.co" in u]
    ok("배포본: 바깥(Supabase) 요청 0 — '이 기기에만 쓰기' 로컬 전용", not sb, sb[:3])
    ok("배포본 콘솔 오류 0", not res["console"], res["console"][:3])
    ok("배포본 페이지 오류 0", not res["page_errors"], res["page_errors"][:3])
    br.close()

passed = sum(1 for s in res["step"] if s["ok"])
failed = sum(1 for s in res["step"] if not s["ok"])
print("\n== %d pass / %d fail ==" % (passed, failed))
print("console errors:", res["console"][:5])
print("page errors:", res["page_errors"][:5])
json.dump(res, open(os.path.join(HERE, "screenshots", "deploy-stage4-final-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
