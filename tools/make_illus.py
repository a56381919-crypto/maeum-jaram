"""마음자람홈스쿨 1단계 — 손그림 일러스트 SVG 40종(+기본 폴백) 생성기.

그림체 기준: 차콜(#303030) 외곽선, 둥근 손그림, 한 일러스트당 2~3색,
작은 별·하트·반짝임 장식, 복잡한 명암 없음. 투명 배경, 외부 링크 없음.
사용: python3 tools/make_illus.py
결과: assets/illus/*.svg
"""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "assets", "illus")
STROKE = ''


def spark(x, y, s=3.2, color="#FFDA59", sw=1.5):
    """작은 네갈래 반짝임"""
    k = s * 0.3
    return ('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f Z" '
            'fill="%s" stroke="#303030" stroke-width="%.1f" stroke-linejoin="round"/>' %
            (x, y - s, x + k, y - k, x + s, y, x + k, y + k, x, y + s, x - k, y + k, x - s, y, x - k, y - k, color, sw))


def star5(cx, cy, r, fill="#FFDA59", sw=2.4):
    import math
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append("%.1f %.1f" % (cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return '<polygon points="%s" fill="%s" stroke="#303030" stroke-width="%.1f" stroke-linejoin="round"/>' % (" ".join(pts), fill, sw)


def heart(cx, cy, s, fill="#F76D7C", sw=2.4):
    return ('<path d="M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f Z" '
            'fill="%s" stroke="#303030" stroke-width="%.1f" stroke-linejoin="round"/>' %
            (cx, cy + s * 0.9, cx - s * 1.5, cy - s * 0.1, cx - s * 0.9, cy - s * 1.15, cx, cy - s * 0.3,
             cx + s * 0.9, cy - s * 1.15, cx + s * 1.5, cy - s * 0.1, cx, cy + s * 0.9, fill, sw))


I = {}

# ---------- 학습 과목 12종 ----------
I["sub-korean"] = (
    '<path d="M7 22 Q17 17 32 23 Q47 17 57 22 L57 48 Q47 43 32 49 Q17 43 7 48 Z" fill="#F76D7C" ' + STROKE + '/>'
    '<path d="M11 19 Q20 15 32 21 L32 46 Q20 41 11 45 Z" fill="#FFFDF8" ' + STROKE + '/>'
    '<path d="M53 19 Q44 15 32 21 L32 46 Q44 41 53 45 Z" fill="#FFFDF8" ' + STROKE + '/>'
    '<path d="M16 26 Q21 24 27 26 M16 32 Q21 30 27 32 M16 38 Q21 36 27 38" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    '<g transform="rotate(28 46 15)"><rect x="41" y="4" width="7" height="19" rx="2" fill="#69AFE0" ' + STROKE + ' stroke-width="2.2"/>'
    '<path d="M41 23 L44.5 29 L48 23 Z" fill="#FFDA59" ' + STROKE + ' stroke-width="2.2"/><path d="M41 8 H48" fill="none" ' + STROKE + ' stroke-width="1.6"/></g>'
    + star5(20, 35, 6, "#FFDA59", 1.8)
)
I["sub-english"] = (
    '<rect x="13" y="9" width="34" height="46" rx="4" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M21 9 V55" fill="none" ' + STROKE + '/>'
    '<path d="M28 19 H42 M28 27 H39" fill="none" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M40 9 V24 L36.5 20.5 L33 24 V9 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M46 35 C56 35 57 48 47 49 L41 46 L43 42 L39 50 C43 56 58 54 59 43 C60 35 54 32 46 35 Z" fill="#69AFE0" ' + STROKE + '/>'
    '<text x="44" y="46" font-size="12" font-weight="800" fill="#303030" font-family="Arial, sans-serif" stroke="none">A</text>'
    + spark(11, 20, 3.2, "#F49BB4")
)
I["sub-math"] = (
    '<rect x="14" y="8" width="36" height="48" rx="6" fill="#69AFE0" ' + STROKE + '/>'
    '<rect x="20" y="14" width="24" height="12" rx="3" fill="#FFFDF8" ' + STROKE + ' stroke-width="2"/>'
    '<text x="32" y="24" text-anchor="middle" font-size="10" font-weight="800" fill="#303030" font-family="Arial, sans-serif" stroke="none">123</text>'
    '<circle cx="22" cy="35" r="3.4" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/><circle cx="32" cy="35" r="3.4" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/><circle cx="42" cy="35" r="3.4" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/>'
    '<circle cx="22" cy="45" r="3.4" fill="#F49BB4" ' + STROKE + ' stroke-width="2"/><circle cx="32" cy="45" r="3.4" fill="#F49BB4" ' + STROKE + ' stroke-width="2"/>'
    '<rect x="38.6" y="41.4" width="6.8" height="7.2" rx="2" fill="#FFFDF8" ' + STROKE + ' stroke-width="2"/>'
    + spark(54, 14, 3.5, "#FFDA59")
)
I["sub-history"] = (
    '<rect x="12" y="16" width="40" height="34" rx="5" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M10 16 H54 M10 50 H54" fill="none" ' + STROKE + '/>'
    '<path d="M8 16 Q12 13 16 16 M8 50 Q12 53 16 50 M48 16 Q52 13 56 16 M48 50 Q52 53 56 50" fill="none" ' + STROKE + '/>'
    '<path d="M20 25 H38 M20 32 H44 M20 39 H36" fill="none" ' + STROKE + ' stroke-width="1.9"/>'
    '<circle cx="45" cy="38" r="6.5" fill="#F76D7C" ' + STROKE + ' stroke-width="2"/>'
    + star5(45, 38, 3.4, "#FFF3C4", 1.3)
    + spark(11, 12, 3, "#69AFE0")
)
I["sub-science"] = (
    '<path d="M24 10 H38 M27 10 V24 L16 46 Q14 52 20 52 H44 Q50 52 48 46 L37 24 V10" fill="#FFFDF8" ' + STROKE + '/>'
    '<path d="M22 36 L36 36 L44 48 Q45 51 42 51 H22 Q19 51 20 48 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2.4"/>'
    '<path d="M46 20 H52 M49 17 V23" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    '<circle cx="46" cy="30" r="3.2" fill="#F49BB4" ' + STROKE + ' stroke-width="2"/>'
    '<circle cx="52" cy="39" r="2.4" fill="#69AFE0" ' + STROKE + ' stroke-width="1.8"/>'
    + spark(13, 24, 3.2, "#FFDA59")
)
I["sub-social"] = (
    '<circle cx="32" cy="28" r="19" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M20 19 Q26 15 31 20 Q34 25 29 29 Q24 32 21 27 Q17 23 20 19 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M36 30 Q42 26 47 31 Q50 37 45 41 Q39 43 36 38 Q34 34 36 30 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M26 47 Q29 51 32 47 M44 12 Q48 16 44 20" fill="none" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M32 47 V55 M23 56 H41" fill="none" ' + STROKE + '/>'
    + star5(47, 13, 5.2, "#FFDA59", 1.8)
)
I["sub-reading"] = (
    '<path d="M8 20 Q19 16 32 21 Q45 16 56 20 L56 49 Q45 45 32 50 Q19 45 8 49 Z" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M12 21 Q21 18 32 23 L32 47 Q21 43 12 46 Z" fill="#FFFDF8" ' + STROKE + ' stroke-width="2.2"/>'
    '<path d="M52 21 Q43 18 32 23 L32 47 Q43 43 52 46 Z" fill="#FFFDF8" ' + STROKE + ' stroke-width="2.2"/>'
    '<path d="M17 28 Q22 26 27 28 M17 34 Q22 32 27 34 M37 28 Q42 26 47 28 M37 34 Q42 32 47 34" fill="none" ' + STROKE + ' stroke-width="1.7"/>'
    + heart(32, 15, 5.4, "#F76D7C", 2)
    + spark(12, 12, 3, "#FFDA59")
)
I["sub-bible"] = (
    '<rect x="14" y="8" width="36" height="48" rx="4" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M21 8 V56" fill="none" ' + STROKE + '/>'
    '<path d="M34 16 V36 M27 23 H41" fill="none" stroke="#FFDA59" stroke-width="5" stroke-linecap="round"/>'
    '<path d="M34 16 V36 M27 23 H41" fill="none" ' + STROKE + ' stroke-width="1.8" stroke-linecap="round"/>'
    '<path d="M42 8 V20 L39 17 L36 20 V8 Z" fill="#F49BB4" ' + STROKE + ' stroke-width="2"/>'
    + spark(54, 46, 3.2, "#F49BB4")
)
I["sub-music"] = (
    '<path d="M22 44 V18 L48 12 V38" fill="none" ' + STROKE + '/>'
    '<path d="M22 18 L48 12 L48 20 L22 26 Z" fill="#FFDA59" ' + STROKE + ' stroke-width="2.2"/>'
    '<ellipse cx="16" cy="45" rx="8" ry="6" fill="#F76D7C" ' + STROKE + '/>'
    '<ellipse cx="42" cy="39" rx="8" ry="6" fill="#69AFE0" ' + STROKE + '/>'
    + spark(12, 18, 3.2, "#FFDA59") + spark(54, 30, 3, "#F49BB4")
)
I["sub-art"] = (
    '<path d="M32 10 C17 10 8 21 8 33 C8 46 19 55 31 55 C37 55 39 51 37 47 C35 43 38 39 43 39 H50 C54 39 57 35 56 30 C54 18 45 10 32 10 Z" fill="#FFDA59" ' + STROKE + '/>'
    '<circle cx="21" cy="25" r="4" fill="#F76D7C" ' + STROKE + ' stroke-width="2"/>'
    '<circle cx="31" cy="19" r="4" fill="#69AFE0" ' + STROKE + ' stroke-width="2"/>'
    '<circle cx="41" cy="24" r="4" fill="#72BF80" ' + STROKE + ' stroke-width="2"/>'
    '<circle cx="18" cy="37" r="4" fill="#F49BB4" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M43 51 L56 38" fill="none" ' + STROKE + ' stroke-width="4.5"/>'
    '<path d="M56 38 L59 35" fill="none" ' + STROKE + ' stroke-width="6"/>'
    + spark(55, 12, 3, "#F49BB4")
)
I["sub-pe"] = (
    '<circle cx="30" cy="32" r="20" fill="#F76D7C" ' + STROKE + '/>'
    '<path d="M10 30 Q30 24 50 30 M11 38 Q30 32 49 38 M30 12 Q24 32 30 52 M30 12 Q36 32 30 52" fill="none" ' + STROKE + ' stroke-width="2"/>'
    + star5(52, 14, 6, "#FFDA59", 1.8) + spark(11, 13, 3, "#69AFE0")
)
I["sub-etc"] = (
    '<rect x="8" y="30" width="48" height="20" rx="4" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M14 30 L20 12 H52 L46 30 Z" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M21 18 H46 M21 23 H42" fill="none" stroke="#FFFDF8" stroke-width="2.4" stroke-linecap="round"/>'
    '<path d="M14 44 H50" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    '<rect x="30" y="43" width="8" height="3" rx="1.5" fill="#F76D7C" ' + STROKE + ' stroke-width="1.6"/>'
    + spark(54, 14, 3, "#F49BB4")
)

# ---------- 성장 여정 6종 ----------
I["grow-seed"] = (
    '<path d="M8 50 Q32 43 56 50" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<ellipse cx="30" cy="39" rx="12" ry="9" transform="rotate(-20 30 39)" fill="#F76D7C" ' + STROKE + '/>'
    '<path d="M34 45 Q38 42 43 43" fill="none" stroke="#FFDA59" stroke-width="3" stroke-linecap="round"/>'
    '<path d="M30 33 Q33 25 40 24 Q40 31 34 34" fill="#72BF80" ' + STROKE + ' stroke-width="2.2"/>'
    + spark(47, 21, 3.2, "#FFDA59") + spark(15, 26, 2.8, "#69AFE0")
)
I["grow-sprout"] = (
    '<path d="M10 51 Q32 44 54 51" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M32 48 V30" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M32 34 Q20 33 17 22 Q29 21 32 34 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M32 30 Q44 27 47 16 Q35 18 32 30 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M32 48 Q23 44 20 50 Q27 53 32 48 Z" fill="#F49BB4" ' + STROKE + ' stroke-width="2"/>'
    + spark(52, 36, 3, "#FFDA59")
)
I["grow-leaf"] = (
    '<path d="M10 54 Q32 48 54 54" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M32 52 V26" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M32 36 Q17 37 13 23 Q28 21 32 36 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M32 30 Q47 30 51 16 Q36 15 32 30 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M32 44 Q21 45 18 35 Q29 34 32 44 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2.2"/>'
    + '<circle cx="51" cy="10" r="4.5" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/>'
    + '<path d="M51 3 V1.5 M57 10 H58.5 M45 10 H43.5 M55.4 5.6 L56.6 4.4" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
)
I["grow-bud"] = (
    '<path d="M10 54 Q32 48 54 54" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M32 52 V30" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M32 36 Q21 36 18 26 Q29 25 32 36 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M32 30 Q22 26 24 14 Q32 10 40 14 Q42 26 32 30 Z" fill="#F49BB4" ' + STROKE + '/>'
    '<path d="M32 14 V27" fill="none" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M25 26 Q28 30 32 29 Q36 30 39 26" fill="none" stroke="#72BF80" stroke-width="4" stroke-linecap="round"/>'
    + spark(49, 20, 3, "#FFDA59")
)
I["grow-flower"] = (
    '<path d="M10 54 Q32 49 54 54" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M32 52 V30" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M32 42 Q21 42 18 33 Q29 32 32 42 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M32 38 Q43 38 46 29 Q35 28 32 38 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2.2"/>'
    + ''.join('<ellipse cx="%.1f" cy="%.1f" rx="5.6" ry="7.4" transform="rotate(%d %.1f %.1f)" fill="%s" %s/>' %
              (cx, cy, rot, cx, cy, col, STROKE) for cx, cy, rot, col in
              [(32, 13, 0, "#F76D7C"), (21, 19, -70, "#F49BB4"), (43, 19, 70, "#F49BB4"), (23, 29, -130, "#F76D7C"), (41, 29, 130, "#F76D7C")])
    + '<circle cx="32" cy="22" r="5.2" fill="#FFDA59" ' + STROKE + ' stroke-width="2.2"/>'
    + spark(11, 20, 3, "#69AFE0") + spark(54, 39, 3, "#FFDA59")
)
I["grow-fruit"] = (
    '<path d="M26 24 Q32 19 38 24" fill="none" ' + STROKE + '/>'
    '<path d="M32 22 Q32 14 38 11" fill="none" ' + STROKE + ' stroke-width="2.6"/>'
    '<path d="M36 14 Q45 10 49 17 Q41 21 36 14 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M32 24 C43 19 52 27 50 39 C48 50 39 55 32 52 C25 55 16 50 14 39 C12 27 21 19 32 24 Z" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M23 31 Q25 27 29 27" fill="none" stroke="#FFFDF8" stroke-width="2.6" stroke-linecap="round"/>'
    + heart(41, 41, 4.2, "#F49BB4", 1.8)
    + spark(12, 17, 3, "#69AFE0")
)

# ---------- 학습 관리 6종 ----------
I["mgr-calendar"] = (
    '<rect x="9" y="13" width="46" height="42" rx="6" fill="#FFFDF8" ' + STROKE + '/>'
    '<path d="M9 25 H55" fill="none" ' + STROKE + '/>'
    '<path d="M9 19 Q9 13 15 13 H49 Q55 13 55 19 V25 H9 Z" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M20 9 V18 M44 9 V18" fill="none" ' + STROKE + ' stroke-width="3.2"/>'
    + heart(32, 38, 6.4, "#F76D7C", 2.2)
    + '<circle cx="18" cy="38" r="2.2" fill="#69AFE0"/><circle cx="46" cy="38" r="2.2" fill="#69AFE0"/>'
    '<circle cx="18" cy="47" r="2.2" fill="#72BF80"/><circle cx="46" cy="47" r="2.2" fill="#72BF80"/>'
    + spark(54, 12, 3, "#F49BB4")
)
I["mgr-checklist"] = (
    '<rect x="13" y="10" width="38" height="46" rx="5" fill="#69AFE0" ' + STROKE + '/>'
    '<rect x="24" y="6" width="16" height="8" rx="3" fill="#FFDA59" ' + STROKE + '/>'
    '<rect x="19" y="19" width="26" height="31" rx="3" fill="#FFFDF8" ' + STROKE + ' stroke-width="2.2"/>'
    '<path d="M23 27 l2.4 2.6 4.2 -4.6 M23 35 l2.4 2.6 4.2 -4.6 M23 43 l2.4 2.6 4.2 -4.6" fill="none" stroke="#72BF80" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M33 27 H41 M33 35 H41 M33 43 H39" fill="none" ' + STROKE + ' stroke-width="2"/>'
    + spark(54, 47, 3, "#FFDA59")
)
I["mgr-pencil"] = (
    '<g transform="rotate(40 32 32)">'
    '<rect x="26" y="8" width="12" height="38" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M26 8 H38 V14 H26 Z" fill="#F49BB4" ' + STROKE + '/>'
    '<path d="M26 14 H38 M26 42 H38" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    '<path d="M26 46 H38 L32 58 Z" fill="#FFFDF8" ' + STROKE + '/>'
    '<path d="M29.5 53 H34.5 L32 58 Z" fill="#303030" ' + STROKE + ' stroke-width="1.4"/>'
    '</g>'
    + star5(13, 18, 5.4, "#FFDA59", 1.8) + spark(51, 46, 3, "#69AFE0")
)
I["mgr-clock"] = (
    '<circle cx="32" cy="34" r="20" fill="#69AFE0" ' + STROKE + '/>'
    '<circle cx="32" cy="34" r="14.5" fill="#FFFDF8" ' + STROKE + ' stroke-width="2.2"/>'
    '<path d="M32 24 V34 L40 38" fill="none" ' + STROKE + ' stroke-width="2.8"/>'
    '<path d="M14 14 L10 19 M50 14 L54 19" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M20 10 H10 M44 10 H54" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<circle cx="32" cy="34" r="2.2" fill="#F76D7C" ' + STROKE + ' stroke-width="1.4"/>'
    + spark(52, 49, 3, "#FFDA59")
)
I["mgr-backpack"] = (
    '<path d="M22 18 Q22 8 32 8 Q42 8 42 18" fill="none" ' + STROKE + ' stroke-width="3.2"/>'
    '<rect x="14" y="17" width="36" height="39" rx="9" fill="#F76D7C" ' + STROKE + '/>'
    '<path d="M14 30 Q32 25 50 30" fill="none" ' + STROKE + '/>'
    '<rect x="21" y="36" width="22" height="14" rx="4" fill="#FFDA59" ' + STROKE + ' stroke-width="2.2"/>'
    '<path d="M21 41 H43" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    '<path d="M29 24 H35" fill="none" ' + STROKE + ' stroke-width="2.4"/>'
    + spark(52, 13, 3, "#69AFE0")
)
I["mgr-bookshelf"] = (
    '<rect x="9" y="12" width="46" height="42" rx="4" fill="#FFFDF8" ' + STROKE + '/>'
    '<path d="M9 27 H55 M9 41 H55" fill="none" ' + STROKE + '/>'
    '<rect x="14" y="16" width="7" height="11" fill="#69AFE0" ' + STROKE + ' stroke-width="2"/>'
    '<rect x="22" y="18" width="7" height="9" fill="#F76D7C" ' + STROKE + ' stroke-width="2"/>'
    '<rect x="30" y="15" width="7" height="12" fill="#72BF80" ' + STROKE + ' stroke-width="2"/>'
    '<rect x="38" y="19" width="10" height="8" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/>'
    '<rect x="14" y="31" width="8" height="10" fill="#F49BB4" ' + STROKE + ' stroke-width="2"/>'
    '<rect x="23" y="29" width="7" height="12" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/>'
    '<rect x="31" y="32" width="16" height="9" rx="2" fill="#69AFE0" ' + STROKE + ' stroke-width="2"/>'
    + spark(50, 12, 3, "#FFDA59")
)

# ---------- 성취와 보상 6종 ----------
I["rew-star"] = (
    star5(31, 33, 19, "#FFDA59", 2.8)
    + star5(51, 14, 5.4, "#F49BB4", 1.8) + star5(12, 20, 4.2, "#69AFE0", 1.6)
    + spark(50, 46, 3.2, "#F76D7C") + spark(16, 49, 2.6, "#72BF80")
)
I["rew-trophy"] = (
    '<path d="M18 12 H46 V26 Q46 40 32 42 Q18 40 18 26 Z" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M18 17 H10 Q8 27 18 29 M46 17 H54 Q56 27 46 29" fill="none" ' + STROKE + '/>'
    '<path d="M32 42 V50 M23 52 H41 M25 50 H39 V54 H25 Z" fill="none" ' + STROKE + '/>'
    '<rect x="23" y="51" width="18" height="7" rx="2" fill="#69AFE0" ' + STROKE + '/>'
    + star5(32, 24, 5.4, "#FFFDF8", 1.8)
    + spark(52, 12, 3, "#F49BB4")
)
I["rew-medal"] = (
    '<path d="M22 8 L29 28 L35 28 L42 8 L36 8 L32 19 L28 8 Z" fill="#F76D7C" ' + STROKE + '/>'
    '<circle cx="32" cy="40" r="14" fill="#FFDA59" ' + STROKE + '/>'
    '<circle cx="32" cy="40" r="10" fill="none" stroke="#303030" stroke-width="1.8" stroke-dasharray="2 3"/>'
    + star5(32, 40, 6.4, "#FFFDF8", 1.8)
    + spark(52, 30, 3, "#69AFE0") + spark(11, 36, 2.6, "#F49BB4")
)
I["rew-crown"] = (
    '<path d="M11 46 L14 20 L24 32 L32 14 L40 32 L50 20 L53 46 Z" fill="#FFDA59" ' + STROKE + '/>'
    '<rect x="11" y="44" width="42" height="8" rx="3" fill="#FFDA59" ' + STROKE + '/>'
    '<circle cx="24" cy="36" r="3.2" fill="#69AFE0" ' + STROKE + ' stroke-width="1.8"/>'
    '<circle cx="32" cy="35" r="3.2" fill="#F49BB4" ' + STROKE + ' stroke-width="1.8"/>'
    '<circle cx="40" cy="36" r="3.2" fill="#72BF80" ' + STROKE + ' stroke-width="1.8"/>'
    + spark(13, 12, 3, "#F49BB4") + spark(51, 12, 3, "#69AFE0")
)
I["rew-gift"] = (
    '<rect x="12" y="28" width="40" height="27" rx="4" fill="#69AFE0" ' + STROKE + '/>'
    '<rect x="9" y="20" width="46" height="10" rx="3" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M32 20 V55" fill="none" stroke="#F49BB4" stroke-width="7"/>'
    '<path d="M32 20 V55" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    '<path d="M32 20 Q22 8 16 14 Q14 20 32 20 Q42 8 48 14 Q50 20 32 20 Z" fill="#F49BB4" ' + STROKE + '/>'
    + spark(53, 46, 3, "#FFDA59")
)
I["rew-wishbox"] = (
    '<path d="M14 26 L20 52 H44 L50 26 Z" fill="#69AFE0" ' + STROKE + '/>'
    '<rect x="10" y="18" width="44" height="10" rx="3" fill="#FFDA59" ' + STROKE + '/>'
    + star5(24, 10, 5, "#FFDA59", 1.8) + star5(41, 8, 4.2, "#F49BB4", 1.6)
    + spark(32, 38, 3.4, "#FFDA59") + heart(41, 42, 3.4, "#F49BB4", 1.6)
)
# ---------- 보상 그림 5종 — 보상 종류에 어울리는 구체적인 손그림 ----------
I["rew-snack"] = (
    '<path d="M22 30 H42 L32 56 Z" fill="#F8CB4B" ' + STROKE + '/>'
    '<path d="M25 36 H39 M27 42 H37 M29 48 H35" fill="none" ' + STROKE + ' stroke-width="1.6"/>'
    '<path d="M19 31 Q15 18 26 14 Q32 10 38 15 Q48 16 45 31 Z" fill="#F49BB4" ' + STROKE + '/>'
    '<path d="M22 24 Q26 20 31 23" fill="none" stroke="#FFFDF8" stroke-width="2.2" stroke-linecap="round"/>'
    '<circle cx="44" cy="12" r="4.2" fill="#F76D7C" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M44 8 Q46 4 50 4" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    + spark(12, 40, 3, "#FFDA59") + spark(52, 44, 2.8, "#69AFE0")
)
I["rew-movie"] = (
    '<path d="M18 26 H46 L43 56 H21 Z" fill="#F76D7C" ' + STROKE + '/>'
    '<path d="M26 26 L24.5 56 M38 26 L39.5 56" fill="none" stroke="#FFFDF8" stroke-width="4"/>'
    '<rect x="16" y="22" width="32" height="7" rx="3" fill="#FFFDF8" ' + STROKE + ' stroke-width="2.2"/>'
    '<circle cx="23" cy="18" r="5" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/>'
    '<circle cx="32" cy="14" r="5.4" fill="#FFF3C4" ' + STROKE + ' stroke-width="2"/>'
    '<circle cx="41" cy="18" r="5" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/>'
    '<circle cx="32" cy="22" r="4.4" fill="#FFE79A" ' + STROKE + ' stroke-width="2"/>'
    + star5(52, 34, 4.4, "#FFDA59", 1.6) + spark(12, 40, 2.8, "#69AFE0")
)
I["rew-book"] = (
    '<rect x="14" y="10" width="36" height="46" rx="4" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M22 10 V56" fill="none" ' + STROKE + '/>'
    '<path d="M28 20 H44 M28 28 H40" fill="none" stroke="#FFFDF8" stroke-width="3"/>'
    '<path d="M44 10 V30 L38 24 L32 30 V10 Z" fill="#FFDA59" ' + STROKE + ' stroke-width="2.2"/>'
    + star5(52, 46, 4.6, "#F49BB4", 1.6) + spark(12, 40, 2.8, "#F76D7C")
)
I["rew-play"] = (
    '<circle cx="24" cy="26" r="14" fill="#FFF3C4" ' + STROKE + '/>'
    '<path d="M24 12 V40 M10 26 H38" fill="none" stroke="#69AFE0" stroke-width="3"/>'
    '<circle cx="24" cy="26" r="4.4" fill="#F76D7C" ' + STROKE + ' stroke-width="2"/>'
    '<rect x="34" y="32" width="20" height="20" rx="4" fill="#FFDA59" ' + STROKE + '/>'
    + heart(44, 42, 3.6, "#F49BB4", 1.8) + spark(14, 48, 3, "#72BF80")
)
I["rew-trip"] = (
    '<path d="M8 38 Q8 30 18 30 H26 L32 20 H42 L47 30 H52 Q57 30 57 38 V46 H8 Z" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M27 30 H45 L41 20 H32 Z" fill="#FFFDF8" ' + STROKE + ' stroke-width="2.2"/>'
    '<circle cx="19" cy="50" r="6" fill="#FFFDF8" ' + STROKE + '/><circle cx="45" cy="50" r="6" fill="#FFFDF8" ' + STROKE + '/>'
    '<circle cx="19" cy="50" r="2" fill="#303030"/><circle cx="45" cy="50" r="2" fill="#303030"/>'
    + heart(32, 40, 3.4, "#F76D7C", 1.8) + spark(52, 16, 3, "#FFDA59")
)
I["share-heart"] = (
    heart(30, 34, 18, "#F76D7C", 2.8)
    + '<path d="M20 27 Q23 23 27 22" fill="none" stroke="#FFFDF8" stroke-width="2.6" stroke-linecap="round"/>'
    + heart(50, 19, 5.4, "#F49BB4", 2)
    + spark(11, 16, 3.2, "#FFDA59") + spark(52, 48, 3, "#69AFE0")
)
I["share-donate"] = (
    '<path d="M12 26 H52 L49 53 H15 Z" fill="#72BF80" ' + STROKE + '/>'
    '<rect x="9" y="18" width="46" height="10" rx="3" fill="#FFDA59" ' + STROKE + '/>'
    '<rect x="25" y="21" width="14" height="4" rx="2" fill="#303030"/>'
    '<circle cx="32" cy="15" r="5" fill="#FFDA59" ' + STROKE + ' stroke-width="2.2"/>'
    '<path d="M32 12 V18 M30 14 H34" fill="none" ' + STROKE + ' stroke-width="1.4"/>'
    + heart(32, 39, 6, "#F49BB4", 2.2)
    + spark(51, 44, 3, "#69AFE0")
)
I["share-meal"] = (
    '<path d="M10 32 H54 Q52 50 32 51 Q12 50 10 32 Z" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M15 32 Q18 22 32 22 Q46 22 49 32 Z" fill="#FFFDF8" ' + STROKE + '/>'
    '<path d="M22 16 Q19 12 22 8 M32 15 Q29 11 32 7 M42 16 Q39 12 42 8" fill="none" ' + STROKE + ' stroke-width="2.4"/>'
    '<path d="M50 22 L58 10" fill="none" ' + STROKE + ' stroke-width="3.4"/>'
    '<ellipse cx="59" cy="8" rx="3.4" ry="4.6" fill="#FFDA59" ' + STROKE + ' stroke-width="2"/>'
    + heart(32, 40, 4.6, "#F49BB4", 1.8)
)
I["share-bookgift"] = (
    '<rect x="12" y="18" width="38" height="34" rx="3" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M20 18 V52" fill="none" ' + STROKE + '/>'
    '<path d="M31 18 V52" fill="none" stroke="#F49BB4" stroke-width="7"/>'
    '<path d="M31 18 V52" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    '<path d="M31 18 Q22 7 17 12 Q15 18 31 18 Q40 7 45 12 Q47 18 31 18 Z" fill="#F49BB4" ' + STROKE + ' stroke-width="2.2"/>'
    + heart(41, 38, 5, "#69AFE0", 2)
    + spark(54, 12, 3, "#72BF80")
)
I["share-earth"] = (
    '<circle cx="32" cy="31" r="20" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M19 21 Q25 17 30 22 Q33 27 28 31 Q23 34 20 29 Q16 25 19 21 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2"/>'
    '<path d="M36 33 Q42 29 47 34 Q50 40 45 44 Q39 46 36 41 Q34 37 36 33 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2"/>'
    + heart(31, 49, 4.4, "#F76D7C", 1.8)
    + spark(52, 13, 3.2, "#FFDA59") + spark(11, 22, 2.8, "#F49BB4")
)
I["share-hands"] = (
    '<path d="M8 42 L22 34 L30 40 L26 48 L12 54 Z" fill="#69AFE0" ' + STROKE + '/>'
    '<path d="M56 42 L42 34 L34 40 L38 48 L52 54 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M22 34 Q28 28 32 33 Q36 28 42 34 Q40 42 32 45 Q24 42 22 34 Z" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M26 38 Q28 36 30 38 M38 38 Q36 36 34 38" fill="none" ' + STROKE + ' stroke-width="1.8"/>'
    + heart(32, 17, 6.4, "#F76D7C", 2.2)
    + spark(12, 18, 3, "#FFDA59") + spark(52, 17, 3, "#F49BB4")
)

# ---------- 하단 메뉴 4종 ----------
I["menu-today"] = (
    '<circle cx="32" cy="25" r="11" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M32 6 V3 M43 10 L45.5 7.5 M21 10 L18.5 7.5 M50 25 H54 M10 25 H14" fill="none" ' + STROKE + ' stroke-width="2.6"/>'
    '<path d="M18 45 Q32 51 46 45" fill="none" ' + STROKE + ' stroke-width="3"/>'
    '<path d="M26 45 Q28 36 32 42 Q36 34 38 45 Z" fill="#72BF80" ' + STROKE + ' stroke-width="2.2"/>'
    + heart(44, 40, 4.4, "#F76D7C", 1.8) + spark(12, 44, 2.8, "#69AFE0")
)
I["menu-journey"] = (
    '<path d="M6 52 Q18 30 32 40 Q46 50 58 26 L58 56 Q46 60 32 56 Q18 52 6 56 Z" fill="#72BF80" ' + STROKE + '/>'
    '<path d="M12 54 Q22 44 28 47 Q36 51 40 44 Q46 34 54 34" fill="none" stroke="#FFFDF8" stroke-width="6" stroke-linecap="round"/>'
    '<path d="M12 54 Q22 44 28 47 Q36 51 40 44 Q46 34 54 34" fill="none" ' + STROKE + ' stroke-width="1.8" stroke-dasharray="1 6"/>'
    '<path d="M50 34 V14" fill="none" ' + STROKE + ' stroke-width="2.8"/>'
    '<path d="M50 14 L60 18 L50 23 Z" fill="#FFDA59" ' + STROKE + ' stroke-width="2.2"/>'
    + spark(18, 20, 3.2, "#F49BB4") + spark(36, 16, 2.8, "#69AFE0")
)
I["menu-books"] = (
    '<rect x="10" y="14" width="11" height="38" rx="2" fill="#69AFE0" ' + STROKE + '/>'
    '<rect x="22" y="20" width="11" height="32" rx="2" fill="#F76D7C" ' + STROKE + '/>'
    '<rect x="34" y="10" width="12" height="42" rx="2" fill="#FFDA59" ' + STROKE + '/>'
    '<path d="M18 44 L48 44" fill="none" ' + STROKE + '/>'
    '<path d="M15 20 H16 M27 26 H28 M39 16 H41" fill="none" ' + STROKE + ' stroke-width="2"/>'
    + star5(49, 22, 6, "#FFDA59", 1.8) + spark(12, 10, 3, "#F49BB4")
)
I["menu-wish"] = (
    '<path d="M16 26 L20 52 H44 L48 26 Z" fill="#FFDA59" ' + STROKE + '/>'
    '<rect x="12" y="18" width="40" height="10" rx="4" fill="#F49BB4" ' + STROKE + '/>'
    + star5(32, 10, 5, "#FFDA59", 1.8)
    + '<circle cx="26" cy="38" r="4.4" fill="#69AFE0" ' + STROKE + ' stroke-width="1.8"/>'
    + heart(39, 40, 4.2, "#F76D7C", 1.8)
    + spark(53, 36, 3, "#72BF80")
)
I["default"] = (
    '<circle cx="32" cy="32" r="24" fill="#FFF3C4" ' + STROKE + '/>'
    + star5(32, 30, 11, "#FFDA59", 2.4)
    + '<path d="M22 44 Q32 50 42 44" fill="none" ' + STROKE + ' stroke-width="2.6"/>'
    + spark(48, 16, 3, "#69AFE0") + spark(14, 18, 2.8, "#F49BB4")
)

HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none" role="img" aria-hidden="true">'
        '<g stroke="#303030" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">')
TAIL = '</g></svg>'


# 한 일러스트당 팔레트 2~3색을 지키기 위해 장식(작은 별·하트·반짝임) 색을 주 색으로 맞춘다
TRIM = {
    'grow-flower': {'#F49BB4': '#F76D7C', '#69AFE0': '#FFDA59'},
    'grow-fruit': {'#69AFE0': '#F49BB4'},
    'grow-seed': {'#69AFE0': '#FFDA59'},
    'menu-books': {'#F49BB4': '#FFDA59', '#72BF80': '#69AFE0'},
    'menu-journey': {'#69AFE0': '#FFDA59'},
    'menu-today': {'#69AFE0': '#FFDA59'},
    'menu-wish': {'#F76D7C': '#F49BB4', '#72BF80': '#FFDA59'},
    'mgr-bookshelf': {'#72BF80': '#69AFE0', '#F49BB4': '#F76D7C'},
    'mgr-calendar': {'#72BF80': '#69AFE0', '#F49BB4': '#F76D7C'},
    'rew-crown': {'#72BF80': '#F49BB4'},
    'rew-medal': {'#F49BB4': '#69AFE0'},
    'rew-star': {'#F76D7C': '#F49BB4', '#72BF80': '#69AFE0'},
    'rew-snack': {'#69AFE0': '#FFDA59'},
    'rew-movie': {'#69AFE0': '#FFDA59'},
    'rew-book': {'#F49BB4': '#FFDA59', '#F76D7C': '#F49BB4'},
    'rew-play': {'#72BF80': '#69AFE0'},
    'rew-trip': {'#FFDA59': '#F49BB4'},
    'share-bookgift': {'#72BF80': '#FFDA59'},
    'share-donate': {'#69AFE0': '#FFDA59'},
    'share-earth': {'#FFDA59': '#F76D7C', '#F49BB4': '#F76D7C'},
    'share-hands': {'#F76D7C': '#FFDA59', '#F49BB4': '#FFDA59'},
    'share-heart': {'#69AFE0': '#FFDA59'},
    'sub-art': {'#F49BB4': '#F76D7C', '#72BF80': '#69AFE0'},
    'sub-english': {'#F49BB4': '#FFDA59'},
    'sub-etc': {'#F49BB4': '#F76D7C'},
    'sub-music': {'#F49BB4': '#FFDA59'},
    'sub-science': {'#F49BB4': '#69AFE0'},
}


def main():
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for key, body in I.items():
        for a, b in TRIM.get(key, {}).items():
            body = body.replace(a, b)
        with open(os.path.join(OUT, key + ".svg"), "w", encoding="utf-8") as fh:
            fh.write(HEAD + body + TAIL + "\n")
        n += 1
    print("wrote %d svg files to %s" % (n, OUT))


if __name__ == "__main__":
    main()
