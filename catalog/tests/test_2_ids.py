"""ID 검사 — 기능 ID · 테스트 ID가 형식 · 중복 · 매핑(notes/FEATURE_MAP.md)과 테스트 주석 사이에서 어긋나지 않는다.

공통 로직은 catalog/tests/ids.py. 이 파일에는 두 묶음이 있다.
  1. IdCheckTest      — 지금 저장소(문제 1 · 2 · 공통, catalog 앱)를 검사한다. 테스트 칸이 빈 행은 건너뛴다.
  2. IdCheckLogicTest — 검사 로직 자체: 어긋남을 잡는 경우와 통과하는 경우(가짜 매핑 · 가짜 테스트 주석으로 확인한다).
문제 3(reservations 앱)은 reservations/tests/test_3_ids.py가 본다. 이 파일은 기능 테스트가 아니라 ID 검사라 검증 기준의 번호(P1 …)를 쓰지 않는다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

PROBLEMS = (0, 1, 2)  # 0 = 공통(test_smoke.py)


class IdCheckTest(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.rows = ids.read_map()

    def assertNoErrors(self, errors):
        self.assertEqual(errors, [], " — " + " / ".join(errors))

    def test_ids_map_has_rows(self):
        self.assertTrue(self.rows, "notes/FEATURE_MAP.md의 「기능 매핑」 표에서 행을 읽지 못했다")

    def test_ids_format(self):
        self.assertNoErrors(ids.format_errors(self.rows))

    def test_ids_no_duplicates(self):
        self.assertNoErrors(ids.duplicate_errors(self.rows))

    def test_ids_map_and_test_comments_match(self):
        for problem in PROBLEMS:
            with self.subTest(problem=problem):
                self.assertNoErrors(ids.comment_errors(self.rows, problem))


MAP_TEXT = """# 시험용 매핑

