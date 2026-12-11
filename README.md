# 마음자람홈스쿨 (maeum-jaram)

배움이 자라고, 마음이 자라는 우리 집 학교 — 부모(자람교무실)와 아이(자람교실)가
**가족 코드**로 이어져 학습 계획·시간표·성장기록을 함께 쓰는 홈스쿨 웹앱입니다.

- 배포 주소: **https://maeum-jaram.vercel.app**
- 소스: https://github.com/a56381919-crypto/maeum-jaram (main 브랜치에 push하면 Vercel이 자동 배포)
- 데이터: Supabase `hamkke-jindo` 프로젝트 안의 `mj_` 접두사 테이블 (함께챌린지와 완전히 분리)

## 처음 시작하기

**부모 기기(아이패드·아이폰 사파리)**
1. https://maeum-jaram.vercel.app 을 엽니다.
2. `우리 가족 학교 시작하기` → 가정학교 이름, 아이 이름(쉼표 또는 줄바꿈으로 구분)을 적고 `가족 코드 만들기`.
3. `MJ-XXXX-XXXX` 형태의 코드가 나옵니다. `코드 복사` 또는 `카카오톡으로 보내기`로 아이 기기에 전달합니다.
4. 홈 화면에 추가(공유 → 홈 화면에 추가)하면 앱처럼 열립니다.

**아이 기기**
1. 같은 주소를 열고 `가족 코드로 들어가기` → 코드 입력 → 자기 이름을 고릅니다.
2. 이후 아이가 남긴 완료 기록·인증 사진·도움 요청이 부모 기기에, 부모가 내준 계획·답변이 아이 기기에 몇 초 안에 나타납니다.

**PIN 잠금(부모님 비밀번호)**: 새 가족을 만들 때 부모님 PIN 숫자 네 자리를 함께 정합니다. 아이 기기(`가족 코드로 들어가기`로 들어온 기기)는 자람교실에서 시작하고, 자람교무실로 넘어갈 때는 늘 PIN을 물어요. PIN이 아직 없는 예전 가족은 아이 기기에서 "부모님 기기에서 먼저 교무실 비밀번호(PIN)를 설정해야 들어갈 수 있어요"라고 막고, 부모 기기에서는 홈 배너·첫 진입 안내로 PIN을 정하게 합니다. 설정에서는 PIN을 끄지 않고 `PIN 바꾸기`만 둡니다.

## 캐릭터 (마음이 · 자람이)

공식 캐릭터 보드(`attachments/2026-12-11/…jpg`)의 그림을 그대로 써서 포즈별로 분리한 에셋입니다.
`tools/make_characters.py`가 보드에서 포즈마다 잘라 내고 배경(크림색)을 지워 투명 WebP/PNG로 만듭니다.

| 캐릭터 | 몸색 | 새싹 |
| --- | --- | --- |
| 마음이 | 연초록 `#DDECC1` | 잎 없는 작은 새싹 `#A7C97A` |
| 자람이 | 연노랑 `#F8E7A8` | 새싹 끝에 아주 작은 잎 `#A7C97A` |

- 홈(자람교무실·자람교실 히어로, 시작 화면): 마음이+자람이가 함께 — `assets/hero-parent-alpha.webp`, `assets/hero-student-alpha.webp`
- 학습(교육과정 제목 옆, 아이의 오늘의 학습 빈 화면): 연필을 든 자람이 — `assets/pose-write-jarami.webp`
- 독서·성장기록(제목 옆, 배움 이야기 빈 화면): 책을 읽는 두 캐릭터 — `assets/reading-pair.webp`
- 휴식(휴일·방학 배너): 쉬고 있는 마음이(`zZ`) — `assets/pose-rest.webp`
- 브랜드 로고·앱 아이콘(favicon·apple-touch-icon·manifest 1024/512/192): 버터색 바탕에 두 캐릭터 — `assets/icon-*.png`
- 그 밖에 포즈별 원본 에셋(`assets/char-*.webp`, `assets/pose-*.webp`)을 함께 둡니다.

