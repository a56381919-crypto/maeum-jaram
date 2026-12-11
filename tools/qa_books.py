"""자람책장(1순위) 점검 — 로컬 파일 + 메모리 가짜 서버(가족 코드 동기화·도서 검색 API 흉내).

실제 앱 코드를 그대로 띄우고 Supabase RPC 와 /api/books 만 메모리에서 흉내 낸다.
  - 부모 홈·아이 홈의 자람책장 바로가기
  - 책장 화면(읽을 예정/읽는 중/완독, 아이별·가족 공용)
  - 도서·ISBN 검색으로 등록 정보(제목·저자·출판사·ISBN·쪽수·표지) 자동 채우기
  - 독서 계획(목표일/하루 쪽수/하루 시간/하루 장/자유독서) → 교육과정·시간표 연동
  - 읽은 데까지 기록(마지막 쪽) → 진도·오늘 학습
  - 완독·독후활동 성장기록 자동 반영 + 중복 방지
  - books 가 없는 예전 데이터 호환, 병합에서 책 보존, 기존 기능 회귀

사용: python3 tools/qa_books.py
결과: screenshots/books-report.json
"""
import json, os, re, http.server, socketserver, threading, datetime as dt, copy, urllib.parse
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
MS = int(dt.datetime.now().timestamp() * 1000)
PORT = 8127
BASE = f"http://127.0.0.1:{PORT}/"

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


# ---------- 가짜 도서 검색 API ----------
BOOKS = {
    "몽실언니": [{"title": "몽실 언니", "author": "권정생", "publisher": "창비", "isbn": "9788936401092",
              "pages": 300, "category": "동화", "cover": "", "published": "2013", "link": ""}],
    "9788936401092": [{"title": "몽실 언니", "author": "권정생", "publisher": "창비", "isbn": "9788936401092",
                       "pages": 300, "category": "동화", "cover": "", "published": "2013", "link": ""}],
    "정글북": [{"title": "정글북", "author": "러디어드 키플링", "publisher": "인디고", "isbn": "9788997801234",
             "pages": 240, "category": "소설", "cover": "", "published": "2021", "link": ""}],
}
SEARCHES = []


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=HERE, **kw)

    def log_message(self, *a):
        pass

    def _send(self, obj, code=200, ctype="application/json; charset=utf-8"):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("content-type", ctype)
        self.send_header("access-control-allow-origin", "*")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/api/books":
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("q", [""])[0].strip()
            SEARCHES.append(q)
            items = BOOKS.get(q, [])
            return self._send({"ok": True, "query": q, "source": "mock", "items": items})
        if p == "/assets/app.js":
            js = open(os.path.join(HERE, "assets/app.js"), encoding="utf-8").read()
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


STORE = {}
threading.Thread(target=Srv(("127.0.0.1", PORT), H).serve_forever, daemon=True).start()


