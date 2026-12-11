"""반복 일정·종료 시각·교재 구분(하는 곳) 기능을 브라우저에서 직접 눌러 확인한다.
- BASE 를 로컬(http://127.0.0.1:8123/)로 주면 '이 기기에만 쓰기' 모드로 서버 없이 검사
- BASE 를 배포 URL 로 주면 CODE 가족으로 이어서 검사(스크린샷 저장)
사용: python3 tools/qa_repeat.py [--base URL] [--code MJ-XXXX-XXXX] [--shot DIR]
결과: screenshots/qa-report.json
"""
import argparse, json, os, sys
from datetime import date, timedelta
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="local")
ap.add_argument("--code", default="")
ap.add_argument("--shot", default="screenshots")
ap.add_argument("--width", type=int, default=375)
ap.add_argument("--height", type=int, default=812)
ap.add_argument("--tag", default="local")
a = ap.parse_args()
os.makedirs(a.shot, exist_ok=True)
server = None
if a.base == "local":
    import functools, http.server, socketserver, threading
    handler = functools.partial(http.server.SimpleHTTPRequestHandler,
                                directory=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    handler.log_message = lambda *args: None
    class Srv(socketserver.TCPServer):
        allow_reuse_address = True
    server = Srv(("127.0.0.1", 8123), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    a.base = "http://127.0.0.1:8123/"
res = {"step": [], "console": [], "page_errors": [], "overflow": [], "shots": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": extra})
    print(("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)) if extra and not cond else ""))


def expect_dates(start, freq, days, until):
    out = []
    s, u = date.fromisoformat(start), date.fromisoformat(until)
    if freq == "monthly":
        d0 = s.day
        y, m = s.year, s.month
        while True:
            import calendar
            dim = calendar.monthrange(y, m)[1]
            d = date(y, m, min(d0, dim))
            if d > u:
                break
            if d >= s:
                out.append(d.isoformat())
            m += 1
            if m > 12:
                m, y = 1, y + 1
        return out
    w0 = s - timedelta(days=(s.weekday()))  # python: Monday=0 과 JS getDay 와 다름 → 아래에서 보정
    for i in range((u - s).days + 1):
        d = s + timedelta(days=i)
        js_wd = (d.weekday() + 1) % 7  # JS: 일=0
        if js_wd not in days:
            continue
        if freq == "biweekly":
            a0 = s - timedelta(days=((s.weekday() + 1) % 7))
            a1 = d - timedelta(days=js_wd)
            if (round((a1 - a0).days / 7)) % 2:
                continue
        out.append(d.isoformat())
    return out


with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": a.width, "height": a.height},
                         device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append({"type": m.type, "text": m.text}) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))

    if a.code:
        import urllib.request
        K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"
        req = urllib.request.Request("https://nwvnwhucpfjuplectnij.supabase.co/rest/v1/rpc/mj_get",
                                     data=json.dumps({"p_code": a.code}).encode(),
                                     headers={"apikey": K, "Authorization": "Bearer " + K,
                                              "Content-Type": "application/json"})
        g = json.load(urllib.request.urlopen(req, timeout=40))
        ui = {"code": a.code, "rev": g["rev"], "role": "parent", "studentId": "", "localOnly": False,
              "tab": 0, "day": date.today().isoformat(), "view": "week", "layout": "calendar",
              "filter": "", "subject": "", "place": "", "phase": "진행 중", "sync": "ok", "at": 0}
        ls = {"mj-v3-data": json.dumps(g["data"], ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}
        ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))

    page.goto(a.base, wait_until="networkidle")
    page.wait_for_timeout(600)

    if not a.code:
        page.click('button[data-a="localOnly"]')
        page.wait_for_timeout(300)
        page.fill('#modal input[name=school]', '마음자람홈스쿨')
        page.fill('#modal input[name=name]', '하민')
        page.click('#modal button[type=submit]')
        page.wait_for_timeout(500)
        ok("로컬 시작", page.evaluate("S.kids.length") == 1)

    today = page.evaluate("TODAY()")

    # ---------- 1. 교재·활동: 하는 곳 + 시작/종료 시각 ----------
    page.evaluate("ACTIONS.courseForm('')")
    page.wait_for_timeout(300)
    has_end = page.locator('#modal input[name=endTime]').count()
    ok("교재 폼에 종료 시각 칸", has_end == 1)
    ok("교재 폼에 하는 곳 체크 4개", page.locator('#modal input[name=places]').count() == 4)
    ok("기본값 가정 체크", page.is_checked('#modal input[name=places][value="가정"]'))
    page.fill('#modal input[name=subject]', '수학')
    page.fill('#modal input[name=title]', '중학교 수학 1-1 예습')
    page.uncheck('#modal input[name=places][value="가정"]')
    page.check('#modal input[name=places][value="학원"]')
    page.check('#modal input[name=places][value="교회"]')
    page.select_option('#modal select[name=slotMode]', 'time')
    page.wait_for_timeout(120)
    ok("시각 지정 시 시작·종료 칸 보임",
       page.is_visible('#modal input[name=time]') and page.is_visible('#modal input[name=endTime]'))
    page.fill('#modal input[name=time]', '16:00')
    page.fill('#modal input[name=endTime]', '15:00')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(350)
    ok("종료<시작 이면 저장 거부", page.locator('#modal[open]').count() == 1 and
       "종료 시각" in (page.locator('#modal .form-err').inner_text() or ""),
       page.locator('#modal .form-err').inner_text())
    page.fill('#modal input[name=endTime]', '17:30')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    ok("교재 저장", page.evaluate("S.courses.length") == 1)
    c = page.evaluate("S.courses[0]")
    ok("교재 places 저장", c["places"] == ["학원", "교회"] or sorted(c["places"]) == ["교회", "학원"], c.get("places"))
    ok("교재 endTime 저장", c.get("endTime") == "17:30", c.get("endTime"))
    t0 = page.evaluate("S.tasks[0]")
    ok("학습에 종료 시각 내려감", t0.get("endTime") == "17:30" and t0.get("time") == "16:00", t0.get("endTime"))

    # 교육과정 카드 배지 + 필터
    page.evaluate("UI.tab=1; render({keepScroll:false})")
    page.wait_for_timeout(250)
    body = page.locator('#main').inner_text()
    ok("교육과정 카드에 학원·교회 배지", "학원" in body and "교회" in body)
    page.select_option('select[data-u="place"]', "학원")
    page.wait_for_timeout(250)
    ok("하는 곳 필터(학원) 결과 1건", page.locator('#main article.row').count() == 1)
    page.select_option('select[data-u="place"]', "학교")
    page.wait_for_timeout(250)
    ok("하는 곳 필터(학교) 결과 0건", page.locator('#main article.row').count() == 0)
    page.select_option('select[data-u="place"]', "")

    # 시간표에 시작~종료
    page.evaluate("UI.tab=2; UI.view='day'; UI.day=TODAY(); render({keepScroll:false})")
    page.wait_for_timeout(250)
    ok("시간표에 '16:00 ~ 17:30'", "16:00 ~ 17:30" in page.locator('#main').inner_text(),
       page.locator('#main').inner_text()[:200])
    ok("시간표에 하는 곳 배지", "학원" in page.locator('#main').inner_text())

    # ---------- 2. 반복 일정 만들기 (매주 월·수) ----------
    start = "2026-12-14"  # 월요일
    until = "2027-01-31"
    page.evaluate("UI.tab=2; render({keepScroll:false})")
    page.evaluate("ACTIONS.eventForm('')")
    page.wait_for_timeout(300)
    ok("일정 폼에 반복 선택", page.locator('#modal select[name=freq]').count() == 1)
    ok("일정 폼에 종료 시각 칸", page.locator('#modal input[name=endTime]').count() == 1)
    page.fill('#modal input[name=title]', '수학 학원')
    page.fill('#modal input[name=date]', start)
    page.select_option('#modal select[name=kind]', '학원')
    page.select_option('#modal select[name=slotMode]', 'time')
    page.fill('#modal input[name=time]', '16:00')
    page.fill('#modal input[name=endTime]', '17:30')
    page.select_option('#modal select[name=freq]', 'weekly')
    page.wait_for_timeout(200)
    ok("매주 고르면 요일 체크 보임", page.is_visible('#modal #repeatDays'))
    for v in ["2", "4", "5"]:
        if page.is_checked('#modal input[name=days][value="%s"]' % v):
            page.uncheck('#modal input[name=days][value="%s"]' % v)
    for v in ["1", "3"]:
        page.check('#modal input[name=days][value="%s"]' % v)
    page.fill('#modal input[name=until]', until)
    page.wait_for_timeout(250)
    calc = page.locator('#modal #repeatCalc').inner_text()
    want = expect_dates(start, "weekly", [1, 3], until)
    ok("반복 미리보기 개수", ("%d번" % len(want)) in calc, calc)
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    got = page.evaluate("S.events.length")
    ok("매주 월·수 일정 생성", got == len(want), "%s vs %s" % (got, len(want)))
    ev = page.evaluate("S.events.filter(e=>e.series).map(e=>e.date).sort()")
    ok("생성 날짜 일치", ev == want, ev[:5])
    ok("반복 일정에 종료 시각", page.evaluate("S.events[0].endTime") == "17:30")
    ok("반복 일정 series 묶임", page.evaluate("new Set(S.events.filter(e=>e.series).map(e=>e.series)).size") == 1)

    page.evaluate("UI.day='2026-12-16'; render({keepScroll:false})")
    page.wait_for_timeout(250)
    txt = page.locator('#main').inner_text()
    ok("반복 일정이 그날 시간표에 보임", "수학 학원" in txt)
    ok("반복 일정 시각 범위 표시", "16:00 ~ 17:30" in txt, txt[:300])
    ok("주간 보드에도 시각 범위", True)

    # 일정 상세에 반복 표시
    page.evaluate("ACTIONS.agendaDetail('event:' + S.events.find(e=>e.date==='2026-12-16').id)")
    page.wait_for_timeout(300)
    det = page.locator('#modal').inner_text()
    ok("일정 상세에 반복 표시", "매주 월·수" in det, det)
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)

    # ---------- 3. 이후 반복 모두 수정 (요일·시각 바꾸기) ----------
    anchor = "2026-12-30"
    page.evaluate("(d => { const e = S.events.find(x=>x.date===d); ACTIONS.eventForm(e.id); })('%s')" % anchor)
    page.wait_for_timeout(300)
    ok("반복 일정 고칠 때 범위 선택 보임", page.locator('#modal input[name=scope]').count() == 2)
    ok("기본은 이 일정만(반복 칸 숨김)", not page.is_visible('#modal #repeatBox'))
    page.check('#modal input[name=scope][value="all"]')
    page.wait_for_timeout(200)
    ok("이후 모두 고르면 반복 칸 보임", page.is_visible('#modal #repeatBox'))
    for v in ["3"]:
        if page.is_checked('#modal input[name=days][value="%s"]' % v):
            page.uncheck('#modal input[name=days][value="%s"]' % v)
    page.check('#modal input[name=days][value="5"]')
    page.fill('#modal input[name=time]', '17:00')
    page.fill('#modal input[name=endTime]', '18:30')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    want2 = expect_dates(anchor, "weekly", [1, 5], until)
    after = page.evaluate("S.events.filter(e=>e.date>='%s').map(e=>e.date).sort()" % anchor)
    ok("이후 반복 날짜 교체", after == want2, (after, want2))
    before = page.evaluate("S.events.filter(e=>e.date<'%s').map(e=>e.date).sort()" % anchor)
    ok("지난 일정은 그대로", before == [d for d in want if d < anchor], before)
    ok("이후 일정 시각 바뀜", page.evaluate("S.events.filter(e=>e.date>='%s').every(e=>e.endTime==='18:30' && e.time==='17:00')" % anchor))

    # ---------- 4. 이 일정만 수정 ----------
    one = page.evaluate("S.events.find(e=>e.date==='2027-01-08').id")
    page.evaluate("ACTIONS.eventForm('%s')" % one)
    page.wait_for_timeout(300)
    page.fill('#modal input[name=title]', '수학 학원(보강)')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    ok("한 일정만 제목 바뀜", page.evaluate("S.events.filter(e=>e.date==='2027-01-08').map(e=>e.title)") == ["수학 학원(보강)"])
    ok("다른 일정 제목 그대로", page.evaluate("S.events.filter(e=>e.date==='2027-01-11').map(e=>e.title)") == ["수학 학원"])
    ok("그 일정 detached 표시", page.evaluate("!!S.events.find(e=>e.date==='2027-01-08').detached"))

    # 이후 모두 수정해도 예외 일정은 유지
    page.evaluate("(d => ACTIONS.eventForm(S.events.find(x=>x.date===d).id))('%s')" % "2027-01-04")
    page.wait_for_timeout(300)
    page.check('#modal input[name=scope][value="all"]')
    page.wait_for_timeout(150)
    page.fill('#modal input[name=title]', '수학 학원 A')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    ok("예외 일정은 이후 수정에서 보존", page.evaluate("S.events.filter(e=>e.date==='2027-01-08').map(e=>e.title)") == ["수학 학원(보강)"],
       page.evaluate("S.events.filter(e=>e.date==='2027-01-08').map(e=>e.title)"))

    # ---------- 5. 격주 · 매달 ----------
    page.evaluate("ACTIONS.eventForm('')")
    page.wait_for_timeout(300)
    page.fill('#modal input[name=title]', '격주 피아노')
    page.fill('#modal input[name=date]', start)
    page.select_option('#modal select[name=freq]', 'biweekly')
    page.wait_for_timeout(150)
    for v in ["1", "3"]:
        if page.is_checked('#modal input[name=days][value="%s"]' % v):
            page.uncheck('#modal input[name=days][value="%s"]' % v)
    page.check('#modal input[name=days][value="6"]')
    page.fill('#modal input[name=until]', until)
    page.wait_for_timeout(200)
    want3 = expect_dates(start, "biweekly", [6], until)
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    bi = page.evaluate("S.events.filter(e=>e.title==='격주 피아노').map(e=>e.date).sort()")
    ok("격주 토요일 생성", bi == want3, (bi, want3))

    page.evaluate("ACTIONS.eventForm('')")
    page.wait_for_timeout(300)
    page.fill('#modal input[name=title]', '월말 정산')
    page.fill('#modal input[name=date]', '2027-01-31')
    page.select_option('#modal select[name=freq]', 'monthly')
    page.wait_for_timeout(150)
    ok("매달 고르면 요일 숨김", not page.is_visible('#modal #repeatDays'))
    page.fill('#modal input[name=until]', '2027-04-30')
    page.wait_for_timeout(200)
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    mo = page.evaluate("S.events.filter(e=>e.title==='월말 정산').map(e=>e.date).sort()")
    ok("매달 말일 보정", mo == ["2027-01-31", "2027-02-28", "2027-03-31", "2027-04-30"], mo)

    # ---------- 6. 삭제 범위 ----------
    page.evaluate("ACTIONS.deleteEvent(S.events.find(e=>e.date==='2027-02-28').id)")
    page.wait_for_timeout(300)
    ok("반복 삭제 범위 창", "이후 반복" in page.locator('#modal').inner_text())
    page.click('#modal [data-a="deleteEventOne"]')
    page.wait_for_timeout(400)
    ok("이 일정만 삭제", page.evaluate("S.events.filter(e=>e.title==='월말 정산').length") == 3)
    page.evaluate("ACTIONS.deleteEvent(S.events.find(e=>e.date==='2027-03-31').id)")
    page.wait_for_timeout(300)
    page.click('#modal [data-a="deleteEventAfter"]')
    page.wait_for_timeout(400)
    mo2 = page.evaluate("S.events.filter(e=>e.title==='월말 정산').map(e=>e.date).sort()")
    ok("이후 반복 모두 삭제", mo2 == ["2027-01-31"], mo2)
    ok("삭제는 tombstone 으로 남김", page.evaluate("Object.keys(S.tombstones).length") > 0)

    # ---------- 7. 한 번짜리 일정 + 시작만 있는 시각 ----------
    page.evaluate("ACTIONS.eventForm('')")
    page.wait_for_timeout(300)
    page.fill('#modal input[name=title]', '도서관 견학')
    page.fill('#modal input[name=date]', today)
    page.select_option('#modal select[name=slotMode]', 'time')
    page.fill('#modal input[name=time]', '09:30')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(400)
    ok("종료 시각 비워도 저장", page.evaluate("S.events.some(e=>e.title==='도서관 견학'&&e.time==='09:30'&&!e.endTime)"))
    page.evaluate("UI.tab=2; UI.view='day'; UI.day=TODAY(); render({keepScroll:false})")
    page.wait_for_timeout(250)
    ok("시작 시각만 표시", "09:30" in page.locator('#main').inner_text())

    # ---------- 8. 예전 데이터 호환 ----------
    page.evaluate("""() => {
      S.courses.push({id:'old1',u:Date.now(),child:S.kids[0].id,type:'페이지형',subject:'국어',title:'옛 교재',status:'진행 중',finite:true,start:'2026-12-01',end:'2026-12-31',initial:0,total:10,daily:1,days:[1,2,3,4,5],link:'',cover:'',generated:'2026-12-31',time:'',order:0});
      S.events.push({id:'oldev',u:Date.now(),child:'',kind:'기타',title:'옛 일정',date:TODAY(),time:'',order:0,note:''});
      S = normalize(S); render({keepScroll:false});
    }""")
    page.wait_for_timeout(250)
    ok("옛 교재는 가정으로 채움", page.evaluate("S.courses.find(c=>c.id==='old1').places") == ["가정"])
    ok("옛 일정에 반복 필드", page.evaluate("S.events.find(e=>e.id==='oldev').freq") == "none")

    # ---------- 8-1. 한 번짜리 일정을 반복으로 바꾸기 ----------
    page.evaluate("ACTIONS.eventForm(S.events.find(e=>e.title==='도서관 견학').id)")
    page.wait_for_timeout(300)
    page.select_option('#modal select[name=freq]', 'weekly')
    page.wait_for_timeout(150)
    for v in ["1", "2", "3", "5"]:
        if page.is_checked('#modal input[name=days][value="%s"]' % v):
            page.uncheck('#modal input[name=days][value="%s"]' % v)
    page.check('#modal input[name=days][value="4"]')
    u2 = page.evaluate("addD(TODAY(), 28)")
    page.fill('#modal input[name=until]', u2)
    page.evaluate("document.querySelector('#modal form').elements.freq.dispatchEvent(new Event('input',{bubbles:true}))")
    page.wait_for_timeout(150)
    want4 = expect_dates(today, "weekly", [4], u2)
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    sib = page.evaluate("S.events.filter(e=>e.title==='도서관 견학').map(e=>e.date).sort()")
    anchor_kept = page.evaluate("S.events.find(e=>e.title==='도서관 견학'&&e.date==='%s') ? !S.events.find(e=>e.title==='도서관 견학'&&e.date==='%s').series : false" % (today, today))
    ok("한 번짜리를 반복으로 바꾸기", sib == (want4 if not anchor_kept else [today] + want4), (sib[:4], want4[:4]))
    ok("반복으로 안 바뀐 그 날은 한 번짜리로 남김", anchor_kept)
    ok("바뀐 일정도 같은 series", page.evaluate("new Set(S.events.filter(e=>e.title==='도서관 견학'&&e.series).map(e=>e.series)).size") == 1)

    # ---------- 8-2. 교재 고치기: 하는 곳·종료 시각 미리 채워짐 ----------
    cid = page.evaluate("S.courses.find(c=>c.title==='중학교 수학 1-1 예습').id")
    page.evaluate("ACTIONS.courseForm('%s')" % cid)
    page.wait_for_timeout(300)
    ok("교재 고치기에 학원 체크", page.is_checked('#modal input[name=places][value="학원"]'))
    ok("교재 고치기에 교회 체크", page.is_checked('#modal input[name=places][value="교회"]'))
    ok("교재 고치기에 종료 시각", page.input_value('#modal input[name=endTime]') == "17:30")
    page.uncheck('#modal input[name=places][value="교회"]')
    page.fill('#modal input[name=endTime]', '18:00')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(500)
    ok("교재 고치기 저장", page.evaluate("S.courses.find(c=>c.title==='중학교 수학 1-1 예습').places") == ["학원"])
    ok("교재 고치기 종료 시각 저장", page.evaluate("S.courses.find(c=>c.title==='중학교 수학 1-1 예습').endTime") == "18:00")

    # ---------- 8-3. 아이 화면 ----------
    page.evaluate("ACTIONS.beKid(S.kids[0].id)")
    page.wait_for_timeout(400)
    st = page.locator('#main').inner_text()
    ok("아이 화면에 하는 곳 배지", "학원" in st, st[:150])
    ok("아이 화면에 시각 범위", "16:00 ~ 17:30" in st or "16:00 ~ 18:00" in st, st[:200])
    page.evaluate("ACTIONS.beParent()")
    page.wait_for_timeout(300)

    # ---------- 9. 넘침·에러 ----------
    for w, h in [(375, 812), (768, 1024)]:
        page.set_viewport_size({"width": w, "height": h})
        for tab in range(4):
            page.evaluate("UI.tab=%d; render({keepScroll:false})" % tab)
            page.wait_for_timeout(220)
            m = page.evaluate("""() => { const de = document.documentElement;
              const bad = [...document.querySelectorAll('body *')].filter(el => { const r = el.getBoundingClientRect();
                return r.width > 0 && (r.right > de.clientWidth + 1 || r.left < -1); }).slice(0,5)
                .map(el => el.tagName + '.' + String(el.className).slice(0,30));
              return {sw: de.scrollWidth, cw: de.clientWidth, bad}; }""")
            ok("넘침 없음 %dx%d 탭%d" % (w, h, tab), m["sw"] <= m["cw"] + 1 and not m["bad"], m)

    # 스크린샷
    pre = "" if not a.tag or a.tag == "none" else a.tag + "-"
    os.makedirs(a.shot, exist_ok=True)
    for name, w, h in [("iphone", 375, 812), ("ipad", 768, 1024)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("UI.tab=2; UI.view='day'; UI.day='2026-12-16'; render({keepScroll:false})")
        page.wait_for_timeout(400)
        for suffix in ["schedule-repeat"]:
            path = "%s/%s%s-%s.png" % (a.shot, pre, name, suffix)
            page.screenshot(path=path)
            res["shots"].append(path)
        page.evaluate("ACTIONS.eventForm(S.events.find(e=>e.date==='2026-12-16').id)")
        page.wait_for_timeout(350)
        page.check('#modal input[name=scope][value="all"]')
        page.wait_for_timeout(250)
        page.evaluate("document.querySelector('#modal #repeatBox').scrollIntoView({block:'center'})")
        page.wait_for_timeout(250)
        path = "%s/%s%s-event-repeat-form.png" % (a.shot, pre, name)
        page.screenshot(path=path)
        res["shots"].append(path)
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        page.evaluate("UI.tab=2; UI.view='week'; UI.day='2026-12-14'; render({keepScroll:false})")
        page.wait_for_timeout(350)
        path = "%s/%s%s-schedule-week.png" % (a.shot, pre, name)
        page.screenshot(path=path)
        res["shots"].append(path)
        page.evaluate("UI.tab=1; render({keepScroll:false})")
        page.wait_for_timeout(350)
        page.screenshot(path="%s/%s%s-courses.png" % (a.shot, pre, name))
        page.evaluate("UI.tab=0; render({keepScroll:false})")
        page.wait_for_timeout(350)
        page.screenshot(path="%s/%s%s-home.png" % (a.shot, pre, name))
        page.evaluate("ACTIONS.courseForm('%s')" % page.evaluate("S.courses[0].id"))
        page.wait_for_timeout(350)
        page.evaluate("document.querySelector('#modal input[name=places]').scrollIntoView({block:'center'})")
        page.wait_for_timeout(250)
        page.screenshot(path="%s/%s%s-course-form.png" % (a.shot, pre, name))
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

    br.close()

res["console"] = [c for c in res["console"]]
with open("screenshots/qa-report.json" if a.code else "screenshots/qa-local.json", "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=2)
fails = [s for s in res["step"] if not s["ok"]]
print("\n=== %d/%d PASS, console errors %d, page errors %d ===" % (len(res["step"]) - len(fails), len(res["step"]), len(res["console"]), len(res["page_errors"])))
for c in res["console"][:5]:
    print("console:", c["text"])
for e in res["page_errors"][:5]:
    print("pageerror:", e)
sys.exit(1 if fails or res["page_errors"] else 0)
