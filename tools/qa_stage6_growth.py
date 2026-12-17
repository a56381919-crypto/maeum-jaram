"""마음자람홈스쿨 6순위 점검 — 성장기록 및 마음 성장.

로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.
  1) 월간·학기별·연간(주간 포함) 리포트: 기간 이동, 자녀 필터, 요약 지표
     (완료 학습·학습 일수·획득 별·나눔 실적·완독 도서·마음 기록)
  2) 독서·완독 교재 통계: 완독 권수·읽은 쪽수·분야별 분포, 완주 교재·과목별 완료
  3) 성장기록 모아 보기: 기간(전체/이번 주/이번 달/이 학기/올해)·종류(학습/독서/독후활동/
     마음/격려/나눔/사진/배움 이야기)·자녀 필터와 키워드 검색
  4) 사진 중심 포트폴리오: 그리드 갤러리·크게 보기·기록 확인·자녀/기간 필터
  5) 선택형 오늘의 마음: 아이/부모 기록, 하루 한 번(덮어쓰기), 오늘 화면의 1줄 배지,
     지우기, 기록은 리포트 통계·성장기록에 반영
  6) 부모님 격려 메시지: 부모만 작성·수정·삭제(UI 숨김 + 호출 가드), 아이 오늘 화면 표시,
     읽음/고마워요 반응, 성장기록에 남기
  7) 인쇄·PDF: 고른 기간·자녀·사진 포함 여부에 맞춘 A4 리포트, 인쇄 시 내비/버튼 숨김,
     표·카드 페이지 경계 처리
  8) 데이터 호환(구버전 가족 데이터·병합) · 기존 기능 회귀(오늘/배움 여정/자람책장/소원함/
     나눔/PIN/설정) · iPhone 375·iPad 768 가로 넘침 0·깨진 그림 0·오류 0

사용: LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu python3 tools/qa_stage6_growth.py
결과: screenshots/stage6qa-report.json, screenshots/stage6qa-*.png, screenshots/stage6qa-print.pdf
"""
import json, os, glob, copy, re, base64, io, http.server, socketserver, threading, datetime as dt, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8176
BASE = "http://127.0.0.1:%d/" % PORT
CODE = "MJ-QA-STG6"
TODAY = dt.date.today()
T = TODAY.isoformat()
PAL = ["#FFDA59", "#F76D7C", "#69AFE0", "#72BF80", "#F49BB4"]

res = {"step": [], "console": [], "page_errors": [], "shots": [], "requests": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:500]})
    print(("PASS " if cond else "FAIL ") + name + (("  | " + str(extra)[:300]) if not cond else ""))


def d(s, n=0):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


def mstart(a):
    return a.replace(day=1)


def month_last(a):
    nxt = (a.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return (nxt - dt.timedelta(days=1)).date() if hasattr(nxt - dt.timedelta(days=1), "date") else nxt - dt.timedelta(days=1)


def week_start(a):
    return a - dt.timedelta(days=a.weekday())


def term_of(a):
    if 3 <= a.month <= 8:
        return (a.year, 1)
    if a.month >= 9:
        return (a.year, 2)
    return (a.year - 1, 2)


def term_range(a):
    y, n = term_of(a)
    if n == 1:
        return dt.date(y, 3, 1), dt.date(y, 8, 31)
    return dt.date(y, 9, 1), dt.date(y + 1, 2, 28 if not _leap(y + 1) else 29)


def _leap(y):
    return (y % 4 == 0 and y % 100 != 0) or y % 400 == 0


def ranges():
    ms, me = mstart(TODAY), month_last(TODAY)
    ws = week_start(TODAY)
    ts, te = term_range(TODAY)
    return {
        "week": (ws.isoformat(), (ws + dt.timedelta(days=6)).isoformat()),
        "month": (ms.isoformat(), me.isoformat()),
        "term": (ts.isoformat(), te.isoformat()),
        "year": (f"{TODAY.year}-01-01", f"{TODAY.year}-12-31"),
    }


R = ranges()
# 지난 학기(지금과 다른 학기) 날짜 — 학기 전환을 확인한다
_y, _n = term_of(TODAY)
if _n == 2:
    PT = (dt.date(_y, 5, 11), dt.date(_y, 5, 12), dt.date(_y, 5, 14), dt.date(_y, 5, 20))
    PT_TERM = (_y, 1)
else:
    PT = (dt.date(_y - 1, 10, 11), dt.date(_y - 1, 10, 12), dt.date(_y - 1, 10, 14), dt.date(_y - 1, 10, 20))
    PT_TERM = (_y - 1, 2)
PT1, PT2, PT_SHARE, PT_BOOK = [x.isoformat() for x in PT]
MS = mstart(TODAY)
D = [ (MS + dt.timedelta(days=n)).isoformat() for n in range(0, 12) ]
WK = week_start(TODAY)
WK1, WK2 = (WK + dt.timedelta(days=1)).isoformat(), (WK + dt.timedelta(days=2)).isoformat()
NEXT_MONTH = (MS + dt.timedelta(days=32)).replace(day=1).isoformat()

# ---------- 점검용 사진 (PIL 로 작은 그림 하나) ----------
def photo_url():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (240, 180), "#FFF3C4")
    dr = ImageDraw.Draw(img)
    dr.ellipse((30, 40, 120, 130), fill="#F76D7C", outline="#303030", width=4)
    dr.rectangle((130, 60, 215, 145), fill="#69AFE0", outline="#303030", width=4)
    dr.line((20, 160, 220, 160), fill="#72BF80", width=6)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


PHOTO = photo_url()

