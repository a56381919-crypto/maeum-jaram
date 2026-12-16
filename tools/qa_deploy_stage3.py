"""배포본 점검 — 3차 디자인 완성도(색감·학습 카드·굽이진 성장 길·자람책장·소원함).

- 배포 URL 에서 그대로 내려받은 파일이 저장소와 같은지(SHA-256) 확인(deploy_copy.py)
- '이 기기에만 쓰기'(로컬 전용)로만 진행 — Supabase(mj_families)에 아무것도 쓰지 않음
- 바깥(서버) 요청 0, 콘솔/페이지 오류 0, 깨진 이미지 0, 가로 넘침 0 (iPhone 375 · iPad 768)
- 점무늬 배경 제거, 빈 흰 원/초록 체크, 분량 20px 이상, 과목 일러스트 48px 이상,
  S자 성장 길(곡선 경로·진행 채움·다섯 단계), 소원함 2열 카드, 영문 소제목 없음

사용: python3 tools/qa_deploy_stage3.py (배포가 끝난 뒤)
결과: screenshots/deploy-stage3-report.json, screenshots/deploy-stage3-*.png
"""
import os, json, base64, io, hashlib, threading, socketserver, http.server, functools, datetime as dt, subprocess
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(HERE, ".tmp", "deploy")
HERE_TOP = HERE

r = subprocess.run(["python3", os.path.join(HERE, "tools", "deploy_copy.py")], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode != 0:
    print(r.stderr.strip()[:400])
COPY = json.load(open(os.path.join(ROOT, "manifest-copy.json"), encoding="utf-8"))

TODAY = dt.date.today().isoformat()
res = {"step": [], "console": [], "page_errors": [], "requests": [], "shots": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]


def make_covers():
    from PIL import Image, ImageDraw
    specs = [("cv1", (248, 203, 75), (244, 103, 122), (89, 66, 7)),
             ("cv2", (191, 232, 200), (103, 184, 120), (31, 93, 56)),
             ("cv3", (207, 232, 251), (94, 167, 221), (30, 78, 116)),
             ("cv4", (251, 208, 220), (237, 143, 169), (122, 41, 66))]
    out = {}
    for key, bg, accent, ink in specs:
        im = Image.new("RGB", (300, 450), bg)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 26, 450], fill=tuple(int(c * .82) for c in bg))
        d.ellipse([190, 60, 260, 130], fill=accent)
        d.rounded_rectangle([52, 220, 250, 248], 14, fill=accent)
        d.rounded_rectangle([52, 270, 190, 298], 14, fill=accent)
        d.rectangle([52, 330, 250, 334], fill=ink)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=88)
        out[key] = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    return out


COVERS = make_covers()

SEED = """() => {
  const ui = { role:'parent', device:'parent', localOnly:true, code:'', tab:0, page:'', day: TODAY(), view:'week', layout:'calendar', filter:'', subject:'', place:'', phase:'진행 중', week: weekStart(TODAY()), goalView:'course', projectId:'', cardTools:false, bkChild:'', bkStatus:'전체', bkQuery:'', courseQuery:'', growQuery:'', homeChild:'', sync:'off', at:0, busy:false };
  const d = { v:3, school:'마음자람홈스쿨', term:'', days:[1,2,3,4,5],
    kids:[{id:'k1', u:1, name:'하민', grade:'초6', photo:''},{id:'k2',u:1,name:'지우',grade:'초4',photo:''}],
    courses:[], tasks:[], events:[], notes:[], requests:[], breaks:[], books:[], exams:[], goals:[], favs:[], perms:{kidPlan:false}, pin:{on:true,hash:'2580'}, tombstones:{}, stamp:1 };
  localStorage.setItem('mj-v3-local', JSON.stringify(ui));
  localStorage.setItem('mj-v3-data', JSON.stringify(d));
}"""

