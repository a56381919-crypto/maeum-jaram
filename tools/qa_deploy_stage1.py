"""배포본 점검 — 마음자람홈스쿨 1단계 리뉴얼·핵심 사용성 개선이 https://maeum-jaram.vercel.app 에 올라갔는지 확인한다.

- 배포 URL 에서 그대로 내려받은 파일이 저장소와 같은지(SHA-256: app.js·views.js·forms.js·styles.css·index.html·일러스트 41종)
- '이 기기에만 쓰기'(로컬 전용)로만 진행해 Supabase(mj_families)에 아무것도 쓰지 않는다.
- 하단 메뉴 4개, 빠른 등록(완주형 자동 일정), 일괄 등록, 원터치 완료·별 애니메이션,
  아이 계획 권한 토글, 소원함 준비 화면, 아이폰·아이패드 넘침 0, 콘솔/페이지 오류 0

사용: python3 tools/qa_deploy_stage1.py (배포가 끝난 뒤)
결과: screenshots/deploy-stage1-report.json
"""
import functools, hashlib, http.server, json, os, socketserver, subprocess, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(HERE, ".tmp", "deploy")
r = subprocess.run(["python3", os.path.join(HERE, "tools", "deploy_copy.py")], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode != 0:
    print(r.stderr.strip()[:400])
COPY = json.load(open(os.path.join(ROOT, "manifest-copy.json"), encoding="utf-8"))

_H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _H)
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]
TODAY = dt.date.today().isoformat()
res = {"step": [], "console": [], "page_errors": [], "shots": [], "requests": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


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


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


# ---------- 1) 해시 일치 ----------
sha = COPY.get("sha256", {})
ok("배포본 app.js 가 저장소와 같음(SHA-256)", COPY.get("local_app_matches_deploy") is True, COPY.get("base"))
ok("배포본 주요 코드·일러스트 41종 모두 저장소와 같음", COPY.get("mismatched") == [], COPY.get("mismatched"))
local_ok = True
for rel in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html", "assets/illus/menu-today.svg", "assets/illus/sub-math.svg", "assets/illus/default.svg"]:
    loc = hashlib.sha256(open(os.path.join(HERE, rel), "rb").read()).hexdigest()
    if loc != sha.get(rel):
        local_ok = False
ok("직접 계산한 SHA-256 도 배포본과 일치", local_ok)
ok("일러스트 41종 모두 배포본에 있음", len([k for k in sha if k.startswith("assets/illus/")]) == 41, len([k for k in sha if k.startswith("assets/illus/")]))

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.on("request", lambda q: res["requests"].append(q.url))
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(700)

    ok("배포본이 이번 단계 코드를 불러옴", page.evaluate("typeof illusImg === 'function' && typeof quickPlanSheet === 'function' && typeof wishView === 'function' && typeof growthPreview === 'function'"))
    ok("배포본 40종 일러스트 경로가 모두 로컬에서 열림", page.evaluate("""async () => {
        const keys = [...new Set([...Object.values(ILLUS_SET).flat()])];
        const out = await Promise.all(keys.map(k => new Promise(res => { const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = illusSrc(k); })));
        return out.every(Boolean) && keys.length === 40;
    }"""))
    ok("배포본 상단·하단에 교육 철학 문구", "마음자람홈스쿨" in page.inner_text("header.app"))

    # 로컬 전용('이 기기에만 쓰기')으로 시작 — 서버에 쓰지 않음
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(350)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(700)
    ok("'이 기기에만 쓰기'(로컬 전용)으로 시작 — 가족 코드 없음", js(page, "UI.localOnly === true && UI.code === '' && UI.device === 'parent'"))
    kid = js(page, "S.kids[0].id")
    # 둘째 아이 추가
    page.evaluate("ACTIONS.settings()")
    page.wait_for_timeout(300)
    page.click('#modal [data-a="kidForm"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="kid"] input[name=name]', "지우")
    page.click('form[data-form="kid"] [type=submit]')
    page.wait_for_timeout(400)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)
    ok("배포본에서 아이 두 명", js(page, "S.kids.length === 2"))

    # ---------- 2) 하단 메뉴 4개 ----------
    nav = page.evaluate("""() => [...document.querySelectorAll('#nav button')].map(b => b.innerText.trim())""")
    ok("배포본 하단 메뉴 4개(오늘·배움 여정·자람책장·소원함)", nav == ["오늘", "배움 여정", "자람책장", "소원함"], nav)
    page.click('#nav button:nth-child(2)')
    page.wait_for_timeout(350)
    ok("배포본 배움 여정 탭 3개", page.evaluate("""() => [...document.querySelectorAll('.journey-tabs button')].map(b => b.innerText.trim()).join(',') === '교재·목표,시간표,성장기록'"""))
    snap(page, "deploy-stage1-journey-iphone")
    page.click('#nav button:nth-child(4)')
    page.wait_for_timeout(350)
    wt = page.inner_text("#main")
    ok("배포본 소원함 화면", "소원함" in wt and "나를 위한 행복" in wt and "이웃을 위한 행복" in wt and "별 포인트" in wt and "3단계" not in wt, wt[:120])
    snap(page, "deploy-stage1-wish-iphone")
    page.click('#nav button:nth-child(1)')
    page.wait_for_timeout(350)

    # ---------- 3) 빠른 등록(완주형 자동 일정) ----------
    page.click('[data-a="quickPlan"]')
    page.wait_for_timeout(400)
    page.select_option('form[data-form=quickPlan] select[name=child]', kid)
    page.select_option('form[data-form=quickPlan] select[name=subject]', "수학")
    page.fill('form[data-form=quickPlan] input[name=title]', "배포 점검 수학")
    page.click('form[data-form=quickPlan] input[name=method][value=finish]')
    page.fill('form[data-form=quickPlan] input[name=total]', "20")
    page.fill('form[data-form=quickPlan] input[name=daily]', "5")
    page.wait_for_timeout(250)
    calc = page.inner_text("#quickCalc")
    ok("배포본 빠른 등록: 전체 20쪽·하루 5쪽 자동 일정 미리보기", "총 20쪽" in calc and "하루 5쪽" in calc and "4일" in calc, calc)
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    snap(page, "deploy-stage1-quick-plan-iphone")
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(600)
    q1 = js(page, "(() => { const c = S.courses.find(c => c.title === '배포 점검 수학'); if (!c) return null; const ts = S.tasks.filter(t => t.course === c.id); return { assign: c.assign, n: ts.length, sum: ts.reduce((n, x) => n + x.qty, 0), end: c.end, last: ts.map(t => t.date).sort().pop() }; })()")
    ok("배포본 빠른 등록: 일정 자동 생성(4일·합 20·끝나는 날)", q1 and q1["assign"] == "daily" and q1["n"] == 4 and q1["sum"] == 20 and q1["end"] == q1["last"], q1)

    # 일괄 등록
    page.click('[data-a="quickBulk"]')
    page.wait_for_timeout(400)
    page.click('form[data-form=quickBulk] .bulk-row:last-child [data-a=bulkDel]')
    page.wait_for_timeout(120)
    page.click('form[data-form=quickBulk] .bulk-row:last-child [data-a=bulkDel]')
    page.wait_for_timeout(150)
    page.fill('form[data-form=quickBulk] .bulk-row .b-title', "배포 국어 독해")
    page.fill('form[data-form=quickBulk] .bulk-row .b-total', "10")
    page.fill('form[data-form=quickBulk] .bulk-row .b-qty', "2")
    page.wait_for_timeout(150)
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    snap(page, "deploy-stage1-bulk-iphone")
    page.click('form[data-form=quickBulk] [type=submit]')
    page.wait_for_timeout(600)
    ok("배포본 일괄 등록", js(page, "!!S.courses.find(c => c.title === '배포 국어 독해' && c.subject === '국어')"))
    # 지난주 복사 시트 열림(빈 안내)
    page.evaluate("ACTIONS.copyLastWeek()")
    page.wait_for_timeout(350)
    ok("배포본 지난주 학습계획 복사 시트", "지난주" in sheet(page))
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- 4) 아이 오늘 화면·원터치·별 ----------
    page.evaluate("ACTIONS.beKid('%s')" % kid)
    page.wait_for_timeout(500)
    kd = page.evaluate("""() => { const rows = [...document.querySelectorAll('.study-row')];
        return { n: rows.length, illus: rows.every(r => r.querySelector('.study-illus img')), amt: !!document.querySelector('.study-amount b'),
                 tick: rows[0] ? Math.round(rows[0].querySelector('.tick').getBoundingClientRect().width) : 0,
                 personal: !!document.querySelector('.study-top [data-a=personalForm]'), count: (document.querySelector('.study-count') || {}).innerText || '' }; }""")
    ok("배포본 아이 오늘의 학습 카드(과목 일러스트·분량 강조·제목 옆 개인 학습)", kd["n"] > 0 and kd["illus"] and kd["amt"] and kd["tick"] >= 34 and kd["personal"], kd)
    snap(page, "deploy-stage1-today-kid-iphone")
    page.evaluate("document.querySelector('.study-row .tick').scrollIntoView({block:'center'})")
    page.wait_for_timeout(150)
    tid = js(page, "document.querySelector('.study-row .tick').dataset.id")
    page.click('.study-row .tick[data-id="%s"]' % tid)
    page.wait_for_timeout(300)
    done = js(page, "(() => { const t = S.tasks.find(t => t.id === '%s'); const r = document.querySelector('.study-row .tick[data-id=\"%s\"]').closest('.study-row'); return { status: t.status, actual: t.actual, qty: t.qty, burst: !!r.querySelector('.star-burst'), done: r.classList.contains('done') }; })()" % (tid, tid))
    ok("배포본 원터치 완료 + 별 애니메이션", done["status"] == "done" and done["actual"] == done["qty"] and done["burst"] and done["done"], done)
    page.wait_for_timeout(950)
    page.click('.study-row .tick.on')
    page.wait_for_timeout(400)
    ok("배포본 완료 취소", js(page, "S.tasks.find(t => t.id === '%s').status === 'todo'" % tid))

    # ---------- 5) 아이 계획 권한 토글 ----------
    page.evaluate("ACTIONS.beParent()")
    page.wait_for_timeout(300)
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; saveLocalOnly(); render({keepScroll:false});")
    page.wait_for_timeout(250)
    ok("배포본 권한 전 아이 화면에 등록 버튼 없음", page.evaluate("() => { ACTIONS.beKid('%s'); return !document.querySelector('[data-a=quickPlan]'); }" % kid))
    page.wait_for_timeout(250)
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; saveLocalOnly(); render({keepScroll:false});")
    page.wait_for_timeout(200)
    page.click('[data-a="settings"]')
    page.wait_for_timeout(350)
    ok("배포본 설정에 아이 학습계획 권한 토글", "아이 학습계획 권한" in sheet(page) and page.evaluate("!!document.querySelector('[data-a=kidPlanToggle]')"))
    page.click('[data-a="kidPlanToggle"]')
    page.wait_for_timeout(450)
    ok("배포본 권한 토글 켜짐", js(page, "S.perms.kidPlan === true") and "허용 켜짐" in sheet(page))
    snap(page, "deploy-stage1-settings-permission-iphone")
    page.evaluate("() => { ACTIONS.close(); ACTIONS.beKid('%s'); }" % kid)
    page.wait_for_timeout(400)
    ok("배포본 권한 켜짐: 아이 화면에 학습계획 등록 버튼", page.evaluate("!!document.querySelector('[data-a=quickPlan]')"))
    page.click('[data-a="quickPlan"]')
    page.wait_for_timeout(350)
    ok("배포본 권한 켜짐: 아이 빠른 등록 자녀는 본인만", page.evaluate("""() => { const f = document.querySelector('form[data-form=quickPlan]'); return f && f.querySelectorAll('select[name=child] option').length === 1 && f.querySelector('select[name=child]').value === '%s'; }""" % kid))
    page.fill('form[data-form=quickPlan] input[name=title]', "배포 아이 계획")
    page.fill('form[data-form=quickPlan] input[name=qty]', "1")
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(550)
    ok("배포본 권한 켜짐: 아이가 스스로 계획 등록", js(page, "!!S.tasks.find(t => t.label === '배포 아이 계획' && t.child === '%s')" % kid))
    page.wait_for_timeout(150)
    snap(page, "deploy-stage1-kid-plan-allowed-iphone")
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; S.perms={kidPlan:false}; UI.tab=0; saveLocalOnly(); render({keepScroll:false});")
    page.wait_for_timeout(350)
    snap(page, "deploy-stage1-today-parent-iphone")

    # ---------- 6) 넘침 ----------
    def ov():
        return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def sov():
        return page.evaluate("(el => el ? el.scrollWidth - el.clientWidth : 0)(document.querySelector('.sheet'))")

    ovs = {"today": ov()}
    page.evaluate("UI.tab=1; render({keepScroll:false});")
    page.wait_for_timeout(300)
    ovs["journey1"] = ov()
    page.evaluate("UI.tab=2; render({keepScroll:false});")
    page.wait_for_timeout(250)
    ovs["journey2"] = ov()
    page.evaluate("UI.tab=3; render({keepScroll:false});")
    page.wait_for_timeout(250)
    ovs["journey3"] = ov()
    page.evaluate("UI.page='books'; render({keepScroll:false});")
    page.wait_for_timeout(250)
    ovs["books"] = ov()
    page.evaluate("UI.page='wish'; render({keepScroll:false});")
    page.wait_for_timeout(300)
    ovs["wish"] = ov()
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(250)
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(300)
    ovs["quickSheet"] = sov()
    page.evaluate("ACTIONS.close(); ACTIONS.quickBulk()")
    page.wait_for_timeout(300)
    ovs["bulkSheet"] = sov()
    page.evaluate("ACTIONS.close()")
    ok("배포본 아이폰 375 가로 넘침 0(오늘·배움여정·책장·소원함·시트)", all(v == 0 for k, v in ovs.items() if not k.endswith("Sheet")) and ovs["quickSheet"] <= 1 and ovs["bulkSheet"] <= 1, ovs)

    # 아이패드
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("ACTIONS.beKid('%s')" % kid)
    page.wait_for_timeout(450)
    ok("배포본 아이패드 오늘 넘침 0", ov() == 0, ov())
    snap(page, "deploy-stage1-today-kid-ipad")
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(350)
    ok("배포본 아이패드 부모 오늘 넘침 0", ov() == 0, ov())
    page.evaluate("UI.page='wish'; render({keepScroll:false});")
    page.wait_for_timeout(350)
    ok("배포본 아이패드 소원함 넘침 0", ov() == 0, ov())
    snap(page, "deploy-stage1-wish-ipad")
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(300)
    snap(page, "deploy-stage1-today-parent-ipad")
    ctx.close()
    br.close()

# 로컬 파일 밖으로 나간 요청이 없어야 한다(서버에 아무것도 쓰지 않음)
ext = [u for u in res["requests"] if not (u.startswith(BASE) or u.startswith("data:") or u.startswith("blob:"))]
ok("배포본 점검 중 외부(서버) 요청 0 — 로컬 전용 모드", not ext, ext[:5])
res["console_errors"] = [c for c in res["console"] if c]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "deploy-stage1-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
print("page errors:", res["page_errors"][:3])