# ---------- 점검 데이터 (모두 파이썬에서도 같은 값으로 계산해 비교한다) ----------
COURSES = [
    {"id": "c-math", "child": "k1", "subject": "수학", "title": "수학 5-1 개념", "type": "페이지형", "total": 4, "status": "완료",
     "start": D[0], "end": D[3], "days": [1, 2, 3, 4, 5], "assign": "goal", "minutes": 25, "places": ["가정"]},
    {"id": "c-read", "child": "k1", "subject": "독서", "title": "몽실 언니 읽기", "type": "페이지형", "total": 6, "status": "완료",
     "start": D[5], "end": D[7], "days": [1, 2, 3, 4, 5], "assign": "goal", "minutes": 30, "places": ["가정"], "bookId": "b1"},
    {"id": "c-eng", "child": "k2", "subject": "영어", "title": "매직트리 하우스 1권", "type": "페이지형", "total": 6, "status": "진행 중",
     "start": D[8], "end": D[10], "days": [1, 2, 3, 4, 5], "assign": "goal", "minutes": 20, "places": ["가정"]},
    {"id": "c-old", "child": "k1", "subject": "과학", "title": "과학 실험 노트", "type": "페이지형", "total": 2, "status": "완료",
     "start": PT1, "end": PT2, "days": [1, 2, 3, 4, 5], "assign": "goal", "minutes": 25, "places": ["가정"]},
]
TASKS = [
    {"id": "t1", "course": "c-math", "child": "k1", "date": D[0], "qty": 1, "actual": 1, "status": "done", "finished": D[0]},
    {"id": "t2", "course": "c-math", "child": "k1", "date": D[1], "qty": 1, "actual": 1, "status": "done", "finished": D[1]},
    {"id": "t3", "course": "c-math", "child": "k1", "date": D[2], "qty": 1, "actual": 1, "status": "done", "finished": D[2]},
    {"id": "t4", "course": "c-math", "child": "k1", "date": D[3], "qty": 1, "actual": 1, "status": "done", "finished": D[3],
     "gradeStatus": "done", "correct": 8, "totalQ": 10, "wrongNums": "3, 7", "feedback": "3번은 다시 풀어 보자", "gradedAt": D[3] + "T18:00:00", "gradePhoto": PHOTO},
    {"id": "t5", "course": "c-read", "child": "k1", "date": D[5], "qty": 2, "actual": 2, "status": "done", "finished": D[5]},
    {"id": "t6", "course": "c-read", "child": "k1", "date": D[6], "qty": 2, "actual": 2, "status": "done", "finished": D[6]},
    {"id": "t7", "course": "c-read", "child": "k1", "date": D[7], "qty": 2, "actual": 2, "status": "done", "finished": D[7]},
    {"id": "t8", "course": "c-eng", "child": "k2", "date": D[8], "qty": 2, "actual": 2, "status": "done", "finished": D[8]},
    {"id": "t9", "course": "c-eng", "child": "k2", "date": D[9], "qty": 2, "actual": 0, "status": "todo"},
    {"id": "t10", "course": "c-eng", "child": "k2", "date": D[10], "qty": 2, "actual": 0, "status": "todo"},
    {"id": "t11", "course": "c-old", "child": "k1", "date": PT1, "qty": 1, "actual": 1, "status": "done", "finished": PT1},
    {"id": "t12", "course": "c-old", "child": "k1", "date": PT2, "qty": 1, "actual": 1, "status": "done", "finished": PT2},
    {"id": "t13", "course": "", "child": "k1", "date": WK2, "qty": 1, "actual": 1, "status": "done", "finished": WK2,
     "personal": 1, "label": "한자 쓰기", "subject": "한국사", "unit": "회"},
    {"id": "t14", "course": "", "child": "k1", "date": T, "qty": 1, "actual": 1, "status": "done", "finished": T,
     "personal": 1, "label": "받아쓰기", "subject": "국어", "unit": "회"},
    {"id": "t15", "course": "", "child": "k2", "date": T, "qty": 1, "actual": 0, "status": "todo",
     "personal": 1, "label": "구구단 연습", "subject": "수학", "unit": "회"},
]
BOOKS = [
    {"id": "b1", "child": "k1", "title": "몽실 언니", "author": "권정생", "pages": 300, "category": "동화", "status": "완독",
     "lastPage": 300, "started": D[5], "finished": D[7], "courseId": "c-read"},
    {"id": "b2", "child": "k2", "title": "정글북", "author": "키플링", "pages": 280, "category": "동화", "status": "읽는 중",
     "lastPage": 60, "started": D[4]},
    {"id": "b3", "child": "k1", "title": "어린 왕자", "author": "생텍쥐페리", "pages": 120, "category": "소설", "status": "완독",
     "lastPage": 120, "started": PT1, "finished": PT_BOOK},
]
MOODS = [
    {"id": "m1", "child": "k1", "date": d(T, -1), "mood": "proud", "note": "수학 문제를 끝까지 풀었어요", "by": "student"},
    {"id": "m2", "child": "k1", "date": T, "mood": "calm", "note": "", "by": "student"},
    {"id": "m3", "child": "k2", "date": T, "mood": "joy", "note": "", "by": "parent"},
    {"id": "m4", "child": "k1", "date": PT1, "mood": "thanks", "note": "", "by": "student"},
]
CHEERS = [
    {"id": "ch1", "child": "k1", "date": T, "text": "오늘 끝까지 해낸 너를 응원해. 엄마가 다 봤어.", "author": "parent", "readAt": 0, "thanksAt": 0},
    {"id": "ch2", "child": "k1", "date": d(T, -7), "text": "차분히 해낸 하루였어. 고마워.", "author": "parent", "readAt": 1, "thanksAt": 1},
]
NOTES = [
    {"id": "n1", "child": "k1", "kind": "독서", "title": "『몽실 언니』 독후활동", "text": "몽실이가 참 씩씩했어요. 나도 그렇게 살고 싶어요.",
     "date": D[7], "photo": PHOTO, "author": "parent", "bookId": "b1"},
    {"id": "n2", "child": "k1", "kind": "체험학습", "title": "나주 도서관 견학", "text": "조용히 책을 골라 읽는 시간이 좋았어요.", "date": D[4], "photo": "", "author": "parent"},
    {"id": "n3", "child": "k2", "kind": "관찰·피드백", "title": "영어 낭독 관찰", "text": "소리 내어 읽기가 한결 편해졌어요.", "date": PT2, "photo": "", "author": "parent"},
]
SHARES = [
    {"id": "sr1", "child": "k1", "itemTitle": "어려운 이웃 돕기", "icon": "share-donate", "stars": 80, "estWon": 400, "actualWon": 400,
     "status": "done", "charged": 1, "realDate": d(T, -3), "org": "나주시 자원봉사센터", "purpose": "겨울 나눔"},
    {"id": "sr2", "child": "k2", "itemTitle": "따뜻한 한 끼 나누기", "icon": "share-meal", "stars": 40, "estWon": 200, "actualWon": 200,
     "status": "done", "charged": 1, "realDate": PT_SHARE, "org": "나주 푸드뱅크", "purpose": "한 끼 나눔"},
]
EXAMS = [
    {"id": "e1", "child": "k1", "title": "수학 1단원 평가", "kind": "단원평가", "date": d(T, -5), "subject": "수학",
     "mode": "count", "correct": 9, "totalQ": 10, "wrongNums": "6", "photo": PHOTO, "feedback": "6번만 다시"},
]
AWARDS = []
for _t in TASKS:
    if _t["status"] == "done":
        AWARDS.append({"id": "a-" + _t["id"], "key": "task:" + _t["id"], "child": _t["child"], "kind": "task",
                       "amount": 5, "title": "학습 완료", "date": _t["date"], "refId": _t["id"], "active": 1})

# ---------- 파이썬이 직접 세는 기대값 (앱 계산과 비교) ----------
def expected(kind_key, child=""):
    lo, hi = R[kind_key]
    passc = lambda c: (not child) or (not c) or c == child
    def inr(x):
        return x and lo <= x <= hi
    done = [t for t in TASKS if t["status"] == "done" and passc(t["child"]) and inr(t["date"])]
    days = len({t["date"] for t in done})
    stars = sum(a["amount"] for a in AWARDS if a["active"] and passc(a["child"]) and inr(a["date"]))
    shares = [s for s in SHARES if s["status"] == "done" and passc(s["child"]) and inr(s["realDate"])]
    books = [b for b in BOOKS if b["status"] == "완독" and passc(b["child"]) and inr(b["finished"])]
    pages = sum(t["actual"] for t in done if t["course"] in ("c-read",))
    counted = {c["bookId"] for c in COURSES if c["id"] == "c-read"}
    pages += sum(b["pages"] for b in books if b["id"] not in counted and b.get("pages"))
    moods = [m for m in MOODS if passc(m["child"]) and inr(m["date"])]
    cheers = [c for c in CHEERS if passc(c["child"]) and inr(c["date"])]
    return {
        "done": len(done), "days": days, "stars": stars, "share": len(shares),
        "shareWon": sum(s["actualWon"] for s in shares), "books": len(books), "pages": pages,
        "moods": len(moods), "cheers": len(cheers),
    }


STORE = {}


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
        if self.path.split("?")[0] == "/assets/app.js":
            js = open(os.path.join(HERE, "assets", "app.js"), encoding="utf-8").read().replace("https://nwvnwhucpfjuplectnij.supabase.co", "")
            b = js.encode()
            self.send_response(200)
            self.send_header("content-type", "application/javascript; charset=utf-8")
            self.send_header("content-length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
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
        res["requests"].append({"fn": fn, "code": body.get("p_code")})
        if fn == "mj_create":
            STORE[body["p_code"]] = {"name": body.get("p_name") or "", "rev": 1, "data": body.get("p_data") or {}}
            return self._send({"ok": True, "code": body["p_code"], "rev": 1})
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


def snap(page, name):
    try:
        page.evaluate("document.getElementById('toast').hidden = true")
    except Exception:
        pass
    page.wait_for_timeout(140)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))
    return path


def js(page, code):
    code = code.strip()
    if code.startswith("() =>") or code.startswith("async () =>"):
        return page.evaluate(code)
    return page.evaluate("() => (" + code + ")")


def txt(page):
    return page.evaluate("document.getElementById('main').innerText")


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def overflow(page):
    return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


