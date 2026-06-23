from django.db.models import Sum
from .models import AgentActivity, Production

def get_scrap_data(year, month):
    """Fetch scrap records for a specific year and month."""
    return list(AgentActivity.objects.filter(
        date__year=year,
        date__month=month
    ).values('agent', 'total_scrap'))

def cash_dispatched(agent):
    """Calculate total cash dispatched for a given agent."""
    return AgentActivity.objects.filter(agent=agent).aggregate(
        total=Sum('amount_given')
    )['total'] or 0


def monthly_material_percentages(year, month):
    """
    Aggregates the material totals for a given month and calculates the percentage
    for each material relative to the total weight deposited in that month.
    """
    qs = Production.objects.filter(
        date_to_furnace__year=year,
        date_to_furnace__month=month
    )
    agg = qs.aggregate(
         total_weight=Sum('total_weight_deposited_in_furnace'),
         total_cane=Sum('cane'),
         total_steel=Sum('steel'),
         total_radiator=Sum('radiator'),
         total_general=Sum('general'),
         total_aluminum=Sum('aluminum'),
    )
    
    total = agg.get('total_weight') or 0
    if total > 0:
        percentages = {
            'cane_percent': ((agg.get('total_cane') or 0) / total) * 100,
            'steel_percent': ((agg.get('total_steel') or 0) / total) * 100,
            'radiator_percent': ((agg.get('total_radiator') or 0) / total) * 100,
            'general_percent': ((agg.get('total_general') or 0) / total) * 100,
            'aluminum_percent': ((agg.get('total_aluminum') or 0) / total) * 100,
        }
    else:
        percentages = {
            'cane_percent': 0,
            'steel_percent': 0,
            'radiator_percent': 0,
            'general_percent': 0,
            'aluminum_percent': 0,
        }
    return percentages