ADD = """() => {
  const mk = (child, subject, title, type, total, daily) => registerQuickCourse(quickCourseRecord({ child, subject, title, type, assign: total ? 'daily' : 'repeat', start: TODAY(), total: total || 0, daily, weekly: 1, days: [1,2,3,4,5], minutes: 25 }));
  mk('k1', '수학', '수학 5-1 개념', '페이지형', 40, 2);
  mk('k1', '국어', '초5 국어 독해', '페이지형', 30, 1);
  mk('k2', '영어', '매직트리 하우스 1권', '페이지형', 70, 3);
  mk('k2', '한국사', '용선생 한국사 1회독', '강의형', 40, 4);
  mk('k2', '독서', '매일 책 읽기', '횟수형', 0, 1);
  mk('k1', '과학', '과학 실험 노트', '프로젝트형', 12, 1);
  let cnt = 0;
  S.tasks.filter(t => { const c = courseOf(t.course); return c && c.title === '수학 5-1 개념'; }).slice(0, 6).forEach(t => { t.actual = t.qty; t.status = 'done'; t.finished = t.date; });
  cnt = 0;
  S.tasks.filter(t => { const c = courseOf(t.course); return c && c.title === '용선생 한국사 1회독'; }).forEach(t => { if (cnt < 31) { t.actual = t.qty; t.status = 'done'; t.finished = t.date; cnt++; } });
  const p = S.courses.find(c => c.title === '수학 5-1 개념');
  p.reward = { text: '가족 영화관 나들이', icon: 'rew-trophy' };
  const cv = window.__CV || {};
  Object.keys(cv).forEach(k => PHOTO_MEM.set(k, cv[k]));
  S.books.push({ id:'b1', u:Date.now()+1, title:'몽실 언니', author:'권정생', pages:300, status:'읽는 중', child:'k1', memo:'', cover:'p:cv1', lastPage:128, plan:{mode:'pages', perDay:10} });
  S.books.push({ id:'b2', u:Date.now()+2, title:'정글북', author:'러디어드 키플링', pages:280, status:'읽는 중', child:'k2', memo:'', cover:'p:cv2', lastPage:60, plan:{mode:'pages', perDay:10} });
  S.books.push({ id:'b3', u:Date.now()+3, title:'어린 왕자', author:'생텍쥐페리', pages:160, status:'읽을 예정', child:'', memo:'', cover:'p:cv3', lastPage:0 });
  S.books.push({ id:'b4', u:Date.now()+4, title:'용선생 한국사 1', author:'사회평론', pages:240, status:'완독', child:'k2', memo:'', cover:'p:cv4', lastPage:240, finished: addD(TODAY(), -3) });
  save({ keepScroll: true });
}"""

# ---------- 1) 해시 일치 ----------
sha = COPY.get("sha256", {})
ok("배포본 app.js 가 저장소와 같음(SHA-256)", COPY.get("local_app_matches_deploy") is True, COPY.get("base"))
ok("배포본 주요 코드·일러스트 41종 모두 저장소와 같음", COPY.get("mismatched") == [], COPY.get("mismatched"))
local_ok = True
for rel in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html"]:
    loc = hashlib.sha256(open(os.path.join(HERE, rel), "rb").read()).hexdigest()
    if loc != sha.get(rel):
        local_ok = False
