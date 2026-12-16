# 객체지향 프로그래밍 기반 포트폴리오 개선사항

기존 1차 포트폴리오 저장소(`nowmoomoo-a11y.github.io`)에 흩어져 있던 마크다운 스터디 노트 및 실습 기록을 객체지향 프로그래밍(Python)으로 구조화하여 정적 웹페이지(`index.html`)를 자동 생성하도록 개선하였습니다.

---

## 1. 실행 및 사이트 반영 방법

### 요구 환경
- Python 3.10 이상 (표준 라이브러리만 사용)

### 실행 절차
1. 저장소의 루트 디렉터리에서 포트폴리오 생성기를 실행해 `index.html`을 생성한다.
   ```bash
   python portfolio_generator.py
   ```
2. 테스트를 실행하여 정상·예외·상태 유지·확장 동작을 검증한다.
   ```bash
   python -m unittest test_portfolio.py -v
   ```
3. 생성된 `index.html`을 깃허브 원격 저장소에 푸시하고,   저장소의 `Settings > Pages`에서 `main` 브랜치를 배포 소스로 지정해 웹 페이지에 반영한다.

---

## 2. 개선 전후 비교

- **1차 과제:** 
[Initial commit: 1차 포트폴리오 원본 백업 (`941aeba`)](https://github.com/nowmoomoo-a11y/oop-portfolio/commit/941aeba)
- **이전 방식:**
  - 루트와 `Fall-Study-notes/` 폴더에 마크다운 파일만 개별 업로드되어 있어 방문자가 전체 학습 이력을 한눈에 탐색하거나 주제별로 모아볼 수 없었다.
  - 파일을 올릴 때 옳바른 양식대로 업로드 됐는지 검증할 절차가 없었다.
- **변경 방식:**
  - 항목의 데이터와 규칙을 관리하는 `StudyNote`, 컬렉션 보호 및 필터링을 담당하는 `PortfolioCatalog`, 마크다운 파싱을 담당하는 `MarkdownNoteParser`, HTML 생성을 담당하는 `HtmlPageGenerator`로 책임을 분리함.
  - 새 스터디 노트(`.md`)를 추가하고 `portfolio_generator.py`를 실행하기만 하면 데이터 검증과 `index.html` 갱신이 자동으로 수행된다!
---

## 3. 객체지향 설계 설명

### ① 어떤 기능을 왜 개선했는가?
- **개선 기능:** 마크다운 기반 스터디·실습 노트 데이터의 유효성 검증, 태그 기반 분류와 탐색, 정적 포트폴리오 웹 페이지 자동 생성 기능을 구현하였다.
- **개선 이유:** 스터디 노트 파일이 늘어날 때마다 HTML 카드를 수작업으로 복제·수정하면 누락이나 형식 오류가 발생하기 쉽다는 점을 인지하였고 이에따라 데이터 검증 규칙과 HTML 렌더링 책임을 분리하여 페이지 유효성을 올리고자 하였다.

### ② 주요 객체는 각각 무엇을 담당하고 어떻게 협력하는가?
1. **`StudyNote` (개별 항목 객체):** 제목(`title`), 분류(`category`), 작성일(`date`), 태그(`tags`), 요약(`summary`), 원본 경로(`source_path`) 상태를 캡슐화한다. 생성 시 제목 공백 여부, 허용된 카테고리 여부, `YYYY-MM-DD` 날짜 형식을 스스로 검증하며, `matches_tag()`로 자신의 태그 일치 여부를 판단한다.
2. **`PortfolioCatalog` (목록 관리 객체):** 검증된 `StudyNote` 객체들을 내부 리스트(`_notes`)에 보관하며 중복 경로 등록을 차단한다. `get_all_notes()`는 날짜 최신순 정렬본을 반환하고, `filter_by_tag()`는 각 `StudyNote`의 `matches_tag()`에 판단을 위임해 조건에 맞는 새 목록을 반환한다.
3. **`MarkdownNoteParser` (입력 파싱 객체):** 디렉터리 내 `.md` 파일을 순회하며 제목·날짜(예: `2026-10-6 (1).md` → `2026-10-06` 정규화)·키워드 태그·요약을 추출해 `StudyNote`를 생성하고 `PortfolioCatalog`에 등록한다.
4. **`HtmlPageGenerator` (출력 생성 객체):** `PortfolioCatalog`에서 조회한 목록을 받아 HTML 특수문자 이스케이프(`html.escape`) 및 경로 인코딩(`urllib.parse.quote`)을 적용한 `index.html`을 생성한다.

- **협력 흐름:** `MarkdownNoteParser`가 파일을 읽어 `StudyNote` 생성 요청 → `StudyNote`가 규칙 검증 후 인스턴스화 → `PortfolioCatalog.add_note()`에 등록 → `HtmlPageGenerator.generate()`가 `PortfolioCatalog`에 목록과 태그를 요청해 최종 `index.html` 출력

### ③ 어떤 객체지향 개념을 어디에 적용했는가?
- **캡슐화와 정보 은닉:** `StudyNote`와 `PortfolioCatalog`의 내부 속성을 비공개(`_title`, `_notes` 등)로 선언하고 `@property` 및 방어적 복사본 반환(`list(self._tags)`, 정렬된 새 리스트 반환)을 적용해 외부 코드가 내부 상태를 임의로 훼손하지 못하도록 보호하였음.
- **단일 책임 원칙(SRP)과 합성(Composition):** 데이터 규칙(`StudyNote`), 데이터 보관·탐색(`PortfolioCatalog`), 파일 파싱(`MarkdownNoteParser`), 화면 출력(`HtmlPageGenerator`)의 변경 이유를 분리하였음. 불필요한 깊은 상속 계층 대신 객체 간 협력(합성)을 선택해 테스트와 유지보수를 단순하게 유지하였음.

### ④ 실제로 어떤 동작을 확인했는가? (`test_portfolio.py` 실행 결과)

| 확인 유형 | 입력 및 요청 조건 | 예상 결과 | 실제 확인 결과 |
| :--- | :--- | :--- | :--- |
| **정상 동작** | 유효한 `StudyNote` 2건 등록 후 최신순 조회 및 `Animation` 태그 필터 요청 | 최신 날짜(`2026-11-19`) 우선 정렬 및 일치 항목 1건 반환 | 예상대로 2건 정렬 및 1건 필터링 통과 (`test_1_normal_operation` OK) |
| **경계·예외 상황** | 빈 제목(`""`) 또는 잘못된 날짜(`2026-99-99`)로 `StudyNote` 생성 시도 / 빈 카탈로그 HTML 생성 | `ValueError` 예외 발생으로 잘못된 데이터 거부 / 빈 목록 안내 문구 출력 | `ValueError` 정상 발생 및 안내 문구 HTML 포함 확인 (`test_2_boundary_and_exception` OK) |
| **상태 유지** | 태그 필터링 수행 후 반환된 리스트를 외부에서 `.clear()`로 비운 뒤 전체 목록 재조회 | 외부 리스트 조작과 무관하게 원본 2건이 그대로 복원됨 | 원본 2건 정상 유지 확인 (`test_3_state_preservation` OK) |
| **확장·변경** | 생성기 코드 수정 없이 기존 백업 마크다운 파일 5개를 디렉터리에서 일괄 파싱 및 HTML 생성 | 5개 항목 자동 인식 및 특수문자(`#`, 공백) 포함 경로가 인코딩된 `index.html` 생성 | 5건 인식 및 `index.html` 정상 생성 확인 (`test_4_extension_with_real_markdown_files` OK) |

### ⑤ 다른 방법과 비교한 이점·비용·한계는 무엇인가?
- **이점:** HTML 문자열을 직접 수정하는 방식에 비해 잘못된 데이터(빈 제목, 잘못된 날짜, HTML 태그 깨짐)가 페이지에 반영되는 것을 사전에 차단하며, 새 `.md` 파일 추가 시 코드 수정 없이 페이지가 자동 갱신된다.
- **비용:** 초기 클래스 설계 및 단위 테스트 코드 작성 시간이 추가로 소요됨.
- **한계:** 로컬에서 Python 스크립트를 실행해 정적 HTML을 빌드하는 방식이므로, 웹 브라우저에서 방문자가 직접 새 글을 작성·저장하는 실시간 서버 기능은 지원하지 않는다.

---

## 4. 출처 및 참고 자료
- 기존 1차 포트폴리오 콘텐츠: [nowmoomoo-a11y.github.io](https://github.com/nowmoomoo-a11y/nowmoomoo-a11y.github.io) 내 `GDG-HUFS-8th-GameDev` 스터디 노트 및 스켈레톤 애니메이팅 실습 기록