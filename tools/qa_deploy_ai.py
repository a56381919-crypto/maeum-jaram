"""배포본 점검 — https://maeum-jaram.vercel.app 에 5순위(AI 자람교무실)가 올라갔는지 확인한다.

  ① 배포 URL 에서 파일을 그대로 내려받아 app.js·ai.js SHA-256 이 저장소와 같은지 확인
  ② **실제 배포된 /api/ai 함수**를 직접 호출 — 키가 없으므로 no_api_key 안내가 와야 한다(가짜 응답 없음)
  ③ 내려받은 배포본 파일을 로컬에서 띄우고(같은 출처의 /api/ai 만 로컬 가짜 응답) '이 기기에만 쓰기'로
     AI 카드 → 교육과정 설계 → 미리보기 → 적용 → 되돌리기, 주간 리포트 저장, 아이 화면 차단을 눌러 본다.
     Supabase 로는 아무것도 쓰지 않는다.

사용: python3 tools/qa_deploy_ai.py
결과: screenshots/deploy-ai-report.json
"""
import functools, http.server, json, os, socketserver, subprocess, threading, urllib.request, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
subprocess.run(["python3", os.path.join(HERE, "tools", "deploy_copy.py")], check=True)
ROOT = os.path.join(HERE, ".tmp", "deploy")
COPY = json.load(open(os.path.join(ROOT, "manifest-copy.json"), encoding="utf-8"))
res = {"step": [], "console": [], "page_errors": [], "shots": [], "real_api": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:500]})
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra)[:300] if not cond else ""))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


