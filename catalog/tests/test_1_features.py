"""문제 1 회귀 테스트 — 상품 목록에 보이는 값은 고친 뒤에도 업무 규칙(R1~R7) 그대로다.

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
데이터는 notes/keep-1.md의 「정답 데이터셋」(입력 → 정답)대로 만든다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock, Store
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class ListScreenTestCase(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 {response.status_code}")
        return read_rows(response.content)

    def detail_rating(self, product):
        """상품 상세 화면의 리뷰 머리에 보이는 별점 글자."""
        response = self.client.get(f"/products/{product.slug}/")
        self.assertEqual(response.status_code, 200)
        found = RATING_HEAD.search(response.content.decode("utf-8"))
        self.assertIsNotNone(found, f"{product.name} 상세에서 리뷰 머리를 찾지 못함")
        return " ".join(found.group(1).split())


class ProductListFeaturesTest(ListScreenTestCase):
    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    # 경우: 판매 중 3개 + 판매 중지 1개 → 3줄, 판매 중지 상품명은 없다(목록 · 종류 필터 화면 모두)
    def test_r1_only_active_products_listed(self):
        cake = make_category("케이크", "cake", 1)
        for name in ["호두 롤", "녹차 롤", "버터 롤"]:
            make_product(name, cake)
        make_product("단종 롤", cake, is_active=False)
        for url in ["/products/", "/products/?category=cake"]:
            with self.subTest(url=url):
                shown = names(self.rows(url))
                self.assertCountEqual(shown, ["녹차 롤", "버터 롤", "호두 롤"], f"{url}: 판매 중 3개 + 중지 1개 → {len(shown)}줄 {shown}")
                self.assertNotIn("단종 롤", shown)

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    # 경우: 케이크 호두 롤 · 녹차 롤 + 식빵 우유 식빵 · 가래떡 식빵 → 녹차 롤, 호두 롤, 가래떡 식빵, 우유 식빵(종류 필터도 종류 안 이름순)
    def test_r2_category_order_then_name_order(self):
        bread = make_category("식빵", "bread", 2)  # 순서가 나중인 종류를 먼저 만든다
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("가래떡 식빵", bread)  # 이름은 케이크보다 앞서지만 종류 순서가 나중이다
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "가래떡 식빵", "우유 식빵"])
        self.assertEqual(names(self.rows("/products/?category=bread")), ["가래떡 식빵", "우유 식빵"])
        self.assertEqual(names(self.rows("/products/?category=cake")), ["녹차 롤", "호두 롤"])

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-001
    # 경우: 재료 5개 → 「달걀, 밀가루, 버터 외 2개」 · 4개 → 「밀가루, 버터, 설탕 외 1개」 · 3개 → 「밀가루, 버터, 호두」
    def test_r3_ingredients_sorted_up_to_three(self):
        cake = make_category("케이크", "cake", 1)
        # 재료를 가나다 순서가 아니게 넣는다(넣은 순서로 읽는 실수를 잡으려는 것)
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        make_product("재료 넷", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료 셋", cake, ingredients=["호두", "버터", "밀가루"])
        rows = by_name(self.rows())
        self.assertEqual(rows["재료 다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")
        self.assertEqual(rows["재료 넷"]["ingredients"], "밀가루, 버터, 설탕 외 1개")
        self.assertEqual(rows["재료 셋"]["ingredients"], "밀가루, 버터, 호두")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 영업 3·4 + 휴업 10 → 「7개」 · 영업 0 + 휴업 5 → 「품절」 · 영업 1 → 「1개」 · 재고 행 없음 → 「품절」
    def test_r4_stock_open_stores_only_and_soldout(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        suwon = make_store("수원점", is_open=False)
        make_product("합산 상품", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5])
        make_product("휴업만 상품", cake, stocks=[(main, 0), (suwon, 5)])
        make_product("한 개 상품", cake, stocks=[(main, 1)])
        make_product("재고 없는 상품", cake)
        rows = by_name(self.rows())
        self.assertEqual(rows["합산 상품"]["stock"], "7개", "영업 3 + 4 = 7개(휴업 10개는 뺀다)")
        self.assertEqual(rows["휴업만 상품"]["stock"], "품절")
        self.assertEqual(rows["한 개 상품"]["stock"], "1개")
        self.assertEqual(rows["재고 없는 상품"]["stock"], "품절")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-001
    # 경우: 보이는 4·4·5·4 + 숨김 1 → 「4.3 (4)」 · 4 19개 + 5 6개 → 「4.2 (25)」 · 4·4 → 「4.0 (2)」 · 리뷰 없음 · 숨김만 → 「리뷰 없음」
    def test_r5_rating_hidden_excluded_and_rounding(self):
        cake = make_category("케이크", "cake", 1)
        make_product("반올림 올림", cake, reviews=[4, 4, 5, 4, (1, True)])  # 17 ÷ 4 = 4.25
        make_product("반올림 내림", cake, reviews=[4] * 19 + [5] * 6)  # 106 ÷ 25 = 4.24
        make_product("정수 평균", cake, reviews=[4, 4])
        make_product("리뷰 없음 상품", cake)
        make_product("숨김만 상품", cake, reviews=[(2, True)])
        rows = by_name(self.rows())
        self.assertEqual(rows["반올림 올림"]["rating"], "4.3 (4)")
        self.assertEqual(rows["반올림 내림"]["rating"], "4.2 (25)")
        self.assertEqual(rows["정수 평균"]["rating"], "4.0 (2)")
        self.assertEqual(rows["리뷰 없음 상품"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만 상품"]["rating"], "리뷰 없음")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-002
    # 경우: 상세 화면: 보이는 4·4·5·4 + 숨김 1 → 「4.3 (4)」 · 리뷰 없음 → 「리뷰 없음」 · 숨김만 → 「리뷰 없음」
    def test_r5_detail_rating_same_as_list(self):
        cake = make_category("케이크", "cake", 1)
        up = make_product("반올림 올림", cake, reviews=[4, 4, 5, 4, (1, True)])
        none = make_product("리뷰 없음 상품", cake)
        hidden = make_product("숨김만 상품", cake, reviews=[(2, True)])
        self.assertEqual(self.detail_rating(up), "4.3 (4)")
        self.assertEqual(self.detail_rating(none), "리뷰 없음")
        self.assertEqual(self.detail_rating(hidden), "리뷰 없음")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다 (R6) · F-CATALOG-006 · T-CATALOG-006-FUNC-001
    # 경우: slug cake-001 호두 롤 · cake-002 녹차 롤 → 링크 /products/cake-001/ · /products/cake-002/, 열면 그 상품 상세
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake, slug="cake-001")
        make_product("녹차 롤", cake, slug="cake-002")
        rows = by_name(self.rows())
        self.assertEqual(rows["호두 롤"]["href"], "/products/cake-001/")
        self.assertEqual(rows["녹차 롤"]["href"], "/products/cake-002/")
        for name in ["호두 롤", "녹차 롤"]:
            response = self.client.get(rows[name]["href"])
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, f'<h1 id="product-name">{name}</h1>', html=True)

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) · F-CATALOG-007 · T-CATALOG-007-FUNC-001
    # 경우: 본점 3 + 강남점 4 → 「7개」, 본점 3 → 8 → 「12개」, 강남점 휴업 → 「8개」, 별점 5 리뷰 추가 → 「4.4 (5)」, 그 리뷰 숨김 → 「4.3 (4)」
    def test_r7_changes_visible_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4, 4, 5, 4])

        def shown():
            row = self.rows()[0]
            return row["stock"], row["rating"]

        self.assertEqual(shown(), ("7개", "4.3 (4)"))
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        self.assertEqual(shown()[0], "12개", "본점 재고 3 → 8로 바꾼 뒤: 8 + 4 = 12개")
        Store.objects.filter(pk=gangnam.pk).update(is_open=False)
        self.assertEqual(shown()[0], "8개", "강남점을 휴업으로 바꾼 뒤: 본점 8개만")
        added = Review.objects.create(product=product, rating=5)
        self.assertEqual(shown()[1], "4.4 (5)", "별점 5 리뷰를 더한 뒤: 22 ÷ 5 = 4.4")
        Review.objects.filter(pk=added.pk).update(is_hidden=True)
        self.assertEqual(shown()[1], "4.3 (4)", "더한 리뷰를 숨긴 뒤: 17 ÷ 4 = 4.25 → 4.3")
