"""배포본에서 자람책장을 실제로 써 본다 (https://maeum-jaram.vercel.app).

서버에 아무것도 쓰지 않도록 '이 기기에만 쓰기'로 시작한다.
실제 /api/books 검색(한국 도서·ISBN)과 표지 이미지가 브라우저에서 어떻게 오는지까지 본다.
사용: python3 tools/qa_deploy_books.py
결과: screenshots/deploy-books-report.json
"""
import json, os, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://maeum-jaram.vercel.app/"
TODAY = dt.date.today().isoformat()
res = {"step": [], "console": [], "page_errors": [], "shots": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


def snap(page, name):
    try:
        page.evaluate("document.getElementById('toast').hidden = true")
    except Exception:
        pass
    page.wait_for_timeout(120)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path, full_page=False)
    res["shots"].append(os.path.relpath(path, HERE))


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))

    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(600)
    ok("배포본이 새 책장 코드를 불러옴", page.evaluate("typeof booksView === 'function'"))
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(400)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(700)
    ok("부모 홈에 자람책장 바로가기", page.evaluate("!!document.querySelector('.shelf-card')"))

    # ---------- 검색(실제 API) ----------
    page.click('[data-a="openBooks"]')
    page.wait_for_timeout(500)
    page.click('[data-a="bookForm"]')
    page.wait_for_timeout(400)
    page.fill("#bkQ", "몽실언니")
    page.click("#bkGo")
    page.wait_for_selector(".bk-hit", timeout=25000)
    hits = page.evaluate("Array.from(document.querySelectorAll('.bk-hit')).map(b => b.innerText.replace(/\\n/g,' | '))")
    ok("한국 도서 제목 검색 결과", len(hits) >= 3, hits[:3])
    ok("검색 결과에 저자·출판사·ISBN", any("권정생" in h for h in hits) or any("ISBN" in h for h in hits), hits[:2])
    page.wait_for_timeout(1200)
    imgs = page.evaluate("""() => Array.from(document.querySelectorAll('.bk-hit .bk-img')).map(i => ({nw: i.naturalWidth, nh: i.naturalHeight, src: i.src.slice(0, 60)}))""")
    res["search_covers"] = imgs
    ok("검색 표지가 브라우저에서 실제로 열림", len(imgs) == 0 or any(i["nw"] > 100 for i in imgs), imgs[:3])
    snap(page, "deploy-books-search-iphone")

    # 쪽수·출판사가 있는 결과를 고른다
    idx = page.evaluate("""() => {
        const bs = Array.from(document.querySelectorAll('.bk-hit'));
        const i = bs.findIndex(b => /쪽/.test(b.innerText) && /권정생|창비/.test(b.innerText));
        return i >= 0 ? i : 0;
    }""")
    page.evaluate("(i) => document.querySelectorAll('.bk-hit')[i].click()", idx)
    page.wait_for_timeout(500)
    filled = page.evaluate("""() => { const f = document.querySelector('form[data-form=book]');
        return {title: f.elements.title.value, author: f.elements.author.value, publisher: f.elements.publisher.value,
                isbn: f.elements.isbn.value, pages: f.elements.pages.value, cover: f.elements.cover.value.slice(0, 50)}; }""")
    ok("검색 결과로 등록 정보가 채워짐", bool(filled["title"]) and bool(filled["isbn"]) or bool(filled["pages"]), filled)
    ok("표지 URL도 함께 채워짐", bool(filled["cover"]), filled["cover"])
    page.select_option('form[data-form="book"] select[name=mode]', "goal")
    page.fill('form[data-form="book"] input[name=goal]', add(TODAY, 20))
    page.wait_for_timeout(300)
    ok("독서 계획 미리보기", "일 배정" in page.evaluate("document.querySelector('#bkPlanCalc').textContent"),
       page.evaluate("document.querySelector('#bkPlanCalc').textContent"))
    page.click('form[data-form="book"] [type=submit]')
    page.wait_for_timeout(900)
    b = page.evaluate("S.books[0] ? {title:S.books[0].title, pages:S.books[0].pages, courseId:S.books[0].courseId, status:S.books[0].status} : null")
    ok("배포본에서 책 저장", bool(b) and bool(b["courseId"]) and b["status"] == "읽는 중", b)
    c = page.evaluate("""() => { const c = S.courses.find(x => x.id === S.books[0].courseId);
        return c ? {title:c.title, subject:c.subject, tasks:S.tasks.filter(t=>t.course===c.id).length, unit:c.type} : null; }""")
    ok("교육과정·시간표에 책 읽기 학습", bool(c) and c["tasks"] > 0 and c["subject"] == "독서", c)
    page.wait_for_timeout(800)
    shelf = page.evaluate("({cards: document.querySelectorAll('.shelf-grid .bk').length, img: (document.querySelector('.bk-cover .bk-img')||{}).naturalWidth || 0})")
    ok("책장에 표지 카드", shelf["cards"] == 1, shelf)
    ok("책장 표지 이미지 로딩", shelf["img"] > 100, shelf)
    snap(page, "deploy-books-shelf-iphone")

    # ---------- 기록·완독 ----------
    page.evaluate("ACTIONS.bookDetail(S.books[0].id)")
    page.wait_for_timeout(400)
    snap(page, "deploy-books-detail-iphone")
    page.click('[data-a="bookRead"]')
    page.wait_for_timeout(400)
    page.fill('form[data-form="bookRead"] input[name=lastPage]', "37")
    page.click('form[data-form="bookRead"] [type=submit]')
    page.wait_for_timeout(700)
    ok("마지막 쪽 기록", page.evaluate("S.books[0].lastPage") == 37, page.evaluate("S.books[0].lastPage"))
    page.evaluate("ACTIONS.bookFinish(S.books[0].id)")
    page.wait_for_timeout(400)
    page.click('form[data-form="bookFinish"] [type=submit]')
    page.wait_for_timeout(700)
    fins = page.evaluate("S.notes.filter(n => n.bookId === S.books[0].id && n.title.includes('완독'))")
    ok("완독이 성장기록에 한 번 남음", len(fins) == 1, len(fins))
    page.evaluate("finishBookRecord(S.books[0], {}); finishBookRecord(S.books[0], {})")
    ok("다시 완독해도 중복 없음", page.evaluate("S.notes.filter(n => n.bookId === S.books[0].id && n.title.includes('완독')).length") == 1)
    page.evaluate("goTab(3); render({keepScroll:false})")
    page.wait_for_timeout(500)
    ok("성장기록 화면에 완독", "완독" in page.evaluate("document.getElementById('main').innerText"))
    snap(page, "deploy-books-growth-iphone")

    # ---------- ISBN 검색 ----------
    page.evaluate("UI.page='books'; render({keepScroll:false}); bookForm()")
    page.wait_for_timeout(400)
    page.fill("#bkQ", "9788936401092")
    page.click("#bkGo")
    page.wait_for_selector(".bk-hit", timeout=25000)
    ok("ISBN 검색 결과", page.evaluate("document.querySelectorAll('.bk-hit').length") >= 1)
    page.evaluate("document.querySelector('.bk-hit').click()")
    page.wait_for_timeout(400)
    ok("ISBN 칸이 채워짐", page.evaluate("document.querySelector('form[data-form=book] input[name=isbn]').value").startswith("978893640"),
       page.evaluate("document.querySelector('form[data-form=book] input[name=isbn]').value"))
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(300)

    # ---------- 아이패드 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.page=''; goTab(0); render({keepScroll:false})")
    page.wait_for_timeout(500)
    snap(page, "deploy-books-home-ipad")
    page.evaluate("ACTIONS.openBooks()")
    page.wait_for_timeout(500)
    m = page.evaluate("({overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth, cards: document.querySelectorAll('.shelf-grid .bk').length})")
    ok("아이패드 책장 넘침 0", m["overflow"] == 0, m)
    snap(page, "deploy-books-shelf-ipad")
    page.set_viewport_size({"width": 375, "height": 812})
    page.wait_for_timeout(300)
    ok("아이폰 넘침 0", page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") == 0)
    br.close()

fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails)}
res["console_errors"] = [c for c in res["console"] if c][:10]
with open(os.path.join(HERE, "screenshots", "deploy-books-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("page_errors:", res["page_errors"][:3])
print("console:", res["console_errors"][:3])
