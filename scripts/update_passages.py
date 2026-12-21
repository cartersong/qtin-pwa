#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
큐티인(passages.json) 일일 자동 업데이트 스크립트 (Python 표준 라이브러리 전용)

원칙:
- https://woori.cc/ 및 (선택) 공식 YouTube RSS 피드에서 공식적으로 확인된 날짜 + 성경 본문 범위만 파싱합니다.
- 미확인 날짜를 추측하거나 생성하지 않습니다.
- 저작권이 있는 개역개정 본문 및 외부 큐티 해설을 복제하지 않습니다.
- 기존 passages.json 항목은 보존하고, 새로 확인된 날짜만 안전하게 추가합니다.
- 네트워크 오류나 파싱 실패 시에도 기존 passages.json을 훼손하지 않고 정상 종료합니다.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Tuple

USER_AGENT = "Mozilla/5.0 (compatible; QtinAutoUpdater/1.0; +https://github.com/cartersong/qtin-pwa)"
ROOT_DIR = Path(__file__).resolve().parent.parent
PASSAGES_PATH = ROOT_DIR / "passages.json"

KOREAN_BOOKS = [
    "창세기", "출애굽기", "레위기", "민수기", "신명기", "여호수아", "사사기", "룻기",
    "사무엘상", "사무엘하", "열왕기상", "열왕기하", "역대상", "역대하", "에스라", "느헤미야",
    "에스더", "욥기", "시편", "잠언", "전도서", "아가", "이사야", "예레미야애가", "예레미야",
    "에스겔", "다니엘", "호세아", "요엘", "아모스", "오바댜", "요나", "미가", "나훔",
    "하박국", "스바냐", "학개", "스가랴", "말라기",
    "마태복음", "마가복음", "누가복음", "요한복음", "사도행전", "로마서",
    "고린도전서", "고린도후서", "갈라디아서", "에베소서", "빌립보서", "골로새서",
    "데살로니가전서", "데살로니가후서", "디모데전서", "디모데후서", "디도서", "빌레몬서",
    "히브리서", "야고보서", "베드로전서", "베드로후서", "요한일서", "요한이서", "요한삼서",
    "요한1서", "요한2서", "요한3서", "유다서", "요한계시록"
]

BOOK_PATTERN = "|".join(sorted(KOREAN_BOOKS, key=len, reverse=True))
REF_RE = re.compile(rf"({BOOK_PATTERN})\s*(\d+)\s*[:장]\s*(\d+)(?:\s*[-~]\s*(\d+(?:\s*:\s*\d+)?))?")
ISO_DATE_RE = re.compile(r"(20\d{2})[-./](\d{1,2})[-./](\d{1,2})")
KR_DATE_RE = re.compile(r"(20\d{2})년\s*(\d{1,2})월\s*(\d{1,2})일")
WEEKDAYS_KO = ["월", "화", "수", "목", "금", "토", "일"]


def normalize_book(book: str) -> str:
    return {"요한1서": "요한일서", "요한2서": "요한이서", "요한3서": "요한삼서"}.get(book, book)


