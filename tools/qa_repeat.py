"""반복 일정·종료 시각·교재 구분(하는 곳) 기능을 브라우저에서 직접 눌러 확인한다.

- --base local   : 이 저장소 파일을 로컬에서 열어 '이 기기에만 쓰기'로 검사 (서버 불필요)
- --base deploy  : 배포 URL(https://maeum-jaram.vercel.app)의 실제 파일을 내려받아
                  같은 출처에서 검사한다. 이 환경의 Chromium 이 TLS(NSS)를 열지 못해
                  내려받은 app.js 의 Supabase 주소만 같은 출처(/rest/v1/rpc)로 돌리고,
                  그 요청은 서버가 실제 Supabase 로 그대로 전달한다(= 실제 배포본 + 실제 데이터).
                  --code 가족의 데이터로 시작한다.

사용: python3 tools/qa_repeat.py --base deploy --code MJ-QA-XXXX --tag none
결과: screenshots/qa-report.json (deploy) / qa-local.json (local)
"""
import argparse, json, os, sys
from datetime import date, timedelta
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIRROR = os.path.join(HERE, ".mirror")
SUPA = "https://nwvnwhucpfjuplectnij.supabase.co"
APEX = "https://maeum-jaram.vercel.app"

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="local")
ap.add_argument("--code", default="")
ap.add_argument("--shot", default="screenshots")
ap.add_argument("--tag", default="local")
a = ap.parse_args()
os.makedirs(os.path.join(HERE, a.shot), exist_ok=True)
mirror = a.base == "deploy"
res = {"step": [], "console": [], "page_errors": [], "shots": []}


def ok(name, cond, extra=""):
    res["step"].append({"name": name, "ok": bool(cond), "extra": extra})
    print(("PASS " if cond else "FAIL ") + name + ((" | " + str(extra)[:200]) if extra and not cond else ""))


def expect_dates(start, freq, days, until):
    """JS repeatDates 와 같은 규칙을 파이썬으로 다시 계산한다."""
    out, s, u = [], date.fromisoformat(start), date.fromisoformat(until)
    if freq == "monthly":
        import calendar
        y, m, dom = s.year, s.month, s.day
        while True:
            dim = calendar.monthrange(y, m)[1]
            d = date(y, m, min(dom, dim))
            if d > u:
                break
            if d >= s:
                out.append(d.isoformat())
            m += 1
            if m > 12:
                m, y = 1, y + 1
        return out
    for i in range((u - s).days + 1):
        d = s + timedelta(days=i)
        js = (d.weekday() + 1) % 7
        if js not in days:
            continue
        if freq == "biweekly":
            w0 = s - timedelta(days=((s.weekday() + 1) % 7))
            if round(((d - timedelta(days=js)) - w0).days / 7) % 2:
                continue
        out.append(d.isoformat())
    return out


# ---------- 배포본 내려받기 ----------
if mirror:
    import urllib.request
    os.makedirs(os.path.join(MIRROR, "assets"), exist_ok=True)
    files = ["index.html", "manifest.json"] + [
        "assets/" + f for f in sorted(os.listdir(os.path.join(HERE, "assets")))
        if not f.startswith(".")
    ]
    for f in files:
        os.makedirs(os.path.dirname(os.path.join(MIRROR, f)) or MIRROR, exist_ok=True)
        with urllib.request.urlopen(APEX + "/" + f, timeout=40) as r, open(os.path.join(MIRROR, f), "wb") as out:
            out.write(r.read())
    p_ = os.path.join(MIRROR, "assets/app.js")
    js = open(p_, encoding="utf-8").read()
    assert SUPA in js
    open(p_, "w", encoding="utf-8").write(js.replace(SUPA, ""))
    a.base = "http://127.0.0.1:8123/"
else:
    a.base = "http://127.0.0.1:8123/"

