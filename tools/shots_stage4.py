"""4차 다듬기 화면 갈무리 — iPhone 375 · iPad 768.

오늘(아이/부모) · 배움 여정 지도 · 소원함(아이/부모) · 자람책장(책 있음/빈 화면).

사용: python3 tools/shots_stage4.py
결과: screenshots/stage4-*.png
"""
import os, threading, socketserver, http.server, functools
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
  S.tasks.filter(t => { const c = courseOf(t.course); return c && c.title === '수학 5-1 개념'; }).slice(0, 6).forEach(t => { t.actual = t.qty; t.status = 'done'; t.finished = t.date; });
  let cnt = 0;
  S.tasks.filter(t => { const c = courseOf(t.course); return c && c.title === '용선생 한국사 1회독'; }).forEach(t => { if (cnt < 13) { t.actual = t.qty; t.status = 'done'; t.finished = t.date; cnt++; } });
  const p = S.courses.find(c => c.title === '수학 5-1 개념');
  p.reward = { text: '가족 영화관 나들이', icon: 'rew-trophy' };
  S.books.push({ id:'b1', u:Date.now()+1, title:'몽실 언니', author:'권정생', pages:300, status:'읽는 중', child:'k1', memo:'', cover:'', lastPage:128, plan:{mode:'pages', perDay:10} });
  S.books.push({ id:'b2', u:Date.now()+2, title:'정글북', author:'러디어드 키플링', pages:280, status:'읽는 중', child:'k2', memo:'', cover:'', lastPage:60, plan:{mode:'pages', perDay:10} });
  save({ keepScroll: true });
}"""

EMPTY = """() => {
  const d = JSON.parse(localStorage.getItem('mj-v3-data'));
  d.books = [];
  localStorage.setItem('mj-v3-data', JSON.stringify(d));
}"""


def run(tag, vp):
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport=vp, device_scale_factor=2, is_mobile=tag == "iphone", has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(300)
        page.evaluate(SEED)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(600)
        page.evaluate(ADD)
        page.wait_for_timeout(500)

        def shot(name, scroll=0):
            page.evaluate("window.scrollTo(0, %d)" % scroll)
            page.wait_for_timeout(320)
            path = os.path.join(HERE, "screenshots", "stage4-%s-%s.png" % (name, tag))
            page.screenshot(path=path)
            return path

        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("today-kid")
        shot("today-kid-2", 470)

        page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=0; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("today-parent")
        shot("today-parent-2", 520)

        mid = page.evaluate("(S.courses.find(c => c.title === '용선생 한국사 1회독') || {}).id")
        page.evaluate("ACTIONS.projectOpen('%s')" % mid)
        page.wait_for_timeout(600)
        shot("journey")
        shot("journey-map", 620)
        shot("journey-map-2", 980)

        part = page.evaluate("(S.courses.find(c => c.title === '수학 5-1 개념') || {}).id")
        page.evaluate("ACTIONS.projectOpen('%s')" % part)
        page.wait_for_timeout(600)
        shot("journey-part", 780)
        shot("journey-part-2", 1180)

        page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='wish'; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("wish-parent")
        shot("wish-parent-2", 560)

        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.page='wish'; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("wish-kid")
        shot("wish-kid-2", 560)

        page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='books'; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("books")

        page.evaluate(EMPTY)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(500)
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.page='books'; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("books-empty")

        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; render({keepScroll:false});")
        page.wait_for_timeout(350)
        shot("books-empty-kid")

        print(tag, "errors:", errs[:3])
        ctx.close()
        br.close()


for tag, vp in (("iphone", {"width": 375, "height": 812}), ("ipad", {"width": 768, "height": 1024})):
    run(tag, vp)