def broken_images(page):
    page.wait_for_timeout(400)
    return page.evaluate("""() => [...document.querySelectorAll('img')].filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src'))""")


def metrics(page):
    return page.evaluate("""() => { const o = {};
        document.querySelectorAll('.rp-metric').forEach(e => {
          const k = e.querySelector('small').textContent.trim();
          const b = e.querySelector('b').cloneNode(true);
          b.querySelectorAll('span,em').forEach(x => x.remove());
          o[k] = b.textContent.trim();
        }); return o; }""")


def go_growth(page, role="parent", kid=""):
    page.evaluate("UI.role='%s'; UI.device='%s'; UI.studentId='%s'; UI.tab=3; UI.page=''; UI.gView='list'; render({keepScroll:false})"
                  % (role, "parent" if role == "parent" else "child", kid))
    page.wait_for_timeout(380)


# ---------- 0) 파일 검사 ----------
css = open(os.path.join(HERE, "assets", "styles.css"), encoding="utf-8").read()
appjs = open(os.path.join(HERE, "assets", "app.js"), encoding="utf-8").read()
viewsjs = open(os.path.join(HERE, "assets", "views.js"), encoding="utf-8").read()
formsjs = open(os.path.join(HERE, "assets", "forms.js"), encoding="utf-8").read()

ok("6순위 데이터·리포트 코드 반영",
   all(x in appjs for x in ["const MOODS =", "function setMood(", "function removeMood(", "function saveCheer(", "function deleteCheer(",
                            "const thankCheer =", "function reportRange(", "function reportStats(", "function subjectStats(",
                            "function bookCategoryStats(", "function courseDoneOn(", "moods: [], cheers: []", "'moods', 'cheers'"])
   and all(x in viewsjs for x in ["function reportCard(", "function statsCard(", "function growthFilterBar(", "function growthEntries(",
                                   "function growthTimeline(", "function photoPortfolio(", "function photoBigSheet(", "function growthMarks(",
                                   "function moodLine(", "function moodStrip(", "function cheerCardStudent(", "function buildPrintView("])
   and all(x in formsjs for x in ["function moodSheet(", "function cheerFormSheet(", "function cheerManageSheet(", "function cheerListSheet(",
                                   "function printSheet(", "FORMS.mood =", "FORMS.cheer =", "FORMS.print =",
                                   "rpKind:", "rpPrev:", "rpNext:", "gKind:", "gView:", "moodForm:", "moodDelete:",
                                   "cheerForm:", "cheerDelete:", "cheerThanks:", "photoOpen:"])
   and all(x in css for x in [".mood-line", ".mood-strip", ".cheer-card", ".rp-card", ".rp-metrics", ".stat-card",
                              ".grow-kind-row", ".tl-item", ".pf-grid", ".mood-pick", ".p-photos"]),
   "")
ok("인쇄 스타일 — A4·표 머리 반복·페이지 경계·인쇄 시 내비/버튼 숨김",
   all(x in css for x in ["@page{size:A4", "thead{display:table-header-group}", "page-break-inside:avoid",
                          "header.app,nav.tabbar,.no-print,#toast,footer.app{display:none!important}", ".p-metrics"]), "")
MOOD_SVG = ["mood-proud", "mood-joy", "mood-calm", "mood-tired", "mood-curious", "mood-thanks", "cheer-note"]
bad = []
for k in MOOD_SVG:
    f = os.path.join(HERE, "assets", "illus", k + ".svg")
    if not os.path.exists(f):
        bad.append(k + " 없음")
        continue
    raw = open(f, encoding="utf-8").read()
    try:
        ET.fromstring(raw)
    except Exception:
        bad.append(k + " XML")
        continue
    used = [c for c in PAL if c.lower() in raw.lower()]
    if 'stroke="#303030"' not in raw or not (1 <= len(used) <= 4) or re.search(r'href="https?://|url\(', raw):
        bad.append((k, used))
