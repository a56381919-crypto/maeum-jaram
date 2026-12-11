"""글씨체를 바꾼 뒤 모든 탭의 가로 넘침·콘솔 에러를 보는 임시 점검 (로컬 파일, 서버 불필요)."""
import json, os, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
MS = 1765000000000
state = {
    "v": 3, "school": "마음자람홈스쿨", "term": "2026 2학기", "days": [1, 2, 3, 4, 5],
    "kids": [
        {"id": "k1", "u": MS, "name": "하민", "grade": "초등 6학년", "photo": ""},
        {"id": "k2", "u": MS, "name": "지우", "grade": "초등 4학년", "photo": ""},
    ],
    "courses": [
        {"id": "c1", "u": MS, "child": "k1", "type": "페이지형", "subject": "국어", "title": "초등 국어 6-2 읽기",
         "status": "진행 중", "finite": True, "start": TODAY, "end": TODAY, "initial": 20, "total": 120, "daily": 1,
         "days": [1, 2, 3, 4, 5], "link": "", "cover": "", "generated": TODAY, "time": "", "endTime": "",
         "order": 0, "places": ["가정"]},
        {"id": "c2", "u": MS, "child": "k2", "type": "단원형", "subject": "수학", "title": "초등 수학 4-2 개념·유형", "status": "진행 중",
         "finite": True, "start": TODAY, "end": TODAY, "initial": 2, "total": 24, "daily": 1, "days": [1, 2, 3, 4, 5],
         "link": "", "cover": "", "generated": TODAY, "time": "09:00", "endTime": "09:40", "order": 0, "places": ["가정", "학원"]},
    ],
    "tasks": [
        {"id": "t1", "u": MS, "course": "c1", "child": "k1", "date": TODAY, "qty": 4, "actual": 4, "status": "done",
         "time": "", "endTime": "", "order": 0, "label": "", "photo": "", "started": 0, "finished": TODAY},
        {"id": "t2", "u": MS, "course": "c2", "child": "k2", "date": TODAY, "qty": 2, "actual": 0, "status": "todo",
         "time": "09:00", "endTime": "09:40", "order": 0, "label": "", "photo": "", "started": 0, "finished": ""},
    ],
    "events": [{"id": "e1", "u": MS, "child": "", "kind": "가족 수업", "title": "가족 독서 토론", "date": TODAY,
                "time": "19:00", "endTime": "20:00", "order": 0, "note": "『마당을 나온 암탉』 3장까지",
                "series": "s1", "freq": "weekly", "days": [5], "until": "2027-02-26"}],
    "notes": [{"id": "n1", "u": MS, "child": "k1", "kind": "독서", "title": "『몽실언니』를 읽고", "date": TODAY,
               "text": "힘든 일을 겪어도 동생을 챙기는 장면을 오래 기억한다고 했어요.", "photo": "", "author": "parent"}],
    "requests": [{"id": "r1", "u": MS, "child": "k1", "title": "초등 국어 6-2 읽기", "kind": "채점 요청",
                  "text": "3장 요약을 봐 주세요.", "date": TODAY, "closed": False, "reply": ""}],
    "breaks": [], "pin": {"on": True, "hash": "x"}, "tombstones": {}, "stamp": MS,
}
ui = {"code": "", "rev": 0, "role": "parent", "studentId": "", "localOnly": True, "device": "parent", "tab": 0,
      "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "", "place": "", "phase": "진행 중",
      "sync": "off", "at": 0}
ls = {"mj-v3-data": json.dumps(state, ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


threading.Thread(target=Srv(("127.0.0.1", 8126), H).serve_forever, daemon=True).start()

out = []
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    page.goto("http://127.0.0.1:8126/", wait_until="networkidle")
    page.wait_for_timeout(900)
    for w, h, tag in [(375, 812, "i"), (768, 1024, "p")]:
        page.set_viewport_size({"width": w, "height": h})
        for tab, view in [(0, None), (1, None), (2, "week"), (2, "day"), (2, "month"), (3, None)]:
            page.evaluate("([t,v]) => { UI.tab=t; if(v) UI.view=v; render({keepScroll:false}); }", [tab, view])
            page.wait_for_timeout(350)
            m = page.evaluate("""() => ({of: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                fonts: document.fonts.status, loaded: [...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+'/'+f.weight).join(',')})""")
            out.append({"vp": tag + str(w), "tab": tab, "view": view, "overflow": m["of"]})
            if m["of"] > 0:
                print("OVERFLOW", tag, tab, view, m["of"])
            path = os.path.join(HERE, "screenshots", "font-%s%s-tab%s%s.png" % (tag, w, tab, ("-" + view) if view else ""))
            page.screenshot(path=path)
    page.evaluate("ACTIONS.beKid(S.kids[0].id)")
    page.wait_for_timeout(400)
    for w, h, tag in [(375, 812, "i"), (768, 1024, "p")]:
        page.set_viewport_size({"width": w, "height": h})
        for tab in (0, 1, 2):
            page.evaluate("t => { UI.tab=t; render({keepScroll:false}); }", tab)
            page.wait_for_timeout(300)
            m = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            out.append({"vp": tag + str(w), "student": True, "tab": tab, "overflow": m})
            page.screenshot(path=os.path.join(HERE, "screenshots", "font-%s%s-student-tab%s.png" % (tag, w, tab)))
    br.close()
print(json.dumps({"overflow_max": max(o["overflow"] for o in out), "pages": len(out), "errors": errs}, ensure_ascii=False))
