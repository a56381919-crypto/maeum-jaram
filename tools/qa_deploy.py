"""배포본(https://maeum-jaram.vercel.app) 그대로를 내려받아 자람교무실 잠금·배너·글씨체를 확인한다.

- 이 환경의 Chromium 이 TLS(NSS)를 열지 못해, 내려받은 app.js 의 Supabase 주소만 같은 출처로 돌리고
  그 요청은 서버가 실제 Supabase 로 전달한다(앱 코드는 배포본 그대로, 데이터도 실제 서버).
- 점검용 임시 가족을 하나 만들어 확인한 뒤, 마지막에 그 가족의 데이터를 비운다.

사용: python3 tools/qa_deploy.py
결과: screenshots/deploy-report.json
"""
import json, os, urllib.request, urllib.error, http.server, socketserver, threading, datetime as dt, copy
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIRROR = os.path.join(HERE, ".mirror")
SUPA = "https://nwvnwhucpfjuplectnij.supabase.co"
APEX = "https://maeum-jaram.vercel.app"
K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"
PORT = 8127
TODAY = dt.date.today().isoformat()

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}, "family": ""}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def rpc(fn, body):
    req = urllib.request.Request(SUPA + "/rest/v1/rpc/" + fn, data=json.dumps(body).encode(),
                                headers={"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=40))


FILES = ["index.html", "manifest.json", "assets/styles.css", "assets/app.js", "assets/views.js", "assets/forms.js",
         "assets/hero-parent-alpha.webp", "assets/hero-student-alpha.webp", "assets/pose-rest.webp",
         "assets/pose-write-jarami.webp", "assets/reading-pair.webp", "assets/icon-192.png", "assets/icon-32.png",
         "assets/apple-touch-icon.png", "assets/fonts/NanumSquareRoundR.woff2",
         "assets/fonts/NanumSquareRoundB.woff2", "assets/fonts/NanumSquareRoundEB.woff2"]
os.makedirs(MIRROR, exist_ok=True)
for f in FILES:
    dst = os.path.join(MIRROR, f)
    os.makedirs(os.path.dirname(dst) or MIRROR, exist_ok=True)
    try:
        with urllib.request.urlopen(APEX + "/" + f, timeout=60) as r, open(dst, "wb") as out:
            out.write(r.read())
    except urllib.error.HTTPError as e:
        print("missing", f, e.code)
js_path = os.path.join(MIRROR, "assets/app.js")
deploy_js = open(js_path, encoding="utf-8").read()
print("deployed app.js has new lock:", "parentUnlocked" in deploy_js, "| bytes", len(deploy_js))
open(js_path, "w", encoding="utf-8").write(deploy_js.replace(SUPA, ""))


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=MIRROR, **kw)

    def log_message(self, *a):
        pass

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-headers", "*")
        self.end_headers()

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n)
        hdr = {k: v for k, v in self.headers.items() if k.lower() in ("apikey", "authorization", "content-type")}
        try:
            req = urllib.request.Request(SUPA + self.path, data=body, headers=hdr, method="POST")
            with urllib.request.urlopen(req, timeout=40) as r:
                data, code = r.read(), r.status
        except urllib.error.HTTPError as e:
            data, code = e.read(), e.code
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("access-control-allow-origin", "*")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


