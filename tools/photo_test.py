"""인증 사진이 사진 보관함(서버)으로 가고, 다른 기기에서 다시 보이는지 확인"""
import json, urllib.request
from playwright.sync_api import sync_playwright

BASE = "https://maeum-jaram.vercel.app/"
CODE = "MJ-DEMO-2026"
K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"
errors = []


def rpc(fn, body):
    req = urllib.request.Request(f"https://nwvnwhucpfjuplectnij.supabase.co/rest/v1/rpc/{fn}",
                                 data=json.dumps(body).encode(),
                                 headers={"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f" — {detail}"))


g = rpc("mj_get", {"p_code": CODE})
ui = {"code": CODE, "rev": g["rev"], "role": "parent", "studentId": "", "localOnly": False,
      "tab": 0, "day": "2026-12-11", "view": "week", "layout": "calendar", "filter": "",
      "subject": "", "phase": "진행 중", "week": "2026-12-07", "sync": "ok", "at": 0}
ls = {"mj-v3-data": json.dumps(g["data"], ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    ctx.add_init_script("(ls=>{for(const k in ls)localStorage.setItem(k,ls[k])})(%s)" % json.dumps(ls))
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(600)
    tid = page.evaluate("(()=>{const t=S.tasks.find(t=>t.status==='todo'&&t.date>='2026-12-11');return t?t.id:''})()")
    page.evaluate(f"ACTIONS.record('{tid}')")
    page.wait_for_timeout(300)
    page.set_input_files('form[data-form="record"] [name="photo"]', "assets/icon-192.png")
    page.click('#modal form [type="submit"]')
    page.wait_for_timeout(2500)
    photo = page.evaluate(f"S.tasks.find(t=>t.id==='{tid}').photo")
    check("사진이 보관함 참조로 저장됨", isinstance(photo, str) and photo.startswith("p:"), str(photo)[:40])
    check("본문 상태가 커지지 않음", page.evaluate("JSON.stringify(S).length") < 200000, page.evaluate("JSON.stringify(S).length"))
    page.wait_for_timeout(1500)
    pid = photo[2:] if isinstance(photo, str) and photo.startswith("p:") else ""
    rows = rpc("mj_photo_get", {"p_code": CODE, "p_ids": [pid]}) if pid else []
    check("서버에 사진 있음", bool(rows) and rows[0]["data"].startswith("data:image/jpeg"), rows)
    # 성장기록 사진으로 한 번 더 (부모 화면에서 바로 보임)
    page.evaluate("ACTIONS.noteForm('')")
    page.wait_for_timeout(300)
    page.fill('form[data-form="note"] [name="title"]', "사진 확인용 기록")
    page.set_input_files('form[data-form="note"] [name="photo"]', "assets/icon-192.png")
    page.click('#modal form [type="submit"]')
    page.wait_for_timeout(2500)
    nphoto = page.evaluate("(()=>{const n=S.notes.find(n=>n.title==='사진 확인용 기록');return n?n.photo:''})()")
    check("기록 사진도 보관함 참조", isinstance(nphoto, str) and nphoto.startswith("p:"), str(nphoto)[:30])
    page.wait_for_timeout(1500)
    # 새 기기에서 보이기
    ctx2 = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    g2 = rpc("mj_get", {"p_code": CODE})
    ls2 = {"mj-v3-data": json.dumps(g2["data"], ensure_ascii=False), "mj-v3-local": json.dumps(ui, ensure_ascii=False)}
    ctx2.add_init_script("(ls=>{for(const k in ls)localStorage.setItem(k,ls[k])})(%s)" % json.dumps(ls2))
    page2 = ctx2.new_page()
    page2.goto(BASE, wait_until="networkidle")
    page2.evaluate("UI.tab=3; render({keepScroll:false})")
    page2.wait_for_timeout(2500)
    src = page2.evaluate("(()=>{const el=document.querySelector('img[data-photo]');return el?el.getAttribute('src'):'none'})()")
    page2.screenshot(path="screenshots/photo-second-device.png", full_page=False)
    check("다른 기기에서 사진이 보임", isinstance(src, str) and src.startswith("data:image"), str(src)[:40])
    b.close()
check("페이지 에러 없음", not errors, errors[:3])
