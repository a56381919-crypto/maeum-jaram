"""배포본 점검 — 4차 디자인·가독성 다듬기.

- 배포 URL 에서 그대로 내려받은 파일이 저장소와 같은지(SHA-256) 확인(deploy_copy.py)
- '이 기기에만 쓰기'(로컬 전용)로만 진행 — Supabase(mj_families)에 아무것도 쓰지 않음
- 넓은 색면이 아이보리·흰색으로 줄었는지, 오늘 카드 큰 글씨가 실제 페이지 범위/강의 번호인지,
  성장 지도의 도달/미도달 구분·큰 단계 그림·장식, 소원함 별 진행률·긍정 안내·두 영역 균형,
  자람책장 빈 화면, 아이폰 375·아이패드 768 넘침 0·깨진 그림 0·오류 0

사용: python3 tools/qa_deploy_stage4.py (배포가 끝난 뒤)
결과: screenshots/deploy-stage4-report.json, screenshots/deploy-stage4-*.png
"""
import os, json, base64, io, hashlib, threading, socketserver, http.server, functools, datetime as dt, subprocess
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(HERE, ".tmp", "deploy")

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
  mk('k1', '과학', '과학 실험 노트', '프로젝트형', 12, 1);
  S.tasks.filter(t => { const c = courseOf(t.course); return c && c.title === '수학 5-1 개념'; }).slice(0, 6).forEach(t => { t.actual = t.qty; t.status = 'done'; t.finished = t.date; });
  const p = S.courses.find(c => c.title === '수학 5-1 개념');
  p.reward = { text: '가족 영화관 나들이', icon: 'rew-trophy' };
  const cv = window.__CV || {};
  Object.keys(cv).forEach(k => PHOTO_MEM.set(k, cv[k]));
  S.books.push({ id:'b1', u:Date.now()+1, title:'몽실 언니', author:'권정생', pages:300, status:'읽는 중', child:'k1', memo:'', cover:'p:cv1', lastPage:128, plan:{mode:'pages', perDay:10} });
  S.books.push({ id:'b2', u:Date.now()+2, title:'정글북', author:'러디어드 키플링', pages:280, status:'읽는 중', child:'k2', memo:'', cover:'p:cv2', lastPage:60, plan:{mode:'pages', perDay:10} });
  save({ keepScroll: true });
}"""

EMPTY_BOOKS = """() => { S.books = []; save({ keepScroll: true }); }"""

# ---------- 1) 해시 일치 ----------
sha = COPY.get("sha256", {})
ok("배포본 app.js 가 저장소와 같음(SHA-256)", COPY.get("local_app_matches_deploy") is True, COPY.get("base"))
ok("배포본 코드·일러스트 파일 모두 저장소와 같음", COPY.get("mismatched") == [], COPY.get("mismatched"))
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
    ok("배포본이 4차 다듬기 코드를 불러옴",
       page.evaluate("typeof taskRange === 'function' && typeof wishArtOf === 'function' && typeof projectPage === 'function'"))

    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(600)
    ok("'이 기기에만 쓰기'(로컬 전용)으로 시작 — 가족 코드 없음", page.evaluate("UI.localOnly === true && UI.code === ''"))

    page.evaluate("(cv) => { window.__CV = cv; }", COVERS)
    page.evaluate(SEED)
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(500)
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

    ov = {}

    # ---------- 2) 넓은 색면 줄이기 ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false});")
    page.wait_for_timeout(500)
    look = page.evaluate("""() => { const cs = e => getComputedStyle(e);
        const gap = sel => { const e = document.querySelector(sel); return e ? cs(e).backgroundColor : ''; };
        const bright = c => { const m = (c.match(/[0-9]+/g) || []).slice(0, 3).map(Number); return m.length === 3 ? Math.max(...m) - Math.min(...m) : 99; };
        const pick = ['.hero', '.today-top', '.shelf-home'];
        const bgs = pick.map(gap);
        const rows = [...document.querySelectorAll('.today-row')].map(r => cs(r).backgroundColor);
        return { bgs, pick, wide: bgs.map(c => ({ c, diff: bright(c) })),
          rowBgs: [...new Set(rows)], body: cs(document.body).backgroundColor }; }""")
    ok("배포본 부모: 넓은 영역(인사·오늘 학습·자람책장)이 아이보리·흰색 계열",
       all(c in ("rgb(255, 253, 248)", "rgb(255, 254, 251)") or b["diff"] <= 5 for c, b in zip(look["bgs"], look["wide"])), look["bgs"])
    ok("배포본: 개별 학습 카드는 과목색 유지(3가지 이상)", len(look["rowBgs"]) >= 3, look["rowBgs"])
    ov["parent"] = overflow()
    shot("deploy-stage4-today-parent-iphone")

    # ---------- 3) 실제 페이지 범위를 가장 크게 ----------
    cards = page.evaluate("""() => { const cs = e => getComputedStyle(e);
        return [...document.querySelectorAll('.today-row')].map(r => {
          const b = r.querySelector('.task-amt b'), sub = r.querySelector('.task-sub');
          return { big: b ? b.innerText.trim() : '', size: b ? parseFloat(cs(b).fontSize) : 0,
                   title: parseFloat(cs(r.querySelector('h3')).fontSize), sub: sub ? sub.innerText.replace(/\\s+/g, ' ').trim() : '' };
        }); }""")
    maths = [c for c in cards if "~" in c["big"]]
    ok("배포본 부모 카드: 실제 범위(1~2쪽)를 가장 큰 글씨로", bool(maths) and all(c["size"] >= 20 and c["size"] > c["title"] for c in maths), maths)
    ok("배포본 부모 카드: 보조 줄에 분량·별 포인트", any("분량" in c["sub"] and "별" in c["sub"] for c in cards), [c["sub"] for c in cards])

    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false});")
    page.wait_for_timeout(450)
    kd = page.evaluate("""() => { const cs = e => getComputedStyle(e); const rows = [...document.querySelectorAll('.study-row')];
        const r = rows.find(x => x.innerText.includes('수학 5-1 개념')) || rows[0];
        const b = r.querySelector('.study-amount b');
        return { big: b.innerText.trim(), size: parseFloat(cs(b).fontSize), title: parseFloat(cs(r.querySelector('.study-title')).fontSize),
          sub: (r.querySelector('.study-sub') || {}).innerText || '' }; }""")
    ok("배포본 아이 카드: 범위 큰 글씨(20px 이상)·교재명보다 큼", ("~" in kd["big"]) and kd["size"] >= 20 and kd["size"] > kd["title"], kd)
    band = page.evaluate("() => { const e = document.querySelector('.star-band'); return e ? getComputedStyle(e).backgroundColor : ''; }")
    ok("배포본 아이: 별 포인트 띠도 아이보리·흰색 바탕", band in ("rgb(255, 253, 248)", "rgb(255, 254, 251)"), band)
    ov["kid"] = overflow()
    shot("deploy-stage4-today-kid-iphone")

    # ---------- 4) 성장 지도 ----------
    pid = page.evaluate("(S.courses.find(c => c.title === '수학 5-1 개념') || {}).id")
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; ACTIONS.projectOpen('%s')" % pid)
    page.wait_for_timeout(600)
    mp = page.evaluate("""() => { const cs = e => getComputedStyle(e);
        const nodes = [...document.querySelectorAll('.pj-stop .pj-node')];
        const stop = s => document.querySelector('.pj-stop.' + s);
        const notYet = stop('finish');
        return { nodes: nodes.map(n => Math.round(n.getBoundingClientRect().width)),
          dashed: notYet ? cs(notYet.querySelector('.pj-node')).borderTopStyle : '',
          deco: document.querySelectorAll('.pj-deco').length,
          petal: notYet ? getComputedStyle(notYet.querySelector('.pj-node'), '::after').content : '',
          fill: cs(document.querySelector('.pj-map-fill')).stroke,
          base: cs(document.querySelector('.pj-map-base')).stroke,
          next: (document.querySelector('.pj-finish-box') || {}).innerText.replace(/\\n/g, ' ') || '',
          finishIcon: (document.querySelector('.pj-stop.finish .pj-node img') || {}).getAttribute ? document.querySelector('.pj-stop.finish .pj-node img').getAttribute('data-illus') : '' }; }""")
    ok("배포본: 단계 그림 확대(노드 70px 이상)", all(w >= 70 for w in mp["nodes"]) and len(mp["nodes"]) == 5, mp["nodes"])
    ok("배포본: 도달 초록 길 / 미도달 연한 길 구분", mp["fill"] == "rgb(93, 178, 113)" and mp["base"] == "rgb(239, 232, 218)", (mp["fill"], mp["base"]))
    ok("배포본: 미도달 지점은 점선 노드·완주 지점은 열매와 꽃잎", mp["dashed"] == "dashed" and mp["finishIcon"] == "grow-fruit" and mp["petal"] not in ("none", "normal"), (mp["dashed"], mp["finishIcon"], mp["petal"]))
    ok("배포본: 길 주변 꽃·잎 장식 6개", mp["deco"] == 6, mp["deco"])
    ok("배포본: 완주까지 남은 양 + 다음 목표 안내", "완주까지 28쪽 남았어요!" in mp["next"] and "다음 목표까지" in mp["next"], mp["next"])
    shot("deploy-stage4-journey-part-iphone")
    page.evaluate("window.scrollTo(0, 700)")
    page.wait_for_timeout(300)
    shot("deploy-stage4-journey-map-iphone")
    page.evaluate("window.scrollTo(0, 0)")
    ov["journey"] = overflow()

    # ---------- 5) 소원함 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.page='wish'; render({keepScroll:false});")
    page.wait_for_timeout(500)
    ws = page.evaluate("""() => { const gs = [...document.querySelectorAll('.wish-group')];
        const it = [...document.querySelectorAll('.wish-item')];
        return { items: it.length, groups: gs.length,
          rects: gs.map(g => { const r = g.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.height)] }),
          cost: it.map(x => (x.querySelector('.wish-item-cost') || {}).innerText.replace(/\\s+/g, ' ').trim()),
          bar: document.querySelectorAll('.wish-bar').length,
          goal: [...document.querySelectorAll('.wish-need')].map(e => e.innerText.trim()),
          art: it.map(x => (x.querySelector('.wish-item-art img') || {}).getAttribute ? x.querySelector('.wish-item-art img').getAttribute('data-illus') : ''),
          text: document.getElementById('main').innerText }; }""")
    ok("배포본 소원함: 두 영역 높이 균형(차 4px 이내)", ws["groups"] == 2 and abs(ws["rects"][0][1] - ws["rects"][1][1]) <= 4, ws["rects"])
    ok("배포본 소원함: 보상마다 '0 / 10개' 진행률·막대", all("/" in c for c in ws["cost"]) and ws["bar"] == ws["items"], (ws["cost"][:3], ws["bar"], ws["items"]))
    ok("배포본 소원함: 별이 모자라면 '더 모으면 돼요!' 안내", ws["goal"] and all("더 모으면" in g for g in ws["goal"]), ws["goal"][:2])
    ok("배포본 소원함: 보상마다 어울리는 손그림", all(a and a != "default" for a in ws["art"]) and len(set(ws["art"])) >= 4, ws["art"])
    shot("deploy-stage4-wish-kid-iphone")
    page.evaluate("window.scrollTo(0, 600)"); page.wait_for_timeout(300)
    shot("deploy-stage4-wish-kid-2-iphone")
    page.evaluate("window.scrollTo(0, 0)")
    ov["wish"] = overflow()

    # ---------- 6) 자람책장 (책 있음 / 빈 화면) ----------
    page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='books'; render({keepScroll:false});")
    page.wait_for_timeout(450)
    bk = page.evaluate("""() => { const cards = [...document.querySelectorAll('.shelf-grid .bk')];
        const imgs = [...document.querySelectorAll('.bk-cover .bk-img')];
        return { cards: cards.length, coverW: cards[0] ? Math.round(cards[0].querySelector('.bk-cover').getBoundingClientRect().width) : 0,
          loaded: imgs.length > 0 && imgs.every(i => i.complete && i.naturalWidth > 0) }; }""")
    ok("배포본 자람책장: 표지 중심 카드 유지", bk["cards"] >= 2 and bk["coverW"] >= 95 and bk["loaded"], bk)
    shot("deploy-stage4-books-iphone")
    page.evaluate(EMPTY_BOOKS)
    page.wait_for_timeout(400)
    page.evaluate("UI.page='books'; render({keepScroll:false});")
    page.wait_for_timeout(400)
    be = page.evaluate("""() => { const c = document.querySelector('.shelf-empty'); return c ? { art: c.querySelectorAll('img[data-illus]').length,
        head: (c.querySelector('h3') || {}).innerText || '', btn: !!c.querySelector('[data-a=bookForm]'), text: c.innerText } : null; }""")
    ok("배포본 자람책장 빈 화면: 손그림·안내·등록 버튼", be and be["art"] >= 2 and "아직 책장이 비어 있어요" in be["head"] and be["btn"], be)
    shot("deploy-stage4-books-empty-iphone")

    # ---------- 7) 깨진 그림 0 ----------
    broken = {}
    for label, code in (("parent", "UI.page=''; UI.tab=0; render({keepScroll:false})"),
                        ("journey", "ACTIONS.projectOpen('%s')" % pid),
                        ("wish", "UI.page='wish'; render({keepScroll:false})"),
                        ("books", "UI.page='books'; render({keepScroll:false})"),
                        ("kid", "UI.page=''; UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; render({keepScroll:false})")):
        page.evaluate(code)
        page.wait_for_timeout(350)
        broken[label] = page.evaluate("""async () => { const imgs = [...document.querySelectorAll('img')]; await new Promise(r => setTimeout(r, 450));
            return imgs.filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src')); }""")
    ok("배포본 모든 화면에서 깨지거나 늦게 뜨는 그림 0", all(not v for v in broken.values()), broken)
    ok("배포본 아이폰 375 가로 넘침 0(오늘·여정·소원함·책장)", all(v == 0 for v in ov.values()), ov)

    # ---------- 8) 아이패드 768 ----------
    page.set_viewport_size({"width": 768, "height": 1024})
    ip = {}
    page.evaluate("UI.page=''; UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(450)
    ip["today"] = overflow()
    shot("deploy-stage4-today-parent-ipad")
    page.evaluate("ACTIONS.projectOpen('%s')" % pid)
    page.wait_for_timeout(500)
    ip["journey"] = overflow()
    page.evaluate("window.scrollTo(0, 620)"); page.wait_for_timeout(300)
    shot("deploy-stage4-journey-map-ipad")
    page.evaluate("window.scrollTo(0, 0)")
    page.evaluate("UI.page='wish'; render({keepScroll:false});")
    page.wait_for_timeout(450)
    ip["wish"] = overflow()
    ip["balance"] = page.evaluate("() => { const gs = [...document.querySelectorAll('.wish-group')]; return Math.abs(Math.round(gs[0].getBoundingClientRect().height) - Math.round(gs[1].getBoundingClientRect().height)); }")
    shot("deploy-stage4-wish-parent-ipad")
    page.evaluate("UI.page='books'; render({keepScroll:false});")
    page.wait_for_timeout(400)
    ip["books"] = overflow()
    page.evaluate("UI.page=''; UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; render({keepScroll:false});")
    page.wait_for_timeout(400)
    ip["kid"] = overflow()
    shot("deploy-stage4-today-kid-ipad")
    ok("배포본 아이패드 768 가로 넘침 0(오늘·여정·소원함·책장·아이)", all(v == 0 for v in ip.values() if isinstance(v, int)), ip)
    ok("배포본 아이패드 소원함 두 영역 높이 균형(4px 이내)", ip["balance"] <= 4, ip["balance"])
    ctx.close()
    br.close()

ext = [u for u in res["requests"] if not (u.startswith(BASE) or u.startswith("data:") or u.startswith("blob:"))]
ok("배포본 점검 중 외부(서버) 요청 0 — 로컬 전용 모드", not ext, ext[:5])
res["console_errors"] = [c for c in res["console"] if c]
ok("배포본 콘솔·페이지 오류 0", not res["console_errors"] and not res["page_errors"], (res["console_errors"][:3], res["page_errors"][:3]))

fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "fail": len(fails), "page_errors": res["page_errors"]}
json.dump(res, open(os.path.join(HERE, "screenshots", "deploy-stage4-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n== %d pass / %d fail ==" % (res["summary"]["pass"], res["summary"]["fail"]))
for s in fails:
    print("FAIL:", s["name"], "|", s["extra"])
print("console errors:", res["console_errors"][:5])
