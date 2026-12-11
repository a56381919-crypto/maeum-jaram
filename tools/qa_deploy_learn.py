"""배포본 점검 — https://maeum-jaram.vercel.app 에 이번 단계 코드가 올라갔는지 실제로 눌러 본다.
서버에 아무것도 쓰지 않도록 '이 기기에만 쓰기'로 시작한다.
사용: python3 tools/qa_deploy_learn.py
결과: screenshots/deploy-learn-report.json
"""
import functools, http.server, json, os, socketserver, subprocess, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REMOTE = "https://maeum-jaram.vercel.app/"
# 이 환경의 Chromium 은 배포 URL 에 직접 붙으면 렌더러가 닫힌다 → 배포본에서 그대로 내려받아 로컬에서 띄운다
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

    ok("배포본 파일이 저장소와 같음(내려받아 확인)", COPY["local_app_matches_deploy"], COPY["base"])
    ok("배포본이 이번 단계 코드를 불러옴", page.evaluate("typeof planTasks === 'function' && typeof completeTask === 'function'"))
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(400)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(800)
    ok("부모 홈에 새 자람책장 카드", page.evaluate("!!document.querySelector('.shelf-home')"))
    ok("카드에 부제와 두 캐릭터", page.evaluate(
        """() => { const el = document.querySelector('.shelf-home'); return !!el && el.innerText.includes('책과 함께 자라는 나의 세상')
            && !!el.querySelector('img[src*="reading-pair"]') && el.querySelectorAll('.shelf-stat').length === 3; }"""))
    snap(page, "deploy-learn-home-iphone")

    page.evaluate("ACTIONS.courseForm('')")
    page.wait_for_timeout(400)
    f = page.evaluate("""() => { const f = document.querySelector('form[data-form=course]');
        return { opts: [...f.querySelectorAll('select[name=assign] option')].map(o => o.value),
                 adv: !!document.querySelector('#courseAdv') && !document.querySelector('#courseAdv').open,
                 order: !!document.querySelector('#courseAdv input[name=order]') }; }""")
    ok("배포본 교재 폼에 6가지 배정 방식", f["opts"] == ["goal", "daily", "weekly", "unit", "repeat", "free"], f)
    ok("배포본 교재 폼에 접힌 고급 설정", f["adv"] and f["order"], f)
    page.select_option('form[data-form=course] select[name=assign]', "weekly")
    page.fill('form[data-form=course] input[name=subject]', "영어")
    page.fill('form[data-form=course] input[name=title]', "영어 강의")
    page.fill('form[data-form=course] input[name=total]', "10")
    page.fill('form[data-form=course] input[name=weekly]', "5")
    for v in range(7):                       # 오늘이 무슨 요일이어도 오늘 학습이 보이도록 모든 요일
        sel = 'form[data-form=course] input[name="days"][value="%d"]' % v
        if not page.is_checked(sel):
            page.check(sel)
    page.wait_for_timeout(250)
    ok("배포본 주간 목표 미리보기", "일 배정" in page.evaluate("document.querySelector('#courseCalc').textContent"),
       page.evaluate("document.querySelector('#courseCalc').textContent"))
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(700)
    c = page.evaluate("""() => { const c = S.courses[0]; const ts = S.tasks.filter(t => t.course === c.id);
        return { assign: c.assign, n: ts.length, sum: ts.reduce((x, t) => x + t.qty, 0) }; }""")
    ok("배포본에서 주간 목표 교재 배정", c["assign"] == "weekly" and c["sum"] == 10, c)
    snap(page, "deploy-learn-courses-iphone")

    page.evaluate("UI.role='student'; UI.studentId=S.kids[0].id; UI.device='child'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(500)
    st = page.evaluate("""() => ({ ticks: document.querySelectorAll('.study-row .tick').length,
        rows: document.querySelectorAll('.study-row').length,
        count: (document.querySelector('.study-count')||{}).textContent || '',
        personal: !!document.querySelector('[data-a=personalForm]') })""")
    ok("배포본 오늘의 학습에 체크·진행률", st["rows"] > 0 and st["ticks"] == st["rows"] and "/" in st["count"], st)
    ok("배포본 개인 학습 추가 버튼", st["personal"], st)
    page.evaluate("document.querySelector('.study-card').scrollIntoView({block:'center'})")
    page.wait_for_timeout(200)
    snap(page, "deploy-learn-today-iphone")
    page.click('.study-row .tick')
    page.wait_for_timeout(450)
    done = page.evaluate("""() => { const t = S.tasks.filter(t => t.date === TODAY()).find(t => t.status === 'done');
        return t ? { status: t.status, actual: t.actual, badge: (document.querySelector('.study-row.done .chip')||{}).textContent } : null; }""")
    ok("배포본 원터치 완료", bool(done) and done["status"] == "done" and done["badge"] == "완료", done)
    page.click('.study-row .tick.on')
    page.wait_for_timeout(450)
    ok("배포본 완료 취소", page.evaluate("!S.tasks.filter(t => t.date === TODAY()).some(t => t.status === 'done' && t.finished === TODAY() && !t.actual)"))
    page.click('.study-row .dots')
    page.wait_for_timeout(400)
    sheet = page.evaluate("document.querySelector('#modal').innerText")
    ok("배포본 상세 기록 시트", all(k in sheet for k in ["일부 완료", "학습 시간", "인증 사진", "도움 요청"]), sheet[:160])
    snap(page, "deploy-learn-detail-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(250)

    page.evaluate("UI.role='parent'; UI.studentId=''; UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("배포본 교육과정 검색칸", page.evaluate("!!document.querySelector('input[data-u=courseQuery]')"))
    page.fill('input[data-u="courseQuery"]', "영어")
    page.wait_for_timeout(600)
    ok("배포본 교재 검색 동작", page.evaluate("document.querySelectorAll('#main article.row').length") == 1,
       page.evaluate("document.querySelectorAll('#main article.row').length"))
    snap(page, "deploy-learn-search-iphone")

    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.courseQuery=''; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(450)
    m = page.evaluate("({overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth})")
    ok("배포본 아이패드 가로 넘침 0", m["overflow"] == 0, m)
    snap(page, "deploy-learn-home-ipad")
    ctx.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "deploy-learn-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
print("page errors:", res["page_errors"][:3])
