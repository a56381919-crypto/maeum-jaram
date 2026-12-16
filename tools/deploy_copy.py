"""배포본 파일을 그대로 내려받아 로컬에서 띄울 준비를 한다.

이 작업 환경의 Chromium 은 https://maeum-jaram.vercel.app 에 직접 붙으면 렌더러가 닫혀 버린다
(TLS 문제). 그래서 배포 URL 에서 내려받은 파일을 **한 글자도 바꾸지 않고** 로컬에서 같은 모양으로
띄운다. 앱은 '이 기기에만 쓰기'로 확인하므로 Supabase 호출도 없다(서버에 아무것도 쓰지 않음).
내려받은 app.js 가 이 저장소 파일과 같은지 해시로 확인한다.

사용: python3 tools/deploy_copy.py
결과: .tmp/deploy/ 아래 파일들, .tmp/deploy/manifest-copy.json
"""
import glob, hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://maeum-jaram.vercel.app/"
OUT = os.path.join(HERE, ".tmp", "deploy")
FILES = [
    "index.html", "manifest.json",
    "assets/styles.css", "assets/app.js", "assets/views.js", "assets/forms.js", "assets/ai.js",
    "assets/icon-192.png", "assets/icon-32.png", "assets/apple-touch-icon.png",
    "assets/reading-pair.webp", "assets/hero-parent-alpha.webp", "assets/hero-student-alpha.webp",
    "assets/pose-rest.webp", "assets/pose-write-jarami.webp",
    "assets/fonts/NanumSquareRoundR.woff2", "assets/fonts/NanumSquareRoundB.woff2",
    "assets/fonts/NanumSquareRoundEB.woff2",
    "assets/char-maeumi.webp", "assets/char-jarami.webp", "assets/pose-hi.webp", "assets/pose-read.webp",
    "assets/pose-write.webp", "assets/pose-hi-jarami.webp", "assets/pose-read-jarami.webp",
    "assets/pose-write-jarami.webp", "assets/pose-rest-jarami.webp",
]
LOCAL_ILLUS = sorted(os.path.basename(p) for p in glob.glob(os.path.join(HERE, "assets", "illus", "*.svg")))
FILES += ["assets/illus/" + n for n in LOCAL_ILLUS]


def fetch(path):
    out = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run(["curl", "-fsS", "--max-time", "40", "-o", out, BASE + path], capture_output=True)
    if r.returncode != 0:
        raise SystemExit("내려받기 실패: %s %s" % (path, r.stderr.decode()[:200]))
    return hashlib.sha256(open(out, "rb").read()).hexdigest()


def main():
    print("배포본:", BASE)
    sums = {}
    for f in FILES:
        sums[f] = fetch(f)
    local = hashlib.sha256(open(os.path.join(HERE, "assets", "app.js"), "rb").read()).hexdigest()
    same = local == sums["assets/app.js"]
    # 주요 코드·일러스트 파일이 저장소와 같은지 함께 확인한다
    mismatched = []
    for rel in ["assets/app.js", "assets/views.js", "assets/forms.js", "assets/ai.js", "assets/styles.css", "index.html", "manifest.json"] + ["assets/illus/" + n for n in LOCAL_ILLUS]:
        loc = hashlib.sha256(open(os.path.join(HERE, rel), "rb").read()).hexdigest()
        if loc != sums.get(rel):
            mismatched.append(rel)
    json.dump({"base": BASE, "sha256": sums, "local_app_matches_deploy": same, "mismatched": mismatched},
              open(os.path.join(OUT, "manifest-copy.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("app.js 배포본 = 저장소 파일:", same)
    print("저장소와 다른 배포 파일:", mismatched or "없음")
    if mismatched:
        return 1
    if not same:
        print("!! 배포본이 아직 이 커밋이 아니거나 파일이 다릅니다", file=sys.stderr)
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
