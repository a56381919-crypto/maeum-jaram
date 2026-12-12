"""배포본 점검 — https://maeum-jaram.vercel.app 에 4순위(학습 평가 및 복습) 코드가 올라갔는지 눌러 본다.
서버에 아무것도 쓰지 않도록 '이 기기에만 쓰기'로 시작한다(배포본 app.js SHA-256도 저장소와 비교).

사용: python3 tools/qa_deploy_exam.py
결과: screenshots/deploy-exams-report.json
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
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra)[:300] if not cond else ""))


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
    ok("배포본이 이번 단계 코드를 불러옴",
       page.evaluate("typeof gradePct === 'function' && typeof examScoreText === 'function' && typeof assignReview === 'function' && typeof completeReview === 'function'"))
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(400)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(800)
    kid = page.evaluate("S.kids[0].id")

    # 목표 + 교재
    page.evaluate("ACTIONS.goalForm('')")
    page.wait_for_timeout(400)
    page.fill('form[data-form=goal] input[name=title]', "중졸 검정고시 대비")
    page.fill('form[data-form=goal] input[name=start]', TODAY)
    page.fill('form[data-form=goal] input[name=end]', add(TODAY, 60))
    page.click('form[data-form=goal] [type=submit]')
    page.wait_for_timeout(800)
    gid = page.evaluate("S.goals[0].id")
    page.evaluate("ACTIONS.close(); ACTIONS.courseForm('')")
    page.wait_for_timeout(400)
    page.select_option('form[data-form=course] select[name=assign]', "goal")
    page.fill('form[data-form=course] input[name=subject]', "수학")
    page.fill('form[data-form=course] input[name=title]', "검정고시 수학")
    page.fill('form[data-form=course] input[name=start]', TODAY)
    page.fill('form[data-form=course] input[name=end]', add(TODAY, 30))
    page.fill('form[data-form=course] input[name=total]', "20")
    page.select_option('form[data-form=course] select[name=goalId]', gid)
    for v in range(7):
        sel = 'form[data-form="course"] input[name="days"][value="%d"]' % v
        if not page.is_checked(sel):
            page.check(sel)
    page.wait_for_timeout(200)
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(800)
    task = page.evaluate("(() => { const t = S.tasks.find(t => t.date === '%s' && t.course); return t ? t.id : ''; })()" % TODAY)
    ok("배포본에서 교재·오늘 학습 준비", bool(task), task)

    # 아이: 완료 → 채점 요청
    page.evaluate("UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % kid)
    page.wait_for_timeout(500)
    page.click('.study-row .tick')
    page.wait_for_timeout(500)
    ok("배포본 아이가 체크로 완료", page.evaluate("S.tasks.find(t => t.id === '%s').status" % task) == "done")
    ok("배포본 완료 줄에 채점 요청하기", page.evaluate("!!document.querySelector('.study-row [data-a=gradeAsk]')"))
    page.click('.study-row [data-a=gradeAsk]')
    page.wait_for_timeout(400)
    page.fill('form[data-form=gradeAsk] input[name=totalQ]', "10")
    page.fill('form[data-form=gradeAsk] textarea[name=note]', "채점 부탁해요")
    page.click('form[data-form=gradeAsk] [type=submit]')
    page.wait_for_timeout(700)
    ok("배포본 채점 요청 저장", page.evaluate("S.tasks.find(t => t.id === '%s').gradeStatus" % task) == "requested")
    trimmed = page.evaluate("document.getElementById('main').innerText")
    ok("배포본 아이 화면 채점 요청됨 배지", "채점 요청됨" in trimmed, trimmed[:140])
    snap(page, "deploy-exam-child-request-iphone")

    # 부모: 대기 목록 → 채점
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(500)
    ph = page.evaluate("document.getElementById('main').innerText")
    ok("배포본 부모 홈 채점 대기", "채점을 기다리는 학습 1" in ph and "채점 대기" in ph, ph[:200])
    snap(page, "deploy-exam-parent-waiting-iphone")
    page.evaluate("ACTIONS.gradeForm('%s')" % task)
    page.wait_for_timeout(450)
    ok("배포본 채점 시트(정답·전체·오답·피드백·복습)",
       page.evaluate("!!document.querySelector('form[data-form=grade] input[name=correct]') && !!document.querySelector('form[data-form=grade] select[name=reviewMode]')"))
    page.fill('form[data-form=grade] input[name=correct]', "8")
    page.fill('form[data-form=grade] input[name=totalQ]', "10")
    page.wait_for_timeout(200)
    ok("배포본 정답률 미리보기(80%)", "정답률 80%" in page.evaluate("document.querySelector('#gradePct').textContent"),
       page.evaluate("document.querySelector('#gradePct').textContent"))
    page.fill('form[data-form=grade] input[name=wrongNums]', "4,9")
    page.fill('form[data-form=grade] textarea[name=feedback]', "4번은 다시 풀어 보자")
    page.wait_for_timeout(150)
    snap(page, "deploy-exam-grade-form-iphone")
    page.click('form[data-form=grade] [type=submit]')
    page.wait_for_timeout(900)
    g = page.evaluate("""(id) => { const t = S.tasks.find(t => t.id === id); const rv = reviewState('grade', id);
        return { grade: t.gradeStatus, pct: gradePct(t), wrong: t.wrongNums, feedback: t.feedback, n: rv.n, dates: rv.list.map(x => x.date) }; }""", task)
    ok("배포본 채점 완료(80%·오답 4, 9)", g["grade"] == "done" and g["pct"] == 80 and g["wrong"] == "4, 9", g)
    ok("배포본 복습 3일 자동 배정", g["n"] == 3 and g["dates"] == [add(TODAY, 1), add(TODAY, 3), add(TODAY, 7)], g)
    page.evaluate("ACTIONS.gradeResult('%s')" % task)
    page.wait_for_timeout(400)
    ok("배포본 채점 결과 시트", "8 / 10 · 80%" in page.evaluate("document.querySelector('#modal').innerText"))
    snap(page, "deploy-exam-grade-result-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    # 아이: 시간표 복습 → 복습 완료
    page.evaluate("UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=2; UI.view='day'; UI.day='%s'; render({keepScroll:false})" % (kid, add(TODAY, 1)))
    page.wait_for_timeout(500)
    tt = page.evaluate("document.getElementById('main').innerText")
    ok("배포본 아이 시간표에 복습 학습", "복습 · 검정고시 수학" in tt and "오답 4, 9" in tt, tt[:240])
    snap(page, "deploy-exam-child-review-iphone")
    rid = page.evaluate("S.tasks.find(t => t.reviewOf === 'grade:%s').id" % task)
    page.evaluate("ACTIONS.record('%s')" % rid)
    page.wait_for_timeout(400)
    page.select_option('form[data-form=review] select[name=done]', "1")
    page.fill('form[data-form=review] textarea[name=memo]', "4번 다시 풀었어요")
    page.click('form[data-form=review] [type=submit]')
    page.wait_for_timeout(700)
    rdone = page.evaluate("(id) => { const t = S.tasks.find(t => t.id === id); return { done: t.reviewDone, at: t.reviewAt, memo: t.reviewMemo }; }", rid)
    ok("배포본 복습 완료·시각·메모", rdone["done"] == 1 and len(rdone["at"]) >= 16 and "다시 풀었어요" in rdone["memo"], rdone)

    # 시험 결과
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(500)
    ok("배포본 성장기록에 채점 기록·시험 결과", "채점 기록 1" in page.evaluate("document.getElementById('main').innerText") and "시험 결과 0" in page.evaluate("document.getElementById('main').innerText"))
    page.evaluate("ACTIONS.examForm('')")
    page.wait_for_timeout(450)
    ok("배포본 시험 결과 폼", page.evaluate("!!document.querySelector('form[data-form=exam] select[name=kind]') && !!document.querySelector('form[data-form=exam] input[name=wrongNums]')"))
    page.select_option('form[data-form=exam] select[name=child]', kid)
    page.wait_for_timeout(150)
    page.select_option('form[data-form=exam] select[name=goalId]', gid)
    page.select_option('form[data-form=exam] select[name=kind]', "검정고시")
    page.fill('form[data-form=exam] input[name=title]', "중졸 검정고시 모의평가")
    page.fill('form[data-form=exam] input[name=date]', TODAY)
    page.fill('form[data-form=exam] input[name=subject]', "수학")
    page.fill('form[data-form=exam] input[name=correct]', "15")
    page.fill('form[data-form=exam] input[name=totalQ]', "20")
    page.fill('form[data-form=exam] input[name=wrongNums]', "1,6,11,17,20")
    page.fill('form[data-form=exam] textarea[name=feedback]', "서술형 계산 과정을 적어 보자")
    page.select_option('form[data-form=exam] select[name=reviewMode]', "tomorrow")
    page.wait_for_timeout(150)
    snap(page, "deploy-exam-form-iphone")
    page.click('form[data-form=exam] [type=submit]')
    page.wait_for_timeout(900)
    e = page.evaluate("""() => { const e = S.exams[0]; if (!e) return null; const rv = reviewState('exam', e.id);
        return { title: e.title, pct: examPct(e), goalId: e.goalId, n: rv.n, sheet: document.querySelector('#modal').innerText }; }""")
    ok("배포본 시험 결과 저장(75%·목표 연결)", e and e["pct"] == 75 and e["goalId"] == gid and e["n"] == 1, e and {k: e[k] for k in ("pct", "goalId", "n")})
    ok("배포본 시험 상세 시트", e and "15 / 20" in e["sheet"] and "1, 6, 11, 17, 20" in e["sheet"], e and e["sheet"][:160])
    snap(page, "deploy-exam-detail-iphone")
    page.evaluate("ACTIONS.close(); UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(450)
    ok("배포본 성장기록 '시험 결과 1'", "시험 결과 1" in page.evaluate("document.getElementById('main').innerText"))
    page.evaluate("ACTIONS.goalDetail('%s')" % gid)
    page.wait_for_timeout(450)
    ok("배포본 목표 상세에 시험 결과 연결", "시험 결과 1" in page.evaluate("document.querySelector('#modal').innerText"))
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    # 아이 차단
    page.evaluate("UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % kid)
    page.wait_for_timeout(500)
    ok("배포본 아이 홈에 나의 채점 결과", "나의 채점 결과" in page.evaluate("document.getElementById('main').innerText"))
    page.evaluate("ACTIONS.close(); ACTIONS.gradeForm('%s')" % task)
    page.wait_for_timeout(300)
    ok("배포본 아이는 채점할 수 없음", (not page.evaluate("document.querySelector('#modal').open")) and "부모님" in page.evaluate("document.getElementById('toast').textContent"))
    page.evaluate("ACTIONS.examForm('')")
    page.wait_for_timeout(300)
    ok("배포본 아이는 시험 결과를 만들 수 없음", not page.evaluate("document.querySelector('#modal').open"))
    snap(page, "deploy-exam-child-home-iphone")

    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(500)
    m = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    ok("배포본 아이패드 성장기록 넘침 0", m == 0, m)
    snap(page, "deploy-exam-growth-ipad")
    page.evaluate("ACTIONS.examForm('')")
    page.wait_for_timeout(450)
    m2 = page.evaluate("document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
    ok("배포본 아이패드 시험 폼 시트 넘침 0", m2 <= 1, m2)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)
    ctx.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
ok("배포본 콘솔 오류 0건", not res["console_errors"], res["console_errors"][:2])
ok("배포본 페이지 오류 0건", not res["page_errors"], res["page_errors"][:2])
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "deploy-exams-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
print("page errors:", res["page_errors"][:3])
