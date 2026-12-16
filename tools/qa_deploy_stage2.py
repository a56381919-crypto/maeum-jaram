"""배포본 점검 — 마음자람홈스쿨 2단계 배움 여정 + 오늘의 학습 UI 개선이 https://maeum-jaram.vercel.app 에 올라갔는지 확인한다.

- 배포 URL 에서 그대로 내려받은 파일이 저장소와 같은지(SHA-256: 코드·일러스트 41종)
- '이 기기에만 쓰기'(로컬 전용)로만 진행해 Supabase(mj_families)에 아무것도 쓰지 않는다.
- 교재 등록 → 배움 프로젝트 자동 생성, 성장 여정 5단계, 중간 목표 자동·수정, 특별 보상, 아이 읽기 전용
- 오늘의 학습 UI(부드러운 테두리·큰 일러스트·분량 강조·큰 체크·과목 파스텔), 깨진 이미지 0, 넘침 0

사용: python3 tools/qa_deploy_stage2.py (배포가 끝난 뒤)
결과: screenshots/deploy-stage2-report.json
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

_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]
TODAY = dt.date.today().isoformat()
res = {"step": [], "console": [], "page_errors": [], "shots": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra)[:300] if not cond else ""))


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


def overflow(page):
    return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


sha = COPY.get("sha256", {})
ok("배포본 app.js 가 저장소와 같음(SHA-256)", COPY.get("local_app_matches_deploy") is True, COPY.get("base"))
ok("주요 코드·일러스트 41종 모두 저장소와 같음", COPY.get("mismatched") == [], COPY.get("mismatched"))
local_ok = True
for rel in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html", "assets/illus/grow-seed.svg", "assets/illus/grow-fruit.svg"]:
    loc = hashlib.sha256(open(os.path.join(HERE, rel), "rb").read()).hexdigest()
    if loc != sha.get(rel):
        local_ok = False
ok("직접 계산한 SHA-256 도 배포본과 일치", local_ok)

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(700)
    ok("배포본이 2단계 코드를 불러옴", page.evaluate("typeof projectPage === 'function' && typeof projectStats === 'function' && typeof msOf === 'function' && typeof GROW_STAGES !== 'undefined' && typeof subjectClass === 'function'"))

    # 로컬 전용('이 기기에만 쓰기')으로 시작 — 서버에 쓰지 않음
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(350)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(700)
    ok("'이 기기에만 쓰기'(로컬 전용)으로 시작 — 가족 코드 없음", js(page, "UI.localOnly === true && UI.code === ''"))

    # 교재 등록 → 프로젝트 자동 생성
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=quickPlan] select[name=subject]', "수학")
    page.fill('form[data-form=quickPlan] input[name=title]', "수학 5-1 개념")
    page.click('form[data-form=quickPlan] input[name=method][value=finish]')
    page.wait_for_timeout(200)
    page.fill('form[data-form=quickPlan] input[name=total]', "40")
    page.fill('form[data-form=quickPlan] input[name=daily]', "4")
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(700)
    cid = js(page, "(S.courses[0] || {}).id")
    st = js(page, "(() => { const s = projectStats(courseOf('%s')); return { total: s.total, pct: s.pct, ms: msOf(courseOf('%s')).list.length }; })()" % (cid, cid))
    ok("배포본에서 교재 등록 → 배움 프로젝트 자동 생성", bool(cid) and st["total"] == 40 and st["ms"] == 4, st)

    page.evaluate("UI.tab=1; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    card = page.evaluate("""() => { const r = document.querySelector('.course-row.project-row'); if (!r) return null;
        return { illus: !!r.querySelector('.pj-thumb img, .pj-thumb .course-cover'), title: (r.querySelector('h3') || {}).innerText,
            count: !!r.querySelector('.pj-count'), pct: (r.querySelector('.pj-percent') || {}).innerText, eta: (r.querySelector('.pj-eta') || {}).innerText,
            road: r.querySelectorAll('.pj-road span').length }; }""")
    ok("배포본 프로젝트 카드 6가지 항목", bool(card) and card["illus"] and card["title"] == "수학 5-1 개념" and card["count"] and card["pct"].endswith("%") and card["road"] == 5 and "완료일" in card["eta"], card)
    snap(page, "deploy-stage2-projects-iphone")

    page.evaluate("ACTIONS.projectOpen('%s')" % cid)
    page.wait_for_timeout(500)
    d = page.evaluate("""() => ({ h1: (document.querySelector('#main h1') || {}).innerText, icons: [...document.querySelectorAll('.pj-stop img')].map(i => i.getAttribute('data-illus')),
        ms: document.querySelectorAll('.pj-ms').length, text: document.getElementById('main').innerText })""")
    ok("배포본 성장 여정 5단계(씨앗→열매)", d["icons"] == ["grow-seed", "grow-sprout", "grow-leaf", "grow-bud", "grow-fruit"], d["icons"])
    ok("배포본 중간 목표 자동 4개·별 포인트 안내", d["ms"] == 4 and "3단계에서 별 포인트" in d["text"], d["ms"])
    snap(page, "deploy-stage2-journey-iphone")
    page.evaluate("window.scrollTo(0, 760)"); page.wait_for_timeout(250)
    snap(page, "deploy-stage2-journey-path-iphone")
    page.evaluate("window.scrollTo(0, 0)")

    # 중간 목표 수정 · 특별 보상 (배포본에서 실제 동작)
    page.evaluate("ACTIONS.msForm('%s|auto-25')" % cid)
    page.wait_for_timeout(400)
    page.fill('form[data-form=milestone] input[name=name]', "1단원 끝내기")
    page.fill('form[data-form=milestone] input[name=at]', "12")
    page.click('form[data-form=milestone] [type=submit]')
    page.wait_for_timeout(600)
    ms = js(page, "courseOf('%s').milestones" % cid)
    ok("배포본 중간 목표 수정 저장", isinstance(ms, list) and ms and ms[0]["name"] == "1단원 끝내기", ms)
    page.evaluate("ACTIONS.rewardForm('%s')" % cid)
    page.wait_for_timeout(400)
    page.fill('form[data-form=reward] input[name=text]', "가족 영화관 나들이")
    page.click('form[data-form=reward] [type=submit]')
    page.wait_for_timeout(600)
    ok("배포본 특별 보상 저장·표시", js(page, "courseOf('%s').reward.text" % cid) == "가족 영화관 나들이" and "가족 영화관 나들이" in page.inner_text("#main"))

    # 오늘의 학습 UI
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ui = page.evaluate("""() => { const cs = e => getComputedStyle(e); const hero = document.querySelector('.hero'); const r = document.querySelector('.today-row');
        const amt = r ? r.querySelector('.task-amt b') : null;
        return { heroH: Math.round(hero.getBoundingClientRect().height), border: cs(document.querySelector('.today-top')).borderTopColor,
            rowBorder: r ? cs(r).borderTopColor : '', rowBg: r ? cs(r).backgroundColor : '',
            illus: r ? Math.round((r.querySelector('.row-illus img, .row-illus .course-cover') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width) : 0,
            amt: amt ? parseFloat(cs(amt).fontSize) : 0, summaries: document.querySelectorAll('.dash-summary').length, firstRow: r ? Math.round(r.getBoundingClientRect().top) : 0 }; }""")
    ok("배포본 부드러운 테두리·컴팩트 인사·통합 진행률", ui["border"] != "rgb(48, 48, 48)" and ui["heroH"] <= 90 and ui["summaries"] == 1, ui)
    ok("배포본 과목 일러스트 48px 이상·분량 18px 이상", ui["illus"] >= 48 and ui["amt"] >= 18, (ui["illus"], ui["amt"]))
    ok("배포본 첫 화면에서 오늘 학습이 보임", 0 < ui["firstRow"] <= 700, ui["firstRow"])
    snap(page, "deploy-stage2-today-parent-iphone")

    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId=(S.kids[0]||{}).id; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(450)
    kid = page.evaluate("""() => { const r = document.querySelector('.study-row'); const tick = r.querySelector('.tick');
        return { tick: Math.round(tick.getBoundingClientRect().width), illus: Math.round((r.querySelector('.study-illus img') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width),
            mv: !document.querySelector('.study-row .mv') || document.querySelector('.study-row .mv').offsetParent === null,
            text: document.getElementById('main').innerText }; }""")
    ok("배포본 아이 화면 큰 체크(44px+)·큰 일러스트·순서 버튼 숨김", kid["tick"] >= 44 and kid["illus"] >= 46 and kid["mv"], kid)
    ok("배포본 아이 화면에 개발 단계 안내 없음", all(x not in kid["text"] for x in ["3단계", "준비 중", "별 포인트"]), kid["text"][:160])
    snap(page, "deploy-stage2-today-kid-iphone")
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(400)

    # 모든 그림이 실제로 그려지는지
    broken = {}
    for label, code in (("parent", "UI.page=''; UI.tab=0; render({keepScroll:false})"),
                        ("journey", "UI.tab=1; render({keepScroll:false})"),
                        ("detail", "ACTIONS.projectOpen('%s')" % cid),
                        ("books", "UI.page='books'; render({keepScroll:false})"),
                        ("wish", "UI.page='wish'; render({keepScroll:false})"),
                        ("growth", "UI.page=''; UI.tab=3; render({keepScroll:false})")):
        page.evaluate(code)
        page.wait_for_timeout(400)
        broken[label] = page.evaluate("""async () => { const imgs = [...document.querySelectorAll('img')];
            await new Promise(r => setTimeout(r, 500));
            return imgs.filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src')); }""")
    ok("배포본 모든 화면의 그림이 그려짐(깨진 이미지 0)", all(not v for v in broken.values()), broken)

    ov = {}
    page.set_viewport_size({"width": 375, "height": 812})
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false})"); page.wait_for_timeout(350)
    ov["today"] = overflow(page)
    page.evaluate("UI.tab=1; render({keepScroll:false})"); page.wait_for_timeout(350)
    ov["projects"] = overflow(page)
    page.evaluate("ACTIONS.projectOpen('%s')" % cid); page.wait_for_timeout(400)
    ov["detail"] = overflow(page)
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false})"); page.wait_for_timeout(400)
    ov["ipad_today"] = overflow(page)
    snap(page, "deploy-stage2-today-parent-ipad")
    page.evaluate("UI.tab=1; render({keepScroll:false})"); page.wait_for_timeout(350)
    ov["ipad_projects"] = overflow(page)
    page.evaluate("ACTIONS.projectOpen('%s')" % cid); page.wait_for_timeout(400)
    ov["ipad_detail"] = overflow(page)
    snap(page, "deploy-stage2-journey-ipad")
    ok("배포본 아이폰·아이패드 가로 넘침 0", all(v == 0 for v in ov.values()), ov)
    ok("배포본 콘솔·페이지 오류 0", not [c for c in res["console"] if c] and not res["page_errors"], (res["console"][:3], res["page_errors"][:3]))
    ctx.close()
    br.close()

fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails)}
res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
json.dump(res, open(os.path.join(HERE, "screenshots", "deploy-stage2-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("page errors:", res["page_errors"][:3])
print("console errors:", res["console_errors"][:5])
