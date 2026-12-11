"""자람교무실 홈 히어로 높이·글씨체를 재는 임시 점검 스크립트 (로컬 파일, 서버 불필요).

사용: python3 tools/measure_hero.py [--tag before]
"""
import argparse, json, os, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="now")
a = ap.parse_args()

TODAY = dt.date.today().isoformat()
MS = 1765000000000
state = {
    "v": 3, "school": "마음자람홈스쿨", "term": "", "days": [1, 2, 3, 4, 5],
    "kids": [
        {"id": "k1", "u": MS, "name": "하민", "grade": "초등 6학년", "photo": ""},
        {"id": "k2", "u": MS, "name": "지우", "grade": "초등 4학년", "photo": ""},
    ],
    "courses": [
        {"id": "c1", "u": MS, "child": "k1", "type": "페이지형", "subject": "국어", "title": "초등 국어 6-2 읽기",
         "status": "진행 중", "finite": True, "start": TODAY, "end": TODAY, "initial": 0, "total": 30, "daily": 1,
         "days": [1, 2, 3, 4, 5], "link": "", "cover": "", "generated": TODAY, "time": "", "endTime": "",
         "order": 0, "places": ["가정"]},
        {"id": "c2", "u": MS, "child": "k2", "type": "단원형", "subject": "수학", "title": "초등 수학 4-2",
         "status": "진행 중", "finite": True, "start": TODAY, "end": TODAY, "initial": 0, "total": 12, "daily": 1,
         "days": [1, 2, 3, 4, 5], "link": "", "cover": "", "generated": TODAY, "time": "09:00", "endTime": "09:40",
         "order": 0, "places": ["가정"]},
    ],
    "tasks": [
        {"id": "t1", "u": MS, "course": "c1", "child": "k1", "date": TODAY, "qty": 4, "actual": 4, "status": "done",
         "time": "", "endTime": "", "order": 0, "label": "", "photo": "", "started": 0, "finished": TODAY},
        {"id": "t2", "u": MS, "course": "c2", "child": "k2", "date": TODAY, "qty": 2, "actual": 0, "status": "todo",
         "time": "09:00", "endTime": "09:40", "order": 0, "label": "", "photo": "", "started": 0, "finished": ""},
    ],
    "events": [], "notes": [], "breaks": [],
    "requests": [{"id": "r1", "u": MS, "child": "k1", "title": "초등 국어 6-2 읽기", "kind": "채점 요청",
                  "text": "3장 요약을 봐 주세요.", "date": TODAY, "closed": False, "reply": ""}],
    "pin": {"on": False, "hash": ""}, "tombstones": {}, "stamp": MS,
}
ui = {"code": "", "rev": 0, "role": "parent", "studentId": "", "localOnly": True, "device": "parent",
      "tab": 0, "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "", "place": "",
      "phase": "진행 중", "sync": "off", "at": 0}
ls = {"mj-v3-data": json.dumps(state, ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kw):
        super().__init__(*args, directory=HERE, **kw)

    def log_message(self, *args):
        pass


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


threading.Thread(target=Srv(("127.0.0.1", 8124), H).serve_forever, daemon=True).start()

out = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto("http://127.0.0.1:8124/", wait_until="networkidle")
    page.wait_for_timeout(900)
    for name, w, h in [("iphone", 375, 812), ("ipad", 768, 1024)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("UI.tab=0; render({keepScroll:false})")
        page.wait_for_timeout(500)
        m = page.evaluate("""() => {
          const r = el => { if (!el) return null; const b = el.getBoundingClientRect();
            return {w: Math.round(b.width), h: Math.round(b.height), top: Math.round(b.top)}; };
          const hero = document.querySelector('.hero');
          return {
            hero: r(hero),
            heroTitle: hero ? hero.querySelector('h1').textContent.trim() : '',
            heroTitleSize: hero ? getComputedStyle(hero.querySelector('h1')).fontSize : '',
            heroTitleFont: hero ? getComputedStyle(hero.querySelector('h1')).fontFamily : '',
            bodyFont: getComputedStyle(document.body).fontFamily,
            art: r(hero && hero.querySelector('.hero-art')),
            summaryTop: (document.querySelector('.dash-summary') || {}).getBoundingClientRect ? r(document.querySelector('.dash-summary')) : null,
            kidTop: r(document.querySelector('.kid-progress')),
            overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            fonts: {jua: document.fonts.check('16px Jua'), nsr: document.fonts.check('16px "NanumSquareRound"'),
                    loaded: [...document.fonts].map(f => f.family + ':' + f.weight + ':' + f.status)}
          };
        }""")
        out[name] = m
        page.screenshot(path=os.path.join(HERE, "screenshots", "hero-%s-%s.png" % (a.tag, name)),
                        clip={"x": 0, "y": 0, "width": w, "height": min(h, 700)})
    br.close()
print(json.dumps({"measures": out, "page_errors": errs}, ensure_ascii=False, indent=1))