# ---------- ② 실제 배포 함수 ----------
try:
    req = urllib.request.Request(
        "https://maeum-jaram.vercel.app/api/ai",
        data=json.dumps({"task": "report", "input": {"period": {"from": add(TODAY, -6), "to": TODAY}}}).encode(),
        headers={"content-type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=40) as r:
        body = json.loads(r.read().decode())
        res["real_api"] = {"status": r.status, "body": body}
except Exception as e:  # noqa
    res["real_api"] = {"error": str(e)}

real = res["real_api"].get("body") or {}
ok("배포된 /api/ai 가 살아 있음", res["real_api"].get("status") == 200, res["real_api"])
ok("키가 없으면 배포 함수도 no_api_key 로 답함(가짜 답 없음)", real.get("ok") is False and real.get("code") == "no_api_key", real)
ok("키 없음 안내에 설정 방법이 담김", "API 키" in (real.get("message") or "") and "GEMINI_API_KEY" in (real.get("message") or ""), real.get("message"))

# ---------- ③ 배포본 클라이언트 + 로컬 가짜 /api/ai ----------
def fake_ai(task, inp):
    if task == "plan":
        days = inp.get("days") or [1, 2, 3, 4, 5]
        end = inp.get("end") or add(TODAY, 28)
        return {"summary": "국어와 수학을 고르게 나눠 보았어요.", "weeks": [{"week": "1주차", "focus": "적응", "dailyMinutes": 60}],
                "items": [{"ref": "", "subject": "수학", "title": "배포 점검 수학", "unit": "쪽", "total": 20, "dailyQty": 4,
                           "days": days, "minutes": 25, "start": TODAY, "end": end, "reason": "하루 4쪽씩"}]}
    if task == "report":
        return {"title": "주간 교육 리포트", "summary": "이번 주에는 계획한 1개 중 1개를 마쳤어요.",
                "praise": ["스스로 체크했어요"], "highlights": ["책을 읽었어요"],
                "nextWeek": [{"title": "받아올림 복습", "detail": "주 2회"}], "closing": "잘하고 있어요."}
    if task == "toc":
        return {"bookTitle": "배포 점검 교재", "subject": inp.get("subject") or "수학", "publisher": "", "totalPages": 40,
                "units": [{"unit": "1단원", "title": "첫 단원", "startPage": 1, "endPage": 20, "pages": 20, "note": ""},
                          {"unit": "2단원", "title": "둘째 단원", "startPage": 21, "endPage": 40, "pages": 20, "note": ""}],
                "summary": "두 단원 40쪽이에요."}
    if task == "worksheet":
        n = int(inp.get("count") or 2)
        return {"title": "배포 점검 학습지", "intro": "", "questions": [
            {"no": i, "kind": "계산", "question": (inp.get("scope") or "") + " " + str(i) + "번", "answer": str(i), "explanation": "풀이"}
            for i in range(1, n + 1)]}
    if task == "discussion":
        return {"summary": "이야기", "questions": [{"no": 1, "question": "주인공은 왜 그랬을까?", "why": "", "followUp": "", "activity": ""}]}
    return {"summary": "받아올림이 약해요.", "strengths": [], "weaknesses": [{"topic": "받아올림", "evidence": "오답", "advice": "다시 풀기"}],
            "reviewPlan": {"note": "내일부터", "items": [{"date": add(TODAY, 1), "title": "받아올림", "focus": "다시", "minutes": 20, "wrongNumbers": ""}]}}


AI_CALLS = []


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/books":
            return self._send({"ok": True, "items": []})
        super().do_GET()

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        raw = self.rfile.read(n) or b"{}"
        if self.path.split("?")[0] == "/api/ai":
            body = json.loads(raw)
            AI_CALLS.append(body)
            return self._send({"ok": True, "task": body.get("task"), "model": "gemini-3.5-flash-lite",
                               "data": fake_ai(body.get("task"), body.get("input") or {}),
                               "usage": {"promptTokens": 100, "outputTokens": 50}})
        return self._send({"ok": False}, 404)


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


_srv = Srv(("127.0.0.1", 0), H)
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]


def snap(page, name):
    try:
        page.evaluate("document.getElementById('toast').hidden = true")
    except Exception:
        pass
    page.wait_for_timeout(150)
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
    page.wait_for_timeout(700)

    ok("배포본 app.js 가 저장소와 같음(SHA-256)", COPY["local_app_matches_deploy"], COPY["base"])
    import hashlib
    dep_ai = COPY["sha256"].get("assets/ai.js", "")
    loc_ai = hashlib.sha256(open(os.path.join(HERE, "assets", "ai.js"), "rb").read()).hexdigest()
    ok("배포본 ai.js 가 저장소와 같음(SHA-256)", dep_ai == loc_ai and bool(dep_ai), [dep_ai[:12], loc_ai[:12]])
    ok("배포본이 이번 단계 코드를 불러옴", page.evaluate("typeof aiSection === 'function' && typeof ACTIONS.aiForm === 'function' && typeof aiCall === 'function'"))

    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(350)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(700)
    kid = page.evaluate("S.kids[0].id")
    home = page.evaluate("document.getElementById('main').innerText")
    ok("배포본 부모 홈에 AI 자람교무실 카드", "AI 자람교무실" in home and "선생님의 계획을 AI가 거들어요" in home, home[:120])
    ok("배포본 홈에 6가지 AI 버튼", page.evaluate("document.querySelectorAll('[data-a=aiForm]').length") == 6)
    ok("배포본 아이폰 홈 넘침 0", page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)
    snap(page, "deploy-ai-home-iphone")

    # 키가 없는 상태의 안내 흐름(로컬 가짜 서버는 키와 무관하게 답하므로 앱 화면만 확인)
    page.evaluate("ACTIONS.aiSettings()")
    page.wait_for_timeout(300)
    ok("배포본 설정에 AI 키·사용량 안내", "이 기기 전용 Gemini API 키" in page.evaluate("document.querySelector('#modal').innerText"))
    snap(page, "deploy-ai-settings-iphone")
    page.evaluate("ACTIONS.close()")

    # 교육과정 설계 → 미리보기 → 적용 → 되돌리기
    page.evaluate("ACTIONS.aiForm('plan')")
    page.wait_for_timeout(350)
    page.fill('form[data-form=aiAsk] input[name=goal]', "배포 점검 계획")
    page.fill('form[data-form=aiAsk] input[name=start]', TODAY)
    page.fill('form[data-form=aiAsk] input[name=end]', add(TODAY, 14))
    ok("배포본 AI 폼에 무료 티어 안내·동의", "Google 서비스 개선" in page.evaluate("document.querySelector('#modal').innerText"))
    page.check('form[data-form=aiAsk] input[name=consent]')
    page.wait_for_timeout(150)
    before = page.evaluate("S.courses.length")
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(800)
    ok("배포본 미리보기(부모 확인 필요)", "부모 확인 필요" in page.evaluate("document.querySelector('#modal').innerText"))
    snap(page, "deploy-ai-preview-iphone")
    snapjson = page.evaluate("JSON.stringify({ c: S.courses, t: S.tasks })")
    page.evaluate("ACTIONS.aiApply()")
    page.wait_for_timeout(700)
    ok("배포본 적용: 새 교재가 교육과정에 생김", page.evaluate("S.courses.some(c => c.title === '배포 점검 수학')"), page.evaluate("S.courses.length"))
    ok("배포본 적용 시트에 되돌리기", "되돌리기" in page.evaluate("document.querySelector('#modal').innerText"))
    snap(page, "deploy-ai-applied-iphone")
    page.evaluate("ACTIONS.aiUndo()")
    page.wait_for_timeout(600)
    ok("배포본 되돌리기: 적용 전과 동일", page.evaluate("JSON.stringify({ c: S.courses, t: S.tasks })") == snapjson)
    ok("배포본 되돌리기 뒤 교재 수 그대로", page.evaluate("S.courses.length") == before, page.evaluate("S.courses.length"))

    # 주간 리포트 저장 → 성장기록 조회
    page.evaluate("ACTIONS.aiForm('report')")
    page.wait_for_timeout(300)
    page.click('form[data-form=aiAsk] [type=submit]')
    page.wait_for_timeout(800)
    ok("배포본 리포트 미리보기", "다음 주 제안" in page.evaluate("document.querySelector('#modal').innerText"))
    page.evaluate("ACTIONS.aiApply()")
    page.wait_for_timeout(600)
    ok("배포본 리포트 저장", page.evaluate("S.aiDocs.filter(d => d.kind === 'report').length") == 1)
    page.evaluate("UI.tab=3; render({keepScroll:false})")
    page.wait_for_timeout(500)
    ok("배포본 성장기록에 AI 기록", "AI 기록 1" in page.evaluate("document.getElementById('main').innerText"))
    snap(page, "deploy-ai-growth-iphone")
    page.evaluate("ACTIONS.aiUndo()")
    page.wait_for_timeout(400)

    # 아이 화면 차단
    page.evaluate("ACTIONS.close(); UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false})" % kid)
    page.wait_for_timeout(450)
    child = page.evaluate("document.getElementById('main').innerText")
    ok("배포본 아이 화면에 AI 카드 없음", "AI 자람교무실" not in child and page.evaluate("document.querySelectorAll('[data-a=aiForm]').length") == 0, child[:100])
    page.evaluate("ACTIONS.aiForm('report')")
    page.wait_for_timeout(250)
    ok("배포본 아이는 ACTIONS.aiForm 차단", not page.evaluate("document.querySelector('#modal').open"))
    snap(page, "deploy-ai-child-iphone")

    # 아이패드
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(500)
    ok("배포본 아이패드 홈 넘침 0", page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)
    snap(page, "deploy-ai-home-ipad")
    page.evaluate("ACTIONS.aiForm('plan')")
    page.wait_for_timeout(400)
    m = page.evaluate("document.querySelector('.sheet').scrollWidth - document.querySelector('.sheet').clientWidth")
    ok("배포본 아이패드 AI 폼 넘침 0", m <= 1, m)
    page.evaluate("ACTIONS.close()")

    ok("점검용 AI 요청은 로컬 가짜 서버로만 감(서버 쓰기 없음)", len(AI_CALLS) >= 2, len(AI_CALLS))
    ctx.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
ok("배포본 콘솔 오류 0건", not res["console_errors"], res["console_errors"][:2])
ok("배포본 페이지 오류 0건", not res["page_errors"], res["page_errors"][:2])
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "deploy-ai-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("real /api/ai:", res["real_api"])
print("console errors:", res["console_errors"][:5])
