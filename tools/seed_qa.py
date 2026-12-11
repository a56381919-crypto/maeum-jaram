"""배포본 점검용 임시 가족(MJ-QA-....)을 Supabase에 넣는다. 점검 뒤 지운다.
사용: python3 tools/seed_qa.py MJ-QA-XXXX
"""
import json, sys, urllib.request, time, datetime as dt

K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"
URL = "https://nwvnwhucpfjuplectnij.supabase.co/rest/v1/rpc/"
CODE = sys.argv[1]
NOW = dt.date.today().isoformat()


def rpc(fn, body):
    req = urllib.request.Request(URL + fn, data=json.dumps(body).encode(),
                                 headers={"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def d(s):
    return dt.date.fromisoformat(s)


def add(s, n):
    return (d(s) + dt.timedelta(days=n)).isoformat()


MS = int(time.time() * 1000)
kids = [
    {"id": "qa-hamin", "u": MS, "name": "하민", "grade": "초등 6학년", "photo": ""},
    {"id": "qa-jiwoo", "u": MS, "name": "지우", "grade": "초등 4학년", "photo": ""},
]
courses, tasks, events = [], [], []


def weekdays(a, b, days=(0, 1, 2, 3, 4)):
    x, y, out = d(a), d(b), []
    while x <= y:
        if x.weekday() in days:
            out.append(x.isoformat())
        x += dt.timedelta(days=1)
    return out


def course(cid, kid, subject, typ, title, start, end, total, places, tm="", etm="", days=(0, 1, 2, 3, 4), done_until=None):
    ds = weekdays(start, end, days)
    left, plan = total, []
    for i, day in enumerate(ds):
        q = -(-left // (len(ds) - i))
        if q <= 0:
            break
        plan.append((day, q))
        left -= q
    courses.append({"id": cid, "u": MS, "child": kid, "type": typ, "subject": subject, "title": title,
                    "status": "진행 중", "finite": True, "start": start, "end": end, "initial": 0,
                    "total": total, "daily": 1, "days": [w + 1 if w < 6 else 0 for w in days], "link": "",
                    "cover": "", "generated": end, "time": tm, "endTime": etm, "order": 0, "places": places})
    for day, q in plan:
        st, actual, fin = "todo", 0, ""
        if done_until and day <= done_until:
            st, actual, fin = "done", q, day
        if day == NOW:
            st, actual, fin = "done", q, day
        tasks.append({"id": "t-%s-%s" % (cid, day), "u": MS, "course": cid, "child": kid, "date": day,
                      "qty": q, "actual": actual, "status": st, "time": tm, "endTime": etm, "order": 0,
                      "label": "", "photo": "", "started": 0, "finished": fin})


def repeat_events(sid, title, kind, child, start, days, until, freq, tm, etm, note=""):
    for i in range((d(until) - d(start)).days + 1):
        x = d(start) + dt.timedelta(days=i)
        js = (x.weekday() + 1) % 7
        if js not in days:
            continue
        if freq == "biweekly":
            w0 = d(start) - dt.timedelta(days=((d(start).weekday() + 1) % 7))
            if round(((x - dt.timedelta(days=js)) - w0).days / 7) % 2:
                continue
        events.append({"id": "e-%s-%s" % (sid, x.isoformat()), "u": MS, "child": child, "kind": kind,
                       "title": title, "date": x.isoformat(), "time": tm, "endTime": etm, "order": 0,
                       "note": note, "series": sid, "freq": freq, "days": days, "until": until})


course("c-korean", "qa-hamin", "국어", "페이지형", "초등 국어 6-2 읽기", add(NOW, -4), add(NOW, 34), 120, ["가정"], done_until=add(NOW, -1))
course("c-math", "qa-hamin", "수학", "단원형", "중학교 수학 1-1 예습", add(NOW, -10), add(NOW, 50), 24, ["학원"], "16:00", "17:30", done_until=add(NOW, -1))
course("c-english", "qa-jiwoo", "영어", "강의형", "파닉스 강의 40강", add(NOW, -11), add(NOW, 20), 40, ["학원", "가정"], "19:00", "19:40", done_until=add(NOW, -1))
course("c-bible", "qa-jiwoo", "성경", "횟수형", "잠언 한 장 쓰기", add(NOW, -7), add(NOW, 24), 15, ["교회", "가정"], "08:30", "09:00", days=(0, 2, 4), done_until=add(NOW, -1))

repeat_events("s-math", "수학 학원", "학원", "qa-hamin", add(NOW, -3), [1, 3], add(NOW, 45), "weekly", "16:00", "17:30")
repeat_events("s-piano", "피아노", "학원", "qa-jiwoo", add(NOW, -2), [6], add(NOW, 45), "biweekly", "10:00", "10:50")
repeat_events("s-talk", "가족 독서 토론", "가족 수업", "", NOW, [5], add(NOW, 40), "weekly", "19:00", "20:00", "『마당을 나온 암탉』 3장까지")
events.append({"id": "e-visit", "u": MS, "child": "", "kind": "체험학습", "title": "나주 도서관 견학",
               "date": add(NOW, 6), "time": "09:30", "endTime": "", "order": 0, "note": "도시락 준비",
               "series": "", "freq": "none", "days": [], "until": ""})

data = {
    "v": 3, "school": "마음자람홈스쿨", "term": "2026 2학기", "days": [1, 2, 3, 4, 5],
    "kids": kids, "courses": courses, "tasks": tasks, "events": events,
    "notes": [{"id": "n1", "u": MS, "child": "qa-hamin", "kind": "독서", "title": "『몽실언니』를 읽고",
               "date": add(NOW, -2), "text": "힘든 일을 겪어도 동생을 챙기는 장면을 오래 기억한다고 했어요.",
               "photo": "", "author": "parent"}],
    "requests": [{"id": "r1", "u": MS, "child": "qa-hamin", "title": "초등 국어 6-2 읽기", "kind": "채점 요청",
                  "text": "3장 요약을 봐 주세요.", "date": NOW, "closed": False, "reply": ""}],
    "breaks": [{"id": "b1", "u": MS, "kind": "휴일", "title": "체험학습", "start": add(NOW, 6), "end": add(NOW, 6)}],
    "pin": {"on": False, "hash": ""}, "tombstones": {}, "stamp": MS,
}
g = rpc("mj_get", {"p_code": CODE})
if g.get("found"):
    print("exists", rpc("mj_put", {"p_code": CODE, "p_data": data, "p_rev": g["rev"], "p_name": data["school"]}))
else:
    print("created", rpc("mj_create", {"p_code": CODE, "p_name": data["school"], "p_data": data}))
print("courses", len(courses), "tasks", len(tasks), "events", len(events), "now", NOW)