ok("직접 계산한 SHA-256 도 배포본과 일치", local_ok)
res["sha256"] = {k: sha.get(k) for k in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html"]}

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.on("request", lambda q: res["requests"].append(q.url))
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(600)
    ok("배포본이 3차 디자인 코드를 불러옴", page.evaluate("typeof wishView === 'function' && typeof projectPage === 'function' && typeof illusImg === 'function'"))

    # '이 기기에만 쓰기' 로컬 전용 모드로 시작
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(600)
    ok("'이 기기에만 쓰기'(로컬 전용)으로 시작 — 가족 코드 없음", page.evaluate("UI.localOnly === true && UI.code === ''"))

    # 화면 점검용 데이터는 모두 브라우저 안(localStorage·메모리)에만 넣는다
    page.evaluate("(cv) => { window.__CV = cv; }", COVERS)
    page.evaluate(SEED)
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(500)
    ok("새로 열어도 로컬 전용 유지", page.evaluate("UI.localOnly === true && UI.code === ''"))
    page.evaluate("(cv) => { window.__CV = cv; }", COVERS)
    page.evaluate(ADD)
    page.wait_for_timeout(500)


    def shot(name):
        try:
            page.evaluate("document.getElementById('toast').hidden = true")
        except Exception:
            pass
        page.wait_for_timeout(160)
        path = os.path.join(HERE, "screenshots", name + ".png")
        page.screenshot(path=path)
        res["shots"].append(os.path.relpath(path, HERE))


    def overflow():
        return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


    # ---------- 2) 색감·배경·학습 카드 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false});")
    page.wait_for_timeout(500)
    look = page.evaluate("""() => { const cs = e => getComputedStyle(e); const b = document.body;
        const hero = document.querySelector('.hero'); const card = document.querySelector('.today-top');
        const rows = [...document.querySelectorAll('.today-row')];
        const amt = rows[0] ? rows[0].querySelector('.task-amt b') : null;
        const illus = rows[0] ? rows[0].querySelector('.row-illus img, .row-illus .course-cover') : null;
        const sums = [...document.querySelectorAll('.dash-summary > div')].map(x => cs(x).backgroundColor);
        return { bgImg: cs(b).backgroundImage, bg: cs(b).backgroundColor, heroBg: cs(hero).backgroundColor, heroBorder: cs(hero).borderTopColor,
            cardBorder: cs(card).borderTopColor, rows: rows.length,
            rowBgs: [...new Set(rows.map(r => cs(r).backgroundColor))], sums,
            amt: amt ? parseFloat(cs(amt).fontSize) : 0, title: rows[0] ? parseFloat(cs(rows[0].querySelector('h3')).fontSize) : 0,
            illus: illus ? Math.round(illus.getBoundingClientRect().width) : 0,
            firstRow: rows[0] ? Math.round(rows[0].getBoundingClientRect().top) : 0,
            tagText: [...document.querySelectorAll('#main .tag')].map(x => x.innerText).join(' | '), cardTags: [...document.querySelectorAll('.today-top .tag, .today-top .today-head p')].map(x => x.innerText).join(' | '),
            en: ['Curriculum','Growth journey','Wish garden','Bookshelf','Growth journal','Calendar'].filter(x => document.getElementById('main').innerText.includes(x)),
            imgN: document.querySelectorAll('#main img').length, dots: (document.querySelector('.hero-line') || {}).innerText || '' }; }""")
    ok("점무늬 배경 제거 · 깨끗한 아이보리 단색 배경", look["bgImg"] == "none" and look["bg"] in ("rgb(255, 252, 243)", "rgb(250, 249, 244)"), look["bg"])
    ok("과목 카드 바탕색이 3가지 이상으로 또렷하게 구분", len(look["rowBgs"]) >= 3, look["rowBgs"])
    ok("요약 박스 색상 구분(코랄·파랑·초록)", len(set(look["sums"])) == 3, look["sums"])
    ok("오늘 분량 20px 이상 굵은 글씨·교재명보다 큼", look["amt"] >= 20 and look["amt"] > look["title"], (look["amt"], look["title"]))
    ok("과목 일러스트 48px 이상", look["illus"] >= 48, look["illus"])
    ok("첫 화면에서 오늘 학습이 보임(첫 줄 700px 이내)", 0 < look["firstRow"] <= 700, look["firstRow"])
    ok("영문 소제목 없음(Curriculum·Growth journey·Wish garden·Bookshelf·Calendar)", not look["en"], look["en"])
    ok("부모 화면 날짜·중복 문구 정리(오늘의 학습 카드에 날짜 태그 없음)", look["cardTags"] == "" and "오늘의 배움" not in page.inner_text("#main") and look["tagText"].count("12월") == 1, (look["cardTags"], look["tagText"]))
    shot("deploy-stage3-today-parent-iphone")

    # ---------- 3) 아이 오늘 학습 카드 — 빈 흰 원 / 초록 체크 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false});")
    page.wait_for_timeout(500)
    kd = page.evaluate("""() => { const cs = e => getComputedStyle(e); const rows = [...document.querySelectorAll('.study-row')];
        const undone = rows.find(r => !r.querySelector('.tick.on')), done = rows.find(r => r.querySelector('.tick.on'));
        const t1 = undone ? undone.querySelector('.tick') : null, t2 = done ? done.querySelector('.tick') : null;
        const aft = e => cs(e, '::after').content;
        const amt = rows[0] ? parseFloat(cs(rows[0].querySelector('.study-amount b')).fontSize) : 0;
        const title = rows[0] ? parseFloat(cs(rows[0].querySelector('.study-title')).fontSize) : 0;
        const illus = rows[0] ? Math.round((rows[0].querySelector('.study-illus img') || {getBoundingClientRect: () => ({width: 0})}).getBoundingClientRect().width) : 0;
        const top = document.querySelector('.study-top');
        const pBtn = top ? top.querySelector('[data-a=personalForm]') : null;
        return { n: rows.length, tick1: t1 ? { w: Math.round(t1.getBoundingClientRect().width), bg: cs(t1).backgroundColor, text: t1.innerText.trim(), after: aft(t1) } : null,
            tick2: t2 ? { bg: cs(t2).backgroundColor, color: cs(t2).color, text: t2.innerText.trim() } : null,
            amt, title, illus, pBtnInTop: !!pBtn, pBtnText: pBtn ? pBtn.innerText : '',
            topText: top ? top.innerText : '', mainText: document.getElementById('main').innerText }; }""")
    ok("아이 오늘 카드: 미완료는 완전한 빈 흰 원(체크 표시 없음)", kd["tick1"] and kd["tick1"]["bg"] == "rgb(255, 255, 255)" and kd["tick1"]["text"] == "" and kd["tick1"]["after"] in ("none", "normal"), kd["tick1"])
    ok("아이 오늘 카드: 완료는 초록 원 + 흰색 ✓", kd["tick2"] and kd["tick2"]["text"] == "✓" and kd["tick2"]["bg"] != "rgb(255, 255, 255)" and kd["tick2"]["color"] == "rgb(255, 255, 255)", kd["tick2"])
    ok("체크 버튼 터치 영역 48px 이상", kd["tick1"] and kd["tick1"]["w"] >= 48, kd["tick1"] and kd["tick1"]["w"])
    ok("아이 카드 분량 20px 이상·교재명보다 큼·일러스트 46px 이상", kd["amt"] >= 20 and kd["amt"] > kd["title"] and kd["illus"] >= 46, (kd["amt"], kd["title"], kd["illus"]))
    ok("'+ 개인 학습' 버튼이 '오늘의 학습' 제목 바로 옆(카드 머리)에 있음", kd["pBtnInTop"] and "개인 학습" in kd["pBtnText"], kd["topText"][:80])
    ok("아이 화면에 개발 단계 안내 없음(3단계·준비 중)", all(x not in kd["mainText"] for x in ["3단계", "3~4단계", "준비 중"]))
    shot("deploy-stage3-today-kid-iphone")
    ov = {"kid": overflow()}

    # ---------- 4) 굽이진 성장 길 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=1; UI.page=''; render({keepScroll:false});")
    page.wait_for_timeout(500)
    shot("deploy-stage3-journey-list-iphone")
    ov["journey_list"] = overflow()
    mid = page.evaluate("(S.courses.find(c => c.title === '수학 5-1 개념') || {}).id")
    page.evaluate("ACTIONS.projectOpen('%s')" % mid)
    page.wait_for_timeout(600)
    mp = page.evaluate("""() => { const map = document.querySelector('.pj-map'); const svg = map ? map.querySelector('svg') : null;
        const fill = map ? map.querySelector('.pj-map-fill') : null; const base = map ? map.querySelector('.pj-map-base') : null;
        const stops = [...document.querySelectorAll('.pj-stop')];
        const xs = stops.map(s => Math.round(s.getBoundingClientRect().left));
        const ns = stops.map(s => s.querySelector('.pj-node img') ? s.querySelector('.pj-node img').getAttribute('data-illus') : '');
        const box = document.querySelector('.pj-finish-box');
        const label = map ? map.querySelector('.pj-stop-body') : null;
        return { svg: !!svg, base: !!base, fill: !!fill, d: fill ? fill.getAttribute('d') : '', offset: fill ? parseFloat(getComputedStyle(fill).strokeDashoffset) : null,
            stops: stops.length, on: document.querySelectorAll('.pj-stop.on').length, now: document.querySelectorAll('.pj-stop.now').length,
            icons: ns, xs, here: (document.querySelector('.pj-here') || {}).innerText || '',
            finish: box ? box.innerText.replace(/\\n/g, ' ') : '',
            labelBg: label ? getComputedStyle(label).backgroundColor : '', labelPad: label ? getComputedStyle(label).paddingLeft : '',
            stars: document.querySelectorAll('.pj-stop .pj-star').length, text: document.getElementById('main').innerText }; }""")
    ok("성장 길이 세로 목록이 아닌 SVG 곡선 지도(S자 경로)", mp["svg"] and "C" in mp["d"] and mp["base"] and mp["fill"], mp["d"][:60])
    ok("진행 구간(30%)만큼 초록 길이 채워짐", mp["offset"] is not None and 68 <= mp["offset"] <= 72, mp["offset"])
    ok("다섯 단계 노드가 좌→우→좌→우로 배열", mp["stops"] == 5 and mp["xs"][0] < mp["xs"][1] and mp["xs"][1] > mp["xs"][2] and mp["xs"][2] < mp["xs"][3], mp["xs"])
    ok("단계 일러스트 5종 + 지금 여기 + 도착 지점 별 4개", mp["icons"] == ["grow-seed", "grow-sprout", "grow-leaf", "grow-bud", "grow-fruit"] and mp["on"] == 2 and mp["now"] == 1 and mp["here"] == "지금 여기" and mp["stars"] == 4, (mp["icons"], mp["on"], mp["here"], mp["stars"]))
    ok("하단에 '완주까지 N쪽 남았어요!' 안내 박스", "완주까지 28쪽 남았어요!" in mp["finish"], mp["finish"])
    ok("단계 이름 옆 글자에 배경판이 있어 길 위에서도 읽힘", mp["labelBg"] != "rgba(0, 0, 0, 0)" and mp["labelPad"] != "0px", (mp["labelBg"], mp["labelPad"]))
    shot("deploy-stage3-journey-detail-iphone")
    page.evaluate("window.scrollTo(0, 560)")
    page.wait_for_timeout(300)
    shot("deploy-stage3-journey-map-iphone")
    page.evaluate("window.scrollTo(0, 0)")
    ov["journey_detail"] = overflow()

    # ---------- 5) 자람책장 — 표지 중심 ----------
    page.evaluate("UI.page='books'; render({keepScroll:false});")
    page.wait_for_timeout(500)
    bk = page.evaluate("""() => { const cards = [...document.querySelectorAll('.shelf-grid .bk')];
        const covers = [...document.querySelectorAll('.bk-cover')];
        const imgs = [...document.querySelectorAll('.bk-cover .bk-img')];
        return { cards: cards.length, coverW: covers[0] ? Math.round(covers[0].getBoundingClientRect().width) : 0,
            imgOk: imgs.length, loaded: imgs.every(i => i.naturalWidth > 0), pages: document.querySelectorAll('.bk-page').length,
            en: document.getElementById('main').innerText.includes('Bookshelf'), title: (document.querySelector('.bk-title') || {}).innerText || '' }; }""")
    ok("자람책장: 표지 중심 카드(큰 표지·실제 표지 그림)", bk["cards"] == 4 and bk["coverW"] >= 95 and bk["imgOk"] == 4 and bk["loaded"], bk)
    ok("자람책장: 불필요한 숫자 줄(쪽수 텍스트) 제거·영문 소제목 없음", bk["pages"] == 0 and not bk["en"], bk)
    shot("deploy-stage3-books-iphone")
    ov["books"] = overflow()

    # ---------- 6) 소원함 — 2열 카드 ----------
    page.evaluate("UI.page='wish'; render({keepScroll:false});")
    page.wait_for_timeout(500)
    ws = page.evaluate("""() => { const gs = [...document.querySelectorAll('.wish-group')]; const cs = e => getComputedStyle(e);
        const r = gs.map(g => g.getBoundingClientRect());
        return { groups: gs.length, sideBySide: gs.length == 2 && Math.abs(r[0].top - r[1].top) < 4 && r[1].left > r[0].right - 2,
            bgs: gs.map(g => cs(g).backgroundColor), h: gs.map(g => (g.querySelector('h2') || {}).innerText || ''),
            tiles: document.querySelectorAll('.wish-tile').length,
            illus: [...document.querySelectorAll('.wish-group-art img, .wish-tile img')].map(i => i.getAttribute('data-illus')),
            text: document.getElementById('main').innerText }; }""")
    ok("소원함: '나를 위한 행복'·'이웃을 위한 행복' 2열 카드", ws["groups"] == 2 and ws["sideBySide"] and ws["h"] == ["나를 위한 행복", "이웃을 위한 행복"], (ws["groups"], ws["sideBySide"], ws["h"]))
    ok("소원함: 두 카드의 색감이 뚜렷이 다름(노랑 계열/초록 계열)", len(set(ws["bgs"])) == 2, ws["bgs"])
    ok("소원함: 큰 손그림 일러스트(rew-wishbox·rew-gift·rew-star / share-hands·share-donate·share-heart)", all(x in ws["illus"] for x in ["rew-wishbox", "rew-gift", "rew-star", "share-hands", "share-donate", "share-heart"]), ws["illus"])
    ok("소원함: 장황한 준비 안내 제거·한 줄 안내", "곧 열려요" not in ws["text"] and "3~4단계" not in ws["text"] and "3단계" not in ws["text"] and "이웃을 위한 나눔은 다음 단계에서 열려요." in ws["text"])
    shot("deploy-stage3-wish-iphone")
    ov["wish"] = overflow()

    # ---------- 7) 모든 탭 그림 점검 + 아이폰 넘침 ----------
    broken = {}
    for label, code in (("parent", "UI.page=''; UI.tab=0; render({keepScroll:false})"),
                        ("journey", "UI.tab=1; render({keepScroll:false})"),
                        ("detail", "ACTIONS.projectOpen('%s')" % mid),
                        ("books", "UI.page='books'; render({keepScroll:false})"),
                        ("wish", "UI.page='wish'; render({keepScroll:false})"),
                        ("growth", "UI.page=''; UI.tab=3; render({keepScroll:false})"),
                        ("kid", "UI.page=''; UI.tab=0; UI.role='student'; UI.device='child'; UI.studentId='k1'; render({keepScroll:false})")):
        page.evaluate(code)
        page.wait_for_timeout(350)
        broken[label] = page.evaluate("""async () => { const imgs = [...document.querySelectorAll('img')]; await new Promise(r => setTimeout(r, 450));
            return imgs.filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src')); }""")
    ok("모든 탭에서 깨지거나 안 보이는 이미지 0", all(not v for v in broken.values()), broken)
    ok("아이폰 375 가로 넘침 0(오늘·여정·상세·책장·소원함·아이)", all(v == 0 for v in ov.values()), ov)

    # ---------- 8) 아이패드 768 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    page.evaluate("UI.page=''; UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(500)
    ip = {"today": overflow()}
    shot("deploy-stage3-today-parent-ipad")
    page.evaluate("ACTIONS.projectOpen('%s')" % mid)
    page.wait_for_timeout(500)
    ip["detail"] = overflow()
    page.evaluate("window.scrollTo(0, 480)"); page.wait_for_timeout(300)
    shot("deploy-stage3-journey-map-ipad")
    page.evaluate("window.scrollTo(0, 0)")
    page.evaluate("UI.page='books'; render({keepScroll:false});")
    page.wait_for_timeout(450)
    ip["books"] = overflow()
    shot("deploy-stage3-books-ipad")
    page.evaluate("UI.page='wish'; render({keepScroll:false});")
    page.wait_for_timeout(450)
    ip["wish"] = overflow()
    shot("deploy-stage3-wish-ipad")
    page.evaluate("UI.page=''; UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(450)
    ip["kid"] = overflow()
    shot("deploy-stage3-today-kid-ipad")
    ok("아이패드 768 가로 넘침 0(오늘·상세·책장·소원함·아이)", all(v == 0 for v in ip.values()), ip)
    ctx.close()
    br.close()

# 바깥(서버)으로 나간 요청이 없어야 한다 — 로컬 전용
ext = [u for u in res["requests"] if not (u.startswith(BASE) or u.startswith("data:") or u.startswith("blob:"))]
ok("배포본 점검 중 외부(서버) 요청 0 — 로컬 전용 모드", not ext, ext[:5])
res["console_errors"] = [c for c in res["console"] if c]
ok("배포본 콘솔·페이지 오류 0", not res["console_errors"] and not res["page_errors"], (res["console_errors"][:3], res["page_errors"][:3]))

fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
json.dump(res, open(os.path.join(HERE, "screenshots", "deploy-stage3-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