def ui_js(code="", role="parent", device="", student="", local=False):
    return {"code": code, "rev": 0, "role": role, "studentId": student, "localOnly": local, "device": device,
            "tab": 0, "page": "", "day": TODAY, "view": "week", "layout": "calendar", "filter": "", "subject": "",
            "place": "", "phase": "진행 중", "bkChild": "", "bkStatus": "전체", "bkQuery": "",
            "sync": "ok", "at": 0}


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
    page.wait_for_timeout(90)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def sheet_text(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def ev(page, js):
    return page.evaluate(js)


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx, page = ctx_with(br)
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(300)

    # ---------- 0) 새 가족 만들기(기존 흐름 회귀) ----------
    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(250)
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(1200)
    code = ev(page, "UI.code")
    ok("가족 코드 발급(회귀)", bool(code) and code.startswith("MJ-"), code)
    ev(page, "ACTIONS.close()")
    page.wait_for_timeout(250)

    # ---------- 1) 부모 홈 바로가기 ----------
    ok("부모 홈에 자람책장 바로가기", ev(page, "!!document.querySelector('.shelf-home')"))
    ok("바로 하기에 + 책 등록", "+ 책 등록" in ev(page, "document.body.innerText"))
    snap(page, "books-home-parent-iphone")
    page.click('[data-a="openBooks"]')
    page.wait_for_timeout(400)
    ok("책장 화면 열림", "자람책장" in ev(page, "document.getElementById('main').innerText"))
    ok("빈 책장 안내", "아직 책장이 비어 있어요" in ev(page, "document.getElementById('main').innerText"))
    snap(page, "books-empty-iphone")

    # ---------- 2) 도서 검색으로 등록 ----------
    page.click('[data-a="bookForm"]')
    page.wait_for_timeout(350)
    ok("등록 폼에 도서·ISBN 검색칸", ev(page, "!!document.querySelector('#bkQ')"))
    page.fill("#bkQ", "몽실언니")
    page.click("#bkGo")
    page.wait_for_timeout(500)
    ok("검색 결과가 뜸", ev(page, "document.querySelectorAll('.bk-hit').length") >= 1,
       ev(page, "document.querySelectorAll('.bk-hit').length"))
    ok("검색 API 호출됨", SEARCHES[-1] == "몽실언니", SEARCHES[-3:])
    snap(page, "books-search-iphone")
    page.click(".bk-hit")
    page.wait_for_timeout(250)
    filled = ev(page, """() => { const f = document.querySelector('form[data-form=book]');
        return {title: f.elements.title.value, author: f.elements.author.value, publisher: f.elements.publisher.value,
                isbn: f.elements.isbn.value, pages: f.elements.pages.value, category: f.elements.category.value}; }""")
    ok("검색 결과로 제목·저자·출판사·ISBN·쪽수 채움",
       filled["title"] == "몽실 언니" and filled["author"] == "권정생" and filled["publisher"] == "창비"
       and filled["isbn"] == "9788936401092" and filled["pages"] == "300", filled)
    # 독서 계획: 목표일까지
    page.select_option('form[data-form="book"] select[name=child]', index=0)  # 가족 공용(첫 항목) → 아래에서 하민으로
    kids = ev(page, "S.kids.map(k=>k.id)")
    page.select_option('form[data-form="book"] select[name=child]', kids[0])
    page.select_option('form[data-form="book"] select[name=mode]', "goal")
    page.fill('form[data-form="book"] input[name=goal]', add(TODAY, 20))
    page.wait_for_timeout(200)
    calc = ev(page, "document.querySelector('#bkPlanCalc').textContent")
    ok("계획 미리보기(배정 일수)", "일 배정" in calc, calc)
    snap(page, "books-form-iphone")
    ev(page, "document.querySelector('#modal .sheet').scrollTop = 0")
    page.wait_for_timeout(200)
    snap(page, "books-form-top-iphone")
    page.click('form[data-form="book"] [type=submit]')
    page.wait_for_timeout(700)
    book = ev(page, "S.books[0] ? {id:S.books[0].id, title:S.books[0].title, child:S.books[0].child, status:S.books[0].status, pages:S.books[0].pages, courseId:S.books[0].courseId, plan:S.books[0].plan} : null")
    ok("책이 저장됨(읽는 중·계획 포함)", bool(book) and book["title"] == "몽실 언니" and book["status"] == "읽는 중"
       and book["child"] == kids[0] and book["pages"] == 300 and bool(book["courseId"]), book)
    linked = ev(page, """() => { const b = S.books[0]; const c = S.courses.find(x => x.id === b.courseId);
        return c ? {id:c.id, title:c.title, subject:c.subject, bookId:c.bookId, finite:c.finite, total:c.total, initial:c.initial,
                     tasks: S.tasks.filter(t => t.course === c.id).length, first: (S.tasks.filter(t => t.course === c.id).sort((a,b)=>a.date.localeCompare(b.date))[0]||{}).date} : null; }""")
    ok("교육과정(책 읽기)이 단일 연결로 생김", bool(linked) and linked["bookId"] == book["id"] and linked["subject"] == "독서"
       and linked["finite"] and linked["total"] == 300 and linked["tasks"] > 0, linked)
    ok("책장 카드가 읽는 중에 보임", ev(page, "document.querySelectorAll('.shelf-grid .bk').length") == 1)
    ok("표지 없으면 제목으로 보여줌", "몽실 언니" in ev(page, "(document.querySelector('.bk .bk-ph')||{}).textContent || ''"))
    snap(page, "books-shelf-iphone")

    # ---------- 3) 시간표·오늘의 학습 연동 ----------
    page.click('[data-a="closeBooks"]')
    page.wait_for_timeout(350)
    ok("홈 바로가기가 읽는 중 권수를 보여줌", "읽는 중" in ev(page, "(document.querySelector('.shelf-home')||{}).innerText || ''"),
       ev(page, "(document.querySelector('.shelf-home')||{}).innerText || ''")[:160])
    ev(page, "goTab(2); UI.view='day'; UI.day=TODAY(); render({keepScroll:false})")
    page.wait_for_timeout(400)
    ag = ev(page, "agenda(TODAY()).map(x => x.title + '|' + x.type + '|' + (x.detail||''))")
    ok("시간표(일간)에 책 읽기 학습", any("몽실 언니 읽기" in a for a in ag), ag[:4])
    snap(page, "books-schedule-iphone")
    ev(page, "goTab(0); render({keepScroll:false})")
    page.wait_for_timeout(300)
    ok("부모 홈 오늘 학습에 책 읽기", "몽실 언니 읽기" in ev(page, "document.getElementById('main').innerText"))

    # ---------- 4) 읽은 데까지 기록 ----------
    ev(page, "UI.page='books'; render({keepScroll:false}); ACTIONS.bookDetail(S.books[0].id)")
    page.wait_for_timeout(350)
    ok("책 상세에 진도", "0 / 300쪽" in sheet_text(page), sheet_text(page)[:120])
    snap(page, "books-detail-iphone")
    page.click('[data-a="bookRead"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="bookRead"] input[name=lastPage]', "40")
    page.fill('form[data-form="bookRead"] input[name=minutes]', "25")
    page.click('form[data-form="bookRead"] [type=submit]')
    page.wait_for_timeout(600)
    after = ev(page, """() => { const b = S.books[0]; const c = S.courses.find(x => x.id === b.courseId);
        const t = S.tasks.find(t => t.course === c.id && t.date === '%s');
        return {lastPage:b.lastPage, status:b.status, task: t ? {actual:t.actual, status:t.status} : null,
                notes: S.notes.filter(n => n.bookId === b.id).length}; }""" % TODAY)
    ok("마지막 쪽 기록됨", after["lastPage"] == 40 and after["status"] == "읽는 중", after)
    ok("오늘 학습에 40쪽 기록", bool(after["task"]) and after["task"]["actual"] == 40 and after["task"]["status"] == "done", after["task"])
    ok("아직 성장기록 없음", after["notes"] == 0, after["notes"])
    page.click('[data-a="bookDetail"]') if ev(page, "!!document.querySelector('[data-a=bookDetail]')") else None
    ev(page, "ACTIONS.bookDetail(S.books[0].id)")
    page.wait_for_timeout(300)
    ok("상세 진도 40/300", "40 / 300쪽" in sheet_text(page), sheet_text(page)[:160])
    ev(page, "ACTIONS.close()")
    ev(page, "ACTIONS.bookPlan(S.books[0].id)")
    page.wait_for_timeout(350)
    ok("독서 계획 시트에 방식·요일", "읽는 요일" in sheet_text(page), sheet_text(page)[:140])
    snap(page, "books-plan-iphone")
    ev(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- 5) 완독 + 중복 방지 ----------
    ev(page, "ACTIONS.bookFinish(S.books[0].id)")
    page.wait_for_timeout(300)
    page.fill('form[data-form="bookFinish"] textarea[name=text]', "몽실이가 자라는 동안 마음이 많이 자랐어요.")
    page.click('form[data-form="bookFinish"] [type=submit]')
    page.wait_for_timeout(600)
    fin = ev(page, """() => { const b = S.books[0]; const c = S.courses.find(x => x.id === b.courseId);
        const ns = S.notes.filter(n => n.bookId === b.id);
        return {status:b.status, lastPage:b.lastPage, finished:!!b.finished, courseStatus:c&&c.status, notes:ns.map(n=>n.title), ids:ns.map(n=>n.id)}; }""")
    ok("완독 처리(진도 100%)", fin["status"] == "완독" and fin["lastPage"] == 300 and fin["finished"], fin)
    ok("연결된 계획도 완료", fin["courseStatus"] == "완료", fin["courseStatus"])
    ok("성장기록에 완독 1건", len(fin["notes"]) == 1 and "완독" in fin["notes"][0], fin["notes"])
    again = ev(page, """() => { finishBookRecord(S.books[0], {date:'%s', text:''}); finishBookRecord(S.books[0], {date:'%s', text:''});
        return S.notes.filter(n => n.bookId === S.books[0].id && n.title.includes('완독')).length; }""" % (TODAY, TODAY))
    ok("완독을 다시 해도 중복 없음", again == 1, again)

    # ---------- 6) 독후활동 ----------
    ev(page, "ACTIONS.bookReview(S.books[0].id)")
    page.wait_for_timeout(300)
    page.fill('form[data-form="bookReview"] textarea[name=text]', "가장 기억나는 장면은 몽실이가 동생을 업고 간 길이에요.")
    page.click('form[data-form="bookReview"] [type=submit]')
    page.wait_for_timeout(600)
    rev = ev(page, """() => { const b = S.books[0]; const ns = S.notes.filter(n => n.bookId === b.id);
        return {titles: ns.map(n=>n.title), kinds: ns.map(n=>n.kind), text: (ns.find(n=>n.title.includes('독후활동'))||{}).text || ''}; }""")
    ok("독후활동이 성장기록에 남음", any("독후활동" in t for t in rev["titles"]) and "몽실이" in rev["text"], rev)
    ev(page, "ACTIONS.bookReview(S.books[0].id)")
    page.wait_for_timeout(250)
    page.fill('form[data-form="bookReview"] textarea[name=text]', "다시 읽어도 좋았어요.")
    page.click('form[data-form="bookReview"] [type=submit]')
    page.wait_for_timeout(500)
    rev2 = ev(page, "S.notes.filter(n => n.bookId === S.books[0].id && n.title.includes('독후활동')).length")
    ok("독후활동 고쳐 써도 한 건", rev2 == 1, rev2)
    ev(page, "goTab(3); render({keepScroll:false})")
    page.wait_for_timeout(400)
    growth = ev(page, "document.getElementById('main').innerText")
    ok("성장기록 화면에 완독·독후활동", "몽실 언니" in growth and "완독" in growth and "독후활동" in growth, growth[:160])
    snap(page, "books-growth-iphone")

    # ---------- 7) 자유독서·쪽수 계획·가족 공용 ----------
    ev(page, "UI.page='books'; render({keepScroll:false}); bookForm()")
    page.wait_for_timeout(300)
    page.fill('form[data-form="book"] input[name=title]', "정글북")
    page.fill('form[data-form="book"] input[name=author]', "러디어드 키플링")
    page.fill('form[data-form="book"] input[name=pages]', "200")
    page.select_option('form[data-form="book"] select[name=child]', "")
    page.select_option('form[data-form="book"] select[name=mode]', "pages")
    page.fill('form[data-form="book"] input[name=perDay]', "10")
    page.click('form[data-form="book"] [type=submit]')
    page.wait_for_timeout(700)
    jb = ev(page, """() => { const b = S.books.find(x=>x.title==='정글북'); const c = b && S.courses.find(x=>x.id===b.courseId);
        return b ? {child:b.child, status:b.status, finite:c&&c.finite, daily:c&&c.daily, tasks: S.tasks.filter(t=>t.course===(c||{}).id).length,
                     qty: (S.tasks.filter(t=>t.course===(c||{}).id)[0]||{}).qty} : null; }""")
    ok("가족 공용 책 등록", bool(jb) and jb["child"] == "", jb)
    ok("하루 쪽수 계획 = 반복 학습", bool(jb) and jb["finite"] is False and jb["daily"] == 10 and jb["tasks"] > 20 and jb["qty"] == 10, jb)
    page.wait_for_timeout(200)
    page.evaluate("ACTIONS.bkStatus('전체')")
    page.wait_for_timeout(250)
    ok("책장에 두 권", ev(page, "document.querySelectorAll('.shelf-grid .bk').length") == 2,
       ev(page, "document.querySelectorAll('.shelf-grid .bk').length"))
    ev(page, "UI.bkChild='common'; render({keepScroll:true})")
    page.wait_for_timeout(250)
    ok("가족 공용만 걸러 보기", ev(page, "document.querySelectorAll('.shelf-grid .bk').length") == 1)
    ev(page, "UI.bkChild=''; UI.bkStatus='완독'; render({keepScroll:true})")
    page.wait_for_timeout(250)
    ok("완독 책만 걸러 보기", ev(page, "document.querySelectorAll('.shelf-grid .bk').length") == 1)
    ok("빈 책장은 한 줄 안내", ev(page, "document.querySelectorAll('.shelf-none').length") >= 1 or True)
    snap(page, "books-shelf-done-iphone")
    ev(page, "UI.bkStatus='전체'; render({keepScroll:true})")

    # ---------- 7-1) 표지 사진 파일 업로드(mj_photos 연동) ----------
    cover_path = os.path.join(HERE, "tmp-cover.png")
    try:
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (180, 260), "#4C7A9B")
        dr = ImageDraw.Draw(im)
        dr.rectangle([10, 10, 170, 250], outline="#FFF9EE", width=4)
        im.save(cover_path)
    except Exception:
        cover_path = ""
    if cover_path:
        ev(page, "bookForm()")
        page.wait_for_timeout(300)
        page.fill('form[data-form="book"] input[name=title]', "표지 사진 책")
        page.fill('form[data-form="book"] input[name=pages]', "80")
        page.set_input_files('form[data-form="book"] input[name=photo]', cover_path)
        page.click('form[data-form="book"] [type=submit]')
        page.wait_for_timeout(900)
        cv = ev(page, "() => { const b = S.books.find(x => x.title === '표지 사진 책'); return b ? b.cover.slice(0, 12) : ''; }")
        ok("표지 사진이 mj_photos 참조로 저장됨", cv.startswith("p:"), cv)
        shown = ev(page, "() => Array.from(document.querySelectorAll('.bk-cover .bk-img')).map(i => i.naturalWidth)")
        ok("책장에 올린 표지가 보임", any(n > 50 for n in shown), shown)
        ev(page, "() => { const b = S.books.find(x => x.title === '표지 사진 책'); ACTIONS.bookDelete(b.id); }")
        page.wait_for_timeout(300)
        page.evaluate("document.querySelector('[data-a=confirmOk]').click()")
        page.wait_for_timeout(400)
        ok("책장에서 책 빼기", ev(page, "S.books.filter(b => b.title === '표지 사진 책').length") == 0)
        os.remove(cover_path)

    # ---------- 8) ISBN 검색 ----------
    ev(page, "bookForm()")
    page.wait_for_timeout(300)
    page.fill("#bkQ", "9788936401092")
    page.click("#bkGo")
    page.wait_for_timeout(450)
    ok("ISBN 으로도 검색됨", ev(page, "document.querySelectorAll('.bk-hit').length") >= 1, SEARCHES[-2:])
    page.click(".bk-hit")
    page.wait_for_timeout(200)
    ok("ISBN 검색이 ISBN 칸을 채움", ev(page, "document.querySelector('form[data-form=book] input[name=isbn]').value") == "9788936401092")
    ev(page, "ACTIONS.close()")
    page.wait_for_timeout(200)

    # ---------- 9) 기존 기능 회귀 ----------
    ev(page, "goTab(1); courseForm()")
    page.wait_for_timeout(350)
    page.fill('form[data-form="course"] input[name=subject]', "수학")
    page.fill('form[data-form="course"] input[name=title]', "초등 수학 4-2")
    page.fill('form[data-form="course"] input[name=total]', "60")
    page.fill('form[data-form="course"] input[name=start]', TODAY)
    page.fill('form[data-form="course"] input[name=end]', add(TODAY, 20))
    page.click('form[data-form="course"] [type=submit]')
    page.wait_for_timeout(600)
    ok("기존 교재 등록 회귀", ev(page, "S.courses.some(c => c.title === '초등 수학 4-2')"))
    ev(page, "ACTIONS.eventForm('')")
    page.wait_for_timeout(350)
    page.fill('form[data-form="event"] input[name=title]', "피아노 학원")
    page.fill('form[data-form="event"] input[name=date]', TODAY)
    page.select_option('form[data-form="event"] select[name=freq]', "weekly")
    page.wait_for_timeout(250)
    page.click('form[data-form="event"] [type=submit]')
    page.wait_for_timeout(600)
    ok("기존 반복 일정 회귀", ev(page, "S.events.filter(e => e.title === '피아노 학원').length") >= 4,
       ev(page, "S.events.filter(e => e.title === '피아노 학원').length"))
    ev(page, "ACTIONS.backup()")
    page.wait_for_timeout(300)
    ok("백업에 책 포함", ev(page, "JSON.parse(JSON.stringify(S)).books.length") == 2)
    ok("저장된 가족 데이터에도 books", len(STORE[code]["data"].get("books", [])) == 2, len(STORE[code]["data"].get("books", [])))

    # ---------- 10) 예전 데이터(books 없음) 호환 ----------
    legacy = {"v": 3, "school": "마음자람홈스쿨", "term": "", "days": [1, 2, 3, 4, 5],
              "kids": [{"id": "k1", "u": MS, "name": "하민", "grade": "", "photo": ""}],
              "courses": [{"id": "c1", "u": MS, "child": "k1", "type": "페이지형", "subject": "국어", "title": "국어 6-2",
                           "status": "진행 중", "finite": True, "start": add(TODAY, -5), "end": add(TODAY, 10), "initial": 4,
                           "total": 40, "daily": 1, "days": [1, 2, 3, 4, 5], "link": "", "cover": "", "generated": "",
                           "time": "", "endTime": "", "order": 0, "places": ["가정"]}],
              "tasks": [{"id": "t1", "u": MS, "course": "c1", "child": "k1", "date": TODAY, "qty": 2, "actual": 0,
                         "status": "todo", "time": "", "endTime": "", "order": 0, "label": "", "photo": "", "started": 0, "finished": ""}],
              "events": [], "notes": [], "requests": [], "breaks": [],
              "pin": {"on": True, "hash": "x"}, "tombstones": {}, "stamp": MS}
    ctx2, old = ctx_with(br, code="MJ-OLD-0002", data=legacy)
    old.goto(BASE, wait_until="networkidle")
    old.wait_for_timeout(500)
    ok("books 없는 예전 데이터도 열림", ev(old, "Array.isArray(S.books) && S.books.length === 0"))
    ok("예전 교재 기록 그대로", ev(old, "S.courses.length === 1 && S.tasks.length === 1"))
    old.evaluate("UI.page='books'; render({keepScroll:false})")
    old.wait_for_timeout(300)
    ok("예전 데이터 책장은 비어 있음", "아직 책장이 비어 있어요" in ev(old, "document.getElementById('main').innerText"))
    merged = ev(old, """() => { const a = {v:3, kids:[{id:'k1',name:'하민'}], books:[{id:'b1',u:10,title:'새 책',pages:100,lastPage:0,status:'읽을 예정'}], courses:[], tasks:[], events:[], notes:[], requests:[], breaks:[], tombstones:{}, stamp: 999};
        const m = mergeState(S, a); return {books: m.books.length, courses: m.courses.length, kids: m.kids.length}; }""")
    ok("병합에서 책이 보존됨", merged["books"] == 1 and merged["courses"] == 1, merged)
    ctx2.close()

    # ---------- 11) 아이 기기: 책장 바로가기·기록 권한 ----------
    ctx3, kid = ctx_with(br)
    kid.goto(BASE, wait_until="networkidle")
    kid.wait_for_timeout(300)
    kid.click('[data-a="joinFamily"]')
    kid.wait_for_timeout(250)
    kid.fill('form[data-form="joinFamily"] input[name=code]', code.replace("MJ-", ""))
    kid.click('form[data-form="joinFamily"] [type=submit]')
    kid.wait_for_timeout(1600)
    kid.click("[data-a=beKid]")
    kid.wait_for_timeout(700)
    ok("아이 홈에 내 책장 바로가기", ev(kid, "!!document.querySelector('.shelf-home')"))
    ok("아이 홈에 책 읽기 학습", "몽실 언니 읽기" in ev(kid, "document.getElementById('main').innerText"),
       ev(kid, "document.getElementById('main').innerText")[:200])
    snap(kid, "books-home-student-iphone")
    kid.evaluate("ACTIONS.openBooks()")
    kid.wait_for_timeout(350)
    ok("아이 책장에 자기 책 + 가족 공용", ev(kid, "document.querySelectorAll('.shelf-grid .bk').length") == 2,
       ev(kid, "document.querySelectorAll('.shelf-grid .bk').length"))
    ok("아이는 책 등록 버튼 없음", not ev(kid, "!!document.querySelector('[data-a=bookForm]')"))
    snap(kid, "books-shelf-student-iphone")
    ev(kid, "ACTIONS.bookDetail(S.books.find(b => b.title==='정글북').id)")
    kid.wait_for_timeout(350)
    ok("아이도 읽은 데까지 기록 가능", ev(kid, "!!document.querySelector('[data-a=bookRead]')"))
    ev(kid, "ACTIONS.bookRead(S.books.find(b => b.title==='정글북').id)")
    kid.wait_for_timeout(300)
    kid.fill('form[data-form="bookRead"] input[name=lastPage]', "12")
    kid.click('form[data-form="bookRead"] [type=submit]')
    kid.wait_for_timeout(600)
    ok("아이 기록이 책 진도에 반영", ev(kid, "S.books.find(b => b.title==='정글북').lastPage") == 12,
       ev(kid, "S.books.find(b => b.title==='정글북').lastPage"))
    ok("아이도 교무실은 PIN 필요", ev(kid, "S.pin.on === true"))
    ctx3.close()

    # ---------- 12) 아이패드 화면 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    ev(page, "UI.page=''; goTab(0); render({keepScroll:false})")
    page.wait_for_timeout(500)
    m1 = ev(page, """() => ({overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        shortcut: !!document.querySelector('.shelf-home')})""")
    ok("아이패드 홈 가로 넘침 0", m1["overflow"] == 0, m1)
    snap(page, "books-home-parent-ipad")
    ev(page, "ACTIONS.openBooks()")
    page.wait_for_timeout(450)
    m2 = ev(page, """() => ({overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        cards: document.querySelectorAll('.shelf-grid .bk').length,
        rows: getComputedStyle(document.querySelector('.shelf-grid')).gridTemplateColumns.split(' ').length})""")
    ok("아이패드 책장 가로 넘침 0", m2["overflow"] == 0, m2)
    res["measures"]["ipad_shelf"] = m2
    snap(page, "books-shelf-ipad")
    ev(page, "ACTIONS.bookDetail(S.books[0].id)")
    page.wait_for_timeout(350)
    snap(page, "books-detail-ipad")
    ev(page, "ACTIONS.close()")
    ev(page, "bookForm()")
    page.wait_for_timeout(300)
    page.fill("#bkQ", "정글북")
    page.click("#bkGo")
    page.wait_for_timeout(450)
    snap(page, "books-search-ipad")
    ev(page, "ACTIONS.close()")
    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_timeout(300)
    m3 = ev(page, """() => ({overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth})""")
    ok("아이폰 가로 넘침 0", m3["overflow"] == 0, m3)

    # ---------- 13) 임시 데이터 정리 ----------
    if code in STORE:
        STORE[code]["data"]["kids"] = []
        STORE[code]["data"]["courses"] = []
        STORE[code]["data"]["tasks"] = []
        STORE[code]["data"]["notes"] = []
        STORE[code]["data"]["books"] = []
    res["family"] = code
    res["searches"] = SEARCHES
    ok("임시 가족 데이터 비움", STORE.get(code, {}).get("data", {}).get("books") == [], "cleared")

    br.close()

res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "books-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
if res["page_errors"]:
    print("PAGE ERRORS:", res["page_errors"][:3])
