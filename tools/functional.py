"""마음자람홈스쿨 기능 점검 (Playwright)
배포 URL에서 실제로 눌러 보며 주요 기능이 동작하는지 확인한다."""
import json, urllib.request, sys
from playwright.sync_api import sync_playwright

BASE = "https://maeum-jaram.vercel.app/"
CODE = "MJ-DEMO-2026"
K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"
errors, results = [], []


def rpc(fn, body):
    req = urllib.request.Request(f"https://nwvnwhucpfjuplectnij.supabase.co/rest/v1/rpc/{fn}",
                                 data=json.dumps(body).encode(),
                                 headers={"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def check(name, cond, detail=""):
    results.append({"name": name, "ok": bool(cond), "detail": detail})
    print(("PASS " if cond else "FAIL ") + name + ((" — " + str(detail)) if detail and not cond else ""))


def main():
    g = rpc("mj_get", {"p_code": CODE})
    ui = {"code": CODE, "rev": g["rev"], "role": "parent", "studentId": "", "localOnly": False,
          "tab": 0, "day": "2026-12-11", "view": "week", "layout": "calendar", "filter": "",
          "subject": "", "phase": "진행 중", "week": "2026-12-07", "sync": "ok", "at": 0}
    ls = {"mj-v3-data": json.dumps(g["data"], ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        ctx.add_init_script("(ls=>{for(const k in ls)localStorage.setItem(k,ls[k])})(%s)" % json.dumps(ls))
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(BASE, wait_until="networkidle")
        page.wait_for_timeout(500)

        def sheet_open():
            return page.evaluate("document.querySelector('#modal').open")

        def submit():
            page.click('#modal form [type="submit"]')
            page.wait_for_timeout(600)

        # 1) 교재 추가
        page.click('button[data-a="courseForm"]')
        page.wait_for_timeout(300)
        page.select_option('form[data-form="course"] [name="child"]', "kid-jiwoo")
        page.fill('form[data-form="course"] [name="subject"]', "과학")
        page.fill('form[data-form="course"] [name="title"]', "초등 과학 4-2 실험 노트")
        page.fill('form[data-form="course"] [name="total"]', "40")
        submit()
        page.wait_for_timeout(400)
        n_courses = page.evaluate("S.courses.length")
        sci = page.evaluate("(()=>{const c=S.courses.find(x=>x.title==='초등 과학 4-2 실험 노트');return c?{id:c.id,tasks:S.tasks.filter(t=>t.course===c.id).length,total:c.total}:null})()")
        check("교재 추가", n_courses > 0 and sci and sci["tasks"] > 0, sci)

        # 2) 이날 학습 조정
        tid = page.evaluate("(()=>{const t=S.tasks.find(t=>t.course==='%s'&&t.status==='todo');return t?t.id:''})()" % sci["id"])
        page.evaluate(f"ACTIONS.taskEdit('{tid}')")
        page.wait_for_timeout(300)
        page.fill('form[data-form="task"] [name="qty"]', "3")
        submit()
        qty = page.evaluate(f"S.tasks.find(t=>t.id==='{tid}').qty")
        check("이날 학습 분량 조정", qty == 3, qty)

        # 3) 남은 진도 재배정
        page.evaluate(f"ACTIONS.replan('{sci['id']}')")
        page.wait_for_timeout(400)
        submit()
        page.wait_for_timeout(400)
        replan = page.evaluate("(()=>{const c=S.courses.find(x=>x.title==='초등 과학 4-2 실험 노트');const ts=S.tasks.filter(t=>t.course===c.id);return {sched:ts.reduce((n,t)=>n+t.qty,0), remain:c.total-ts.reduce((n,t)=>n+t.actual,0), dates:new Set(ts.map(t=>t.date)).size===ts.length}})()")
        check("남은 진도 재배정", replan["sched"] == replan["remain"] and replan["dates"], replan)

        # 4) 일정 추가·수정·삭제
        page.evaluate("ACTIONS.eventForm('')")
        page.wait_for_timeout(300)
        page.fill('form[data-form="event"] [name="title"]', "테스트 가족 회의")
        page.fill('form[data-form="event"] [name="date"]', "2026-12-15")
        page.select_option('form[data-form="event"] [name="slotMode"]', "time")
        page.fill('form[data-form="event"] [name="time"]', "19:30")
        submit()
        ev = page.evaluate("(()=>{const e=S.events.find(x=>x.title==='테스트 가족 회의');return e?{id:e.id,time:e.time,date:e.date}:null})()")
        check("일정 추가", ev and ev["time"] == "19:30", ev)
        page.evaluate(f"ACTIONS.eventForm('{ev['id']}')")
        page.wait_for_timeout(300)
        page.fill('form[data-form="event"] [name="title"]', "테스트 가족 회의 (수정)")
        submit()
        check("일정 수정", page.evaluate("!!S.events.find(x=>x.title==='테스트 가족 회의 (수정)')"))
        page.evaluate(f"ACTIONS.deleteEvent('{ev['id']}')")
        page.wait_for_timeout(250)
        page.click('[data-a="confirmOk"]')
        page.wait_for_timeout(300)
        check("일정 삭제", page.evaluate("!S.events.some(x=>x.id==='%s')" % ev["id"]))

        # 5) 휴일 등록
        page.evaluate("ACTIONS.breakForm()")
        page.wait_for_timeout(300)
        page.fill('form[data-form="break"] [name="name"]', "테스트 휴일")
        page.fill('form[data-form="break"] [name="start"]', "2026-12-24")
        page.fill('form[data-form="break"] [name="end"]', "2026-12-25")
        submit()
        check("휴일 등록", page.evaluate("S.breaks.some(b=>b.title==='테스트 휴일')"))

        # 6) 성장기록 남기기·지우기
        page.evaluate("ACTIONS.noteForm('')")
        page.wait_for_timeout(300)
        page.fill('form[data-form="note"] [name="title"]', "테스트 관찰 기록")
        page.fill('form[data-form="note"] [name="text"]', "자동 점검에서 남긴 기록")
        submit()
        note = page.evaluate("(()=>{const n=S.notes.find(x=>x.title==='테스트 관찰 기록');return n?n.id:''})()")
        check("성장기록 남기기", bool(note), note)
        page.evaluate(f"ACTIONS.deleteNote('{note}')")
        page.wait_for_timeout(250)
        page.click('[data-a="confirmOk"]')
        page.wait_for_timeout(300)
        check("성장기록 지우기", page.evaluate("!S.notes.some(n=>n.title==='테스트 관찰 기록')"))

        # 7) 학습 기록(완료) + 인증 사진 없이
        todo = page.evaluate("(()=>{const t=S.tasks.find(t=>t.status==='todo'&&t.date>='2026-12-11');return t?t.id:''})()")
        page.evaluate(f"ACTIONS.record('{todo}')")
        page.wait_for_timeout(300)
        submit()
        rec = page.evaluate(f"(()=>{{const t=S.tasks.find(t=>t.id==='{todo}');return {{status:t.status,actual:t.actual}}}})()")
        check("학습 완료 기록", rec["status"] == "done" and rec["actual"] > 0, rec)

        # 8) 아이로 바꿔 도움 요청 → 부모 답변
        page.evaluate("ACTIONS.beKid('kid-hamin')")
        page.wait_for_timeout(400)
        page.click('button[data-a="request"]')
        page.wait_for_timeout(300)
        page.fill('form[data-form="request"] [name="text"]', "자동 점검 도움 요청")
        submit()
        page.wait_for_timeout(300)
        req = page.evaluate("(()=>{const r=S.requests.find(r=>r.text==='자동 점검 도움 요청');return r?r.id:''})()")
        check("도움 요청 남기기", bool(req), req)
        page.evaluate("ACTIONS.beParent()")
        page.wait_for_timeout(400)
        page.evaluate(f"ACTIONS.replyReq('{req}')")
        page.wait_for_timeout(300)
        page.fill('form[data-form="reply"] [name="reply"]', "자동 점검 답변")
        submit()
        check("도움 요청 답변", page.evaluate(f"(()=>{{const r=S.requests.find(r=>r.id==='{req}');return r.closed&&r.reply==='자동 점검 답변'}})()"))

        # 9) PIN 켜기 → 아이 → 교무실 잠금
        page.evaluate("ACTIONS.pinSet('on')")
        page.wait_for_timeout(300)
        for d in "1234":
            page.click(f'[data-pin="{d}"]')
        page.wait_for_timeout(600)
        on = page.evaluate("S.pin.on")
        check("PIN 켜기", on)
        page.evaluate("ACTIONS.beKid('kid-hamin')")
        page.wait_for_timeout(350)
        page.evaluate("ACTIONS.beParent()")
        page.wait_for_timeout(400)
        locked = sheet_open()
        for d in "9999":
            page.click(f'[data-pin="{d}"]')
        page.wait_for_timeout(500)
        wrong = page.evaluate("document.querySelector('#modal .form-err').textContent")
        check("PIN 틀리면 교무실 못 들어감", locked and "맞지" in wrong, wrong)
        for d in "1234":
            page.click(f'[data-pin="{d}"]')
        page.wait_for_timeout(600)
        check("PIN 맞으면 교무실 들어감", page.evaluate("UI.role==='parent' && !document.querySelector('#modal').open"))

        # 10) 백업 파일
        with page.expect_download() as dl:
            page.evaluate("ACTIONS.backup()")
        d = dl.value
        check("JSON 백업 내려받기", d.suggested_filename.endswith(".json"), d.suggested_filename)

        # 11) 동기화 상태
        page.wait_for_timeout(1200)
        check("서버 동기화", page.evaluate("UI.sync==='ok'"), page.evaluate("UI.sync"))
        b.close()
    check("콘솔 에러 없음", not errors, errors[:3])
    print("\n결과:", sum(1 for r in results if r["ok"]), "/", len(results))
    with open("screenshots/functional-report.json", "w", encoding="utf-8") as f:
        json.dump({"results": results, "console_errors": errors}, f, ensure_ascii=False, indent=2)
    sys.exit(0 if all(r["ok"] for r in results) else 1)


main()
