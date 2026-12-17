"""문제 3 재현 테스트 — 휴무 요일 판정과 하루 한도 합계가 업무 규칙(RP1 · RP6)대로여야 한다.

지금은 틀리는 알려진 버그라 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다. 지금 화면 값을 정답으로 옮기지 않는다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 상품 호두 깜빠뉴(본점 하루 한도 12개), 지금 = 2026-12-01(화) 14:00(서울).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
DONE = "예약 완료"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblemTestCase(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread"), slug="walnut-campagne")
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def assertShown(self, result, expected):
        if expected == DONE:
            self.assertTrue(result["ok"], f"규칙대로면 예약 완료인데 화면: {result['message']}")
        else:
            self.assertEqual(result["message"], expected)


class PickupProblemTest(PickupProblemTestCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    # 경우: 월요일 12-07 11:00, 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」 · 예약 0건 · 일요일 12-06 11:00, 2개 → 예약 완료
    def test_c1_closed_weekday_rejected_and_other_weekday_accepted(self):
        for pickup_date, expected in [("2026-12-07", MSG_CLOSED), ("2026-12-06", DONE)]:  # 정답 데이터셋 한 줄 = subTest 한 행
            with self.subTest(pickup_date=pickup_date):
                before = saved_counts()  # Given
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, "walnut-campagne", 2, pickup_date, "11:00")
                self.assertShown(result, expected)  # Then
                if expected != DONE:
                    self.assertEqual(saved_counts(), before)

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    # 경우: 한도 12개, 12-02 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 · 예약 늘지 않음 · 12:00에 2개 → 예약 완료
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        with frozen_now(NOW):
            prior = reserve(self.client, self.store, "walnut-campagne", 10, "2026-12-02", "11:00")  # Given: 11:00에 먼저 있는 10개
            self.assertShown(prior, DONE)
            for quantity, expected in [(3, MSG_OVER_2), (2, DONE)]:  # 정답 데이터셋 한 줄 = subTest 한 행
                with self.subTest(quantity=quantity):
                    before = saved_counts()
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, "2026-12-02", "12:00")  # When
                    self.assertShown(result, expected)  # Then
                    if expected != DONE:
                        self.assertEqual(saved_counts(), before)
