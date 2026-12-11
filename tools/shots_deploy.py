"""배포본(.mirror) 파일로 아이폰 375x812 · 아이패드 768x1024 화면을 다시 담는다.

데이터는 이 기기에만 저장하는 방식(=서버에 아무것도 쓰지 않음)으로 채운다.
사용: python3 tools/qa_deploy.py 로 .mirror 를 받아 둔 뒤 python3 tools/shots_deploy.py
"""
import json, os, http.server, socketserver, threading, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIRROR = os.path.join(HERE, ".mirror")
TODAY = dt.date.today().isoformat()
MS = 1765000000000


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


state = {
    "v": 3, "school": "마음자람홈스쿨", "term": "2026 2학기", "days": [1, 2, 3, 4, 5],
    "kids": [
        {"id": "k1", "u": MS, "name": "하민", "grade": "초등 6학년", "photo": ""},
        {"id": "k2", "u": MS, "name": "지우", "grade": "초등 4학년", "photo": ""},
    ],
    "courses": [
        {"id": "c1", "u": MS, "child": "k1", "type": "페이지형", "subject": "국어", "title": "초등 국어 6-2 읽기",
         "status": "진행 중", "finite": True, "start": add(TODAY, -10), "end": add(TODAY, 24), "initial": 24,
         "total": 120, "daily": 1, "days": [1, 2, 3, 4, 5], "link": "", "cover": "", "generated": add(TODAY, 24),
         "time": "", "endTime": "", "order": 0, "places": ["가정"]},
        {"id": "c2", "u": MS, "child": "k2", "type": "단원형", "subject": "수학", "title": "초등 수학 4-2 개념·유형",
         "status": "진행 중", "finite": True, "start": add(TODAY, -8), "end": add(TODAY, 20), "initial": 6,
         "total": 30, "daily": 1, "days": [1, 2, 3, 4, 5], "link": "", "cover": "", "generated": add(TODAY, 20),
         "time": "09:00", "endTime": "09:40", "order": 0, "places": ["가정", "학원"]},
        {"id": "c3", "u": MS, "child": "k2", "type": "횟수형", "subject": "성경", "title": "잠언 한 장 쓰기",
         "status": "진행 중", "finite": True, "start": add(TODAY, -6), "end": add(TODAY, 20), "initial": 2,
         "total": 15, "daily": 1, "days": [1, 3, 5], "link": "", "cover": "", "generated": add(TODAY, 20),
         "time": "08:30", "endTime": "09:00", "order": 0, "places": ["교회", "가정"]},
    ],
    "tasks": [
        {"id": "t1", "u": MS, "course": "c1", "child": "k1", "date": TODAY, "qty": 4, "actual": 4, "status": "done",
         "time": "", "endTime": "", "order": 1, "label": "", "photo": "", "started": 0, "finished": TODAY},
        {"id": "t2", "u": MS, "course": "c2", "child": "k2", "date": TODAY, "qty": 2, "actual": 0, "status": "todo",
         "time": "09:00", "endTime": "09:40", "order": 0, "label": "", "photo": "", "started": 0, "finished": ""},
        {"id": "t3", "u": MS, "course": "c3", "child": "k2", "date": TODAY, "qty": 1, "actual": 0, "status": "todo",
         "time": "08:30", "endTime": "09:00", "order": 0, "label": "", "photo": "", "started": 0, "finished": ""},
        {"id": "t4", "u": MS, "course": "c1", "child": "k1", "date": add(TODAY, -1), "qty": 4, "actual": 4,
         "status": "done", "time": "", "endTime": "", "order": 1, "label": "", "photo": "", "started": 0,
         "finished": add(TODAY, -1)},
    ],
    "events": [
        {"id": "e1", "u": MS, "child": "", "kind": "가족 수업", "title": "가족 독서 토론", "date": TODAY,
         "time": "19:00", "endTime": "20:00", "order": 0, "note": "『마당을 나온 암탉』 3장까지",
         "series": "s1", "freq": "weekly", "days": [5], "until": add(TODAY, 60)},
        {"id": "e2", "u": MS, "child": "k1", "kind": "학원", "title": "수학 학원", "date": TODAY,
         "time": "16:00", "endTime": "17:30", "order": 0, "note": "", "series": "s2", "freq": "weekly",
         "days": [1, 3], "until": add(TODAY, 60)},
    ],
    "notes": [
        {"id": "n1", "u": MS, "child": "k1", "kind": "독서", "title": "『몽실언니』를 읽고", "date": add(TODAY, -2),
         "text": "힘든 일을 겪어도 동생을 챙기는 장면을 오래 기억한다고 했어요.", "photo": "", "author": "parent"},
        {"id": "n2", "u": MS, "child": "k2", "kind": "체험학습", "title": "나주 도서관 견학", "date": add(TODAY, -4),
         "text": "역사 책을 스스로 골라 와서 읽었어요.", "photo": "", "author": "parent"},
    ],
    "requests": [{"id": "r1", "u": MS, "child": "k1", "title": "초등 국어 6-2 읽기", "kind": "채점 요청",
                  "text": "3장 요약을 봐 주세요.", "date": TODAY, "closed": False, "reply": ""}],
    "breaks": [{"id": "b1", "u": MS, "kind": "휴일", "title": "가족 나들이", "start": add(TODAY, 3),
                "end": add(TODAY, 3)}],
    "pin": {"on": True, "hash": "x"}, "tombstones": {}, "stamp": MS,
}
ui = {"code": "", "rev": 0, "role": "parent", "studentId": "", "localOnly": True, "device": "parent", "tab": 0,
      "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "", "place": "",
      "phase": "진행 중", "week": add(TODAY, -((dt.date.fromisoformat(TODAY).weekday()))), "sync": "off", "at": 0}