## 기능

- **교육과정**: 페이지형·강의형·단원형·시간형·횟수형·반복형·자유형·프로젝트형 8가지 유형으로 교재를 등록하면, 학습 요일·목표일·휴일·방학을 반영해 하루 분량을 자동 배분합니다. 남은 진도를 `목표일 유지 / 하루 분량 유지 / 직접 정하기`로 다시 나눌 수 있고, 완료한 기록은 그대로 남습니다.
  - 교재·활동마다 **하는 곳**(`가정·학원·교회·학교`, 여러 개 선택)을 정할 수 있고, 교육과정 카드·오늘의 학습·시간표 상세에 배지로 보이며, 교육과정 탭에서 `하는 곳`으로 걸러 볼 수 있습니다.
- **일정 반복**: 일정을 더하거나 고칠 때 `반복 안 함 / 매주 / 격주 / 매달`을 고를 수 있습니다. 매주·격주는 요일을 여러 개(예: 월·수) 고르고 반복 끝나는 날을 정하며, 매달은 같은 날짜(그 달에 없으면 말일)에 생깁니다. 나중에 일정을 고치거나 지울 때 **이 일정만** 할지 **이후 반복 일정 모두** 할지 고를 수 있고, 이후 모두를 고르면 반복 주기·요일·시각까지 바꿀 수 있습니다. 한 번만 고친 일정은 예외로 남아 이후 수정에 덮이지 않습니다.
- **시각 지정**: 배치 방식을 `시각 지정`으로 고르면 시작 시각과 종료 시각을 함께 넣을 수 있고, 시간표·오늘의 학습·일정 목록에 `16:00 ~ 17:30`처럼 보입니다(종료 시각을 비우면 시작 시각만).
- **오늘(홈)**: 오늘의 학습·완료 수·확인 요청, 아이별 진도, 부모님 확인이 필요한 요청, 오늘의 가족 일정.
- **자람교실(아이)**: 오늘의 학습 카드에서 `시작 → 학습 기록(완료/일부 완료) → 인증 사진`, `도움 요청`, 부모님 답변 확인, 하루 인사.
- **시간표**: 일간·주간·월간. 월간 달력은 월~일 요일 머리글과 날짜 칸·일정 점 표시, 휴식일 표시. 주간은 7일 보드(요일을 누르면 그날 자세히).
- **성장기록**: 주간 배움 리포트, 배움 이야기(독서·체험·프로젝트 기록), 교재별 배움 기록 자동 집계. `인쇄 · PDF`로 A4 문서(아이별 요약 · 교재별 표 · 배움 이야기 표)를 만들 수 있습니다.
- **자람책장**: 표지 중심 책장 화면에 `읽는 중 / 읽을 예정 / 완독` 세 칸과 아이별·가족 공용 책장. 제목·저자·출판사·ISBN·전체 쪽수·분야·표지(파일 또는 검색 결과 표지 URL)를 담고, `도서·ISBN 검색`으로 등록 정보를 자동으로 채웁니다. 독서 방식은 `목표일까지 나누기 / 하루 쪽수 / 하루 시간(분) / 하루 장(챕터) / 자유독서` — 계획을 세우면 교육과정에 `독서` 교재 하나(`course.bookId`)와 시간표 학습이 함께 생기고, `읽은 데까지 기록`(마지막 쪽·장)이 진도와 오늘 학습에 바로 이어집니다. 완독·독후활동은 성장기록에 자동으로 남되 책마다 한 번만 남습니다(중복 방지). 부모·아이 홈에 `자람책장` 바로가기 카드가 있습니다.
- **백업**: 설정에서 사진까지 담은 JSON 백업을 내려받고 되살릴 수 있습니다. 기기에도 항상 저장돼 인터넷이 끊겨도 이어 씁니다.

## 구조

