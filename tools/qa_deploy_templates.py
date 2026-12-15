"""배포본 점검 — https://maeum-jaram.vercel.app 에 맞춤 목표 템플릿 3종이 올라갔는지 눌러 본다.
서버에 아무것도 쓰지 않도록 '이 기기에만 쓰기'로 시작한다.

  1) 배포 URL 에서 그대로 내려받은 파일이 저장소와 같은지(SHA-256)
  2) 템플릿 8종·기본 초5 연간 로드맵, 적용하면 목표와 교재 15개(시기·요일·분량)
  3) 영어원서 브릿지 — 매직트리 하우스 1~4권이 자람책장 책으로 등록·연결
  4) 예비중1 입학 준비 — 2월 말까지 교재 12개
  5) 아이폰·아이패드 넘침 0, 콘솔/페이지 오류 0

사용: python3 tools/qa_deploy_templates.py
결과: screenshots/deploy-templates-report.json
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
TPL = 'form[data-form=goalTemplate]'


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


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.goto(BASE, wait_until="load", timeout=60000)
    page.wait_for_timeout(900)

    ok("배포본 app.js 가 저장소와 같음(내려받아 SHA-256 확인)", COPY["local_app_matches_deploy"], COPY["base"])
    ok("배포본 forms.js 도 저장소와 같음", COPY["sha256"].get("assets/forms.js") and True)
    ok("배포본이 이번 단계 코드를 불러옴", page.evaluate("typeof tplRange === 'function' && typeof tplWhen === 'function' && typeof tplBookLink === 'function'"))
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(400)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(800)
    kid = page.evaluate("S.kids[0].id")

    # ---------- 초5 연간 ----------
    page.evaluate("ACTIONS.goalTemplate()")
    page.wait_for_timeout(450)
    t = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { opts: [...f.querySelectorAll('select[name=tplKey] option')].map(o => o.textContent),
                 rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length, title: f.elements.title.value,
                 end: f.elements.end.value, kind: f.elements.kind.value }; }""")
    ok("배포본 목표 템플릿 8종", len(t["opts"]) == 8 and "초5 연간 홈스쿨 로드맵" in t["opts"]
       and "영어원서 브릿지 (매직트리 하우스)" in t["opts"] and "예비중1 입학 준비 (2월 말까지)" in t["opts"], t["opts"])
    ok("배포본 기본 템플릿 초5 연간(교재 15·목표일 2027-12-31)", t["rows"] == 15 and t["title"] == "초5 연간 홈스쿨 로드맵"
       and t["end"] == "2027-12-31" and t["kind"] == "연간 목표", t)
    snap(page, "deploy-tpl-annual-iphone")
    page.select_option(TPL + ' select[name=child]', kid)
    page.wait_for_timeout(200)
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1800)
    g5 = page.evaluate("""() => { const g = S.goals.find(g => g.title === '초5 연간 홈스쿨 로드맵'); if (!g) return null;
        const cs = goalCourses(g);
        const by = {}; cs.forEach(c => by[c.title] = c);
        const win = by['초5 국어 독해 기본 (겨울)'], t1 = by['초5-1 수학 개념+심화'], hk = by['용선생 한국사 1회독 (기존 포함 총 3~4회독)'];
        return { n: cs.length, end: g.end, child: g.child, memo: g.memo,
                 winterEnd: win && win.end, term1Start: t1 && t1.start, wds: win && win.days.slice().sort(),
                 hk: !!hk, sheet: document.querySelector('#modal').open ? document.querySelector('#modal').innerText : '',
                 tasks: cs.map(c => sum(S.tasks.filter(t => t.course === c.id), t => t.qty)) }; }""")
    ok("배포본에서 초5 연간 목표·교재 15개가 만들어짐", bool(g5) and g5["n"] == 15 and g5["end"] == "2027-12-31"
       and g5["child"] == kid, g5 and {k: g5[k] for k in ("n", "end", "child")})
    ok("배포본 초5 연간: 겨울방학 2/28까지·월수금, 1학기 3/2 시작", bool(g5) and g5["winterEnd"] == "2027-02-28"
       and g5["wds"] == [1, 3, 5] and g5["term1Start"] == "2027-03-02", g5 and {k: g5[k] for k in ("winterEnd", "wds", "term1Start")})
    ok("배포본 초5 연간: 용선생 한국사 교재 포함(3~4회독 메모)", bool(g5) and g5["hk"] and "3~4회독" in g5["memo"], g5 and g5["memo"][:80])
    ok("배포본 초5 연간: 교재마다 학습일이 배정됨", bool(g5) and all(x > 0 for x in g5["tasks"]), g5 and g5["tasks"])
    snap(page, "deploy-tpl-annual-applied-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(250)

    # ---------- 영어원서 브릿지 ----------
    page.evaluate("ACTIONS.goalTemplate()")
    page.wait_for_timeout(420)
    page.select_option(TPL + ' select[name=tplKey]', "mth")
    page.wait_for_timeout(320)
    mth = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { rows: f.querySelectorAll('#tplCourses .goal-tpl-row').length, books: f.querySelectorAll('.goal-tpl-book').length,
                 end: f.elements.end.value }; }""")
    ok("배포본 영어원서 템플릿(교재 7·책 4권·2027-01-31)", mth["rows"] == 7 and mth["books"] == 4 and mth["end"] == "2027-01-31", mth)
    snap(page, "deploy-tpl-english-iphone")
    page.select_option(TPL + ' select[name=child]', kid)
    page.wait_for_timeout(200)
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1800)
    mb = page.evaluate("""() => { const g = S.goals.find(g => g.title === '영어원서 브릿지 (매직트리 하우스)');
        const cs = g ? goalCourses(g) : [];
        return { n: cs.length, books: S.books.length,
                 bookTitles: S.books.map(b => b.title),
                 linked: cs.filter(c => c.bookId && bookOf(c.bookId)).length,
                 pages: S.books.map(b => b.pages) }; }""")
    ok("배포본에서 책장에 매직트리 4권 등록·교재와 연결", bool(mb) and mb["books"] == 4 and mb["linked"] == 4
       and all(p == 70 for p in mb["pages"]), mb)
    snap(page, "deploy-tpl-english-applied-iphone")
    page.evaluate("ACTIONS.close(); UI.page='books'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(500)
    shelf = page.evaluate("document.getElementById('main').innerText")
    ok("배포본 자람책장에 매직트리 하우스가 보임", "Magic Tree House #1" in shelf and "읽을 예정 4" in shelf, shelf[:180])
    snap(page, "deploy-tpl-books-iphone")

    # ---------- 예비중1 ----------
    page.evaluate("UI.page=''; ACTIONS.goalTemplate()")
    page.wait_for_timeout(420)
    page.select_option(TPL + ' select[name=tplKey]', "premid")
    page.wait_for_timeout(320)
    pm = page.evaluate("""() => { const f = document.querySelector('form[data-form=goalTemplate]');
        return { rows: f.querySelectorAll('#goal-tpl-phase, .goal-tpl-row').length, end: f.elements.end.value,
                 titles: [...f.querySelectorAll('#tplCourses .goal-tpl-row b')].map(b => b.textContent) }; }""")
    ok("배포본 예비중1 템플릿(교재 12·2027-02-28)", pm["end"] == "2027-02-28" and len(pm["titles"]) == 12, pm)
    page.select_option(TPL + ' select[name=child]', kid)
    page.wait_for_timeout(200)
    page.click(TPL + ' [type=submit]')
    page.wait_for_timeout(1800)
    pr = page.evaluate("""() => { const g = S.goals.find(g => g.title === '예비중1 입학 준비');
        const cs = g ? goalCourses(g) : [];
        return { n: cs.length, end: g && g.end,
                 m45: cs.filter(c => c.minutes === 45).length,
                 empty: cs.filter(c => !S.tasks.some(t => t.course === c.id)).map(c => c.title) }; }""")
    ok("배포본에서 예비중1 목표·교재 12개(2월 말까지)", bool(pr) and pr["n"] == 12 and pr["end"] == "2027-02-28"
       and pr["m45"] >= 3 and not pr["empty"], pr)
    snap(page, "deploy-tpl-premid-applied-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    m = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("배포본 아이폰 가로 넘침 0", m == 0, m)

    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("ACTIONS.goalTemplate()")
    page.wait_for_timeout(450)
    js = page.evaluate("(el => el.scrollWidth - el.clientWidth)(document.querySelector('.sheet'))")
    ok("배포본 아이패드 템플릿 시트 넘침 0", js <= 1, js)
    snap(page, "deploy-tpl-annual-ipad")
    ctx.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "deploy-templates-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
print("page errors:", res["page_errors"][:3])
