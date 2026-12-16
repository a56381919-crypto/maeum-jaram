"""마음자람홈스쿨 4단계 점검 — 나눔과 독서 (+ 화면 간결화).

로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.
  1) 나눔 항목 기본 5종 · 부모 편집/추가/삭제 · 기부 환산(별 100=500/1000/2000/직접) · 월 한도
  2) 7단계 나눔 흐름: 아이 항목 선택 → 별 선택 → 예상 금액 → 승인 요청(hold) → 부모 승인 →
     외부 기부 후 부모가 '실제 기부 완료' 기록(기부처·목적·실제 날짜·메모·실제 금액)
  3) 상태 구분(승인 대기/승인 완료/실제 기부 완료/반려/취소), 승인 대기·승인 완료 금액은
     누적 기부 실적·정원에 미포함, 취소·반려 시 별 즉시 반환, 중복·잔액 초과·월 한도 차단
  4) 아이 권한 차단(승인·반려·완료 기록·항목 편집·환산/한도·독서 별 설정·독서 프로젝트)
  5) 나눔의 정원: 실제 기부 완료마다 꽃·새싹·나비 추가, 참여 횟수·실제 누적 금액·활동 기록,
     자녀별 독립 표시(비교·순위 없음), 하단 메뉴 추가 없음, 소원함 내부에서 열림
  6) 자람책장 연동: 오늘의 독서 학습 ↔ 책장 기록, 독서(오늘/완독) 별 포인트·중복 지급 방지,
     동일 독서 기록 중복 입력 방지, 책으로 독서 프로젝트 등록·배움 여정 목표/진행률 표시
  7) 화면 간결화: 오늘 카드(그림·교재명·범위·별·체크), 중복 분량·진도율·메타 제거,
     체크 원 24~28px·터치 48px, 별 포인트 한 줄 칩, 자람책장 홈 읽는 중 중심,
     반복 슬로건 제거
  8) iPhone 375 · iPad 768 가로 넘침 0 · 깨진 이미지 0 · 콘솔/페이지 오류 0 · 예전 데이터/병합 호환

사용: LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu python3 tools/qa_stage4.py
결과: screenshots/stage4qa-report.json, screenshots/stage4qa-*.png
"""
import json, os, glob, copy, re, http.server, socketserver, threading, datetime as dt, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
PORT = 8164
BASE = "http://127.0.0.1:%d/" % PORT
CODE = "MJ-QA-STG4"
PAL = ["#FFDA59", "#F76D7C", "#69AFE0", "#72BF80", "#F49BB4"]

res = {"step": [], "console": [], "page_errors": [], "shots": [], "requests": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("  | " + str(extra)[:300] if not cond else ""))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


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
        p = self.path.split("?")[0]
        if p == "/api/books":
            return self._send({"ok": True, "items": []})
        if p == "/assets/app.js":
            js = open(os.path.join(HERE, "assets/app.js"), encoding="utf-8").read().replace("https://nwvnwhucpfjuplectnij.supabase.co", "")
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
    page.wait_for_timeout(120)
    path = os.path.join(HERE, "screenshots", name + ".png")
    page.screenshot(path=path)
    res["shots"].append(os.path.relpath(path, HERE))


def js(page, code):
    code = code.strip()
    if code.startswith("() =>") or code.startswith("async () =>"):
        return page.evaluate(code)
    return page.evaluate("() => (" + code + ")")


def txt(page):
    return page.evaluate("document.getElementById('main').innerText")


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def modal_open(page):
    return page.evaluate("!!document.querySelector('#modal') && document.querySelector('#modal').open")


def overflow(page):
    return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


def sheet_overflow(page):
    return page.evaluate("""() => { const d = document.querySelector('#modal'); const s = d && d.querySelector('.sheet');
        return s ? Math.max(0, s.scrollWidth - s.clientWidth) : 0; }""")


def broken_images(page):
    page.wait_for_timeout(450)
    return page.evaluate("""() => [...document.querySelectorAll('img')].filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src'))""")


# ---------- 0) 파일 검사 ----------
css = open(os.path.join(HERE, "assets", "styles.css"), encoding="utf-8").read()
appjs = open(os.path.join(HERE, "assets", "app.js"), encoding="utf-8").read()
viewsjs = open(os.path.join(HERE, "assets", "views.js"), encoding="utf-8").read()
formsjs = open(os.path.join(HERE, "assets", "forms.js"), encoding="utf-8").read()
ok("4단계 나눔·독서 코드 반영",
   all(x in appjs for x in ["READ_DEFAULT", "function cleanShareCfg(", "function shareWon(", "function shareMonthCommitted(", "function syncReadingDayPoint(", "function syncBookFinishPoint(", "function ensureBookProject(", "function bookProjectOf(", "GARDEN_ARTS"])
   and all(x in viewsjs for x in ["function shareSectionHtml(", "function shareReqRow(", "function shareItemCard(", "function gardenView(", "function shareStatusChip(", "나눔으로 피어난 꽃", "나눔 참여 횟수", "실제 누적 기부 금액", "나눔 활동 기록", "garden-butterfly"])
   and all(x in formsjs for x in ["function shareItemFormSheet(", "function shareCfgSheet(", "function readCfgSheet(", "function shareAskSheet(", "function shareRejectSheet(", "function shareDoneSheet(", "function bookProjectSheet(", "FORMS.shareAsk =", "FORMS.shareDone =", "FORMS.shareCfg =", "FORMS.readCfg =", "FORMS.bookProject =", "shareApprove:", "shareReject:", "shareCancel:", "shareDone:", "gardenOpen:", "gardenBack:", "shareGo:", "shareItemForm:", "shareItemDelete:", "bookProject:"])
   and all(x in css for x in [".share-item", ".share-req", ".garden-plot", ".garden-summary", ".tick-dot", ".shelf-home.compact", ".star-band"]))
ok("기본 나눔 항목 5종 코드", all(x in appjs for x in ["어려운 이웃 돕기", "따뜻한 한 끼 나누기", "도움이 필요한 친구에게 책 선물하기", "지구촌 어린이 돕기", "직접 정한 나눔 활동"]))
ok("독서 프로젝트·독서 별 코드", all(x in appjs for x in ["read:day:", "read:book:", "독서 별 포인트"]))

NEW_SVG = ["garden-butterfly", "garden-pot", "garden-flower-pink", "garden-flower-yellow", "garden-flower-blue"]
svg_ok = True
svg_msgs = []
for k in NEW_SVG:
    f = os.path.join(HERE, "assets", "illus", k + ".svg")
    if not os.path.exists(f):
        svg_ok = False; svg_msgs.append(k + " 없음"); continue
    raw = open(f, encoding="utf-8").read()
    try:
        ET.fromstring(raw)
    except Exception:
        svg_ok = False; svg_msgs.append(k + " XML"); continue
    used = [c for c in PAL if c.lower() in raw.lower()]
    if 'stroke="#303030"' not in raw or not (1 <= len(used) <= 4) or re.search(r'href="https?://|url\(', raw):
        svg_ok = False; svg_msgs.append((k, used))