ls = {"mj-v3-data": json.dumps(state, ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=MIRROR, **kw)

    def log_message(self, *a):
        pass


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


threading.Thread(target=Srv(("127.0.0.1", 8128), H).serve_forever, daemon=True).start()

shots, errs = [], []
with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))
    page = ctx.new_page()
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    page.goto("http://127.0.0.1:8128/", wait_until="networkidle")
    page.wait_for_timeout(1200)

    def snap(name):
        page.evaluate("document.getElementById('toast').hidden = true")
        page.wait_for_timeout(60)
        path = os.path.join(HERE, "screenshots", name + ".png")
        page.screenshot(path=path)
        shots.append(os.path.relpath(path, HERE))

    for tag, w, h in [("iphone", 375, 812), ("ipad", 768, 1024)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("UI.tab=0; render({keepScroll:false})")
        page.wait_for_timeout(500)
        snap(tag + "-home")
        page.evaluate("UI.tab=1; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap(tag + "-courses")
        page.evaluate("UI.tab=2; UI.view='week'; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap(tag + "-schedule-week")
        page.evaluate("UI.tab=2; UI.view='day'; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap(tag + "-schedule-day")
        page.evaluate("UI.tab=2; UI.view='month'; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap(tag + "-schedule-month")
        page.evaluate("UI.tab=3; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap(tag + "-growth")
        page.evaluate("ACTIONS.settings()")
        page.wait_for_timeout(500)
        snap(tag + "-settings")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(300)
        page.evaluate("UI.tab=0; ACTIONS.beKid(S.kids[0].id)")
        page.wait_for_timeout(500)
        snap(tag + "-student-home")
        page.evaluate("UI.tab=1; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap(tag + "-student-courses")
        page.evaluate("UI.tab=2; UI.view='day'; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap(tag + "-student-schedule")
        page.evaluate("ACTIONS.beParent()")
        page.wait_for_timeout(400)
        if page.evaluate("!!document.querySelector('#modal').open"):
            page.evaluate("""() => { const b = Array.from(document.querySelectorAll('#modal button')).find(x => x.textContent.includes('나중에')); if (b) b.click(); }""")
            page.wait_for_timeout(300)
        page.evaluate("UI.tab=2; UI.view='day'; UI.day='%s'; render({keepScroll:false})" % add(TODAY, 3))
        page.wait_for_timeout(500)
        snap(tag + "-rest-day")
    br.close()
print(json.dumps({"shots": shots, "errors": errs}, ensure_ascii=False, indent=1))
