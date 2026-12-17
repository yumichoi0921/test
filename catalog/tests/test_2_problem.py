"""문제 2 재현 테스트 — 골드 회원 금액이 화면마다 다르다(고치기 전에는 실패가 정상).

통과 조건: C1 장바구니 단가 = 상세 회원가 · 장바구니 합계 = 주문 금액, G1 할인율을 15%로 덮어쓰면 다섯 화면이 모두 따름,
G2 할인율 설정 참조 1곳 · 하드코딩 0곳.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def gold_screens(self):
        """골드 등급이 정가 4,350원 상품(호두 깜빠뉴와 같은 값) 2개를 담아 주문까지 가는 흐름에서 보인 글자."""
        product = make_product("호두 깜빠뉴 같은 값", make_category("빵"), price=4350)
        return screen_prices(self.client, product.slug, quantity=2, tier="gold")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    # 경우: 골드, 정가 4,350원 2개 → 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
    def test_c1_cart_unit_same_as_detail_price(self):
        seen = self.gold_screens()  # Given · When
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} · 상세 회원가 {seen['detail']}")  # Then
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} · 주문 금액 {seen['order_total']}")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    # 경우: 할인율 15%로 덮어쓰기, 골드 4,350원 2개 → 목록 · 상세 · 장바구니 · 주문 3,690원, 배너 「골드 회원 15% 할인」(5/5)
    def test_g1_all_screens_follow_rate_setting(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given
            seen = self.gold_screens()  # When
        report = follow_report(seen)
        self.assertTrue(all(ok for ok, _ in report.values()), describe_follow(report))  # Then

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    # 경우: 앱 화면 코드 → 설정 참조 1곳 · 하드코딩 0곳
    def test_g2_rate_read_in_one_place_without_literals(self):
        found = source_report()  # Given · When
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳: {found['setting_reads']}")  # Then
        self.assertEqual(found["literals"], [], f"하드코딩 {len(found['literals'])}곳: {found['literals']}")