threading.Thread(target=Srv(("127.0.0.1", PORT), H).serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{PORT}/"


def snap(page, name):
    page.evaluate("document.getElementById('toast').hidden = true")
    page.wait_for_timeout(80)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def pin_enter(page, digits):
    for d in str(digits):
        page.click('[data-pin="%s"]' % d)
    page.wait_for_timeout(700)


def sheet_text(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def new_page(br, w=375, h=812):
    ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    return ctx, page


ok("배포본 app.js 가 새 잠금 코드", "parentUnlocked" in deploy_js)

with sync_playwright() as p:
    br = p.chromium.launch()

    # ---------- 부모 기기: 배포본 온보딩에서 가족 만들기(PIN 포함) ----------
    ctx, page = new_page(br)
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(600)
    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(400)
    page.set_viewport_size({"width": 375, "height": 812})
    snap(page, "iphone-onboarding-pin")
    page.set_viewport_size({"width": 768, "height": 1024})
    snap(page, "ipad-onboarding-pin")
    page.set_viewport_size({"width": 375, "height": 812})
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(2500)
    code = page.evaluate("UI.code")
    res["family"] = code
    ok("배포본에서 가족 코드 발급", bool(code) and code.startswith("MJ-"), code)
    ok("PIN 이 바로 설정됨", page.evaluate("S.pin.on && (S.pin.hash||'').length>=16"), page.evaluate("S.pin"))
    server = rpc("mj_get", {"p_code": code}) if code else {}
    ok("서버에 PIN 이 저장됨", bool(server.get("found")) and server["data"]["pin"]["on"], server.get("data", {}).get("pin"))
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(400)

    # ---------- 홈: 문구·배너 크기·글씨체 ----------
    page.evaluate("""() => { ACTIONS.courseForm(); }""")
    page.wait_for_timeout(400)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)
    for name, w, h, before in [("iphone", 375, 812, 267), ("ipad", 768, 1024, 220)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("UI.tab=0; render({keepScroll:false})")
        page.wait_for_timeout(600)
        m = page.evaluate("""() => {
            const hero = document.querySelector('.hero');
            const r = hero.getBoundingClientRect();
            const h1 = hero.querySelector('h1');
            return {h: Math.round(r.height), title: h1.textContent.trim(),
                    size: getComputedStyle(h1).fontSize, font: getComputedStyle(h1).fontFamily.split(',')[0],
                    bodyFont: getComputedStyle(document.body).fontFamily.split(',')[0],
                    fontOk: document.fonts.check('700 20px NanumSquareRound', '오늘도 자라는 아이들'),
                    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};
        }""")
        res["measures"][name] = m
        ok(f"{name} 배너 높이 절반 이하 ({m['h']}px / 예전 {before}px)", 0 < m["h"] <= before * 0.55, m)
        ok(f"{name} 문구 '오늘도 자라는 아이들'", m["title"] == "오늘도 자라는 아이들", m["title"])
        ok(f"{name} 나눔스퀘어라운드 적용", m["fontOk"] and m["font"] == "NanumSquareRound" and m["bodyFont"] == "NanumSquareRound", m)
        ok(f"{name} 가로 넘침 0px", m["overflow"] == 0, m["overflow"])
        snap(page, "home-%s" % name)

    # ---------- 아이 기기: 배포본 가족 코드로 들어가기 ----------
    ctxk, kid = new_page(br)
    kid.goto(BASE, wait_until="networkidle")
    kid.wait_for_timeout(500)
    kid.click('[data-a="joinFamily"]')
    kid.wait_for_timeout(300)
    kid.fill('form[data-form="joinFamily"] input[name=code]', code.replace("MJ-", ""))
    kid.click('form[data-form="joinFamily"] [type=submit]')
    kid.wait_for_timeout(2500)
    j = kid.evaluate("({code:UI.code, device:UI.device, role:UI.role})")
    ok("아이 기기로 입장(자람교실부터)", j["device"] == "child" and j["role"] == "student", j)
    kid.click("[data-a=beKid]")
    kid.wait_for_timeout(700)
    kid.evaluate("ACTIONS.switch()")
    kid.wait_for_timeout(400)
    kid.click("[data-a=beParent]")
    kid.wait_for_timeout(600)
    ok("아이 기기에서 교무실은 PIN 요구", "자람교무실 들어가기" in sheet_text(kid), sheet_text(kid)[:120])
    for name, w, h in [("iphone", 375, 812), ("ipad", 768, 1024)]:
        kid.set_viewport_size({"width": w, "height": h})
        kid.evaluate("document.querySelector('#modal').querySelector('.pin-pad')?.scrollIntoView({block:'center'})")
        kid.wait_for_timeout(300)
        snap(kid, "pin-%s" % name)
    kid.set_viewport_size({"width": 375, "height": 812})
    pin_enter(kid, "1111")
    ok("틀린 PIN 거부", "맞지" in kid.evaluate("document.querySelector('#modal .form-err')?.textContent||''")
       and kid.evaluate("UI.role==='student'"))
    pin_enter(kid, "2580")
    ok("맞는 PIN 으로 교무실 입장", kid.evaluate("UI.role==='parent' && !document.querySelector('#modal').open"))
    kid.set_viewport_size({"width": 768, "height": 1024})
    kid.wait_for_timeout(300)
    snap(kid, "ipad-pin-ok")
    kid.set_viewport_size({"width": 375, "height": 812})
    kid.evaluate("ACTIONS.beKid(S.kids[0].id)")
    kid.wait_for_timeout(600)
    snap(kid, "iphone-student-home")
    kid.set_viewport_size({"width": 768, "height": 1024})
    kid.wait_for_timeout(300)
    snap(kid, "ipad-student-home")

    # ---------- 가족에 PIN 이 아직 없을 때: 아이 기기 차단 ----------
    page.evaluate("""() => { const k = S.kids[0] || {}; S.pin = {on:false, hash:''}; S.stamp = Date.now(); save(); }""")
    page.wait_for_timeout(1500)
    kid.set_viewport_size({"width": 375, "height": 812})
    for _ in range(12):
        kid.wait_for_timeout(1000)
        if not kid.evaluate("S.pin.on"):
            break
        kid.evaluate("Sync.pull(true, true)")
    ok("(준비) 가족 PIN 이 꺼진 상태", not kid.evaluate("S.pin.on"))
    kid.evaluate("ACTIONS.switch()")
    kid.wait_for_timeout(400)
    kid.click("[data-a=beParent]")
    kid.wait_for_timeout(600)
    ok("PIN 없는 가족: 아이 기기 차단 문구",
       "부모님 기기에서 먼저 교무실 비밀번호(PIN)를 설정해야 들어갈 수 있어요" in sheet_text(kid)
       and kid.evaluate("UI.role==='student'"), sheet_text(kid)[:160])
    snap(kid, "iphone-pin-blocked")
    kid.set_viewport_size({"width": 768, "height": 1024})
    kid.wait_for_timeout(300)
    snap(kid, "ipad-pin-blocked")
    kid.evaluate("ACTIONS.close()")

    # ---------- 부모 기기: 배너·설정 (PIN 없는 상태) ----------
    page.evaluate("Sync.pull(true, true)")
    page.wait_for_timeout(800)
    page.set_viewport_size({"width": 375, "height": 812})
    page.evaluate("UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(500)
    ok("부모 기기 홈에 PIN 배너", page.evaluate("!!document.querySelector('.pin-banner')"))
    snap(page, "iphone-pin-banner")
    page.evaluate("ACTIONS.settings()")
    page.wait_for_timeout(500)
    body = sheet_text(page)
    ok("설정에 '부모님 PIN 정하기'(끄기 없음)", "부모님 PIN 정하기" in body and "PIN 끄기" not in body, body[:200])
    snap(page, "iphone-settings-pin")

    # ---------- 마무리: 임시 가족 데이터 비우기 ----------
    if code:
        g = rpc("mj_get", {"p_code": code})
        blank = {"v": 3, "school": "마음자람홈스쿨", "term": "", "days": [1, 2, 3, 4, 5], "kids": [],
                 "courses": [], "tasks": [], "events": [], "notes": [], "requests": [], "breaks": [],
                 "pin": {"on": False, "hash": ""}, "tombstones": {}, "stamp": int(dt.datetime.now().timestamp() * 1000)}
        put = rpc("mj_put", {"p_code": code, "p_data": blank, "p_rev": g["rev"], "p_name": "마음자람홈스쿨"})
        after = rpc("mj_get", {"p_code": code})
        ok("임시 가족 데이터 비움", put.get("ok") and not after["data"]["kids"], {"put": put, "kids": after["data"]["kids"]})
    br.close()

res["console_errors"] = [c for c in res["console"] if "favicon" not in c]
print(json.dumps({"passed": sum(1 for s in res["step"] if s["ok"]), "total": len(res["step"]),
                  "fails": [s for s in res["step"] if not s["ok"]], "family": res["family"],
                  "console_errors": res["console_errors"], "page_errors": res["page_errors"],
                  "measures": res["measures"]}, ensure_ascii=False, indent=1))
json.dump(res, open(os.path.join(HERE, "screenshots", "deploy-report.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
