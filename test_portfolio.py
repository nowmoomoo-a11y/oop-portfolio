import os
import tempfile
import unittest
from portfolio_generator import HtmlPageGenerator, MarkdownNoteParser, PortfolioCatalog, StudyNote


class TestPortfolioOOP(unittest.TestCase):
    def setUp(self):
        self.catalog = PortfolioCatalog()
        self.note1 = StudyNote(
            title="스켈레톤 애니메이팅 실습 #1",
            category="Lab",
            date="2026-10-06",
            tags=["Lab", "Unity", "Animation"],
            summary="2D 캐릭터 본 리깅 및 스켈레톤 애니메이션 기초 실습",
            source_path="lab-스켈레톤 애니메이팅#1.md",
        )
        self.note2 = StudyNote(
            title="Unity C# 코루틴과 상태 패턴",
            category="Study Note",
            date="2026-11-19",
            tags=["Study Note", "Unity", "C#"],
            summary="프레임 기반 비동기 처리와 객체 상태 분리 학습 기록",
            source_path="Fall-Study-notes/2026-11-19.md",
        )

    def test_1_normal_operation(self):
        """1. 정상 동작: 유효한 항목 등록, 최신순 정렬, 태그 필터링 및 HTML 생성 확인"""
        self.catalog.add_note(self.note1)
        self.catalog.add_note(self.note2)

        all_notes = self.catalog.get_all_notes()
        self.assertEqual(len(all_notes), 2)
        self.assertEqual(all_notes[0].date, "2026-11-19")  # 최신순 정렬 확인

        anim_notes = self.catalog.filter_by_tag("Animation")
        self.assertEqual(len(anim_notes), 1)
        self.assertEqual(anim_notes[0].title, "스켈레톤 애니메이팅 실습 #1")

    def test_2_boundary_and_exception(self):
        """2. 경계·예외 상황: 빈 제목·잘못된 날짜 거부, 검색 결과 0건 및 빈 목록 처리 확인"""
        with self.assertRaises(ValueError):
            StudyNote("", "Lab", "2026-10-06", ["Unity"], "요약", "empty.md")

        with self.assertRaises(ValueError):
            StudyNote("잘못된 날짜 테스트", "Lab", "2026-99-99", ["Unity"], "요약", "bad-date.md")

        # 빈 카탈로그 HTML 생성 시 안내 문구 출력 확인
        empty_catalog = PortfolioCatalog()
        generator = HtmlPageGenerator()
        with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as tmp:
            tmp_path = tmp.name
        try:
            html_out = generator.generate(empty_catalog, tmp_path)
            self.assertIn("등록된 포트폴리오 항목이 없습니다.", html_out)
        finally:
            os.remove(tmp_path)

    def test_3_state_preservation(self):
        """3. 상태 유지: 필터 조회 및 반환 리스트 조작 후에도 원본 목록 상태가 유지되는지 확인"""
        self.catalog.add_note(self.note1)
        self.catalog.add_note(self.note2)

        filtered = self.catalog.filter_by_tag("Animation")
        self.assertEqual(len(filtered), 1)

        # 반환된 리스트를 외부에서 비워도 원본 컬렉션은 유지되어야 함
        returned_list = self.catalog.get_all_notes()
        returned_list.clear()

        restored = self.catalog.filter_by_tag("ALL")
        self.assertEqual(len(restored), 2)

    def test_4_extension_with_real_markdown_files(self):
        """4. 확장·변경: 생성기 코드 수정 없이 실제 마크다운 파일 파싱 및 HTML 생성 확인"""
        parser = MarkdownNoteParser()
        parser.load_from_directory(".", self.catalog)

        # 기존 백업된 5개의 스터디/실습 마크다운 파일이 모두 자동 인식되는지 확인
        self.assertGreaterEqual(len(self.catalog.get_all_notes()), 5)

        generator = HtmlPageGenerator()
        html_out = generator.generate(self.catalog, "index.html")
        self.assertIn("Hong Suyeon", html_out)
        self.assertIn("lab-%EC%8A%A4%EC%BC%88%EB%A0%88%ED%86%A4", html_out)


if __name__ == "__main__":
    unittest.main(verbosity=2)