```
index.html              화면 뼈대
manifest.json           홈 화면 추가용
assets/styles.css       크림·버터옐로·소프트블루 디자인, 인쇄용 @media print, 나눔스퀘어라운드 @font-face
assets/fonts/           나눔스퀘어라운드 웹폰트(R·B·EB, woff2) — 외부 CDN 없이 앱에서 바로 불러옴
assets/app.js           상태·저장·병합·동기화·공통 도우미·아이콘(SVG)
assets/views.js         홈·교육과정·시간표·성장기록·자람책장·인쇄 화면
assets/forms.js         대화상자·폼·동작(클릭/제출 처리), 자람책장 폼·검색·기록
assets/icon-*.png       앱 아이콘(1024/512/192/32, apple-touch-icon) — 마음이·자람이
assets/hero-*.webp      자람교무실·자람교실 히어로 그림(투명 배경)
assets/char-*.webp      마음이·자람이 기본 자세(투명 배경)
assets/pose-*.webp      연필·책·잠·손 흔들기 포즈(투명 배경)
assets/reading-pair.webp  성장기록·독서 맥락의 책 읽는 두 캐릭터
supabase/mj-schema.sql  테이블·함수 정의(사진 보관함 포함)
api/books.js            도서 검색 프록시(Vercel 서버리스) — Google Books v1 → GData 피드 → Open Library 순서
tools/                  캐릭터 에셋 생성·데이터 시드·화면 점검·기능 점검 스크립트
screenshots/            아이폰 375x812 · 아이패드 768x1024 화면 캡처와 점검 결과
```

## 기기 사이 동기화 방식

- 모든 가족 기록은 `public.mj_families(code, name, data jsonb, rev)` 한 줄에 담깁니다. `data`는 아이·교재·학습·일정·기록·요청·휴일과 삭제 표시(tombstones)를 포함합니다.
- 앱은 `mj_get / mj_rev / mj_put(p_rev) / mj_create` RPC만 씁니다. 테이블은 RLS로 잠겨 있어 **가족 코드를 아는 사람만** 자기 가족 줄을 읽고 쓸 수 있습니다(직접 테이블 접근은 거부됨).
- 저장은 `rev`(버전) 검사를 거칩니다. 두 기기가 동시에 고치면 서버가 충돌을 알려 주고, 앱이 레코드 단위(`u` 타임스탬프)로 합친 뒤 다시 저장합니다. 삭제는 tombstone으로 남겨 다른 기기에서 되살아나지 않습니다.
- 5초마다 `mj_rev`만 확인하고 바뀌었을 때만 전체를 받아오며, 내 변경은 0.7초 디바운스로 올립니다. 오프라인이면 기기에 저장해 두었다가 다시 연결되면 올립니다.
- 사진(인증 사진·표지·프로필)은 `mj_photos`에 따로 보관하고 본문에는 `p:<id>` 참조만 둡니다(`mj_photo_put / mj_photo_get`). 그래서 기록이 쌓여도 동기화 용량이 커지지 않습니다. 사진을 올리지 못하는 상황에서는 예전처럼 본문에 직접 담습니다.

## 점검 기록 (2026-12-11 · 1순위 자람책장)

**도서·ISBN 검색 API 검토(실제 호출로 확인)**

