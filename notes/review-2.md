# 문제 2 코드 리뷰 (review-diff · 기준 baseline-2)

**결론: 필수 수정 없음.** 바뀐 앱 파일 3개가 모두 「수정 파일」 안에 있고, `check.py 2 --label after`가 전부 통과했다.

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일이 「수정 파일」 안에만 있나 | 지킴 | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`만 바뀜. `[범위] 통과 — … 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 범위 | `docs/` · `harness/` · seed · `bakery/diagnostics.py` · 테스트 · 제공 도구 | 그대로 | `notes/FEATURE_MAP.md`만 바뀜(notes 변경) |
| 범위 | 제약과 테스트 값에 맞춘 꼼수 | 없음 | 설정을 읽는 줄은 `member.py:16` 한 곳. 뷰·템플릿의 `0.9` · 「10%」 삭제. `bakery/settings.py` 그대로 |
| 범위 | 원인과 관계없는 줄 변경 | 없음 | 쓰지 않게 된 `Decimal` · `settings` import도 함께 지움 |
| 기능 | 회귀 테스트 | 통과 | `[회귀 테스트] 4개 중 4개 통과` |
| 기능 | 「영향 범위」 기능마다 테스트 | 있음 | `[영향 범위] … 테스트가 없는 기능 0개` |
| 기능 | 표에 없는 사용처 | 없음 | `catalog/context_processors.py`는 `tier != "basic"`만 보고 금액은 계산하지 않음 |
| 요청 | 골드 금액이 모든 화면에서 같다 | 충족 | 목록 3,910원 · 상세 3,910원 · 장바구니 3,910원 / 7,820원 · 주문 7,820원 · 배너 「골드 회원 10% 할인」. C1 통과 |
| 요청 | 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 충족 | G1 `설정 반영 화면 5/5` · G2 `설정 참조 1곳 · 하드코딩 0곳` |
| 요청 | 그 밖의 테스트 | 통과 | `test_2_ids.py — 27개 중 27개 통과` |

## 지적

필수 수정: 없음

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/templatetags/member.py:25-27` | `member_price`에 `if not rate: return price`가 새로 생겼다. 일반 등급(할인율 0)은 정가 그대로이며 P1과 같다. 이전 계산식(0%여도 10원 미만 버림)과는 달라졌고, 정가가 10원 단위가 아닌 상품(2,995원 등)은 정가가 그대로 보이는 쪽이 P1에 맞다 | 조치 불필요. 의도한 분기 |
| 참고 | 저장소 상태 | 리뷰 시점에 `fixed-2` 태그가 없고 3개 파일이 커밋 전이었다 | 커밋 후 `fixed-2` 태그를 단다 |

직접 확인하지 못함(추측): 서버를 띄워 화면을 눈으로 보지는 않았다. 화면 값은 `check.py` 측정 출력으로만 확인했다.

---

# 두 번째 리뷰 (code-review · 범위 baseline-2..fixed-2)

**결론: 필수 수정 없음.** 앱 파일 3개 변경은 스펙(P1~P4 · 제약 1~4)과 CLAUDE.md 규칙에 맞는다.

필수 수정: 없음

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/shop_views.py:63, 82` | 장바구니 · 주문이 `member_price`를 직접 부른다. 설정에 없는 등급이 세션에 있으면 `KeyError`가 난다(예전엔 정가 처리). 세션 등급은 `TIERS`로 걸러서 지금은 `basic` · `gold`만 들어가 실제 경로는 못 찾았다(추측) | 지금은 불필요. 등급을 늘리면 `MEMBER_DISCOUNT_RATES`와 `TIERS`를 함께 바꾼다 |
| 참고 | `catalog/templatetags/member.py:14-32` | `discount_rate_tag`가 `discount_rate`를 그대로 부르는 래퍼(Middle Man 가능). 템플릿 태그 등록에 필요하고 설정 참조 1곳 구조는 지켜진다 | 그대로 둔다. docstring에 래퍼라고 적어도 된다 |
| 참고 | `catalog/shop_views.py:7` | 뷰가 `templatetags` 모듈을 import한다(층이 어색). 원인 분석 추천안의 방식이다 | 다음에 손볼 때 `catalog/pricing.py` 같은 일반 모듈로 옮긴다. 이번엔 수정 파일 범위 밖 |
| 참고 | `templates/partials/header_extra.html:11` | `{% load member %}`가 파일 중간에 있다(스타일) | 파일 맨 위로 옮긴다 |
