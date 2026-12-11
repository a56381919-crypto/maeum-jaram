"""아이 기기(새 기기)에서 가족 코드로 들어오는 흐름 점검"""
import json, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://maeum-jaram.vercel.app/"
K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"
errors, out = [], []


def rpc(fn, body):
    req = urllib.request.Request(f"https://nwvnwhucpfjuplectnij.supabase.co/rest/v1/rpc/{fn}",
                                 data=json.dumps(body).encode(),
                                 headers={"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def check(name, cond, detail=""):
    out.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" — {detail}"))


g = rpc("mj_get", {"p_code": "MJ-DEMO-2026"})
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE, wait_until="networkidle")
    check("처음 화면", page.is_visible("text=어떻게 시작할까요?"))
    page.click('button[data-a="joinFamily"]')
    page.wait_for_timeout(300)
    page.fill('form[data-form="joinFamily"] [name="code"]', "MJ-WRNG-0000")
    page.click('#modal form [type="submit"]')
    page.wait_for_timeout(1500)
    err = page.text_content("#modal .form-err") or ""
    check("없는 코드는 안내", "찾지 못했" in err, err)
    page.fill('form[data-form="joinFamily"] [name="code"]', "mj-demo-2026")
    page.click('#modal form [type="submit"]')
    page.wait_for_timeout(1800)
    check("아이 고르기 화면", page.is_visible("text=누구로 들어갈까요?"))
    page.click('button[data-a="beKid"][data-id="kid-jiwoo"]')
    page.wait_for_timeout(800)
    check("자람교실 입장", page.is_visible("text=지우의 오늘"))
    check("아이에게는 관리 버튼 없음", page.evaluate("!document.querySelector('button[data-a=\"courseForm\"]')"))
    page.click('nav button[data-id="2"]')
    page.wait_for_timeout(500)
    check("아이 시간표에 공통 일정 보임", page.evaluate("S.events.some(e=>e.date==='2026-12-11')"))
    print("sync:", page.evaluate("UI.sync"), "code:", page.evaluate("UI.code"))
    b.close()
check("콘솔 에러 없음", not errors, errors[:3])
print(f"\n결과: {sum(1 for _, ok, _ in out if ok)} / {len(out)}")
with open("screenshots/join-report.json", "w", encoding="utf-8") as f:
    json.dump({"results": out, "console_errors": errors}, f, ensure_ascii=False, indent=2)
