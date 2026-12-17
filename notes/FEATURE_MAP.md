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
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` |  | 2 · P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` |  | 2 · P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` |  | 2 · P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html`(공용) · `catalog/templatetags/member.py` |  | 2 · P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` · `templates/catalog/cart.html` |  | 2 · C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `templates/partials/header_extra.html`(공용) |  | 2 · G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`(공용) |  | 2 · G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `templates/reservations/done.html` |  | 3 · OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` |  | 3 · RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` |  | 3 · RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` |  | 3 · RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` |  | 3 · RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` |  | 3 · RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` |  | 3 · PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` |  | 3 · C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` |  | 3 · C2 |
| F-PICKUP-010 | 예약 화면 아래 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도를 보여 준다(새 기능) | `reservations/status.py:daily_status` · `templates/reservations/_status.html` |  | 3 · 신규 |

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
