# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거는 `notes/problems.md` · 검증 기준 「재현」 표(상품 20 → 쿼리 103, 120 → 603, 600 → 3,002) · 업무 규칙 · 직접 연 코드다.

## 원인

`catalog/views.py:29`는 `Product` 목록을 쿼리 1번으로 가져온다. 템플릿이 상품 한 줄마다 아래를 부르고, 각각이 DB를 새로 조회한다(N+1).

| 줄마다 나가는 쿼리 | 근거 | 수 |
|---|---|---|
| 종류 이름 `product.category.name` | `templates/catalog/product_list.html:20` (`select_related` 없음, `views.py:29`) | 1 |
| 재료 `ingredient_names` → `self.ingredients.order_by("name")` | `product_list.html:23`, `catalog/models.py:54` | 1 |
| 재고 `stock_total` → `self.stocks.filter(...).aggregate(...)` | `product_list.html:24`, `models.py:62` | 1 |
| 별점 `rating_summary` → `self.reviews.filter(...).aggregate(...)` | `product_list.html:27`(두 번 부른다), `models.py:68` | 2 |

고정 쿼리는 상품 목록 1(`views.py:29`, 템플릿 `products|length`가 한 번 평가해 두므로 이후 반복은 다시 읽지 않는다) + 종류 필터 `category_nav` 1(`views.py:37`)이고, `?category=`가 있으면 `get_object_or_404`(`views.py:33`)가 1개 더해진다. 회원 등급 컨텍스트(`context_processors.py`)는 세션만 읽어 DB 쿼리가 없다.

코드로 계산한 값과 잰 값 비교:

| 화면 | 계산 | 잰 값 |
|---|---|---|
| 전체 (600개) | 5 × 600 + 2 | 3,002 |
| 식빵·하드빵 (120개, 종류 필터) | 5 × 120 + 3 | 603 |
| 케이크 (20개, 종류 필터) | 5 × 20 + 3 | 103 |

세 줄 모두 일치한다. 종류 필터 화면이 전체보다 고정 1개 많은 것(쿼리÷상품 5.15 · 5.03 · 5.00)까지 설명된다. 시간(168 → 984 → 5,146ms)도 쿼리 수를 따라 늘어난다.

## 추천 방법과 이유

목록을 열 때 필요한 값을 **미리 한꺼번에** 가져온다(요청마다 새로 가져오므로 R7 · 제약 2를 지킨다).

- `views.py:product_list`: `select_related("category")` + `prefetch_related`로 재료 · 재고(`store` 함께) · 리뷰를 쿼리 1번씩. 전체 쿼리는 상품 수와 무관하게 약 7개 → G1의 8개 이하.
- `models.py`의 세 속성: `.filter()` / `.order_by()` / `.aggregate()`는 prefetch한 값을 못 쓰고 쿼리를 새로 낸다. `.all()`로 읽고 **파이썬에서** 걸러 계산하게 바꾼다(재료 이름순 정렬, `store.is_open`인 재고만 합산, `is_hidden=False`인 리뷰만 평균). 반올림은 `ROUND_HALF_UP` 그대로(규칙 용어 참고).
- 함정: `Prefetch("stocks", queryset=...filter(store__is_open=True))`처럼 **걸러서** prefetch하면 그 상품의 `.all()`이 걸러진 값만 돌려준다. 속성이 `.all()`로 읽고 다시 거르는 구조에서는 이중으로 걸러져도 값이 같지만, 걸러 담은 목록을 다른 코드가 전체로 착각할 수 있다. 걸러 담지 말고 전부 prefetch한 뒤 속성에서 거른다.
- 두 방법 비교:

| | A. prefetch + 속성을 `.all()`로 읽기 (추천) | B. DB `annotate` 집계 |
|---|---|---|
| 바꾸는 파일 | `views.py` · `models.py` (2개) | `views.py` · `models.py` · `product_list.html` (3개 이상) — 템플릿이 속성 대신 annotate 값을 읽게 바꿔야 한다 |
| 화면 값 | 그대로. 반올림 · 정렬 · 영업 매장 거르기를 속성이 기존 방식대로 계산 | 재료 이름 합치기 · 별점 반올림(ROUND_HALF_UP)을 DB 식으로 다시 써야 해 R3 · R5가 어긋날 위험 |
| 상품 상세 | 속성이 같은 값을 돌려준다 | 상세는 annotate가 없어 속성을 따로 남겨야 한다(같은 규칙이 두 곳) |
| 쿼리 수 | 약 7개(상품 수와 무관) | 재료 집계는 JOIN 곱셈 문제로 별도 쿼리가 필요해 비슷하거나 더 복잡 |

- 처음부터 제외: 페이지 나누기(제약 1 위반), 화면 · 값 캐시(제약 2 · R7 위반).
- 템플릿(`product_list.html`)은 바꾸지 않아도 된다. `rating_summary`를 두 번 부르지만 prefetch 뒤에는 쿼리가 나가지 않는다.

## 범위

| 구분 | 파일 |
|---|---|
| 수정 | `catalog/views.py` · `catalog/models.py` |
| 건드리지 않음 | `templates/catalog/product_list.html` · `catalog/shop_views.py` · `catalog/templatetags/*` · `catalog/context_processors.py` · `catalog/seeding.py` · `reservations/*` · `harness/` · `docs/` · 테스트 |

## 함께 영향받는 화면 (`models.py`를 바꾸면)

- 상품 상세: `product_detail.html:21`이 `product.rating_summary`를 쓴다. `shop_views.py:15`의 `Product`는 prefetch 없이 가져오므로 `.all()`이 쿼리 1번으로 읽고, 값(R5)은 같아야 한다.
- 상품 상세의 재고 · 재료는 `shop_views.py:25` · `product_detail.html:14`에서 속성이 아니라 자기 쿼리로 읽으므로 영향이 없다.
- 홈(`views.py:16`)은 `category_nav`만 쓰므로 영향이 없다. 픽업 예약 화면(`reservations/views.py:21`)은 속성을 쓰지 않는다.

## 지킬 기능 후보 (`notes/keep-1.md`는 예시 한 줄뿐이다)

- R1 판매 중지 상품 제외 · R2 종류 순서 → 상품명 가나다순(`views.py:29`을 바꾸므로)
- R3 재료 3개까지 + 「외 N개」(3개 / 4개 경계) · R4 영업 매장만 합산 · 「품절」 · R5 숨김 리뷰 제외 · 반올림(4.25 → 4.3) · 「리뷰 없음」
- R6 상품명 링크 · R7 재고 · 리뷰를 바꾸면 다음 요청에 바로 보임
- 상품 상세의 별점이 목록과 같은 값(R5)
- 종류 필터(`?category=`)로 걸러도 같은 값
