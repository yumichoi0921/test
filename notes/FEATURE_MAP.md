# 기능 · 코드 · 테스트 매핑

파일을 고쳤을 때 영향받는 기능의 테스트만 골라 돌리려는 표다. 바뀐 파일을 아래 표에서 찾아 그 기능의 테스트를 먼저 돌린다(CLAUDE.md 「공통 규칙」). 담당 서브에이전트는 이 파일을 직접 쓰지 않고, 보고를 받은 메인 대화가 한 번에 적는다.

## 구축 · 수정 기준

문제 1 · 2 · 3과 공통 모두 같은 기준이다. `catalog/tests/ids.py`(검사: `test_2_ids.py` · `test_3_ids.py`)가 이 기준과 테스트 파일이 어긋나는지 본다.

- 한 행 = 기능 하나. 칸: 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호
- 기능 · 테스트 ID 형식: CLAUDE.md 「이름 규칙」의 「ID 규칙」
- 검증 기준 번호 칸: `문제 번호 · 번호`(예: `1 · R1` = `harness/CONTRACT-1.md`의 R1). 업무 규칙이 없는 공통은 `공통`.
- 테스트 칸: 테스트마다 `테스트 ID → 테스트 이름 (경우 → 정답)` 한 덩어리. 테스트가 여럿이면 `<br>`로 잇는다. 테스트를 만들기 전인 기능은 비워 둔다.
  - 「경우 → 정답」은 `notes/keep-N.md`의 「정답 데이터셋」과 테스트 본문에서 옮긴다. 지어내지 않는다.
  - 같은 글을 그 테스트 바로 위 주석 두 줄에도 적는다(`# 경우:` 글이 이 괄호 안과 같은지 검사한다):
    - `# 기능: 기능 이름 (번호) · F-… · T-…`
    - `# 경우: 입력 → 정답`
  - 테스트 이름은 파일의 함수 이름 그대로다.
- 코드 칸: `파일:함수`. 템플릿 · urls는 파일만 적는다. 모든 화면이 실행하는 파일은 아래 「공용 코드」 표에 적는다.
- 고친 파일 · 만든 테스트가 생기면 이 표를 같이 고친다(메인 대화가 적는다).

## 테스트 라벨 만드는 법

`manage.py test <라벨>`의 라벨은 「파일 → 클래스」에 테스트 이름을 이어 만든다. 클래스까지만 쓰면 그 클래스 전체, 테스트 이름까지 붙이면 하나만 돈다.

| 테스트 파일 | 클래스까지의 라벨 |
|---|---|
| `catalog/tests/test_1_features.py` | `catalog.tests.test_1_features.ProductListFeaturesTest` |
| `catalog/tests/test_1_problem.py` | `catalog.tests.test_1_problem.ListQueryCountTest` |
| `catalog/tests/test_smoke.py` | `catalog.tests.test_smoke.SmokeTest` |

예: R1 하나만 → `catalog.tests.test_1_features.ProductListFeaturesTest.test_r1_only_active_products_listed`

