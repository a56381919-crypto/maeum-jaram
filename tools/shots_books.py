"""자람책장 화면을 책이 여러 권 꽂힌 모습으로 담는다(배포본 + 이 기기 저장만).

실제 구글 북스 표지 URL 을 쓰고, localStorage 에만 넣으므로 서버에는 아무것도 쓰지 않는다.
사용: python3 tools/shots_books.py
결과: screenshots/books-shelf-many-*.png 등
"""
import json, os, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://maeum-jaram.vercel.app/"
D = dt.date.today()
MS = 1765000000000


def add(n):
    return (D + dt.timedelta(days=n)).isoformat()


def cover(vid):
    return f"https://books.google.com/books/content?id={vid}&printsec=frontcover&img=1&zoom=2"


BOOKS = [
    dict(id="b1", title="몽실 언니", author="권정생", publisher="창비", isbn="9788936401092", pages=345,
         category="동화", child="k1", status="읽는 중", lastPage=128, cover=cover("J7ScBgAAQBAJ")),
    dict(id="b2", title="정글북", author="러디어드 키플링", publisher="문학동네", isbn="9788954611954", pages=276,
         category="소설", child="k1", status="읽는 중", lastPage=42, cover=cover("PcCFAAAAQBAJ")),
    dict(id="b3", title="어린 왕자", author="앙투안 드 생텍쥐페리", publisher="민음사", isbn="9788937460031", pages=136,
         category="소설", child="k2", status="읽는 중", lastPage=60, cover=cover("h7Q3AQAAQBAJ")),
    dict(id="b4", title="초등 국어 문법 한 권으로 끝내기", author="윤희솔", publisher="다락원", isbn="9788927766636",
         pages=167, category="교육", child="k1", status="읽을 예정", lastPage=0, cover=cover("bqzEEAAAQBAJ")),
    dict(id="b5", title="정글북 사건의 재구성", author="정은숙", publisher="사계절", isbn="9791160941173", pages=280,
         category="동화", child="k2", status="읽을 예정", lastPage=0, cover=cover("L8gWEgAAQBAJ")),
    dict(id="b6", title="몽실 언니 (큰글자도서)", author="권정생", publisher="창비", isbn="9788936477721", pages=300,
         category="동화", child="", status="읽을 예정", lastPage=0, cover=""),
    dict(id="b7", title="책을 읽는 아이", author="", publisher="", isbn="", pages=200, category="그림책",
         child="", status="읽는 중", lastPage=30, cover=""),
    dict(id="b8", title="잠언 한 장 쓰기", author="", publisher="", isbn="", pages=0, category="교육", child="k2",
         status="완독", lastPage=0, finished=add(-9), cover=""),
    dict(id="b9", title="초등 국어가 실력입니다", author="민성원", publisher="다산북스", isbn="9791130677064", pages=474,
         category="교육", child="k1", status="완독", lastPage=474, finished=add(-3), cover=cover("HYXZEQAAQBAJ")),
]
for b in BOOKS:
    b.setdefault("u", MS)
    b["u"] = MS + BOOKS.index(b)
    b["chapters"] = 0
    b["lastChapter"] = 0
    b["memo"] = ""
    b["courseId"] = ""
    b["started"] = add(-14) if b["status"] != "읽을 예정" else ""
    b["finished"] = b.get("finished", "")
    b["finishNote"] = ""
    b["reviewNote"] = ""
    b["plan"] = {"mode": "pages", "start": add(-14), "goal": add(10), "perDay": 15, "days": [1, 2, 3, 4, 5]} if b["status"] == "읽는 중" else None

state = {
    "v": 3, "school": "마음자람홈스쿨", "term": "2026 2학기", "days": [1, 2, 3, 4, 5],
    "kids": [{"id": "k1", "u": MS, "name": "하민", "grade": "초등 6학년", "photo": ""},
             {"id": "k2", "u": MS, "name": "지우", "grade": "초등 4학년", "photo": ""}],
    "courses": [], "tasks": [], "events": [], "notes": [], "requests": [], "breaks": [],
    "books": BOOKS, "pin": {"on": False, "hash": ""}, "tombstones": {}, "stamp": MS,
}
ui = {"code": "", "rev": 0, "role": "parent", "studentId": "", "localOnly": True, "device": "parent",
      "tab": 0, "page": "", "day": D.isoformat(), "view": "week", "layout": "calendar", "filter": "",
      "subject": "", "place": "", "phase": "진행 중", "bkChild": "", "bkStatus": "전체", "bkQuery": "",
      "sync": "off", "at": 0}

shots = []


def snap(page, name, full=False):
    page.evaluate("document.getElementById('toast').hidden = true")
    page.wait_for_timeout(150)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path, full_page=full)
    shots.append(os.path.relpath(path, HERE))


with sync_playwright() as p:
    br = p.chromium.launch()
    for w, h, tag in [(375, 812, "iphone"), (768, 1024, "ipad")]:
        ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True)
        ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(
            {"mj-v3-data": json.dumps(state, ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}))
        page = ctx.new_page()
        page.goto(BASE, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(900)
        snap(page, f"books-home-many-{tag}")
        page.evaluate("ACTIONS.openBooks()")
        page.wait_for_timeout(1500)
        m = page.evaluate("""({overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            cols: getComputedStyle(document.querySelector('.shelf-grid')).gridTemplateColumns.split(' ').length,
            cards: document.querySelectorAll('.shelf-grid .bk').length,
            covers: Array.from(document.querySelectorAll('.bk-cover .bk-img')).map(i => i.naturalWidth)})""")
        print(tag, m)
        snap(page, f"books-shelf-many-{tag}")
        snap(page, f"books-shelf-many-{tag}-full", full=True)
        page.evaluate("ACTIONS.bookDetail('b1')")
        page.wait_for_timeout(600)
        snap(page, f"books-detail-many-{tag}")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(300)
        ctx.close()
    br.close()
print("shots:", shots)
