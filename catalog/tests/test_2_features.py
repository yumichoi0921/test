"""문제 2 회귀 테스트 — 회원가 화면에 보이는 금액은 고친 뒤에도 업무 규칙(P1~P4) 그대로다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
데이터는 notes/keep-2.md의 「정답 데이터셋」(입력 → 정답) 한 줄이 subTest 한 행이다.
골드 정가 4,350원의 장바구니는 지금 3,920원으로 틀린다(알려진 버그, 재현 C1이 맡는다). 그래서 골드 4,350원은 장바구니를 읽지 않는다.
"""

from django.test import TestCase, override_settings

from catalog.models import Order
from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class MemberPriceFeaturesTest(TestCase):
    def seen(self, price, quantity, tier, keys):
        """정가 price 상품을 tier 등급으로 quantity개 주문하는 흐름에서 keys 화면의 글자만 돌려준다."""
        product = make_product("회원가 상품", make_category("빵"), price=price)
        seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)
        return {key: seen[key] for key in keys}

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    # 경우: 일반 4,350원 → 4,350원 · 같은 상품 골드 → 3,910원 · 일반 2,995원 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        rows = [  # 정답 데이터셋 한 줄 = subTest 한 행: (등급, 정가, 수량, 화면 → 정답)
            ("basic", 4350, 1, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원"}),
            ("gold", 4350, 1, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            ("basic", 2995, 3, {"cart_unit": "2,995원", "cart_line": "8,985원", "cart_total": "8,985원",
                                "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        ]
        for tier, price, quantity, shown in rows:
            with self.subTest(tier=tier, price=price, quantity=quantity):
                seen = self.seen(price, quantity, tier, shown)  # Given · When
                self.assertEqual(seen, shown)  # Then

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    # 경우: 정가 4,350원(버릴 끝자리가 있다) → 3,910원 · 정가 5,000원(버릴 끝자리가 없다) → 4,500원
    def test_p2_gold_price_cut_and_floor(self):
        rows = [  # 4,350원의 장바구니는 지금 틀려서(C1) 읽지 않는다
            (4350, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            (5000, {"list": "4,500원", "detail": "4,500원", "cart_unit": "4,500원", "order_unit": "4,500원"}),
        ]
        for price, shown in rows:
            with self.subTest(price=price):
                seen = self.seen(price, 1, "gold", shown)  # Given · When
                self.assertEqual(seen, shown)  # Then

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    # 경우: 골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원 · 골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원
    def test_p3_line_total_and_order_total(self):
        rows = [  # (담는 상품: [(정가, 수량)], 줄 금액, 주문 금액)
            ([(4350, 2)], ["7,820원"], "7,820원"),
            ([(4350, 2), (5000, 1)], ["7,820원", "4,500원"], "12,320원"),
        ]
        for lines, line_totals, order_total in rows:
            with self.subTest(lines=lines):
                Order.objects.all().delete()
                category = make_category("빵")  # Given
                products = [(make_product("회원가 상품", category, price=price), quantity) for price, quantity in lines]
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for product, quantity in products:
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                page = self.client.post("/order/", follow=True).content.decode("utf-8")  # When
                self.assertCountEqual([row["line_total"] for row in _rows(page, "data-line")], line_totals)  # Then
                self.assertEqual(_text(page, "order-total"), order_total)
                self.assertEqual(f"{Order.objects.get().total:,}원", order_total)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    # 경우: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」
    def test_p4_banner_rate_matches_applied_rate(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10}):  # Given
            product = make_product("회원가 상품", make_category("빵"), price=4350)
            set_tier(self.client, "gold")
            for url in [f"/products/{product.slug}/", "/", "/cart/"]:
                with self.subTest(url=url):
                    page = self.client.get(url).content.decode("utf-8")  # When
                    self.assertEqual(_text(page, "member-banner"), "골드 회원 10% 할인")  # Then
