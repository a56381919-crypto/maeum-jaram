"""이번 단계(자람책장 홈 카드 · 학습 사용성) 화면을 배포본에서 담는다.
localStorage 에만 넣고(서버에는 아무것도 쓰지 않음) 아이폰 375×812 · 아이패드 768×1024 로 찍는다.
사용: python3 tools/shots_learn.py
결과: screenshots/learn-*.png
"""
import base64, io, json, os, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get("MJ_BASE", "https://maeum-jaram.vercel.app/")
if os.environ.get("MJ_DEPLOY"):         # 배포본을 그대로 내려받아 찍을 때(이 환경은 배포 URL 직접 접속이 막힘)
    import functools, http.server, socketserver, subprocess, threading
    subprocess.run(["python3", os.path.join(HERE, "tools", "deploy_copy.py")], check=True)
    _root = os.path.join(HERE, ".tmp", "deploy")

    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    _srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=_root))
    _srv.allow_reuse_address = True
    threading.Thread(target=_srv.serve_forever, daemon=True).start()
    BASE = f"http://127.0.0.1:{_srv.server_address[1]}/"
if os.environ.get("MJ_LOCAL"):          # 로컬에서 미리 볼 때
    import http.server, socketserver, threading
    _PORT = 0

    class _H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=HERE, **kw)

        def log_message(self, *a):
            pass

    _srv = socketserver.ThreadingTCPServer(("127.0.0.1", _PORT), _H)
    _srv.allow_reuse_address = True
    threading.Thread(target=_srv.serve_forever, daemon=True).start()
    _PORT = _srv.server_address[1]
    BASE = f"http://127.0.0.1:{_PORT}/"
D = dt.date.today()
TODAY = D.isoformat()
MS = 1765400000000


def add(n):
    return (D + dt.timedelta(days=n)).isoformat()


FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"