ok("정원 손그림 SVG 5종(#303030 외곽선·팔레트·외부링크 없음)", svg_ok, svg_msgs)


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.on("request", lambda q: res["requests"].append(q.url))
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(500)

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
    kids = js(page, "S.kids.map(k => k.id)")
    hamin, jiu = kids[0], kids[1]
    ok("가족·아이 2명 생성", len(kids) == 2, kids)
    ok("기본값: 나눔 항목 5종·별 100개=500원·월 한도 없음·독서 별 5/30·기존 별 설정 유지",
       js(page, "({items: shareItemList().map(i => i.title), n: shareItemList().length, cfg: shareCfg(), read: readCfg(), pcfg: pointCfg(), wishes: S.wishes.length})") ==
       {"items": ["어려운 이웃 돕기", "따뜻한 한 끼 나누기", "도움이 필요한 친구에게 책 선물하기", "지구촌 어린이 돕기", "직접 정한 나눔 활동"],
        "n": 5, "cfg": {"basisStars": 100, "basisKrw": 500, "monthlyLimit": 0}, "read": {"day": 5, "finish": 30},
        "pcfg": {"task": 5, "allToday": 10, "p25": 20, "p50": 30, "p75": 50, "p100": 100}, "wishes": 5},
       js(page, "({items: shareItemList().map(i => i.title), n: shareItemList().length, cfg: shareCfg(), read: readCfg(), pcfg: pointCfg(), wishes: S.wishes.length})"))

    # 교재 등록 후 별 모으기 (하민: 수학 total 8 daily 2 → 4개 완료 시 230개)
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(300)
    page.select_option('form[data-form=quickPlan] select[name=child]', hamin)
    page.select_option('form[data-form=quickPlan] select[name=subject]', '수학')
    page.fill('form[data-form=quickPlan] input[name=title]', '수학 기초')
    page.click('form[data-form=quickPlan] input[name=method][value=finish]')
    page.wait_for_timeout(150)
    page.fill('form[data-form=quickPlan] input[name=total]', '8')
    page.fill('form[data-form=quickPlan] input[name=daily]', '2')
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(500)
    page.evaluate("""() => { const c = S.courses.find(c => c.title === '수학 기초'); S.tasks.filter(t => t.course === c.id).forEach(t => { if (t.status !== 'done') completeTask(t); }); S.stamp = Date.now(); saveLocalOnly(); render({keepScroll:false}); }""")
    page.wait_for_timeout(300)
    earned0 = js(page, "pointEarned('%s')" % hamin)
    ok("하민 기본 별 포인트 적립(학습 4·오늘 완료·여정 25/50/75/100)", earned0 == 230, earned0)
    ok("지우는 아직 0개(자녀별 독립)", js(page, "pointEarned('%s') === 0" % jiu))

    # ---------- 2) 부모: 나눔 항목 편집·추가·삭제 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    wish0 = page.evaluate("""() => ({ groups: document.querySelectorAll('.wish-group').length, tiles: document.querySelectorAll('.wish-tile').length,
        items: document.querySelectorAll('.wish-item').length, shareItems: document.querySelectorAll('.share-item').length,
        garden: !!document.querySelector('[data-a=gardenOpen]'), shareGo: !!document.querySelector('[data-a=shareGo]'),
        cfg: !!document.querySelector('[data-a=shareCfgForm]'), add: !!document.querySelector('[data-a=shareItemForm]'),
        text: document.getElementById('main').innerText })""")
    ok("소원함: 2열(나/이웃) 틀 유지 + 나눔의 정원/따뜻한 나눔 카드가 버튼으로 열림",
       wish0["groups"] == 2 and wish0["tiles"] == 2 and wish0["items"] == 5 and wish0["shareItems"] == 5 and wish0["garden"] and wish0["shareGo"], wish0)
    ok("소원함 이웃 영역: 나눔 항목 5종·환산/한도·항목 추가·정원 안내", all(x in wish0["text"] for x in ["이웃을 위한 나눔", "어려운 이웃 돕기", "따뜻한 한 끼 나누기", "책 선물하기", "지구촌 어린이 돕기", "직접 정한 나눔 활동", "환산·한도 설정", "+ 나눔 항목", "별 100개 = 500원"]), wish0["text"][:200])
    ok("하단 메뉴는 여전히 4개(나눔 메뉴 추가 없음)", js(page, "document.querySelectorAll('#nav button').length === 4 && !document.getElementById('nav').innerText.includes('나눔')"))
    snap(page, "stage4qa-wish-parent-iphone")
    page.evaluate("document.getElementById('shareSection').scrollIntoView({block:'start'})")
    page.wait_for_timeout(300)
    snap(page, "stage4qa-share-parent-iphone")
    page.evaluate("window.scrollTo(0, 0)")

    page.evaluate("ACTIONS.shareItemForm('')")
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareItem] input[name=title]', '겨울 김장 나누기')
    page.fill('form[data-form=shareItem] input[name=memo]', '이웃과 함께해요')
    page.click('form[data-form=shareItem] input[name=icon][value=share-meal]')
    page.click('form[data-form=shareItem] [type=submit]')
    page.wait_for_timeout(400)
    added = js(page, "shareItemList().find(i => i.title === '겨울 김장 나누기')")
    ok("부모: 나눔 항목 직접 추가", bool(added) and js(page, "shareItemList().length === 6") and added["icon"] == "share-meal", added)
    page.evaluate("ACTIONS.shareItemForm('%s')" % added["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareItem] input[name=title]', '겨울 김장 나누기 (수정)')
    page.click('form[data-form=shareItem] input[name=icon][value=share-donate]')
    page.click('form[data-form=shareItem] [type=submit]')
    page.wait_for_timeout(400)
    ok("부모: 나눔 항목 편집", js(page, "shareItemOf('%s').title === '겨울 김장 나누기 (수정)' && shareItemOf('%s').icon === 'share-donate'" % (added["id"], added["id"])))
    page.evaluate("ACTIONS.shareItemDelete('%s')" % added["id"])
    page.wait_for_timeout(300)
    page.click('[data-a="confirmOk"]')
    page.wait_for_timeout(400)
    ok("부모: 나눔 항목 삭제(기본 5종 유지)", js(page, "shareItemList().length === 5 && !shareItemOf('%s')" % added["id"]))

    # ---------- 3) 부모: 기부 환산·월 한도 설정 ----------
    page.evaluate("ACTIONS.shareCfgForm()")
    page.wait_for_timeout(300)
    cfgform = page.evaluate("""() => { const f = document.querySelector('form[data-form=shareCfg]'); if (!f) return null;
        return { presets: [...f.querySelectorAll('[name=preset]')].map(x => x.value), stars: f.elements.basisStars.value, limit: f.elements.monthlyLimit.value,
                 text: document.querySelector('#modal').innerText }; }""")
    ok("환산·한도 양식: 500/1,000/2,000/직접 입력 + 기준 별·월 한도", cfgform and cfgform["presets"] == ["500", "1000", "2000", "custom"] and cfgform["stars"] == "100" and cfgform["limit"] == "0", cfgform)
    page.check('form[data-form=shareCfg] input[name=preset][value="1000"]')
    page.fill('form[data-form=shareCfg] input[name=monthlyLimit]', "1500")
    page.click('form[data-form=shareCfg] [type=submit]')
    page.wait_for_timeout(400)
    ok("부모: 별 100개 = 1,000원 · 월 한도 1,500원 저장", js(page, "shareCfg()") == {"basisStars": 100, "basisKrw": 1000, "monthlyLimit": 1500}, js(page, "shareCfg()"))

    # ---------- 4) 아이: 나눔 신청(별 선택·예상 금액·hold·중복/초과/한도 차단) ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    kid_wish = page.evaluate("""() => ({ items: document.querySelectorAll('.share-item').length, asks: document.querySelectorAll('[data-a=shareAsk]').length,
        edits: document.querySelectorAll('[data-a=shareItemForm]').length, cfgBtn: document.querySelectorAll('[data-a=shareCfgForm]').length,
        text: document.getElementById('main').innerText })""")
    ok("아이 소원함: 나눔 항목 5종에 '나눔 신청' 버튼, 부모 편집·설정 버튼 없음",
       kid_wish["items"] == 5 and kid_wish["asks"] == 5 and kid_wish["edits"] == 0 and kid_wish["cfgBtn"] == 0, kid_wish)
    ok("아이 소원함 안내: 별 100개 = 1,000원 · 지금 별 230개(약 2,300원) · 이번 달 남은 한도 1,500원",
       "별 100개 = 1,000원" in kid_wish["text"] and "지금 별 230개" in kid_wish["text"] and "이번 달 남은 한도 1,500원" in kid_wish["text"], kid_wish["text"][:240])
    snap(page, "stage4qa-wish-kid-iphone")
    page.evaluate("document.getElementById('shareSection').scrollIntoView({block:'start'})")
    page.wait_for_timeout(300)
    snap(page, "stage4qa-share-kid-iphone")
    page.evaluate("window.scrollTo(0, 0)")

    items = js(page, "shareItemList().map(i => i.id)")
    bal_before = js(page, "pointBalance('%s')" % hamin)
    page.evaluate("ACTIONS.shareAsk('%s')" % items[0])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "80")
    page.wait_for_timeout(120)
    calc = page.inner_text("#shareAskCalc")
    ok("나눔 신청 양식: 사용할 별 선택 → 예상 기부 금액 800원 표시", "예상 기부 금액 800원" in calc, calc)
    snap(page, "stage4qa-share-ask-iphone")
    page.fill('form[data-form=shareAsk] textarea[name=note]', '겨울에 어려운 이웃이 따뜻했으면 좋겠어요')
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(450)
    reqA = js(page, "shareReqList()[0]")
    mid = js(page, "({pend: sharePending('%s'), avail: pointAvailable('%s'), bal: pointBalance('%s'), done: shareDoneWon('%s'), cnt: shareDoneCount('%s')})" % (hamin, hamin, hamin, hamin, hamin))
    ok("승인 요청 → 승인 대기·별 80개 hold(잔액 유지·쓸 수 있는 별만 감소)·누적 0",
       reqA["status"] == "pending" and reqA["charged"] == 0 and reqA["stars"] == 80 and reqA["estWon"] == 800 and reqA["childNote"].startswith("겨울에")
       and mid["pend"] == 80 and mid["bal"] == bal_before and mid["avail"] == bal_before - 80 and mid["done"] == 0 and mid["cnt"] == 0, (reqA, mid))
    ok("아이 소원함 '내 나눔 신청'에 승인 대기·신청 취소 표시",
       "승인 대기" in txt(page) and "신청 취소" in txt(page) and "어려운 이웃 돕기" in txt(page))

    # 같은 항목 중복 신청 차단
    page.evaluate("ACTIONS.shareAsk('%s')" % items[0])
    page.wait_for_timeout(300)
    dup_ui = page.evaluate("""() => { const f = document.querySelector('form[data-form=shareAsk]'); return f ? { dis: f.querySelector('[type=submit]').disabled, text: document.querySelector('#modal').innerText } : null; }""")
    ok("같은 나눔 항목은 중복 신청 버튼 잠김·안내", dup_ui and dup_ui["dis"] and "이미 신청해서 처리 중" in dup_ui["text"], dup_ui)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(150)

    # 잔액 초과 차단
    page.evaluate("ACTIONS.shareAsk('%s')" % items[1])
    page.wait_for_timeout(300)
    page.evaluate("() => { const f = document.querySelector('form[data-form=shareAsk]'); f.elements.stars.value = 151; }")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(350)
    err = page.evaluate("() => (document.querySelector('form[data-form=shareAsk] .form-err') || {}).innerText || ''")
    ok("쓸 수 있는 별 초과 신청 거절(잔액 초과 방지)", "부족해요" in err and js(page, "shareReqList().length === 1"), err)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(150)

    # 월 한도 초과 차단
    page.evaluate("ACTIONS.shareAsk('%s')" % items[1])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "80")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(350)
    err = page.evaluate("() => (document.querySelector('form[data-form=shareAsk] .form-err') || {}).innerText || ''")
    ok("월 한도 초과 신청 차단(1,500원 한도·남은 700원 안내)", "한도" in err and "1,500원" in err and "700원" in err and js(page, "shareReqList().length === 1"), err)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(150)

    # 40개=400원 신청 (한도 안) → 아이가 취소 → 별 반환
    page.evaluate("ACTIONS.shareAsk('%s')" % items[1])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "40")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(400)
    reqB = js(page, "shareReqList().find(r => r.itemId === '%s')" % items[1])
    ok("40개=400원 신청 → 두 번째 승인 대기(월 누적 1,200원)", bool(reqB) and reqB["status"] == "pending" and reqB["estWon"] == 400 and js(page, "sharePending('%s') === 120" % hamin), reqB)
    page.evaluate("ACTIONS.shareCancel('%s')" % reqB["id"])
    page.wait_for_timeout(400)
    canc = js(page, "({r: shareReqOf('%s'), pend: sharePending('%s'), avail: pointAvailable('%s'), committed: shareMonthCommitted('%s')})" % (reqB["id"], hamin, hamin, hamin))
    ok("아이 신청 취소 → 상태 취소·예약 별 즉시 반환(묶임 80→0 추가분)",
       canc["r"]["status"] == "canceled" and canc["r"]["charged"] == 0 and canc["pend"] == 80 and canc["avail"] == bal_before - 80 and canc["committed"] == 800, (canc["r"]["status"], canc["pend"], canc["avail"], canc["committed"]))

    # 다시 40개 신청 → 부모 반려 → 별 반환
    page.evaluate("ACTIONS.shareAsk('%s')" % items[1])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "40")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(400)
    reqB2 = js(page, "shareReqList().filter(r => r.itemId === '%s' && r.status === 'pending')[0]" % items[1])
    ok("취소 뒤 같은 항목 다시 신청 가능", bool(reqB2) and js(page, "sharePending('%s') === 120" % hamin), reqB2)

    # ---------- 5) 부모: 승인·반려·실제 기부 완료 기록 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(450)
    par_wish = page.evaluate("""() => ({ rows: document.querySelectorAll('.share-req').length, approve: document.querySelectorAll('[data-a=shareApprove]').length,
        reject: document.querySelectorAll('[data-a=shareReject]').length, text: document.getElementById('main').innerText })""")
    ok("부모 소원함: 나눔 신청 관리 · 승인 대기 2건 승인/반려 버튼", par_wish["rows"] >= 2 and par_wish["approve"] == 2 and par_wish["reject"] == 2 and "나눔 신청 관리" in par_wish["text"], par_wish)
    snap(page, "stage4qa-wish-parent-reqs-iphone")

    page.evaluate("ACTIONS.shareApprove('%s')" % reqA["id"])
    page.wait_for_timeout(400)
    appA = js(page, "({r: shareReqOf('%s'), bal: pointBalance('%s'), spent: shareSpent('%s'), pend: sharePending('%s'), done: shareDoneWon('%s'), cnt: shareDoneCount('%s')})" % (reqA["id"], hamin, hamin, hamin, hamin, hamin))
    ok("부모 승인 → '승인 완료'·별 80개 확정 차감·아직 실제 기부 전이라 누적 0·정원 꽃 0",
       appA["r"]["status"] == "approved" and appA["r"]["charged"] == 1 and appA["r"]["approvedAt"] > 0 and appA["bal"] == bal_before - 80 and appA["spent"] == 80 and appA["done"] == 0 and appA["cnt"] == 0, appA)

    # 승인 완료 상태에서는 아이 화면에 '승인 완료 · 기부를 기다려요'
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(350)
    ok("승인 완료 상태 구분 표시(승인 대기/승인 완료)", "승인 완료" in txt(page) and "승인 대기" in txt(page))
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(350)

    # 부모 반려 (사유)
    page.evaluate("ACTIONS.shareReject('%s')" % reqB2["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareReject] textarea[name=memo]', '이번 달은 한 끼 나누기로 모아요')
    page.click('form[data-form=shareReject] [type=submit]')
    page.wait_for_timeout(400)
    rej = js(page, "({r: shareReqOf('%s'), pend: sharePending('%s'), avail: pointAvailable('%s'), committed: shareMonthCommitted('%s')})" % (reqB2["id"], hamin, hamin, hamin))
    ok("부모 반려 → 상태 반려·사유 저장·예약 별 즉시 반환(월 누적 1,200→800)",
       rej["r"]["status"] == "rejected" and rej["r"]["charged"] == 0 and rej["r"]["memo"].startswith("이번 달") and rej["pend"] == 0 and rej["avail"] == bal_before - 80 and rej["committed"] == 800, (rej["r"]["status"], rej["pend"], rej["avail"], rej["committed"]))

    # 실제 기부 완료 기록 (A) — 필수값 검증 → 저장
    page.evaluate("ACTIONS.shareDone('%s')" % reqA["id"])
    page.wait_for_timeout(300)
    done_form = page.evaluate("""() => { const f = document.querySelector('form[data-form=shareDone]'); if (!f) return null;
        return { org: !!f.elements.org, purpose: !!f.elements.purpose, realDate: !!f.elements.realDate, memo: !!f.elements.memo, actualWon: !!f.elements.actualWon, text: document.querySelector('#modal').innerText }; }""")
    ok("실제 기부 완료 기록 양식: 기부처·기부 목적·실제 기부 날짜·나눔 활동 메모·실제 금액", done_form and all([done_form["org"], done_form["purpose"], done_form["realDate"], done_form["memo"], done_form["actualWon"]]), done_form)
    page.click('form[data-form=shareDone] [type=submit]')
    page.wait_for_timeout(300)
    err = page.evaluate("() => (document.querySelector('form[data-form=shareDone] .form-err') || {}).innerText || ''")
    ok("기부처 없이 완료 기록 거절", "기부처" in err, err)
    page.fill('form[data-form=shareDone] input[name=org]', '나주시사회복지협의회')
    page.fill('form[data-form=shareDone] input[name=purpose]', '어려운 이웃 겨울나기')
    page.fill('form[data-form=shareDone] input[name=realDate]', TODAY)
    page.fill('form[data-form=shareDone] input[name=actualWon]', "375")
    page.fill('form[data-form=shareDone] textarea[name=memo]', '함께 마음을 모았어요')
    page.click('form[data-form=shareDone] [type=submit]')
    page.wait_for_timeout(450)
    doneA = js(page, "({r: shareReqOf('%s'), done: shareDoneWon('%s'), cnt: shareDoneCount('%s'), bal: pointBalance('%s')})" % (reqA["id"], hamin, hamin, hamin))
    ok("실제 기부 완료 기록 → 상태 done·기부처/목적/날짜/메모/실제 금액 375원 저장·누적 375원·꽃 1송이",
       doneA["r"]["status"] == "done" and doneA["r"]["org"] == "나주시사회복지협의회" and doneA["r"]["purpose"] == "어려운 이웃 겨울나기" and doneA["r"]["realDate"] == TODAY
       and doneA["r"]["memo"] == "함께 마음을 모았어요" and doneA["r"]["actualWon"] == 375 and doneA["r"]["charged"] == 1 and doneA["done"] == 375 and doneA["cnt"] == 1 and doneA["bal"] == bal_before - 80, doneA)

    # 완료된 신청은 취소할 수 없음
    page.evaluate("ACTIONS.shareCancel('%s')" % reqA["id"])
    page.wait_for_timeout(300)
    ok("실제 기부 완료된 나눔은 취소되지 않음", js(page, "shareReqOf('%s').status === 'done'" % reqA["id"]) and "취소할 수" in page.inner_text("#toast"), page.inner_text("#toast"))

    # 월 한도 5,000원으로 올리기
    page.evaluate("ACTIONS.shareCfgForm()")
    page.wait_for_timeout(300)
    page.check('form[data-form=shareCfg] input[name=preset][value="1000"]')
    page.fill('form[data-form=shareCfg] input[name=monthlyLimit]', "5000")
    page.click('form[data-form=shareCfg] [type=submit]')
    page.wait_for_timeout(350)
    ok("부모: 월 한도 5,000원으로 변경", js(page, "shareCfg().monthlyLimit === 5000 && shareCfg().basisKrw === 1000"))

    # 두 번째 나눔 (C): 따뜻한 한 끼 나누기 40개=400원 → 승인 → 완료
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.shareAsk('%s')" % items[1])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "40")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(400)
    reqC = js(page, "shareReqList().find(r => r.itemId === '%s' && r.status === 'pending')" % items[1])
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.shareApprove('%s')" % reqC["id"])
    page.wait_for_timeout(350)
    ok("두 번째 나눔 승인 → 승인 완료(누적은 아직 375원·꽃 1송이)",
       js(page, "shareReqOf('%s').status === 'approved' && shareDoneWon('%s') === 375 && shareDoneCount('%s') === 1" % (reqC["id"], hamin, hamin)))
    page.evaluate("ACTIONS.shareDone('%s')" % reqC["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareDone] input[name=org]', '광주사회복지공동모금회')
    page.fill('form[data-form=shareDone] input[name=purpose]', '따뜻한 한 끼 나누기')
    page.fill('form[data-form=shareDone] input[name=realDate]', TODAY)
    page.fill('form[data-form=shareDone] textarea[name=memo]', '한 끼의 온기를 담았어요')
    page.click('form[data-form=shareDone] [type=submit]')
    page.wait_for_timeout(400)
    ok("두 번째 실제 기부 완료(기본 금액 400원) → 누적 775원·꽃 2송이", js(page, "shareReqOf('%s').status === 'done' && shareReqOf('%s').actualWon === 400 && shareDoneWon('%s') === 775 && shareDoneCount('%s') === 2" % (reqC["id"], reqC["id"], hamin, hamin)), js(page, "({w: shareDoneWon('%s'), c: shareDoneCount('%s'), aw: shareReqOf('%s').actualWon})" % (hamin, hamin, reqC["id"])))

    # 세 번째 나눔 (D): 책 선물하기 50개=500원 → 승인 → 완료(어제 날짜)
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.shareAsk('%s')" % items[2])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "50")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(400)
    reqD = js(page, "shareReqList().find(r => r.itemId === '%s' && r.status === 'pending')" % items[2])
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.shareApprove('%s')" % reqD["id"])
    page.wait_for_timeout(350)
    page.evaluate("ACTIONS.shareDone('%s')" % reqD["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareDone] input[name=org]', '지구촌 아이들 책나눔 후원')
    page.fill('form[data-form=shareDone] input[name=purpose]', '책과 학용품 선물')
    page.fill('form[data-form=shareDone] input[name=realDate]', add(TODAY, -1))
    page.fill('form[data-form=shareDone] textarea[name=memo]', '작은 정성을 보탰어요')
    page.click('form[data-form=shareDone] [type=submit]')
    page.wait_for_timeout(400)
    ok("세 번째 실제 기부 완료 → 누적 1,275원·꽃 3송이", js(page, "shareReqOf('%s').status === 'done' && shareDoneWon('%s') === 1275 && shareDoneCount('%s') === 3" % (reqD["id"], hamin, hamin)))

    # 네 번째 (E): 승인 대기 → 아이 취소 / 다섯 번째 (F): 승인 → 부모 승인 취소
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.shareAsk('%s')" % items[3])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "10")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(350)
    reqE = js(page, "shareReqList().find(r => r.itemId === '%s' && r.status === 'pending')" % items[3])
    before_e = js(page, "pointAvailable('%s')" % hamin)
    page.evaluate("ACTIONS.shareCancel('%s')" % reqE["id"])
    page.wait_for_timeout(350)
    ok("네 번째 신청 취소 → 별 10개 즉시 반환",
       js(page, "shareReqOf('%s').status === 'canceled' && pointAvailable('%s') === %d + 10" % (reqE["id"], hamin, before_e)), js(page, "({s: shareReqOf('%s').status, av: pointAvailable('%s')})" % (reqE["id"], hamin)))
    page.evaluate("ACTIONS.shareAsk('%s')" % items[4])
    page.wait_for_timeout(300)
    page.fill('form[data-form=shareAsk] input[name=stars]', "15")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(350)
    reqF = js(page, "shareReqList().find(r => r.itemId === '%s' && r.status === 'pending')" % items[4])
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.shareApprove('%s')" % reqF["id"])
    page.wait_for_timeout(350)
    bal_after_f = js(page, "pointBalance('%s')" % hamin)
    page.evaluate("ACTIONS.shareCancel('%s')" % reqF["id"])
    page.wait_for_timeout(350)
    canc_f = js(page, "({s: shareReqOf('%s').status, ch: shareReqOf('%s').charged, bal: pointBalance('%s'), avail: pointAvailable('%s'), spent: shareSpent('%s')})" % (reqF["id"], reqF["id"], hamin, hamin, hamin))
    ok("승인된 나눔 신청을 부모가 취소 → 별 15개 즉시 반환(확정 차감 해제)",
       canc_f["s"] == "canceled" and canc_f["ch"] == 0 and canc_f["bal"] == bal_after_f + 15 and canc_f["spent"] == 170, canc_f)

    # 최종 회계
    fin = js(page, "({earn: pointEarned('%s'), spent: shareSpent('%s'), wishSpent: pointSpent('%s'), bal: pointBalance('%s'), avail: pointAvailable('%s'), pend: pointPending('%s') + sharePending('%s'), done: shareDoneWon('%s'), cnt: shareDoneCount('%s')})" % (hamin, hamin, hamin, hamin, hamin, hamin, hamin, hamin, hamin))
    ok("나눔 회계: 누적 1,275원·3송이·쓴 별 170개·잔액 60개·대기 0",
       fin["done"] == 1275 and fin["cnt"] == 3 and fin["spent"] == 170 and fin["bal"] == fin["earn"] - 170 and fin["bal"] == 60 and fin["avail"] == 60 and fin["pend"] == 0, fin)

    # ---------- 6) 나눔의 정원 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='garden'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    g_kid = page.evaluate("""() => ({ h1: (document.querySelector('#main h1') || {}).innerText || '', back: !!document.querySelector('[data-a=gardenBack]'),
        stats: (document.querySelector('.garden-stats') || {}).innerText || '', plants: document.querySelectorAll('.garden-plant').length,
        flies: document.querySelectorAll('.garden-butterfly').length, records: document.querySelectorAll('.garden-record').length,
        plantKeys: [...document.querySelectorAll('.garden-plant img')].map(i => i.getAttribute('data-illus')),
        balls: [...document.querySelectorAll('.garden-plant img, .garden-butterfly img')].every(i => i.complete && i.naturalWidth > 0),
        text: document.getElementById('main').innerText })""")
    ok("나눔의 정원: 소원함 안에서 열림(뒤로 가기) · 제목·꽃 3송이·참여 3번·누적 1,275원",
       g_kid["h1"] == "나눔의 정원" and g_kid["back"] and "나눔으로 피어난 꽃" in g_kid["stats"] and "3송이" in g_kid["stats"]
       and "나눔 참여 횟수" in g_kid["stats"] and "3번" in g_kid["stats"] and "실제 누적 기부 금액" in g_kid["stats"] and "1,275원" in g_kid["stats"], g_kid)
    ok("정원 그림: 실제 기부 완료마다 꽃·새싹·나비 추가(3그루·나비 2마리 이상·이미지 정상)",
       g_kid["plants"] == 3 and g_kid["flies"] >= 2 and g_kid["balls"] and len(set(g_kid["plantKeys"])) >= 2 and g_kid["plantKeys"][0] in ["grow-flower", "grow-sprout", "garden-flower-pink", "grow-leaf", "garden-flower-yellow", "garden-bud", "garden-flower-blue"], g_kid["plantKeys"])
    ok("나눔 활동 기록 3건: 기부처·날짜·메모 표시", g_kid["records"] == 3 and all(x in g_kid["text"] for x in ["나눔 활동 기록", "나주시사회복지협의회", "광주사회복지공동모금회", "지구촌 아이들 책나눔 후원", "함께 마음을 모았어요", "한 끼의 온기를 담았어요", "작은 정성을 보탰어요"]), g_kid["text"][:300])
    ok("정원 화면: 형제자매 비교·순위 없음", all(x not in g_kid["text"] for x in ["순위", "등수", "1위", "비교"]))
    snap(page, "stage4qa-garden-kid-iphone")

    # 부모: 자녀별 독립 표시 (지우는 0송이·불이익 없음)
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='garden'; UI.gardenKid='%s'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(400)
    par_g = page.evaluate("""() => ({ tabs: [...document.querySelectorAll('[data-a=gardenKid]')].map(b => b.innerText), plants: document.querySelectorAll('.garden-plant').length, text: document.getElementById('main').innerText })""")
    ok("부모 정원: 자녀 선택 탭(하민·지우)·하민 정원 3송이", par_g["tabs"] == ["하민", "지우"] and par_g["plants"] == 3, par_g["tabs"])
    page.click('[data-a="gardenKid"][data-id="%s"]' % jiu)
    page.wait_for_timeout(400)
    g_jiu = page.evaluate("""() => ({ plants: document.querySelectorAll('.garden-plant').length, stats: (document.querySelector('.garden-stats') || {}).innerText || '', text: document.getElementById('main').innerText })""")
    ok("지우 정원: 독립 표시 0송이·0원·따뜻한 빈 안내(불이익·비교 없음)",
       g_jiu["plants"] == 0 and "0송이" in g_jiu["stats"] and "0원" in g_jiu["stats"] and "아직 정원에 핀 꽃이 없어요" in g_jiu["text"] and all(x not in g_jiu["text"] for x in ["순위", "1위"]), (g_jiu["plants"], g_jiu["stats"]))
    snap(page, "stage4qa-garden-parent-iphone")
    page.evaluate("ACTIONS.gardenBack()")
    page.wait_for_timeout(300)
    ok("정원 뒤로 가기 → 소원함", js(page, "UI.page") == "wish" and "소원함" in txt(page))

    # ---------- 7) 아이 권한 차단 ----------
    # 지우에게도 별을 모아 주고(영어 단어 2일 완주) 부모가 대신 대기 신청 하나 만들기
    page.evaluate("""() => { const rec = quickCourseRecord({ child: '%s', subject: '영어', title: '영어 단어', type: '페이지형', assign: 'daily', start: TODAY(), total: 2, daily: 1, weekly: 1, days: [0,1,2,3,4,5,6], minutes: 20 });
        registerQuickCourse(rec); const c = S.courses.find(c => c.title === '영어 단어');
        S.tasks.filter(t => t.course === c.id).forEach(t => { if (t.status !== 'done') completeTask(t); });
        S.stamp = Date.now(); saveLocalOnly(); render({keepScroll:false}); }""" % jiu)
    page.wait_for_timeout(350)
    ok("지우도 자기 학습으로 별 적립(자녀별 독립)", js(page, "pointBalance('%s') >= 10" % jiu), js(page, "pointBalance('%s')" % jiu))
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.homeChild='%s'; UI.page='wish'; render({keepScroll:false})" % jiu)
    page.wait_for_timeout(250)
    page.evaluate("ACTIONS.shareAsk('%s')" % items[0])
    page.wait_for_timeout(250)
    page.fill('form[data-form=shareAsk] input[name=stars]', "10")
    page.click('form[data-form=shareAsk] [type=submit]')
    page.wait_for_timeout(350)
    reqJ = js(page, "shareReqList().find(r => r.child === '%s' && r.status === 'pending')" % jiu)

    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.page='wish'; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(350)
    before = js(page, "JSON.stringify({i: shareItemList().map(x => [x.id, x.title, x.icon]), c: shareCfg(), r: shareReqList().map(x => [x.id, x.status, x.charged]), d: readCfg(), g: S.goals.length})")
    attempted = []
    for name in ["shareApprove", "shareReject", "shareDone", "shareCfgForm", "shareItemForm", "shareItemDelete", "readCfgForm"]:
        arg = reqJ["id"] if name in ("shareApprove", "shareReject", "shareDone") else (items[0] if name in ("shareItemForm", "shareItemDelete") else "")
        page.evaluate("ACTIONS.close(); ACTIONS.%s('%s')" % (name, arg))
        page.wait_for_timeout(160)
        attempted.append((name, modal_open(page), page.inner_text("#toast")))
    after = js(page, "JSON.stringify({i: shareItemList().map(x => [x.id, x.title, x.icon]), c: shareCfg(), r: shareReqList().map(x => [x.id, x.status, x.charged]), d: readCfg(), g: S.goals.length})")
    ok("아이 역할: 승인·반려·완료·항목 편집·환산/한도·독서 별 설정 모두 차단(시트 안 열림·부모님 안내·상태 불변)",
       all(not m and "부모님" in t for _, m, t in attempted) and before == after, attempted)
    page.evaluate("ACTIONS.close(); ACTIONS.shareCancel('%s')" % reqJ["id"])
    page.wait_for_timeout(300)
    ok("아이 역할: 다른 아이의 나눔 신청은 취소하지 못함", js(page, "shareReqOf('%s').status === 'pending'" % reqJ["id"]) and "내 나눔 신청만" in page.inner_text("#toast"))
    # 정리(부모가 지우 대기 신청 취소)
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false}); ACTIONS.shareCancel('%s')" % reqJ["id"])
    page.wait_for_timeout(300)
    ok("부모는 미승인 나눔 신청을 취소할 수 있음(지우 신청 정리)", js(page, "shareReqOf('%s').status === 'canceled'" % reqJ["id"]))

    # ---------- 8) 자람책장 연동 — 오늘 독서·별 포인트·중복 방지 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; UI.homeChild=''; render({keepScroll:false}); ACTIONS.bookForm()")
    page.wait_for_timeout(350)
    page.fill('form[data-form=book] input[name=title]', '몽실 언니')
    page.fill('form[data-form=book] input[name=pages]', '100')
    page.select_option('form[data-form=book] select[name=child]', label='하민')
    page.select_option('form[data-form=book] select[name=mode]', 'pages')
    page.wait_for_timeout(150)
    page.fill('form[data-form=book] input[name=perDay]', '10')
    page.evaluate("() => { document.querySelectorAll('form[data-form=book] input[name=days]').forEach(c => { c.checked = true; }); }")
    page.click('form[data-form=book] [type=submit]')
    page.wait_for_timeout(600)
    b1 = js(page, "S.books.find(b => b.title === '몽실 언니')")
    ok("책장에 '몽실 언니' 등록(100쪽·하루 10쪽 계획·오늘 학습 생성)", bool(b1) and b1["pages"] == 100 and bool(b1["courseId"]) and js(page, "tasksOf(courseOf('%s')).length >= 1" % b1["courseId"]), b1)

    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(450)
    kid_today_txt = txt(page)
    ok("아이 오늘 화면: 책 읽기 학습 카드에 '독서 별 5개' 함께 표시", "몽실 언니 읽기" in kid_today_txt and "독서 별 5개" in kid_today_txt, kid_today_txt[:240])
    book_task = js(page, "S.tasks.filter(t => t.course === '%s' && t.date === TODAY())[0]" % b1["courseId"])
    before_read = js(page, "({earn: pointEarned('%s'), aw: pointAwardList().length})" % hamin)
    page.evaluate("ACTIONS.bookRead('%s')" % b1["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=bookRead] input[name=lastPage]', '10')
    page.fill('form[data-form=bookRead] input[name=minutes]', '15')
    page.click('form[data-form=bookRead] [type=submit]')
    page.wait_for_timeout(450)
    after_read = js(page, "({earn: pointEarned('%s'), b: bookOf('%s'), task: S.tasks.find(t => t.id === '%s'), day: pointAwardByKey('read:day:%s:' + TODAY()), ta: pointAwardByKey('task:%s')})" % (hamin, b1["id"], book_task["id"], b1["id"], book_task["id"]))
    ok("책 읽기 기록 → 오늘의 독서 학습 완료·책 진도 10쪽·오늘 독서 별 5개 + 학습 별 5개 지급",
       after_read["b"]["lastPage"] == 10 and after_read["task"]["status"] == "done" and after_read["task"]["actual"] == 10
       and after_read["day"] and after_read["day"]["active"] == 1 and after_read["day"]["amount"] == 5 and after_read["ta"] and after_read["ta"]["active"] == 1
       and after_read["earn"] == before_read["earn"] + 10, (after_read["earn"], before_read["earn"], after_read["day"], after_read["ta"]))

    # 동일 독서 기록 중복 입력·중복 지급 방지
    dup_read = page.evaluate("""() => { const b = bookOf('%s'); const t = S.tasks.find(t => t.id === '%s');
        const before = { r: S.tasks.filter(t => t.course === b.courseId && t.date === TODAY()).length, aw: pointAwardList().length, earn: pointEarned('%s') };
        const res = applyReading(b, { lastPage: 10 });
        return { gained: res.gained, before, after: { r: S.tasks.filter(t => t.course === b.courseId && t.date === TODAY()).length, aw: pointAwardList().length, earn: pointEarned('%s'), actual: t.actual, dayN: pointAwardList().filter(a => a.key === 'read:day:' + b.id + ':' + TODAY()).length, taskN: pointAwardList().filter(a => a.key === 'task:' + t.id).length } }; }""" % (b1["id"], book_task["id"], hamin, hamin))
    ok("같은 독서 기록 다시 입력 → gained 0·오늘 학습 중복 생성 0·별 포인트 중복 지급 0(기록 1개씩)",
       dup_read["gained"] == 0 and dup_read["before"]["r"] == dup_read["after"]["r"] == 1 and dup_read["before"]["aw"] == dup_read["after"]["aw"] and dup_read["before"]["earn"] == dup_read["after"]["earn"] and dup_read["after"]["dayN"] == 1 and dup_read["after"]["taskN"] == 1, dup_read)
    # 더 읽기 → 같은 날 같은 책, 독서·학습 별 추가 지급 없음(여정 프로젝트 구간 보상은 별도)
    more = page.evaluate("""() => { const b = bookOf('%s');
        const nonProj = () => sum(pointAwardList().filter(a => a.active && a.kind !== 'proj'), a => Number(a.amount) || 0);
        const before = nonProj();
        const res = applyReading(b, { lastPage: 25 });
        return { gained: res.gained, dNonProj: nonProj() - before, dayN: pointAwardList().filter(a => a.key === 'read:day:' + b.id + ':' + TODAY()).length,
                 dayAmt: pointAwardByKey('read:day:' + b.id + ':' + TODAY()).amount, last: b.lastPage, earn: pointEarned('%s') }; }""" % (b1["id"], hamin))
    ok("같은 날 더 읽어도 오늘 독서 별은 한 번만(10→25쪽·gained 15·독서/학습 별 추가 지급 0)",
       more["gained"] == 15 and more["dNonProj"] == 0 and more["dayN"] == 1 and more["dayAmt"] == 5 and more["last"] == 25, more)
    # 오늘 독서 완료 취소/재완료 — 같은 기록 재사용(중복 없음)
    before_undo = js(page, "pointEarned('%s')" % hamin)
    page.evaluate("ACTIONS.toggleDone('%s')" % book_task["id"])
    page.wait_for_timeout(400)
    undo = js(page, "({st: S.tasks.find(t => t.id === '%s').status, day: pointAwardByKey('read:day:%s:' + TODAY()).active, ta: pointAwardByKey('task:%s').active, earn: pointEarned('%s')})" % (book_task["id"], b1["id"], book_task["id"], hamin))
    page.evaluate("ACTIONS.toggleDone('%s')" % book_task["id"])
    page.wait_for_timeout(400)
    redo = js(page, "({st: S.tasks.find(t => t.id === '%s').status, day: pointAwardByKey('read:day:%s:' + TODAY()).active, ta: pointAwardByKey('task:%s').active, dayN: pointAwardList().filter(a => a.key === 'read:day:%s:' + TODAY()).length, taskN: pointAwardList().filter(a => a.key === 'task:%s').length, earn: pointEarned('%s')})" % (book_task["id"], b1["id"], book_task["id"], b1["id"], book_task["id"], hamin))
    ok("오늘 독서 완료 취소 → 독서 별·학습 별 회수, 다시 완료 → 같은 기록 되살림(중복 0)",
       undo["st"] == "todo" and undo["day"] == 0 and undo["ta"] == 0 and redo["st"] == "done" and redo["day"] == 1 and redo["ta"] == 1 and redo["dayN"] == 1 and redo["taskN"] == 1 and redo["earn"] == before_undo, (undo, redo, before_undo))

    # 완독 별 30개 + 중복 방지 + 완독 취소 시 회수·재완독 시 같은 기록
    before_fin = js(page, "pointEarned('%s')" % hamin)
    page.evaluate("ACTIONS.bookFinish('%s')" % b1["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=bookFinish] input[name=date]', TODAY)
    page.fill('form[data-form=bookFinish] textarea[name=text]', '몽실이처럼 씩씩하게 자랄래요')
    page.click('form[data-form=bookFinish] [type=submit]')
    page.wait_for_timeout(450)
    finb = js(page, "({b: bookOf('%s'), aw: pointAwardByKey('read:book:%s'), earn: pointEarned('%s'), notes: S.notes.filter(n => n.bookId === '%s' && n.title.includes('완독')).length})" % (b1["id"], b1["id"], hamin, b1["id"]))
    ok("완독 → 상태 완독·완독 별 30개 지급·성장기록 완독 1건", finb["b"]["status"] == "완독" and finb["aw"] and finb["aw"]["active"] == 1 and finb["aw"]["amount"] == 30 and finb["earn"] == before_fin + 30 and finb["notes"] == 1, (finb["aw"], finb["earn"], before_fin, finb["notes"]))
    again = page.evaluate("""() => { const b = bookOf('%s'); const e = pointEarned('%s');
        finishBookRecord(b, { date: TODAY(), text: '' }); finishBookRecord(b, { date: TODAY(), text: '' });
        return { earn: pointEarned('%s'), bookN: pointAwardList().filter(a => a.key === 'read:book:' + b.id).length, notes: S.notes.filter(n => n.bookId === b.id && n.title.includes('완독')).length }; }""" % (b1["id"], hamin, hamin))
    ok("완독을 다시 기록해도 완독 별·성장기록 중복 없음", again["earn"] == finb["earn"] and again["bookN"] == 1 and again["notes"] == 1, again)

    page.evaluate("ACTIONS.bookUnfinish('%s')" % b1["id"])
    page.wait_for_timeout(300)
    page.click('[data-a="confirmOk"]')
    page.wait_for_timeout(400)
    unf = js(page, "({st: bookOf('%s').status, aw: pointAwardByKey('read:book:%s').active, earn: pointEarned('%s')})" % (b1["id"], b1["id"], hamin))
    page.evaluate("finishBookRecord(bookOf('%s'), { date: TODAY(), text: '' }); S.stamp = Date.now(); saveLocalOnly(); render({keepScroll:true});" % b1["id"])
    page.wait_for_timeout(350)
    refin = js(page, "({st: bookOf('%s').status, aw: pointAwardByKey('read:book:%s').active, bookN: pointAwardList().filter(a => a.key === 'read:book:' + '%s').length, earn: pointEarned('%s')})" % (b1["id"], b1["id"], b1["id"], hamin))
    ok("완독 취소 → 완독 별 회수, 다시 완독 → 같은 기록 되살림(중복 0)",
       unf["st"] == "읽는 중" and unf["aw"] == 0 and unf["earn"] == finb["earn"] - 30 and refin["st"] == "완독" and refin["aw"] == 1 and refin["bookN"] == 1 and refin["earn"] == finb["earn"], (unf, refin))

    # 독서 별 설정 변경(7/40) → 새 책부터 적용
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false}); ACTIONS.readCfgForm()")
    page.wait_for_timeout(300)
    rc = page.evaluate("() => { const f = document.querySelector('form[data-form=readCfg]'); return f ? { day: f.elements.day.value, finish: f.elements.finish.value } : null; }")
    ok("독서 별 포인트 양식: 오늘 독서 5·완독 30", rc == {"day": "5", "finish": "30"}, rc)
    page.fill('form[data-form=readCfg] input[name=day]', '7')
    page.fill('form[data-form=readCfg] input[name=finish]', '40')
    page.click('form[data-form=readCfg] [type=submit]')
    page.wait_for_timeout(350)
    ok("부모: 독서 별 포인트 7/40 저장", js(page, "readCfg().day === 7 && readCfg().finish === 40"))
    page.evaluate("ACTIONS.settings()")
    page.wait_for_timeout(300)
    st_text = sheet(page)
    ok("설정에 독서 별 포인트·이웃을 위한 나눔 항목", all(x in st_text for x in ["독서 별 포인트", "오늘 독서 7개", "책 완독 40개", "이웃을 위한 나눔", "별 100개 = 1,000원", "월 한도 5,000원"]), st_text[:160])
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(150)

    # ---------- 9) 독서 프로젝트 등록 · 배움 여정 목표/진행률 ----------
    page.evaluate("ACTIONS.bookForm()")
    page.wait_for_timeout(300)
    page.fill('form[data-form=book] input[name=title]', '정글북')
    page.fill('form[data-form=book] input[name=pages]', '80')
    page.select_option('form[data-form=book] select[name=child]', label='하민')
    page.click('form[data-form=book] [type=submit]')
    page.wait_for_timeout(500)
    b2 = js(page, "S.books.find(b => b.title === '정글북')")
    ok("둘째 책 '정글북'(80쪽) 등록", bool(b2) and b2["pages"] == 80 and not b2["courseId"], b2)
    page.evaluate("ACTIONS.bookProject('%s')" % b2["id"])
    page.wait_for_timeout(300)
    bp_text = sheet(page)
    bp_vals = page.evaluate("""() => { const f = document.querySelector('form[data-form=bookProject]'); return f ? { title: f.elements.title.value, end: f.elements.end.value } : null; }""")
    ok("독서 프로젝트 양식(이름·시작일·목표일·메모)", bp_vals and bp_vals["title"] == "『정글북』 독서 프로젝트" and all(x in bp_text for x in ["프로젝트 이름", "목표일", "메모 (선택)"]), (bp_vals, bp_text[:120]))
    page.fill('form[data-form=bookProject] input[name=end]', add(TODAY, 20))
    page.click('form[data-form=bookProject] [type=submit]')
    page.wait_for_timeout(500)
    proj = js(page, "({g: bookProjectOf(bookOf('%s')), c: courseOf(bookOf('%s').courseId), st: bookProjectOf(bookOf('%s')) ? goalStats(bookProjectOf(bookOf('%s'))) : null})" % (b2["id"], b2["id"], b2["id"], b2["id"]))
    ok("책으로 독서 프로젝트 등록: 목표(프로젝트·bookId)·읽기 교재 연결·진행률 0%",
       bool(proj["g"]) and proj["g"]["kind"] == "프로젝트" and proj["g"]["bookId"] == b2["id"] and proj["g"]["end"] == add(TODAY, 20)
       and bool(proj["c"]) and proj["c"]["bookId"] == b2["id"] and proj["c"]["goalId"] == proj["g"]["id"]
       and proj["st"]["total"] == 80 and proj["st"]["pct"] == 0, proj)

    # 배움 여정 목표별 보기에 독서 목표·진행률 표시
    page.evaluate("UI.tab=1; UI.page=''; UI.goalView='goal'; UI.filter=''; render({keepScroll:false})")
    page.wait_for_timeout(450)
    goals_txt = txt(page)
    ok("배움 여정 목표별: 독서 프로젝트 목표 카드·책 제목·진행률(0%) 표시",
       "『정글북』 독서 프로젝트" in goals_txt and "『정글북』" in goals_txt and "0%" in goals_txt and "0 / 80" in goals_txt, goals_txt[:260])
    snap(page, "stage4qa-goal-view-iphone")
    page.evaluate("UI.goalView='course'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    course_txt = txt(page)
    ok("배움 여정 교재별: 독서 프로젝트 배지·책 읽기 프로젝트 표시", "📖 독서 프로젝트" in course_txt and "정글북 읽기" in course_txt, course_txt[:200])
    page.evaluate("ACTIONS.projectOpen('%s')" % proj["c"]["id"])
    page.wait_for_timeout(450)
    proj_txt = txt(page)
    ok("배움 여정 상세: 독서 목표·진행률·자람책장에서 보기 버튼",
       "정글북 읽기" in proj_txt and "0 / 80" in proj_txt and "0%" in proj_txt and "자람책장에서 보기" in proj_txt and "『정글북』 독서 프로젝트" in proj_txt, proj_txt[:200])
    snap(page, "stage4qa-project-page-iphone")

    # 아이가 책 읽기 기록 → 목표 진행률 25% (20/80)
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(350)
    before_b2 = js(page, "({earn: pointEarned('%s'), tasks: tasksOf(courseOf(bookOf('%s').courseId)).length})" % (hamin, b2["id"]))
    page.evaluate("ACTIONS.bookRead('%s')" % b2["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=bookRead] input[name=lastPage]', '20')
    page.click('form[data-form=bookRead] [type=submit]')
    page.wait_for_timeout(450)
    after_b2 = js(page, "({earn: pointEarned('%s'), st: goalStats(bookProjectOf(bookOf('%s'))), day: pointAwardList().find(a => a.key === 'read:day:%s:' + TODAY()), b: bookOf('%s'), tasks: tasksOf(courseOf(bookOf('%s').courseId)).length})" % (hamin, b2["id"], b2["id"], b2["id"], b2["id"]))
    ok("정글북 20쪽 읽기 → 목표 진행률 25%(20/80)·새 독서 별 7개·학습 별 5개·여정 25% 구간 20개",
       after_b2["st"]["pct"] == 25 and after_b2["st"]["done"] == 20 and after_b2["b"]["lastPage"] == 20 and after_b2["b"]["status"] == "읽는 중"
       and after_b2["day"] and after_b2["day"]["active"] == 1 and after_b2["day"]["amount"] == 7 and after_b2["earn"] == before_b2["earn"] + 32
       and js(page, "!!pointAwardByKey('proj:%s:25:%s') && pointAwardByKey('proj:%s:25:%s').active === 1" % (proj["c"]["id"], hamin, proj["c"]["id"], hamin)), (after_b2["st"], after_b2["day"], after_b2["earn"], before_b2["earn"]))
    # 같은 기록 중복 입력 방지 (책장→오늘 학습 연결)
    dup2 = page.evaluate("""() => { const b = bookOf('%s'); const c = courseOf(b.courseId); const before = { tasks: S.tasks.filter(t => t.course === c.id).length, done: doneQty(c), earn: pointEarned('%s') };
        const res = applyReading(b, { lastPage: 20 });
        return { gained: res.gained, before, after: { tasks: S.tasks.filter(t => t.course === c.id).length, done: doneQty(c), earn: pointEarned('%s'), dayN: pointAwardList().filter(a => a.key === 'read:day:' + b.id + ':' + TODAY()).length } }; }""" % (b2["id"], hamin, hamin))
    ok("정글북 같은 기록 다시 입력 → gained 0·학습/진도/별 중복 없음",
       dup2["gained"] == 0 and dup2["before"]["tasks"] == dup2["after"]["tasks"] and dup2["before"]["done"] == dup2["after"]["done"]
       and dup2["before"]["earn"] == dup2["after"]["earn"] and dup2["after"]["dayN"] == 1, dup2)

    # 배움 여정(아이)에서 목표·진행률 25% 보임 + 책 상세 프로젝트 표시 + 아이는 등록 버튼 없음
    page.evaluate("UI.tab=1; UI.page=''; UI.goalView='goal'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    kid_goal_txt = txt(page)
    ok("아이 배움 여정: 독서 프로젝트 목표 25%·20/80 표시", "『정글북』 독서 프로젝트" in kid_goal_txt and "25%" in kid_goal_txt and "20 / 80" in kid_goal_txt, kid_goal_txt[:220])
    page.evaluate("UI.page='books'; render({keepScroll:false}); ACTIONS.bookDetail('%s')" % b2["id"])
    page.wait_for_timeout(350)
    kid_bk = page.evaluate("""() => ({ text: document.querySelector('#modal').innerText, mk: !!document.querySelector('#modal [data-a=bookProject]'), journey: !!document.querySelector('#modal [data-a=projectOpen]') })""")
    ok("책 상세: 독서 프로젝트 25% 표시·배움 여정 보기, 아이 화면에는 프로젝트 등록 버튼 없음",
       "독서 프로젝트" in kid_bk["text"] and "25%" in kid_bk["text"] and kid_bk["journey"] and not kid_bk["mk"], kid_bk["text"][:200])
    page.evaluate("ACTIONS.close(); ACTIONS.bookProject('%s')" % b2["id"])
    page.wait_for_timeout(250)
    ok("아이 역할: 독서 프로젝트 등록 차단", not modal_open(page) and "부모님" in page.inner_text("#toast"))

    # 책 상세(부모) — 프로젝트 수정 버튼
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='books'; render({keepScroll:false}); ACTIONS.bookDetail('%s')" % b2["id"])
    page.wait_for_timeout(350)
    par_bk = page.evaluate("() => ({ text: document.querySelector('#modal').innerText, edit: !!document.querySelector('#modal [data-a=bookProject]') })")
    ok("부모 책 상세: 독서 프로젝트 고치기 버튼·진행률 25%", par_bk["edit"] and "독서 프로젝트 고치기" in par_bk["text"] and "25%" in par_bk["text"], par_bk["text"][:200])
    snap(page, "stage4qa-book-detail-project-iphone")
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(150)

    # 완독 별 40개 (변경한 설정 적용)
    before_f2 = js(page, "pointEarned('%s')" % hamin)
    page.evaluate("ACTIONS.bookFinish('%s')" % b2["id"])
    page.wait_for_timeout(300)
    page.fill('form[data-form=bookFinish] input[name=date]', TODAY)
    page.click('form[data-form=bookFinish] [type=submit]')
    page.wait_for_timeout(450)
    ok("정글북 완독 → 바꾼 완독 별 40개 지급", js(page, "bookOf('%s').status === '완독' && pointAwardByKey('read:book:%s').active === 1 && pointAwardByKey('read:book:%s').amount === 40 && pointEarned('%s') === %d + 40" % (b2["id"], b2["id"], b2["id"], hamin, before_f2)))

    # ---------- 10) 화면 간결화 검증 (아이/부모 오늘) ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin)
    page.wait_for_timeout(500)
    kid_ui = page.evaluate("""() => { const rows = [...document.querySelectorAll('.study-row')];
        const r = rows[0]; const cs = e => getComputedStyle(e);
        const dot = r.querySelector('.tick-dot'); const tick = r.querySelector('.tick');
        const band = document.querySelector('.star-band'); const shelf = document.querySelector('.shelf-home');
        const small = [...document.querySelectorAll('#main button')].filter(b => { const q = b.getBoundingClientRect(); return q.width > 0 && q.height > 0 && q.height < 32; }).map(b => (b.innerText || b.className).slice(0, 20));
        return { rows: rows.length, hasMeta: rows.some(r => !!r.querySelector('.study-meta, .study-total, .study-qty, .progress')),
            title: (r.querySelector('.study-title') || {}).innerText || '', amt: (r.querySelector('.study-amount b') || {}).innerText || '',
            illus: Math.round(r.querySelector('.study-illus img').getBoundingClientRect().width),
            titleSize: parseFloat(cs(r.querySelector('.study-title')).fontSize), amtSize: parseFloat(cs(r.querySelector('.study-amount b')).fontSize),
            dot: dot ? Math.round(dot.getBoundingClientRect().width) : 0, tick: Math.round(tick.getBoundingClientRect().width), tickH: Math.round(tick.getBoundingClientRect().height),
            band: band ? { h: Math.round(band.getBoundingClientRect().height), text: band.innerText } : null,
            shelf: shelf ? { hasStats: !!shelf.querySelector('.shelf-stats'), text: shelf.innerText, h: Math.round(shelf.getBoundingClientRect().height) } : null,
            header: document.querySelector('header.app').innerText, text: document.getElementById('main').innerText, small } }""")
    ok("간결화(아이 오늘): 카드에 그림·교재명·범위·별·체크만(진도율·진행바·메타·중복 분량 없음)",
       kid_ui["rows"] >= 1 and not kid_ui["hasMeta"] and "분량" not in " ".join(r.inner_text() for r in page.query_selector_all(".study-row"))
       and kid_ui["illus"] >= 46 and kid_ui["titleSize"] >= 14 and kid_ui["amtSize"] >= 18 and kid_ui["amtSize"] > kid_ui["titleSize"], kid_ui)
    ok("체크 원 24~28px · 터치 영역 48px 이상", 24 <= kid_ui["dot"] <= 28 and kid_ui["tick"] >= 48 and kid_ui["tickH"] >= 48, (kid_ui["dot"], kid_ui["tick"], kid_ui["tickH"]))
    ok("상단 별 포인트 한 줄 칩(높이 44px 이하·'보유 별 포인트' 문구 유지)",
       kid_ui["band"] and kid_ui["band"]["h"] <= 44 and "보유 별 포인트" in kid_ui["band"]["text"], kid_ui["band"])
    ok("자람책장 홈 카드: 읽는 중 중심 간결(통계 3칸 없음·'읽는 중'·읽는 책 제목)",
       kid_ui["shelf"] and not kid_ui["shelf"]["hasStats"] and "읽는 중" in kid_ui["shelf"]["text"] and kid_ui["shelf"]["h"] <= 230, kid_ui["shelf"])
    ok("반복 슬로건 제거(상단 헤더에 슬로건 없음)", "배움으로 자라고" not in kid_ui["header"], kid_ui["header"])
    ok("아이 화면 32px 미만 작은 버튼 없음", not kid_ui["small"], kid_ui["small"][:5])
    snap(page, "stage4qa-today-kid-iphone")
    page.evaluate("document.querySelector('.shelf-home').scrollIntoView({block:'center'})")
    page.wait_for_timeout(300)
    snap(page, "stage4qa-shelf-home-kid-iphone")
    page.evaluate("window.scrollTo(0, 0)")

    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; UI.homeChild=''; render({keepScroll:false})")
    page.wait_for_timeout(500)
    par_ui = page.evaluate("""() => { const rows = [...document.querySelectorAll('.today-row')]; const hero = document.querySelector('.hero');
        return { rows: rows.length, heroH: Math.round(hero.getBoundingClientRect().height),
            hasExtra: rows.some(r => !!r.querySelector('.task-total, .today-meta, .progress, .task-sub')),
            illus: rows[0] ? Math.round(rows[0].querySelector('.row-illus img, .row-illus .course-cover').getBoundingClientRect().width) : 0,
            amt: !!document.querySelector('.today-row .task-amt b'), chips: document.querySelectorAll('.today-top .point-chip').length,
            summary: document.querySelectorAll('.today-top .dash-summary').length, text: document.getElementById('main').innerText }; }""")
    ok("간결화(부모 오늘): 카드에 부가 정보 없음·그림 48px 이상·요약 카드 유지·아이별 별 칩",
       par_ui["rows"] >= 1 and not par_ui["hasExtra"] and par_ui["illus"] >= 48 and par_ui["amt"] and par_ui["chips"] == 2 and par_ui["summary"] == 1 and par_ui["heroH"] <= 90, par_ui)
    snap(page, "stage4qa-today-parent-iphone")

    # iPad 768 스크린샷 + 넘침 점검
    ipad = br.new_context(viewport={"width": 768, "height": 1024}, device_scale_factor=2, has_touch=True)
    p2 = ipad.new_page()
    p2.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    p2.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    p2.goto(BASE, wait_until="networkidle", timeout=60000)
    p2.wait_for_timeout(400)
    # 같은 가족 코드로 들어가기(로컬 데이터 없이 가져오기) — 대신 현재 저장된 데이터를 그대로 옮겨 로컬로 본다
    saved = page.evaluate("({d: localStorage.getItem('mj-v3-data'), u: localStorage.getItem('mj-v3-local')})")
    p2.evaluate("([d, u]) => { localStorage.setItem('mj-v3-data', d); localStorage.setItem('mj-v3-local', u); }", [saved["d"], saved["u"]])
    p2.reload(wait_until="networkidle")
    p2.wait_for_timeout(500)
    p2.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
    p2.wait_for_timeout(450)
    snap(p2, "stage4qa-today-parent-ipad")
    p2.evaluate("UI.page='wish'; render({keepScroll:false})")
    p2.wait_for_timeout(400)
    snap(p2, "stage4qa-wish-parent-ipad")
    p2.evaluate("UI.page='garden'; UI.gardenKid='%s'; render({keepScroll:false})" % hamin)
    p2.wait_for_timeout(400)
    snap(p2, "stage4qa-garden-parent-ipad")

    # ---------- 11) 넘침 0 · 깨진 이미지 0 (iPhone/iPad) ----------
    ov_ok = {}
    for label, pg in [("iphone", page), ("ipad", p2)]:
        pg.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; UI.homeChild=''; render({keepScroll:false})")
        pg.wait_for_timeout(350)
        ov_ok[label + "_parent_today"] = overflow(pg)
        broken_p = broken_images(pg)
        ov_ok[label + "_parent_today_broken"] = broken_p
        pg.evaluate("UI.tab=1; UI.goalView='goal'; render({keepScroll:false})"); pg.wait_for_timeout(350)
        ov_ok[label + "_goal_view"] = overflow(pg)
        pg.evaluate("UI.goalView='course'; render({keepScroll:false})"); pg.wait_for_timeout(300)
        ov_ok[label + "_journey"] = overflow(pg)
        pg.evaluate("ACTIONS.projectOpen('%s')" % proj["c"]["id"]); pg.wait_for_timeout(350)
        ov_ok[label + "_project"] = overflow(pg)
        pg.evaluate("UI.page='books'; render({keepScroll:false})"); pg.wait_for_timeout(350)
        ov_ok[label + "_books"] = overflow(pg)
        ov_ok[label + "_books_broken"] = broken_images(pg)
        pg.evaluate("ACTIONS.bookDetail('%s')" % b2["id"]); pg.wait_for_timeout(350)
        ov_ok[label + "_book_sheet"] = sheet_overflow(pg)
        pg.evaluate("ACTIONS.close(); UI.page='wish'; render({keepScroll:false})"); pg.wait_for_timeout(400)
        ov_ok[label + "_wish_parent"] = overflow(pg)
        ov_ok[label + "_wish_parent_broken"] = broken_images(pg)
        pg.evaluate("UI.page='garden'; UI.gardenKid='%s'; render({keepScroll:false})" % hamin); pg.wait_for_timeout(400)
        ov_ok[label + "_garden_parent"] = overflow(pg)
        ov_ok[label + "_garden_parent_broken"] = broken_images(pg)
        pg.evaluate("ACTIONS.shareDone('%s')" % reqA["id"]); pg.wait_for_timeout(200)
        ov_ok[label + "_share_sheet"] = sheet_overflow(pg)
        pg.evaluate("ACTIONS.close(); UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % hamin); pg.wait_for_timeout(400)
        ov_ok[label + "_kid_today"] = overflow(pg)
        ov_ok[label + "_kid_today_broken"] = broken_images(pg)
        pg.evaluate("UI.page='wish'; render({keepScroll:false})"); pg.wait_for_timeout(400)
        ov_ok[label + "_wish_kid"] = overflow(pg)
        ov_ok[label + "_wish_kid_broken"] = broken_images(pg)
        pg.evaluate("UI.page='garden'; render({keepScroll:false})"); pg.wait_for_timeout(400)
        ov_ok[label + "_garden_kid"] = overflow(pg)
        ov_ok[label + "_garden_kid_broken"] = broken_images(pg)
        pg.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})"); pg.wait_for_timeout(200)
        pg.evaluate("ACTIONS.shareAsk('%s')" % items[0]); pg.wait_for_timeout(250)
        ov_ok[label + "_share_ask_sheet"] = sheet_overflow(pg)
        pg.evaluate("ACTIONS.close(); ACTIONS.shareCfgForm()"); pg.wait_for_timeout(250)
        ov_ok[label + "_share_cfg_sheet"] = sheet_overflow(pg)
        pg.evaluate("ACTIONS.close()")
    overflow_bad = {k: v for k, v in ov_ok.items() if not k.endswith("_broken") and v != 0}
    broken_bad = {k: v for k, v in ov_ok.items() if k.endswith("_broken") and v}
    ok("iPhone 375 · iPad 768 가로 넘침 0 (오늘·여정·배움상세·책장·소원함·정원·시트)", not overflow_bad, overflow_bad)
    ok("모든 화면에서 깨진 이미지 0 (정원 꽃·나비·화분 포함)", not broken_bad, broken_bad)

    # ---------- 12) 예전 데이터 호환 · 병합 · 백업 ----------
    old_ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    old = old_ctx.new_page()
    old.on("pageerror", lambda e: res["page_errors"].append("old:" + str(e)))
    old.goto(BASE, wait_until="networkidle")
    old.wait_for_timeout(400)
    old.evaluate("""() => {
      const ui = { role:'parent', device:'parent', localOnly:true, code:'', tab:0, page:'', day: TODAY(), view:'week', layout:'calendar', filter:'', subject:'', place:'', phase:'진행 중', week: weekStart(TODAY()), goalView:'course', projectId:'', cardTools:false, bkChild:'', bkStatus:'전체', bkQuery:'', courseQuery:'', growQuery:'', homeChild:'', sync:'off', at:0, busy:false };
      const d = { v:3, school:'마음자람홈스쿨', term:'', days:[1,2,3,4,5],
        kids:[{id:'old-kid', u:1, name:'하민', grade:'초6', photo:''}],
        courses:[{id:'old-c', u:1, child:'old-kid', subject:'수학', title:'예전 수학', type:'페이지형', status:'진행 중', finite:true, total:10, initial:4, daily:2, days:[1,2,3,4,5], start:addD(TODAY(),-1), end:addD(TODAY(),5), assign:'daily'}],
        tasks:[], events:[], notes:[], requests:[], breaks:[], books:[], exams:[], goals:[], favs:[], perms:{kidPlan:false}, pin:{on:false,hash:''}, tombstones:{}, stamp:1 };
      localStorage.setItem('mj-v3-local', JSON.stringify(ui)); localStorage.setItem('mj-v3-data', JSON.stringify(d));
    }""")
    old.reload(wait_until="networkidle")
    old.wait_for_timeout(600)
    olddata = old.evaluate("({ items: shareItemList().length, seed: S.shareSeed, cfg: shareCfg(), read: readCfg(), reqs: S.shareReqs.length, wishes: S.wishes.length, courses: S.courses.length, share0: shareItemList()[0] && shareItemList()[0].title })")
    ok("예전 데이터: 나눔 항목 5종·기본 환산/한도·독서 별 기본값·기존 교재 유지",
       olddata["items"] == 5 and olddata["seed"] is True and olddata["cfg"] == {"basisStars": 100, "basisKrw": 500, "monthlyLimit": 0} and olddata["read"] == {"day": 5, "finish": 30}
       and olddata["reqs"] == 0 and olddata["wishes"] == 5 and olddata["courses"] == 1 and olddata["share0"] == "어려운 이웃 돕기", olddata)
    old.evaluate("UI.page='wish'; render({keepScroll:false})")
    old.wait_for_timeout(400)
    ok("예전 데이터 소원함: 나눔 항목 5종·정원 카드 렌더링(오류 없음)", old.evaluate("document.querySelectorAll('.share-item').length === 5 && !!document.querySelector('[data-a=gardenOpen]')"))
    old.evaluate("UI.page='garden'; render({keepScroll:false})")
    old.wait_for_timeout(350)
    ok("예전 데이터 나눔의 정원: 빈 정원 안내", "아직 정원에 핀 꽃이 없어요" in old.evaluate("document.getElementById('main').innerText"))
    old_ctx.close()

    merge = page.evaluate("""() => {
      const base = JSON.parse(JSON.stringify(S));
      const newer = { ...base, stamp: (base.stamp || 1) + 1000, shareCfg: { basisStars: 100, basisKrw: 2000, monthlyLimit: 9000 }, readCfg: { day: 9, finish: 55 } };
      const older = JSON.parse(JSON.stringify(base)); older.stamp = 1; older.shareReqs = older.shareReqs.map(r => ({ ...r, id: 'o-' + r.id, u: 5 }));
      const m1 = mergeState(older, newer), m2 = mergeState(newer, older);
      const n = normalize(JSON.parse(JSON.stringify(m1)));
      return { cfg1: m1.shareCfg, read1: m1.readCfg, reqs1: m1.shareReqs.length, items1: m1.shareItems.length, cfg2: m2.shareCfg, read2: m2.readCfg, reqs2: m2.shareReqs.length,
               charged: m1.shareReqs.filter(r => r.status === 'done' || r.status === 'approved').every(r => r.charged === 1),
               backup: n.shareReqs.length === m1.shareReqs.length && n.shareItems.length === m1.shareItems.length && n.shareCfg.basisKrw === 2000 && n.readCfg.day === 9 };
    }""")
    ok("기기 병합·백업 호환: 나눔 신청/항목 유지·최신 환산/독서 설정 반영·상태 charged 정규화",
       merge["reqs1"] >= 3 and merge["items1"] == 5 and merge["reqs2"] >= 3 and merge["cfg1"]["basisKrw"] == 2000 and merge["read1"]["day"] == 9 and merge["cfg2"]["basisKrw"] == 2000 and merge["read2"]["day"] == 9 and merge["charged"] and merge["backup"], merge)

    supabase_reqs = [u for u in res["requests"] if "supabase.co" in u]
    ok("바깥(서버) 요청 0 — 로컬·가짜 서버로만 진행", not supabase_reqs, supabase_reqs[:3])
    ok("콘솔 오류 0", not res["console"], res["console"][:3])
    ok("페이지 오류 0", not res["page_errors"], res["page_errors"][:3])

    br.close()

# ---------- 기록 ----------
passed = sum(1 for s in res["step"] if s["ok"])
failed = sum(1 for s in res["step"] if not s["ok"])
res["measures"] = {"passed": passed, "failed": failed}
print("\n== %d pass / %d fail ==" % (passed, failed))
print("console errors:", res["console"][:5])
print("page errors:", res["page_errors"][:5])
json.dump(res, open(os.path.join(HERE, "screenshots", "stage4qa-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
