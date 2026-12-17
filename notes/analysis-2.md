# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

코드는 고치지 않았다. 근거는 `notes/problems.md` · 검증 기준 「재현」 표 · `harness/results/2/measure-repro.json` · 업무 규칙(P1~P4 · 제약 1~4) · 직접 연 코드다. 문제 2 담당 서브에이전트(`analyze-cause`)가 분석했고, 메인 대화가 핵심 줄(`shop_views.py:18-19 · 70 · 92`, `header_extra.html:11`, `settings.py:69`)을 코드에서 다시 확인했다.

## 1. 읽은 코드 경로
- 주소: `catalog/urls.py:10` 상세 · `:12` 장바구니 · `:15` 주문 생성 · `:16` 주문 완료. 목록은 `catalog/views.py:product_list`.
- 상세 `catalog/shop_views.py:14-28`: 설정 `MEMBER_DISCOUNT_RATES[tier]`를 읽고(`:17`) `price*(100-rate)//100`(`:18`) 뒤 10원 미만을 버린다(`:19`). 템플릿은 `templates/catalog/product_detail.html:9`.
- 목록 `catalog/templatetags/member.py:14-18` `member_price` 필터: 설정을 읽고(`:16`) 같은 식으로 버림(`:17-18`). 호출은 `templates/catalog/product_list.html:22`(`:2`에서 `{% load member %}`).
- 장바구니 `catalog/shop_views.py:59-75`: 골드면 `int(Decimal(product.price * 0.9).quantize(Decimal("1E1"), rounding=ROUND_HALF_UP))`(`:70`). 설정을 읽지 않고 0.9가 박혀 있다. 템플릿 `templates/catalog/cart.html:13 · 15 · 20`.
- 주문 `catalog/shop_views.py:78-101`: 골드면 `int(product.price * 0.9) // 10 * 10`(`:92`). 0.9가 박혀 있고 버림이다. `OrderLine.unit_price`에 저장 → `templates/catalog/order_complete.html:12 · 14 · 19`가 저장값을 보여 준다.
- 배너 `templates/partials/header_extra.html:11`: 「골드 회원 10% 할인」 문구가 박혀 있다. `templates/base.html:57`이 include하므로 모든 화면에 나온다. 등급은 `catalog/context_processors.py:7-11`의 `member_tier`.
- 설정 `bakery/settings.py:69`: `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`.

## 2. 원인 후보: 계산 vs 측정 (호두 깜빠뉴 4,350원, 골드, 2개)

| 후보 | 코드에서 읽은 계산 | 상세 3,910 | 장바구니 3,920 | 판정 |
|---|---|---|---|---|
| A 장바구니만 반올림, 나머지는 버림 | 장바구니: 4,350×0.9 = 3,915 → `quantize(1E1, HALF_UP)`: 일의 자리 5는 올림 → **3,920**. 상세: 4,350×90//100 = 3,915 → 3,915 − 5 = **3,910**. 주문: `int(3915.0)//10*10` = **3,910** | 맞음 | 맞음 | **원인** |
| B 장바구니만 할인율 설정을 안 읽음 | 설정을 읽든 0.9든 같은 10%라 값이 같다 | 해당 없음 | 3,915를 못 만든다 | 3,920의 직접 원인 아님. 15% 불일치의 원인 |
| C 상세가 틀림(버림이 아니라 반올림이어야) | 상세가 반올림이면 3,920 | 3,920이 나옴 → 측정 3,910과 불일치 | 맞음 | 버림. 규칙 P2는 버림, 반올림 아님(`docs/rules-2.md` 용어) |
| D 세션 등급 · 수량 문제 | 단가는 수량과 무관 | — | — | 버림. 측정 조건이 같고 단가 자체가 다름 |
| E 부동소수 0.9 오차 | 4,350×0.9의 float는 3915.0으로 읽힘 | — | 3,915 → 3,920 이미 설명됨 | 이번 값에는 영향 없음. 다른 정가에서의 `int(price*0.9)` 오차는 **추측**(재지 않음) |

- 판단: 후보 A만 3,910과 3,920을 모두 만들고, 주문 7,820원(3,910×2)과 장바구니 합계 7,840원(3,920×2)도 같은 식으로 설명한다. 후보 A를 원인으로 삼는다.
- 15%에서 본 측정값(`measure-repro.json` `screens_15`): 목록 3,690 · 상세 3,690 · 장바구니 3,920 · 주문 3,910 · 배너 10%. 설정을 읽는 곳(상세 · 목록 필터)만 따라가고 박힌 곳(장바구니 · 주문 · 배너)은 안 따라가므로 위 코드 읽기와 같다.

## 3. 할인율을 15%로 바꾸려면 고칠 곳

| # | 파일:줄 | 무엇을 바꾸나 | 분류 |
|---|---|---|---|
| 1 | `bakery/settings.py:69` | `"gold": 10` → `15` | 설정(운영팀이 바꾼다 — 제약 3) |
| 2 | `catalog/shop_views.py:70` | 장바구니 `* 0.9` + 반올림을 설정과 규칙 계산으로 | 화면 코드 하드코딩 |
| 3 | `catalog/shop_views.py:92` | 주문 `* 0.9`를 설정과 규칙 계산으로 | 화면 코드 하드코딩 |
| 4 | `templates/partials/header_extra.html:11` | 「10%」 문구를 설정값으로 | 화면 코드 하드코딩 |

