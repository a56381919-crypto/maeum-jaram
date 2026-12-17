"""6순위 화면 갈무리 — iPhone 375 · iPad 768 (이 기기에만 저장하는 시험 가족).

오늘(부모 마음 배지 / 아이 마음 1줄·격려 카드) · 마음 고르기 · 격려 보내기 ·
성장기록 월간/학기/연간 리포트 · 독서·교재 통계 · 모아 보기 · 사진 포트폴리오(크게 보기) ·
인쇄 설정과 인쇄물 1~3쪽.

사용: LD_LIBRARY_PATH=/workspace/.libs/usr/lib/x86_64-linux-gnu python3 tools/shots_stage6.py
결과: screenshots/stage6-*.png, screenshots/stage6-print.pdf
"""
import os, io, base64, json, threading, socketserver, http.server, functools, datetime as dt
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=HERE)
_srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _H)
_srv.allow_reuse_address = True
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % _srv.server_address[1]
TODAY = dt.date.today()


def photo(kind):
    img = Image.new("RGB", (320, 240), "#FFF6DC")
    dr = ImageDraw.Draw(img)
    if kind == 1:
        dr.ellipse((40, 60, 150, 170), fill="#F76D7C", outline="#303030", width=5)
        dr.rectangle((170, 90, 280, 200), fill="#69AFE0", outline="#303030", width=5)
        dr.line((30, 210, 290, 210), fill="#72BF80", width=8)
    elif kind == 2:
        dr.polygon([(160, 40), (60, 200), (260, 200)], fill="#72BF80", outline="#303030", width=5)
        dr.line((40, 210, 280, 210), fill="#FFDA59", width=8)
        dr.ellipse((250, 30, 300, 80), fill="#FFDA59", outline="#303030", width=4)
    else:
        dr.rectangle((50, 120, 270, 210), fill="#69AFE0", outline="#303030", width=5)
        dr.polygon([(110, 120), (160, 70), (210, 120)], fill="#F76D7C", outline="#303030", width=5)
        dr.rectangle((150, 150, 175, 210), fill="#FFDA59", outline="#303030", width=4)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=78)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


P1, P2, P3 = photo(1), photo(2), photo(3)
T = TODAY.isoformat()
MS = TODAY.replace(day=1)


def dd(n, base=None):
    b = base or MS
    return (b + dt.timedelta(days=n)).isoformat()


SEED = """() => {
  const ui = { role:'parent', device:'parent', localOnly:true, code:'', tab:0, page:'', day: TODAY(), view:'week', layout:'calendar',
    filter:'', subject:'', place:'', phase:'진행 중', week: weekStart(TODAY()), goalView:'course', projectId:'', cardTools:false,
    bkChild:'', bkStatus:'전체', bkQuery:'', courseQuery:'', growQuery:'', homeChild:'', sync:'off', at:0, busy:false,
    rpKind:'month', rpAnchor:TODAY(), rpChild:'', gPeriod:'month', gKind:'all', gView:'list', printPhotos:true };
  const d = { v:3, school:'마음자람홈스쿨', term:'', days:[1,2,3,4,5],
    kids:[{id:'k1', u:1, name:'하민', grade:'초6', photo:''},{id:'k2',u:1,name:'지우',grade:'초4',photo:''}],
    courses:[], tasks:[], events:[], notes:[], requests:[], breaks:[], books:[], exams:[], goals:[], favs:[], perms:{kidPlan:false},
    pin:{on:false,hash:''}, tombstones:{}, stamp:1 };
  localStorage.setItem('mj-v3-local', JSON.stringify(ui));
  localStorage.setItem('mj-v3-data', JSON.stringify(d));
}"""