| API | 키 필요 | CORS(브라우저 직접) | 한국 도서 | 결과 |
| --- | --- | --- | --- | --- |
| Google Books API v1 (`googleapis.com/books/v1`) | 없음(키 있으면 한도↑) | 허용 | 좋음 | 키 없이 쓰면 익명 프로젝트 하루 한도에 걸려 `429`가 잦다(개발 환경·배포 서버 모두 경험). `GOOGLE_BOOKS_API_KEY`를 넣으면 안정. |
| Google Books GData 피드 (`books.google.com/books/feeds`) | 없음 | **없음** → 서버 프록시 필요 | 좋음(몽실언니 18~20건, ISBN 정확) | **키 없이 지금 바로 동작하는 주 경로.** 구형이지만 제목·저자·출판사·쪽수·ISBN·volume id(표지)를 준다. |
| Open Library (`openlibrary.org`) | 없음 | 허용 | 거의 없음(몽실언니·한국 ISBN 0건) | 영문·해외 도서 보조용 마지막 단계. |
| 알라딘 TTB / 카카오 책 / 국립중앙도서관 | **키 필요** | 알라딘·카카오는 서버 호출 | 최상 | 키가 없어 이번 단계에서는 연결하지 않음. `ALADIN_TTB_KEY` 환경변수만 넣으면 코드가 자동으로 알라딘을 먼저 쓴다. |

- 그래서 `api/books.js`(Vercel Serverless)를 두고 클라이언트는 `api/books?q=` 한 곳만 부른다. 서버는 알라딘(키 있을 때) → Google v1 → GData → Open Library 순서로 시도하고, 표지가 구글의 `image not available` 자리 그림(1~2KB)이면 지운다(1x 128×170·2x 575×750도 화면에서 걸러 냄). 브라우저가 프록시를 못 쓰는 환경(정적 호스팅 등)에서는 Google v1·Open Library를 직접 부르는 길로 넘어간다.
- 실제 배포본 검색: `몽실언니` 18건·`9788936401092`(ISBN) 1건·`정글북` 20건·`초등 국어` 20건, 표지 이미지 로딩 확인(`screenshots/deploy-books-report.json`).

**구현·검증**

- 데이터: `S.books`(아이 id 또는 `''` 가족 공용) — `normalize()`가 `books` 없는 예전 데이터를 빈 배열로 채우고, 병합(`COLLECTIONS`)에 포함돼 기기 사이에서도 책이 보존된다.
- 연동: 책 하나에 교육과정 하나(`course.bookId`)만 연결하고, `initial = 마지막 쪽 − 이미 기록한 쪽`으로 계산해 학습 기록과 책 진도가 겹쳐 세어지지 않는다. 하루 분량/쪽수 기록은 시간표·오늘의 학습에 그대로 보인다.
- 완독: `finishBookRecord()`가 성장기록(`notes`, 종류 `독서`)에 책마다 한 번만 남긴다(`book.finishNote`). 독후활동도 책마다 한 건(`book.reviewNote`)으로 고쳐 쓰기만 된다.
- 점검: `tools/qa_books.py` **57/57 통과** (부모·아이 홈 바로가기, 책장 3칸·아이별·가족 공용 필터, 검색/ISBN 자동 채우기, 목표일·하루 쪽수 계획 → 교육과정·시간표, 마지막 쪽 기록 → 오늘 학습, 완독·독후활동 성장기록과 중복 방지, 예전 데이터 호환, 병합 보존, 기존 교재·반복 일정·백업 회귀, 아이패드·아이폰 넘침 0). `tools/qa_deploy_books.py` **20/20 통과**(배포본, 실제 검색·표지·완독, 서버에는 쓰지 않음). 회귀: `tools/qa_pin.py` 34/34, `tools/qa_repeat.py` 65/65.
- 화면(375×812·768×1024): `books-shelf-many-iphone.png`·`books-shelf-many-ipad.png`(책 9권 책장), `books-home-parent-iphone.png`·`books-home-parent-ipad.png`, `books-detail-iphone.png`·`books-detail-ipad.png`, `books-search-iphone.png`·`books-search-ipad.png`, `books-plan-iphone.png`, `books-form-iphone.png`, `books-growth-iphone.png`, `deploy-books-*`(배포본 실사용).
- 이번 단계에서는 2~6순위(학습 사용성, 목표 중심 교육과정, 평가·복습, AI 자람교무실, 성장기록 리포트)를 구현하지 않았다. 키가 필요한 한국 도서 API(알라딘·카카오·국립중앙도서관)도 연결하지 않았다.