## 기능 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_listed (판매 중 3개 + 판매 중지 1개 → 3줄, 판매 중지 상품명은 없다(목록 · 종류 필터 화면 모두)) | 1 · R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `catalog/views.py:category_nav` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order (케이크 호두 롤 · 녹차 롤 + 식빵 우유 식빵 · 가래떡 식빵 → 녹차 롤, 호두 롤, 가래떡 식빵, 우유 식빵(종류 필터도 종류 안 이름순)) | 1 · R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_ingredients_sorted_up_to_three (재료 5개 → 「달걀, 밀가루, 버터 외 2개」 · 4개 → 「밀가루, 버터, 설탕 외 1개」 · 3개 → 「밀가루, 버터, 호두」) | 1 · R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_stock_open_stores_only_and_soldout (영업 3·4 + 휴업 10 → 「7개」 · 영업 0 + 휴업 5 → 「품절」 · 영업 1 → 「1개」 · 재고 행 없음 → 「품절」) | 1 · R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-005-FUNC-001 → test_r5_rating_hidden_excluded_and_rounding (보이는 4·4·5·4 + 숨김 1 → 「4.3 (4)」 · 4 19개 + 5 6개 → 「4.2 (25)」 · 4·4 → 「4.0 (2)」 · 리뷰 없음 · 숨김만 → 「리뷰 없음」)<br>T-CATALOG-005-FUNC-002 → test_r5_detail_rating_same_as_list (상세 화면: 보이는 4·4·5·4 + 숨김 1 → 「4.3 (4)」 · 리뷰 없음 → 「리뷰 없음」 · 숨김만 → 「리뷰 없음」) | 1 · R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/urls.py` · `catalog/shop_views.py:product_detail` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail (slug cake-001 호두 롤 · cake-002 녹차 롤 → 링크 /products/cake-001/ · /products/cake-002/, 열면 그 상품 상세) | 1 · R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` | T-CATALOG-007-FUNC-001 → test_r7_changes_visible_on_next_request (본점 3 + 강남점 4 → 「7개」, 본점 3 → 8 → 「12개」, 강남점 휴업 → 「8개」, 별점 5 리뷰 추가 → 「4.4 (5)」, 그 리뷰 숨김 → 「4.3 (4)」) | 1 · R7 |
| F-CATALOG-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` | T-CATALOG-008-REG-001 → test_g1_query_count_does_not_grow_with_products (상품 5개 → 20개를 더해 25개 → 목록을 여는 쿼리 수가 같다(증가 0))<br>T-CATALOG-008-REG-002 → test_g1_query_count_at_most_eight (상품 5개 · 25개 → 목록을 여는 쿼리가 8개 이하) | 1 · G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 종류 필터 · 상품 상세 화면이 열린다 | `catalog/urls.py` · `catalog/views.py:home` · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `catalog/templatetags/member.py:member_price` | T-COMMON-001-FUNC-001 → test_pages_open (상품 1개 → 홈 · 목록 · 종류 필터 · 상세 화면 → 모두 응답 200) | 공통 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-001-FUNC-001 → `test_p1_basic_tier_sees_list_price_everywhere` (일반 4,350원 → 4,350원 · 같은 상품 골드 → 3,910원 · 일반 2,995원 3개 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음) | 2 · P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-002-FUNC-001 → `test_p2_gold_price_cut_and_floor` (정가 4,350원(버릴 끝자리가 있다) → 3,910원 · 정가 5,000원(버릴 끝자리가 없다) → 4,500원) | 2 · P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → `test_p3_line_total_and_order_total` (골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원 · 골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원) | 2 · P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html`(공용) · `catalog/templatetags/member.py:discount_rate_tag` · `catalog/templatetags/member.py:discount_rate` | T-PRICING-004-FUNC-001 → `test_p4_banner_rate_matches_applied_rate` (할인율 10%인 골드 등급 → 「골드 회원 10% 할인」) | 2 · P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` · `templates/catalog/cart.html` | T-PRICING-005-REG-001 → `test_c1_cart_unit_same_as_detail_price` (골드, 정가 4,350원 2개 → 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액) | 2 · C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `catalog/templatetags/member.py:discount_rate` · `catalog/templatetags/member.py:discount_rate_tag` · `templates/partials/header_extra.html`(공용) | T-PRICING-006-REG-001 → `test_g1_all_screens_follow_rate_setting` (할인율 15%로 덮어쓰기, 골드 4,350원 2개 → 목록 · 상세 · 장바구니 · 주문 3,690원, 배너 「골드 회원 15% 할인」(5/5)) | 2 · G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/shop_views.py` · `catalog/templatetags/member.py:discount_rate` · `templates/partials/header_extra.html`(공용) | T-PRICING-007-REG-001 → `test_g2_rate_read_in_one_place_without_literals` (앱 화면 코드 → 설정 참조 1곳 · 하드코딩 0곳) | 2 · G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `templates/reservations/done.html` | T-PICKUP-001-FUNC-001 → `test_ok_accepted_reservation_saves_one_reservation_and_one_notification` (수요일 11:00, 2개 → 「예약 완료」 · 예약 1건 · 알림 1건) | 3 · OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-002-FUNC-001 → `test_rp2_pickup_time_within_hours_until_30_minutes_before_closing` (19:30 → 예약 완료 · 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」 · 08:00 → 예약 완료 · 07:59 → 같은 안내로 거절) | 3 · RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → `test_rp3_pickup_from_two_hours_after_now` (지금이 14:00일 때 16:00 → 예약 완료 · 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」) | 3 · RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → `test_rp4_pickup_date_within_seven_days_from_today` (지금이 12-01일 때 12-08(7일째) 11:00 → 예약 완료 · 12-09 11:00 → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」 · 11-30 11:00 → 같은 안내로 거절) | 3 · RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → `test_rp5_quantity_one_to_ten_only` (1개 → 예약 완료 · 10개 → 예약 완료 · 11개 → 「한 번에 1~10개까지 예약할 수 있습니다.」 · 0개 → 같은 안내로 거절) | 3 · RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` | T-PICKUP-006-FUNC-001 → `test_rp6_same_time_over_daily_limit_is_rejected_with_remaining_quantity` (한도 12개, 같은 날 같은 시각 11:00에 10개가 있을 때 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 · 2개 → 예약 완료 · 다른 날 11:00에 10개가 있을 때 10개 → 예약 완료) | 3 · RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → `test_prio_only_highest_priority_message_is_shown` (11개 + 12-09 07:00 → 수량 안내 · 2개 + 12-09 19:45 → 날짜 안내 · 2개 + 오늘 07:00 → 영업시간 안내 · 한도 12개에 오늘 17:00 10개가 있을 때 3개 + 오늘 15:30 → 2시간 안내) | 3 · PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-008-REG-001 → `test_c1_closed_weekday_rejected_and_other_weekday_accepted` (월요일 12-07 11:00, 2개 → 「선택한 날(월요일)은 본점 휴무일입니다.」 · 예약 0건 · 일요일 12-06 11:00, 2개 → 예약 완료) | 3 · C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` | T-PICKUP-009-REG-001 → `test_c2_daily_limit_counts_all_times_of_the_day` (한도 12개, 12-02 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 · 예약 늘지 않음 · 12:00에 2개 → 예약 완료) | 3 · C2 |
| F-PICKUP-010 | 예약 화면 아래 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도를 보여 준다(새 기능) | `reservations/status.py:daily_status` · `templates/reservations/_status.html` | T-PICKUP-010-FUNC-001 → `test_new_status_table_shows_daily_total_and_limit` (한도 12개 상품 12-02 11:00 10개 + 12:00 2개 → 합계 12개 · 한도 12개 · 12-03 3개 → 합계 3개 · 한도 12개 · 한도 행 없는 상품 12-02 5개 → 합계 5개 · 한도 20개 · 「한도 초과」 없음) | 3 · NEW |

## 공용 코드 — 모든 화면이 실행하는 파일

아래 파일이 바뀌면 영향받는 기능을 가릴 수 없다. 테스트를 전부 돌린다(`check.py all`).

| 공용 파일 | 근거 |
|---|---|
| `templates/base.html` | 모든 화면 템플릿이 `{% extends "base.html" %}`로 쓴다(`templates/catalog/*.html` · `templates/reservations/new.html` · `done.html`) |
| `templates/partials/header_extra.html` | `templates/base.html:57`이 include한다 |
| `templates/partials/nav_extra.html` | `templates/base.html:55`가 include한다 |
| `catalog/context_processors.py:member` | `bakery/settings.py:43`에 등록돼 모든 화면의 템플릿 문맥에 들어간다 |
| `bakery/settings.py` | 모든 화면이 읽는 설정이다 |
| `bakery/urls.py` | 모든 주소가 거친다(`catalog.urls` · `reservations.urls`를 include) |

## 매핑에 없는 파일

위 두 표에 없는 파일이 바뀌면 영향받는 기능을 알 수 없으므로 전부 돌리고, 끝나면 이 표에 행을 더한다.
