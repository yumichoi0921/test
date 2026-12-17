"""회원가 계산과 할인율 읽기를 한곳에 모은 모듈(목록 · 상세 · 장바구니 · 주문 · 배너가 함께 쓴다).

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
    {% discount_rate member_tier %}
"""

from django import template
from django.conf import settings

register = template.Library()


def discount_rate(tier):
    """회원 등급의 할인율(%)을 돌려준다. 설정을 읽는 유일한 곳이다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


@register.filter(name="member_price")
def member_price(price, tier):
    """정가와 회원 등급으로 회원가(원)를 계산한다. 할인이 없으면 정가 그대로, 있으면 10원 미만을 버린다."""
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림


@register.simple_tag(name="discount_rate")
def discount_rate_tag(tier):
    """배너에 보일 할인율(%)."""
    return discount_rate(tier)