## 점검 기록 (2026-12-11 · 교무실 잠금 · 배너 축소 · 글씨체)

- **자람교무실 잠금**: 새 가족 만들기(온보딩)에서 부모님 PIN 숫자 네 자리를 받아 바로 설정하고, `가족 코드로 들어가기`로 들어온 기기는 **아이 기기**로 기록해 `UI.device='child'`로 둔다. 아이 기기는 앱을 열 때마다 자람교실에서 시작하고, 자람교무실 전환은 PIN 네 자리를 통과해야만 된다. PIN이 아직 없는 예전 가족은 아이 기기에서 차단 문구로 막고, 부모 기기에서는 홈 배너(늘 보임)와 교무실 첫 진입 안내(기기당 한 번)로 PIN을 정하게 한다. 설정에는 `PIN 바꾸기`만 남기고 끄기 버튼은 없앴다(데이터 구조 `pin:{on,hash}`는 그대로).
- **오늘도 자라는 아이들**: 자람교무실 홈 히어로를 `hero.brand-hero`로 바꿔 세로 높이를 절반 아래로 줄였다(아이폰 267→95px, 아이패드 220→115px). 아이별 진도가 첫 화면에 바로 들어온다.
- **글씨체**: 나눔스퀘어라운드(OFL) R·B·EB를 `assets/fonts/`에 직접 넣고 `@font-face`로 불러온다(외부 CDN 없음 → 아이패드 사파리·오프라인에서도 같은 모양). 제목·버튼·본문 모두 이 글씨체를 쓴다.
- 점검: `tools/qa_deploy.py`(배포본 그대로, 실제 서버에 임시 가족을 만들어 확인 후 데이터 비움) **21/21 통과**, `tools/qa_pin.py`(메모리 가짜 서버로 잠금·배너·글씨체·넘침) **34/34 통과**, `tools/qa_repeat.py --base local` 회귀 **65/65 통과**. 콘솔 에러 0건·페이지 에러 0건·가로 넘침 0px — `screenshots/deploy-report.json`, `screenshots/pin-report.json`
- 화면(배포본, 375×812 · 768×1024): `iphone-home.png`·`ipad-home.png`(줄어든 배너·새 문구·글씨체), `iphone-onboarding-pin.png`·`ipad-onboarding-pin.png`(온보딩 PIN 입력), `iphone-pin.png`·`ipad-pin.png`(아이 기기 PIN 입력), `iphone-pin-blocked.png`·`ipad-pin-blocked.png`(PIN 없이 교무실 차단), `iphone-pin-banner.png`·`iphone-settings-pin.png`(부모 기기 배너·설정), 나머지 탭은 `tools/shots_deploy.py`로 다시 담았다.
- 점검에 쓴 임시 가족(`MJ-DS3Y-3BYP`)은 마지막에 데이터를 모두 비워 두었다(행은 남지만 아이·기록 없음).

## 점검 기록 (2026-12-11 · 반복 일정·종료 시각·하는 곳)

