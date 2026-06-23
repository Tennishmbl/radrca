from django.urls import path
from records import views
from . import views
from .views import *


urlpatterns = [
    
    path('', index, name='index'),
  
#Dashboard

    path('dashboard/', dashboard, name='dashboard'),
   
    path('agent/create/', views.create_agent, name='create_agent'),
    path('agent/list/', views.agent_list, name='agent_list'),  # URL to create agent

    path('agent-activities/', views.agent_activity_list, name='agent_activity_list'),
     path('agent/<int:pk>/activity/', views.add_agent_activity, name='add_agent_activity'),
    path('agent/<int:agent_id>/', views.agent_detail, name='agent_detail'),
    path('scrap-report/', monthly_scrap_report, name='monthly_scrap_report'),  # No year or month here
    path('scrap-report/<int:year>/<int:month>/', monthly_scrap_report, name='monthly_scrap_report_with_date'),
    path('agent/<int:pk>/', views.agent_detail, name='agent_detail'),

    path('scrap-week-report/', weekly_scrap_report, name='weekly_scrap_report'),  # No year or week here
    path('scrap-week-report/<int:year>/<int:week>/', weekly_scrap_report, name='weekly_scrap_report_with_date'),
    
    
     path('production_list', views.production_list, name='production_list'),
    path('<int:pk>/', views.production_detail, name='production_detail'),
    path('create/', views.create_production, name='create_production'),
    path('<int:pk>/update/', views.update_production, name='update_production'),
    path('<int:pk>/delete/', views.delete_production, name='delete_production'),
    path('production/<int:pk>/delete/', views.delete_production, name='delete_production'),
    path('api/', views.production_api, name='production_api'),

    path('monthly-output/', monthly_output_view, name='monthly_output'),
    path('capture_deposition/', views.capture_deposition, name='capture_deposition'),
    path('deposition_success/', views.deposition_success, name='deposition_success'),

    path('record_output/<int:pk>/', views.record_output, name='record_output'),
    


   # path('monthly_percentages/<int:year>/<int:month>/', views.monthly_percentages_view, name='monthly_percentages'),
    path('monthly_percentages/<int:year>/<int:month>/', views.monthly_percentages_view, name='monthly_percentages'),
]


    




     

   

   

    



