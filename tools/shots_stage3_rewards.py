"""3단계 성취와 보상(별 포인트 · 소원함) 화면 갈무리 — iPhone 375 · iPad 768.

오늘(부모/아이) · 배움 여정 별 포인트 · 소원함(부모/아이) · 적립 내역 · 별 포인트 설정.

사용: python3 tools/shots_stage3_rewards.py
결과: screenshots/stage3-reward-*.png
"""
import os, threading, socketserver, http.server, functools, datetime as dt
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
  const mk = (child, subject, title, type, total, daily) => registerQuickCourse(quickCourseRecord({ child, subject, title, type, assign: 'daily', start: TODAY(), total, daily, weekly: 1, days: [1,2,3,4,5], minutes: 25 }));
  mk('k1', '수학', '수학 5-1 개념', '페이지형', 40, 2);
  mk('k1', '국어', '국어 독해 기본', '페이지형', 30, 1);
  mk('k2', '영어', '매직트리 하우스 1권', '페이지형', 70, 3);
  mk('k2', '과학', '과학 실험 노트', '페이지형', 24, 1);
  const course = t => S.courses.find(c => c.title === t);
  const doneSome = (title, n, fromEnd) => {
    const ts = S.tasks.filter(t => t.course === course(title).id).sort((a, b) => a.date.localeCompare(b.date));
    const pick = fromEnd ? ts.slice().reverse().slice(0, n) : ts.slice(0, n);
    pick.forEach(t => completeTask(t));
  };
  doneSome('수학 5-1 개념', 10, false);   // 20/40 = 50% → 25%·50% 별 + 학습 10개 + 오늘 모두 완료(국어도 오늘 완료)
  doneSome('국어 독해 기본', 8, false);   // 8/30 = 27% → 25% 별
  doneSome('매직트리 하우스 1권', 20, true); // 60/70 = 86% → 25/50/75% 별(오늘 할 학습은 남겨 둠)
  doneSome('과학 실험 노트', 2, true);    // 2/24 = 8%
  /* 특별 보상 */
  const p = course('수학 5-1 개념'); p.reward = { text: '가족 영화관 나들이', icon: 'rew-trophy' };
  /* 소원 신청 예시 */
  const w = t => S.wishes.find(x => x.title === t);
  const now = Date.now();
  const req = (o) => S.wishReqs.push(Object.assign({ id: UID(), u: now, child: 'k1', status: 'pending', charged: 0, memo: '', childNote: '', requestedAt: now, decidedAt: 0, doneAt: 0 }, o));
  req({ child: 'k1', wishId: w('좋아하는 간식').id, title: '좋아하는 간식', cost: 10, icon: w('좋아하는 간식').icon, status: 'pending', childNote: '주말에 가족이랑 같이 먹고 싶어요', requestedAt: now + 100 });
  req({ child: 'k1', wishId: w('가족 영화의 날').id, title: '가족 영화의 날', cost: 30, icon: w('가족 영화의 날').icon, status: 'done', charged: 1, decidedAt: now - 4000, doneAt: now - 2000, requestedAt: now - 6000, u: now - 1000 });
  req({ child: 'k2', wishId: w('원하는 놀이 활동').id, title: '원하는 놀이 활동', cost: 30, icon: w('원하는 놀이 활동').icon, status: 'approved', charged: 1, decidedAt: now - 3000, requestedAt: now - 5000, u: now - 2000 });
  req({ child: 'k2', wishId: w('갖고 싶은 책').id, title: '갖고 싶은 책', cost: 40, icon: w('갖고 싶은 책').icon, status: 'rejected', charged: 0, memo: '이번 달은 다음에 사자', decidedAt: now - 2500, requestedAt: now - 4500, u: now - 2500 });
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

        def shot(name, scroll=0):
            page.evaluate("window.scrollTo(0, %d)" % scroll)
            page.wait_for_timeout(300)
            path = os.path.join(HERE, "screenshots", "stage3-reward-%s-%s.png" % (name, tag))
            page.screenshot(path=path)
            return path

        # 오늘 (부모): 아이별 별 포인트 + 승인 기다리는 소원
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("today-parent")
        shot("today-parent-2", 470)

        # 오늘 (아이 하민): 보유 별 포인트 띠 + 별 표시 + 오늘 모두 완료 보너스
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.tab=0; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("today-kid")
        shot("today-kid-2", 480)

        # 배움 여정 상세(수학 50% → 25%·50% 받음)
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=1; UI.page=''; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("journey-list")
        mid = page.evaluate("(S.courses.find(c => c.title === '수학 5-1 개념') || {}).id")
        page.evaluate("ACTIONS.projectOpen('%s')" % mid)
        page.wait_for_timeout(500)
        shot("journey")
        shot("journey-map", 520)

        # 소원함 (부모)
        page.evaluate("UI.page='wish'; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("wish-parent")
        shot("wish-parent-2", 520)

        # 소원함 (아이 하민)
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.page='wish'; render({keepScroll:false});")
        page.wait_for_timeout(450)
        shot("wish-kid")
        shot("wish-kid-2", 520)
        page.evaluate("() => { const d = document.querySelector('.point-log'); if (d) d.open = true; }")
        page.wait_for_timeout(250)
        shot("wish-kid-log", 260)

        # 별 포인트 설정 (부모)
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.page=''; UI.tab=0; render({keepScroll:false}); ACTIONS.settings();")
        page.wait_for_timeout(450)
        page.evaluate("() => { const c = [...document.querySelectorAll('#modal .section')].find(x => x.innerText.includes('별 포인트')); if (c) c.scrollIntoView({ block: 'center' }); }")
        page.wait_for_timeout(300)
        shot("settings-points")
        page.evaluate("ACTIONS.close(); ACTIONS.pointCfgForm();")
        page.wait_for_timeout(450)
        shot("point-cfg-form")
        page.evaluate("ACTIONS.close()")

        print(tag, "errors:", errs[:3])
        ctx.close()
    br.close()
