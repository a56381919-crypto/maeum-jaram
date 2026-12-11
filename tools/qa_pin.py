"""자람교무실 잠금(PIN)·배너 축소·글씨체 점검 (로컬 파일 + 메모리 가짜 서버).

실제 앱 코드를 그대로 띄우고, Supabase RPC 만 메모리에서 흉내 낸다.
  - 부모 기기: 새 가족 만들기(온보딩)에서 PIN 네 자리를 받는지, PIN 상태가 저장·동기화되는지
  - 아이 기기: 가족 코드로 들어간 기기에서 PIN 없이는 교무실로 못 가는지, PIN 을 누르면 들어가는지
  - PIN 이 아직 없는 가족: 아이 기기는 안내와 함께 막히고, 부모 기기는 배너·모달로 안내받는지
  - 배너 높이(예전의 절반), '오늘도 자라는 아이들' 문구, 나눔스퀘어라운드 로딩, 콘솔 에러 0, 가로 넘침 0

사용: python3 tools/qa_pin.py
결과: screenshots/pin-report.json
"""
import json, os, re, http.server, socketserver, threading, datetime as dt, copy
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
MS = int(dt.datetime.now().timestamp() * 1000)
PORT = 8125
BASE = f"http://127.0.0.1:{PORT}/"

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def base_state(kids, pin=None, school="마음자람홈스쿨"):
    return {
        "v": 3, "school": school, "term": "", "days": [1, 2, 3, 4, 5],
        "kids": [{"id": k, "u": MS, "name": n, "grade": "", "photo": ""} for k, n in kids],
        "courses": [], "tasks": [], "events": [], "notes": [], "requests": [], "breaks": [],
        "pin": pin or {"on": False, "hash": ""}, "tombstones": {}, "stamp": MS,
    }


STORE = {
    # PIN 이 아직 없는 예전 가족
    "MJ-OLD-0001": {"name": "마음자람홈스쿨", "rev": 1, "data": base_state([("kid-hamin", "하민"), ("kid-jiwoo", "지우")])},
}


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
        if p == "/assets/app.js":
            js = open(os.path.join(HERE, "assets/app.js"), encoding="utf-8").read()
            # TLS 를 못 여는 환경이라 Supabase 주소만 같은 출처로 돌린다(요청은 아래 do_POST 가 받는다)
            js = js.replace("https://nwvnwhucpfjuplectnij.supabase.co", "")
            body = js.encode()
            self.send_response(200)
            self.send_header("content-type", "application/javascript; charset=utf-8")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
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
            code = body["p_code"]
            if code in STORE:
                return self._send({"ok": False, "error": "code_exists"})
            STORE[code] = {"name": body.get("p_name") or "", "rev": 1, "data": body.get("p_data") or {}}
            return self._send({"ok": True, "code": code, "rev": 1})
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


def ui_js(code="", role="parent", device="", student="", local=False):
    return {"code": code, "rev": 0, "role": role, "studentId": student, "localOnly": local, "device": device,
            "tab": 0, "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "",
            "place": "", "phase": "진행 중", "sync": "ok", "at": 0}


def ctx_with(br, code="", data=None, role="parent", device="", student="", local=False, w=375, h=812):
    ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ls = {"mj-v3-local": json.dumps(ui_js(code, role, device, student, local), ensure_ascii=False)}
    if data is not None:
        ls["mj-v3-data"] = json.dumps(data, ensure_ascii=False)
    ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    return ctx, page


def snap(page, name):
    page.evaluate("document.getElementById('toast').hidden = true")
    page.wait_for_timeout(80)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def pin_enter(page, digits):
    for d in str(digits):
        page.click('[data-pin="%s"]' % d)
    page.wait_for_timeout(650)


