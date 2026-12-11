"""마음자람홈스쿨 확인용 데모 가족 데이터를 Supabase에 넣는다.
실제 사용자 가족과 섞이지 않도록 MJ-DEMO-2026 코드를 쓴다."""
import json, urllib.request, time, datetime as dt

K = "sb_publishable_1snNCEs1KBLpdw14axVf1A_Jt8DvC8x"
URL = "https://nwvnwhucnfjuplectnij.supabase.co"  # placeholder
URL = "https://nwvnwhucpfjuplectnij.supabase.co/rest/v1/rpc/"
CODE = "MJ-DEMO-2026"
NOW = dt.date(2026, 12, 11)


def rpc(fn, body):
    req = urllib.request.Request(URL + fn, data=json.dumps(body).encode(),
                                 headers={"apikey": K, "Authorization": "Bearer " + K, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


def d(s):
    return dt.date.fromisoformat(s)


def add(s, n):
    return (d(s) + dt.timedelta(days=n)).isoformat()


def uid(p):
    return f"{p}{int(time.time()*1000)%1000000}{len(p)}"


MS = int(time.time() * 1000)
kids = [
    {"id": "kid-hamin", "u": MS, "name": "하민", "grade": "초등 6학년", "photo": ""},
    {"id": "kid-jiwoo", "u": MS, "name": "지우", "grade": "초등 4학년", "photo": ""},
]
courses, tasks = [], []


def weekdays(a, b):
    x, y = d(a), d(b)
    out = []
    while x <= y:
        if x.weekday() < 5:
            out.append(x.isoformat())
        x += dt.timedelta(days=1)
    return out


def make_course(cid, kid, subject, typ, title, start, end, total, initial=0, unit_days=None, done_until=None, today_state="todo"):
    days = weekdays(start, end)
    left = total - initial
    plan = []
    for i, day in enumerate(days):
        q = -(-left // (len(days) - i))
        if q <= 0:
            continue
        plan.append((day, q))
        left -= q
        if left <= 0:
            break
    courses.append({
        "id": cid, "u": MS, "child": kid, "type": typ, "subject": subject, "title": title,
        "status": "진행 중", "finite": True, "start": start, "end": end, "initial": initial,
        "total": total, "daily": 1, "days": [1, 2, 3, 4, 5], "link": "", "cover": "",
        "generated": end, "time": "", "order": 0,
    })
    for day, q in plan:
        st, actual, finished = "todo", 0, ""
        if done_until and day <= done_until:
            st, actual, finished = "done", q, day
        if day == NOW.isoformat():
            if today_state == "done":
                st, actual, finished = "done", q, day
            elif today_state == "partial":
                st, actual, finished = "partial", max(1, q - 1), day
        tasks.append({
            "id": f"t-{cid}-{day}", "u": MS, "course": cid, "child": kid, "date": day, "qty": q,
            "actual": actual, "status": st, "time": "", "order": 0, "label": "", "photo": "",
            "started": 0, "finished": finished,
        })


make_course("c-korean", "kid-hamin", "국어", "페이지형", "초등 국어 6-2 읽기", "2026-12-07", "2027-01-15", 120, 0, done_until="2026-12-10", today_state="partial")
make_course("c-math", "kid-hamin", "수학", "단원형", "중학교 수학 1-1 예습", "2026-12-01", "2027-01-30", 24, 4, done_until="2026-12-10")
make_course("c-english", "kid-jiwoo", "영어", "강의형", "파닉스 강의 40강", "2026-11-30", "2026-12-31", 40, 10, done_until="2026-12-10", today_state="done")
make_course("c-reading", "kid-jiwoo", "독서", "횟수형", "『마당을 나온 암탉』 함께 읽기", "2026-12-01", "2026-12-30", 20, 6, done_until="2026-12-09")

# 목표일 없는 반복 학습 (자유형)
courses.append({
    "id": "c-journal", "u": MS, "child": "kid-hamin", "type": "자유형", "subject": "글쓰기",
    "title": "아침 생각 노트 한 쪽", "status": "진행 중", "finite": False, "start": "2026-12-01", "end": "",
    "initial": 0, "total": 0, "daily": 1, "days": [1, 3, 5], "link": "", "cover": "",
    "generated": "2026-12-31", "time": "", "order": 0,
})
for day in weekdays("2026-12-01", "2026-12-31"):
    if d(day).weekday() in (0, 2, 4):
        st, finished = ("done", day) if day < NOW.isoformat() else ("todo", "")
        tasks.append({"id": f"t-journal-{day}", "u": MS, "course": "c-journal", "child": "kid-hamin", "date": day,
                      "qty": 1, "actual": 1 if st == "done" else 0, "status": st, "time": "08:30", "order": 0,
                      "label": "", "photo": "", "started": 0, "finished": finished})

events = [
    {"id": "e1", "u": MS, "child": "", "kind": "가족 수업", "title": "가족 독서 토론", "date": "2026-12-11", "time": "19:00", "order": 0, "note": "『마당을 나온 암탉』 3장까지"},
    {"id": "e2", "u": MS, "child": "kid-hamin", "kind": "학원", "title": "수학 학원", "date": "2026-12-11", "time": "16:30", "order": 0, "note": ""},
    {"id": "e3", "u": MS, "child": "kid-jiwoo", "kind": "운동", "title": "수영", "date": "2026-12-12", "time": "10:00", "order": 0, "note": ""},
    {"id": "e4", "u": MS, "child": "", "kind": "체험학습", "title": "나주 도서관 견학", "date": "2026-12-17", "time": "09:30", "order": 0, "note": "도시락 준비"},
    {"id": "e5", "u": MS, "child": "", "kind": "가족 수업", "title": "주말 가족 회의", "date": "2026-12-13", "time": "20:00", "order": 0, "note": "다음 주 계획 세우기"},
]
notes = [
    {"id": "n1", "u": MS, "child": "kid-hamin", "kind": "독서", "title": "『몽실언니』를 읽고",
     "date": "2026-12-09", "text": "몽실이가 힘든 일을 겪어도 동생을 챙기는 장면이 오래 남았다고 이야기했어요. 인물의 마음을 자기 말로 정리해 보는 연습이 잘 되고 있어요.",
     "photo": "", "author": "parent"},
    {"id": "n2", "u": MS, "child": "kid-jiwoo", "kind": "체험학습", "title": "빛가람동 텃밭 관찰",
     "date": "2026-12-06", "text": "겨울에도 자라는 채소를 보고 직접 이름을 적어 왔어요. 관찰한 것을 그림으로 남기는 걸 좋아해요.",
     "photo": "", "author": "parent"},
    {"id": "n3", "u": MS, "child": "kid-hamin", "kind": "프로젝트", "title": "우리 동네 기록 프로젝트 1단계",
     "date": "2026-12-04", "text": "동네에서 오래된 가게 세 곳을 정해 인터뷰 질문을 만들었어요.", "photo": "", "author": "student"},
]
requests = [
    {"id": "r1", "u": MS, "child": "kid-hamin", "title": "초등 국어 6-2 읽기", "kind": "채점 요청",
     "text": "3장 요약을 썼는데 잘 정리했는지 봐 주세요.", "date": "2026-12-11", "closed": False, "reply": ""},
    {"id": "r2", "u": MS, "child": "kid-jiwoo", "title": "파닉스 강의 40강", "kind": "질문",
     "text": "th 발음이 어려워요.", "date": "2026-12-10", "closed": True, "reply": "혀끝을 살짝 물고 소리 내 보자. 오늘 저녁에 같이 해 볼게."},
]
breaks = [{"id": "b1", "u": MS, "kind": "휴일", "title": "체험학습", "start": "2026-12-17", "end": "2026-12-17"}]

data = {
    "v": 3, "school": "마음자람홈스쿨", "term": "2026 2학기", "days": [1, 2, 3, 4, 5],
    "kids": kids, "courses": courses, "tasks": tasks, "events": events, "notes": notes,
    "requests": requests, "breaks": breaks, "pin": {"on": False, "hash": ""},
    "tombstones": {}, "stamp": MS,
}
g = rpc("mj_get", {"p_code": CODE})
if g.get("found"):
    r = rpc("mj_put", {"p_code": CODE, "p_data": data, "p_rev": g["rev"], "p_name": data["school"]})
    print("updated", r)
else:
    r = rpc("mj_create", {"p_code": CODE, "p_name": data["school"], "p_data": data})
    print("created", r)
print("courses", len(courses), "tasks", len(tasks))
