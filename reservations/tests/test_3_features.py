"""문제 3 회귀 테스트 — 픽업 예약의 접수 · 거절은 고친 뒤에도 업무 규칙(RP2~RP6 · 제약 1~2) 그대로다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
데이터는 notes/keep-3.md의 「정답 데이터셋」(입력 → 정답)대로 만든다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 상품 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00(서울).
픽업 날짜는 화~토로 잡는다(월요일 · 일요일은 휴무 요일 판정 — 재현 테스트 C1이 맡는다).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
DONE = "예약 완료"  # 접수되면 결과 문구가 이 말로 시작한다
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupScreenTestCase(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug="walnut-campagne")

    def assertShown(self, result, expected):
        """접수는 확인 번호가 붙으므로 앞부분만, 거절 안내는 글자 그대로 비교한다."""
        if expected == DONE:
            self.assertTrue(result["ok"], f"규칙대로면 예약 완료인데 화면: {result['message']}")
        else:
            self.assertEqual(result["message"], expected)


class PickupFeaturesTest(PickupScreenTestCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    # 경우: 수요일 11:00, 2개 → 「예약 완료」 · 예약 1건 · 알림 1건
    def test_ok_accepted_reservation_saves_one_reservation_and_one_notification(self):
        # Given: 규칙을 모두 지키는 수요일 11:00, 2개
        # When
        with frozen_now(NOW):
            result = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-02", "11:00")
        # Then
        self.assertShown(result, DONE)
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    # 경우: 19:30 → 예약 완료 · 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」 · 08:00 → 예약 완료 · 07:59 → 같은 안내로 거절
    def test_rp2_pickup_time_within_hours_until_30_minutes_before_closing(self):
        for pickup_time, expected in [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()  # Given
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-02", pickup_time)
                self.assertShown(result, expected)  # Then
                if expected != DONE:
                    self.assertEqual(saved_counts(), before)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    # 경우: 지금이 14:00일 때 16:00 → 예약 완료 · 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」
    def test_rp3_pickup_from_two_hours_after_now(self):
        for pickup_time, expected in [("16:00", DONE), ("15:59", MSG_LEAD)]:
            with self.subTest(pickup_time=pickup_time):
                before = saved_counts()  # Given
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, "walnut-campagne", 2, "2026-12-01", pickup_time)
                self.assertShown(result, expected)  # Then
                if expected != DONE:
                    self.assertEqual(saved_counts(), before)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    # 경우: 지금이 12-01일 때 12-08(7일째) 11:00 → 예약 완료 · 12-09 11:00 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」 · 11-30 11:00 → 같은 안내로 거절
    def test_rp4_pickup_date_within_seven_days_from_today(self):
        for pickup_date, expected in [("2026-12-08", DONE), ("2026-12-09", MSG_DAYS), ("2026-11-30", MSG_DAYS)]:
            with self.subTest(pickup_date=pickup_date):
                before = saved_counts()  # Given
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, "walnut-campagne", 2, pickup_date, "11:00")
                self.assertShown(result, expected)  # Then
                if expected != DONE:
                    self.assertEqual(saved_counts(), before)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    # 경우: 1개 → 예약 완료 · 10개 → 예약 완료 · 11개 → 「한 번에 1~10개까지 예약할 수 있습니다.」 · 0개 → 같은 안내로 거절
    def test_rp5_quantity_one_to_ten_only(self):
        for quantity, expected in [(1, DONE), (10, DONE), (11, MSG_QUANTITY), (0, MSG_QUANTITY)]:
            with self.subTest(quantity=quantity):
                before = saved_counts()  # Given
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, "2026-12-02", "11:00")
                self.assertShown(result, expected)  # Then
                if expected != DONE:
                    self.assertEqual(saved_counts(), before)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    # 경우: 한도 12개, 같은 날 같은 시각 11:00에 10개가 있을 때 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 · 2개 → 예약 완료 · 다른 날 11:00에 10개가 있을 때 10개 → 예약 완료
    def test_rp6_same_time_over_daily_limit_is_rejected_with_remaining_quantity(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given: 하루 한도 12개
        # (먼저 있는 예약 날짜, 이번 예약 날짜, 이번 수량, 정답)
        for prior_date, new_date, quantity, expected in [
            ("2026-12-02", "2026-12-02", 3, MSG_OVER_2),
            ("2026-12-03", "2026-12-03", 2, DONE),
            ("2026-12-05", "2026-12-04", 10, DONE),
        ]:
            with self.subTest(prior_date=prior_date, new_date=new_date, quantity=quantity):
                with frozen_now(NOW):
                    prior = reserve(self.client, self.store, "walnut-campagne", 10, prior_date, "11:00")  # Given: 먼저 있는 10개
                    self.assertShown(prior, DONE)
                    before = saved_counts()
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, new_date, "11:00")  # When
                self.assertShown(result, expected)  # Then
                if expected != DONE:
                    self.assertEqual(saved_counts(), before)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    # 경우: 11개 + 12-09 07:00 → 수량 안내 · 2개 + 12-09 19:45 → 날짜 안내 · 2개 + 오늘 07:00 → 영업시간 안내 · 한도 12개에 오늘 17:00 10개가 있을 때 3개 + 오늘 15:30 → 2시간 안내
    def test_prio_only_highest_priority_message_is_shown(self):
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # Given: 하루 한도 12개
        # (이번 수량, 날짜, 시각, 정답) — 수량 → 날짜 범위 → 영업시간 → 2시간 → 한도 순서(제약 1, 휴무가 끼지 않는 조합)
        for quantity, pickup_date, pickup_time, expected in [
            (11, "2026-12-09", "07:00", MSG_QUANTITY),
            (2, "2026-12-09", "19:45", MSG_DAYS),
            (2, "2026-12-01", "07:00", MSG_HOURS),
            (3, "2026-12-01", "15:30", MSG_LEAD),
        ]:
            with self.subTest(quantity=quantity, pickup_date=pickup_date, pickup_time=pickup_time):
                with frozen_now(NOW):
                    if expected == MSG_LEAD:  # Given: 같은 날 17:00에 10개가 있어 한도도 어긴다
                        self.assertShown(reserve(self.client, self.store, "walnut-campagne", 10, "2026-12-01", "17:00"), DONE)
                    before = saved_counts()
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, pickup_date, pickup_time)  # When
                self.assertEqual(result["message"], expected)  # Then
                self.assertEqual(saved_counts(), before)

    # 기능: 예약 화면 아래 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도를 보여 준다 (NEW) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    # 경우: 한도 12개 상품 12-02 11:00 10개 + 12:00 2개 → 합계 12개 · 한도 12개 · 12-03 3개 → 합계 3개 · 한도 12개 · 한도 행 없는 상품 12-02 5개 → 합계 5개 · 한도 20개 · 「한도 초과」 없음
    def test_new_status_table_shows_daily_total_and_limit(self):
        # Given: 한도 12개인 상품(12-02 11:00 10개 + 12:00 2개, 12-03 3개)과 한도 행이 없는 상품(12-02 5개)의 예약
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)
        other = make_product("우유 식빵", make_category("식빵", "loaf"), slug="milk-loaf")
        with frozen_now(NOW):
            for slug, quantity, pickup_date, pickup_time in [
                ("walnut-campagne", 10, "2026-12-02", "11:00"),
                ("walnut-campagne", 2, "2026-12-02", "12:00"),
                ("walnut-campagne", 3, "2026-12-03", "11:00"),
                (other.slug, 5, "2026-12-02", "11:00"),
            ]:
                self.assertShown(reserve(self.client, self.store, slug, quantity, pickup_date, pickup_time), DONE)
            # When: 예약 화면을 연다
            html = self.client.get("/reservations/new/").content.decode("utf-8")
        # Then: 표의 합계 · 한도 글자
        totals = re.findall(r'data-col="total">\s*(.*?)\s*</td>', html, flags=re.S)
        limits = re.findall(r'data-col="limit">\s*(.*?)\s*</td>', html, flags=re.S)
        rows = list(zip(totals, limits))
        self.assertEqual(len(rows), 3, f"합계 행 {rows}")
        for expected in [("12개", "12개"), ("3개", "12개"), ("5개", "20개")]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(total=expected[0], limit=expected[1]):
                self.assertIn(expected, rows)
        self.assertNotIn("한도 초과", html)
