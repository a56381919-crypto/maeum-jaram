"""배포본 점검 — 6순위 성장기록 및 마음 성장.

- 배포 URL(https://maeum-jaram.vercel.app)에서 그대로 내려받은 파일이 저장소와 같은지(SHA-256) 확인(deploy_copy.py)
- **반드시 '이 기기에만 쓰기'(로컬 전용)로만 진행 — Supabase(mj_families)에 아무것도 쓰지 않고 요청도 0건**
- 배포본에서 실제로: 오늘의 마음(1줄 배지·고르기·덮어쓰기) · 격려 메시지(부모만 쓰기/고치기/삭제, 아이는
  읽기·고마워요) · 주간/월간/학기/연간 리포트 요약 지표 · 독서·교재 통계 · 기간/종류/자녀 필터와 검색 ·
  사진 포트폴리오(크게 보기) · 인쇄 화면(기간·자녀·사진) · 아이 권한 가드 · 기존 화면 회귀
- 바깥(서버) 요청 0, 콘솔/페이지 오류 0, 깨진 이미지 0, 가로 넘침 0 (iPhone 375 · iPad 768)

사용: LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu python3 tools/qa_deploy_stage6.py (배포가 끝난 뒤)
결과: screenshots/deploy-stage6-report.json, screenshots/deploy-stage6-*.png
"""
import os, json, hashlib, io, base64, threading, socketserver, http.server, functools, datetime as dt, subprocess
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(HERE, ".tmp", "deploy")
TODAY = dt.date.today()
T = TODAY.isoformat()
MS = TODAY.replace(day=1)

r = subprocess.run(["python3", os.path.join(HERE, "tools", "deploy_copy.py")], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode != 0:
    print(r.stderr.strip()[:400])
COPY = json.load(open(os.path.join(ROOT, "manifest-copy.json"), encoding="utf-8"))

res = {"step": [], "console": [], "page_errors": [], "requests": [], "shots": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": str(extra)[:400]})
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  | " + str(extra)[:300]))


_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT))
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]


def snap(page, name):
    try:
        page.evaluate("document.getElementById('toast').hidden = true")
    except Exception:
        pass
    page.wait_for_timeout(130)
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


def overflow(page):
    return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")


def broken(page):
    page.wait_for_timeout(420)
    return page.evaluate("""() => [...document.querySelectorAll('img')].filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.getAttribute('src'))""")


def metrics(page):
    return page.evaluate("""() => { const o = {};
        document.querySelectorAll('.rp-metric').forEach(e => {
          const k = e.querySelector('small').textContent.trim();
          const b = e.querySelector('b').cloneNode(true);
          b.querySelectorAll('span,em').forEach(x => x.remove());
          o[k] = b.textContent.trim();
        }); return o; }""")


def photo(kind):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (240, 180), "#FFF6DC")
    dr = ImageDraw.Draw(img)
    if kind == 1:
        dr.ellipse((30, 40, 120, 130), fill="#F76D7C", outline="#303030", width=4)
        dr.rectangle((130, 60, 215, 145), fill="#69AFE0", outline="#303030", width=4)
    else:
        dr.polygon([(120, 30), (40, 150), (200, 150)], fill="#72BF80", outline="#303030", width=4)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=78)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


P1, P2 = photo(1), photo(2)


def add(n, base=None):
    return ((base or TODAY) + dt.timedelta(days=n)).isoformat()


# ---------- 1) 배포본 파일 = 저장소 ----------
sha = COPY.get("sha256", {})
ok("배포본 app.js 가 저장소와 같음(SHA-256)", COPY.get("local_app_matches_deploy") is True, COPY.get("base"))
ok("배포본 코드·일러스트 모두 저장소와 같음", COPY.get("mismatched") == [], COPY.get("mismatched"))
NEED = ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/styles.css", "index.html",
        "assets/illus/mood-proud.svg", "assets/illus/mood-joy.svg", "assets/illus/mood-calm.svg", "assets/illus/mood-tired.svg",
        "assets/illus/mood-curious.svg", "assets/illus/mood-thanks.svg", "assets/illus/cheer-note.svg"]
bad = []
for rel in NEED:
    loc = hashlib.sha256(open(os.path.join(HERE, rel), "rb").read()).hexdigest()
    if loc != sha.get(rel):
        bad.append(rel)
