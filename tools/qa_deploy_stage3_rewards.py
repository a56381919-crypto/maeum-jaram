"""배포본 점검 — 3단계 성취와 보상(별 포인트 · 소원함 · 부모 승인).

- 배포 URL(https://maeum-jaram.vercel.app)에서 내려받은 파일이 저장소와 같은지(SHA-256) 확인(deploy_copy.py)
- **반드시 '이 기기에만 쓰기'(로컬 전용)로만 진행 — Supabase(mj_families)에 아무것도 쓰지 않음**
- 배포본에서 실제로: 기본 지급량·보상 5종, 학습 완료 별 5, 오늘 모두 완료 보너스 10,
  프로젝트 25/50/75/100% 보상·중복 지급 방지·취소 회수·자녀별 독립,
  여정 상세 별 획득 표시, 포인트 끄기/켜기, 소원 신청·중복/잔액 차단·부모 승인·반려·완료·아이 권한 차단
- 바깥(서버) 요청 0, 콘솔/페이지 오류 0, 깨진 이미지 0, 가로 넘침 0 (iPhone 375 · iPad 768)

사용: python3 tools/qa_deploy_stage3_rewards.py (배포가 끝난 뒤)
결과: screenshots/deploy-stage3-rewards-report.json, screenshots/deploy-stage3-reward-*.png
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
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra)[:300] if not cond else ""))


_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]

SEED = """() => {
  const ui = { role:'parent', device:'parent', localOnly:true, code:'', tab:0, page:'', day: TODAY(), view:'week', layout:'calendar', filter:'', subject:'', place:'', phase:'진행 중', week: weekStart(TODAY()), goalView:'course', projectId:'', cardTools:false, bkChild:'', bkStatus:'전체', bkQuery:'', courseQuery:'', growQuery:'', homeChild:'', sync:'off', at:0, busy:false };
  const d = { v:3, school:'마음자람홈스쿨', term:'', days:[1,2,3,4,5],
    kids:[{id:'k1', u:1, name:'하민', grade:'초6', photo:''},{id:'k2',u:1,name:'지우',grade:'초4',photo:''}],
    courses:[], tasks:[], events:[], notes:[], requests:[], breaks:[], books:[], exams:[], goals:[], favs:[], perms:{kidPlan:false}, pin:{on:true,hash:'2580'}, tombstones:{}, stamp:1 };
  localStorage.setItem('mj-v3-local', JSON.stringify(ui));
  localStorage.setItem('mj-v3-data', JSON.stringify(d));
}"""

ADD = """() => {
  const mk = (child, subject, title, total, daily) => registerQuickCourse(quickCourseRecord({ child, subject, title, type: '페이지형', assign: 'daily', start: TODAY(), total, daily, weekly: 1, days: [1,2,3,4,5], minutes: 25 }));
  mk('k1', '수학', '수학 5-1 개념', 8, 2);
  mk('k1', '국어', '국어 독해 기본', 8, 2);
  mk('k2', '영어', '영어 단어', 8, 2);
  const p = S.courses.find(c => c.title === '수학 5-1 개념');
  p.reward = { text: '가족 영화관 나들이', icon: 'rew-trophy' };
  save({ keepScroll: true });
}"""

# ---------- 1) 해시 일치 ----------
sha = COPY.get("sha256", {})
ok("배포본 app.js 가 저장소와 같음(SHA-256)", COPY.get("local_app_matches_deploy") is True, COPY.get("base"))
ok("배포본 주요 코드·일러스트 모두 저장소와 같음", COPY.get("mismatched") == [], COPY.get("mismatched"))
local_ok = True
for rel in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html"]:
    loc = hashlib.sha256(open(os.path.join(HERE, rel), "rb").read()).hexdigest()
    if loc != sha.get(rel):
        local_ok = False
ok("직접 계산한 SHA-256 도 배포본과 일치", local_ok)
res["sha256"] = {k: sha.get(k) for k in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html"]}

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.on("request", lambda q: res["requests"].append(q.url))
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(600)
    ok("배포본이 3단계 성취와 보상 코드를 불러옴",
       page.evaluate("typeof pointBalance === 'function' && typeof grantPoint === 'function' && typeof wishView === 'function' && typeof wishReqRow === 'function'"))

    # '이 기기에만 쓰기' 로컬 전용 모드로 시작
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(600)
    ok("'이 기기에만 쓰기'(로컬 전용)으로 시작 — 가족 코드 없음", page.evaluate("UI.localOnly === true && UI.code === ''"))

    page.evaluate(SEED)
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(500)
    ok("새로 열어도 로컬 전용 유지", page.evaluate("UI.localOnly === true && UI.code === ''"))
    ok("배포본 기본값: 포인트 켜짐·지급량 5/10/20/30/50/100·기본 보상 5종",
       page.evaluate("pointsOn() && JSON.stringify(pointCfg()) === JSON.stringify({task:5,allToday:10,p25:20,p50:30,p75:50,p100:100}) && S.wishes.length === 5 && S.wishes[0].title === '좋아하는 간식'"))
    page.evaluate(ADD)
    page.wait_for_timeout(500)


    def shot(name):
        try:
            page.evaluate("document.getElementById('toast').hidden = true")
        except Exception:
            pass
        page.wait_for_timeout(160)
        path = os.path.join(HERE, "screenshots", name + ".png")
        page.screenshot(path=path)
        res["shots"].append(os.path.relpath(path, HERE))


    def overflow():
        return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


    def js(code):
        return page.evaluate("() => (" + code + ")")


    ids = js("Object.fromEntries(S.courses.map(c => [c.title, c.id]))")
    mt = js("tasksOf(courseOf('%s')).slice().sort((a,b)=>a.date.localeCompare(b.date)).map(t => t.id)" % ids["수학 5-1 개념"])
    kt = js("tasksOf(courseOf('%s')).slice().sort((a,b)=>a.date.localeCompare(b.date)).map(t => t.id)" % ids["국어 독해 기본"])
    et = js("tasksOf(courseOf('%s')).slice().sort((a,b)=>a.date.localeCompare(b.date)).map(t => t.id)" % ids["영어 단어"])
    ok("배포본에서 교재 3개·학습 12개 등록", len(ids) == 3 and len(mt) == 4 and len(kt) == 4 and len(et) == 4)

    # ---------- 2) 학습 완료 별 5 + 프로젝트 25% 20 + 취소/재완료 중복 방지 ----------
    page.evaluate("ACTIONS.toggleDone('%s')" % mt[0])
    page.wait_for_timeout(400)
    a1 = js("({e: pointEarned('k1'), b: pointBalance('k1'), task: pointAwardByKey('task:%s').amount, proj: pointAwardByKey('proj:%s:25:k1').amount, toast: document.getElementById('toast').innerText})" % (mt[0], ids["수학 5-1 개념"]))
    ok("배포본: 학습 1개 완료 → 별 5 + 25% 도달 별 20(합 25)", a1["e"] == 25 and a1["b"] == 25 and a1["task"] == 5 and a1["proj"] == 20 and "별 25개" in a1["toast"], a1)
    page.evaluate("ACTIONS.toggleDone('%s')" % mt[0])
    page.wait_for_timeout(350)
    a2 = js("({e: pointEarned('k1'), task: pointAwardByKey('task:%s').active, proj: pointAwardByKey('proj:%s:25:k1').active})" % (mt[0], ids["수학 5-1 개념"]))
    ok("배포본: 완료 취소 → 학습 별만 회수·25% 보상 유지(20)", a2["e"] == 20 and a2["task"] == 0 and a2["proj"] == 1, a2)
    page.evaluate("ACTIONS.toggleDone('%s')" % mt[0])
    page.wait_for_timeout(350)
    a3 = js("({e: pointEarned('k1'), n: S.pointAwards.filter(a => a.key === 'task:%s').length + S.pointAwards.filter(a => a.kind === 'proj' && a.band === 25 && a.refId === '%s').length})" % (mt[0], ids["수학 5-1 개념"]))
    ok("배포본: 재완료해도 중복 지급 없음(25·기록 2개)", a3["e"] == 25 and a3["n"] == 2, a3)
    page.evaluate("ACTIONS.toggleDone('%s')" % kt[0])
    page.wait_for_timeout(400)
    a4 = js("({e: pointEarned('k1'), today: (pointAwardByKey('today:k1:' + TODAY()) || {}).amount, active: (pointAwardByKey('today:k1:' + TODAY()) || {}).active})")
    ok("배포본: 오늘 모두 완료 보너스 별 10 적립(합 60)", a4["e"] == 60 and a4["today"] == 10 and a4["active"] == 1, a4)
    page.evaluate("ACTIONS.toggleDone('%s')" % kt[0])
    page.wait_for_timeout(350)
    a5 = js("({e: pointEarned('k1'), today: pointAwardByKey('today:k1:' + TODAY()).active})")
    ok("배포본: 조건이 깨지면 보너스 회수(60→45, 국어 25%는 유지)", a5["e"] == 45 and a5["today"] == 0, a5)
    page.evaluate("ACTIONS.toggleDone('%s')" % kt[0])
    page.wait_for_timeout(350)

    # 50/75/100% + 역행 재도달
    for idx, exp in ((1, 95), (2, 150), (3, 255)):
        page.evaluate("() => { const t = S.tasks.find(x => x.id === '%s'); completeTask(t); save({keepScroll:true}); }" % mt[idx])
        page.wait_for_timeout(150)
        got = js("({e: pointEarned('k1'), pct: projectStats(courseOf('%s')).pct})" % ids["수학 5-1 개념"])
        if idx == 1: ok("배포본: 50% 달성 별 30(합 95)", got["e"] == exp and got["pct"] == 50, got)
        if idx == 2: ok("배포본: 75% 달성 별 50(합 150)", got["e"] == exp and got["pct"] == 75, got)
        if idx == 3: ok("배포본: 완주(100%) 별 100(합 255)", got["e"] == exp and got["pct"] == 100, got)
    page.evaluate("() => { const t = S.tasks.find(x => x.id === '%s'); undotask(t); }" % mt[3])
    page.wait_for_timeout(200)
    back = js("({e: pointEarned('k1'), pct: projectStats(courseOf('%s')).pct, p100: pointAwardByKey('proj:%s:100:k1').active})" % (ids["수학 5-1 개념"], ids["수학 5-1 개념"]))
    page.evaluate("() => { const t = S.tasks.find(x => x.id === '%s'); completeTask(t); }" % mt[3])
    page.wait_for_timeout(200)
    again = js("({e: pointEarned('k1'), n100: S.pointAwards.filter(a => a.kind === 'proj' && a.band === 100 && a.refId === '%s').length})" % ids["수학 5-1 개념"])
    ok("배포본: 진도가 75%로 내려가도 완주 보상 유지·재도달해도 재지급 없음", back["e"] == 250 and back["pct"] == 75 and back["p100"] == 1 and again["e"] == 255 and again["n100"] == 1, (back, again))

    # 여정 상세 별 획득·특별 보상 열림
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=1; UI.page=''; render({keepScroll:false}); ACTIONS.projectOpen('%s')" % ids["수학 5-1 개념"])
    page.wait_for_timeout(500)
    jd = page.evaluate("""() => ({ bands: [...document.querySelectorAll('.pj-band')].map(e => e.innerText.trim()), got: document.querySelectorAll('.pj-band.got').length,
        earned: document.querySelectorAll('.pj-stop .pj-star.earned').length, finish: (document.querySelector('.pj-finish-box') || {}).innerText || '', text: document.getElementById('main').innerText })""")
    ok("배포본 여정 상세: 네 지점 모두 받음·별 획득 4·완주 별 100개·특별 보상 열림",
       jd["got"] == 4 and jd["earned"] == 4 and jd["bands"] == ["★ 20개 받음", "★ 30개 받음", "★ 50개 받음", "★ 100개 받음"]
       and "완주 별 100개" in jd["finish"] and "받았어요" in jd["finish"] and "열렸어요" in jd["text"], jd["bands"])
    shot("deploy-stage3-reward-journey-iphone")

    # 자녀별 독립
    page.evaluate("ACTIONS.projectBack(); UI.role='student'; UI.device='child'; UI.studentId='k2'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.toggleDone('%s')" % et[0])
    page.wait_for_timeout(400)
    ind = js("({k2: pointBalance('k2'), k1: pointBalance('k1'), t2: (pointAwardByKey('today:k2:' + TODAY()) || {}).active})")
    ok("배포본: 지우(35개)와 하민(255개) 포인트 독립", ind["k2"] == 35 and ind["k1"] == 255 and ind["t2"] == 1, ind)

    # ---------- 3) 끄기/켜기 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.pointToggle()")
    page.wait_for_timeout(400)
    page.evaluate("ACTIONS.settings()")
    page.wait_for_timeout(300)
    stext = page.evaluate("document.querySelector('#modal').innerText")
    page.evaluate("ACTIONS.close()")
    ok("배포본 설정: 별 포인트 끄면 '사용 꺼짐' 표시", "별 포인트" in stext and "사용 꺼짐" in stext, stext[:120])
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(400)
    off = page.evaluate("() => ({ band: !!document.querySelector('.star-band'), star: document.querySelectorAll('.star-tag').length, text: document.getElementById('main').innerText })")
    ok("배포본: 끄면 아이 오늘 화면의 별 UI 숨김", not off["band"] and off["star"] == 0 and "별 포인트" not in off["text"], off["band"])
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.pointToggle()")
    page.wait_for_timeout(400)
    page.evaluate("ACTIONS.close(); UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("배포본: 다시 켜면 별 띠(255개) 복귀", page.evaluate("!!document.querySelector('.star-band') && document.querySelector('.star-band').innerText.includes('255')"))
    shot("deploy-stage3-reward-today-kid-iphone")
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.settings()")
    page.wait_for_timeout(300)
    stext2 = page.evaluate("document.querySelector('#modal').innerText")
    page.evaluate("ACTIONS.close()")
    ok("배포본 설정: 별 포인트 켜짐·지급량 고치기·기본값 안내", "사용 켜짐" in stext2 and "지급량 고치기" in stext2 and "완주 100" in stext2, stext2[:120])

    # ---------- 4) 소원함: 신청·권한 차단·승인·반려 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    wik = page.evaluate("""() => ({ items: document.querySelectorAll('.wish-item').length, ask: document.querySelectorAll('[data-a=wishAsk]').length, edit: document.querySelectorAll('.wish-item [data-a=wishForm]').length,
        bal: (document.querySelector('.star-balance') || {}).innerText || '', groups: document.querySelectorAll('.wish-group').length })""")
    ok("배포본 아이 소원함: 보상 5종·신청 버튼만(편집 0)·보유 별 255·2열 카드", wik["items"] == 5 and wik["ask"] == 5 and wik["edit"] == 0 and "255" in wik["bal"] and wik["groups"] == 2, wik)
    shot("deploy-stage3-reward-wish-kid-iphone")
    wid = js("(S.wishes.find(w => w.title === '좋아하는 간식') || {}).id")
    page.evaluate("ACTIONS.wishAsk('%s')" % wid)
    page.wait_for_timeout(350)
    page.fill('form[data-form=wishAsk] textarea[name=note]', "가족이랑 같이 먹고 싶어요")
    page.click('form[data-form=wishAsk] [type=submit]')
    page.wait_for_timeout(450)
    pending = js("(() => { const r = S.wishReqs.find(x => x.status === 'pending'); return r ? { status: r.status, cost: r.cost, charged: r.charged, bal: pointBalance('k1'), avail: pointAvailable('k1') } : null; })()")
    ok("배포본: 소원 신청 → 승인 대기 등록·10개 홀드(잔액 255·쓸 수 있는 별 245)", pending and pending["status"] == "pending" and pending["charged"] == 0 and pending["bal"] == 255 and pending["avail"] == 245, pending)
    req = js("S.wishReqs.find(x => x.status === 'pending').id")
    # 중복 신청 차단
    dup = page.evaluate("""async () => { const w = S.wishes.find(x => x.id === '%s'); const before = S.wishReqs.length;
        const f = document.createElement('form'); f.dataset.form = 'wishAsk'; f.dataset.id = w.id; f.dataset.child = 'k1';
        f.innerHTML = '<textarea name="note"></textarea><p class="form-err"></p><button type="submit"></button>';
        document.body.appendChild(f); f.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
        await new Promise(r => setTimeout(r, 250)); const err = (f.querySelector('.form-err') || {}).innerText || ''; f.remove();
        return { err, added: S.wishReqs.length - before }; }""" % wid)
    ok("배포본: 같은 소원 중복 신청 차단", dup["added"] == 0 and "이미 신청" in dup["err"], dup)
    # 아이 권한 차단
    blocked = page.evaluate("""() => { const req = S.wishReqs.find(r => r.status === 'pending').id; const before = JSON.stringify([S.wishes.length, S.pointCfg, S.pointsEnabled, S.wishReqs.map(r => r.status)]);
        ACTIONS.wishForm(); ACTIONS.wishApprove(req); ACTIONS.wishReject(req); ACTIONS.wishDone(req); ACTIONS.pointToggle(); ACTIONS.pointCfgForm();
        const after = JSON.stringify([S.wishes.length, S.pointCfg, S.pointsEnabled, S.wishReqs.map(r => r.status)]);
        return { same: before === after, status: S.wishReqs.find(r => r.id === req).status, open: document.querySelector('#modal').open }; }""")
    ok("배포본: 아이는 보상 편집·승인·반려·완료·포인트 설정을 할 수 없음", blocked["same"] and blocked["status"] == "pending" and not blocked["open"], blocked)

    # 부모 승인·완료·반려
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ok("배포본 부모 소원함: 승인 대기 + 승인/반려 버튼", "소원 신청 관리" in page.inner_text("#main") and page.evaluate("!!document.querySelector('[data-a=wishApprove]') && !!document.querySelector('[data-a=wishReject]')"))
    shot("deploy-stage3-reward-wish-parent-iphone")
    page.evaluate("ACTIONS.wishApprove('%s')" % req)
    page.wait_for_timeout(400)
    ap = js("(() => { const r = S.wishReqs.find(x => x.id === '%s'); return { status: r.status, charged: r.charged, bal: pointBalance('k1'), avail: pointAvailable('k1') }; })()" % req)
    ok("배포본: 부모 승인 → 승인 완료·별 10개 차감(255→245)", ap["status"] == "approved" and ap["charged"] == 1 and ap["bal"] == 245 and ap["avail"] == 245, ap)
    page.evaluate("ACTIONS.wishDone('%s')" % req)
    page.wait_for_timeout(350)
    ok("배포본: 보상 완료 기록", js("(() => { const r = S.wishReqs.find(x => x.id === '%s'); return r.status === 'done' && r.doneAt > 0; })()" % req))
    # 반려 흐름
    wid2 = js("(S.wishes.find(w => w.title === '갖고 싶은 책') || {}).id")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.page='wish'; render({keepScroll:false}); ACTIONS.wishAsk('%s')" % wid2)
    page.wait_for_timeout(350)
    page.click('form[data-form=wishAsk] [type=submit]')
    page.wait_for_timeout(400)
    req2 = js("S.wishReqs.find(x => x.status === 'pending').id")
    held = js("({avail: pointAvailable('k1'), pend: pointPending('k1'), bal: pointBalance('k1')})")
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false}); ACTIONS.wishReject('%s')" % req2)
    page.wait_for_timeout(350)
    page.fill('form[data-form=wishReject] textarea[name=memo]', "이번 달은 다음에 사자")
    page.click('form[data-form=wishReject] [type=submit]')
    page.wait_for_timeout(400)
    rj = js("(() => { const r = S.wishReqs.find(x => x.id === '%s'); return { status: r.status, memo: r.memo, charged: r.charged, bal: pointBalance('k1'), avail: pointAvailable('k1') }; })()" % req2)
    ok("배포본: 반려(사유 메모)·홀드 해제·별 그대로(245)", held["avail"] == 205 and held["pend"] == 40 and rj["status"] == "rejected" and rj["memo"] == "이번 달은 다음에 사자" and rj["charged"] == 0 and rj["bal"] == 245 and rj["avail"] == 245, (held, rj))

    # 적립 내역
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.page='wish'; render({keepScroll:false}); (() => { const d = document.querySelector('.point-log'); if (d) d.open = true; })()")
    page.wait_for_timeout(300)
    plog = page.evaluate("() => [...document.querySelectorAll('.plog-list li')].map(li => li.innerText.replace(/\\s+/g, ' ').trim())")
    ok("배포본: 적립 내역에 학습·오늘 모두·여정·소원 사용 표시", any("학습 완료" in i for i in plog) and any("오늘 모두 완료" in i for i in plog) and any("배움 여정" in i for i in plog) and any("소원 사용" in i and "-10" in i for i in plog), plog[:3])

    # ---------- 5) 넘침·깨진 이미지·오류 (아이폰) ----------
    ov = {}
    for label, code in (("parent_home", "UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; UI.page=''; render({keepScroll:false})"),
                        ("journey", "UI.tab=1; UI.page=''; render({keepScroll:false})"),
                        ("detail", "UI.page=''; UI.tab=1; render({keepScroll:false}); ACTIONS.projectOpen('%s')" % ids["수학 5-1 개념"]),
                        ("wish_parent", "UI.page='wish'; render({keepScroll:false})"),
                        ("kid_home", "UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false})"),
                        ("wish_kid", "UI.page='wish'; render({keepScroll:false})")):
        page.evaluate(code)
        page.wait_for_timeout(400)
        ov[label] = overflow()
    ok("배포본 아이폰 375 가로 넘침 0", all(v == 0 for v in ov.values()), ov)
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; UI.page=''; render({keepScroll:false});")
    page.wait_for_timeout(350)
    shot("deploy-stage3-reward-today-parent-iphone")

    broken = {}
    for label, code in (("parent", "UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})"),
                        ("kid", "UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false})"),
                        ("wish_p", "UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})"),
                        ("wish_k", "UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.page='wish'; render({keepScroll:false})"),
                        ("detail", "UI.role='parent'; UI.device='parent'; UI.page=''; UI.tab=1; render({keepScroll:false}); ACTIONS.projectOpen('%s')" % ids["수학 5-1 개념"])):
        page.evaluate(code)
        page.wait_for_timeout(350)
        broken[label] = page.evaluate("""async () => { const imgs = [...document.querySelectorAll('img')]; await new Promise(r => setTimeout(r, 450));
            return imgs.filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src')); }""")
    ok("배포본 모든 화면에서 깨진 이미지 0", all(not v for v in broken.values()), broken)

    # ---------- 6) 아이패드 768 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ip = {"parent_home": overflow()}
    shot("deploy-stage3-reward-today-parent-ipad")
    page.evaluate("ACTIONS.projectOpen('%s')" % ids["수학 5-1 개념"])
    page.wait_for_timeout(450)
    ip["detail"] = overflow()
    shot("deploy-stage3-reward-journey-ipad")
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ip["wish_parent"] = overflow()
    shot("deploy-stage3-reward-wish-parent-ipad")
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ip["kid_home"] = overflow()
    shot("deploy-stage3-reward-today-kid-ipad")
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ip["wish_kid"] = overflow()
    shot("deploy-stage3-reward-wish-kid-ipad")
    ok("배포본 아이패드 768 가로 넘침 0", all(v == 0 for v in ip.values()), ip)
    ctx.close()
    br.close()

ext = [u for u in res["requests"] if not (u.startswith(BASE) or u.startswith("data:") or u.startswith("blob:"))]
ok("배포본 점검 중 외부(서버) 요청 0 — 이 기기에만 쓰기 로컬 전용", not ext, ext[:5])
res["console_errors"] = [c for c in res["console"] if c]
ok("배포본 콘솔·페이지 오류 0", not res["console_errors"] and not res["page_errors"], (res["console_errors"][:3], res["page_errors"][:3]))

fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
json.dump(res, open(os.path.join(HERE, "screenshots", "deploy-stage3-rewards-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