def fetch_text(url: str, timeout: int = 12) -> Optional[str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            return raw.decode(charset, errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        print(f"[안내] {url} 조회 건너뜀: {exc}")
        return None


def extract_confirmed_from_text(text: str) -> List[Tuple[str, str]]:
    """텍스트에서 명확히 확인되는 (YYYY-MM-DD, 성경본문범위) 쌍만 추출합니다."""
    clean = html.unescape(re.sub(r"<[^>]+>", " ", text))
    clean = re.sub(r"\s+", " ", clean)
    found: Dict[str, str] = {}

    # 날짜와 본문 범위가 같은 문맥(120자 이내)에 있을 때만 채택
    for date_re in (ISO_DATE_RE, KR_DATE_RE):
        for dm in date_re.finditer(clean):
            y, m, d = int(dm.group(1)), int(dm.group(2)), int(dm.group(3))
            try:
                iso = dt.date(y, m, d).isoformat()
            except ValueError:
                continue
            window = clean[max(0, dm.start() - 60): dm.end() + 100]
            rm = REF_RE.search(window)
            if rm:
                book = normalize_book(rm.group(1))
                chap = rm.group(2)
                v_start = rm.group(3)
                v_end = re.sub(r"\s+", "", rm.group(4)) if rm.group(4) else None
                ref = f"{book} {chap}:{v_start}-{v_end}" if v_end else f"{book} {chap}:{v_start}"
                found.setdefault(iso, ref)

    return sorted(found.items())


def fetch_woori_candidates() -> List[Tuple[str, str]]:
    body = fetch_text("https://woori.cc/")
    if not body:
        return []
    return extract_confirmed_from_text(body)


def fetch_youtube_rss_candidates() -> List[Tuple[str, str]]:
    channel_id = os.environ.get("QTIN_YOUTUBE_CHANNEL_ID", "").strip()
    if not channel_id:
        page = fetch_text("https://www.youtube.com/@wooridlechurch")
        if page:
            m = re.search(r'"channelId":"(UC[\w-]{22})"', page)
            if m:
                channel_id = m.group(1)

    if not channel_id:
        return []

    rss_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    xml_text = fetch_text(rss_url)
    if not xml_text:
        return []

    results: List[Tuple[str, str]] = []
    try:
        root = ET.fromstring(xml_text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("atom:entry", ns):
            title_el = entry.find("atom:title", ns)
            pub_el = entry.find("atom:published", ns)
            title = title_el.text if title_el is not None and title_el.text else ""
            pub = pub_el.text[:10] if pub_el is not None and pub_el.text else ""
            # 제목에 날짜가 있으면 우선 사용, 없으면 게시일+본문이 함께 있을 때만
            pairs = extract_confirmed_from_text(f"{title} {pub}")
            if pairs:
                results.extend(pairs)
            elif pub and re.match(r"^20\d{2}-\d{2}-\d{2}$", pub):
                rm = REF_RE.search(title)
                if rm and ("큐티" in title or "QT" in title.upper()):
                    book = normalize_book(rm.group(1))
                    chap, v_start = rm.group(2), rm.group(3)
                    v_end = re.sub(r"\s+", "", rm.group(4)) if rm.group(4) else None
                    ref = f"{book} {chap}:{v_start}-{v_end}" if v_end else f"{book} {chap}:{v_start}"
                    results.append((pub, ref))
    except ET.ParseError as exc:
        print(f"[안내] YouTube RSS 파싱 건너뜀: {exc}")
    return results


def build_neutral_entry(date_iso: str, ref: str) -> dict:
    """저작권 침해 없이 일정만 안전하게 등록하기 위한 중립 항목 생성."""
    d_obj = dt.date.fromisoformat(date_iso)
    day_label = WEEKDAYS_KO[d_obj.weekday()]
    return {
        "date": date_iso,
        "dayLabel": day_label,
        "sourceLabel": "일정 자동 확인됨 · 전문 확인 예정",
        "title": f"{ref} 말씀 묵상",
        "ref": ref,
        "summary": f"{date_iso}({day_label}) 확인된 오늘의 말씀 범위({ref})입니다. 성경책이나 성경 앱에서 {ref} 본문을 직접 읽고 묵상해 주세요.",
        "keyThemes": ["말씀 묵상", "일상의 적용", "기도와 순종"],
        "suggestedTopics": ["오늘의 감사", "마음의 분별", "관계와 평안", "작은 순종"],
        "actionChips": [
          f"{ref} 본문을 천천히 소리 내어 한 번 읽기",
          "가장 마음에 남은 핵심 생각 한 줄 메모하기",
          "오늘 만나는 한 사람에게 따뜻한 말 건네기"
        ],
        "commentary": f"공식 일정에서 확인된 {ref} 본문입니다. 저작권 보호를 위해 외부 해설이나 개역개정 본문은 자동 수집하지 않으며, 본문을 직접 읽고 아래 3가지 질문으로 자유롭게 묵상할 수 있도록 구성했습니다.",
        "questions": [
          "오늘 본문에서 하나님은 어떤 분으로 드러나고 있습니까?",
          "이 말씀이 오늘 나의 생각·말투·선택 가운데 점검해 주는 부분은 무엇입니까?",
          "오늘 하루 안에 실천할 수 있는 가장 작은 순종 한 가지는 무엇입니까?"
        ],
        "verses": [],
        "versesNotice": f"{date_iso} 본문({ref}) 일정이 자동으로 확인되었습니다. 성경책 또는 성경 앱에서 {ref}(개역한글 등)를 함께 펼쳐 읽어 주세요."
    }


def load_store() -> dict:
    if not PASSAGES_PATH.exists():
        return {"_meta": {}, "passages": {}}
    raw = json.loads(PASSAGES_PATH.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "passages" in raw:
        return raw
    return {"_meta": {}, "passages": raw if isinstance(raw, dict) else {}}


def main() -> int:
    store = load_store()
    passages: Dict[str, dict] = store.setdefault("passages", {})

    candidates = []
    candidates.extend(fetch_woori_candidates())
    candidates.extend(fetch_youtube_rss_candidates())

    added = 0
    for date_iso, ref in sorted(set(candidates)):
        if date_iso in passages:
            # 기존 확인된 항목(개역한글 전문·해설 포함)은 절대 덮어쓰지 않음
            continue
        passages[date_iso] = build_neutral_entry(date_iso, ref)
        added += 1
        print(f"[신규 확인] {date_iso}: {ref}")

    if added > 0:
        kst_now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds")
        store["_meta"] = {
            **store.get("_meta", {}),
            "updatedAt": kst_now,
            "lastAutoAddedCount": added,
        }
        store["passages"] = dict(sorted(passages.items()))
        PASSAGES_PATH.write_text(json.dumps(store, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[완료] passages.json 업데이트 완료 (신규 {added}건)")
    else:
        print("[유지] 새로 확인된 일정이 없거나 네트워크 접근이 제한되어 기존 passages.json을 그대로 유지합니다.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
