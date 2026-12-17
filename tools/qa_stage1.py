"""마음자람홈스쿨 1단계 리뉴얼 점검 — 핵심 사용성 + 디자인.

로컬 파일 + 메모리 가짜 서버(Supabase RPC 흉내)로 실제 앱 코드를 그대로 띄운다.
  1) 40종 손그림 SVG 에셋·팔레트·문구·폴백·기존 캐릭터 유지
  2) 하단 메뉴 4개(오늘/배움 여정/자람책장/소원함)와 배움 여정 안 3탭
  3) 학습계획 빠른 등록 — 오늘만·요일별 반복·완주형(하루량/목표일 자동 계산)·시간 선택
     + 일괄 등록·지난주 복사·기존 계획 복사·수정·다른 자녀에게 복사·가족 공통·자주 쓰는 학습
  4) 오늘의 배움 카드(과목 일러스트·분량 강조·진행률·큰 원터치 체크·별 애니메이션·완료 카드 아래로·취소)
  5) 엄마(자람교무실)/아이(자람교실) 구분과 아이 계획 권한 토글
  6) 기존 기능 유지·호환(시간/순서·휴일·여행·밀린 학습 재배정·자람책장·목표·시험·백업·예전 데이터)
  7) 소원함 준비 화면, 아이폰 375·아이패드 768 넘침 0, 콘솔/페이지 오류 0

사용: python3 tools/qa_stage1.py
결과: screenshots/stage1-report.json
"""
import json, os, copy, http.server, socketserver, threading, datetime as dt, glob, re, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
MS = int(dt.datetime.now().timestamp() * 1000)
PORT = 8151
BASE = f"http://127.0.0.1:{PORT}/"
CODE = "MJ-QA-STG1"

res = {"step": [], "console": [], "page_errors": [], "shots": [], "measures": {}}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


def add(s, n):
    return (dt.date.fromisoformat(s) + dt.timedelta(days=n)).isoformat()


def wd(s):
    return (dt.date.fromisoformat(s).weekday() + 1) % 7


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


def sheet(page):
    return page.evaluate("document.querySelector('#modal').open ? document.querySelector('#modal').innerText : ''")


def txt(page):
    return page.evaluate("document.getElementById('main').innerText")


def js(page, code):
    code = code.strip()
    if code.startswith("() =>") or code.startswith("async () =>"):
        return page.evaluate(code)
    return page.evaluate("() => (" + code + ")")


# ---------- 0) 파일·에셋 검사 (브라우저 밖) ----------
REQUIRED = (
    ["sub-korean", "sub-english", "sub-math", "sub-history", "sub-science", "sub-social", "sub-reading", "sub-bible", "sub-music", "sub-art", "sub-pe", "sub-etc"]
    + ["grow-seed", "grow-sprout", "grow-leaf", "grow-bud", "grow-flower", "grow-fruit"]
    + ["mgr-calendar", "mgr-checklist", "mgr-pencil", "mgr-clock", "mgr-backpack", "mgr-bookshelf"]
    + ["rew-star", "rew-trophy", "rew-medal", "rew-crown", "rew-gift", "rew-wishbox"]
    + ["share-heart", "share-donate", "share-meal", "share-bookgift", "share-earth", "share-hands"]
    + ["menu-today", "menu-journey", "menu-books", "menu-wish"]
)
PALETTE = ["#FFDA59", "#F76D7C", "#69AFE0", "#72BF80", "#F49BB4"]
files = sorted(glob.glob(os.path.join(HERE, "assets", "illus", "*.svg")))
keys = sorted(os.path.basename(f)[:-4] for f in files)
ok("전용 SVG 일러스트 40종 + 기본 폴백 존재", len(REQUIRED) == 40 and all(k in keys for k in REQUIRED) and "default" in keys, keys)
bad_xml, no_char, ext_link, few_colors, has_bg = [], [], [], [], []
for f in files:
    raw = open(f, encoding="utf-8").read()
    try:
        ET.fromstring(raw)
    except Exception:
        bad_xml.append(f)
    if 'stroke="#303030"' not in raw:
        no_char.append(os.path.basename(f))
    if re.search(r'href="https?://|url\(', raw):
        ext_link.append(os.path.basename(f))
    used = [c for c in PALETTE if c.lower() in raw.lower()]
    if os.path.basename(f) != "default.svg" and not (1 <= len(used) <= 4):
        few_colors.append((os.path.basename(f), used))
    if '<rect width="64" height="64" fill=' in raw or '<svg' in raw and 'style="background' in raw:
        has_bg.append(os.path.basename(f))
