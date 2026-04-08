# project/urls.py
from django.contrib import admin
from django.urls import path
from . import views
from .views import *


urlpatterns = [
    # path('aptibohook/', views.aptibohook, name='aptibohook'),
    path('aptibot_aptibo_hook/', views.aptibot_aptibo_hook, name='aptibot_aptibo_hook'),

    # path('aptibo/create_customer/', views.aptibo_create_customer, name='aptibo_create_customer'),
    path('aptibo/create_business/<int:customer_id>/', views.create_business, name='aptibo_create_business'),
    path('aptibo/update_business_stage/<int:business_id>/', views.update_business_stage,
         name='aptibo_update_business_stage'),
    path('aptibo/create_user/<int:business_id>/', views.create_user_aptibo, name='aptibo_create_user'),
    path('aptibo/update_user_stage/<int:user_id>/', views.update_user_stage, name='aptibo_update_user_stage'),
    path('aptibo/delete_business/<int:business_id>/', views.delete_business, name='aptibo_delete_business'),
    path('aptibo/delete_user/<int:user_id>/', views.delete_business_user, name='aptibo_delete_user'),
    path('aptibo/businesss_stage_poke/<int:business_id>/', views.businesss_stage_poke, name='businesss_stage_poke'),

    # Business management URLs


    path('business-wheels/', views.business_wheels_manager, name='business_wheels_manager'),
    path('create-wheel/', views.create_wheel, name='create_wheel'),
    path('create-component/<int:wheel_id>/', views.create_component, name='create_component'),
    path('create-checklist-item/<int:component_id>/', views.create_checklist_item, name='create_checklist_item'),

    # path('manage-component-movements/<int:user_id>/', manage_component_movements, name='manage_component_movements'),
    path('get-logs/', get_component_movement_logs, name='get_component_movement_logs'),
    path('get-current-result/', get_current_result, name='get_current_result'),
    path('get-component-movement-logs/', get_component_movement_logs, name='get_component_movement_logs'),



    path('business/<int:business_id>/health/', business_health_dashboard, name='business_health_dashboard'),
    path('business/<int:business_id>/user/<int:user_id>/interaction/',
         user_component_interaction,
         name='user_component_interaction'),

    # Aptibo URLS NEW STARTS HERE
    # path('build-team/<int:business_id>/', views.build_aptibo_team, name='build_aptibo_team'),
    path('aptibo/dashboard/<int:business_id>/', views.aptibo_dashboard, name='aptibo_dashboard'),
    path('aptibo/update-profile/<int:business_id>/', views.update_aptibo_profile, name='update_aptibo_profile'),
    path('aptibo/delete-business/<int:business_id>/', views.delete_aptibo_business, name='delete_aptibo_business'),
    path('aptibo/wheel/reset/<int:business_id>/wheels/reset/', views.reset_business_wheels, name='reset_business_wheels'),
    # In urls.py
    path('aptibo/wm/<int:business_id>/manage-components/<str:wheel_head_id>/', views.manage_wheel_components,
         name='manage_wheel_components'),
    path('aptibo/configure-wheels/<int:business_id>/', views.configure_business_wheels,
         name='configure_business_wheels'),
    path('aptibo/configure-movement/<int:business_id>/<int:wheel_head_id>/', views.configure_wheel_movement,
         name='configure_wheel_movement'),

    path('business/<int:business_id>/user/<int:aptibo_user_id>/data-collection/', views.data_collection_forms,
         name='data_collection_forms'),
    path('business/<int:business_id>/user/<int:aptibo_user_id>/data-collection/wheel/<int:wheel_id>/',
         views.data_collection_forms, name='data_collection_forms_wheel'),
    path('business/<int:business_id>/user/<int:aptibo_user_id>/update-movement-log/', views.update_movement_log,
         name='update_movement_log'),

    path('automatic-data-updation/<int:business_id>/<int:aptibo_user_id>/',
         views.automatic_data_form_updation,
         name='automatic_data_form_updation'),
    path('automatic-data-updation/<int:business_id>/<int:aptibo_user_id>/<int:wheel_id>/',
         views.automatic_data_form_updation,
         name='automatic_data_form_updation_with_wheel'),
    path('update-movement-log/<int:movement_head_id>/',
         views.update_movement_log_nw,
         name='update_movement_log_nw'),
    # path('get-component-details/<int:movement_head_id>/',
    #      views.get_component_details, name='get_component_details'),
    path('process-configuration/<int:business_id>/<int:aptibo_user_id>/',
         views.process_configuration,
         name='process_configuration'),

    path('get_checklist_items/<int:component_id>/', views.get_checklist_items, name='get_checklist_items'),
    path('add_checklist_item/', views.add_checklist_item, name='add_checklist_item'),
    path('delete_checklist_item/', views.delete_checklist_item, name='delete_checklist_item'),

    # Aptibo URLS NEW ends  HERE

    # Aptibot URLS NEW STARTS HERE
    path('aptiboleads/<int:business_id>/<int:user_id>/leads/', views.lead_management_aptibo, name='lead_management_aptibo'),
    path('aptibo/<int:business_id>/<int:user_id>/leads/add/', add_lead, name='add_lead'),
    path('aptibo/leads/<int:lead_id>/<int:user_id>/update/', update_lead, name='update_lead'),
    path('aptibo/leads/<int:lead_id>/<int:user_id>/delete/', delete_lead, name='delete_lead'),
    path('aptibo/la/<int:business_user_id>/lead-report/', views.lead_analysis_report_aptibo, name='lead_analysis_report_aptibo'),
    path('manage_operational_areas/<int:business_id>/<int:user_id>/', views.manage_operational_areas_aptibo, name='manage_operational_areas_aptibo'),

    path('aptibot/', views.aptibot_home, name='aptibot_home'),
    path('aptibot/<int:business_usr_id>/', views.aptibot_home, name='aptibot_home_with_id'),
    path('aptibot/<int:business_usr_id>/dashboard/', views.aptibot_dashboard, name='aptibot_dashboard'),

    path('aptibot/otp-request/', views.aptibot_otp_request, name='aptibot_otp_request'),

    path('cashbank-transactions/', CashBankTransListView_aptibo.as_view(), name='cashbank_trans_list_aptibo'),
    path('cashbank-transactions/new/', CashBankTransCreateView_aptibo.as_view(), name='cashbank_trans_create_aptibo'),
    path('cashbank-transactions/<int:pk>/', CashBankTransViewView_aptibo.as_view(), name='cashbank_trans_view_aptibo'),
    path('cashbank-transactions/<int:pk>/edit/', CashBankTransEditView_aptibo.as_view(), name='cashbank_trans_edit_aptibo'),
    path('cashbank-transactions/<int:pk>/delete/', CashBankTransDeleteView_aptibo.as_view(), name='cashbank_trans_delete_aptibo'),
    path('item-autocomplete/', ItemAutocompleteView_aptibo.as_view(), name='item_autocomplete_aptibo'),
    path('get-account-subgroups/', AccountSubgroupView_aptibo.as_view(), name='get_account_subgroups_aptibo'),
    path('cashbank/trans/<int:pk>/print/', CashBankVoucherPrint_aptibo.as_view(), name='cashbank_trans_print_aptibo'),
    path('cashbank/trans/<int:pk>/invoice/', CashBankInvoicePrint_aptibo.as_view(), name='cashbank_trans_invoice_aptibo'),
    path('cashbank-transactions/new/<str:trans_type>/', CashBankTransCreateView_aptibo.as_view(), name='cashbank_trans_create_with_type_aptibo'),
    path('cashbank-transactions/new/<str:trans_type>/<str:party_id>/', CashBankTransCreateView_aptibo.as_view(), name='cashbank_trans_create_with_type_party_aptibo'),
    path('contra-entry/', ContraEntryView_aptibo.as_view(), name='contra_entry_aptibo'),
    path('tax-reports/', views.TaxReportsView_aptibo.as_view(), name='tax_reports_aptibo'),
    path('invoice/<str:doc_num>/', PublicInvoiceView.as_view(), name='public_invoice'),
    path('addressbook-billing/<int:addressbook_id>/', AddressBookBillingView_aptibo.as_view(), name='addressbook_billing_aptibo'),

    path('cash-bank-report/', cash_bank_trans_report_aptibo, name='cash_bank_report_aptibo'),
    path('income-expense-report/', income_expense_report_aptibo, name='income_expense_report_aptibo'),
    path('reports/credit-debit/', views.credit_debit_report_aptibo, name='credit_debit_report_aptibo'),

    path('aptibot/<int:business_id>/update/', views.update_aptibot_profile, name='update_aptibot_profile'),
    path('aptibot/<int:business_id>/delete/', views.delete_aptibot_business, name='delete_aptibot_business'),
    path('business/<int:business_id>/configure-web-ai/<int:user_id>/', views.configure_web_ai, name='configure_web_ai'),

    path('aptibo/staff-work-details/<int:business_id>/<int:user_id>/', views.staff_work_details,
         name='staff_work_details'),


    path('aptibo/activity-tracker/<int:business_id>/<int:user_id>/', views.login_activity_tracker,
             name='login_activity_tracker'),

    # urls.py (add this pattern)

    path('consultant/login/', views.consultant_login, name='consultant_login'),
    path('consultant/register/', views.consultant_register, name='consultant_register'),
    path('consultant/logout/', views.consultant_logout, name='consultant_logout'),
    path('consultant/dashboard/', views.consultant_dashboard, name='consultant_dashboard'),
    path('consultant/password-reset/', views.consultant_password_reset, name='consultant_password_reset'),



# Batch management URLs
    path('aptibot/<int:business_id>/<int:business_user_id>/batch/', views.batch_management, name='batch_management'),
    path('aptibot/<int:business_id>/<int:business_user_id>/batch/create/', views.create_batch, name='create_batch'),
    path('aptibot/<int:business_id>/<int:business_user_id>/batch/update/<int:batch_id>/', views.update_batch, name='update_batch'),
    path('aptibot/<int:business_id>/<int:business_user_id>/batch/delete/<int:batch_id>/', views.delete_batch, name='delete_batch'),
    path('aptibot/<int:business_id>/<int:business_user_id>/batch/<int:batch_id>/add-leads/', views.add_leads_to_batch, name='add_leads_to_batch'),
    path('aptibot/<int:business_id>/<int:business_user_id>/batch/<int:batch_id>/import-leads/', views.import_leads_to_batch, name='import_leads_to_batch'),
    path('aptibot/<int:business_id>/<int:business_user_id>/batch/<int:batch_id>/remove-lead/<int:lead_id>/', views.remove_lead_from_batch, name='remove_lead_from_batch'),
    path('aptibot/<int:business_id>/<int:business_user_id>/batch/<int:batch_id>/responsible-users/', views.get_batch_responsible_users, name='get_batch_responsible_users'),



    path('consultant/update-email/', views.update_consultant_email, name='update_consultant_email'),
    path('consultant/change-password/', views.change_consultant_password, name='change_consultant_password'),
    path('consultant/delete-account/', views.delete_consultant_account, name='delete_consultant_account'),
    path('get-movement-logs/<int:movement_head_id>/', views.get_movement_logs, name='get_movement_logs'),

    path('aptibo-teams/<int:business_id>/', views.aptibo_teams, name='aptibo_teams'),
    path('aptibo-teams/add-user/<int:business_id>/', views.add_team_user, name='add_team_user'),
    path('aptibo-teams/process-user/<int:operation_id>/', views.process_team_user, name='process_team_user'),

    path('aptibo/<int:business_usr_id>/add-owner/', views.add_business_owner, name='add_business_owner'),

    path('aptibo/dash_nw/', views.dash_nw, name='dash_nw'),
    path('aptibo/usr_delete/<int:user_id>/', views.delete_business_user_view, name='delete_business_user_view'),

    path('aptibo/payment-plans/<int:business_usr_id>/', views.payment_plans_view, name='payment_plans'),

    path('trigger-notifications/', views.trigger_daily_component_notifications, name='trigger_notifications'),

    path('aptibo/address-book/<int:busr_id>/', views.manage_aptibo_address_book, name='manage_aptibo_address_book'),


    ###### APTIBOSHIP URLS STARTS HERE ######
    path('aptiboship/<int:business_id>/', views.aptiboship_overview, name='aptiboship_overview'),
    path('aptiboship/<int:business_id>/register/', views.register_aptiboship, name='register_aptiboship'),
    path('aptiboship/<int:business_id>/communicate/', views.aptiboship_communicate, name='aptiboship_communicate'),
    path('aptiboship/<int:business_id>/create_plan/', views.aptiboship_create_plan, name='aptiboship_create_plan'),
    path('aptiboship/<int:business_id>/view_plans/', views.aptiboship_view_plans, name='aptiboship_view_plans'),
    path('aptiboship/plan/<int:plan_id>/approve/', views.aptiboship_approve_plan, name='aptiboship_approve_plan'),
    path('aptiboship/<int:business_id>/complete_stage/', views.aptiboship_complete_stage,
         name='aptiboship_complete_stage'),
    # Add these to your existing Aptiboship URLs
    path('aptiboship/<int:business_id>/check_business_data/', views.check_business_data, name='check_business_data'),
    path('aptiboship/<int:business_id>/reset_business_data/', views.reset_business_data, name='reset_business_data'),
    path('aptiboship/<int:business_id>/manage_business/', views.manage_business_data, name='manage_business_data'),


    path('aptiboship/<int:business_id>/update_checklist/', views.aptiboship_update_checklist, name='aptiboship_update_checklist'),

    path('aptiboship/<int:business_id>/files/', views.aptiboship_files_view, name='aptiboship_files_view'),

    path('aptiboship/<int:business_id>/change_stage/', views.aptiboship_change_stage, name='aptiboship_change_stage'),

    path('aptibot-help/<str:encrypted_id>/<str:otp>/', views.aptibot_help_page, name='aptibot_help_page'),

    # NEW: Add Aptibo AI page
    path('aptibo-ai/<str:encrypted_id>/<str:otp>/', views.aptibo_ai_page, name='aptibo_ai_page'),
    ###### APTIBOSHIP URLS ENDS  HERE ######
    path('aptibo-ai/generate-summary/', views.generate_summary, name='generate_summary'),
    path('aptibo-ai/generate-insights/', views.generate_insights, name='generate_insights'),

    path('aptibook-report/<str:encrypted_id>/<str:otp>/', views.aptibook_report, name='aptibook_report'),

    path('aptibo-ai-plan/<str:encrypted_id>/<str:otp>/', views.aptibo_ai_plan, name='aptibo_ai_plan'),

    path('aptibo-ai/access-denied/', views.access_denied_page, name='aptibo_access_denied'),

    # path('aptibo/send-new-url/', views.send_new_url, name='send_new_url'),
    path('aptibo-ai-aptibot/<str:encrypted_id>/<str:otp>/', views.aptibot_questions_page, name='aptibot_questions_page'),

    path('aptibook/<str:encrypted_id>/<str:otp>/<int:plan_id>/', views.aptibook_view, name='aptibook'),
    path('aptibo-ai-payments/<str:encrypted_id>/<str:otp>/', views.aptibo_ai_payments, name='aptibo_ai_payments'),

    # path('testpage/', views.testpage, name='testpage'),

]