def cover(title, author, bg="#5C7A96"):
    """화면 확인용 표지 그림 — 바깥 인터넷에 기대지 않도록 이 스크립트가 직접 그린다."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (240, 360), bg)
    dr = ImageDraw.Draw(im)
    f_t = ImageFont.truetype(FONT, 44)
    f_a = ImageFont.truetype(FONT, 18)
    dr.rectangle([10, 10, 229, 349], outline="#FFFDF6", width=3)
    lines, cur = [], ""
    for ch in title:
        if dr.textlength(cur + ch, font=f_t) > 150:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    y = 62
    for ln in lines[:4]:
        dr.text((26, y), ln, font=f_t, fill="#FFFDF6")
        y += 54
    dr.line([(26, 300), (140, 300)], fill="#F6EEDF", width=2)
    dr.text((26, 312), author[:12], font=f_a, fill="#F6EEDF")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


COURSES = [
    dict(id="c-kor", child="k1", type="페이지형", subject="국어", title="국어 6-2 읽기", assign="goal", finite=True, status="진행 중",
         start=add(-3), end=add(17), initial=6, total=60, daily=1, weekly=0, minutes=25, memo="",
         days=[0, 1, 2, 3, 4, 5, 6], places=["가정"], time="", endTime="", order=0),
    dict(id="c-math", child="k1", type="페이지형", subject="수학", title="수학 문제집", assign="daily", finite=True, status="진행 중",
         start=add(-2), end=add(4), initial=0, total=24, daily=4, weekly=0, minutes=20, memo="",
         days=[0, 1, 2, 3, 4, 5, 6], places=["가정"], time="16:00", endTime="16:40", order=0),
    dict(id="c-eng", child="k2", type="강의형", subject="영어", title="파닉스 강의 20강", assign="weekly", finite=True, status="진행 중",
         start=add(-5), end=add(16), initial=0, total=20, daily=1, weekly=5, minutes=15, memo="",
         days=[1, 2, 3, 4, 5], places=["학원"], time="", endTime="", order=0),
    dict(id="c-sci", child="k2", type="단원형", subject="과학", title="과학 단원 학습", assign="unit", finite=True, status="진행 중",
         start=add(-4), end=add(20), initial=0, total=3, daily=1, weekly=1, minutes=30, memo="",
         days=[1, 4], places=["가정", "학교"], time="", endTime="", order=0),
    dict(id="c-bible", child="k1", type="횟수형", subject="성경", title="성경 읽기", assign="repeat", finite=False, status="진행 중",
         start=add(-7), end="", initial=0, total=0, daily=1, weekly=0, minutes=10, memo="매일 한 장",
         days=[1, 3, 5], places=["가정", "교회"], time="08:30", endTime="09:00", order=0),
    dict(id="c-art", child="k2", type="자유형", subject="미술", title="미술 놀이", assign="free", finite=False, status="진행 중",
         start=add(-2), end="", initial=0, total=0, daily=1, weekly=0, minutes=0, memo="",
         days=[0, 6], places=["가정"], time="", endTime="", order=0),
]

BOOKS = [
    dict(id="b1", title="몽실 언니", author="권정생", publisher="창비", isbn="9788936401092", pages=200, category="동화",
         child="k1", status="읽는 중", lastPage=80, cover=cover("몽실 언니", "권정생", "#7E9A6E")),
    dict(id="b2", title="정글북", author="러디어드 키플링", publisher="인디고", isbn="9788997801234", pages=240,
         category="소설", child="k1", status="읽는 중", lastPage=60, cover=cover("정글북", "키플링", "#C08B4A")),
    dict(id="b3", title="어린 왕자", author="앙투안 드 생텍쥐페리", publisher="민음사", isbn="9788937460031", pages=136,
         category="소설", child="k2", status="읽는 중", lastPage=24, cover=cover("어린 왕자", "생텍쥐페리", "#5C7A96")),
    dict(id="b4", title="초등 국어 문법 한 권으로 끝내기", author="윤희솔", publisher="다락원", isbn="9788927766636",
         pages=167, category="교육", child="k1", status="읽을 예정", lastPage=0, cover=""),
    dict(id="b5", title="몽실 언니 (큰글자도서)", author="권정생", publisher="창비", isbn="9788936477721", pages=300,
         category="동화", child="", status="읽을 예정", lastPage=0, cover=""),
    dict(id="b6", title="해리 포터와 마법사의 돌", author="J.K. 롤링", publisher="문학수첩", isbn="9788983920720",
         pages=300, category="소설", child="k2", status="완독", lastPage=300, cover=cover("해리 포터", "J.K. 롤링", "#6C5B8E")),
]
for b in BOOKS:
    b.update(u=MS + BOOKS.index(b), chapters=0, lastChapter=0, memo="", courseId="", finishNote="", reviewNote="",
             plan=None, started=add(-12) if b["status"] != "읽을 예정" else "",
             finished=add(-3) if b["status"] == "완독" else "")

state = {
    "v": 3, "school": "마음자람홈스쿨", "term": "2026 2학기", "days": [1, 2, 3, 4, 5],
    "kids": [{"id": "k1", "u": MS, "name": "하민", "grade": "초등 6학년", "photo": ""},
             {"id": "k2", "u": MS, "name": "지우", "grade": "초등 4학년", "photo": ""}],
    "courses": COURSES, "tasks": [],
    "events": [{"id": "e1", "u": MS, "child": "", "kind": "여행", "title": "할머니 댁", "date": add(3), "time": "",
                "endTime": "", "order": 0, "note": "아침 9시 출발", "series": "", "freq": "none", "days": [], "until": ""},
               {"id": "e2", "u": MS, "child": "k1", "kind": "학원", "title": "수학 학원", "date": add(1), "time": "16:00",
                "endTime": "17:30", "order": 0, "note": "", "series": "s1", "freq": "weekly", "days": [2, 4], "until": add(60)}],
    "notes": [{"id": "n1", "u": MS, "child": "k1", "kind": "독서", "title": "『몽실 언니』를 읽고",
               "date": add(-2), "text": "힘들어도 동생을 챙기는 몽실이가 참 대단하다고 했어요.",
               "photo": "", "author": "parent"},
              {"id": "n2", "u": MS, "child": "k2", "kind": "체험학습", "title": "나주 도서관 견학",
               "date": add(-5), "text": "과학 책 코너에서 별자리 책을 오래 봤어요.", "photo": "", "author": "student"}],
    "requests": [], "breaks": [{"id": "br1", "u": MS, "kind": "휴일", "title": "가족 휴일", "start": add(5), "end": add(5)}],
    "books": BOOKS, "pin": {"on": False, "hash": ""}, "tombstones": {}, "stamp": MS,
}

SEED_TASKS = """
() => {
  S.tasks = [];
  for (const c of S.courses) {
    const through = c.finite ? planThrough(c, c.start) : addD(c.start, 55);
    const list = planTasks(c, c.start, through);
    pushTasks(c, list);
    if (!c.finite) c.generated = addD(c.start, 55);
    if (c.finite && list.length && assignOf(c) !== 'goal') c.end = list[list.length - 1].date;
  }
  // 오늘 것 중 몇 개는 이미 한 것으로
  const todays = S.tasks.filter(t => t.date === TODAY());
  todays.forEach((t, i) => { if (i % 3 === 0) { t.status = 'done'; t.actual = t.qty || 0; t.finished = TODAY(); } });
  todays.forEach((t, i) => { t.seq = i + 1; });
  saveLocalOnly();
}
"""

shots = []


def snap(page, name, full=False, scroll=None):
    if scroll:
        page.evaluate(scroll)
        page.wait_for_timeout(280)
    page.evaluate("document.getElementById('toast').hidden = true")
    page.wait_for_timeout(150)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path, full_page=full)
    shots.append(os.path.relpath(path, HERE))


def ui(role="parent", student="", tab=0, **kw):
    d = {"code": "", "rev": 0, "role": role, "studentId": student, "localOnly": True, "device": "parent",
         "tab": tab, "page": "", "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "",
         "place": "", "phase": "진행 중", "bkChild": "", "bkStatus": "전체", "bkQuery": "", "courseQuery": "",
         "growQuery": "", "sync": "off", "at": 0}
    d.update(kw)
    return d


with sync_playwright() as p:
    br = p.chromium.launch()
    for w, h, tag in [(375, 812, "iphone"), (768, 1024, "ipad")]:
        # 부모
        ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True)
        ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(
            {"mj-v3-data": json.dumps(state, ensure_ascii=False), "mj-v3-local": json.dumps(ui(), ensure_ascii=False)}))
        page = ctx.new_page()
        page.on("pageerror", lambda e: print("PAGEERROR", e))
        page.on("crash", lambda: print("CRASH!"))
        page.goto(BASE, wait_until="load", timeout=60000)
        page.wait_for_timeout(600)
        page.evaluate(SEED_TASKS)
        page.evaluate("render({keepScroll:false})")
        page.wait_for_timeout(900)
        snap(page, f"learn-home-parent-{tag}")
        snap(page, f"learn-shelf-card-{tag}",
             scroll="document.querySelector('.shelf-home').scrollIntoView({block:'center'})")
        page.evaluate("window.scrollTo(0,0)")
        page.evaluate("ACTIONS.courseForm('')")
        page.wait_for_timeout(400)
        snap(page, f"learn-course-form-{tag}")
        page.evaluate("document.querySelector('.sheet').scrollTop = document.querySelector('#courseAdv').offsetTop - 260")
        page.evaluate("document.querySelector('#courseAdv').open = true")
        page.wait_for_timeout(250)
        snap(page, f"learn-course-advanced-{tag}")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(250)
        page.evaluate("ACTIONS.courseForm('')")
        page.wait_for_timeout(350)
        page.select_option('form[data-form=course] select[name=assign]', "weekly")
        page.fill('form[data-form=course] input[name=subject]', "영어")
        page.fill('form[data-form=course] input[name=title]', "영어 강의 20강")
        page.fill('form[data-form=course] input[name=total]', "20")
        page.fill('form[data-form=course] input[name=weekly]', "5")
        page.wait_for_timeout(250)
        page.evaluate("document.querySelector('.sheet').scrollTop = document.querySelector('select[name=assign]').offsetTop - 120")
        snap(page, f"learn-course-weekly-{tag}")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(250)
        page.evaluate("ACTIONS.replan('c-kor')")
        page.wait_for_timeout(450)
        snap(page, f"learn-replan-{tag}")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(200)
        page.evaluate("UI.tab=1; UI.courseQuery=''; render({keepScroll:false})")
        page.wait_for_timeout(350)
        snap(page, f"learn-courses-{tag}")
        page.evaluate("UI.courseQuery='수학'; render({keepScroll:true})")
        page.wait_for_timeout(350)
        snap(page, f"learn-search-courses-{tag}")
        page.evaluate("UI.courseQuery=''; UI.tab=3; render({keepScroll:false})")
        page.wait_for_timeout(350)
        snap(page, f"learn-growth-{tag}")
        page.evaluate("ACTIONS.bookDetail('b1')")
        page.wait_for_timeout(450)
        snap(page, f"learn-shelf-detail-{tag}")
        page.evaluate("ACTIONS.close()")
        ctx.close()

        # 아이
        ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True,
                             has_touch=True)
        ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(
            {"mj-v3-data": json.dumps(state, ensure_ascii=False),
             "mj-v3-local": json.dumps(ui("student", "k1"), ensure_ascii=False)}))
        page = ctx.new_page()
        page.on("pageerror", lambda e: print("PAGEERROR", e))
        page.on("crash", lambda: print("CRASH!"))
        page.goto(BASE, wait_until="load", timeout=60000)
        page.wait_for_timeout(600)
        page.evaluate(SEED_TASKS)
        page.evaluate("UI.role='student'; UI.studentId='k1'; render({keepScroll:false})")

        page.wait_for_timeout(600)
        snap(page, f"learn-home-student-{tag}")
        snap(page, f"learn-today-{tag}",
             scroll="document.querySelector('.study-card').scrollIntoView({block:'center'})")
        page.evaluate("""() => { const r = document.querySelector('.study-row:not(.done) .tick'); if (r) r.click(); }""")
        page.wait_for_timeout(500)
        snap(page, f"learn-today-done-{tag}",
             scroll="document.querySelector('.study-card').scrollIntoView({block:'center'})")
        page.evaluate("ACTIONS.record(S.tasks.find(t => t.date === TODAY() && t.child === 'k1').id)")
        page.wait_for_timeout(400)
        snap(page, f"learn-detail-sheet-{tag}")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(200)
        page.evaluate("ACTIONS.personalForm('k1')")
        page.wait_for_timeout(350)
        snap(page, f"learn-personal-{tag}")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(200)
        page.evaluate("ACTIONS.openBooks()")
        page.wait_for_timeout(600)
        snap(page, f"learn-shelf-student-{tag}")
        ctx.close()
    br.close()
print("shots:", len(shots))
