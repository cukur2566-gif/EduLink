
from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def course_price(value):
    """Format course prices."""

    try:
        price = Decimal(str(value))

        if not price.is_finite() or price < 0:
            return 'N/A'

        if price == 0:
            return 'Free'

        return f'${price:,.2f}'

    except (InvalidOperation, TypeError, ValueError):
        return 'N/A'


@register.filter
def progress_percent(value):
    """Format learning progress as a percentage."""

    try:
        progress = Decimal(str(value))

        if not progress.is_finite():
            return '0%'

        progress = max(
            Decimal('0'),
            min(Decimal('100'), progress)
        )

        formatted = f'{progress:.2f}'.rstrip('0').rstrip('.')

        return f'{formatted}%'

    except (InvalidOperation, TypeError, ValueError):
        return '0%'


@register.filter
def level_badge(value):
    """Return a Bootstrap color for the course level."""

    colors = {
        'beginner': 'success',
        'intermediate': 'primary',
        'advanced': 'danger',
    }

    return colors.get(str(value).lower(), 'secondary')
