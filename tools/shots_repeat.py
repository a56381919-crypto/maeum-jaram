"""배포본 화면 캡처만 한다(데이터를 바꾸지 않음). 반복 일정·종료 시각·하는 곳이 보이는 화면.
사용: python3 tools/shots_repeat.py --code MJ-QA-XXXX
"""
import argparse, json, os, urllib.request, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIRROR = os.path.join(HERE, ".mirror")
SUPA = "https://nwvnwhucpfjuplectnij.supabase.co"
APEX = "https://maeum-jaram.vercel.app"
K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"

ap = argparse.ArgumentParser()
ap.add_argument("--code", required=True)
ap.add_argument("--shot", default="screenshots")
ap.add_argument("--local", action="store_true", help="배포본 대신 이 저장소 파일로 캡처")
a = ap.parse_args()

ROOT = HERE if a.local else MIRROR
if not a.local:
    os.makedirs(os.path.join(MIRROR, "assets"), exist_ok=True)
    for f in ["index.html", "manifest.json", "assets/app.js", "assets/views.js", "assets/forms.js",
              "assets/styles.css", "assets/icon-192.png", "assets/icon-32.png", "assets/icon-512.png",
              "assets/apple-touch-icon.png", "assets/hero-parent-alpha.webp", "assets/hero-student-alpha.webp"]:
        with urllib.request.urlopen(APEX + "/" + f, timeout=40) as r, open(os.path.join(MIRROR, f), "wb") as out:
            out.write(r.read())
    p_ = os.path.join(MIRROR, "assets/app.js")
    js = open(p_, encoding="utf-8").read()
    open(p_, "w", encoding="utf-8").write(js.replace(SUPA, ""))


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kw):
        super().__init__(*args, directory=ROOT, **kw)

    def log_message(self, *args):
        pass

    def do_GET(self):
        # TLS 를 못 여는 환경이라 Supabase 주소만 같은 출처로 바꿔 내려준다
        if a.local and self.path.split("?")[0] == "/assets/app.js":
            js = open(os.path.join(ROOT, "assets/app.js"), encoding="utf-8").read().replace(SUPA, "")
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


threading.Thread(target=Srv(("127.0.0.1", 8123), H).serve_forever, daemon=True).start()

req = urllib.request.Request(SUPA + "/rest/v1/rpc/mj_get", data=json.dumps({"p_code": a.code}).encode(),
                             headers={"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"})
g = json.load(urllib.request.urlopen(req, timeout=40))
ui = {"code": a.code, "rev": g["rev"], "role": "parent", "studentId": "", "localOnly": False,
      "tab": 0, "day": dt.date.today().isoformat(), "view": "week", "layout": "calendar",
      "filter": "", "subject": "", "place": "", "phase": "진행 중", "sync": "ok", "at": 0}
ls = {"mj-v3-data": json.dumps(g["data"], ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}

shots = []
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("http://127.0.0.1:8123/", wait_until="networkidle")
    page.wait_for_timeout(800)
    rest_day = page.evaluate("""() => { const t = TODAY();
        const b = (S.breaks || []).find(x => x.start >= t); return b ? b.start : t; }""")
    day = page.evaluate("""() => { const t = TODAY();
        const e = S.events.filter(x => x.series && x.date >= t).sort((a,b)=>a.date.localeCompare(b.date))[0];
        return e ? e.date : t; }""")

    def snap(name):
        page.evaluate("document.getElementById('toast').hidden = true")
        page.wait_for_timeout(60)
        path = os.path.join(HERE, a.shot, name if name.endswith(".png") else name + ".png")
        page.screenshot(path=path)
        shots.append(os.path.relpath(path, HERE))

    for name, w, h in [("iphone", 375, 812), ("ipad", 768, 1024)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("UI.tab=2; UI.view='day'; UI.day='%s'; render({keepScroll:false})" % day)
        page.wait_for_timeout(500)
        snap("%s-schedule-repeat" % name)
        page.evaluate("""() => { const e = S.events.filter(x => x.series && x.date >= TODAY())
            .sort((a,b)=>a.date.localeCompare(b.date))[0]; ACTIONS.eventForm(e.id); }""")
        page.wait_for_timeout(500)
        page.check('#modal input[name=scope][value="all"]')
        page.wait_for_timeout(400)
        page.evaluate("document.querySelector('#modal #repeatBox').scrollIntoView({block:'center'})")
        page.wait_for_timeout(400)
        snap("%s-event-repeat-form" % name)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        page.evaluate("""() => { const e = S.events.filter(x => x.series && x.date >= TODAY())
            .sort((a,b)=>a.date.localeCompare(b.date))[0]; ACTIONS.deleteEvent(e.id); }""")
        page.wait_for_timeout(500)
        snap("%s-event-delete" % name)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        page.evaluate("UI.tab=2; UI.view='week'; UI.day='%s'; render({keepScroll:false})" % day)
        page.wait_for_timeout(500)
        snap("%s-schedule-week" % name)
        page.evaluate("UI.tab=1; UI.place=''; render({keepScroll:false})")
        page.wait_for_timeout(500)
        snap("%s-courses" % name)
        page.evaluate("UI.place='학원'; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap("%s-courses-place-filter" % name)
        page.evaluate("UI.place=''; ACTIONS.courseForm(S.courses[0].id)")
        page.wait_for_timeout(500)
        page.evaluate("document.querySelector('#modal input[name=places]').scrollIntoView({block:'center'})")
        page.wait_for_timeout(400)
        snap("%s-course-form" % name)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        page.evaluate("UI.tab=0; render({keepScroll:false})")
        page.wait_for_timeout(500)
        snap("%s-home" % name)
        page.evaluate("ACTIONS.beKid(S.kids[0].id)")
        page.wait_for_timeout(500)
        snap("%s-student-home" % name)
        page.evaluate("ACTIONS.beParent()")
        page.wait_for_timeout(400)
        page.evaluate("UI.tab=3; render({keepScroll:false})")
        page.wait_for_timeout(500)
        snap("%s-growth" % name)
        page.evaluate("UI.tab=2; UI.view='day'; UI.day='%s'; render({keepScroll:false})" % rest_day)
        page.wait_for_timeout(500)
        snap("%s-rest-day" % name)
    br.close()

print(json.dumps({"day": day, "shots": shots, "page_errors": errs}, ensure_ascii=False, indent=1))