ADD = """(p) => {
  const now = Date.now();
  const T0 = TODAY();
  const P1 = p[0], P2 = p[1], P3 = p[2];
  const MS = T0.slice(0, 7) + '-01';
  const dd = n => addD(MS, n);
  const courses = [
    { id:'c1', child:'k1', subject:'수학', title:'수학 5-1 개념', type:'페이지형', total:40, status:'진행 중', start:dd(0), end:dd(40),
      days:[1,2,3,4,5], assign:'daily', daily:2, minutes:25, places:['가정'], finite:1 },
    { id:'c2', child:'k1', subject:'국어', title:'초5 국어 독해', type:'페이지형', total:24, status:'진행 중', start:dd(0), end:dd(40),
      days:[1,3,5], assign:'daily', daily:2, minutes:20, places:['가정'], finite:1 },
    { id:'c3', child:'k2', subject:'영어', title:'매직트리 하우스 1권', type:'페이지형', total:70, status:'진행 중', start:dd(0), end:dd(40),
      days:[1,2,3,4,5], assign:'daily', daily:4, minutes:30, places:['가정'], finite:1, bookId:'b3' },
    { id:'c4', child:'k2', subject:'한국사', title:'용선생 한국사 1회독', type:'강의형', total:20, status:'진행 중', start:dd(0), end:dd(40),
      days:[2,4], assign:'daily', daily:1, minutes:25, places:['가정'], finite:1 },
    { id:'c5', child:'k1', subject:'과학', title:'뉴런 과학 1 (중1)', type:'페이지형', total:16, status:'완료', start:addD(MS, -60), end:addD(MS, -5),
      days:[1,2,3,4,5], assign:'goal', minutes:30, places:['가정'], finite:1 }
  ].map(c => ({ ...c, u: now, initial: 0, weekly: 0, link: '', cover: '', generated: c.end }));
  const mkTask = (id, course, child, date, qty, done, extra) => ({ id, u: now - 500, course, child, date, qty, actual: done ? qty : 0,
    status: done ? 'done' : 'todo', finished: done ? date : '', time:'', endTime:'', order:0, seq:null, minutes:20, personal:0, label:'',
    photo:'', started:0, gradeStatus:'', correct:0, totalQ:0, wrongNums:'', gradePhoto:'', feedback:'', gradedAt:'', gradeReqAt:0,
    reviewOf:'', reviewDone:0, ...(extra || {}) });
  const tasks = [
    mkTask('a1','c1','k1',dd(0),2,1), mkTask('a2','c1','k1',dd(1),2,1), mkTask('a3','c1','k1',dd(2),2,1),
    mkTask('a4','c1','k1',dd(3),2,1,{ gradeStatus:'done', correct:8, totalQ:10, wrongNums:'3, 7', feedback:'3번은 다시 풀어 보자', gradedAt:dd(3)+'T18:20:00', gradePhoto:P3 }),
    mkTask('a5','c1','k1',today0(),2,0),
    mkTask('b1','c2','k1',dd(1),2,1), mkTask('b2','c2','k1',dd(3),2,1), mkTask('b3','c2','k1',dd(5),2,1), mkTask('b4','c2','k1',dd(6),2,0),
    mkTask('e1','c3','k2',dd(2),4,1), mkTask('e2','c3','k2',dd(3),4,1), mkTask('e3','c3','k2',dd(4),4,1), mkTask('e4','c3','k2',today0(),4,0),
    mkTask('h1','c4','k2',dd(1),1,1), mkTask('h2','c4','k2',dd(3),1,1), mkTask('h3','c4','k2',dd(5),1,1), mkTask('h4','c4','k2',dd(7),1,0),
    mkTask('s1','c5','k1',addD(MS,-50),4,1), mkTask('s2','c5','k1',addD(MS,-48),4,1), mkTask('s3','c5','k1',addD(MS,-46),4,1), mkTask('s4','c5','k1',addD(MS,-44),4,1),
    { id:'p1', u: now-400, course:'', child:'k1', date: today0(), qty:1, actual:1, status:'done', finished: today0(), time:'', endTime:'', order:0, seq:null,
      minutes:10, personal:1, label:'한자 8급 쓰기', subject:'한국사', unit:'회', photo:'', started:0 }
  ]
  function today0(){ return T0; }
  const books = [
    { id:'b1', u: now-1, child:'k1', title:'몽실 언니', author:'권정생', publisher:'창비', pages:300, chapters:0, category:'동화', status:'완독',
      lastPage:300, lastChapter:0, started: addD(MS,-20), finished: addD(T0,-2), cover:'', memo:'', finishNote:'', reviewNote:'' },
    { id:'b2', u: now-2, child:'k1', title:'어린 왕자', author:'생텍쥐페리', publisher:'민음사', pages:120, chapters:0, category:'소설', status:'완독',
      lastPage:120, lastChapter:0, started: addD(MS,-55), finished: addD(MS,-40), cover:'', memo:'', finishNote:'', reviewNote:'' },
    { id:'b3', u: now-3, child:'k2', title:'Magic Tree House #1', author:'Mary Pope Osborne', publisher:'', pages:70, chapters:10, category:'외국어', status:'읽는 중',
      lastPage:42, lastChapter:0, started: addD(T0,-6), finished:'', cover:'', memo:'', finishNote:'', reviewNote:'' },
    { id:'b4', u: now-4, child:'k2', title:'정글북', author:'러디어드 키플링', publisher:'', pages:280, chapters:0, category:'동화', status:'완독',
      lastPage:280, lastChapter:0, started: addD(MS,-50), finished: addD(MS,-35), cover:'', memo:'', finishNote:'', reviewNote:'' }
  ];
  const notes = [
    { id:'n1', u: now-5, child:'k1', kind:'독서', title:'『몽실 언니』 독후활동', text:'몽실이가 참 씩씩했어요. 어려워도 웃음을 잃지 않는 모습이 오래 남았어요.', date: addD(T0,-2), photo:P1, author:'parent', bookId:'b1' },
    { id:'n2', u: now-6, child:'k1', kind:'체험학습', title:'나주 도서관 견학', text:'조용히 책을 골라 읽는 시간이 좋았어요. 다음엔 서평 한 편을 써 보기로 했어요.', date: dd(4), photo:P2, author:'parent' },
    { id:'n3', u: now-7, child:'k2', kind:'관찰·피드백', title:'영어 낭독 관찰', text:'소리 내어 읽기가 한결 편해졌어요. 모르는 단어를 스스로 짚어 냅니다.', date: dd(3), photo:'', author:'parent' }
  ];
  const moods = [
    { id:'m1', u: now-11, child:'k1', date: addD(T0,-1), mood:'proud', note:'수학 문제를 끝까지 풀었어요', by:'student' },
    { id:'m2', u: now-12, child:'k1', date: T0, mood:'calm', note:'', by:'student' },
    { id:'m3', u: now-13, child:'k2', date: T0, mood:'joy', note:'영어책이 재밌대요', by:'student' }
  ];
  const cheers = [
    { id:'ch1', u: now-14, child:'k1', date: T0, text:'오늘도 묵묵히 해낸 하민이, 엄마가 다 보고 있어. 천천히 가도 괜찮아.', author:'parent', readAt:0, thanksAt:0 },
    { id:'ch2', u: now-15, child:'k2', date: addD(T0,-1), text:'지우의 낭독이 점점 좋아진다. 소리 내어 읽는 목소리가 참 따뜻해.', author:'parent', readAt:1, thanksAt:1 }
  ];
  const shareReqs = [
    { id:'sr1', u: now-16, child:'k1', itemId:'share-default-1', itemTitle:'어려운 이웃 돕기', icon:'share-donate', stars:80, estWon:400, actualWon:400,
      status:'done', charged:1, realDate: addD(T0,-3), org:'나주시 자원봉사센터', purpose:'겨울 나눔', memo:'', childNote:'', requestedAt: now-20, decidedAt: now-18, doneAt: now-17 },
    { id:'sr2', u: now-21, child:'k2', itemId:'share-default-2', itemTitle:'따뜻한 한 끼 나누기', icon:'share-meal', stars:40, estWon:200, actualWon:200,
      status:'done', charged:1, realDate: addD(MS,-30), org:'나주 푸드뱅크', purpose:'한 끼 나눔', memo:'', childNote:'', requestedAt: now-25, decidedAt: now-24, doneAt: now-23 }
  ];
  const exams = [
    { id:'x1', u: now-30, child:'k1', title:'수학 1단원 평가', kind:'단원평가', date: addD(T0,-5), subject:'수학', goalId:'', mode:'count',
      score:0, scoreMax:100, correct:9, totalQ:10, wrongNums:'6', photo:P2, feedback:'6번만 다시 풀어 보자', memo:'', reviewPlan:null }
  ];
  const awards = [];
  tasks.filter(t => t.status === 'done').forEach(t => awards.push({ id:'a-'+t.id, key:'task:'+t.id, child: t.child, kind:'task', band:0,
    amount:5, title: taskTitle(t), date: t.date, refId: t.id, active:1, u: now-40 }));
  awards.push({ id:'a-today1', key:'today:k1:'+T0, child:'k1', kind:'today', band:0, amount:10, title:'오늘의 학습 모두 완료', date:T0, refId:'', active:1, u: now-41 });
  awards.push({ id:'a-read1', key:'read:book:b1', child:'k1', kind:'book', band:0, amount:30, title:'『몽실 언니』 완독', date:addD(T0,-2), refId:'b1', active:1, u: now-42 });

  S.courses = courses.map(c => normalize({ ...S, courses:[c] }).courses[0]);
  S.tasks = tasks;
  S.books = books;
  S.notes = notes;
  S.moods = moods;
  S.cheers = cheers;
  S.shareReqs = shareReqs;
  S.exams = exams;
  S.pointAwards = awards;
  save({ keepScroll: true });
}"""


