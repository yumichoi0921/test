"""문제 1 재현 테스트 — 목록을 여는 쿼리 수가 상품 수에 비례해 늘어난다(고치기 전에는 실패가 정상).

통과 조건: 상품 5개일 때와 25개일 때 /products/ 를 한 번 열 때의 쿼리 수가 같고(증가 0) 8개 이하.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8


class ListQueryCountTest(TestCase):
    def query_count(self):
        self.client.get("/products/")  # 첫 요청에만 드는 준비 쿼리가 섞이지 않게 한 번 연다
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    def counts(self):
        category = make_category("대량", "bulk", 99)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        few = self.query_count()
        make_products(20, category, stores)
        many = self.query_count()
        return few, many

    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-008 · T-CATALOG-008-REG-001
    # 경우: 상품 5개 → 20개를 더해 25개 → 목록을 여는 쿼리 수가 같다(증가 0)
    def test_g1_query_count_does_not_grow_with_products(self):
        few, many = self.counts()
        self.assertEqual(
            few, many, f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)"
        )

    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-008 · T-CATALOG-008-REG-002
    # 경우: 상품 5개 · 25개 → 목록을 여는 쿼리가 8개 이하
    def test_g1_query_count_at_most_eight(self):
        few, many = self.counts()
        self.assertLessEqual(
            max(few, many), MAX_QUERIES, f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개(기준 {MAX_QUERIES}개 이하)"
        )