ok("직접 계산한 SHA-256 도 배포본과 일치(마음·격려 그림 포함)", not bad, bad)
res["sha256"] = {k: sha.get(k) for k in NEED}

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))
    page.on("request", lambda q: res["requests"].append(q.url))
    page.goto(BASE, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(600)
    ok("배포본이 6순위 코드를 불러옴",
       page.evaluate("typeof reportRange === 'function' && typeof setMood === 'function' && typeof saveCheer === 'function' && typeof moodLine === 'function' && typeof photoPortfolio === 'function' && typeof printSheet === 'function'"))

    # ---------- 2) '이 기기에만 쓰기'로만 진행 ----------
    page.click('[data-a="localOnly"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="localStart"] input[name=school]', "마음자람홈스쿨")
    page.fill('form[data-form="localStart"] input[name=name]', "하민")
    page.click('form[data-form="localStart"] [type=submit]')
    page.wait_for_timeout(700)
    ok("'이 기기에만 쓰기'(로컬 전용)으로 시작 — 가족 코드 없음", page.evaluate("UI.localOnly === true && UI.code === ''"))
    kid = js(page, "S.kids[0].id")
    page.evaluate("S.kids.push({ id:'k2', u:1, name:'지우', grade:'초4', photo:'' }); S.stamp = Date.now(); saveLocalOnly(); render({keepScroll:false});")
    page.wait_for_timeout(300)
    jiu = js(page, "S.kids[1].id")
    ok("배포본 기본값: 마음·격려 빈 목록·리포트 기본 월간",
       js(page, "({m: S.moods.length, c: S.cheers.length, rp: UI.rpKind})") == {"m": 0, "c": 0, "rp": "month"})

    # ---------- 3) 배포본에 점검 데이터(이 기기에만) ----------
    page.evaluate("""(p) => {
        const now = Date.now();
        const MS = TODAY().slice(0,7) + '-01';
        const dd = n => addD(MS, n);
        const c1 = { id:'c1', u:now, child:S.kids[0].id, subject:'수학', title:'수학 5-1 개념', type:'페이지형', total:8, status:'진행 중',
          start:dd(0), end:dd(20), days:[1,2,3,4,5], assign:'daily', daily:2, minutes:25, places:['가정'], finite:1, initial:0, weekly:0 };
        const c2 = { id:'c2', u:now, child:S.kids[1].id, subject:'영어', title:'매직트리 하우스 1권', type:'페이지형', total:70, status:'진행 중',
          start:dd(0), end:dd(20), days:[1,2,3,4,5], assign:'daily', daily:4, minutes:30, places:['가정'], finite:1, initial:0, weekly:0, bookId:'b1' };
        S.courses = [c1, c2].map(c => normalize({ ...S, courses:[c] }).courses[0]);
        S.tasks = [
          { id:'t1', u:now-1, course:'c1', child:S.kids[0].id, date:dd(1), qty:2, actual:2, status:'done', finished:dd(1), time:'', endTime:'', order:0, seq:null, minutes:20, personal:0, label:'', photo:'', started:0, gradeStatus:'done', correct:8, totalQ:10, wrongNums:'3', gradePhoto:p[1], feedback:'다시 풀어 보자', gradedAt:dd(1)+'T18:00:00', gradeReqAt:0, reviewOf:'', reviewDone:0 },
          { id:'t2', u:now-2, course:'c1', child:S.kids[0].id, date:dd(2), qty:2, actual:2, status:'done', finished:dd(2), time:'', endTime:'', order:0, seq:null, minutes:20, personal:0, label:'', photo:'', started:0, gradeStatus:'', correct:0, totalQ:0, wrongNums:'', gradePhoto:'', feedback:'', gradedAt:'', gradeReqAt:0, reviewOf:'', reviewDone:0 },
          { id:'t3', u:now-3, course:'c2', child:S.kids[1].id, date:dd(2), qty:4, actual:4, status:'done', finished:dd(2), time:'', endTime:'', order:0, seq:null, minutes:20, personal:0, label:'', photo:'', started:0, gradeStatus:'', correct:0, totalQ:0, wrongNums:'', gradePhoto:'', feedback:'', gradedAt:'', gradeReqAt:0, reviewOf:'', reviewDone:0 },
          { id:'t4', u:now-4, course:'', child:S.kids[1].id, date:TODAY(), qty:1, actual:0, status:'todo', time:'', endTime:'', order:0, seq:null, minutes:10, personal:1, label:'구구단 연습', subject:'수학', unit:'회', photo:'', started:0 }
        ];
        S.books = [{ id:'b1', u:now, child:S.kids[1].id, title:'Magic Tree House #1', author:'M. P. Osborne', publisher:'', isbn:'', pages:70, chapters:10, category:'외국어',
          cover:'', memo:'', status:'읽는 중', lastPage:42, lastChapter:0, started:dd(1), finished:'', courseId:'c2', finishNote:'', reviewNote:'', plan:null }];
        S.notes = [{ id:'n1', u:now, child:S.kids[0].id, kind:'독서', title:'『몽실 언니』 독후활동', text:'몽실이가 참 씩씩했어요.', date:dd(2), photo:p[0], author:'parent', bookId:'' }];
        S.moods = [{ id:'m1', u:now, child:S.kids[0].id, date:TODAY(), mood:'proud', note:'수학 문제를 끝까지 풀었어요', by:'student' }];
        S.cheers = [{ id:'ch1', u:now, child:S.kids[0].id, date:TODAY(), text:'오늘도 묵묵히 해낸 하민이, 엄마가 다 보고 있어.', author:'parent', readAt:0, thanksAt:0 }];
        S.shareReqs = [{ id:'sr1', u:now, child:S.kids[0].id, itemId:'share-default-1', itemTitle:'어려운 이웃 돕기', icon:'share-donate', stars:40, estWon:200,
          actualWon:200, status:'done', charged:1, realDate:dd(1), org:'나주시 자원봉사센터', purpose:'겨울 나눔', memo:'', childNote:'', requestedAt:now-9, decidedAt:now-8, doneAt:now-7 }];
        S.exams = [{ id:'x1', u:now, child:S.kids[0].id, title:'수학 1단원 평가', kind:'단원평가', date:dd(3), subject:'수학', goalId:'', mode:'count', score:0, scoreMax:100, correct:9, totalQ:10, wrongNums:'6', photo:p[1], feedback:'6번만 다시', memo:'', reviewPlan:null }];
        S.pointAwards = [{ id:'a1', key:'task:t1', child:S.kids[0].id, kind:'task', band:0, amount:5, title:'학습 완료', date:dd(1), refId:'t1', active:1, u:now },
          { id:'a2', key:'task:t2', child:S.kids[0].id, kind:'task', band:0, amount:5, title:'학습 완료', date:dd(2), refId:'t2', active:1, u:now },
          { id:'a3', key:'task:t3', child:S.kids[1].id, kind:'task', band:0, amount:5, title:'학습 완료', date:dd(2), refId:'t3', active:1, u:now }];
        save({ keepScroll: false });
      }""", [P1, P2])
    page.wait_for_timeout(500)
    ok("배포본 점검 데이터 반영(교재 2·학습 4·책 1·마음 1·격려 1·기록 1·나눔 1)",
       js(page, "({c:S.courses.length,t:S.tasks.length,b:S.books.length,m:S.moods.length,ch:S.cheers.length,n:S.notes.length,s:S.shareReqs.length})") ==
       {"c": 2, "t": 4, "b": 1, "m": 1, "ch": 1, "n": 1, "s": 1},
       js(page, "({c:S.courses.length,t:S.tasks.length,b:S.books.length,m:S.moods.length,ch:S.cheers.length,n:S.notes.length,s:S.shareReqs.length})"))

    # ---------- 4) 오늘: 마음 1줄·격려 카드 ----------
    page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; UI.page=''; render({keepScroll:false})" % kid)
    page.wait_for_timeout(450)
    ok("배포본 아이 오늘: 오늘 마음 1줄·격려 카드·고마워요", js(page, "!!document.querySelector('.mood-line') && !!document.querySelector('.cheer-card') && !!document.querySelector('[data-a=cheerThanks]')"))
    ok("배포본 아이 오늘: 마음·격려 문구 표시", "차분해요" in txt(page) or "뿌듯해요" in txt(page), txt(page)[:120])
    snap(page, "deploy-stage6-today-kid-iphone")
    page.click('[data-a="cheerThanks"]')
    page.wait_for_timeout(400)
    ok("배포본 아이: 고마워요 반응 저장", bool(js(page, "cheerList()[0].thanksAt")))
    page.evaluate("ACTIONS.moodForm('%s')" % kid)
    page.wait_for_timeout(350)
    ok("배포본 마음 고르기: 6가지 + 메모", js(page, "document.querySelectorAll('form[data-form=mood] .mood-opt').length") == 6)
    page.click('form[data-form=mood] input[name=mood][value=tired]')
    page.click('form[data-form=mood] [type=submit]')
    page.wait_for_timeout(450)
    ok("배포본 아이: 오늘 마음 바꾸기(덮어쓰기)", js(page, "moodOf('%s').mood" % kid) == "tired" and js(page, "S.moods.length") == 1,
       js(page, "moodOf('%s')" % kid))
    ok("배포본 아이: 격려 작성 버튼 없음", js(page, "!document.querySelector('[data-a=cheerForm]') && !document.querySelector('[data-a=cheerDelete]')"))
    guard = js(page, """() => { try { saveCheer({ child: '%s', text: '아이' }); return 'ok'; } catch (e) { return e.message; } }""" % kid)
    ok("배포본 아이: 격려 작성 호출 가드", guard != "ok" and "부모님" in guard, guard)
    page.evaluate("UI.role='parent'; UI.device='parent'; render({keepScroll:false})")
    page.wait_for_timeout(350)
    ok("배포본 부모 오늘: 아이들 마음 배지 2개", js(page, "document.querySelectorAll('.mood-strip .mood-chip').length") == 2)
    snap(page, "deploy-stage6-today-parent-iphone")

    # ---------- 5) 성장기록 리포트·통계·필터·포트폴리오 ----------
    page.evaluate("UI.tab=3; UI.gView='list'; UI.gPeriod='month'; render({keepScroll:false})")
    page.wait_for_timeout(500)
    mm = metrics(page)
    ok("배포본 월간 지표(완료 3·마음 1·나눔 1·완독 0)",
       mm["완료 학습"] == "3" and mm["마음 기록"] == "1" and mm["나눔"] == "1", mm)
    page.evaluate("document.querySelector('.rp-tabs button[data-id=term]').click()")
    page.wait_for_timeout(400)
    ok("배포본 학기 리포트(3~8월/9~2월)", "학기" in js(page, "reportRange('term', UI.rpAnchor).label"), js(page, "reportRange('term', UI.rpAnchor)"))
    page.evaluate("document.querySelector('.rp-tabs button[data-id=year]').click()")
    page.wait_for_timeout(400)
    ok("배포본 연간 리포트", js(page, "reportRange('year', UI.rpAnchor).label") == "%d년" % TODAY.year)
    page.evaluate("document.querySelector('.rp-tabs button[data-id=month]').click()")
    page.wait_for_timeout(400)
    page.select_option('[data-u="rpChild"]', jiu)
    page.wait_for_timeout(400)
    ok("배포본 자녀 필터: 그 아이 기록만", js(page, "growthEntries(reportRange('month', UI.rpAnchor), '%s').every(x => !x.child || x.child === '%s')" % (jiu, jiu)))
    page.select_option('[data-u="rpChild"]', "")
    page.wait_for_timeout(300)
    ok("배포본 독서·교재 통계(읽은 쪽수·분야·과목)", "독서" in txt(page) and "교재 · 과목" in txt(page) and "쪽 읽음" in txt(page))
    snap(page, "deploy-stage6-growth-month-iphone")
    page.click('[data-a="gKind"][data-id="mood"]')
    page.wait_for_timeout(350)
    ok("배포본 종류 필터(마음)", js(page, "document.querySelectorAll('.tl-item.mood').length") == 1)
    page.click('[data-a="gKind"][data-id="cheer"]')
    page.wait_for_timeout(320)
    ok("배포본 종류 필터(격려)", js(page, "document.querySelectorAll('.tl-item.cheer').length") == 1)
    page.click('[data-a="gKind"][data-id="all"]')
    page.wait_for_timeout(300)
    page.fill('[data-u="growQuery"]', "몽실")
    page.wait_for_timeout(500)
    ok("배포본 검색(몽실)", js(page, "document.querySelectorAll('.tl-item').length") >= 1 and "몽실" in txt(page))
    page.fill('[data-u="growQuery"]', "")
    page.wait_for_timeout(450)
    page.click('[data-a="gView"][data-id="photos"]')
    page.wait_for_timeout(450)
    ok("배포본 사진 포트폴리오(사진 3장)", js(page, "document.querySelectorAll('.pf-card').length") == 3,
       js(page, "document.querySelectorAll('.pf-card').length"))
    page.click('[data-a="photoOpen"][data-id="note:n1"]')
    page.wait_for_timeout(400)
    ok("배포본 사진 크게 보기", js(page, "!!document.querySelector('.pf-big-shot')") and "몽실" in sheet(page))
    snap(page, "deploy-stage6-photo-big-iphone")
    page.evaluate("ACTIONS.close(); ACTIONS.gView('list')")
    page.wait_for_timeout(300)

    # ---------- 6) 격려 쓰기·고치기·지우기 (부모) ----------
    page.evaluate("ACTIONS.cheerForm('')")
    page.wait_for_timeout(350)
    page.select_option('form[data-form=cheer] select[name=child]', jiu)
    page.fill('form[data-form=cheer] textarea[name=text]', "지우야, 영어 낭독 멋졌어!")
    page.click('form[data-form=cheer] [type=submit]')
    page.wait_for_timeout(450)
    cid = js(page, "S.cheers.find(c => c.child === '%s').id" % jiu)
    ok("배포본 부모: 격려 보내기", bool(cid) and js(page, "S.cheers.length") == 2)
    page.evaluate("ACTIONS.cheerForm('%s')" % cid)
    page.wait_for_timeout(300)
    page.fill('form[data-form=cheer] textarea[name=text]', "지우야, 오늘 낭독이 정말 좋았어!")
    page.click('form[data-form=cheer] [type=submit]')
    page.wait_for_timeout(400)
    ok("배포본 부모: 격려 고치기", "정말 좋았어" in js(page, "cheerList().find(c => c.id === '%s').text" % cid))
    page.evaluate("ACTIONS.cheerDelete('%s')" % cid)
    page.wait_for_timeout(300)
    page.click('[data-a="confirmOk"]')
    page.wait_for_timeout(400)
    ok("배포본 부모: 격려 지우기", js(page, "S.cheers.length") == 1)

    # ---------- 7) 인쇄 ----------
    page.evaluate("ACTIONS.print()")
    page.wait_for_timeout(350)
    ok("배포본 인쇄 설정 시트(기간·자녀·사진)", js(page, "!!document.querySelector('form[data-form=print] select[name=kind]') && !!document.querySelector('form[data-form=print] input[name=photos]')"))
    page.evaluate("window.print = () => { window.__printed = true; }")
    page.click('form[data-form=print] [type=submit]')
    page.wait_for_timeout(900)
    pv = page.evaluate("document.getElementById('printView').innerText")
    ok("배포본 인쇄물: 요약 지표·독서 통계·마음·격려·성장기록·사진",
       all(x in pv for x in ["완료 학습", "독서 · 교재 통계", "마음 기록", "격려 메시지", "성장기록", "사진 포트폴리오"]) and js(page, "!!window.__printed"), pv[:200])
    page.emulate_media(media="print")
    page.wait_for_timeout(300)
    hid = js(page, """() => ({ header: getComputedStyle(document.querySelector('header.app')).display,
        nav: getComputedStyle(document.querySelector('nav.tabbar')).display,
        main: getComputedStyle(document.getElementById('main')).display,
        pv: getComputedStyle(document.getElementById('printView')).display })""")
    ok("배포본 인쇄 화면: 내비·본문 숨김, 인쇄물만", hid == {"header": "none", "nav": "none", "main": "none", "pv": "block"}, hid)
    page.screenshot(path=os.path.join(HERE, "screenshots", "deploy-stage6-print-iphone.png"))
    res["shots"].append("screenshots/deploy-stage6-print-iphone.png")
    try:
        page.pdf(path=os.path.join(HERE, "screenshots", "deploy-stage6-print.pdf"), format="A4", print_background=True)
        pdf_ok = os.path.getsize(os.path.join(HERE, "screenshots", "deploy-stage6-print.pdf")) > 8000
    except Exception:
        pdf_ok = False
    ok("배포본 인쇄 PDF(A4)", pdf_ok)
    page.emulate_media(media="screen")
    page.wait_for_timeout(250)

    # ---------- 8) 회귀 ----------
    page.evaluate("UI.tab=0; UI.page=''; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("배포본 회귀: 하단 메뉴 4개·오늘 학습 카드", js(page, "document.querySelectorAll('#nav button').length") == 4 and
       js(page, "document.querySelectorAll('.today-row').length") > 0)
    page.evaluate("UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("배포본 회귀: 배움 여정 탭 3개·교재 카드", js(page, "document.querySelectorAll('.journey-tabs button').length") == 3 and
       js(page, "document.querySelectorAll('.course-row').length") >= 1)
    page.evaluate("UI.page='books'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("배포본 회귀: 자람책장(읽는 중 1권)", js(page, "document.querySelectorAll('.bk').length") == 1)
    page.evaluate("UI.page='wish'; render({keepScroll:false})")
    page.wait_for_timeout(400)
    ok("배포본 회귀: 소원함(나눔 항목 5종·정원)", js(page, "document.querySelectorAll('.share-item').length") == 5 and
       js(page, "!!document.querySelector('[data-a=gardenOpen]')"))
    page.evaluate("UI.page=''; UI.tab=0; render({keepScroll:false})")
    page.wait_for_timeout(300)

    # ---------- 9) 화면 크기·오류·바깥 요청 ----------
    def screens(vp, tag):
        page.set_viewport_size(vp)
        page.wait_for_timeout(250)
        out = {}
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
        page.wait_for_timeout(400)
        out["today"] = overflow(page)
        out["today_broken"] = broken(page)
        snap(page, "deploy-stage6-today-%s" % tag)
        page.evaluate("UI.tab=3; UI.gView='list'; render({keepScroll:false})")
        page.wait_for_timeout(450)
        out["growth"] = overflow(page)
        out["growth_broken"] = broken(page)
        page.evaluate("window.scrollTo(0,0)")
        page.wait_for_timeout(200)
        snap(page, "deploy-stage6-growth-%s" % tag)
        page.evaluate("ACTIONS.gView('photos')")
        page.wait_for_timeout(450)
        out["photos"] = overflow(page)
        out["photos_broken"] = broken(page)
        page.evaluate("window.scrollTo(0, 1200)")
        page.wait_for_timeout(250)
        snap(page, "deploy-stage6-portfolio-%s" % tag)
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='%s'; UI.tab=0; render({keepScroll:false})" % kid)
        page.wait_for_timeout(400)
        out["kid"] = overflow(page)
        out["kid_broken"] = broken(page)
        snap(page, "deploy-stage6-today-kid-%s" % tag)
        page.evaluate("UI.role='parent'; UI.device='parent'; render({keepScroll:false})")
        page.wait_for_timeout(250)
        return out

    r1 = screens({"width": 375, "height": 812}, "iphone")
    r2 = screens({"width": 768, "height": 1024}, "ipad")
    for tag, rr in (("아이폰 375", r1), ("아이패드 768", r2)):
        ok("%s: 가로 넘침 0" % tag, all(v == 0 for k, v in rr.items() if k in ("today", "growth", "photos", "kid")), rr)
        ok("%s: 깨진 그림 0" % tag, all(len(v) == 0 for k, v in rr.items() if "broken" in k), rr)

    errs = res["page_errors"]
    cons = [c for c in res["console"] if "favicon" not in c]
    ok("콘솔 오류 0 · 페이지 오류 0", not errs and not cons, (errs[:3], cons[:3]))
    outside = [q for q in res["requests"] if not q.startswith(BASE)]
    ok("바깥 요청 0건(Supabase 쓰기·조회 없음)", outside == [], outside[:5])
    ok("저장된 가족 코드 없음(서버에 아무것도 만들지 않음)", js(page, "UI.code === '' && UI.rev === 0"))

    br.close()

passed = sum(1 for s in res["step"] if s["ok"])
total = len(res["step"])
res["summary"] = {"passed": passed, "total": total}
print("\n=== 배포본 점검 %d/%d ===" % (passed, total))
for s in res["step"]:
    if not s["ok"]:
        print("FAIL:", s["name"], "|", s["extra"])
with open(os.path.join(HERE, "screenshots", "deploy-stage6-report.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