def run(tag, vp, mobile):
    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport=vp, device_scale_factor=2, is_mobile=mobile, has_touch=True)
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(300)
        page.evaluate(SEED)
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(500)
        page.evaluate(ADD, [P1, P2, P3])
        page.wait_for_timeout(600)

        shot_paths = []

        def shot(name, scroll=0, settle=350):
            page.evaluate("document.getElementById('toast').hidden = true")
            page.evaluate("window.scrollTo(0, %d)" % scroll)
            page.wait_for_timeout(settle)
            path = os.path.join(HERE, "screenshots", "stage6-%s-%s.png" % (name, tag))
            page.screenshot(path=path)
            shot_paths.append(path)

        # 오늘 — 부모(오늘 마음 배지) / 아이(마음 1줄·격려)
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.tab=0; UI.page=''; render({keepScroll:false})")
        page.wait_for_timeout(450)
        shot("today-parent")
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; render({keepScroll:false})")
        page.wait_for_timeout(450)
        shot("today-kid")
        shot("today-kid-cheer", 700)

        # 마음 고르기 시트
        page.evaluate("ACTIONS.moodForm('k1')")
        page.wait_for_timeout(400)
        shot("mood-sheet")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(200)

        # 성장기록 — 부모 리포트
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; UI.tab=3; UI.gView='list'; UI.gPeriod='month'; render({keepScroll:false})")
        page.wait_for_timeout(500)
        shot("growth-month")
        shot("growth-stats", 980)
        page.evaluate("document.querySelector('.rp-tabs button[data-id=term]').click()")
        page.wait_for_timeout(420)
        shot("growth-term", 260)
        page.evaluate("document.querySelector('.rp-tabs button[data-id=year]').click()")
        page.wait_for_timeout(420)
        shot("growth-year", 260)
        page.evaluate("document.querySelector('.rp-tabs button[data-id=month]').click()")
        page.wait_for_timeout(420)

        # 모아 보기 (기록 종류별)
        shot("timeline", 1560)
        page.evaluate("ACTIONS.gKind('mood')")
        page.wait_for_timeout(300)
        shot("timeline-mood", 1560)
        page.evaluate("ACTIONS.gKind('all')")
        page.wait_for_timeout(300)

        # 사진 포트폴리오
        page.evaluate("ACTIONS.gView('photos')")
        page.wait_for_timeout(350)
        shot("portfolio", 1380)
        page.evaluate("ACTIONS.photoOpen('note:n1')")
        page.wait_for_timeout(450)
        shot("photo-big")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(250)

        # 아이가 보는 성장기록(나의 성장)
        page.evaluate("UI.role='student'; UI.device='child'; UI.studentId='k1'; UI.gView='list'; render({keepScroll:false})")
        page.wait_for_timeout(450)
        shot("growth-kid")
        page.evaluate("UI.role='parent'; UI.device='parent'; UI.studentId=''; render({keepScroll:false})")
        page.wait_for_timeout(300)

        # 격려 보내기 시트 (부모)
        page.evaluate("ACTIONS.cheerForm('')")
        page.wait_for_timeout(400)
        shot("cheer-sheet")
        page.evaluate("ACTIONS.close()")
        page.wait_for_timeout(200)

        # 인쇄 설정 · 인쇄물
        page.evaluate("UI.gView='list'; render({keepScroll:false})")
        page.wait_for_timeout(300)
        page.evaluate("ACTIONS.print()")
        page.wait_for_timeout(400)
        shot("print-sheet")
        page.evaluate("window.print = () => { window.__printed = true; }")
        page.evaluate("""() => { const f = document.querySelector('form[data-form=print]');
            f.elements.kind.value = 'month'; f.elements.child.value = ''; if (f.elements.photos) f.elements.photos.checked = true; }""")
        page.click('form[data-form=print] [type=submit]')
        page.wait_for_timeout(900)
        page.emulate_media(media="print")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(HERE, "screenshots", "stage6-print-view-%s.png" % tag))
        shot_paths.append(os.path.join(HERE, "screenshots", "stage6-print-view-%s.png" % tag))
        try:
            page.pdf(path=os.path.join(HERE, "screenshots", "stage6-print.pdf"), format="A4", print_background=True)
        except Exception as ex:
            print("pdf 실패", ex)
        page.emulate_media(media="screen")
        page.wait_for_timeout(250)

        print(tag, "shots:", len(shot_paths), "errors:", errs[:3])
        ctx.close()
        br.close()


for tag, vp, mob in (("iphone", {"width": 375, "height": 812}, True), ("ipad", {"width": 768, "height": 1024}, False)):
    run(tag, vp, mob)

# 인쇄 PDF 를 쪽별 그림으로
try:
    import pymupdf
    doc = pymupdf.open(os.path.join(HERE, "screenshots", "stage6-print.pdf"))
    for i in range(doc.page_count):
        doc[i].get_pixmap(dpi=110).save(os.path.join(HERE, "screenshots", "stage6-print-p%d.png" % (i + 1)))
    print("print pages:", doc.page_count)
except Exception as ex:
    print("pdf render 실패", ex)
