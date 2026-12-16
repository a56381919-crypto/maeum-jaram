"""2단계 화면 갈무리 — iPhone 375·iPad 768 오늘의 학습(부모/아이)과 배움 여정.

사용: python3 tools/shots_stage2.py
결과: screenshots/stage2-after-*.png, stage2-journey-*.png
"""
import os, threading, socketserver, http.server, functools, datetime as dt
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
  mk('k2', '독서', '매일 책 읽기', '횟수형', 0, 1);
  mk('k1', '과학', '과학 실험 노트', '프로젝트형', 12, 1);
  const ts = S.tasks.filter(t => t.date === TODAY() && t.course);
  ts.slice(0, 2).forEach(t => { t.actual = t.qty; t.status = 'done'; t.finished = TODAY(); });
  const w = ts.find(t => t.status !== 'done');
  if (w) { w.status = 'done'; w.actual = w.qty; w.gradeStatus = 'requested'; w.totalQ = 10; }
  const p = S.courses.find(c => c.title === '수학 5-1 개념');
  p.reward = { text: '가족 영화관 나들이', icon: 'rew-trophy' };
  p.milestones = [
    { id: 'm1', at: 10, name: '1단원 끝내기', memo: '단원평가 전에 한 번 더' },
    { id: 'm2', at: 20, name: '2단원 절반', memo: '' },
    { id: 'm3', at: 30, name: '3단원까지', memo: '틀린 문제 다시 풀기' },
    { id: 'm4', at: 40, name: '끝까지 완주', memo: '' }
  ];
  save({ keepScroll: true });
}"""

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
        page.evaluate(ADD)
        page.wait_for_timeout(500)
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-after-today-parent-%s.png" % tag))
        page.evaluate("window.scrollTo(0, 620)"); page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-after-today-parent-%s-2.png" % tag))
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; window.scrollTo(0,0); render({keepScroll:false});")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-after-today-kid-%s.png" % tag))
        page.evaluate("window.scrollTo(0, 520)"); page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-after-today-kid-%s-2.png" % tag))
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=1; UI.page=''; window.scrollTo(0,0); render({keepScroll:false});")
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-projects-%s.png" % tag))
        page.evaluate("window.scrollTo(0, 700)"); page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-projects-%s-2.png" % tag))
        cid = page.evaluate("(S.courses.find(c => c.title === '수학 5-1 개념') || {}).id")
        page.evaluate("ACTIONS.projectOpen('%s')" % cid)
        page.wait_for_timeout(500)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-journey-%s.png" % tag))
        page.evaluate("window.scrollTo(0, 780)"); page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-journey-path-%s.png" % tag))
        page.evaluate("window.scrollTo(0, 1560)"); page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-journey-ms-%s.png" % tag))
        page.evaluate("window.scrollTo(0, 2300)"); page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage2-journey-reward-%s.png" % tag))
        print(tag, "errors:", errs[:3])
        ctx.close()
    br.close()