def sheet_text(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


with sync_playwright() as p:
    br = p.chromium.launch()

    # ---------- 1) 부모 기기: 온보딩에서 PIN 받기 ----------
    ctx, page = ctx_with(br)
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(400)
    ok("온보딩 화면", page.evaluate("!!document.querySelector('[data-a=createFamily]')"))
    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(400)
    ok("새 가족 폼에 PIN 입력칸", page.evaluate("!!document.querySelector('form[data-form=createFamily] input[name=pin]')"))
    snap(page, "onboarding-pin-iphone")
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "12")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(400)
    err = page.evaluate("document.querySelector('form[data-form=createFamily] .form-err')?.textContent || ''")
    ok("PIN 두 자리는 거부", "네 자리" in err, err)
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(1200)
    code = page.evaluate("UI.code")
    created = page.evaluate("({on:S.pin.on, hash:S.pin.hash, device:UI.device, role:UI.role})")
    ok("가족 코드가 만들어짐", bool(code) and code.startswith("MJ-"), code)
    ok("온보딩에서 정한 PIN 이 바로 설정됨", created["on"] and len(created["hash"]) >= 16, created)
    ok("만든 기기는 부모 기기", created["device"] == "parent" and created["role"] == "parent", created)
    server_pin = STORE.get(code, {}).get("data", {}).get("pin", {})
    ok("서버에 PIN 이 함께 저장됨", server_pin.get("on") and len(server_pin.get("hash") or "") >= 16, server_pin)
    ok("코드 안내 문구", "부모님 PIN" in sheet_text(page), sheet_text(page)[:80])
    snap(page, "onboarding-code-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(300)
    ok("PIN 을 정하면 안내 배너가 사라짐", page.evaluate("!document.querySelector('.pin-banner')"))
    title = page.evaluate("document.querySelector('.hero h1').textContent.trim()")
    ok("배너 문구 '오늘도 자라는 아이들'", title == "오늘도 자라는 아이들", title)

    # ---------- 2) 배너 크기·글씨체·가로 넘침 ----------
    for name, w, h, before in [("iphone", 375, 812, 267), ("ipad", 768, 1024, 220)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("UI.tab=0; render({keepScroll:false})")
        page.wait_for_timeout(500)
        m = page.evaluate("""() => {
            const hero = document.querySelector('.hero');
            const art = hero.querySelector('.hero-art').getBoundingClientRect();
            const h1 = hero.querySelector('h1');
            const r = hero.getBoundingClientRect();
            return {h: Math.round(r.height), artW: Math.round(art.width), artH: Math.round(art.height),
                    titleSize: getComputedStyle(h1).fontSize, titleFont: getComputedStyle(h1).fontFamily.split(',')[0],
                    kidTop: Math.round((document.querySelector('.kid-progress')||{getBoundingClientRect:()=>({top:0})}).getBoundingClientRect().top),
                    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                    fontLoaded: document.fonts.check('700 20px NanumSquareRound', '오늘도 자라는 아이들'),
                    fontStatus: [...document.fonts].map(f => f.family + '/' + f.weight + '/' + f.status).join(' ')}
        }""")
        res["measures"][name] = m
        ok(f"{name} 배너 높이 절반 이하 ({m['h']}px / 예전 {before}px)", m["h"] <= before * 0.55, m)
        ok(f"{name} 나눔스퀘어라운드 로딩", m["fontLoaded"] and "NanumSquareRound" in m["titleFont"], m["fontStatus"])
        ok(f"{name} 가로 넘침 0px", m["overflow"] == 0, m["overflow"])
        snap(page, "home-%s" % name)
    page.set_viewport_size({"width": 375, "height": 812})
    page.evaluate("ACTIONS.settings()")
    page.wait_for_timeout(400)
    st = sheet_text(page)
    ok("설정에 PIN 바꾸기만 있고 끄기는 없음", "PIN 바꾸기" in st and "PIN 끄기" not in st, st[:200])
    snap(page, "settings-pin-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- 3) 아이 기기: 가족 코드로 들어가기 → 교무실 차단/PIN ----------
    ctx2, kid = ctx_with(br)  # 깨끗한 기기
    kid.goto(BASE, wait_until="networkidle")
    kid.wait_for_timeout(400)
    kid.click('[data-a="joinFamily"]')
    kid.wait_for_timeout(300)
    kid.fill('form[data-form="joinFamily"] input[name=code]', code.replace("MJ-", ""))
    kid.click('form[data-form="joinFamily"] [type=submit]')
    kid.wait_for_timeout(1500)
    joined = kid.evaluate("({code:UI.code, device:UI.device, role:UI.role})")
    ok("가족 코드 기기는 아이 기기·자람교실로 시작", joined["device"] == "child" and joined["role"] == "student", joined)
    ok("아이 고르기 시트", "누구로" in sheet_text(kid), sheet_text(kid)[:80])
    kid.click("[data-a=beKid]")
    kid.wait_for_timeout(500)
    snap(kid, "kid-home-iphone")
    kid.evaluate("ACTIONS.switch()")
    kid.wait_for_timeout(400)
    snap(kid, "kid-switch-iphone")
    kid.click("[data-a=beParent]")
    kid.wait_for_timeout(500)
    body = sheet_text(kid)
    ok("아이 기기에서 교무실은 PIN 을 물음", "자람교무실 들어가기" in body, body[:120])
    snap(kid, "kid-pin-entry-iphone")
    pin_enter(kid, "1111")
    err = kid.evaluate("document.querySelector('#modal .form-err')?.textContent || ''")
    ok("틀린 PIN 은 거부", "맞지" in err and kid.evaluate("UI.role==='student'"), err)
    snap(kid, "kid-pin-wrong-iphone")
    pin_enter(kid, "2580")
    ok("맞는 PIN 이면 교무실로 들어감", kid.evaluate("UI.role==='parent' && !document.querySelector('#modal').open"))
    snap(kid, "kid-pin-ok-iphone")
    # 앱을 다시 열었을 때(저장된 역할이 부모여도) 아이 기기는 자람교실부터 — 초기화 스크립트 없는 새 기기로 확인
    ctx5 = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    again = ctx5.new_page()
    again.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    again.goto(BASE, wait_until="networkidle")
    again.evaluate("(a) => { localStorage.setItem('mj-v3-data', a.data); localStorage.setItem('mj-v3-local', a.ui); }", {
        "data": json.dumps(STORE[code]["data"], ensure_ascii=False),
        "ui": json.dumps(dict(ui_js(code, "parent", "child", "kid-hamin"), rev=STORE[code]["rev"]), ensure_ascii=False)})
    again.reload(wait_until="networkidle")
    again.wait_for_timeout(900)
    ok("아이 기기는 다시 열면 자람교실부터", again.evaluate("UI.role==='student'"), again.evaluate("UI.role"))
    again.evaluate("ACTIONS.switch()")
    again.wait_for_timeout(400)
    again.click("[data-a=beParent]")
    again.wait_for_timeout(500)
    ok("다시 연 뒤에도 교무실은 PIN 을 물음", "자람교무실 들어가기" in sheet_text(again), sheet_text(again)[:120])
    again.evaluate("ACTIONS.close()")
    # 가족이 PIN 을 아직 안 정한 경우 (예전 가족)
    ctx3, old = ctx_with(br, code="MJ-OLD-0001", data=copy.deepcopy(STORE["MJ-OLD-0001"]["data"]),
                          role="student", device="child", student="kid-hamin")
    old.goto(BASE, wait_until="networkidle")
    old.wait_for_timeout(600)
    old.evaluate("ACTIONS.switch()")
    old.wait_for_timeout(350)
    hint = sheet_text(old)
    ok("PIN 없는 가족: 아이 기기에 안내", "PIN을 정하기 전에는" in hint, hint[:160])
    old.click("[data-a=beParent]")
    old.wait_for_timeout(500)
    blocked = sheet_text(old)
    ok("PIN 없으면 교무실 진입 차단", "부모님 기기에서 먼저 교무실 비밀번호(PIN)를 설정해야 들어갈 수 있어요" in blocked
       and old.evaluate("UI.role==='student'"), blocked[:200])
    snap(old, "kid-pin-blocked-iphone")
    old.evaluate("ACTIONS.close()")
    old.wait_for_timeout(200)

    # ---------- 4) 부모 기기인데 PIN 이 없는 경우: 배너 + 첫 진입 모달 ----------
    ctx4, par = ctx_with(br, code="MJ-OLD-0001", data=copy.deepcopy(STORE["MJ-OLD-0001"]["data"]),
                         role="parent", device="parent")
    par.goto(BASE, wait_until="networkidle")
    par.wait_for_timeout(700)
    ok("부모 기기 홈에 PIN 안내 배너", par.evaluate("!!document.querySelector('.pin-banner')"))
    snap(par, "parent-pin-banner-iphone")
    par.evaluate("ACTIONS.beKid('kid-hamin')")
    par.wait_for_timeout(400)
    par.evaluate("ACTIONS.beParent()")
    par.wait_for_timeout(500)
    body = sheet_text(par)
    ok("교무실 첫 진입에 PIN 정하기 안내", "PIN 네 자리" in body or "PIN 정하기" in body, body[:120])
    snap(par, "parent-pin-setup-iphone")
    ok("나중에 정할 수 있음", par.evaluate("!!Array.from(document.querySelectorAll('#modal button')).find(b=>b.textContent.includes('나중에'))"))
    par.evaluate("Array.from(document.querySelectorAll('#modal button')).find(b=>b.textContent.includes('나중에')).click()")
    par.wait_for_timeout(500)
    st4 = par.evaluate("({on:S.pin.on, role:UI.role, open:!!document.querySelector('#modal').open})")
    ok("나중에를 고르면 교무실로 들어감", st4["role"] == "parent" and not st4["open"] and not st4["on"], st4)
    par.evaluate("ACTIONS.beKid('kid-hamin')")
    par.wait_for_timeout(400)
    par.evaluate("ACTIONS.beParent()")
    par.wait_for_timeout(500)
    ok("한 번 고른 뒤에는 다시 묻지 않음", par.evaluate("UI.role==='parent' && !document.querySelector('#modal').open"))
    par.evaluate("ACTIONS.settings()")
    par.wait_for_timeout(400)
    ok("설정에서 부모님 PIN 정하기", "부모님 PIN 정하기" in sheet_text(par), sheet_text(par)[:160])
    par.click('#modal [data-a=pinSet]')
    par.wait_for_timeout(400)
    pin_enter(par, "4321")
    st5 = par.evaluate("({on:S.pin.on, hash:(S.pin.hash||'').length, banner:!!document.querySelector('.pin-banner'), role:UI.role})")
    ok("설정에서 정한 PIN 이 저장됨", st5["on"] and st5["hash"] >= 16 and not st5["banner"], st5)
    par.evaluate("ACTIONS.beKid('kid-hamin')")
    par.wait_for_timeout(400)
    par.evaluate("ACTIONS.beParent()")
    par.wait_for_timeout(500)
    ok("PIN 을 정한 뒤에는 교무실이 PIN 을 물음", "자람교무실 들어가기" in sheet_text(par), sheet_text(par)[:120])
    par.evaluate("ACTIONS.close()")
    par.evaluate("UI.role='parent'; UI.studentId=''; render({keepScroll:false})")
    par.wait_for_timeout(300)
    par.set_viewport_size({"width": 768, "height": 1024})
    par.evaluate("UI.tab=0; render({keepScroll:false})")
    par.wait_for_timeout(400)
    snap(par, "home-ipad-settings-pin")

    br.close()

res["console_errors"] = [c for c in res["console"] if "favicon" not in c]
print(json.dumps({"passed": sum(1 for s in res["step"] if s["ok"]), "total": len(res["step"]),
                  "fails": [s for s in res["step"] if not s["ok"]],
                  "console_errors": res["console_errors"], "page_errors": res["page_errors"],
                  "measures": res["measures"], "store_codes": list(STORE)}, ensure_ascii=False, indent=1))
os.makedirs(os.path.join(HERE, "screenshots"), exist_ok=True)
json.dump(res, open(os.path.join(HERE, "screenshots", "pin-report.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