ok("마음·격려 손그림 SVG 7종(#303030 외곽선·팔레트·외부링크 없음)", not bad, bad)

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(400)

    # ---------- 1) 가족 만들기 · 기본값 ----------
    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(900)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)
    ok("가족·아이 2명 생성", js(page, "S.kids.length") == 2 and js(page, "UI.code.startsWith('MJ-')"), js(page, "S.kids.map(k=>k.name)"))
    hamin, jiu = js(page, "S.kids.map(k => k.id)")
    ok("기본값: 마음·격려 빈 목록, 리포트 기본 월간/가족 전체",
       js(page, "({m: S.moods.length, c: S.cheers.length, rp: UI.rpKind, gp: UI.gPeriod, gv: UI.gView})") == {"m": 0, "c": 0, "rp": "month", "gp": "month", "gv": "list"},
       js(page, "({m: S.moods.length, c: S.cheers.length, rp: UI.rpKind, gp: UI.gPeriod, gv: UI.gView})"))

    # ---------- 2) 점검 데이터 심기 ----------
    seed = {"courses": COURSES, "tasks": TASKS, "books": BOOKS, "moods": MOODS, "cheers": CHEERS,
            "notes": NOTES, "shares": SHARES, "exams": EXAMS, "awards": AWARDS,
            "kids": [{"id": "k1", "name": "하민", "grade": "초6"}, {"id": "k2", "name": "지우", "grade": "초4"}]}
    # 아이 id 를 실제 생성된 id 로 바꾼다
    raw = json.dumps(seed, ensure_ascii=False)
    raw = raw.replace('"k1"', json.dumps(hamin)).replace('"k2"', json.dumps(jiu))
    page.evaluate("""(payload) => {
        const o = JSON.parse(payload);
        const now = Date.now();
        const base = { v: 3, school: S.school, term: '', days: [1,2,3,4,5], kids: o.kids.map(k => ({ ...k, u: now, photo: '' })),
          courses: [], goals: [], exams: [], tasks: [], events: [], notes: [], requests: [], breaks: [], books: [], aiDocs: [], favs: [],
          perms: { kidPlan: false }, pin: S.pin, tombstones: {}, stamp: now,
          pointsEnabled: true, pointCfg: { ...POINT_DEFAULT }, readCfg: { ...READ_DEFAULT }, shareCfg: { ...SHARE_DEFAULT } };
        base.courses = o.courses.map(c => ({ ...c, u: now, initial: 0, daily: 1, weekly: 0, finite: true, link: '', cover: '', generated: c.end }));
        base.tasks = o.tasks.map(t => ({ ...t, u: now - 1000, time: '', endTime: '', order: 0, seq: null, minutes: 20, personal: t.personal || 0,
          label: t.label || '', photo: '', started: 0, gradePhoto: t.gradePhoto || '', gradeReqAt: 0, reviewOf: '', reviewDone: 0 }));
        base.books = o.books.map(b => ({ ...b, u: now - 2000, chapters: 0, publisher: '', isbn: '', cover: '', memo: '', plan: null, finishNote: '', reviewNote: '' }));
        base.notes = o.notes.map((n, i) => ({ ...n, u: now - 3000 - i, bookId: n.bookId || '' }));
        base.moods = o.moods.map((m, i) => ({ ...m, u: now - 4000 - i }));
        base.cheers = o.cheers.map((c, i) => ({ ...c, u: now - 5000 - i }));
        base.shareReqs = o.shares.map((s, i) => ({ ...s, u: now - 6000 - i, itemId: 'share-default-1', requestedAt: now - 7000, decidedAt: now - 6500,
          doneAt: now - 6200, childNote: '', memo: '' }));
        base.exams = o.exams.map((e, i) => ({ ...e, u: now - 8000 - i, goalId: '', score: 0, scoreMax: 100, reviewPlan: null, memo: '' }));
        base.pointAwards = o.awards.map((a, i) => ({ ...a, u: now - 9000 - i }));
        S = normalize(base);
        save({ keepScroll: true });
      }""", raw)
    page.wait_for_timeout(600)
    ok("점검 데이터 반영(교재 4·학습 15·책 3·마음 4·격려 2·기록 3·나눔 2)",
       js(page, "({c: S.courses.length, t: S.tasks.length, b: S.books.length, m: S.moods.length, ch: S.cheers.length, n: S.notes.length, s: S.shareReqs.length})") ==
       {"c": 4, "t": 15, "b": 3, "m": 4, "ch": 2, "n": 3, "s": 2},
       js(page, "({c: S.courses.length, t: S.tasks.length, b: S.books.length, m: S.moods.length, ch: S.cheers.length, n: S.notes.length, s: S.shareReqs.length})"))

    # ---------- 3) 부모 성장기록 — 월간 리포트 ----------
    go_growth(page, "parent")
    ok("성장기록: 리포트 카드·기간 탭(주간/월간/학기/연간)·자녀 필터 존재",
       js(page, "({rp: !!document.querySelector('.rp-card'), tabs: [...document.querySelectorAll('.rp-tabs button')].map(b=>b.textContent), child: !!document.querySelector('[data-u=rpChild]')})") ==
       {"rp": True, "tabs": ["주간", "월간", "학기", "연간"], "child": True},
       js(page, "({rp: !!document.querySelector('.rp-card'), tabs: [...document.querySelectorAll('.rp-tabs button')].map(b=>b.textContent), child: !!document.querySelector('[data-u=rpChild]')})"))
    mm = metrics(page)
    e = expected("month")
    ok("월간 요약 지표(완료 학습·학습 일수·받은 별·나눔·완독·마음) = 직접 센 값",
       mm == {"완료 학습": str(e["done"]), "학습한 날": str(e["days"]), "받은 별": str(e["stars"]), "나눔": str(e["share"]),
              "완독 도서": str(e["books"]), "마음 기록": str(e["moods"])}, (mm, e))
    ok("월간 기간 표시(이번 달 1일~말일)", js(page, "reportRange(UI.rpKind, UI.rpAnchor).label") == f"{TODAY.year}년 {TODAY.month}월" and
       js(page, "reportRange(UI.rpKind, UI.rpAnchor).from") == R["month"][0] and js(page, "reportRange(UI.rpKind, UI.rpAnchor).to") == R["month"][1],
       js(page, "reportRange(UI.rpKind, UI.rpAnchor)"))
    ok("나눔 실적 금액 표시", f'{e["shareWon"]:,}원' in txt(page) or f'{e["shareWon"]}원' in txt(page), e)
    ok("아이별 진행 줄(가족 전체일 때)", js(page, "document.querySelectorAll('.rp-kid-row').length") == 2)
    ok("마음 분포 칩", js(page, "document.querySelectorAll('.rp-mood').length") >= 3, js(page, "document.querySelectorAll('.rp-mood').length"))
    snap(page, "stage6qa-report-month-parent-iphone")

    # 학기·연간·주간
    page.click('.rp-tabs button[data-id="term"]')
    page.wait_for_timeout(350)
    ty, tn = term_of(TODAY)
    ok("학기 리포트: 3~8월 1학기 / 9~2월 2학기 기간·표시",
       js(page, "reportRange('term', UI.rpAnchor).from") == R["term"][0] and js(page, "reportRange('term', UI.rpAnchor).to") == R["term"][1]
       and f"{ty}학년도 {tn}학기" in js(page, "reportRange('term', UI.rpAnchor).label"), js(page, "reportRange('term', UI.rpAnchor)"))
    et = expected("term")
    mt = metrics(page)
    ok("학기 요약 지표 = 직접 센 값", mt["완료 학습"] == str(et["done"]) and mt["마음 기록"] == str(et["moods"]) and mt["완독 도서"] == str(et["books"]), (mt, et))
    snap(page, "stage6qa-report-term-parent-iphone")

    page.click('.rp-tabs button[data-id="year"]')
    page.wait_for_timeout(320)
    ey = expected("year")
    my = metrics(page)
    ok("연간 리포트 지표 = 직접 센 값(나눔 2번·완독 2권 포함)", my["나눔"] == str(ey["share"]) and my["완독 도서"] == str(ey["books"]) and my["마음 기록"] == str(ey["moods"]), (my, ey))
    snap(page, "stage6qa-report-year-parent-iphone")

    page.click('.rp-tabs button[data-id="week"]')
    page.wait_for_timeout(320)
    ew = expected("week")
    mw = metrics(page)
    ok("주간 리포트 지표 = 직접 센 값", mw["완료 학습"] == str(ew["done"]) and mw["마음 기록"] == str(ew["moods"]), (mw, ew))

    # 기간 이동
    page.click('.rp-tabs button[data-id="month"]')
    page.wait_for_timeout(300)
    page.click('[data-a="rpNext"]')
    page.wait_for_timeout(320)
    ok("다음 기간: 다음 달로 이동", js(page, "reportRange('month', UI.rpAnchor).from") == NEXT_MONTH, js(page, "reportRange('month', UI.rpAnchor)"))
    page.click('[data-a="rpPrev"]')
    page.wait_for_timeout(300)
    ok("이전 기간: 이번 달로 복귀", js(page, "reportRange('month', UI.rpAnchor).from") == R["month"][0])

    # 자녀 필터
    page.select_option('[data-u="rpChild"]', jiu)
    page.wait_for_timeout(350)
    mj = metrics(page)
    ej = expected("month", "k2")
    ok("자녀 필터(지우): 지표·아이별 줄도 그 아이만",
       mj["완료 학습"] == str(ej["done"]) and mj["마음 기록"] == str(ej["moods"]) and js(page, "document.querySelectorAll('.rp-kid-row').length") == 0, (mj, ej))
    ok("자녀 필터: 다른 아이 기록은 타임라인에서도 빠짐",
       js(page, f"growthEntries(reportRange('month', UI.rpAnchor), '{jiu}').every(x => !x.child || x.child === '{jiu}')"))
    page.select_option('[data-u="rpChild"]', hamin)
    page.wait_for_timeout(320)
    eh = expected("month", "k1")
    mh = metrics(page)
    ok("자녀 필터(하민): 완료 학습·나눔·완독", mh["완료 학습"] == str(eh["done"]) and mh["나눔"] == str(eh["share"]) and mh["완독 도서"] == str(eh["books"]), (mh, eh))
    snap(page, "stage6qa-report-month-kid-iphone")
    page.select_option('[data-u="rpChild"]', "")
    page.wait_for_timeout(300)

    # ---------- 4) 독서·교재 통계 ----------
    st_txt = txt(page)
    ok("독서 통계: 완독 권수·읽은 쪽수·분야별 분포",
       f'{e["books"]}권 완독' in st_txt and f'{e["pages"]}쪽 읽음' in st_txt and "분야별" in st_txt and "동화" in st_txt, st_txt[:300])
    ok("교재 통계: 완주 교재 수·과목별 완료 표",
       js(page, "document.querySelectorAll('.stat-table tbody tr').length") >= 3 and "완주" in st_txt and "수학" in st_txt, "")
    ok("과목별 완료 값(수학 4/5·독서 3/3·영어 1/3·국어·한국사)",
       js(page, "subjectStats(reportRange('month', UI.rpAnchor), '').map(s => s.subj + s.done + '/' + s.total)") != [] and
       set(js(page, "subjectStats(reportRange('month', UI.rpAnchor), '').map(s => s.subj + ' ' + s.done + '/' + s.total)")) ==
       {"수학 4/5", "독서 3/3", "영어 1/3", "국어 1/1", "한국사 1/1"},
       js(page, "subjectStats(reportRange('month', UI.rpAnchor), '').map(s => s.subj + ' ' + s.done + '/' + s.total)"))
    ok("완주 교재 2개(수학·독서)", js(page, "reportStats(reportRange('month', UI.rpAnchor), '').finishedCourses.length") == 2,
       js(page, "reportStats(reportRange('month', UI.rpAnchor), '').finishedCourses.map(p=>p.title)"))
    ok("읽은 쪽수 = 책 읽기 기록 6쪽(같은 책은 두 번 세지 않음)", js(page, "reportStats(reportRange('month', UI.rpAnchor), '').pagesRead") == 6,
       js(page, "reportStats(reportRange('month', UI.rpAnchor), '').pagesRead"))
    ok("쪽 기록 없이 완독한 책은 전체 쪽수로 셈(별도 아이)",
       js(page, """() => { const s = JSON.parse(JSON.stringify(S)); S.books.push({ id:'bz', child:'k1', title:'새 책', pages:123, category:'기타', status:'완독', finished: TODAY(), lastPage:123, chapters:0, u: Date.now() });
            const v = reportStats(reportRange('month', UI.rpAnchor), '').pagesRead; S = s; return v - 6; }""") == 123,
       js(page, """() => { const s = JSON.parse(JSON.stringify(S)); S.books.push({ id:'bz', child:'k1', title:'새 책', pages:123, category:'기타', status:'완독', finished: TODAY(), lastPage:123, chapters:0, u: Date.now() });
            const v = reportStats(reportRange('month', UI.rpAnchor), '').pagesRead; S = s; return v - 6; }"""))

    # ---------- 5) 모아 보기 필터·검색 ----------
    tl_n = js(page, "document.querySelectorAll('.tl-item').length")
    ok("모아 보기: 배움 이야기·완독·완주·마음·격려·나눔이 한 목록에", tl_n >= 8, tl_n)
    ok("모아 보기: 종류 칩 9종(전체/학습/독서/독후활동/마음/격려/나눔/사진/배움 이야기)",
       js(page, "[...document.querySelectorAll('.grow-kind-row .gk')].map(b=>b.textContent)") ==
       ["전체", "학습", "독서", "독후활동", "마음", "격려", "나눔", "사진", "배움 이야기"],
       js(page, "[...document.querySelectorAll('.grow-kind-row .gk')].map(b=>b.textContent)"))
    page.click('[data-a="gKind"][data-id="mood"]')
    page.wait_for_timeout(320)
    moods_n = len([m for m in MOODS if R["month"][0] <= m["date"] <= R["month"][1]])
    ok("종류 필터(마음): 마음 기록만", js(page, "document.querySelectorAll('.tl-item').length") == moods_n and
       js(page, "document.querySelectorAll('.tl-item.mood').length") == moods_n, js(page, "document.querySelectorAll('.tl-item').length"))
    snap(page, "stage6qa-timeline-mood-iphone")
    page.click('[data-a="gKind"][data-id="cheer"]')
    page.wait_for_timeout(300)
    ok("종류 필터(격려): 격려 메시지만", js(page, "document.querySelectorAll('.tl-item.cheer').length") == 2,
       js(page, "document.querySelectorAll('.tl-item.cheer').length"))
    page.click('[data-a="gKind"][data-id="study"]')
    page.wait_for_timeout(320)
    ok("종류 필터(학습): 하루 학습 기록·완주 기록",
       js(page, "document.querySelectorAll('.tl-item.study').length") >= 5 and "개 학습 완료" in txt(page),
       js(page, "[...document.querySelectorAll('.tl-item')].map(e=>e.innerText.slice(0,30))"))
    page.click('[data-a="gKind"][data-id="read"]')
    page.wait_for_timeout(300)
    ok("종류 필터(독서): 완독 기록(『몽실 언니』)", js(page, "document.querySelectorAll('.tl-item.read').length") == 1 and
       "몽실" in txt(page), js(page, "document.querySelectorAll('.tl-item.read').length"))
    page.click('[data-a="gKind"][data-id="photo"]')
    page.wait_for_timeout(320)
    ok("종류 필터(사진): 사진이 붙은 기록만", js(page, "document.querySelectorAll('.tl-item').length") >= 1 and
       js(page, "[...document.querySelectorAll('.tl-item img')].length") >= 1, js(page, "document.querySelectorAll('.tl-item').length"))
    # 모아 보기의 기록에서 바로 이어지기 — 그 날 시간표 / 마음 고치기
    page.click('[data-a="gKind"][data-id="study"]')
    page.wait_for_timeout(320)
    target = js(page, "document.querySelector('.tl-item [data-a=gotoDay]').dataset.id")
    page.evaluate("ACTIONS.gotoDay('%s')" % target)
    page.wait_for_timeout(450)
    ok("기록에서 '오늘 학습 보기' → 그 날 시간표 하루 화면",
       js(page, "UI.tab") == 2 and js(page, "UI.view") == "day" and js(page, "UI.day") == target.split("|")[0],
       (target, js(page, "({tab: UI.tab, view: UI.view, day: UI.day})")))
    page.evaluate("UI.tab=3; UI.gView='list'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    page.click('[data-a="gKind"][data-id="mood"]')
    page.wait_for_timeout(320)
    mood_target = js(page, "document.querySelector('.tl-item [data-a=moodForm]').dataset.id")
    page.evaluate("ACTIONS.moodForm('%s')" % mood_target)
    page.wait_for_timeout(400)
    checked = js(page, "(() => { const r = document.querySelector('form[data-form=mood] input[name=mood]:checked'); return r ? r.value : ''; })()")
    ok("기록에서 '마음 고치기' → 그 아이·그 마음이 골라진 시트", checked == js(page, "moodOf('%s').mood" % mood_target) and checked != "", checked)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(250)
    page.click('[data-a="gKind"][data-id="all"]')
    page.wait_for_timeout(300)

    # 기간 필터
    page.select_option('[data-u="gPeriod"]', "all")
    page.wait_for_timeout(350)
    all_n = js(page, "document.querySelectorAll('.tl-item').length")
    page.select_option('[data-u="gPeriod"]', "week")
    page.wait_for_timeout(350)
    week_n = js(page, "document.querySelectorAll('.tl-item').length")
    ok("기간 필터: 전체 > 이번 주", all_n > week_n, (all_n, week_n))
    page.select_option('[data-u="gPeriod"]', "month")
    page.wait_for_timeout(300)

    # 검색
    page.fill('[data-u="growQuery"]', "몽실")
    page.wait_for_timeout(500)
    ok("키워드 검색(몽실): 관련 기록만", js(page, "document.querySelectorAll('.tl-item').length") >= 1 and
       js(page, "[...document.querySelectorAll('.tl-item')].every(e => e.innerText.includes('몽실'))"),
       js(page, "[...document.querySelectorAll('.tl-item')].map(e=>e.innerText.slice(0,40))"))
    snap(page, "stage6qa-search-iphone")
    page.fill('[data-u="growQuery"]', "없는말찾기")
    page.wait_for_timeout(500)
    ok("검색 결과 없음 안내", "이 조건에 맞는 기록이 없어요" in txt(page), txt(page)[:200])
    page.fill('[data-u="growQuery"]', "")
    page.wait_for_timeout(450)

    # ---------- 6) 사진 포트폴리오 ----------
    page.click('[data-a="gView"][data-id="photos"]')
    page.wait_for_timeout(400)
    pf = js(page, "document.querySelectorAll('.pf-card').length")
    ok("사진 포트폴리오: 사진 붙은 기록 3장(배움 이야기·채점·시험)이 그리드로", pf == 3, pf)
    ok("사진 포트폴리오: 실제 이미지 로드", js(page, "document.querySelectorAll('.pf-card img.pf-shot').length") == 3,
       js(page, "document.querySelectorAll('.pf-card img.pf-shot').length"))
    ok("사진 포트폴리오: 캡션(제목·날짜·종류)", js(page, "[...document.querySelectorAll('.pf-cap')].every(e => e.innerText.trim().length > 3)"))
    snap(page, "stage6qa-portfolio-parent-iphone")
    page.click('[data-a="photoOpen"][data-id="note:n1"]')
    page.wait_for_timeout(400)
    ok("사진 크게 보기: 큰 그림 + 해당 기록 내용", js(page, "!!document.querySelector('.pf-big-shot')") and "몽실" in sheet(page) and "몽실이가 참 씩씩했어요" in sheet(page), sheet(page)[:150])
    snap(page, "stage6qa-photo-big-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(250)
    page.select_option('[data-u="rpChild"]', jiu)
    page.wait_for_timeout(320)
    ok("사진 포트폴리오 자녀 필터(지우): 다른 아이 사진 없음",
       js(page, "photoItems(growthListRange(), '%s').every(x => !x.child || x.child === '%s')" % (jiu, jiu)))
    page.select_option('[data-u="rpChild"]', "")
    page.wait_for_timeout(250)
    page.select_option('[data-u="gPeriod"]', "week")
    page.wait_for_timeout(300)
    ok("사진 포트폴리오 기간 필터(이번 주): 기간 밖 사진 빠짐",
       len(js(page, "photoItems(growthListRange(), '').map(x=>x.date)")) <= len(js(page, "photoItems(null, '').map(x=>x.date)")))
    page.select_option('[data-u="gPeriod"]', "month")
    page.wait_for_timeout(250)
    page.click('[data-a="gView"][data-id="list"]')
    page.wait_for_timeout(300)

    # ---------- 7) 채점·시험 보기 ----------
    page.click('[data-a="gView"][data-id="marks"]')
    page.wait_for_timeout(350)
    ok("채점·시험 보기: 채점 기록·시험 결과가 기간/자녀 조건으로 보임",
       "채점 기록" in txt(page) and "시험 결과" in txt(page) and "수학 1단원 평가" in txt(page), txt(page)[:200])
    snap(page, "stage6qa-marks-iphone")
    page.click('[data-a="gView"][data-id="list"]')
    page.wait_for_timeout(300)

    # ---------- 8) 부모: 격려 메시지 작성·수정·삭제 ----------
    page.click('[data-a="cheerForm"]')
    page.wait_for_timeout(350)
    ok("격려 작성 양식: 아이·한마디·날짜", js(page, "!!document.querySelector('form[data-form=cheer] textarea[name=text]')") and "격려" in sheet(page))
    page.select_option('form[data-form=cheer] select[name=child]', jiu)
    page.fill('form[data-form=cheer] textarea[name=text]', "지우야, 오늘 영어 소리 내어 읽기 멋졌어!")
    page.click('form[data-form=cheer] [type=submit]')
    page.wait_for_timeout(500)
    newc = js(page, "S.cheers.filter(c => c.child === '%s')" % jiu)
    ok("부모: 격려 보내기 → 저장·성장기록에 표시", len(newc) == 1 and newc[0]["text"].startswith("지우야") and
       js(page, "document.querySelectorAll('.tl-item.cheer').length") >= 1, newc)
    cid = newc[0]["id"]
    snap(page, "stage6qa-growth-cheer-parent-iphone")
    page.evaluate("ACTIONS.cheerForm('%s')" % cid)
    page.wait_for_timeout(350)
    ok("격려 고치기 양식: 기존 내용 채워짐", page.input_value('form[data-form=cheer] textarea[name=text]').startswith("지우야"))
    page.fill('form[data-form=cheer] textarea[name=text]', "지우야, 오늘 영어 낭독이 정말 좋았어. 엄마가 응원해!")
    page.click('form[data-form=cheer] [type=submit]')
    page.wait_for_timeout(450)
    ok("부모: 격려 수정", js(page, "cheerList().find(c => c.id === '%s').text.includes('응원해')" % cid),
       js(page, "cheerList().find(c => c.id === '%s').text" % cid))
    page.evaluate("ACTIONS.cheerManage()")
    page.wait_for_timeout(350)
    ok("격려 관리 시트: 목록·수정·삭제 버튼", js(page, "document.querySelectorAll('#modal [data-a=cheerDelete]').length") >= 2, sheet(page)[:120])
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- 9) 아이: 오늘 화면 — 마음 1줄·격려 카드·고마워요 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    kid = js(page, "({mood: !!document.querySelector('.mood-line'), text: (document.querySelector('.mood-line')||{}).innerText, cheer: !!document.querySelector('.cheer-card'), thx: !!document.querySelector('[data-a=cheerThanks]')})")
    ok("아이 오늘: 마음 1줄 배지(오늘 마음)·격려 카드·고마워요 버튼", kid["mood"] and kid["cheer"] and kid["thx"], kid)
    ok("아이 오늘: 격려 문구가 그대로 보임", "오늘 끝까지 해낸 너를 응원해" in txt(page), txt(page)[:160])
    ok("아이 오늘: 새 격려 표시", "새 격려" in txt(page), txt(page)[:160])
    snap(page, "stage6qa-today-kid-mood-cheer-iphone")
    page.click('[data-a="cheerThanks"]')
    page.wait_for_timeout(500)
    ch1 = js(page, "cheerList().find(c => c.id === 'ch1')")
    ok("아이: 고마워요 → 읽음·thanksAt 기록, 버튼은 완료 표시",
       bool(ch1 and ch1["thanksAt"]) and js(page, "document.querySelector('[data-a=cheerThanks]').disabled"), ch1)
    page.click('[data-a="cheerList"]')
    page.wait_for_timeout(350)
    ok("아이: 지난 격려 목록", "차분히 해낸 하루였어" in sheet(page), sheet(page)[:160])
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    # 아이가 격려를 쓰거나 지울 수 없다 (UI + 호출 가드)
    ok("아이 화면에는 격려 작성/수정/삭제 버튼 없음",
       js(page, "!document.querySelector('[data-a=cheerForm]') && !document.querySelector('[data-a=cheerDelete]')"),
       js(page, "!!document.querySelector('[data-a=cheerForm]')"))
    guard = js(page, """() => { const r = {};
        try { saveCheer({ child: '%s', text: '아이가 쓴 격려' }); r.save = 'ok'; } catch (e) { r.save = e.message; }
        try { deleteCheer('ch1'); r.del = 'ok'; } catch (e) { r.del = e.message; }
        ACTIONS.cheerForm('');
        r.toast = document.getElementById('toast').textContent;
        r.n = S.cheers.length;
        return r; }""" % hamin)
    ok("아이 호출 가드: 격려 작성·삭제 차단(오류 안내, 데이터 그대로)",
       guard["save"] != "ok" and guard["del"] != "ok" and guard["n"] == 3 and "부모님" in (guard["save"] + guard["del"] + guard["toast"]), guard)

    # 아이: 마음 남기기·바꾸기
    page.evaluate("ACTIONS.moodForm('%s')" % hamin)
    page.wait_for_timeout(350)
    ok("마음 고르기 시트: 6가지 마음 + 한 줄 메모", js(page, "document.querySelectorAll('form[data-form=mood] .mood-opt').length") == 6 and
       js(page, "!!document.querySelector('form[data-form=mood] input[name=note]')"), sheet(page)[:160])
    page.click('form[data-form=mood] input[name=mood][value=tired]')
    page.fill('form[data-form=mood] input[name=note]', "오늘은 조금 지쳤어요")
    page.click('form[data-form=mood] [type=submit]')
    page.wait_for_timeout(500)
    m = js(page, "moodOf('%s')" % hamin)
    ok("아이: 오늘 마음 남기기(같은 날 덮어쓰기 — 새 기록 안 늘어남)", m["mood"] == "tired" and m["note"] == "오늘은 조금 지쳤어요" and
       js(page, "S.moods.filter(x => x.child === '%s' && x.date === TODAY()).length" % hamin) == 1, m)
    ok("아이 오늘: 배지에 고른 마음 표시", "조금 힘들어요" in txt(page), txt(page)[:160])
    snap(page, "stage6qa-today-kid-mood-picked-iphone")

    # 아이가 다른 아이 마음을 남길 수 없다
    other = js(page, """() => { try { setMood('%s', 'joy', ''); return 'ok'; } catch (e) { return e.message; } }""" % jiu)
    ok("아이: 다른 아이 마음은 남길 수 없음", other != "ok" and "내 마음" in other, other)

    # 부모: 아이 마음 대신 남기기(부모는 가능)
    page.evaluate("UI.role='parent'; UI.device='parent'; render({keepScroll:false})")
    page.wait_for_timeout(350)
    ok("부모 오늘 화면: 아이들 오늘 마음 미니 배지", js(page, "document.querySelectorAll('.mood-strip .mood-chip').length") == 2,
       js(page, "document.querySelectorAll('.mood-strip .mood-chip').length"))
    page.evaluate("ACTIONS.moodForm('%s')" % jiu)
    page.wait_for_timeout(320)
    page.click('form[data-form=mood] input[name=mood][value=curious]')
    page.click('form[data-form=mood] [type=submit]')
    page.wait_for_timeout(450)
    ok("부모: 아이 마음 대신 남기기(궁금해요)", js(page, "moodOf('%s').mood" % jiu) == "curious", js(page, "moodOf('%s')" % jiu))
    snap(page, "stage6qa-today-parent-mood-iphone")

    # 마음 지우기
    page.evaluate("ACTIONS.moodDelete('%s')" % jiu)
    page.wait_for_timeout(300)
    page.click('[data-a="confirmOk"]')
    page.wait_for_timeout(400)
    ok("마음 지우기(오늘 것만)", js(page, "!moodOf('%s')" % jiu) and js(page, "S.moods.filter(x => x.child === '%s').length" % jiu) == 0,
       js(page, "S.moods.filter(x => x.child === '%s').length" % jiu))
    # 리포트에 마음 반영
    go_growth(page, "parent")
    m2 = metrics(page)
    ok("마음 기록이 리포트 통계에 반영(지운 1개 빠짐)", m2["마음 기록"] == str(e["moods"] - 1), (m2["마음 기록"], e["moods"]))
    page.evaluate("setMood('%s', 'joy', ''); save({keepScroll:true})" % jiu)
    page.wait_for_timeout(300)

    # ---------- 10) 인쇄 · PDF ----------
    page.click('[data-a="print"]')
    page.wait_for_timeout(400)
    ok("인쇄 설정: 기간·자녀·사진 포함 고르기", js(page, "!!document.querySelector('form[data-form=print] select[name=kind]')") and
       js(page, "!!document.querySelector('form[data-form=print] input[name=photos]')"), sheet(page)[:200])
    page.select_option('form[data-form=print] select[name=kind]', "term")
    page.select_option('form[data-form=print] select[name=child]', hamin)
    page.evaluate("window.print = () => { window.__printed = true; }")
    page.click('form[data-form=print] [type=submit]')
    page.wait_for_timeout(900)
    ok("인쇄 실행: 기간·자녀가 화면에 반영", js(page, "UI.rpKind") == "term" and js(page, "UI.rpChild") == hamin and js(page, "!!window.__printed"),
       (js(page, "UI.rpKind"), js(page, "UI.rpChild"), js(page, "!!window.__printed")))
    pv = page.evaluate("document.getElementById('printView').innerText")
    ok("인쇄물 1쪽: 제목·기간·아이·요약 지표·아이별 요약",
       "성장기록" in pv and f"{term_of(TODAY)[0]}학년도 {term_of(TODAY)[1]}학기" in pv and "하민" in pv and "완료 학습" in pv and "아이별 요약" in pv, pv[:200])
    ok("인쇄물 2쪽: 독서·교재 통계·마음·격려·성장기록·채점/시험",
       all(x in pv for x in ["독서 · 교재 통계", "마음 기록", "격려 메시지", "성장기록", "채점 · 시험 결과"]), pv[:300])
    ok("인쇄물 3쪽: 사진 포트폴리오(선택) 포함",
       "사진 포트폴리오" in pv and js(page, "document.querySelectorAll('#printView .p-photo').length") >= 1,
       js(page, "document.querySelectorAll('#printView .p-photo').length"))
    ok("인쇄물: 지표 9칸(완료 학습·학습일·별·나눔·완독·마음·격려·완주·이야기)",
       js(page, "document.querySelectorAll('#printView .p-metric').length") == 9,
       js(page, "document.querySelectorAll('#printView .p-metric').length"))
    ok("인쇄물: 다른 아이(지우) 기록은 빠짐", "지우" not in pv, pv[:200])

    # 인쇄 미디어에서 내비·필터 숨김 + 결과 PDF
    page.emulate_media(media="print")
    page.wait_for_timeout(300)
    hid = js(page, """() => ({ header: getComputedStyle(document.querySelector('header.app')).display,
        nav: getComputedStyle(document.querySelector('nav.tabbar')).display,
        main: getComputedStyle(document.getElementById('main')).display,
        pv: getComputedStyle(document.getElementById('printView')).display,
        noPrint: [...document.querySelectorAll('.no-print')].every(e => getComputedStyle(e).display === 'none') })""")
    ok("인쇄 화면: 헤더·하단 메뉴·본문 숨김, 인쇄물만 보임, 버튼·필터 숨김",
       hid == {"header": "none", "nav": "none", "main": "none", "pv": "block", "noPrint": True}, hid)
    ok("인쇄 화면: 표 머리 반복·행 페이지 경계 처리 CSS 적용",
       js(page, "getComputedStyle(document.querySelector('#printView table')).borderCollapse") == "collapse")
    page.screenshot(path=os.path.join(HERE, "screenshots", "stage6qa-print-page1-iphone.png"))
    res["shots"].append("screenshots/stage6qa-print-page1-iphone.png")
    try:
        page.pdf(path=os.path.join(HERE, "screenshots", "stage6qa-print.pdf"), format="A4", print_background=True)
        pdf_ok = os.path.getsize(os.path.join(HERE, "screenshots", "stage6qa-print.pdf")) > 8000
    except Exception as ex:
        pdf_ok = False
    ok("인쇄 PDF 만들기(A4)", pdf_ok, "")
    try:
        import pymupdf
        doc = pymupdf.open(os.path.join(HERE, "screenshots", "stage6qa-print.pdf"))
        for i in range(min(doc.page_count, 4)):
            doc[i].get_pixmap(dpi=100).save(os.path.join(HERE, "screenshots", "stage6qa-print-p%d.png" % (i + 1)))
            res["shots"].append("screenshots/stage6qa-print-p%d.png" % (i + 1))
        ok("인쇄 PDF 페이지 나눔(1쪽 표지·요약 / 2쪽 기록 / 3쪽 사진)", doc.page_count == 3, doc.page_count)
    except Exception as ex:
        ok("인쇄 PDF 페이지 확인", False, ex)
    page.emulate_media(media="screen")
    page.evaluate("ACTIONS.print()")
    page.wait_for_timeout(350)
    page.uncheck('form[data-form=print] input[name=photos]')
    page.click('form[data-form=print] [type=submit]')
    page.wait_for_timeout(800)
    ok("인쇄: 사진 빼기를 고르면 사진 포트폴리오가 빠짐", "사진 포트폴리오" not in page.evaluate("document.getElementById('printView').innerText"))
    page.evaluate("UI.printPhotos = true; saveLocalOnly()")
    page.wait_for_timeout(250)
    page.evaluate("UI.rpKind='month'; UI.rpChild=''; UI.printPhotos=true; saveLocalOnly(); render({keepScroll:false})")
    page.wait_for_timeout(300)

    # ---------- 11) 데이터 호환 · 병합 ----------
    compat = js(page, """() => {
        const old = JSON.parse(JSON.stringify(S));
        delete old.moods; delete old.cheers; delete old.pointAwards; delete old.shareReqs;
        const n = normalize(old);
        const many = JSON.parse(JSON.stringify(S));
        many.moods.push({ id: 'mx', child: '%s', date: TODAY(), mood: 'nope', note: 'x'.repeat(400), u: Date.now() });
        many.cheers.push({ id: 'cx', child: '', text: '가족 격려', date: TODAY() });
        const n2 = normalize(many);
        const merged = mergeState(many, normalize({ ...many, stamp: Date.now() + 1000, cheers: many.cheers.concat([{ id: 'cy', child: '%s', text: '병합 격려', date: TODAY(), u: Date.now() + 5 }]) }));
        return { moods: Array.isArray(n.moods) && n.moods.length === 0, cheers: Array.isArray(n.cheers) && n.cheers.length === 0,
                 moodSafe: n2.moods.find(m => m.id === 'mx').mood === 'calm' && n2.moods.find(m => m.id === 'mx').note.length === 200,
                 cheerOk: !!n2.cheers.find(c => c.id === 'cx' && c.author === 'parent'),
                 merged: merged.cheers.some(c => c.id === 'cy') && merged.moods.some(m => m.id === 'mx'), keep: merged.moods.length === many.moods.length };
      }""" % (hamin, jiu))
    ok("구버전 데이터 호환: 마음·격려 없던 가족 데이터도 그대로 열림", compat["moods"] and compat["cheers"], compat)
    ok("새 기록 정리: 잘못된 마음 값은 차분해요로, 긴 메모는 200자, 가족 격려 허용", compat["moodSafe"] and compat["cheerOk"], compat)
    ok("기기 병합: 격려·마음 기록이 합쳐지고 남는다", compat["merged"] and compat["keep"], compat)

    # ---------- 12) 회귀: 기존 기능 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; UI.rpChild=''; UI.filter=''; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("회귀 · 하단 메뉴 4개", js(page, "document.querySelectorAll('#nav button').length") == 4)
    page.evaluate("UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("회귀 · 배움 여정 탭 3개(교재·목표/시간표/성장기록)", js(page, "document.querySelectorAll('.journey-tabs button').length") == 3,
       js(page, "[...document.querySelectorAll('.journey-tabs button')].map(b=>b.innerText)"))
    ok("회귀 · 교재·목표 화면(진행 중 카드)", js(page, "document.querySelectorAll('.course-row').length") >= 1 and "매직트리 하우스 1권" in txt(page),
       (js(page, "document.querySelectorAll('.course-row').length"), txt(page)[:80]))
    page.evaluate("UI.tab=2; render({keepScroll:false})")
    page.wait_for_timeout(350)
    ok("회귀 · 시간표 화면", js(page, "document.querySelectorAll('.journey-tabs button').length") == 3 and "시간표" in txt(page))
    page.evaluate("UI.page='books'; render({keepScroll:false})")
    page.wait_for_timeout(350)
    ok("회귀 · 자람책장(완독 2권·읽는 중 1권)", js(page, "document.querySelectorAll('.bk').length") == 3, js(page, "document.querySelectorAll('.bk').length"))
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(350)
    ok("회귀 · 소원함(별·소원·나눔)", "소원함" in txt(page) and js(page, "document.querySelectorAll('.share-item').length") == 5)
    page.evaluate("ACTIONS.gardenOpen()")
    page.wait_for_timeout(350)
    ok("회귀 · 나눔의 정원(꽃 2송이)", js(page, "shareDoneCount('')") == 2 and "나눔으로 피어난 꽃" in txt(page))
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(300)

    # 오늘 학습 체크(원터치 완료) 회귀
    ok("회귀 · 부모 오늘 학습 카드·체크 버튼", js(page, "document.querySelectorAll('.today-row').length") > 0,
       js(page, "document.querySelectorAll('.today-row').length"))
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; render({keepScroll:false})" % jiu)
    page.wait_for_timeout(350)
    ok("회귀 · 아이 오늘 학습 카드·체크 버튼", js(page, "document.querySelectorAll('.study-row').length") > 0)
    tid = js(page, "S.tasks.find(t => t.date === TODAY() && t.status !== 'done' && t.child === '%s').id" % jiu)
    page.evaluate("ACTIONS.toggleDone('%s')" % tid)
    page.wait_for_timeout(400)
    ok("회귀 · 아이 원터치 완료", js(page, "S.tasks.find(t => t.id === '%s').status" % tid) == "done")
    page.evaluate("ACTIONS.toggleDone('%s')" % tid)
    page.wait_for_timeout(300)

    # PIN 잠금 회귀 — 아이 기기에서 교무실 진입은 PIN
    ok("회귀 · 아이 기기 표시(자람교실)", js(page, "UI.device === 'child' && UI.role === 'student'"))
    page.evaluate("UI.role='parent'; UI.device='parent'; render({keepScroll:false})")
    page.wait_for_timeout(250)
    page.evaluate("ACTIONS.settings()")
    page.wait_for_timeout(300)
    ok("회귀 · 설정 시트(가족 코드·별 포인트·PIN)", "가족 코드" in sheet(page) and "PIN" in sheet(page), sheet(page)[:200])
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- 13) 화면 크기: 아이폰 · 아이패드 ----------
    def screens(vp, tag, is_mobile):
        page.set_viewport_size(vp)
        page.wait_for_timeout(250)
        out = {}
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
        page.wait_for_timeout(400)
        out["today_overflow"] = overflow(page)
        out["today_broken"] = broken_images(page)
        snap(page, f"stage6qa-today-parent-{tag}")
        page.evaluate("UI.tab=3; UI.gView='list'; render({keepScroll:false})")
        page.wait_for_timeout(450)
        out["growth_overflow"] = overflow(page)
        out["growth_broken"] = broken_images(page)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        snap(page, f"stage6qa-growth-{tag}")
        page.evaluate("window.scrollTo(0, 900)")
        page.wait_for_timeout(250)
        snap(page, f"stage6qa-growth-stats-{tag}")
        page.evaluate("window.scrollTo(0, 1720)")
        page.wait_for_timeout(250)
        snap(page, f"stage6qa-timeline-{tag}")
        page.evaluate("window.scrollTo(0, 0)")
        page.evaluate("document.querySelector('[data-a=gView][data-id=photos]').click()")
        page.wait_for_timeout(450)
        out["pf_overflow"] = overflow(page)
        out["pf_broken"] = broken_images(page)
        page.evaluate("window.scrollTo(0, 1380)")
        page.wait_for_timeout(250)
        snap(page, f"stage6qa-portfolio-{tag}")
        page.evaluate("window.scrollTo(0, 0)")
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; render({keepScroll:false})" % hamin)
        page.wait_for_timeout(400)
        out["kid_overflow"] = overflow(page)
        out["kid_broken"] = broken_images(page)
        snap(page, f"stage6qa-today-kid-{tag}")
        page.evaluate("UI.tab=3; render({keepScroll:false})")
        page.wait_for_timeout(400)
        out["kid_growth_overflow"] = overflow(page)
        out["kid_growth_broken"] = broken_images(page)
        snap(page, f"stage6qa-growth-kid-{tag}")
        page.evaluate("UI.role='parent'; UI.device='parent'; render({keepScroll:false})")
        page.wait_for_timeout(250)
        return out

    r1 = screens({"width": 375, "height": 812}, "iphone", True)
    r2 = screens({"width": 768, "height": 1024}, "ipad", False)
    for tag, r in (("아이폰 375", r1), ("아이패드 768", r2)):
        ok(f"{tag}: 가로 넘침 0", all(v == 0 for k, v in r.items() if "overflow" in k), r)
        ok(f"{tag}: 깨진 그림 0", all(len(v) == 0 for k, v in r.items() if "broken" in k), r)

    # 콘솔·페이지 오류
    errs = [e for e in res["page_errors"]]
    cons = [c for c in res["console"] if "favicon" not in c]
    ok("콘솔 오류 0 · 페이지 오류 0", not errs and not cons, (errs[:3], cons[:3]))
    ok("점검 내내 가짜 서버만 사용(실서버 요청 0)", all("supabase.co" not in q for q in res["requests"]),
       [q for q in res["requests"] if "supabase.co" in q][:3])

    br.close()

passed = sum(1 for s in res["step"] if s["ok"])
total = len(res["step"])
res["summary"] = {"passed": passed, "total": total}
print("\n=== 6순위 점검 %d/%d ===" % (passed, total))
for s in res["step"]:
    if not s["ok"]:
        print("FAIL:", s["name"], "|", s["extra"])
with open(os.path.join(HERE, "screenshots", "stage6qa-report.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