- 배포본(https://maeum-jaram.vercel.app)을 그대로 내려받아 아이폰 375×812·아이패드 768×1024에서 직접 눌러 확인: **64/64 통과**, 콘솔 에러 0건, 페이지 에러 0건, 가로 넘침 0px(모든 탭) — `screenshots/qa-report.json`
- 확인한 것: 매주(월·수)·격주(토)·매달(31일→말일 보정) 생성, 반복 미리보기 개수, `이후 반복 일정 모두`로 요일·시각 일괄 수정(지난 일정은 그대로), `이 일정만` 수정이 이후 수정에 덮이지 않음(`detached`), `이 일정만`/`이후 반복 모두` 삭제와 tombstone, 한 번짜리 일정을 반복으로 바꾸기, 시작·종료 시각 저장과 종료<시작 거부, 종료 시각 비움 처리, 교재 `하는 곳` 저장·배지·필터, 예전 데이터(필드 없음) 호환
- 화면: `screenshots/iphone-*`·`ipad-*`(schedule-repeat, event-repeat-form, event-delete, schedule-week, courses, courses-place-filter, course-form, home)
- 같은 날 **캐릭터 교체**(곰돌이 → 마음이·자람이): 홈(두 캐릭터)·학습(연필 든 자람이)·독서/성장기록(책 읽는 두 캐릭터)·휴식(zZ) 화면과 로고·앱 아이콘에 적용. 배포본에서 콘솔 에러 0건, 가로 넘침 0px — `screenshots/iphone-home.png`, `iphone-student-home.png`, `iphone-courses.png`, `iphone-growth.png`, `iphone-rest-day.png`(아이패드 동일 이름)
- 점검은 `tools/qa_repeat.py`(기능)와 `tools/shots_repeat.py`(화면)로 하며, 임시 가족은 `tools/seed_qa.py`로 만듭니다. 이 환경의 Chromium이 TLS(NSS)를 열지 못해, 배포 URL에서 내려받은 파일의 Supabase 주소만 같은 출처로 돌리고 그 요청을 서버가 실제 Supabase로 전달합니다(앱 코드는 배포본 그대로, 데이터도 실제 서버).

## 점검 기록 (2026-12-11 · 첫 배포)

- 아이폰 375×812, 아이패드 768×1024에서 홈·교육과정·시간표(일/주/월)·성장기록·설정·자람교실 화면 캡처 — `screenshots/`
- 콘솔 에러 0건, 페이지 에러 0건, 가로 넘침 0px (모든 탭) — `screenshots/verify-report.json`
- 기능 점검 18/18 통과 — `screenshots/functional-report.json` (교재 추가, 분량 조정, 재배정, 일정 추가/수정/삭제, 휴일, 성장기록, 학습 완료, 도움 요청·답변, PIN 켜기/오답/정답, 백업, 동기화)
- 아이 기기 가족 코드 입장 7/7 통과 — `screenshots/join-report.json`
- 사진 보관함 업로드·다른 기기 표시 확인 — `screenshots/photo-second-device.png`
- 인쇄 결과 PDF — `screenshots/iphone-growth-print.pdf`, `ipad-growth-print.pdf`

점검 스크립트는 `tools/verify.py`, `tools/functional.py`, `tools/join_test.py`, `tools/photo_test.py`, `tools/qa_repeat.py`, `tools/shots_repeat.py`, `tools/qa_pin.py`, `tools/qa_books.py`, `tools/shots_books.py`, `tools/qa_deploy.py`, `tools/qa_deploy_books.py`, `tools/shots_deploy.py`, `tools/font_check.py`, `tools/measure_hero.py` 이며,
`LD_LIBRARY_PATH=/workspace/.libs-all` 로 실행합니다(이번에는 Chromium 의존 라이브러리를 `/workspace/.libs` 에 받아 같은 방식으로 실행).

## 알아 둘 점

- 가족 코드를 아는 사람은 그 가족 기록을 볼 수 있습니다. 코드는 가족끼리만 나눠 주세요. 코드를 바꾸려면 설정 → 가족 코드에서 새로 만들 수 있습니다(기존 기록은 그대로).
- PIN은 아이의 실수를 막는 잠금입니다(네 자리). 기기를 함께 쓰는 가족 상황을 전제로 한 보호이지, 강한 암호가 필요하면 가족 코드를 새로 만드는 편이 안전합니다. PIN을 잊으면 부모 기기(이미 교무실에 들어와 있는 기기)의 설정 → PIN 잠금에서 새로 정할 수 있습니다.
- Supabase 무료 프로젝트는 오래 쓰지 않으면 일시 정지될 수 있습니다. 그때는 대시보드에서 프로젝트를 다시 켜면 데이터는 그대로 살아납니다.
- 사진 한 장은 760px·JPEG로 줄여 저장합니다(장당 약 40~70KB, 최대 400KB).