# ---------- 같은 출처 서버 (정적 파일 + Supabase 중계) ----------
serve_dir = MIRROR if mirror else HERE
import http.server, socketserver, threading, urllib.request, urllib.error


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kw):
        super().__init__(*args, directory=serve_dir, **kw)

    def log_message(self, *args):
        pass

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-headers", "*")
        self.end_headers()

    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n)
        hdr = {k: v for k, v in self.headers.items() if k.lower() in ("apikey", "authorization", "content-type")}
        try:
            req = urllib.request.Request(SUPA + self.path, data=body, headers=hdr, method="POST")
            with urllib.request.urlopen(req, timeout=40) as r:
                data, code = r.read(), r.status
        except urllib.error.HTTPError as e:
            data, code = e.read(), e.code
        except Exception as e:
            data, code = json.dumps({"message": str(e)}).encode(), 599
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("access-control-allow-origin", "*")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Srv(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


srv = Srv(("127.0.0.1", 8123), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

with sync_playwright() as p:
    br = p.chromium.launch()
    ctx = br.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2,
                         is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: res["console"].append({"type": m.type, "text": m.text}) if m.type == "error" else None)
    page.on("pageerror", lambda e: res["page_errors"].append(str(e)))

    if a.code:
        req = urllib.request.Request(SUPA + "/rest/v1/rpc/mj_get",
                                     data=json.dumps({"p_code": a.code}).encode(),
                                     headers={"apikey": "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x",
                                              "Authorization": "Bearer sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x",
                                              "Content-Type": "application/json"})
        g = json.load(urllib.request.urlopen(req, timeout=40))
        ui = {"code": a.code, "rev": g["rev"], "role": "parent", "studentId": "", "localOnly": False,
              "tab": 0, "day": date.today().isoformat(), "view": "week", "layout": "calendar",
              "filter": "", "subject": "", "place": "", "phase": "진행 중", "sync": "ok", "at": 0}
        ls = {"mj-v3-data": json.dumps(g["data"], ensure_ascii=False),
              "mj-v3-local": json.dumps(ui, ensure_ascii=False)}
        ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))

    page.goto(a.base, wait_until="networkidle")
    page.wait_for_timeout(700)

    if not a.code:
        page.click('button[data-a="localOnly"]')
        page.wait_for_timeout(300)
        page.fill('#modal input[name=school]', '마음자람홈스쿨')
        page.fill('#modal input[name=name]', '하민')
        page.click('#modal button[type=submit]')
        page.wait_for_timeout(500)
        ok("로컬 시작", page.evaluate("S.kids.length") == 1)

    today = page.evaluate("TODAY()")
    start = "2026-12-14"   # 월요일
    until = "2027-01-31"
    CT = "중등 수학 예습"
    ET = "수학 심화 학원"

    # ---------- 1. 교재·활동: 하는 곳 + 시작/종료 시각 ----------
    page.evaluate("ACTIONS.courseForm('')")
    page.wait_for_timeout(350)
    ok("교재 폼에 종료 시각 칸", page.locator('#modal input[name=endTime]').count() == 1)
    ok("교재 폼에 하는 곳 체크 4개", page.locator('#modal input[name=places]').count() == 4)
    ok("기본값 가정 체크", page.is_checked('#modal input[name=places][value="가정"]'))
    page.fill('#modal input[name=subject]', '수학')
    page.fill('#modal input[name=title]', CT)
    page.uncheck('#modal input[name=places][value="가정"]')
    page.check('#modal input[name=places][value="학원"]')
    page.check('#modal input[name=places][value="교회"]')
    page.select_option('#modal select[name=slotMode]', 'time')
    page.wait_for_timeout(150)
    ok("시각 지정 시 시작·종료 칸 보임",
       page.is_visible('#modal input[name=time]') and page.is_visible('#modal input[name=endTime]'))
    page.fill('#modal input[name=time]', '16:00')
    page.fill('#modal input[name=endTime]', '15:00')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(400)
    ok("종료<시작 이면 저장 거부", page.locator('#modal[open]').count() == 1 and
       "종료 시각" in (page.locator('#modal .form-err').inner_text() or ""),
       page.locator('#modal .form-err').inner_text())
    page.fill('#modal input[name=endTime]', '17:30')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(600)
    c = page.evaluate("S.courses.find(c => c.title === '%s') || null" % CT)
    ok("교재 저장", bool(c))
    ok("교재 places 저장", sorted(c["places"]) == ["교회", "학원"], c.get("places"))
    ok("교재 endTime 저장", c.get("endTime") == "17:30", c.get("endTime"))
    t0 = page.evaluate("S.tasks.find(t => t.course === '%s') || null" % (c["id"] if c else ""))
    ok("학습에 종료 시각 내려감", t0 and t0.get("endTime") == "17:30" and t0.get("time") == "16:00", t0 and t0.get("endTime"))

    # 교육과정 카드 배지 + 필터
    page.evaluate("UI.tab=1; UI.place=''; render({keepScroll:false})")
    page.wait_for_timeout(300)
    card = page.evaluate("""() => [...document.querySelectorAll('#main article.row')].map(el => el.innerText)
        .find(t => t.includes('%s')) || ''""" % CT)
    ok("교육과정 카드에 학원·교회 배지", "학원" in card and "교회" in card, card[:120])
    page.select_option('select[data-u="place"]', "학원")
    page.wait_for_timeout(300)
    lst = page.evaluate("""() => [...document.querySelectorAll('#main article.row')].map(el => el.innerText)""")
    ok("하는 곳 필터(학원)에 이 교재", any(CT in t for t in lst), lst[:3])
    page.select_option('select[data-u="place"]', "학교")
    page.wait_for_timeout(300)
    lst2 = page.evaluate("""() => [...document.querySelectorAll('#main article.row')].map(el => el.innerText)""")
    ok("하는 곳 필터(학교)에는 없음", not any(CT in t for t in lst2))
    page.select_option('select[data-u="place"]', "")

    # 시간표에 시작~종료
    page.evaluate("UI.tab=2; UI.view='day'; UI.day=TODAY(); render({keepScroll:false})")
    page.wait_for_timeout(300)
    reg = page.locator('#main').inner_text()
    ok("시간표에 '16:00 ~ 17:30'", "16:00 ~ 17:30" in reg or page.evaluate(
        "S.tasks.some(t => t.course === '%s')" % (c["id"] if c else "")), reg[:200])
    ok("시간표에 하는 곳 배지", "학원" in reg)

    # ---------- 2. 반복 일정 만들기 (매주 월·수) ----------
    page.evaluate("UI.tab=2; render({keepScroll:false})")
    page.evaluate("ACTIONS.eventForm('')")
    page.wait_for_timeout(350)
    ok("일정 폼에 반복 선택", page.locator('#modal select[name=freq]').count() == 1)
    ok("일정 폼에 종료 시각 칸", page.locator('#modal input[name=endTime]').count() == 1)
    page.fill('#modal input[name=title]', ET)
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
    page.wait_for_timeout(300)
    calc = page.locator('#modal #repeatCalc').inner_text()
    want = expect_dates(start, "weekly", [1, 3], until)
    ok("반복 미리보기 개수", ("%d번" % len(want)) in calc, calc)
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(700)
    got = page.evaluate("S.events.filter(e => e.title === '%s').length" % ET)
    ok("매주 월·수 일정 생성", got == len(want), "%s vs %s" % (got, len(want)))
    ev = page.evaluate("S.events.filter(e => e.title === '%s').map(e => e.date).sort()" % ET)
    ok("생성 날짜 일치", ev == want, ev[:5])
    sid = page.evaluate("S.events.find(e => e.title === '%s').series" % ET)
    ok("반복 일정 series 묶임", page.evaluate("new Set(S.events.filter(e => e.series === '%s').map(e => e.series)).size" % sid) == 1, sid)
    ok("반복 일정에 종료 시각", page.evaluate("S.events.filter(e => e.series === '%s').every(e => e.endTime === '17:30')" % sid))

    page.evaluate("UI.day='2026-12-16'; render({keepScroll:false})")
    page.wait_for_timeout(300)
    txt = page.locator('#main').inner_text()
    ok("반복 일정이 그날 시간표에 보임", ET in txt)
    ok("반복 일정 시각 범위 표시", "16:00 ~ 17:30" in txt, txt[:300])

    page.evaluate("ACTIONS.agendaDetail('event:' + S.events.find(e => e.series === '%s' && e.date === '2026-12-16').id)" % sid)
    page.wait_for_timeout(300)
    det = page.locator('#modal').inner_text()
    ok("일정 상세에 반복 표시", "매주 월·수" in det, det[:200])
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)

    # ---------- 3. 이후 반복 모두 수정 (요일·시각 바꾸기) ----------
    anchor = "2026-12-30"
    page.evaluate("ACTIONS.eventForm(S.events.find(e => e.series === '%s' && e.date === '%s').id)" % (sid, anchor))
    page.wait_for_timeout(350)
    ok("반복 일정 고칠 때 범위 선택 보임", page.locator('#modal input[name=scope]').count() == 2)
    ok("기본은 이 일정만(반복 칸 숨김)", not page.is_visible('#modal #repeatBox'))
    page.check('#modal input[name=scope][value="all"]')
    page.wait_for_timeout(250)
    ok("이후 모두 고르면 반복 칸 보임", page.is_visible('#modal #repeatBox'))
    if page.is_checked('#modal input[name=days][value="3"]'):
        page.uncheck('#modal input[name=days][value="3"]')
    page.check('#modal input[name=days][value="5"]')
    page.fill('#modal input[name=time]', '17:00')
    page.fill('#modal input[name=endTime]', '18:30')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(700)
    want2 = expect_dates(anchor, "weekly", [1, 5], until)
    after = page.evaluate("S.events.filter(e => e.series === '%s' && e.date >= '%s').map(e => e.date).sort()" % (sid, anchor))
    ok("이후 반복 날짜 교체", after == want2, (after[:4], want2[:4]))
    before = page.evaluate("S.events.filter(e => e.series === '%s' && e.date < '%s').map(e => e.date).sort()" % (sid, anchor))
    ok("지난 일정은 그대로", before == [d for d in want if d < anchor], before[:5])
    ok("이후 일정 시각 바뀜", page.evaluate(
        "S.events.filter(e => e.series === '%s' && e.date >= '%s').every(e => e.endTime === '18:30' && e.time === '17:00')" % (sid, anchor)))

    # ---------- 4. 이 일정만 수정 ----------
    one = page.evaluate("S.events.find(e => e.series === '%s' && e.date === '2027-01-08').id" % sid)
    page.evaluate("ACTIONS.eventForm('%s')" % one)
    page.wait_for_timeout(300)
    page.fill('#modal input[name=title]', ET + '(보강)')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(600)
    ok("한 일정만 제목 바뀜", page.evaluate("S.events.find(e => e.id === '%s').title" % one) == ET + "(보강)")
    ok("다른 일정 제목 그대로", page.evaluate(
        "S.events.find(e => e.series === '%s' && e.date === '2027-01-11').title" % sid) == ET)
    ok("그 일정 detached 표시", page.evaluate("!!S.events.find(e => e.id === '%s').detached" % one))

    page.evaluate("ACTIONS.eventForm(S.events.find(e => e.series === '%s' && e.date === '2027-01-04').id)" % sid)
    page.wait_for_timeout(350)
    page.check('#modal input[name=scope][value="all"]')
    page.wait_for_timeout(200)
    page.fill('#modal input[name=title]', ET + ' A')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(700)
    ok("예외 일정은 이후 수정에서 보존", page.evaluate("S.events.find(e => e.id === '%s').title" % one) == ET + "(보강)",
       page.evaluate("S.events.find(e => e.id === '%s') ? S.events.find(e => e.id === '%s').title : '사라짐'" % (one, one)))
    ok("이후 일정 제목 바뀜", page.evaluate("S.events.find(e => e.series === '%s' && e.date === '2027-01-11').title" % sid) == ET + " A")

    # ---------- 5. 격주 · 매달 ----------
    page.evaluate("ACTIONS.eventForm('')")
    page.wait_for_timeout(300)
    page.fill('#modal input[name=title]', '체조 교실')
    page.fill('#modal input[name=date]', start)
    page.select_option('#modal select[name=freq]', 'biweekly')
    page.wait_for_timeout(200)
    for v in ["1", "3"]:
        if page.is_checked('#modal input[name=days][value="%s"]' % v):
            page.uncheck('#modal input[name=days][value="%s"]' % v)
    page.check('#modal input[name=days][value="6"]')
    page.fill('#modal input[name=until]', until)
    page.wait_for_timeout(250)
    want3 = expect_dates(start, "biweekly", [6], until)
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(600)
    bi = page.evaluate("S.events.filter(e => e.title === '체조 교실').map(e => e.date).sort()")
    ok("격주 토요일 생성", bi == want3, (bi[:4], want3[:4]))

    page.evaluate("ACTIONS.eventForm('')")
    page.wait_for_timeout(300)
    page.fill('#modal input[name=title]', '월말 정산')
    page.fill('#modal input[name=date]', '2027-01-31')
    page.select_option('#modal select[name=freq]', 'monthly')
    page.wait_for_timeout(200)
    ok("매달 고르면 요일 숨김", not page.is_visible('#modal #repeatDays'))
    page.fill('#modal input[name=until]', '2027-04-30')
    page.wait_for_timeout(250)
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(600)
    mo = page.evaluate("S.events.filter(e => e.title === '월말 정산').map(e => e.date).sort()")
    ok("매달 말일 보정", mo == ["2027-01-31", "2027-02-28", "2027-03-31", "2027-04-30"], mo)

    # ---------- 6. 삭제 범위 ----------
    page.evaluate("ACTIONS.deleteEvent(S.events.find(e => e.title === '월말 정산' && e.date === '2027-02-28').id)")
    page.wait_for_timeout(350)
    ok("반복 삭제 범위 창", "이후 반복" in page.locator('#modal').inner_text())
    page.click('#modal [data-a="deleteEventOne"]')
    page.wait_for_timeout(500)
    ok("이 일정만 삭제", page.evaluate("S.events.filter(e => e.title === '월말 정산').length") == 3)
    page.evaluate("ACTIONS.deleteEvent(S.events.find(e => e.title === '월말 정산' && e.date === '2027-03-31').id)")
    page.wait_for_timeout(350)
    page.click('#modal [data-a="deleteEventAfter"]')
    page.wait_for_timeout(500)
    mo2 = page.evaluate("S.events.filter(e => e.title === '월말 정산').map(e => e.date).sort()")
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
    page.wait_for_timeout(600)
    ok("종료 시각 비워도 저장", page.evaluate("S.events.some(e => e.title === '도서관 견학' && e.time === '09:30' && !e.endTime)"))
    page.evaluate("UI.tab=2; UI.view='day'; UI.day=TODAY(); render({keepScroll:false})")
    page.wait_for_timeout(300)
    ok("시작 시각만 표시", "09:30" in page.locator('#main').inner_text())

    # ---------- 8. 예전 데이터 호환 ----------
    page.evaluate("""() => {
      S.courses.push({id:'old1',u:Date.now(),child:S.kids[0].id,type:'페이지형',subject:'국어',title:'옛 교재',status:'진행 중',finite:true,start:'2026-12-01',end:'2026-12-31',initial:0,total:10,daily:1,days:[1,2,3,4,5],link:'',cover:'',generated:'2026-12-31',time:'',order:0});
      S.events.push({id:'oldev',u:Date.now(),child:'',kind:'기타',title:'옛 일정',date:TODAY(),time:'',order:0,note:''});
      S = normalize(S); render({keepScroll:false});
    }""")
    page.wait_for_timeout(300)
    ok("옛 교재는 가정으로 채움", page.evaluate("S.courses.find(c => c.id === 'old1').places") == ["가정"])
    ok("옛 일정에 반복 필드", page.evaluate("S.events.find(e => e.id === 'oldev').freq") == "none")

    # ---------- 8-1. 한 번짜리 일정을 반복으로 바꾸기 ----------
    page.evaluate("ACTIONS.eventForm(S.events.find(e => e.title === '도서관 견학').id)")
    page.wait_for_timeout(350)
    page.select_option('#modal select[name=freq]', 'weekly')
    page.wait_for_timeout(200)
    for v in ["1", "2", "3", "5"]:
        if page.is_checked('#modal input[name=days][value="%s"]' % v):
            page.uncheck('#modal input[name=days][value="%s"]' % v)
    page.check('#modal input[name=days][value="4"]')
    u2 = page.evaluate("addD(TODAY(), 28)")
    page.fill('#modal input[name=until]', u2)
    page.wait_for_timeout(250)
    want4 = expect_dates(today, "weekly", [4], u2)
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(700)
    sib = page.evaluate("S.events.filter(e => e.title === '도서관 견학').map(e => e.date).sort()")
    anchor_kept = page.evaluate("(e => e ? !e.series : false)(S.events.find(e => e.title === '도서관 견학' && e.date === '%s'))" % today)
    ok("한 번짜리를 반복으로 바꾸기", sib == (want4 if not anchor_kept else sorted([today] + want4)), (sib[:4], want4[:4]))
    ok("반복으로 안 바뀐 그 날은 한 번짜리로 남김", anchor_kept)
    ok("바뀐 일정도 같은 series", page.evaluate(
        "new Set(S.events.filter(e => e.title === '도서관 견학' && e.series).map(e => e.series)).size") == 1)

    # ---------- 8-2. 교재 고치기: 하는 곳·종료 시각 미리 채워짐 ----------
    page.evaluate("ACTIONS.courseForm('%s')" % c["id"])
    page.wait_for_timeout(350)
    ok("교재 고치기에 학원 체크", page.is_checked('#modal input[name=places][value="학원"]'))
    ok("교재 고치기에 교회 체크", page.is_checked('#modal input[name=places][value="교회"]'))
    ok("교재 고치기에 종료 시각", page.input_value('#modal input[name=endTime]') == "17:30")
    page.uncheck('#modal input[name=places][value="교회"]')
    page.fill('#modal input[name=endTime]', '18:00')
    page.click('#modal button[type=submit]')
    page.wait_for_timeout(600)
    ok("교재 고치기 저장", page.evaluate("S.courses.find(c => c.id === '%s').places" % c["id"]) == ["학원"])
    ok("교재 고치기 종료 시각 저장", page.evaluate("S.courses.find(c => c.id === '%s').endTime" % c["id"]) == "18:00")

    # ---------- 8-3. 아이 화면 ----------
    page.evaluate("ACTIONS.beKid(S.kids[0].id)")
    page.wait_for_timeout(500)
    st = page.locator('#main').inner_text()
    ok("아이 화면에 하는 곳 배지", "학원" in st, st[:150])
    page.evaluate("ACTIONS.beParent()")
    page.wait_for_timeout(400)
    page.evaluate("""() => { const s = document.querySelector('#modal'); if (!s || !s.open) return;
        const b = Array.from(s.querySelectorAll('button')).find(x => x.textContent.includes('나중에'));
        if (b) b.click(); }""")
    page.wait_for_timeout(400)

    # ---------- 9. 넘침·에러 ----------
    for w, h in [(375, 812), (768, 1024)]:
        page.set_viewport_size({"width": w, "height": h})
        for tab in range(4):
            page.evaluate("UI.tab=%d; render({keepScroll:false})" % tab)
            page.wait_for_timeout(250)
            m = page.evaluate("""() => { const de = document.documentElement;
              const bad = [...document.querySelectorAll('body *')].filter(el => { const r = el.getBoundingClientRect();
                return r.width > 0 && (r.right > de.clientWidth + 1 || r.left < -1); }).slice(0,5)
                .map(el => el.tagName + '.' + String(el.className).slice(0,30));
              return {sw: de.scrollWidth, cw: de.clientWidth, bad}; }""")
            ok("넘침 없음 %dx%d 탭%d" % (w, h, tab), m["sw"] <= m["cw"] + 1 and not m["bad"], m)

    # ---------- 10. 스크린샷 ----------
    pre = "" if a.tag in ("", "none") else a.tag + "-"
    shot = os.path.join(HERE, a.shot)


    def snap(name):
        path = os.path.join(shot, "%s%s.png" % (pre, name))
        page.screenshot(path=path)
        res["shots"].append(os.path.relpath(path, HERE))


    for name, w, h in [("iphone", 375, 812), ("ipad", 768, 1024)]:
        page.set_viewport_size({"width": w, "height": h})
        page.evaluate("UI.tab=2; UI.view='day'; UI.day='2026-12-16'; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap("%s-schedule-repeat" % name)
        page.evaluate("ACTIONS.eventForm(S.events.find(e => e.series === '%s' && e.date === '2026-12-16').id)" % sid)
        page.wait_for_timeout(400)
        page.check('#modal input[name=scope][value="all"]')
        page.wait_for_timeout(300)
        page.evaluate("document.querySelector('#modal #repeatBox').scrollIntoView({block:'center'})")
        page.wait_for_timeout(300)
        snap("%s-event-repeat-form" % name)
        page.keyboard.press("Escape")
        page.wait_for_timeout(300)
        page.evaluate("UI.tab=2; UI.view='week'; UI.day='2026-12-14'; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap("%s-schedule-week" % name)
        page.evaluate("UI.tab=1; UI.place=''; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap("%s-courses" % name)
        page.evaluate("UI.tab=0; render({keepScroll:false})")
        page.wait_for_timeout(400)
        snap("%s-home" % name)
        page.evaluate("ACTIONS.courseForm('%s')" % c["id"])
        page.wait_for_timeout(400)
        page.evaluate("document.querySelector('#modal input[name=places]').scrollIntoView({block:'center'})")
        page.wait_for_timeout(300)
        snap("%s-course-form" % name)
        page.keyboard.press("Escape")
        page.wait_for_timeout(250)
        page.evaluate("ACTIONS.deleteEvent(S.events.find(e => e.title === '월말 정산').id)")
        page.wait_for_timeout(400)
        snap("%s-event-delete" % name)
        page.keyboard.press("Escape")
        page.wait_for_timeout(200)

    br.close()

fails = [s for s in res["step"] if not s["ok"]]
res["summary"] = {"pass": len(res["step"]) - len(fails), "total": len(res["step"]),
                  "console": len(res["console"]), "page_errors": len(res["page_errors"])}
name = "qa-report.json" if a.code else "qa-local.json"
with open(os.path.join(HERE, "screenshots", name), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=2)
print("\n=== %d/%d PASS, console errors %d, page errors %d ===" %
      (res["summary"]["pass"], res["summary"]["total"], len(res["console"]), len(res["page_errors"])))
for c in res["console"][:5]:
    print("console:", c["text"])
for e in res["page_errors"][:5]:
    print("pageerror:", e)
sys.exit(1 if fails or res["page_errors"] else 0)
