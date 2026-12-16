from datetime import datetime
import html
import os
import re
from urllib.parse import quote


class StudyNote:
    """개별 포트폴리오 항목의 상태와 유효성 규칙을 책임지는 도메인 객체"""

    ALLOWED_CATEGORIES = ("Lab", "Study Note", "Project")

    def __init__(self, title: str, category: str, date: str, tags: list[str], summary: str, source_path: str):
        self._validate(title, category, date)
        self._title = title.strip()
        self._category = category
        self._date = date
        self._tags = [t.strip() for t in tags if t.strip()]
        self._summary = summary.strip() or "요약 내용이 없습니다."
        self._source_path = source_path

    def _validate(self, title: str, category: str, date: str) -> None:
        if not title or not title.strip():
            raise ValueError("제목은 비어 있을 수 없습니다.")
        if category not in self.ALLOWED_CATEGORIES:
            raise ValueError(f"허용되지 않은 카테고리입니다: {category}")
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError(f"날짜는 YYYY-MM-DD 형식이어야 합니다: {date}") from exc

    @property
    def title(self) -> str:
        return self._title

    @property
    def category(self) -> str:
        return self._category

    @property
    def date(self) -> str:
        return self._date

    @property
    def tags(self) -> list[str]:
        return list(self._tags)

    @property
    def summary(self) -> str:
        return self._summary

    @property
    def source_path(self) -> str:
        return self._source_path

    def matches_tag(self, tag: str) -> bool:
        target = tag.strip().lower()
        return any(t.lower() == target for t in self._tags)


class PortfolioCatalog:
    """검증된 StudyNote 목록을 보호하고 정렬·필터링 조회를 담당하는 컬렉션 객체"""

    def __init__(self):
        self._notes: list[StudyNote] = []

    def add_note(self, note: StudyNote) -> None:
        if not isinstance(note, StudyNote):
            raise TypeError("StudyNote 객체만 등록할 수 있습니다.")
        if any(existing.source_path == note.source_path for existing in self._notes):
            raise ValueError(f"이미 등록된 파일 경로입니다: {note.source_path}")
        self._notes.append(note)

    def get_all_notes(self) -> list[StudyNote]:
        # 원본 리스트가 외부에서 변경되지 않도록 정렬된 새 리스트 반환
        return sorted(self._notes, key=lambda n: n.date, reverse=True)

    def filter_by_tag(self, tag: str) -> list[StudyNote]:
        if not tag or tag.strip().upper() == "ALL":
            return self.get_all_notes()
        return [note for note in self.get_all_notes() if note.matches_tag(tag)]

    def get_all_tags(self) -> list[str]:
        tag_set = {tag for note in self._notes for tag in note.tags}
        return sorted(tag_set)


class MarkdownNoteParser:
    """로컬 마크다운 파일을 읽어 규칙에 맞는 StudyNote 객체로 변환하는 객체"""

    KEYWORD_TAGS = {
        "Unity": ["unity", "유니티", "animator", "sprite", "prefab", "coroutine"],
        "Animation": ["애니메이팅", "스켈레톤", "skeleton", "bone", "ik", "skin"],
        "C#": ["c#", "monobehaviour", "script", "class", "interface"],
        "GameDev": ["게임", "game", "study", "스터디", "gdg"],
    }

    def load_from_directory(self, base_dir: str, catalog: PortfolioCatalog) -> None:
        for root, dirs, files in os.walk(base_dir):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for filename in sorted(files):
                if not filename.endswith(".md") or filename.upper() == "README.MD":
                    continue
                full_path = os.path.join(root, filename)
                rel_path = os.path.relpath(full_path, base_dir).replace("\\", "/")
                note = self._parse_file(full_path, rel_path, filename)
                catalog.add_note(note)

    def _parse_file(self, full_path: str, rel_path: str, filename: str) -> StudyNote:
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()

        title = self._extract_title(content, filename)
        category = "Lab" if filename.lower().startswith("lab-") else "Study Note"
        date = self._extract_date(filename)
        tags = self._extract_tags(filename + "\n" + content, category)
        summary = self._extract_summary(content)
        return StudyNote(title, category, date, tags, summary, rel_path)

    def _extract_title(self, content: str, filename: str) -> str:
        for line in content.splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                return stripped[2:].strip()
        return os.path.splitext(filename)[0]

    def _extract_date(self, filename: str) -> str:
        # 예: "2026-10-6 (1).md" -> "2026-10-06" 정규화
        match = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", filename)
        if match:
            year, month, day = map(int, match.groups())
            return f"{year:04d}-{month:02d}-{day:02d}"
        return "2026-10-01"

    def _extract_tags(self, text: str, category: str) -> list[str]:
        lowered = text.lower()
        tags = [category]
        for tag, keywords in self.KEYWORD_TAGS.items():
            if any(kw in lowered for kw in keywords):
                tags.append(tag)
        return tags

    def _extract_summary(self, content: str) -> str:
        lines = []
        for line in content.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped.startswith("```") or stripped.startswith("!"):
                continue
            cleaned = re.sub(r"[`*>|-]", "", stripped).strip()
            if cleaned:
                lines.append(cleaned)
            if len(" ".join(lines)) >= 140:
                break
        summary = " ".join(lines)
        return summary[:150] + ("..." if len(summary) > 150 else "")


