from datetime import *
import json
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render, HttpResponseRedirect
from django.utils import timezone
from django.db.models.functions import ExtractMonth
from formtools.wizard.views import SessionWizardView
from django.db import transaction

from records.utils import monthly_material_percentages
from .forms import *
from .models import *
import pytz
import pandas as pd
from django.core.paginator import Paginator
from xhtml2pdf import pisa
from django.core.mail import send_mail
import requests
import urllib.parse
from urllib.parse import urlencode
from django.db.models import Sum
from twilio.rest import Client
from datetime import datetime
from django.db.models import Sum
from .models import AgentActivity


@login_required
def index(request):
    return render(request, 'index.html')

@login_required
def dashboard(request):
    total_agents = Agent.objects.count()
    current_year = timezone.now().year
    current_month = timezone.now().month

    selected_year = int(request.GET.get('year', current_year))
    selected_month = int(request.GET.get('month', current_month))

    # Fetch total output & input for selected month
    total_output = total_output_for_month(selected_year, selected_month)
    total_input = total_input_for_month(selected_year, selected_month)
    
    # Get scrap data
   
    # Calculate total cash dispatched for each agent in the month
    

    context = {
        'total_agents': total_agents,
        'total_output': total_output,
        'total_input': total_input,
        
        'selected_year': selected_year,
        'selected_month': selected_month,
        'current_year': current_year,
        'current_month': current_month,
    }

    return render(request, 'dashboard.html', context)


###############################################################################################################################



def clean_mobile_no(self):
    mobile_no = self.cleaned_data.get('mobile_no')
    
    # Regular expression for validating a 10-digit phone number
    phone_regex = re.compile(r'^\d{10}$')  # Matches exactly 10 digits
    
    if mobile_no and not phone_regex.match(mobile_no):
        raise ValidationError("Mobile number must be exactly 10 digits long.")
    
    return mobile_no
@login_required
def create_agent(request):
    if request.method == 'POST':
        form = AgentForm(request.POST)
        if form.is_valid():
            agent = form.save(commit=False)  # Save instance but don't commit to DB yet
            agent.save()  # Now save to DB
            messages.success(request, "Agent created successfully!")
            return redirect('agent_list')  # Change 'agent_list' to your success URL
        else:
            messages.error(request, "Error creating Agent. Please correct the errors.")
    else:
        form = AgentForm()
        
    context = {
        'form': form
    }
    return render(request, 'records/agents/agent_form.html', context)

@login_required
def agent_list(request):
    agents = Agent.objects.all()
    return render(request, 'records/agents/agent_list.html', {'agents': agents})

@login_required

def agent_activity_list(request):
    activities = AgentActivity.objects.all()
    return render(request, 'records/agents/agent_activity_list.html', {'activities': activities})
@login_required
def add_agent_activity(request, pk):
    agent = get_object_or_404(Agent, pk=pk)  # Get the agent based on pk from URL
    if request.method == 'POST':
        form = AgentActivityForm(request.POST, agent=agent)
        if form.is_valid():
            form.save()
            return redirect('agent_detail', pk=pk)  # Redirect to the agent's detail page after saving
    else:
        form = AgentActivityForm(agent=agent)

    return render(request, 'records/agents/agent_activity_form.html', {'form': form, 'agent': agent})

@login_required
def agent_detail(request, agent_id):
    agent = get_object_or_404(Agent, pk=agent_id)
    activities = agent.agentactivity_set.all()  # Fetch related activities

    # Calculate total sales (sum of scrap_delivered_weight)
    total_sales = activities.aggregate(Sum('scrap_delivered_weight'))['scrap_delivered_weight__sum'] or 0

    return render(request, 'records/agents/agent_detail.html', {
        'agent': agent,
        'activities': activities,
        'total_sales': total_sales
    })

########################################################################################################################

@login_required
def monthly_scrap_report(request, year=None, month=None):
    # If year or month is not provided, use current date
    if not year or not month:
        now = datetime.now()
        year = now.year
        month = now.month

    # Fetch total scrap delivered per agent for the given month
    scrap_data = (
        AgentActivity.objects.filter(date_collected__year=year, date_collected__month=month)
        .values('agent__first_name', 'agent__surname', 'agent')
        .annotate(total_scrap=Sum('scrap_delivered_weight'))
        .order_by('-total_scrap')
    )

    # Calculate total scrap delivered
    total_scrap = sum(data["total_scrap"] for data in scrap_data if data["total_scrap"] is not None)

    # Calculate total cash dispatched for each agent in the month
    for data in scrap_data:
        # Assuming you have a function to calculate the dispatched cash for each agent
        data['cash_dispatched'] = cash_dispatched(data['agent'])

    # Calculate total cash dispatched for all agents
    total_cash_dispatched = sum([data['cash_dispatched'] for data in scrap_data])

    return render(request, 'records/agents/monthly_scrap_report.html', {
        'scrap_data': scrap_data,
        'month': datetime(year, month, 1).strftime('%B'),  # Convert month number to name
        'year': year,
        'total_scrap': total_scrap,
        'total_cash_dispatched': total_cash_dispatched,  # Include the total cash dispatched in context
    })