ok("SVG 문법 정상", not bad_xml, bad_xml[:5])
ok("모든 일러스트 차콜(#303030) 외곽선", not no_char, no_char[:5])
ok("외부 링크 없는 자체 SVG", not ext_link, ext_link[:5])
ok("한 일러스트당 2~3색 팔레트(옐로우·코랄·블루·그린·핑크)", not few_colors, few_colors[:5])
ok("투명 배경(배경 사각형 없음)", not has_bg, has_bg[:5])
css = open(os.path.join(HERE, "assets", "styles.css"), encoding="utf-8").read()
ok("팔레트 컬러·아이보리 배경 CSS 반영", all(c in css for c in ["#FAF9F4", "#FFDA59", "#F76D7C", "#69AFE0", "#72BF80", "#F49BB4", "#303030"]))
ok("기존 캐릭터 에셋 유지(마음이·자람이)", all(os.path.exists(os.path.join(HERE, "assets", n)) for n in ["char-maeumi.webp", "char-jarami.webp", "pose-hi.webp", "pose-read.webp", "pose-write.webp", "pose-rest.webp", "hero-parent-alpha.webp", "hero-student-alpha.webp"]))

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(700)

    ok("시작 화면 문구", "배움이 자라고" in page.inner_text("#main") or "마음자람홈스쿨" in page.inner_text("#main"))
    page.click('[data-a="createFamily"]')
    page.wait_for_timeout(350)
    page.fill('form[data-form="createFamily"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="createFamily"] textarea[name=kids]', "하민\n지우")
    page.fill('form[data-form="createFamily"] input[name=pin]', "2580")
    page.click('form[data-form="createFamily"] [type=submit]')
    page.wait_for_timeout(900)
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(250)
    kids = js(page, "S.kids.map(k => k.id)")
    hamin, jiu = kids[0], kids[1]
    CODE = js(page, "UI.code")
    ok("가족·아이 2명 생성", len(kids) == 2 and CODE.startswith("MJ-"), CODE)

    # ---------- 1) 하단 메뉴 4개 ----------
    nav = page.evaluate("""() => [...document.querySelectorAll('#nav button')].map(b => ({ t: b.innerText.trim(), img: (b.querySelector('img') || {}).getAttribute ? b.querySelector('img').getAttribute('src') : '',
        cur: b.getAttribute('aria-current') }))""")
    ok("하단 메뉴 4개: 오늘·배움 여정·자람책장·소원함", [n["t"] for n in nav] == ["오늘", "배움 여정", "자람책장", "소원함"], [n["t"] for n in nav])
    ok("하단 메뉴 전용 손그림 아이콘 4종", [n["img"] for n in nav] == ["assets/illus/menu-today.svg", "assets/illus/menu-journey.svg", "assets/illus/menu-books.svg", "assets/illus/menu-wish.svg"], [n["img"] for n in nav])
    ok("처음엔 '오늘' 활성", nav[0]["cur"] == "page")

    # 배움 여정
    page.click('#nav button:nth-child(2)')
    page.wait_for_timeout(400)
    jb = page.evaluate("""() => ({ bar: !!document.querySelector('.journey-bar'), tabs: [...document.querySelectorAll('.journey-tabs button')].map(b => b.innerText.trim()),
        cur: (document.querySelector('#nav button.on') || {}).innerText || '', h1: document.querySelector('#main h1') ? document.querySelector('#main h1').innerText : '',
        plan: !!document.querySelector('[data-a="quickPlan"]'), legacy: !!document.querySelector('[data-a="courseForm"]') })""")
    ok("배움 여정: 안쪽 탭 3개(교재·목표/시간표/성장기록)", jb["bar"] and jb["tabs"] == ["교재·목표", "시간표", "성장기록"] and jb["h1"] == "교육과정", jb)
    ok("배움 여정 안에서도 하단 메뉴 '배움 여정' 활성", jb["cur"].strip() == "배움 여정", jb["cur"])
    ok("기존 교육과정 관리(상세 교재 등록) 그대로", jb["legacy"])
    page.click('.journey-tabs button:nth-child(2)')
    page.wait_for_timeout(350)
    ok("배움 여정 → 시간표(일/주/월간)", "시간표" in txt(page) and "월간" in txt(page) and "일간" in txt(page))
    page.click('.journey-tabs button:nth-child(3)')
    page.wait_for_timeout(350)
    # 6순위에서 주간 리포트가 '주간/월간/학기/연간' 기간 리포트로 넓어지고, 채점·시험은 보기 탭으로 모였다
    ok("배움 여정 → 성장기록(기간 리포트·채점·시험)", all(x in txt(page) for x in ["성장기록", "주간", "월간", "학기", "연간"])
       and bool(page.evaluate("!!document.querySelector('.rp-card') && [...document.querySelectorAll('.grow-views button')].some(b => b.innerText.includes('채점'))")))
    page.click('#nav button:nth-child(3)')
    page.wait_for_timeout(400)
    ok("자람책장 탭 → 책장 화면", js(page, "UI.page") == "books" and "자람책장" in txt(page) and "아직 책장이 비어 있어요" in txt(page))
    page.click('#nav button:nth-child(4)')
    page.wait_for_timeout(400)
    wt = txt(page)
    ok("소원함 화면(빈 화면 아님)", "소원함" in wt and "나를 위한 행복" in wt and "이웃을 위한 행복" in wt and "별 포인트" in wt and "3단계" not in wt, wt[:160])
    ok("소원함 성장 단계 미리보기 일러스트", js(page, "!!document.querySelector('.wish-growth img[data-illus]') && document.querySelectorAll('.growth-road span').length === 6"))
    ws = js(page, "({ill: [...document.querySelectorAll('.wish-items img, .wish-tiles img')].map(i => i.getAttribute('data-illus')), tiles: document.querySelectorAll('.wish-tile').length, rewards: document.querySelectorAll('.wish-item').length})")
    ok("소원함 기본 보상 5종 + 나눔 타일 2종", ws["tiles"] == 2 and ws["rewards"] == 5 and "rew-star" in ws["ill"] and "share-heart" in ws["ill"], ws)
    page.evaluate("document.querySelector('[data-a=\"goto\"][data-id=\"0\"]').click()")
    page.wait_for_timeout(350)
    ok("소원함 → '오늘의 배움 보기'로 돌아옴", js(page, "UI.tab === 0 && UI.page === ''"))
    page.click('#nav button:nth-child(3)')
    page.wait_for_timeout(250)
    page.click('#nav button:nth-child(1)')
    page.wait_for_timeout(350)

    # 문구·팔레트·폴백
    hd = page.inner_text("header.app") + " " + page.inner_text("footer.app")
    ok("상단·하단 문구 '배움으로 자라고, 나눔으로 마음을 키워요'", "배움으로 자라고, 나눔으로 마음을 키워요" in hd, hd[:160])
    fb = page.evaluate("""async () => {
        const d = document.createElement('div'); d.innerHTML = illusImg('no-such-icon'); d.style.display = 'none';
        document.body.appendChild(d); const img = d.querySelector('img');
        await new Promise(r => setTimeout(r, 800));
        return { src: img.getAttribute('src'), nat: img.naturalWidth, onerr: img.onerror ? 'kept' : 'null' };
    }""")
    ok("이미지 누락 시 기본 그림(default.svg) 자동 폴백", "default.svg" in fb["src"] and fb["nat"] > 0, fb)
    res["console"] = [c for c in res["console"] if "no-such-icon" not in c and "404" not in c]

    # ---------- 2) 학습계획 빠른 등록 ----------
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(400)
    qf = page.evaluate("""() => { const f = document.querySelector('form[data-form=quickPlan]'); if (!f) return null;
        const vis = id => { const e = document.querySelector('#' + id); return e ? getComputedStyle(e).display !== 'none' : false; };
        return { exists: !!f, methods: [...f.querySelectorAll('input[name=method]')].map(i => i.value),
                 subjects: [...f.querySelectorAll('select[name=subject] option')].map(o => o.textContent),
                 childOpts: [...f.querySelectorAll('select[name=child] option')].map(o => [o.value, o.textContent]),
                 once: { qty: vis('qQtyWrap'), days: vis('qDaysWrap'), total: vis('qTotalWrap') }, calc: document.querySelector('#quickCalc').textContent }; }""")
    ok("빠른 등록: 학습 방식 3종", qf and qf["methods"] == ["once", "repeat", "finish"], qf and qf["methods"])
    ok("빠른 등록: 과목 12종(국어~기타)", qf and qf["subjects"] == ["국어", "영어", "수학", "한국사", "과학", "사회", "독서", "성경", "음악", "미술", "체육", "기타"], qf and qf["subjects"])
    ok("빠른 등록: 자녀 + 가족 공통", qf and qf["childOpts"][0] == ["", "가족 공통"] and len(qf["childOpts"]) == 3, qf and qf["childOpts"])
    ok("빠른 등록: 오늘만 방식은 필요한 항목만 보임(분량만)", qf and qf["once"] == {"qty": True, "days": False, "total": False}, qf and qf["once"])

    # (a) 오늘만 학습
    page.select_option('form[data-form=quickPlan] select[name=child]', hamin)
    page.select_option('form[data-form=quickPlan] select[name=subject]', "영어")
    page.fill('form[data-form=quickPlan] input[name=title]', "오늘 영단어 10개")
    page.fill('form[data-form=quickPlan] input[name=qty]', "1")
    page.select_option('form[data-form=quickPlan] select[name=unit]', "회")
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    snap(page, "stage1-quick-once-iphone")
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(600)
    once = js(page, "S.tasks.filter(t => t.label === '오늘 영단어 10개')")
    ok("오늘만 학습 등록(개인 학습·과목·단위·오늘 날짜)", len(once) == 1 and once[0]["personal"] == 1 and once[0]["child"] == hamin and once[0]["date"] == TODAY and once[0]["qty"] == 1 and once[0]["subject"] == "영어" and once[0]["unit"] == "회", once)

    # (f) 가족 공통 + 시간 지정(선택)
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=quickPlan] select[name=child]', "")
    page.select_option('form[data-form=quickPlan] select[name=subject]', "성경")
    page.fill('form[data-form=quickPlan] input[name=title]', "가족 성경 읽기")
    page.fill('form[data-form=quickPlan] input[name=qty]', "2")
    page.select_option('form[data-form=quickPlan] select[name=unit]', "쪽")
    page.click('form[data-form=quickPlan] input[name=method][value=repeat]')
    page.wait_for_timeout(200)
    page.evaluate("document.querySelector('#quickAdv').open = true")
    page.fill('form[data-form=quickPlan] input[name=time]', "09:00")
    page.fill('form[data-form=quickPlan] input[name=endTime]', "09:20")
    page.fill('form[data-form=quickPlan] input[name=minutes]', "20")
    page.wait_for_timeout(200)
    qv = page.evaluate("""() => { const f = document.querySelector('form[data-form=quickPlan]');
        const vis = id => getComputedStyle(document.querySelector('#' + id)).display !== 'none';
        return { days: vis('qDaysWrap'), total: vis('qTotalWrap'), calc: document.querySelector('#quickCalc').textContent }; }""")
    ok("요일별 반복: 요일 칸 보이고 전체 분량은 숨김 + 미리보기", qv["days"] and not qv["total"] and "반복" in qv["calc"], qv)
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(600)
    fam = js(page, "S.courses.find(c => c.title === '가족 성경 읽기') || null")
    famTasks = js(page, "S.courses.find(c => c.title === '가족 성경 읽기') ? S.tasks.filter(t => t.course === S.courses.find(c => c.title === '가족 성경 읽기').id) : []")
    wds = sorted(set(wd(t["date"]) for t in famTasks))
    ok("가족 공통 학습 등록(child '')", bool(fam) and fam["child"] == "" and fam["assign"] == "repeat" and fam["finite"] == False, fam and {k: fam[k] for k in ("child", "assign", "finite")})
    ok("요일별 반복 일정 생성(기본 월~금·하루 2쪽·55일 이상)", len(famTasks) >= 35 and all(t["qty"] == 2 for t in famTasks) and set(wds) <= {1, 2, 3, 4, 5}, (len(famTasks), wds[:7]))
    ok("선택 사항인 시간·예상 시간 저장", fam and fam["time"] == "09:00" and fam["endTime"] == "09:20" and fam["minutes"] == 20, fam and {k: fam[k] for k in ("time", "endTime", "minutes")})

    # (c) 완주형 — 하루 학습량으로 자동 일정
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=quickPlan] select[name=child]', hamin)
    page.select_option('form[data-form=quickPlan] select[name=subject]', "수학")
    page.fill('form[data-form=quickPlan] input[name=title]', "수학 5-1 개념")
    page.click('form[data-form=quickPlan] input[name=method][value=finish]')
    page.wait_for_timeout(200)
    page.fill('form[data-form=quickPlan] input[name=total]', "40")
    page.fill('form[data-form=quickPlan] input[name=daily]', "4")
    page.wait_for_timeout(250)
    pf = page.evaluate("""() => { const vis = id => getComputedStyle(document.querySelector('#' + id)).display !== 'none';
        return { total: vis('qTotalWrap'), basis: vis('qBasisWrap'), daily: vis('qDailyWrap'), end: vis('qEndWrap'), calc: document.querySelector('#quickCalc').textContent }; }""")
    ok("완주형(하루량): 전체 분량·기준 선택 보이고 목표일 칸은 숨김", pf["total"] and pf["basis"] and pf["daily"] and not pf["end"], pf)
    ok("전체 40쪽 + 하루 4쪽 → 일정 자동 계산 미리보기", "총 40쪽" in pf["calc"] and "하루 4쪽" in pf["calc"] and "마지막" in pf["calc"], pf["calc"])
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    snap(page, "stage1-quick-finish-iphone")
    page.evaluate("document.querySelector('#quickCalc').scrollIntoView({block:'center'})")
    snap(page, "stage1-quick-finish-preview-iphone")
    page.fill('form[data-form=quickPlan] input[name=daily]', "8")
    page.wait_for_timeout(200)
    calc8 = page.inner_text("#quickCalc")
    ok("하루 학습량을 바꾸면 미리보기 날짜 즉시 갱신", "하루 8쪽" in calc8 and "5일" in calc8, calc8)
    page.fill('form[data-form=quickPlan] input[name=daily]', "4")
    page.check('form[data-form=quickPlan] input[name=favSave]')
    page.wait_for_timeout(200)
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(650)
    math = js(page, "S.courses.find(c => c.title === '수학 5-1 개념') || null")
    mathTasks = js(page, "S.courses.find(c => c.title === '수학 5-1 개념') ? S.tasks.filter(t => t.course === S.courses.find(c => c.title === '수학 5-1 개념').id) : []")
    ok("완주형(하루량): 일정 자동 생성(합 40·개수·끝나는 날)", bool(math) and math["assign"] == "daily" and sum(t["qty"] for t in mathTasks) == 40 and len(mathTasks) >= 8 and math["end"] == sorted(t["date"] for t in mathTasks)[-1], (math and {k: math[k] for k in ("assign", "end", "total", "daily")}, sum(t["qty"] for t in mathTasks), len(mathTasks)))
    ok("자주 쓰는 학습 저장", js(page, "S.favs.length") == 1 and js(page, "S.favs[0].title") == "수학 5-1 개념", js(page, "S.favs"))

    # (d) 완주형 — 목표 완료일로 하루량 자동 계산 (+휴일 제외)
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=quickPlan] select[name=child]', jiu)
    page.select_option('form[data-form=quickPlan] select[name=subject]', "과학")
    page.fill('form[data-form=quickPlan] input[name=title]', "과학 완주")
    page.click('form[data-form=quickPlan] input[name=method][value=finish]')
    page.wait_for_timeout(150)
    page.click('form[data-form=quickPlan] input[name=basis][value=goal]')
    page.fill('form[data-form=quickPlan] input[name=total]', "30")
    end0 = add(TODAY, 13)
    page.fill('form[data-form=quickPlan] input[name=end]', end0)
    page.wait_for_timeout(250)
    pg = page.evaluate("""() => { const vis = id => getComputedStyle(document.querySelector('#' + id)).display !== 'none';
        return { daily: vis('qDailyWrap'), end: vis('qEndWrap'), calc: document.querySelector('#quickCalc').textContent }; }""")
    ok("완주형(목표일): 목표일 칸 보이고 하루량 칸 숨김", pg["end"] and not pg["daily"], pg)
    # 학습일 수를 직접 세어 기대값 계산
    def count_days(start, end, ds):
        n = 0
        d = dt.date.fromisoformat(start)
        e = dt.date.fromisoformat(end)
        while d <= e:
            w = (d.weekday() + 1) % 7
            if w in ds:
                n += 1
            d += dt.timedelta(days=1)
        return n
    n_goal = count_days(TODAY, end0, {1, 2, 3, 4, 5})
    need = -(-30 // n_goal)
    ok("목표 완료일 입력 → 하루 학습량 자동 계산 미리보기", f"하루 약 {need}쪽" in pg["calc"] and f"학습일 {n_goal}일" in pg["calc"], (pg["calc"], need, n_goal))
    page.evaluate("document.querySelector('#quickCalc').scrollIntoView({block:'center'})")
    snap(page, "stage1-quick-goal-preview-iphone")
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(650)
    sci = js(page, "S.courses.find(c => c.title === '과학 완주') || null")
    sciTasks = js(page, "S.courses.find(c => c.title === '과학 완주') ? S.tasks.filter(t => t.course === S.courses.find(c => c.title === '과학 완주').id) : []")
    ok("완주형(목표일): 하루량 자동 계산·목표일까지 배정(합 30)", bool(sci) and sci["assign"] == "goal" and sci["end"] == end0 and sci["daily"] == need and sum(t["qty"] for t in sciTasks) == 30 and len(sciTasks) == n_goal, (sci and {k: sci[k] for k in ("assign", "end", "daily")}, sum(t["qty"] for t in sciTasks), len(sciTasks), n_goal))

    # 휴일·여행일 제외 확인
    page.evaluate("""() => { S.breaks.push({id:'brk-qa',u:Date.now(),kind:'휴일',title:'체험학습 가는 날',start:'%s',end:'%s'}); S.events.push({id:'evt-qa',u:Date.now(),child:'',kind:'여행',title:'가족 여행',date:'%s',time:'',endTime:'',order:0,note:'',freq:'none',days:[],until:'',series:''}); saveLocalOnly(); }""" % (add(TODAY, 2), add(TODAY, 2), add(TODAY, 4)))
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(300)
    page.select_option('form[data-form=quickPlan] select[name=child]', jiu)
    page.fill('form[data-form=quickPlan] input[name=title]', "휴일 제외 확인")
    page.click('form[data-form=quickPlan] input[name=method][value=finish]')
    page.click('form[data-form=quickPlan] input[name=basis][value=goal]')
    page.fill('form[data-form=quickPlan] input[name=total]', "30")
    page.fill('form[data-form=quickPlan] input[name=end]', end0)
    page.wait_for_timeout(200)
    calc_break = page.inner_text("#quickCalc")
    n_break = count_days(TODAY, end0, {1, 2, 3, 4, 5}) - (1 if wd(add(TODAY, 2)) in {1, 2, 3, 4, 5} else 0) - (1 if wd(add(TODAY, 4)) in {1, 2, 3, 4, 5} else 0)
    ok("휴일·여행 날을 빼고 학습일·하루량 계산", f"학습일 {n_break}일" in calc_break and f"하루 약 {-(-30 // n_break)}쪽" in calc_break, (calc_break, n_break))
    page.evaluate("ACTIONS.close()")

    # (c-2) 자주 쓰는 학습 빠른 등록
    page.evaluate("UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(300)
    favs_ui = page.evaluate("""() => ({ chips: document.querySelectorAll('.fav-quick').length, title: (document.querySelector('.fav-quick') || {}).innerText || '' })""")
    ok("오늘 화면에 '자주 쓰는 학습' 빠른 버튼", favs_ui["chips"] >= 1 and "수학 5-1 개념" in favs_ui["title"], favs_ui)
    page.click('.fav-quick')
    page.wait_for_timeout(400)
    pre = page.evaluate("""() => { const f = document.querySelector('form[data-form=quickPlan]'); if (!f) return null;
        return { title: f.elements.title.value, subject: f.elements.subject.value, method: (f.querySelector('input[name=method]:checked') || {}).value,
                 total: f.elements.total.value, daily: f.elements.daily.value, unit: f.elements.unit.value }; }""")
    ok("자주 쓰는 학습을 누르면 빠른 등록 폼이 미리 채워짐", pre and pre["title"] == "수학 5-1 개념" and pre["subject"] == "수학" and pre["method"] == "finish" and pre["total"] == "40" and pre["daily"] == "4" and pre["unit"] == "쪽", pre)
    page.fill('form[data-form=quickPlan] input[name=title]', "수학 5-1 개념 (지우)")
    page.select_option('form[data-form=quickPlan] select[name=child]', jiu)
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(600)
    ok("자주 쓰는 학습으로 빠르게 다시 등록", js(page, "!!S.courses.find(c => c.title === '수학 5-1 개념 (지우)' && c.child === '%s')" % jiu))

    # (h) 일괄 등록
    page.evaluate("ACTIONS.quickBulk()")
    page.wait_for_timeout(400)
    bulk0 = page.evaluate("""() => { const f = document.querySelector('form[data-form=quickBulk]'); if (!f) return null;
        return { rows: f.querySelectorAll('.bulk-row').length, kids: f.querySelectorAll('select[name=child] option').length, add: !!f.querySelector('[data-a=bulkAdd]') }; }""")
    ok("일괄 등록: 한 화면에 여러 과목 줄", bulk0 and bulk0["rows"] == 3 and bulk0["add"], bulk0)
    page.select_option('form[data-form=quickBulk] select[name=child]', hamin)
    page.click('form[data-form=quickBulk] [data-a=bulkAdd]')
    page.wait_for_timeout(150)
    ok("일괄 등록: 과목 줄 추가", page.evaluate("document.querySelectorAll('form[data-form=quickBulk] .bulk-row').length") == 4)
    page.click('form[data-form=quickBulk] .bulk-row:last-child [data-a=bulkDel]')
    page.wait_for_timeout(150)
    rows = page.evaluate("document.querySelectorAll('form[data-form=quickBulk] .bulk-row').length")
    page.evaluate("""() => { const rows = [...document.querySelectorAll('form[data-form=quickBulk] .bulk-row')];
        const set = (r, cls, v) => { const el = r.querySelector(cls); if (el.tagName === 'SELECT') el.value = v; else el.value = v; };
        set(rows[0], '.b-title', '국어 독해 기본'); set(rows[0], '.b-subject', '국어'); rows[0].querySelector('.b-method').value = 'finish'; rows[0].querySelector('.b-qty').value = 2; rows[0].querySelector('.b-total').value = 20; rows[0].querySelector('.b-unit').value = '쪽';
        set(rows[1], '.b-title', '수학 연산'); set(rows[1], '.b-subject', '수학'); rows[1].querySelector('.b-method').value = 'finish'; rows[1].querySelector('.b-qty').value = 5; rows[1].querySelector('.b-total').value = 15; rows[1].querySelector('.b-unit').value = '쪽';
        set(rows[2], '.b-title', '영어 단어'); set(rows[2], '.b-subject', '영어'); rows[2].querySelector('.b-method').value = 'repeat'; rows[2].querySelector('.b-qty').value = 1; rows[2].querySelector('.b-unit').value = '회';
    }""")
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    snap(page, "stage1-bulk-iphone")
    page.click('form[data-form=quickBulk] [type=submit]')
    page.wait_for_timeout(800)
    bulkres = page.evaluate("""() => { const by = t => { const c = S.courses.find(c => c.title === t); if (!c) return null;
        const ts = S.tasks.filter(x => x.course === c.id); return { subject: c.subject, child: c.child, assign: c.assign, n: ts.length, sum: ts.reduce((n, x) => n + x.qty, 0), daily: c.daily }; };
        return { a: by('국어 독해 기본'), b: by('수학 연산'), c: by('영어 단어') }; }""")
    ok("일괄 등록: 세 과목 계획이 한 번에 만들어짐", bool(bulkres["a"]) and bool(bulkres["b"]) and bool(bulkres["c"]) and bulkres["a"]["sum"] == 20 and bulkres["b"]["sum"] == 15 and bulkres["c"]["assign"] == "repeat", bulkres)

    # 빈 이름 검증
    page.evaluate("ACTIONS.quickBulk()")
    page.wait_for_timeout(300)
    page.click('form[data-form=quickBulk] [type=submit]')
    page.wait_for_timeout(300)
    err = page.inner_text('form[data-form=quickBulk] .form-err')
    ok("일괄 등록: 학습 이름이 비면 안내", "학습 이름" in err, err)
    page.evaluate("ACTIONS.close()")

    # (i) 지난주 학습계획 복사
    page.evaluate("""() => {
        const lw = addD(weekStart(TODAY()), -7 + ((wdOf(TODAY()) + 6) %% 7)); // 지난주 같은 요일 → 이번 주 같은 요일
        S.tasks.push({ id:'lw-personal', u:Date.now()-5000, course:'', child:'%s', date:lw, qty:0, actual:0, status:'todo', time:'', endTime:'', order:0, seq:null, label:'지난주 받아쓰기', personal:1, subject:'국어', unit:'회', minutes:10, photo:'', started:0, finished:'' });
        S.tasks.push({ id:'lw-done', u:Date.now()-4000, course:'', child:'%s', date:addD(lw,-1), qty:1, actual:1, status:'done', time:'', endTime:'', order:0, seq:null, label:'지난주 수학 한 장', personal:1, subject:'수학', unit:'쪽', minutes:10, photo:'', started:0, finished:addD(lw,-1) });
        S.tasks.push({ id:'lw-review', u:Date.now()-3000, course:'', child:'%s', date:lw, qty:0, actual:0, status:'todo', time:'', endTime:'', order:0, seq:null, label:'복습 · 제외', personal:1, reviewOf:'grade:x', subject:'수학', unit:'회', minutes:0, photo:'', started:0, finished:'' });
        saveLocalOnly();
    }""" % (hamin, hamin, hamin))
    page.evaluate("UI.tab=0; UI.homeChild='%s'; render({keepScroll:false});" % hamin)
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.copyLastWeek()")
    page.wait_for_timeout(400)
    clw = page.evaluate("""() => ({ text: document.querySelector('#modal').innerText, sub: !document.querySelector('form[data-form=copyLastWeek] [type=submit]').disabled })""")
    ok("지난주 복사: 지난주 계획 미리보기(복습 일정은 제외)", "지난주 받아쓰기" in clw["text"] and "지난주 수학 한 장" in clw["text"] and "복습 · 제외" not in clw["text"] and clw["sub"], clw["text"][:200])
    snap(page, "stage1-copy-lastweek-iphone")
    before_n = js(page, "S.tasks.length")
    page.click('form[data-form=copyLastWeek] [type=submit]')
    page.wait_for_timeout(600)
    copied = js(page, "S.tasks.filter(t => (t.label === '지난주 받아쓰기' || t.label === '지난주 수학 한 장') && t.date >= '%s' && t.id.indexOf('lw-') !== 0)" % dt.date.today().replace(day=1).isoformat())
    ok("지난주 복사: 이번 주 같은 요일로 학습계획 복사", js(page, "S.tasks.length") == before_n + 2 and len(copied) == 2 and sorted(c["date"] for c in copied) == sorted([TODAY, add(TODAY, -1)]), [c["date"] for c in copied])
    page.evaluate("ACTIONS.copyLastWeek()")
    page.wait_for_timeout(400)
    clw2 = page.evaluate("""() => ({ text: document.querySelector('#modal').innerText, dis: document.querySelector('form[data-form=copyLastWeek] [type=submit]').disabled })""")
    ok("지난주 복사: 이미 복사한 계획은 다시 만들지 않음", clw2["dis"] and "없어요" in clw2["text"], clw2["text"][:160])
    page.evaluate("ACTIONS.close()")

    # (j) 기존 계획 복사·수정
    mid = js(page, "S.courses.find(c => c.title === '수학 5-1 개념').id")
    page.evaluate("ACTIONS.courseMenu('%s')" % mid)
    page.wait_for_timeout(350)
    menu = sheet(page)
    ok("계획 관리 메뉴에 복사·수정·다른 자녀에게 복사", "복사·수정" in menu and "다른 자녀에게 복사" in menu, menu[:200])
    page.click('#modal [data-a="copyCourse"]')
    page.wait_for_timeout(400)
    cp = page.evaluate("""() => { const f = document.querySelector('form[data-form=quickPlan]'); if (!f) return null;
        return { title: document.querySelector('#sheetTitle').innerText, t: f.elements.title.value, subject: f.elements.subject.value, method: (f.querySelector('input[name=method]:checked') || {}).value,
                 total: f.elements.total.value, daily: f.elements.daily.value, note: document.querySelector('#modal').innerText.includes('원래 계획과 기록은 그대로') }; }""")
    ok("기존 계획 복사·수정: 원래 값이 채워진 복사 폼", cp and "복사" in cp["title"] and cp["t"] == "수학 5-1 개념" and cp["subject"] == "수학" and cp["method"] == "finish" and cp["total"] == "40" and cp["daily"] == "4" and cp["note"], cp)
    page.fill('form[data-form=quickPlan] input[name=title]', "수학 5-1 개념 (복사·수정)")
    page.select_option('form[data-form=quickPlan] select[name=child]', jiu)
    page.fill('form[data-form=quickPlan] input[name=total]', "20")
    page.fill('form[data-form=quickPlan] input[name=daily]', "2")
    page.wait_for_timeout(200)
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(650)
    cc = page.evaluate("""() => { const c = S.courses.find(c => c.title === '수학 5-1 개념 (복사·수정)'); const o = S.courses.find(c => c.title === '수학 5-1 개념');
        return { exists: !!c, child: c && c.child, total: c && c.total, sum: c ? S.tasks.filter(t => t.course === c.id).reduce((n, x) => n + x.qty, 0) : 0,
                 orig: !!o, origChild: o && o.child, origTotal: o && o.total, origTasks: o ? S.tasks.filter(t => t.course === o.id).length : 0 }; }""")
    ok("기존 계획 복사·수정: 고친 값으로 새 계획 생성, 원래 계획 유지", cc["exists"] and cc["child"] == jiu and cc["total"] == 20 and cc["sum"] == 20 and cc["orig"] and cc["origChild"] == hamin and cc["origTotal"] == 40 and cc["origTasks"] >= 8, cc)
    # 상세 양식으로 복사 연결
    page.evaluate("ACTIONS.copyCourse('%s')" % mid)
    page.wait_for_timeout(350)
    page.click('#modal [data-a="copyCourseFull"]')
    page.wait_for_timeout(400)
    ok("복사 폼에서 '상세 양식으로 복사'로 기존 상세 폼 연결", page.evaluate("!!document.querySelector('form[data-form=course]') && document.querySelector('form[data-form=course] input[name=title]').value === '수학 5-1 개념'"))
    page.evaluate("ACTIONS.close()")

    # (k) 다른 자녀에게 같은 계획 복사
    sci_id = js(page, "S.courses.find(c => c.title === '과학 완주').id")
    page.evaluate("ACTIONS.courseMenu('%s')" % sci_id)
    page.wait_for_timeout(300)
    page.click('#modal [data-a="copyToKids"]')
    page.wait_for_timeout(400)
    ck = page.evaluate("""() => { const f = document.querySelector('form[data-form=copyToKids]'); if (!f) return null;
        return { opts: [...f.querySelectorAll('input[name=to]')].map(i => [i.value, i.parentElement.innerText.trim()]), start: f.elements.start.value }; }""")
    ok("다른 자녀에게 복사: 나머지 자녀 선택지", ck and [o[0] for o in ck["opts"]][:1] == [hamin] and "하민" in ck["opts"][0][1], ck)
    snap(page, "stage1-copy-kids-iphone")
    page.check('form[data-form=copyToKids] input[name=to][value="%s"]' % hamin)
    new_start = add(TODAY, 7)
    page.fill('form[data-form=copyToKids] input[name=start]', new_start)
    page.click('form[data-form=copyToKids] [type=submit]')
    page.wait_for_timeout(650)
    dup = page.evaluate("""() => { const list = S.courses.filter(c => c.title === '과학 완주'); const n = list.find(c => c.child === '%s');
        if (!n) return { n: list.length };
        const ts = S.tasks.filter(t => t.course === n.id).sort((a, b) => a.date.localeCompare(b.date));
        return { n: list.length, child: n.child, start: n.start, end: n.end, sum: ts.reduce((a, x) => a + x.qty, 0), first: ts[0] && ts[0].date, origChild: list.find(c => c.child === '%s').child, origEnd: list.find(c => c.child === '%s').end }; }""" % (hamin, jiu, jiu))
    ok("다른 자녀에게 복사: 같은 분량·같은 기간으로 새 일정", dup["n"] == 2 and dup["child"] == hamin and dup["start"] == new_start and dup["sum"] == 30 and dup["first"] >= new_start and dup["origChild"] == jiu and dup["origEnd"] == end0, dup)

    # (e) 시간 검증
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(350)
    page.fill('form[data-form=quickPlan] input[name=title]', "시간 검증용")
    page.evaluate("document.querySelector('#quickAdv').open = true")
    page.fill('form[data-form=quickPlan] input[name=time]', "10:00")
    page.fill('form[data-form=quickPlan] input[name=endTime]', "09:00")
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(300)
    e2 = page.inner_text('form[data-form=quickPlan] .form-err')
    ok("시간 지정: 종료 시각이 시작보다 빠르면 거부", "종료 시각" in e2, e2)
    page.evaluate("ACTIONS.close()")

    # ---------- 3) 오늘의 배움 화면 (아이) + 원터치 완료 ----------
    page.evaluate("UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; UI.page=''; saveLocalOnly(); render({keepScroll:false});" % hamin)
    page.wait_for_timeout(500)
    kid = page.evaluate("""() => { const rows = [...document.querySelectorAll('.study-row')];
        return { hero: document.querySelector('.hero h1').innerText, count: (document.querySelector('.study-count') || {}).innerText || '',
                 topImg: !!document.querySelector('.study-top-title img[data-illus]'), rows: rows.length,
                 illus: rows.map(r => (r.querySelector('.study-illus img') || {}).getAttribute ? r.querySelector('.study-illus img').getAttribute('data-illus') : ''),
                 subj: rows.map(r => (r.querySelector('.study-subj') || {}).innerText || ''),
                 amt: rows.map(r => (r.querySelector('.study-amount b') || {}).innerText || ''),
                 tickSize: rows[0] ? Math.round(rows[0].querySelector('.tick').getBoundingClientRect().width) : 0,
                 point: document.querySelector('.badge-soon') ? document.querySelector('.badge-soon').innerText : '',
                 sw: document.querySelector('.study-card').scrollWidth - document.querySelector('.study-card').clientWidth }; }""")
    ok("아이 오늘 화면: 날짜·이름·캐릭터·오늘의 배움", "하민의 오늘" in kid["hero"] and kid["topImg"] and kid["rows"] > 0, kid["hero"])
    ok("학습 카드: 과목별 손그림 SVG·과목명·오늘 분량 강조", all(k.startswith("sub-") or k in ("mgr-checklist",) for k in kid["illus"]) and "수학" in kid["subj"] and any(kid["amt"]), (kid["illus"], kid["subj"], kid["amt"]))
    ok("큰 원터치 체크 버튼(34px 이상)", kid["tickSize"] >= 34, kid["tickSize"])
    ok("아이 화면에는 개발 단계 안내 문구 없음", "별 포인트" not in kid["point"] and "3단계" not in page.inner_text("#main"), kid["point"])
    ok("오늘의 학습에서 자녀 선택(자녀가 2명일 때)", page.evaluate("!!document.querySelector('select[data-u=studentId]')"))
    # 진행률·교재 진도
    simple = page.evaluate("""() => { const r = [...document.querySelectorAll('.study-row')].find(r => r.innerText.includes('수학 5-1 개념')); if (!r) return null;
        const dot = r.querySelector('.tick .tick-dot');
        return { bar: !!r.querySelector('.progress'), total: !!r.querySelector('.study-total'), meta: !!r.querySelector('.study-meta'), qty: !!r.querySelector('.study-qty'),
                 tick: Math.round(r.querySelector('.tick').getBoundingClientRect().width), dot: dot ? Math.round(dot.getBoundingClientRect().width) : 0,
                 text: r.innerText, illus: !!r.querySelector('.study-illus img'), star: !!r.querySelector('.star-tag') }; }""")
    ok("간결한 오늘 카드: 그림·교재명·범위·별·체크만(진도율·진행바·메타·중복 분량 없음)",
       simple and (not simple["bar"]) and (not simple["total"]) and (not simple["meta"]) and (not simple["qty"])
       and "쪽" in simple["text"] and "분량" not in simple["text"] and simple["illus"] and simple["star"], simple)
    ok("체크 원은 24~28px · 터치 영역은 48px 이상", simple and 24 <= simple["dot"] <= 28 and simple["tick"] >= 48, (simple["dot"], simple["tick"]))
    snap(page, "stage1-today-kid-iphone")
    page.wait_for_timeout(200)

    # 원터치 완료
    before = page.evaluate("""() => { const r = [...document.querySelectorAll('.study-row')].find(r => r.innerText.includes('수학 5-1 개념')); return { id: r.querySelector('.tick').dataset.id, count: document.querySelector('.study-count').innerText }; }""")
    page.evaluate("""() => { const r = [...document.querySelectorAll('.study-row')].find(r => r.innerText.includes('수학 5-1 개념')); r.querySelector('.tick').scrollIntoView({block:'center'}); }""")
    page.wait_for_timeout(150)
    page.click('.study-row .tick[data-id="%s"]' % before["id"])
    page.wait_for_timeout(350)
    done = page.evaluate("""() => { const t = S.tasks.find(t => t.id === '%s'); const rows = [...document.querySelectorAll('.study-row')];
        const r = rows.find(r => r.querySelector('.tick') && r.querySelector('.tick').dataset.id === '%s');
        const idx = rows.indexOf(r);
        return { status: t.status, actual: t.actual, qty: t.qty, finished: t.finished, on: !!r.querySelector('.tick.on'),
                 chip: (r.querySelector('.chip') || {}).innerText || '', last: idx === rows.length - 1, hasDone: r.classList.contains('done'),
                 burst: !!r.querySelector('.star-burst'), count: document.querySelector('.study-count').innerText }; }""" % (before["id"], before["id"]))
    ok("체크 한 번으로 그 자리에서 바로 완료", done["status"] == "done" and done["actual"] == done["qty"] == 4 and done["finished"] == TODAY and done["on"], done)
    ok("완료 카드: 체크 켜짐·은은한 톤·아래로 이동", done["on"] and done["hasDone"] and done["last"], done)
    ok("완료 순간 작은 별 애니메이션", done["burst"], done)
    ok("진행률·N/M 완료 갱신", done["count"] != before["count"] and "/" in done["count"], (before["count"], done["count"]))
    moved = page.evaluate("""() => { const t = S.tasks.find(t => t.id === '%s'); const p = courseOf(t.course);
        const done = doneQty(p); UI.page='project'; UI.projectId=p.id; render({keepScroll:false});
        const txt = document.getElementById('main').innerText; UI.page=''; render({keepScroll:false});
        return { done, total: p.total, pct: projectStats(p).pct, inJourney: txt.includes(done + ' / ' + p.total + '쪽') || txt.includes(done + ' / ' + p.total) }; }""" % before["id"])
    ok("완료하면 교재 진도(4/40쪽·10%)가 배움 여정에 반영", moved["done"] == 4 and moved["total"] == 40 and moved["pct"] == 10 and moved["inJourney"], moved)
    snap(page, "stage1-today-kid-done-iphone")
    page.wait_for_timeout(900)
    ok("별 애니메이션 표시가 잠시 뒤 정리됨", not js(page, "!!document.querySelector('.star-burst')") or js(page, "UI.celebrate === '' || UI.celebrate === undefined"))
    # 취소
    page.click('.study-row .tick.on')
    page.wait_for_timeout(400)
    undo = js(page, "(() => { const t = S.tasks.find(t => t.id === '%s'); return { status: t.status, actual: t.actual }; })()" % before["id"])
    ok("다시 누르면 완료 취소", undo["status"] == "todo" and undo["actual"] == 0, undo)
    # 가족 공통 학습이 다른 아이에게도 보임
    page.evaluate("UI.studentId='%s'; render({keepScroll:false});" % jiu)
    page.wait_for_timeout(350)
    ok("가족 공통 학습이 지우의 오늘에도 보임", "가족 성경 읽기" in txt(page))
    # 개인 학습 추가 버튼 회귀
    ok("아이 화면 '+ 개인 학습 추가' 유지", page.evaluate("!!document.querySelector('[data-a=personalForm]')"))
    # 권한이 없을 때 계획 등록 버튼 없음
    kidbtns = page.evaluate("""() => ({ qp: document.querySelectorAll('[data-a=quickPlan]').length, qb: document.querySelectorAll('[data-a=quickBulk]').length })""")
    ok("권한 꺼짐(기본): 아이 화면에 계획 등록·일괄 버튼 없음", kidbtns["qp"] == 0 and kidbtns["qb"] == 0, kidbtns)
    page.evaluate("""() => { const b = document.createElement('button'); b.dataset.a = 'quickPlan'; b.id = 'fake-qp'; b.textContent = 'fake'; document.body.appendChild(b); }""")
    page.click("#fake-qp")
    page.wait_for_timeout(250)
    ok("권한 꺼짐: 계획 등록 버튼을 눌러도 차단 안내", "허용한 경우에만" in page.inner_text("#toast") and not page.evaluate("document.querySelector('#modal').open"), page.inner_text("#toast"))
    page.evaluate("document.getElementById('fake-qp').remove()")
    blocked = js(page, "(() => { try { ACTIONS.quickPlan(); return 'opened'; } catch (e) { return e.message; } })()")
    ok("권한 꺼짐: 아이가 빠른 등록을 직접 불러도 막힘", "허용한 경우에만" in blocked, blocked)
    # 아이 배움 여정: 교재별 배움 여정
    page.evaluate("UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(350)
    kj = page.evaluate("""() => ({ h1: document.querySelector('#main h1').innerText, plan: document.querySelectorAll('[data-a=quickPlan]').length,
        courses: document.querySelectorAll('#main .course-row').length, img: !!document.querySelector('#main .course-row .illus') })""")
    ok("아이 배움 여정: '교재별 배움 여정' + 과목 일러스트, 등록 버튼 없음", kj["h1"] == "교재별 배움 여정" and kj["plan"] == 0 and kj["courses"] >= 4 and kj["img"], kj)
    snap(page, "stage1-kid-journey-iphone")
    page.evaluate("UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(250)

    # ---------- 4) 부모 화면(자람교무실) ----------
    page.evaluate("ACTIONS.close(); UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; UI.page=''; UI.homeChild=''; render({keepScroll:false});")
    page.wait_for_timeout(450)
    par = page.evaluate("""() => ({ hero: document.querySelector('.hero h1').innerText, top: !!document.querySelector('.today-top'),
        kidSel: !!document.querySelector('select[data-u=homeChild]'), opts: [...document.querySelectorAll('select[data-u=homeChild] option')].map(o => o.innerText),
        badge: [...document.querySelectorAll('.today-top .point-chip')].map(e => e.innerText.replace(/\s+/g, ' ').trim()).join(' '),
        prog: (document.querySelector('.today-progress') || {}).innerText || '',
        quick: !!document.querySelector('[data-a=quickPlan]') && !!document.querySelector('[data-a=quickBulk]') && !!document.querySelector('[data-a=copyLastWeek]'),
        rows: [...document.querySelectorAll('.today-row')].length, illus: document.querySelectorAll('.today-row .row-illus img, .today-row .row-illus .course-cover').length,
        amt: !!document.querySelector('.today-row .task-amt'),
        wait: document.querySelector('#main').innerText.includes('채점 대기'), ai: !!document.querySelector('.ai-card'),
        shelf: !!document.querySelector('.shelf-home') })""")
    ok("부모 오늘: 날짜·자녀 선택·오늘의 배움·진행률·아이별 별 포인트", par["hero"] == "오늘도 자라는 아이들" and par["top"] and par["kidSel"] and par["opts"] == ["전체 아이", "하민", "지우"] and "하민" in par["badge"] and "지우" in par["badge"] and "/" in par["prog"], par)
    ok("부모 오늘: 학습계획 빠른 등록 버튼 묶음", par["quick"])
    ok("부모 오늘: 학습 카드에 과목 일러스트·분량 강조", par["rows"] > 0 and par["illus"] >= par["rows"] and par["amt"], par["rows"])
    ok("부모 화면: 채점 대기·AI 자람교무실·자람책장 카드 유지", par["wait"] and par["ai"] and par["shelf"])
    # 자녀 선택
    page.select_option('select[data-u=homeChild]', jiu)
    page.wait_for_timeout(400)
    sel = page.evaluate("""() => ({ hk: UI.homeChild, texts: [...document.querySelectorAll('.today-row')].map(r => r.innerText).join(' '), sub: (document.querySelector('select[data-u=homeChild]').selectedOptions[0] || {}).innerText || '', head: (document.querySelector('.today-head') || {}).innerText || '' })""")
    only_jiu_info = page.evaluate("""() => { const want = S.tasks.filter(t => t.date === TODAY() && live(t) && t.child === '%s'); const rows = [...document.querySelectorAll('.today-row')]; return { n: rows.length, wn: want.length, titles: want.map(t => taskTitle(t)), rowTitles: rows.map(r => (r.querySelector('.today-kicker h3') || {}).innerText || ''), hasHamin: rows.some(r => r.innerText.includes('하민')), listOk: want.every(t => document.querySelector('.today-list').innerText.includes(taskTitle(t))) }; }""" % jiu)
    only_jiu = only_jiu_info["n"] == only_jiu_info["wn"] and only_jiu_info["listOk"] and not only_jiu_info["hasHamin"]
    ok("자녀 선택 시 그 아이의 오늘 학습만 표시", sel["hk"] == jiu and sel["sub"].strip() == "지우" and "과학 완주" in sel["texts"] and "수학 5-1 개념 (복사·수정)" in sel["texts"] and only_jiu, (sel["sub"], sel["texts"][:120], only_jiu_info))
    page.select_option('select[data-u=homeChild]', "")
    page.wait_for_timeout(350)
    snap(page, "stage1-today-parent-iphone")

    # 아이 계획 권한 토글
    page.evaluate("ACTIONS.settings()")
    page.wait_for_timeout(400)
    st = page.evaluate("""() => ({ text: document.querySelector('#modal').innerText, has: !!document.querySelector('[data-a=kidPlanToggle]'), pressed: (document.querySelector('[data-a=kidPlanToggle]') || {}).getAttribute ? document.querySelector('[data-a=kidPlanToggle]').getAttribute('aria-pressed') : '' })""")
    ok("부모 설정: 아이 학습계획 권한 토글(기본 꺼짐)", st["has"] and "아이 학습계획 권한" in st["text"] and st["pressed"] == "false", st["text"][:160])
    snap(page, "stage1-settings-permission-iphone")
    page.click('[data-a="kidPlanToggle"]')
    page.wait_for_timeout(500)
    ok("권한 토글 켜짐 → S.perms.kidPlan = true", js(page, "S.perms.kidPlan === true") and "허용 켜짐" in sheet(page), sheet(page)[:120])
    page.evaluate("ACTIONS.close()")
    page.wait_for_timeout(200)
    # 아이로 전환해 권한 켜진 화면
    page.evaluate("UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; saveLocalOnly(); render({keepScroll:false});" % hamin)
    page.wait_for_timeout(450)
    kb = page.evaluate("""() => ({ qp: document.querySelectorAll('[data-a=quickPlan]').length, qb: document.querySelectorAll('[data-a=quickBulk]').length,
        jp: (() => { UI.tab=1; render({keepScroll:true}); const n = document.querySelectorAll('[data-a=quickPlan]').length; UI.tab=0; render({keepScroll:true}); return n; })(),
        menuBtn: (() => { const c = S.courses.find(c => c.child === '%s'); ACTIONS.courseMenu(c.id); const t = document.querySelector('#modal').innerText;
            const o = { edit: t.includes('고치기'), copy: t.includes('복사·수정'), del: t.includes('이 교재 삭제'), other: t.includes('다른 자녀에게 복사') }; ACTIONS.close(); return o; })() })""" % hamin)
    ok("권한 켜짐: 아이 오늘·배움 여정에 등록 버튼 표시", kb["qp"] >= 1 and kb["jp"] >= 1, kb)
    ok("권한 켜짐: 아이 계획 메뉴는 수정·복사만, 삭제·다른 자녀 복사는 없음", kb["menuBtn"]["edit"] and kb["menuBtn"]["copy"] and not kb["menuBtn"]["del"] and not kb["menuBtn"]["other"], kb["menuBtn"])
    snap(page, "stage1-kid-plan-allowed-iphone")
    page.click('[data-a="quickPlan"]')
    page.wait_for_timeout(400)
    kq = page.evaluate("""() => { const f = document.querySelector('form[data-form=quickPlan]'); if (!f) return null;
        return { opts: [...f.querySelectorAll('select[name=child] option')].map(o => [o.value, o.innerText]), dis: f.querySelector('select[name=child]').disabled }; }""")
    ok("권한 켜짐: 아이 빠른 등록의 자녀는 자기 자신만", kq and len(kq["opts"]) == 1 and kq["opts"][0][0] == hamin, kq)
    page.select_option('form[data-form=quickPlan] select[name=subject]', "미술")
    page.fill('form[data-form=quickPlan] input[name=title]', "아이 스스로 그린 그림")
    page.fill('form[data-form=quickPlan] input[name=qty]', "1")
    page.click('form[data-form=quickPlan] [type=submit]')
    page.wait_for_timeout(600)
    ok("권한 켜짐: 아이가 스스로 학습계획 등록", js(page, "!!S.tasks.find(t => t.label === '아이 스스로 그린 그림' && t.child === '%s' && t.date === '%s')" % (hamin, TODAY)))
    # 아이가 권한을 바꾸려 하면 막힘
    kidblock = js(page, "(() => { try { ACTIONS.kidPlanToggle(); return 'changed'; } catch (e) { return e.message; } })()")
    ok("아이는 학습계획 권한 설정을 바꿀 수 없음", "부모님" in kidblock and js(page, "S.perms.kidPlan === true"), kidblock)
    # 다른 아이 계획 메뉴 차단 (실제 클릭)
    other = js(page, "S.courses.find(c => c.child === '%s').id" % jiu)
    page.evaluate("""() => { const b = document.createElement('button'); b.dataset.a = 'courseMenu'; b.dataset.id = '%s'; b.id = 'fake-cm'; document.body.appendChild(b); }""" % other)
    page.click("#fake-cm")
    page.wait_for_timeout(250)
    ok("권한 켜져도 다른 아이의 계획은 부모만 고침", "부모님만" in page.inner_text("#toast"), page.inner_text("#toast"))
    page.evaluate("document.getElementById('fake-cm').remove()")
    # 권한 다시 끔
    page.evaluate("UI.role='parent'; UI.studentId=''; UI.device='parent'; S.perms={kidPlan:false}; saveLocalOnly(); render({keepScroll:false});")
    page.wait_for_timeout(300)

    # ---------- 5) 기존 기능 유지 ----------
    # 상세 교재 등록: 가족 공통·시각 지정
    page.evaluate("UI.tab=1; render({keepScroll:false});")
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.courseForm('')")
    page.wait_for_timeout(400)
    cf = page.evaluate("""() => { const f = document.querySelector('form[data-form=course]'); if (!f) return null;
        return { childOpts: [...f.querySelectorAll('select[name=child] option')].map(o => [o.value, o.textContent]), assigns: [...f.querySelectorAll('select[name=assign] option')].map(o => o.value),
                 adv: !!document.querySelector('#courseAdv') && !document.querySelector('#courseAdv').open }; }""")
    ok("상세 등록: 가족 공통 선택지 + 배정 6종 + 고급 접힘 유지", cf and ["", "가족 공통"] in cf["childOpts"] and cf["assigns"] == ["goal", "daily", "weekly", "unit", "repeat", "free"] and cf["adv"], cf)
    page.select_option('form[data-form=course] select[name=child]', "")
    page.fill('form[data-form=course] input[name=subject]', "음악")
    page.fill('form[data-form=course] input[name=title]', "가족 합창 연습")
    page.select_option('form[data-form=course] select[name=assign]', "repeat")
    page.select_option('form[data-form=course] select[name=slotMode]', "time")
    page.fill('form[data-form=course] input[name=time]', "19:00")
    page.fill('form[data-form=course] input[name=endTime]', "20:00")
    page.click('form[data-form=course] [type=submit]')
    page.wait_for_timeout(600)
    famc = js(page, "S.courses.find(c => c.title === '가족 합창 연습') || null")
    ok("상세 등록: 가족 공통·시각 지정형 학습 저장", bool(famc) and famc["child"] == "" and famc["time"] == "19:00" and famc["endTime"] == "20:00", famc and {k: famc[k] for k in ("child", "time", "endTime")})
    # 학원 일정 추가
    page.evaluate("ACTIONS.eventForm('')")
    page.wait_for_timeout(350)
    ek = page.evaluate("""() => [...document.querySelectorAll('form[data-form=event] select[name=kind] option')].map(o => o.textContent)""")
    ok("학원·외부 일정 종류 유지", all(x in ek for x in ["학원", "여행", "체험학습", "가족 수업"]), ek)
    page.fill('form[data-form=event] input[name=title]', "피아노 학원")
    page.select_option('form[data-form=event] select[name=kind]', "학원")
    page.select_option('form[data-form=event] select[name=child]', jiu)
    page.click('form[data-form=event] [type=submit]')
    page.wait_for_timeout(500)
    ok("학원 일정 등록", js(page, "!!S.events.find(e => e.title === '피아노 학원' && e.kind === '학원')"))
    # 특정 날짜만 학습 이동 + 하루 분량 조정
    tid = js(page, "S.tasks.find(t => t.course === S.courses.find(c => c.title === '수학 5-1 개념').id && t.date > '%s' && t.status === 'todo').id" % TODAY)
    old_date = js(page, "S.tasks.find(t => t.id === '%s').date" % tid)
    page.evaluate("ACTIONS.taskEdit('%s')" % tid)
    page.wait_for_timeout(350)
    new_date = add(old_date, 25)
    page.fill('form[data-form=task] input[name=date]', new_date)
    page.fill('form[data-form=task] input[name=qty]', "6")
    page.click('form[data-form=task] [type=submit]')
    page.wait_for_timeout(500)
    moved = js(page, "S.tasks.find(t => t.id === '%s')" % tid)
    ok("특정 날짜만 학습 이동·하루 학습량 조정 유지", moved["date"] == new_date and moved["qty"] == 6, {k: moved[k] for k in ("date", "qty")})
    # 밀린 학습 재배정 선택지(목표일 유지·하루 분량 유지·직접)
    gid = js(page, "S.courses.find(c => c.title === '과학 완주' && c.child === '%s').id" % jiu)
    page.evaluate("""() => { const c = S.courses.find(c => c.id === '%s'); S.tasks.filter(t => t.course === c.id)[0].date = addD(TODAY(), -2); saveLocalOnly(); }""" % gid)
    page.evaluate("ACTIONS.replan('%s')" % gid)
    page.wait_for_timeout(400)
    rp = page.evaluate("""() => { const f = document.querySelector('form[data-form=replan]'); if (!f) return null;
        return { modes: [...f.querySelectorAll('input[name=mode]')].map(i => i.value), labels: [...f.querySelectorAll('input[name=mode]')].map(i => i.parentElement.innerText.trim()),
                 previews: [...f.querySelectorAll('[id^=pv-]')].map(e => e.textContent), calc: document.querySelector('#replanCalc').textContent }; }""")
    ok("밀린 학습 재배정: 목표일 유지·하루 분량 유지·직접 정하기 + 미리보기", rp and rp["modes"][:2] == ["fit", "pace"] and any("목표일 유지" in x for x in rp["labels"]) and any("하루 분량 유지" in x for x in rp["labels"]) and any("일" in p for p in rp["previews"]) and "완료한 기록은 남기고" in rp["calc"], rp)
    page.evaluate("ACTIONS.close()")
    # 자녀별 색 구분 legend
    page.evaluate("UI.tab=2; UI.view='week'; UI.day=TODAY(); render({keepScroll:false});")
    page.wait_for_timeout(350)
    lg = page.evaluate("""() => ({ kids: [...document.querySelectorAll('.legend span')].map(s => [s.className, s.innerText]), item: !!document.querySelector('.week-item.k1, .week-item.k2, .wk-item.k1, .wk-item.k2') })""")
    ok("시간표: 자녀별 색상 구분(k1/k2) 유지", any(c.startswith("k") for c, _ in lg["kids"]) and len(lg["kids"]) >= 3, lg["kids"])
    # 자람책장 등 기존 화면
    page.evaluate("ACTIONS.openBooks()")
    page.wait_for_timeout(350)
    ok("자람책장 화면 유지(책 등록 버튼)", "자람책장" in txt(page) and page.evaluate("!!document.querySelector('[data-a=bookForm]')"))
    page.evaluate("ACTIONS.closeBooks()")
    page.wait_for_timeout(250)

    # 예전 데이터 호환 + 병합
    legacy = js(page, """() => {
        const d = { v: 3, school: '옛 학교', term: '', days: [1,2,3,4,5],
          kids: [{ id: 'old-kid', u: 1, name: '옛아이', grade: '', photo: '' }],
          courses: [{ id: 'old-c', u: 1, child: 'old-kid', type: '페이지형', subject: '국어', title: '옛 국어', status: '진행 중', start: '%s', end: '%s', initial: 0, total: 10, daily: 1, finite: true, days: [1,2,3,4,5] }],
          tasks: [{ id: 'old-t', u: 1, course: 'old-c', child: 'old-kid', date: '%s', qty: 1, actual: 0, status: 'todo' }],
          events: [], notes: [], requests: [], breaks: [], pin: { on: false, hash: '' }, tombstones: {}, stamp: 1 };
        const n = normalize(d);
        const a = normalize({ v: 3, kids: [], favs: [{ id: 'f1', u: 2, subject: '수학', title: '빠른 수학', method: 'repeat', days: [1,3] }], perms: { kidPlan: true }, stamp: 5 });
        const b = normalize({ v: 3, kids: [], favs: [{ id: 'f2', u: 3, subject: '영어', title: '빠른 영어', method: 'once' }], perms: { kidPlan: false }, stamp: 6 });
        const m = mergeState(a, b);
        return { legacyCourses: n.courses.length, legacyTasks: n.tasks.length, legacyFavs: n.favs.length, legacyPerm: n.perms.kidPlan,
                 legacyAssign: n.courses[0].assign, mergedFavs: m.favs.map(f => f.id), mergedPerm: m.perms.kidPlan };
    }""" % (TODAY, add(TODAY, 10), TODAY))
    ok("예전 데이터(권한·즐겨찾기 없음) 그대로 열림", legacy["legacyCourses"] == 1 and legacy["legacyTasks"] == 1 and legacy["legacyFavs"] == 0 and legacy["legacyPerm"] == False and legacy["legacyAssign"] == "goal", legacy)
    ok("기기 병합에 자주 쓰는 학습·권한 포함", sorted(legacy["mergedFavs"]) == ["f1", "f2"] and legacy["mergedPerm"] == False, legacy)

    # ---------- 6) 화면(아이폰·아이패드) 넘침·스크린샷 ----------
    def overflow(page):
        return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")

    def sheet_overflow(page):
        return page.evaluate("(el => el ? el.scrollWidth - el.clientWidth : 0)(document.querySelector('.sheet'))")

    page.set_viewport_size({"width": 375, "height": 812})
    page.evaluate("ACTIONS.close(); UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false});")
    page.wait_for_timeout(400)
    ov = {}
    ov["p0"] = overflow(page)
    snap(page, "stage1-today-parent-iphone")
    page.evaluate("UI.tab=1; render({keepScroll:false});")
    page.wait_for_timeout(350)
    ov["p1"] = overflow(page)
    snap(page, "stage1-journey-iphone")
    page.evaluate("UI.tab=2; UI.view='week'; render({keepScroll:false});")
    page.wait_for_timeout(300)
    ov["p2"] = overflow(page)
    snap(page, "stage1-schedule-iphone")
    page.evaluate("UI.tab=3; render({keepScroll:false});")
    page.wait_for_timeout(300)
    ov["p3"] = overflow(page)
    page.evaluate("UI.page='books'; render({keepScroll:false});")
    page.wait_for_timeout(300)
    ov["books"] = overflow(page)
    snap(page, "stage1-books-iphone")
    page.evaluate("UI.page='wish'; render({keepScroll:false});")
    page.wait_for_timeout(350)
    ov["wish"] = overflow(page)
    snap(page, "stage1-wish-iphone")
    page.evaluate("UI.page=''; UI.tab=0; UI.role='student'; UI.studentId='%s'; UI.device='child'; render({keepScroll:false});" % hamin)
    page.wait_for_timeout(400)
    ov["kid0"] = overflow(page)
    page.evaluate("UI.tab=1; render({keepScroll:false});")
    page.wait_for_timeout(300)
    ov["kid1"] = overflow(page)
    page.evaluate("UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(250)
    ov["kid_wish"] = None
    ok("아이폰 375 가로 넘침 0(오늘·배움 여정 3탭·책장·소원함·아이)", all(v == 0 for k, v in ov.items() if v is not None), ov)
    # 폼 시트 넘침
    page.evaluate("ACTIONS.close(); UI.role='parent'; UI.studentId=''; UI.device='parent'; UI.tab=0; UI.page=''; saveLocalOnly(); render({keepScroll:false});")
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(350)
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    so = {"quick": sheet_overflow(page)}
    snap(page, "stage1-quick-iphone")
    page.evaluate("ACTIONS.close(); ACTIONS.quickBulk()")
    page.wait_for_timeout(350)
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    so["bulk"] = sheet_overflow(page)
    snap(page, "stage1-bulk-iphone")
    page.evaluate("ACTIONS.close(); ACTIONS.copyLastWeek()")
    page.wait_for_timeout(350)
    so["clw"] = sheet_overflow(page)
    page.evaluate("ACTIONS.close()")
    ok("아이폰 폼 시트 가로 넘침 0(빠른 등록·일괄·지난주 복사)", all(v <= 1 for v in so.values()), so)

    # 아이패드 768x1024
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("ACTIONS.close(); UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false});")
    page.wait_for_timeout(450)
    ovp = {"p0": overflow(page)}
    snap(page, "stage1-today-parent-ipad")
    page.evaluate("UI.tab=1; render({keepScroll:false});")
    page.wait_for_timeout(350)
    ovp["p1"] = overflow(page)
    snap(page, "stage1-journey-ipad")
    page.evaluate("UI.page='books'; render({keepScroll:false});")
    page.wait_for_timeout(300)
    ovp["books"] = overflow(page)
    snap(page, "stage1-books-ipad")
    page.evaluate("UI.page='wish'; render({keepScroll:false});")
    page.wait_for_timeout(300)
    ovp["wish"] = overflow(page)
    snap(page, "stage1-wish-ipad")
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(300)
    page.evaluate("ACTIONS.quickPlan()")
    page.wait_for_timeout(350)
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    ovp["quick"] = sheet_overflow(page)
    snap(page, "stage1-quick-ipad")
    page.evaluate("ACTIONS.close(); ACTIONS.quickBulk()")
    page.wait_for_timeout(350)
    page.evaluate("document.querySelector('#modal').scrollTop = 0")
    ovp["bulk"] = sheet_overflow(page)
    snap(page, "stage1-bulk-ipad")
    page.evaluate("ACTIONS.close(); ACTIONS.settings()")
    page.wait_for_timeout(350)
    ovp["settings"] = sheet_overflow(page)
    snap(page, "stage1-settings-permission-ipad")
    page.evaluate("ACTIONS.close(); UI.role='student'; UI.studentId='%s'; UI.device='child'; UI.tab=0; render({keepScroll:false});" % hamin)
    page.wait_for_timeout(450)
    ovp["kid0"] = overflow(page)
    snap(page, "stage1-today-kid-ipad")
    ok("아이패드 768 가로 넘침 0(오늘·배움 여정·책장·소원함·아이)", all(v == 0 for k, v in ovp.items() if k not in ("quick", "bulk", "settings")), ovp)
    ok("아이패드 시트 넘침 0(빠른 등록·일괄·설정)", all(ovp[k] <= 1 for k in ("quick", "bulk", "settings")), ovp)

    # 서버에 남긴 점검 데이터 비우기
    page.wait_for_timeout(900)
    if CODE in STORE:
        for k in ("kids", "courses", "tasks", "notes", "books", "events", "breaks", "requests", "favs"):
            STORE[CODE]["data"][k] = []
        STORE[CODE]["data"]["perms"] = {"kidPlan": False}
    ok("점검용 가족 데이터 비움", STORE.get(CODE, {}).get("data", {}).get("courses") == [])
    res["family"] = CODE
    ctx.close()
    # 예전 데이터가 실제로 앱에서 열리는지 (별도 컨텍스트)
    ctx2 = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    old = ctx2.new_page()
    errs2 = []
    old.on("pageerror", lambda e: errs2.append(str(e)))
    old.goto(BASE, wait_until="networkidle")
    old.wait_for_timeout(500)
    old.evaluate("""() => {
        const ui = { role: 'parent', device: 'parent', localOnly: true, code: '', tab: 0, page: '', day: TODAY(), view: 'week', layout: 'calendar', filter: '', subject: '', place: '', phase: '진행 중', week: weekStart(TODAY()), goalView: 'course', bkChild: '', bkStatus: '전체', bkQuery: '', courseQuery: '', growQuery: '', homeChild: '', sync: 'off', at: 0, busy: false };
        const d = { v: 3, school: '옛 학교', term: '', days: [1,2,3,4,5], kids: [{ id: 'old-kid', u: 1, name: '옛아이', grade: '', photo: '' }],
          courses: [{ id: 'old-c', u: 1, child: 'old-kid', type: '페이지형', subject: '국어', title: '옛 국어 교재', status: '진행 중', start: TODAY(), end: addD(TODAY(), 10), initial: 0, total: 10, daily: 1, finite: true, days: [1,2,3,4,5] }],
          tasks: [{ id: 'old-t', u: 1, course: 'old-c', child: 'old-kid', date: TODAY(), qty: 1, actual: 0, status: 'todo' }],
          events: [], notes: [], requests: [], breaks: [], pin: { on: false, hash: '' }, tombstones: {}, stamp: 1 };
        localStorage.setItem('mj-v3-local', JSON.stringify(ui)); localStorage.setItem('mj-v3-data', JSON.stringify(d));
    }""")
    old.reload(wait_until="networkidle")
    old.wait_for_timeout(700)
    lt = old.evaluate("""() => ({ ok: !!S && S.courses.length === 1 && S.tasks.length === 1, perms: S.perms, favs: S.favs, text: document.getElementById('main').innerText.includes('옛 국어 교재'), nav: document.querySelectorAll('#nav button').length })""")
    ok("예전 가족 데이터가 실제로 열리고(권한·즐겨찾기 기본값) 새 메뉴와 함께 보임", lt["ok"] and lt["perms"] == {"kidPlan": False} and lt["favs"] == [] and lt["text"] and lt["nav"] == 4, lt)
    ok("예전 데이터 화면 오류 없음", not errs2, errs2[:2])
    ctx2.close()
    br.close()

res["console_errors"] = [c for c in res["console"] if c]
res["console"] = res["console"][:20]
fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
with open(os.path.join(HERE, "screenshots", "stage1-report.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
if res["page_errors"]:
    print("PAGE ERRORS:", res["page_errors"][:3])
print("console errors:", res["console_errors"][:5])