- 세는 기준 두 가지: **설정 포함 4곳**(측정 `15%로 바꿀 곳` 4 = 설정 1 + 화면 3), **설정 제외 3곳**(고쳐야 할 코드). 운영팀이 바꾸는 설정은 제약 3 때문에 개발이 세는 대상이 아니다.
- 이미 설정을 따라가는 곳 2곳: `catalog/shop_views.py:17`(상세) · `catalog/templatetags/member.py:16`(목록). 측정의 `설정 참조 2`와 같다.
- 측정 대조: 설정 참조 2와 하드코딩 3(`shop_views.py:70` · `:92` · `header_extra.html:11`)이 직접 읽은 코드와 정확히 일치한다.
- 덧붙임: 「10원 미만 버림」 계산 자체도 4곳(`shop_views.py:18-19` · `:70` · `:92` · `member.py:17-18`)에 복사돼 있다. 제약 2는 화면 코드에 끝자리 처리 규칙을 직접 적지 않는다고 하므로, 할인율 숫자만 아니라 이 중복도 함께 정리하는 쪽이 제약에 맞다.

## 4. 고칠 방법 두 가지 견주기
- 제외한 방법: 장바구니 `:70`만 `int(...)//10*10`으로 고치는 것은 3,910원은 맞춰도 0.9 · 10% 하드코딩이 남아 제약 2 · 요청의 「15% 바꿀 곳」 지표를 어긴다. 설정값을 15로 바꾸는 것도 제약 3 위반이라 제외한다.

| 항목 | 방법 B: `member_price`를 한 곳으로 모으기(추천) | 방법 A: 새 모듈 `catalog/pricing.py` + 컨텍스트 프로세서 |
|---|---|---|
| 내용 | `templatetags/member.py`의 `member_price`를 상세 · 장바구니 · 주문 뷰가 부른다. 같은 파일에 설정 할인율을 읽는 `simple_tag`를 더해 배너가 쓴다 | 새 `catalog/pricing.py` 함수를 뷰 · 필터 · 컨텍스트가 부르고, 배너 할인율은 컨텍스트 프로세서가 넘긴다 |
| 바뀌는 파일 수 | 3개 (`shop_views.py` · `member.py` · `header_extra.html`) | 5개 (`pricing.py`(새) · `shop_views.py` · `member.py` · `context_processors.py` · `header_extra.html`) |
| 화면에 보이는 값 | 그대로(목록 · 상세는 이미 P2) | 그대로 |
| 규칙 어긋날 위험 | 낮음. 이미 맞는 계산을 재사용 | 낮음 |
| 다른 화면 영향 | 목록 회원가 칸(필터를 같은 곳에서 씀), 모든 화면 배너 | 위에 더해 컨텍스트 프로세서가 모든 화면의 문맥을 바꿈(공용 파일) |
| 단점 | 뷰가 템플릿 필터 파일을 import한다 | 파일이 더 늘고 공용 파일을 건드린다 |
| 파일 수 · 위험은 직접 재지 않음 | 추측 | 추측 |

- 추천: 방법 B. 화면 값을 그대로 두면서 바꾸는 파일이 더 적다.
- B의 조건(재현 G2 때문에): 설정(`settings.MEMBER_DISCOUNT_RATES`)을 읽는 줄은 `member.py`에 하나만 둔다(할인율을 돌려주는 작은 함수). `member_price` 필터와 배너 `simple_tag`가 그 함수를 부르고, 상세 · 장바구니 · 주문 뷰는 설정을 직접 읽지 않고 `member_price`를 부른다. 검사 도구(`harness/problems/p2_member_price.py`의 `source_report`)가 `catalog/`와 `templates/`에서 그 설정 이름이 나오는 줄마다 세므로, 지금 2줄(`shop_views.py:17` · `member.py:16`)이 1줄이 되어야 G2(설정 참조 1곳 · 하드코딩 0곳)를 통과한다. 배너 태그가 설정을 따로 읽으면 3줄이 되어 실패한다.
- 15% 확인 값(`docs/rules-2.md`): 4,350×85÷100 = 3,697.5 → 3,690원, 배너 「골드 회원 15% 할인」. 수정 뒤 이 값이 나와야 한다.
- 주의(메인 대화가 덧붙임): 배너를 `{% load member %}`로 쓰게 되면 `header_extra.html`이 모든 화면(픽업 예약 포함)에서 `member` 템플릿 라이브러리를 불러온다. `member.py`에 오류가 있으면 등급과 상관없이 모든 화면이 열리지 않는다.

## 5. 범위
- 수정 파일: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py` · `catalog/context_processors.py` · `catalog/urls.py` · `catalog/models.py` · `catalog/views.py` · `templates/base.html` · `templates/catalog/` 아래 템플릿 · `reservations/` 전체 · 테스트 · `harness/` · `docs/`
- 함께 영향받는 화면: 상품 목록의 회원가 칸 · 상세 회원가 · 장바구니 단가 · 줄 금액 · 합계 · 주문 완료 금액 · 모든 화면 머리글의 배너. `header_extra.html`은 모든 화면이 쓰는 공용 템플릿이다.
- 지킬 기능 후보: P1 일반 정가 · P2 회원가 계산(상세 · 목록 · 장바구니 · 주문) · P3 줄 금액 · 합계 · P4 배너 할인율(★) · 주문 저장 금액 · 목록의 회원가 칸. `notes/keep-2.md`에는 P1만 있다(나머지는 3단계에서 더한다).
- 문제 1 테스트와 겹치는 파일: `catalog/shop_views.py:product_detail`은 문제 1의 별점 · 상세 링크 · 화면 열림 기능(F-CATALOG-005 · 006, F-COMMON-001)도 실행한다. 이 파일이 바뀌면 그 테스트도 함께 돌린다(`notes/FEATURE_MAP.md`).
- 추측: 다른 정가에서 `int(price*0.9)`가 float 오차로 1원 어긋나는지는 재지 않았다. 방법 A · B의 파일 수 비교는 직접 만들어 재지 않았다.
