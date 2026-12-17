"""ID 검사 — 기능 ID · 테스트 ID가 형식 · 중복 · 매핑(notes/FEATURE_MAP.md)과 테스트 주석 사이에서 어긋나지 않는다(문제 3, reservations 앱).

공통 로직은 catalog/tests/ids.py, 검사 로직 자체의 자체 테스트는 catalog/tests/test_2_ids.py에 있다.
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다. 이 파일은 기능 테스트가 아니라 ID 검사라 검증 기준의 번호(RP1 …)를 쓰지 않는다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

PROBLEM = 3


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
        self.assertNoErrors(ids.comment_errors(self.rows, PROBLEM))