def weekly_scrap_report(request, year=None, week=None):
    # If year or week is not provided, use current date
    if not year or not week:
        now = datetime.now()
        year = now.year
        week = now.isocalendar()[1]  # Get the current week number

    # Fetch total scrap delivered per agent for the given week
    start_date = datetime.strptime(f'{year}-W{week - 1}-1', "%Y-W%U-%w")  # Start of the week (Monday)
    end_date = start_date + timedelta(days=6)  # End of the week (Sunday)

    scrap_data = (
        AgentActivity.objects.filter(date_collected__range=[start_date, end_date])
        .values('agent__first_name', 'agent__surname', 'agent')
        .annotate(total_scrap=Sum('scrap_delivered_weight'))
        .order_by('-total_scrap')
    )

    # Calculate total scrap delivered
    total_scrap = sum(data["total_scrap"] for data in scrap_data if data["total_scrap"] is not None)

    # Calculate total cash dispatched for each agent in the week
    for data in scrap_data:
        # Assuming you have a function to calculate the dispatched cash for each agent
        data['cash_dispatched'] = cash_dispatched(data['agent'])

    # Calculate total cash dispatched for all agents
    total_cash_dispatched = sum([data['cash_dispatched'] for data in scrap_data])

    return render(request, 'records/agents/monthly_scrap_report.html', {
        'scrap_data': scrap_data,
        'start_date': start_date.strftime('%B %d, %Y'),  # Format start date as Month Day, Year
        'end_date': end_date.strftime('%B %d, %Y'),  # Format end date as Month Day, Year
        'year': year,
        'week': week,
        'total_scrap': total_scrap,
        'total_cash_dispatched': total_cash_dispatched,  # Pass total cash dispatched to the template
    })


def cash_dispatched(agent):
    # Get the current year and month
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    # Filter AgentActivity for the current month and year
    total_given = AgentActivity.objects.filter(
        agent=agent,
        date_collected__year=current_year,
        date_collected__month=current_month
    ).aggregate(Sum('amount_given'))  # Sum the amount_given field
    
    # Return the total amount given, or 0 if no activities were found
    return total_given['amount_given__sum'] or 0


##########################################################################################################################

#######################################################################################################################

####################################Prodcution########################################################################class ProductionListView(View):

def production_list(request):
    productions = Production.objects.all()
    return render(request, 'records/production/production_list.html', {'productions': productions})

def production_detail(request, pk):
    production = get_object_or_404(Production, pk=pk)

    # Calculate burning loss if output is recorded
    burning_loss = None
    if production.output is not None:
        burning_loss = production.total_weight_deposited_in_furnace - production.output

    return render(request, 'records/production/production_detail.html', {
        'production': production,
        'burning_loss': burning_loss
    })

def create_production(request):
    if request.method == 'POST':
        form =  DepositionForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('production_list')
    else:
        form = DepositionForm()
    return render(request, 'records/production/production_form.html', {'form': form})

def update_production(request, pk):
    production = get_object_or_404(Production, pk=pk)
    if request.method == 'POST':
        form =  DepositionForm(request.POST, instance=production)
        if form.is_valid():
            form.save()
            return redirect('production_list')
    else:
        form =  DepositionForm(instance=production)
    return render(request, 'records/production/production_form.html', {'form': form})

def delete_production(request, pk):
    production = get_object_or_404(Production, pk=pk)
    if request.method == 'POST':
        production.delete()
        return redirect('production_list')  # Redirect after deletion
    
    return render(request, 'records/production/confirm_delete.html', {'production': production})


def production_api(request):
    productions = Production.objects.values()
    return JsonResponse(list(productions), safe=False)



def total_output_for_month(year, month):
    """Calculate total output for a given month."""
    total_output = Production.objects.filter(
        date_to_furnace__year=year, date_to_furnace__month=month
    ).aggregate(Sum('output'))['output__sum']
    return total_output or 0  # Return 0 if no data found


def monthly_output_view(request):
    """View to display total production output for the selected month."""
    year = int(request.GET.get('year', datetime.now().year))
    month = int(request.GET.get('month', datetime.now().month))
    
    total_output = total_output_for_month(year, month)

    context = {
        'year': year,
        'month': month,
        'total_output': total_output
    }
    return render(request, 'records/reports/monthly_output.html', context)

def total_input_for_month(year, month):
    """Calculate total input (weight deposited) for a given month."""
    total_input = Production.objects.filter(
        date_to_furnace__year=year, date_to_furnace__month=month
    ).aggregate(Sum('total_weight_deposited_in_furnace'))['total_weight_deposited_in_furnace__sum']
    return total_input or 0



def capture_deposition(request):
    if request.method == "POST":
        form = DepositionForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('deposition_success')  # Redirect after saving
    else:
        form = DepositionForm()
    
    return render(request, 'records/production/production_form.html', {'form': form})


def capture_output(request, production_id):
    production = get_object_or_404(Production, id=production_id)

    if request.method == "POST":
        form = OutputForm(request.POST, instance=production)
        if form.is_valid():
            form.save()
            return redirect('output_success')  # Redirect after saving
    else:
        form = OutputForm(instance=production)

    return render(request, 'records/production/output_form.html', {'form': form, 'production': production})


def deposition_success(request):
    return render(request, 'records/production/deposition_success.html')



def record_output(request, pk):
    production = get_object_or_404(Production, pk=pk)

    if request.method == "POST":
        form = OutputForm(request.POST, instance=production)
        if form.is_valid():
            production = form.save(commit=False)
            production.burning_loss = production.total_weight_deposited_in_furnace - production.output
            production.save()
            return redirect('production_list')  # Redirect after saving

    else:
        form = OutputForm(instance=production)

    return render(request, 'records/production/output_form.html', {'form': form, 'production': production})


def monthly_material_percentages(year, month):
    """
    Aggregates material data for the specified month and calculates the percentage
    of each material relative to the total weight deposited.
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

def monthly_percentages_view(request, year=None, month=None):
    # If year or month are not provided, default to the current month
    if year is None or month is None:
        today = datetime.today()
        year = today.year
        month = today.month

    # Calculate the percentages from the database
    percentages = monthly_material_percentages(year, month)

    context = {
        'year': year,
        'month': month,
        'percentages': percentages,  # Automatically calculated percentages
    }
    return render(request, 'records/production/monthly_percentages.html', context)