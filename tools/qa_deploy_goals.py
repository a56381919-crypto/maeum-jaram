"""배포본 점검 — https://maeum-jaram.vercel.app 에 3순위(목표 중심 교육과정) 코드가 올라갔는지 눌러 본다.
서버에 아무것도 쓰지 않도록 '이 기기에만 쓰기'로 시작한다.

사용: python3 tools/qa_deploy_goals.py
결과: screenshots/deploy-goals-report.json
"""
import functools, http.server, json, os, socketserver, subprocess, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
subprocess.run(["python3", os.path.join(HERE, "tools", "deploy_copy.py")], check=True)
ROOT = os.path.join(HERE, ".tmp", "deploy")
_H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _H)
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]
COPY = json.load(open(os.path.join(ROOT, "manifest-copy.json"), encoding="utf-8"))
TODAY = dt.date.today().isoformat()
res = {"step": [], "console": [], "page_errors": [], "shots": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


def snap(page, name):
    try:
        page.evaluate("document.getElementById('toast').hidden = true")
    except Exception:
        pass
    page.wait_for_timeout(140)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.goto(BASE, wait_until="load", timeout=60000)
    page.wait_for_timeout(800)

    ok("배포본 app.js 가 저장소와 같음(내려받아 SHA-256 확인)", COPY["local_app_matches_deploy"], COPY["base"])
    ok("배포본이 이번 단계 코드를 불러옴", page.evaluate("typeof goalStats === 'function' && typeof goalDday === 'function' && typeof goalTemplates === 'function'"))
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(400)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(800)

    ok("부모 홈에 '+ 교육 목표' 바로가기", "교육 목표" in page.evaluate("document.getElementById('main').innerText"))
    page.evaluate("ACTIONS.goalForm('')")
    page.wait_for_timeout(420)
    kinds = page.evaluate("[...document.querySelectorAll('form[data-form=goal] select[name=kind] option')].map(o => o.value)")
    ok("배포본 목표 폼에 구분 7가지", kinds == ["연간 목표", "학기 목표", "검정고시", "한능검", "영어 시험", "프로젝트", "기타"], kinds)
    page.select_option('form[data-form=goal] select[name=kind]', "검정고시")
    page.fill('form[data-form=goal] input[name=title]', "중졸 검정고시 대비")
    page.fill('form[data-form=goal] input[name=start]', TODAY)
    page.fill('form[data-form=goal] input[name=end]', add(TODAY, 60))
    page.click('form[data-form=goal] [type=submit]')
    page.wait_for_timeout(800)
    g = page.evaluate("""() => { const g = S.goals[0]; return g ? { id: g.id, title: g.title, sheet: document.querySelector('#modal').innerText } : null; }""")
    ok("배포본에서 목표 등록", bool(g) and g["title"] == "중졸 검정고시 대비", g and g["title"])
    ok("등록 뒤 목표 상세·0% 진행률", bool(g) and "목표 달성 진행률" in g["sheet"] and "0%" in g["sheet"], g and g["sheet"][:120])
    snap(page, "deploy-goals-detail-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    page.evaluate("ACTIONS.goalNewCourse('%s')" % g["id"])
    page.wait_for_timeout(420)
    goal_pre = page.evaluate("document.querySelector('form[data-form=course] select[name=goalId]').value")
    ok("목표 상세의 새 교재가 목표를 미리 고름", goal_pre == g["id"], goal_pre)
    page.fill('form[data-form=course] input[name=subject]', "국어")
    page.fill('form[data-form=course] input[name=title]', "검정고시 국어")
    page.fill('form[data-form=course] input[name=start]', TODAY)
    page.fill('form[data-form=course] input[name=end]', add(TODAY, 60))
    page.fill('form[data-form=course] input[name=total]', "60")
    for v in range(7):
        sel = 'form[data-form="course"] input[name="days"][value="%d"]' % v
        if not page.is_checked(sel):
            page.check(sel)
    page.wait_for_timeout(180)
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(750)
    st = page.evaluate("""(gid) => { const g = goalOf(gid); const s = goalStats(g);
        return { courses: s.courses, total: s.total, pct: s.pct, d: goalDday(g).text,
                 goalId: S.courses[0].goalId }; }""", g["id"])
    ok("배포본에서 교재를 목표에 연결", st["courses"] == 1 and st["total"] == 60 and st["goalId"] == g["id"], st)
    ok("배포본 목표 카드 D-day", st["d"] == "D-60", st["d"])
    page.evaluate("UI.tab=1; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    gv = page.evaluate("""() => ({ text: document.querySelector('.goal-card').innerText,
        rows: document.querySelectorAll('.goal-courses article.row').length })""")
    ok("배포본 교육과정 목표별 보기", "중졸 검정고시 대비" in gv["text"] and "D-60" in gv["text"] and gv["rows"] == 1, gv)
    snap(page, "deploy-goals-goalview-iphone")

    page.evaluate("""() => { const g = S.goals[0]; const c = goalCourses(g)[0];
        S.tasks.filter(t => t.course === c.id).slice(0, 10).forEach(t => completeTask(t)); save(); }""")
    page.wait_for_timeout(450)
    prog = page.evaluate("(gid) => { const g = goalOf(gid); return { pct: goalStats(g).pct, badge: document.querySelector('.goal-card .goal-dday').textContent }; }", g["id"])
    ok("배포본 학습 완료로 목표 진행률이 오름", prog["pct"] == 17 and prog["badge"] == "D-60", prog)

    page.evaluate("ACTIONS.goalTemplate()")
    page.wait_for_timeout(450)
    tp = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { opts: [...f.querySelectorAll('select[name=tplKey] option')].length,
                 rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length }; }""")
    ok("배포본 목표 템플릿 8종(맞춤 3 + 기존 5)", tp["opts"] == 8 and tp["rows"] == 15, tp)
    snap(page, "deploy-goals-template-iphone")
    page.select_option('form[data-form=goalTemplate] select[name=tplKey]', "read")
    page.wait_for_timeout(300)
    rd = page.evaluate("document.querySelectorAll('#tplCourses .goal-tpl-row').length")
    ok("배포본 템플릿을 바꾸면 교재 묶음이 바뀜(독서 2개)", rd == 2, rd)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    page.evaluate("ACTIONS.goalCopy('%s')" % g["id"])
    page.wait_for_timeout(420)
    cp = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalCopy]');
        return { title: f.elements.title.value, n: goalCourses(S.goals[0]).length }; }""")
    ok("배포본 목표 복제 시트", cp["title"].endswith("(복제)") and cp["n"] == 1, cp)
    page.click('form[data-form=goalCopy] [type=submit]')
    page.wait_for_timeout(900)
    dup = page.evaluate("""() => { const g = S.goals.find(g => g.title.endsWith('(복제)')); if (!g) return null;
        const cs = goalCourses(g); return { courses: cs.length, actual: cs.map(c => sum(S.tasks.filter(t => t.course === c.id), t => Number(t.actual) || 0)) }; }""")
    ok("배포본 목표 복제(완료 기록 없음)", bool(dup) and dup["courses"] == 1 and all(x == 0 for x in dup["actual"]), dup)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    page.evaluate("UI.role='student'; UI.studentId=S.kids[0].id; UI.device='child'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(500)
    sv = page.evaluate("""() => ({ text: document.getElementById('main').innerText,
        manage: document.querySelectorAll('#main [data-a=goalForm],#main [data-a=goalTemplate],#main [data-a=goalDelete],#main [data-a=goalCopy]').length })""")
    ok("배포본 아이 홈에 나의 목표(D-day·%)", "나의 목표" in sv["text"] and "D-60" in sv["text"] and "%" in sv["text"], sv["text"][:160])
    ok("배포본 아이 화면에 목표 관리 버튼 없음", sv["manage"] == 0, sv["manage"])
    snap(page, "deploy-goals-student-iphone")
    page.evaluate("ACTIONS.close(); ACTIONS.goalForm('')")
    page.wait_for_timeout(350)
    ok("배포본에서 아이는 목표를 만들 수 없음", not page.evaluate("document.querySelector('#modal').open") and "부모님" in page.evaluate("document.getElementById('toast').textContent"))

    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=1; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(500)
    m = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("배포본 아이패드 목표별 보기 넘침 0", m == 0, m)
    snap(page, "deploy-goals-goalview-ipad")
    ctx.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "deploy-goals-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
print("page errors:", res["page_errors"][:3])
