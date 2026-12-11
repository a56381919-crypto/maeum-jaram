"""배포된 마음자람홈스쿨을 아이폰(375x812)·아이패드(768x1024)에서 확인한다.
- 주요 화면 스크린샷 저장
- 콘솔 에러/페이지 에러 수집
- 가로 넘침 측정
- 인쇄(PDF) CSS 확인"""
import json, urllib.request, io, os, sys
from playwright.sync_api import sync_playwright

BASE = "https://maeum-jaram.vercel.app/"
CODE = "MJ-DEMO-2026"
K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"
OUT = "screenshots"


def rpc(fn, body):
    req = urllib.request.Request(f"https://nwvnwhucpfjuplectnij.supabase.co/rest/v1/rpc/{fn}",
                                 data=json.dumps(body).encode(),
                                 headers={"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def local_storage(role="parent", tab=0, view="week"):
    g = rpc("mj_get", {"p_code": CODE})
    ui = {"code": CODE, "rev": g["rev"], "role": role, "studentId": "kid-hamin", "localOnly": False,
          "tab": tab, "day": "2026-12-11", "view": view, "layout": "calendar",
          "filter": "", "subject": "", "phase": "진행 중", "week": "2026-12-07", "sync": "ok", "at": 0}
    return {"mj-v3-data": json.dumps(g["data"], ensure_ascii=False),
            "mj-v3-local": json.dumps(ui, ensure_ascii=False)}


def run():
    os.makedirs(OUT, exist_ok=True)
    report = {"viewports": {}, "console_errors": [], "page_errors": [], "overflow": []}
    with sync_playwright() as p:
        browsers = {"chromium": p.chromium.launch()}
        devices = [
            ("iphone", {"viewport": {"width": 375, "height": 812}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}),
            ("ipad", {"viewport": {"width": 768, "height": 1024}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}),
        ]
        for engine, browser in browsers.items():
          for dname, view in devices:
            name = dname if engine == "chromium" else f"{dname}-{engine}"
            ctx = browser.new_context(**view)
            ls = local_storage()
            ctx.add_init_script("(ls => { for (const k in ls) localStorage.setItem(k, ls[k]); })(%s)" % json.dumps(ls))
            page = ctx.new_page()
            page.on("console", lambda m: report["console_errors"].append({"vp": name, "type": m.type, "text": m.text}) if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: report["page_errors"].append({"vp": name, "error": str(e)}))
            page.goto(BASE, wait_until="networkidle")
            page.wait_for_timeout(700)
            shots = {}
            # 홈
            page.screenshot(path=f"{OUT}/{name}-home.png", full_page=False)
            shots["home"] = True
            # 교육과정
            page.click('nav button[data-id="1"]')
            page.wait_for_timeout(400)
            page.screenshot(path=f"{OUT}/{name}-courses.png", full_page=False)
            # 시간표 주간
            page.click('nav button[data-id="2"]')
            page.wait_for_timeout(400)
            page.screenshot(path=f"{OUT}/{name}-schedule-week.png", full_page=False)
            # 시간표 월간
            page.click('button[data-a="view"][data-id="month"]')
            page.wait_for_timeout(400)
            page.screenshot(path=f"{OUT}/{name}-schedule-month.png", full_page=False)
            # 성장기록
            page.click('nav button[data-id="3"]')
            page.wait_for_timeout(400)
            page.screenshot(path=f"{OUT}/{name}-growth.png", full_page=False)
            # 설정 화면
            page.evaluate("ACTIONS.settings()")
            page.wait_for_timeout(500)
            page.screenshot(path=f"{OUT}/{name}-settings.png")
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
            # 아이 화면
            page.evaluate("ACTIONS.beKid('kid-hamin')")
            page.wait_for_timeout(500)
            page.screenshot(path=f"{OUT}/{name}-student-home.png")
            # 일간 시간표
            page.click('nav button[data-id="2"]')
            page.wait_for_timeout(300)
            page.click('button[data-a="view"][data-id="day"]')
            page.wait_for_timeout(400)
            page.screenshot(path=f"{OUT}/{name}-schedule-day.png")
            check_pin = page.evaluate("UI.role")
            page.evaluate("ACTIONS.beParent()")
            page.wait_for_timeout(300)
            # 인쇄 화면 (PDF)
            page.evaluate("buildPrintView()")
            page.emulate_media(media="print")
            page.pdf(path=f"{OUT}/{name}-growth-print.pdf", format="A4", print_background=True)
            page.emulate_media(media="screen")
            # 넘침 측정 (모든 주요 화면)
            overflow = []
            for tab in range(4):
                page.evaluate(f"UI.tab={tab}; render({{keepScroll:false}})")
                page.wait_for_timeout(250)
                m = page.evaluate("""() => {
                  const de = document.documentElement;
                  const bad = [...document.querySelectorAll('body *')].filter(el => {
                    const r = el.getBoundingClientRect();
                    return r.width > 0 && (r.right > de.clientWidth + 1 || r.left < -1);
                  }).slice(0, 6).map(el => ({ tag: el.tagName, cls: el.className && String(el.className).slice(0, 40), right: Math.round(el.getBoundingClientRect().right) }));
                  return { sw: de.scrollWidth, cw: de.clientWidth, bad };
                }""")
                if m["sw"] > m["cw"] + 1 or m["bad"]:
                    overflow.append({"vp": name, "tab": tab, **m})
            report["overflow"] += overflow
            # PIN 화면 확인용 한 장
            page.evaluate("UI.tab=3; render({keepScroll:false}); ACTIONS.pinSet('on')")
            page.wait_for_timeout(350)
            page.screenshot(path=f"{OUT}/{name}-pin.png")
            page.keyboard.press("Escape")
            # 콘솔 무결성: 제목/메뉴 확인
            report["viewports"][name] = {"title": page.title(), "overflow": len(overflow)}
            ctx.close()
        # 첫 화면(시작 안내)은 저장된 상태가 없는 새 기기에서
        for engine, browser in browsers.items():
            ctx = browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
            page = ctx.new_page()
            page.goto(BASE, wait_until="networkidle")
            page.wait_for_timeout(500)
            page.screenshot(path=f"{OUT}/onboarding{'' if engine=='chromium' else '-'+engine}.png")
            ctx.close()
        for br in browsers.values():
            br.close()
    with open(f"{OUT}/verify-report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps({"console_errors": report["console_errors"], "page_errors": report["page_errors"],
                      "overflow": report["overflow"], "viewports": report["viewports"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run()