class HtmlPageGenerator:
    """PortfolioCatalog의 데이터를 기반으로 정적 index.html을 생성하는 출력 객체"""

    def generate(self, catalog: PortfolioCatalog, output_path: str = "index.html") -> str:
        notes = catalog.get_all_notes()
        tags = catalog.get_all_tags()
        cards_html = self._render_cards(notes)
        buttons_html = self._render_filter_buttons(tags)

        document = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Hong Suyeon | GameDev &amp; OOP Portfolio</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; max-width: 860px; margin: 40px auto; padding: 0 20px; background: #f8fafc; color: #1e293b; line-height: 1.6; }}
    header {{ border-bottom: 2px solid #e2e8f0; padding-bottom: 20px; margin-bottom: 24px; }}
    h1 {{ margin: 0 0 8px; font-size: 1.8rem; }}
    .subtitle {{ color: #475569; margin: 0; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 24px; }}
    .filter-btn {{ border: 1px solid #cbd5e1; background: #fff; padding: 6px 14px; border-radius: 999px; cursor: pointer; font-size: 0.9rem; }}
    .filter-btn.active {{ background: #0f172a; color: #fff; border-color: #0f172a; }}
    .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; margin-bottom: 16px; box-shadow: 0 1px 2px rgba(0,0,0,0.04); }}
    .card-meta {{ font-size: 0.85rem; color: #64748b; margin-bottom: 6px; }}
    .card-title {{ margin: 0 0 10px; font-size: 1.2rem; }}
    .card-summary {{ margin: 0 0 14px; color: #334155; }}
    .tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }}
    .tag {{ background: #e2e8f0; color: #334155; padding: 2px 10px; border-radius: 6px; font-size: 0.8rem; }}
    .note-link {{ color: #2563eb; text-decoration: none; font-weight: 600; font-size: 0.9rem; }}
    .empty {{ text-align: center; padding: 40px; background: #fff; border-radius: 12px; color: #64748b; }}
  </style>
</head>
<body>
  <header>
    <h1>Hong Suyeon — GameDev &amp; Study Portfolio</h1>
    <p class="subtitle">한국외국어대학교 컴퓨터공학부 | GDG-HUFS-8th-GameDev 스터디 및 실습 아카이브 (총 {len(notes)}건)</p>
  </header>
  <nav class="filters" aria-label="태그 필터">
    {buttons_html}
  </nav>
  <main id="portfolio-list">
    {cards_html}
  </main>
  <script>
    function filterCards(tag, btn) {{
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.querySelectorAll('.card').forEach(card => {{
        const tags = card.dataset.tags.split(',');
        card.style.display = (tag === 'ALL' || tags.includes(tag)) ? 'block' : 'none';
      }});
    }}
  </script>
</body>
</html>
"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(document)
        return document

    def _render_filter_buttons(self, tags: list[str]) -> str:
        buttons = ['<button class="filter-btn active" onclick="filterCards(\'ALL\', this)">전체 보기</button>']
        for tag in tags:
            safe_tag = html.escape(tag)
            buttons.append(f'<button class="filter-btn" onclick="filterCards(\'{safe_tag}\', this)">#{safe_tag}</button>')
        return "\n    ".join(buttons)

    def _render_cards(self, notes: list[StudyNote]) -> str:
        if not notes:
            return '<div class="empty">등록된 포트폴리오 항목이 없습니다.</div>'

        items = []
        for note in notes:
            safe_title = html.escape(note.title)
            safe_category = html.escape(note.category)
            safe_date = html.escape(note.date)
            safe_summary = html.escape(note.summary)
            safe_href = quote(note.source_path)
            data_tags = html.escape(",".join(note.tags))
            tags_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in note.tags)

            items.append(f"""<article class="card" data-tags="{data_tags}">
      <div class="card-meta">[{safe_category}] · {safe_date}</div>
      <h2 class="card-title">{safe_title}</h2>
      <p class="card-summary">{safe_summary}</p>
      <div class="tags">{tags_html}</div>
      <a class="note-link" href="{safe_href}">원본 마크다운 노트 보기 →</a>
    </article>""")
        return "\n    ".join(items)


if __name__ == "__main__":
    catalog = PortfolioCatalog()
    parser = MarkdownNoteParser()
    parser.load_from_directory(".", catalog)

    generator = HtmlPageGenerator()
    generator.generate(catalog, "index.html")
    print(f"생성 완료: 총 {len(catalog.get_all_notes())}개의 항목으로 index.html을 생성했습니다.")