## 기능 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `a.py:f` | T-PRICING-004-FUNC-001 → test_p4_banner (할인율 10% → 「골드 회원 10% 할인」) | 2 · P4 |
| F-PRICING-005 | 아직 테스트를 만들기 전인 기능 | `b.py:g` |  | 2 · P5 |
| F-COMMON-001 | 화면이 열린다 | `c.py:h` | T-COMMON-001-FUNC-001 → test_pages_open (홈 → 응답 200) | 공통 |
"""
FEATURE = "# 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001"
CASE = "# 경우: 할인율 10% → 「골드 회원 10% 할인」"


def banner_test(block=(FEATURE, CASE), name="test_p4_banner"):
    return [("test_2_features.py", 10, name, list(block))]


class IdCheckLogicTest(SimpleTestCase):
    """검사 로직이 어긋남을 잡고(실패해야 할 때), 맞는 것은 통과시킨다(통과해야 할 때)."""

    def setUp(self):
        self.rows = ids.parse_map(MAP_TEXT)

    def check(self, functions, problem=2, keep_lines=()):
        return ids.comment_errors(self.rows, problem, functions=functions, keep_lines=list(keep_lines))

    def assertCaught(self, errors, *words):
        self.assertTrue(errors, "어긋남을 잡지 못했다")
        text = " / ".join(errors)
        for word in words:
            self.assertIn(word, text)

    # --- 통과하는 경우 ---

    def test_logic_good_map_and_comments_pass(self):
        self.assertEqual(ids.format_errors(self.rows), [])
        self.assertEqual(ids.duplicate_errors(self.rows, functions=banner_test()), [])
        self.assertEqual(self.check(banner_test()), [])

    def test_logic_row_without_tests_is_skipped(self):
        # F-PRICING-005는 테스트 칸이 비어 있다 — 그 행 때문에 실패하지 않는다
        self.assertEqual(self.rows[1]["tests"], [])
        self.assertEqual(self.check(banner_test()), [])

    def test_logic_common_problem_zero(self):
        common = [("test_smoke.py", 9, "test_pages_open", ["# 기능: 화면이 열린다 (공통) · F-COMMON-001 · T-COMMON-001-FUNC-001", "# 경우: 홈 → 응답 200"])]
        self.assertEqual(self.check(common, problem=0), [])

    def test_logic_keep_lines_skipped_before_problem_is_mapped(self):
        # 문제 3의 행이 매핑에 없으면 체크리스트의 ID는 아직 대조하지 않는다
        self.assertEqual(self.check([], problem=3, keep_lines=["- ★ F-PICKUP-002 아직 매핑 전"]), [])

    # --- 잡는 경우 ---

    def test_logic_catches_missing_feature_comment(self):
        self.assertCaught(self.check(banner_test(block=(CASE,))), "「# 기능:", "주석이 없다")

    def test_logic_catches_missing_case_line(self):
        self.assertCaught(self.check(banner_test(block=(FEATURE,))), "「# 경우:", "주석이 없다")

    def test_logic_catches_case_line_without_arrow(self):
        self.assertCaught(self.check(banner_test(block=(FEATURE, "# 경우: 할인율 10%"))), "「→」가 없다")

    def test_logic_catches_case_text_differs_from_map(self):
        # 「→」는 있지만 매핑의 「경우 → 정답」과 글이 다르다
        self.assertCaught(self.check(banner_test(block=(FEATURE, "# 경우: 할인율 15% → 「골드 회원 15% 할인」"))), "매핑의 「경우 → 정답」과 다르다")

    def test_logic_ignores_whitespace_difference_in_case(self):
        spaced = "# 경우:   할인율 10%   →  「골드 회원 10% 할인」"
        self.assertEqual(self.check(banner_test(block=(FEATURE, spaced))), [])

    def test_logic_catches_empty_case_line(self):
        self.assertCaught(self.check(banner_test(block=(FEATURE, "# 경우:"))), "비었거나")

    def test_logic_catches_test_id_not_in_map(self):
        wrong = FEATURE.replace("T-PRICING-004-FUNC-001", "T-PRICING-004-FUNC-009")
        self.assertCaught(self.check(banner_test(block=(wrong, CASE))), "T-PRICING-004-FUNC-009", "매핑에 없다")

    def test_logic_catches_renamed_function(self):
        # 함수 이름이 바뀌었는데 매핑은 그대로
        self.assertCaught(self.check(banner_test(name="test_p4_banner_renamed")), "test_p4_banner의 ID다", "그 이름의 테스트가 없다")

    def test_logic_catches_feature_id_mismatch(self):
        wrong = FEATURE.replace("F-PRICING-004", "F-PRICING-005")
        self.assertCaught(self.check(banner_test(block=(wrong, CASE))), "F-PRICING-005", "다르다")

    def test_logic_catches_ref_code_mismatch(self):
        wrong = FEATURE.replace("(P4)", "(P3)")
        self.assertCaught(self.check(banner_test(block=(wrong, CASE))), "(P3)", "검증 기준 번호")

    def test_logic_catches_wrong_problem(self):
        self.assertCaught(self.check(banner_test(), problem=3), "다른 문제")

    def test_logic_catches_feature_line_shape(self):
        self.assertCaught(self.check(banner_test(block=("# 기능: 번호 없이 이름만", CASE))), "꼴이 아니다")

    def test_logic_catches_map_test_without_function(self):
        self.assertCaught(self.check([]), "test_p4_banner", "그 이름의 테스트가 없다")

    def test_logic_catches_keep_id_not_in_map(self):
        self.assertCaught(self.check(banner_test(), keep_lines=["- ★ F-PRICING-009 매핑에 없는 기능"]), "F-PRICING-009")

    def test_logic_catches_duplicate_ids(self):
        twice = banner_test() + [("test_2_features.py", 20, "test_p4_other", [FEATURE, CASE])]
        self.assertCaught(ids.duplicate_errors(self.rows, functions=twice), "테스트 주석의 ID가 중복")
        self.assertCaught(ids.duplicate_errors(self.rows + [self.rows[0]], functions=[]), "기능 ID가 중복", "테스트 ID가 중복")

    def test_logic_catches_bad_id_format(self):
        bad = ids.parse_map(MAP_TEXT.replace("F-PRICING-004", "F-PRICE-4").replace("T-PRICING-004-FUNC-001", "T-PRICING-004-UNIT-001"))
        self.assertCaught(ids.format_errors(bad), "기능 ID 형식이 아니다", "테스트 ID 형식이 아니다")

    def test_logic_catches_test_id_of_other_feature(self):
        bad = ids.parse_map(MAP_TEXT.replace("T-PRICING-004-FUNC-001", "T-PRICING-005-FUNC-001"))
        self.assertCaught(ids.format_errors(bad), "그 행의 기능", "다르다")

    def test_logic_catches_map_test_without_case(self):
        bad = ids.parse_map(MAP_TEXT.replace(" (할인율 10% → 「골드 회원 10% 할인」)", ""))
        self.assertCaught(ids.format_errors(bad), "테스트 칸을 읽을 수 없다")

    def test_logic_catches_map_case_without_arrow(self):
        bad = ids.parse_map(MAP_TEXT.replace("(할인율 10% → 「골드 회원 10% 할인」)", "(할인율 10%)"))
        self.assertCaught(ids.format_errors(bad), "「경우 → 정답」 꼴이 아니다")
