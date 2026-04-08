from django import template
from webapp.models import Assessment_Answer
from django.db.models import Sum
from decimal import Decimal, InvalidOperation
from datetime import datetime,date, timedelta
from dateutil.relativedelta import relativedelta

register = template.Library()


@register.filter
def filter_by_assessment(answers, assessments):
    """Filter answers that match the given assessments"""
    if not answers or not assessments:
        return answers.none()

    assessment_ids = [a.id for a in assessments]
    return answers.filter(deal_assessment__id__in=assessment_ids)


@register.filter
def subtract(value, arg):
    """Subtract arg from value"""
    try:
        return int(value) - int(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def get_item(dictionary, key):
    return dictionary.get(key, 0)

@register.filter
def status_badge_color(status):
    color_map = {
        'completed': 'success',
        'pending': 'warning',
        'cancelled': 'danger',
        'new': 'secondary',
        'contacted': 'info',
        'admitted': 'success',
        'rejected': 'danger',
    }
    return color_map.get(status, 'secondary')

@register.filter
def div(value, arg):
    """Safe division filter"""
    try:
        if float(arg) == 0:
            return 0
        return float(value) / float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def multiply(value, arg):
    """Multiplication filter"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def percentage(value, arg):
    """Calculate percentage"""
    try:
        if float(arg) == 0:
            return 0
        return (float(value) / float(arg)) * 100
    except (ValueError, TypeError):
        return 0

@register.filter
def currency(value):
    """Format value as currency"""
    try:
        return "₹{:,.2f}".format(float(value))
    except (ValueError, TypeError):
        return "₹0.00"

@register.filter
def sum_attr(queryset, attr):
    """Sum attribute values from queryset"""
    return sum(getattr(item, attr, 0) for item in queryset)

@register.filter
def index(indexable, i):
    """Get item at index from an indexable object"""
    return indexable[i]

@register.filter
def pluck(iterable, attr):
    """Extract attribute values from an iterable"""
    return [getattr(item, attr, 0) for item in iterable]


@register.filter
def get_category_display(group, all_categories=None):
    """Display category name from summary group"""
    if not group or not group.category:
        return ""

    if all_categories and hasattr(all_categories, 'get'):
        return all_categories.get(group.category, group.category)

    # Fallback to model method if available
    if hasattr(group, 'get_category_display'):
        return group.get_category_display()

    return group.category


@register.filter
def payment_next_check_date(payment=None, business_area=None):
    # If we have a specific payment with nxt_chk_dt, use that
    if payment and hasattr(payment, 'nxt_chk_dt') and payment.nxt_chk_dt:
        return payment.nxt_chk_dt.strftime('%Y-%m-%d')

    # If no payment or payment.nxt_chk_dt is None, calculate based on business area due_days
    today = date.today()
    if business_area and business_area.due_days and business_area.due_days > 0:
        return (today + timedelta(days=business_area.due_days)).strftime('%Y-%m-%d')
    else:
        # Default to first day of next month
        return (today + relativedelta(months=1, day=1)).strftime('%Y-%m-%d')

@register.filter
def subtractdecimal(value, arg):
    """Subtract arg from value"""
    try:
        return Decimal(str(value)) - Decimal(str(arg))
    except:
        return 0

# Add this new filter to handle RelatedManager iteration
@register.filter
def iterablecashbill(obj):
    """Convert RelatedManager to list"""
    if hasattr(obj, 'all'):
        return obj.all()
    return obj

@register.filter
def aggregate_total(queryset):
    """Calculate total cost amount from a queryset of LeadCosting items"""
    return queryset.aggregate(total=Sum('cost_amount'))['total']

@register.filter
def status_count(queryset, status):
    return queryset.filter(status=status).count()

@register.filter
def unique_filter(items):
    seen = set()
    unique_items = []
    for item in items:
        if item not in seen:
            seen.add(item)
            unique_items.append(item)
    return unique_items

