"""3차 디자인 완성도 화면 갈무리 — iPhone 375 · iPad 768.
오늘(부모/아이) · 배움 여정 목록 · 굽이진 성장 길 · 자람책장 · 소원함.

사용: python3 tools/shots_stage3.py
결과: screenshots/stage3-*.png
"""
import os, json, threading, socketserver, http.server, functools, datetime as dt
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = dt.date.today().isoformat()
_H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=HERE)
_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _H)
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]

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
  const ts = S.tasks.filter(t => t.date === TODAY() && t.course);
  const byT = title => ts.find(t => { const c = courseOf(t.course); return c && c.title === title; });
  /* 수학 30% 진행, 한국사 77.5% 진행 */
  let cnt = 0;
  S.tasks.filter(t => { const c = courseOf(t.course); return c && c.title === '수학 5-1 개념'; }).slice(0, 6).forEach(t => { t.actual = t.qty; t.status = 'done'; t.finished = t.date; });
  cnt = 0;
  S.tasks.filter(t => { const c = courseOf(t.course); return c && c.title === '용선생 한국사 1회독'; }).forEach(t => { if (cnt < 31) { t.actual = t.qty; t.status = 'done'; t.finished = t.date; cnt++; } });
  const u = byT('수학 5-1 개념'); if (u && u.status !== 'done') { u.status = 'done'; u.actual = u.qty; u.gradeStatus = 'requested'; u.totalQ = 10; }
  const p = S.courses.find(c => c.title === '수학 5-1 개념');
  p.reward = { text: '가족 영화관 나들이', icon: 'rew-trophy' };
  p.milestones = [
    { id: 'm1', at: 10, name: '1단원 끝내기', memo: '단원평가 전에 한 번 더' },
    { id: 'm2', at: 20, name: '2단원 절반', memo: '' },
    { id: 'm3', at: 30, name: '3단원까지', memo: '틀린 문제 다시 풀기' },
    { id: 'm4', at: 40, name: '끝까지 완주', memo: '' }
  ];
  /* 자람책장 — 표지 포함 책 4권 */
  const mkBook = (title, author, status, pages, progress, child, color, cover) => S.books.push({ id:'b' + S.books.length, u: Date.now(), title, author, publisher:'', category:'문학', pages, status, child, memo:'', color, cover: cover || '', totalPages: pages, lastPage: progress, bookId:'', courseId:'' });
  const cv = window.__CV || {};
  Object.keys(cv).forEach(k => PHOTO_MEM.set(k, cv[k]));
  S.books.push({ id:'b1', u:Date.now()+1, title:'몽실 언니', author:'권정생', publisher:'창비', category:'문학', pages:300, status:'읽는 중', child:'k1', memo:'', cover: 'p:cv1', lastPage:128, plan:{mode:'pages', perDay:10} });
  S.books.push({ id:'b2', u:Date.now()+2, title:'정글북', author:'러디어드 키플링', publisher:'민음사', category:'문학', pages:280, status:'읽는 중', child:'k2', memo:'', cover: 'p:cv2', lastPage:60, plan:{mode:'pages', perDay:10} });
  S.books.push({ id:'b3', u:Date.now()+3, title:'어린 왕자', author:'생텍쥐페리', publisher:'열린책들', category:'문학', pages:160, status:'읽을 예정', child:'', memo:'', cover: 'p:cv3', lastPage:0 });
  S.books.push({ id:'b4', u:Date.now()+4, title:'용선생 한국사 1', author:'사회평론', publisher:'사회평론', category:'역사', pages:240, status:'완독', child:'k2', memo:'', cover: 'p:cv4', lastPage:240, finished: addD(TODAY(), -3) });
  save({ keepScroll: true });
}"""

def make_covers():
    import base64, io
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

with sync_playwright() as p:
    br = p.chromium.launch()
    for tag, vp in (("iphone", {"width": 375, "height": 812}), ("ipad", {"width": 768, "height": 1024})):
        ctx = br.new_context(viewport=vp, device_scale_factor=2, is_mobile=tag == "iphone", has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(300)
        page.evaluate(SEED)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(600)
        page.evaluate("(cv) => { window.__CV = cv; }", COVERS)
        page.evaluate(ADD)
        page.wait_for_timeout(500)

        def shot(name, scroll=0):
            page.evaluate("window.scrollTo(0, %d)" % scroll)
            page.wait_for_timeout(300)
            path = os.path.join(HERE, "screenshots", "stage3-%s-%s.png" % (name, tag))
            page.screenshot(path=path)
            return path

        # 오늘 (부모)
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(500)
        shot("today-parent")
        shot("today-parent-2", 520)

        # 오늘 (아이)
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(500)
        shot("today-kid")
        # 완료 표시 카드가 보이는 두 번째 카드까지
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k2'; UI.tab=0; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(500)
        shot("today-kid-2")

        # 배움 여정 목록
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=1; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(500)
        shot("journey-list")

        # 굽이진 성장 길 (한국사 77.5%)
        hid = page.evaluate("(S.courses.find(c => c.title === '용선생 한국사 1회독') || {}).id")
        page.evaluate("ACTIONS.projectOpen('%s')" % hid)
        page.wait_for_timeout(500)
        shot("journey-path")
        shot("journey-path-2", 560)
        # 수학 30% (새싹 활성)
        mid = page.evaluate("(S.courses.find(c => c.title === '수학 5-1 개념') || {}).id")
        page.evaluate("ACTIONS.projectOpen('%s')" % mid)
        page.wait_for_timeout(500)
        shot("journey-path-2stage")
        shot("journey-map-2stage", 480)

        # 자람책장
        page.evaluate("UI.page='books'; render({keepScroll:false});")
        page.wait_for_timeout(500)
        shot("books")
        shot("books-2", 520)

        # 소원함
        page.evaluate("UI.page='wish'; render({keepScroll:false});")
        page.wait_for_timeout(500)
        shot("wish")
        shot("wish-2", 520)

        # 아이 오늘 맨 위(헤더·히어로 확인)
        page.evaluate("UI.page=''; UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; render({keepScroll:false});")
        page.wait_for_timeout(400)
        shot("today-kid-top")

        print(tag, "errors:", errs[:3])
        ctx.close()
    br.close()
