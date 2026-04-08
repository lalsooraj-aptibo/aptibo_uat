import hashlib
import pprint
import queue
import random
import re
import string
import threading
import os
from collections import defaultdict
from io import StringIO
import qrcode
import io
import base64
from django.views.decorators.http import require_GET
from django.contrib.auth.hashers import make_password
from django.http import JsonResponse
from django.core import serializers

from django.conf import settings
from dateutil.relativedelta import relativedelta
from webapp.leads.service import fetch_latest_leads
import json
from django.core.exceptions import ValidationError
from datetime import date
from django.db import transaction,IntegrityError
from django.template.defaultfilters import upper
from django.utils import timezone
from datetime import datetime, time,timedelta
from django.template.loader import render_to_string
from openpyxl.descriptors import DateTime
from xhtml2pdf import pisa
import pdfkit
from io import BytesIO, TextIOWrapper
from urllib.parse import urlencode
from django.urls import reverse
from decimal import Decimal,InvalidOperation
from django.db.models import Count, Q, F, Subquery, ExpressionWrapper, fields, Avg, Max, Min, Value, DecimalField, Case, \
    When, FloatField
from django.db.models.functions import Coalesce
from django.db.models.functions import TruncDate
from django.utils import timezone
from datetime import timedelta

from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone
from decimal import Decimal
import json

from django.db.models.functions import TruncDate

import requests
from django.db.models import Sum, Q, Count, Prefetch,Exists, OuterRef
from django.shortcuts import render

# Create your views here.
from django.shortcuts import render
# core/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required,user_passes_test
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import ListView, DetailView
from google import genai
from openai import OpenAI

from browsap import settings
from webapp.models import *
from django.contrib.auth import authenticate, login, logout
from webapp.models import Profile
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404
from django.core.exceptions import PermissionDenied, ObjectDoesNotExist
from django.core.files.storage import FileSystemStorage
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden, Http404, HttpResponseNotAllowed, \
    HttpResponseBadRequest, HttpResponseRedirect
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import json
import pandas as pd
from io import BytesIO
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods, require_POST

from webapp.utils import amount_to_words

import csv
from django.core.exceptions import PermissionDenied
# views.

live_systm = settings.live_systm # this indicates it will send payment notification & other details to cusotmer.
url_lnk = settings.url_lnk #'https://aptibotdemo.aptibo.com/'
WABA_API_KEY =settings.WABA_API_KEY #''
WABA_PHN_ID = settings.WABA_PHN_ID #''

client = OpenAI(api_key=settings.client_OpenAI)
ai_model =settings.client_OpenAI #'gpt-4o-mini'
language_str=settings.language_str #'English'
# This is maximum reply gpt will give, more that a office cotact number chat is provided.

allow_operatinal_staff_to_get_work=settings.allow_operatinal_staff_to_get_work #True
allow_to_mark_operation_complete_on_work_assessment_filling=settings.allow_to_mark_operation_complete_on_work_assessment_filling # True
Maximum_Limit_GPT_Records = settings.Maximum_Limit_GPT_Records #15
Office_Contact_Phn =settings.Office_Contact_Phn #  '917012644461'
office_chat_link =settings.office_chat_link #https://wa.me/'+Office_Contact_Phn
aptibo_chat_link ='https://wa.me/918330061009'
company_phn_accounts=settings.company_phn_accounts #'917012644461'
company=settings.company # 'Aptibo Solutions'
company_loc=settings.company_loc #'Kannur'
company_state=settings.company_state #'KERALA'
company_pay_noti_temp_name =settings.company_pay_noti_temp_name # 'aptibot_payment_notification'
company_user_reg_temp_name=settings.company_user_reg_temp_name
company_pay_msg=settings.company_pay_msg # 'We are delighted to have you join us.'
aptibot_payment_noti_url = settings.aptibot_payment_noti_url
aptibot_invoice_tem_01=settings.aptibot_invoice_tem_01

support_flw_id=settings.support_flw_id # '695019002917355'
# payment_flw_id=settings.payment_flw_id #'1485847772840448'
add_deal_flw_id=settings.add_deal_flw_id #'1287622982928215'
update_deal_flw_id=settings.update_deal_flw_id #'1348377556246889'
cust_entry_flw_id=settings.cust_entry_flw_id #'1238142318317254'

lead_entry_flw_prefil_mobile= settings.lead_entry_flw_prefil_mobile  #'723188010119545'
lead_entry_flw_prefil_mobile_aptibo=settings.lead_entry_flw_prefil_mobile_aptibo
aptibo_user_reg_msg_1_flw=settings.aptibo_user_reg_msg_1_flw
aptibo_user_reg_msg_2_flw=settings.aptibo_user_reg_msg_2_flw
aptibo_user_reg_msg_3_flw =settings.aptibo_user_reg_msg_3_flw
aptibo_user_reg_msg_2_ai_flw =settings.aptibo_user_reg_msg_2_ai_flw
profile_flw=settings.profile_flw

work_create_flw_id=settings.work_create_flw_id #2001982853875383
work_upd_flw_id=settings.work_upd_flw_id #1101524335284594

message_content_sm_sales_closing_eng = (
    f'✅ Module and user configured successfully.\n\n'
    f'🌟 *aptibo Guarantees Business Growth* 🌟\n\n'
    f'If you and your team use aptibo properly for the next 3 months, you\'ll achieve sustainable growth! 🚀\n\n'
    f'📊 *What You\'ll Get:*\n'
    f'----------------------------------\n'
    f'🔹 1. Low-cost, high-impact marketing strategies\n'
    f'🔹 2. AI-powered insights for new marketing methods\n'
    f'🔹 3. Real data on your current market presence\n'
    f'🔹 4. Your most profitable products/services\n'
    f'🔹 5. The real reasons behind low sales\n'
    f'🔹 6. AI tips to boost sales with your team\n\n'
    f'💸 *Just ₹699!* for 3 months\n'
    f'✅ *Result Guarantee*: Money back if unsatisfied! *\n\n'
    f'📈 Get ready to take your business to the next level!'
)

message_content_sm_sales_closing_mal = (
f'✅ Module and user configured successfully.\n\n'
    f'🌟 *നിങ്ങളുടെ ബിസിനസ്സ് വളർച്ചയ്ക്ക് aptibo വാഗ്ദാനം* 🌟\n\n'
    f'വരുന്ന 3 മാസം നിങ്ങളും ടീമും aptibo കൃത്യമായി ഉപയോഗിക്കുകയാണെങ്കിൽ, സുസ്ഥിര വളർച്ചയിലേക്ക്! 🚀\n\n'
    f'📊 *നിങ്ങൾക്ക് ലഭ്യമാകുന്ന വിവരങ്ങൾ:*\n'
    f'----------------------------------\n'
    f'🔹 1. ചിലവ് കുറഞ്ഞ, ഫലപ്രദമായ മാർക്കറ്റിംഗ് രീതികൾ\n'
    f'🔹 2. പുതിയ മാർക്കറ്റിംഗ് രീതികൾക്കായുള്ള AI ഇൻസൈറ്റ്സ്\n'
    f'🔹 3. നിങ്ങളുടെ ബിസിനസ്സിന്റെ യഥാർത്ഥ മാർക്കറ്റ് പ്രഭാവം\n'
    f'🔹 4. ഏറ്റവും ലാഭകരമായ ഉൽപ്പന്നങ്ങൾ/സേവനങ്ങൾ\n'
    f'🔹 5. സെയിൽ കുറവിന് പിന്നിലെ യഥാർത്ഥ കാരണങ്ങൾ\n'
    f'🔹 6. ടീം ഉപയോഗിച്ച് കൂടുതൽ സെയിലുകൾക്കുള്ള AI ടിപ്പ്സ്\n\n'
    f'💸 മൂന്നു മാസത്തേക്ക് *699 രൂപ മാത്രം!*\n'
    f'✅ *റിസൾട്ട് ഉറപ്പ്*: ഫലം കിട്ടിയില്ലെങ്കിൽ, പണം തിരികെ! *\n\n'
    f'📈 നിങ്ങളുടെ ബിസിനസ്സിനെ അടുത്ത ലെവലിലേക്ക് എത്തിക്കാൻ തയ്യാറാകൂ!'
)

cash_bank_trans_flw_id= settings.cash_bank_trans_flw_id


logo_url=settings.logo_url # '/static/images/logo.png'
# This is a flag to send notification,
# if it is set to true,
# teamlead in operation will get notification when payment is done
# if it is false
# tealead in operation will get notification after marking sales_closed status.
# And accountant will get notification of payment when the operation team lead
# Mark any of the operation as complete.

is_operation_only_after_payment =settings.is_operation_only_after_payment # True

api_key_gemni =settings.api_key_gemni # ""

# static_folder_path = '/static/gpt'
# system_prompt_file = os.path.join(static_folder_path, 'system_prompt.txt')
# Path to the static folder (relative to the script's location)
static_folder_path = os.path.join(os.path.dirname(__file__), 'gpt')

# Path to the system prompt file
system_prompt_file = os.path.join(static_folder_path, 'system_prompt.txt')

WABA_API_KEY_aptibo = 'EAB3hg0zuDZD'
WABA_PHN_ID_aptibo = '29'


SECRET_KEY = getattr(settings, 'ENCRYPTION_KEY', 'Aptibot2024HelpKey')


class SimpleOTPManager:
    """
    Simple OTP system with encrypted IDs
    """

    @staticmethod
    def encrypt_id(community_id):
        """Simple ID encryption"""
        # Convert to string and add salt
        raw_id = f"{community_id}_{SECRET_KEY}"
        # Simple hash-based encryption
        encrypted = hashlib.md5(raw_id.encode()).hexdigest()[:10]
        return encrypted

    @staticmethod
    def decrypt_id(encrypted_id):
        """Try to find community member by encrypted ID"""
        # Get all community members and find matching encrypted ID
        members = AptiboBusinessCommunity.objects.filter(allow_usage=True)
        for member in members:
            if SimpleOTPManager.encrypt_id(member.id) == encrypted_id:
                return member
        return None

    @staticmethod
    def generate_otp():
        """Generate 6-digit OTP"""
        return ''.join(random.choices(string.digits, k=6))

    @staticmethod
    def create_help_access(mobile_number, expires_hours=24):
        """
        Create OTP access for mobile number
        Returns: (encrypted_id, otp, help_url) or None if not authorized
        """
        try:
            member = AptiboBusinessCommunity.objects.get(
                mobile=mobile_number,
                allow_usage=True
            )

            # Generate OTP
            otp = SimpleOTPManager.generate_otp()
            encrypted_id = SimpleOTPManager.encrypt_id(member.id)

            # Store OTP in database
            member.help_otp = otp
            member.help_otp_created = timezone.now()
            member.help_otp_expires = timezone.now() + timedelta(hours=expires_hours)
            member.help_otp_used = False
            member.save()

            # Generate help URL
            help_url = f"/{encrypted_id}/{otp}/"

            return encrypted_id, otp, help_url

        except AptiboBusinessCommunity.DoesNotExist:
            return None

    @staticmethod
    def verify_help_access(encrypted_id, otp):
        """
        Verify OTP access
        Returns: (member, message) or (None, error_message)
        """
        try:
            # Find member by encrypted ID
            member = SimpleOTPManager.decrypt_id(encrypted_id)
            if not member:
                return None, "Invalid access"

            # Check OTP
            if not member.help_otp or member.help_otp != otp:
                return None, "Invalid OTP"

            # Check if used
            # if member.help_otp_used:
            #     result = SimpleOTPManager.create_help_access('917012644461')
            #     if result:
            #         encrypted_id, otp, help_url = result
            #         print('url_str', f"{help_url}")
            #     return None, "OTP already used"

            # Check expiry
            if member.help_otp_expires and timezone.now() > member.help_otp_expires:
                return None, "OTP expired"

            # Mark as used
            member.help_otp_used = True
            member.save()

            return member, "Access granted"

        except Exception as e:
            return None, f"Access error: {str(e)}"

def is_superuser(user):
    return user.is_superuser


def superuser_login_aptibo(request):
    if request.method == 'POST':
        # print('okey','assa')
        username = request.POST.get('username')
        password = request.POST.get('password')

        # Authenticate user
        user = authenticate(request, username=username, password=password)

        if user is not None and user.is_superuser:
            # Login the user
            print('okey', 'sasa')
            login(request, user)

            return redirect('superuser_dashboard_aptibo')
        else:
            print('okey', 'Invalid credentials or not a superuser')
            messages.error(request, 'Invalid credentials or not a superuser.')

    return render(request, 'superuser_login_aptibo.html')


@login_required
@user_passes_test(is_superuser)
def superuser_dashboard_aptibo(request):
    # Get all AptiboBusiness objects
    all_businesses = AptiboBusiness.objects.all().order_by('-created_at')

    # Paginate the results (20 per page)
    paginator = Paginator(all_businesses, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
    }

    return render(request, 'superuser_dashboard_aptibo.html', context)

def get_related_data_by_mobile(mobile):
    """Get all related data for a mobile number"""
    data = {
        'mobile': mobile,
        'aptibo_business': None,
        'aptibo_business_users': None,
        'messages': None,
        'stage_communications': None,
        'challenge_data': None,
        'contest_data': None,
        'aptiboship_data': None,
        'visitor_prebooks': None,  # Add this line
    }

    try:
        # Get AptiboBusiness via Customer.phone1
        data['aptibo_business'] = AptiboBusiness.objects.filter(
            customer__phone1=mobile
        ).first()

        # Get AptiboBusinessUsers via Customer.phone1
        data['aptibo_business_users'] = AptiboBusinessUser.objects.filter(
            customer__phone1=mobile
        )

        # Get Messages via fromId
        data['messages'] = Message.objects.filter(fromId=mobile).order_by('-timestamp')[:20]  # Last 20 messages

        # Get Stage Communications via business_stage.aptibo_business.customer.phone1
        if data['aptibo_business']:
            data['stage_communications'] = AptiboshipStageCommunication.objects.filter(
                business_stage__aptibo_business=data['aptibo_business']
            ).order_by('-created_at')[:10]

        # Get Challenge Data
        data['challenge_data'] = aptibo_challange_data.objects.filter(
            mobile_number=mobile
        ).order_by('-created_dt')[:10]

        # Get Contest Data
        data['contest_data'] = aptibo_contest_data.objects.filter(
            mobile_number=mobile
        ).order_by('-created_dt')[:10]

        # Get Aptiboship Data
        data['aptiboship_data'] = aptibo_aptiboship_data.objects.filter(
            mobile_number=mobile
        ).order_by('-created_dt')[:10]

        data['visitor_prebooks'] = Visitor_Prebook.objects.filter(
            mobile=mobile
        ).order_by('-created_at')[:10]

    except Exception as e:
        print(f"Error getting related data: {e}")

    return data






### THE BULB BUSINESS NOTIFICATION #####
def is_aptibo_business(fromId):
    """
    Check if the fromId exists as phone1 in Customer that has an AptiboBusiness

    Args:
        fromId (str): The mobile number to check

    Returns:
        bool: True if exists as AptiboBusiness customer phone1, False otherwise
    """
    return AptiboBusiness.objects.filter(
        customer__phone1=fromId
    ).exists()


def create_valid_whatsapp_url(mobile):
    message_text_url = ''
    encrypted_id = ''
    otp = ''
    help_url = None

    try:
        member = AptiboBusinessCommunity.objects.get(
            mobile=mobile,
            allow_usage=True
        )
        encrypted_id = SimpleOTPManager.encrypt_id(member.id)

        # Check if we have an existing OTP
        if member.help_otp:
            otp = member.help_otp
            # Verify if the existing OTP is still valid
            valid_member, message = SimpleOTPManager.verify_help_access(encrypted_id, otp)

            if valid_member:
                # OTP is valid - create URL
                help_url = f"/{encrypted_id}/{otp}/"
            else:
                # OTP is invalid/expired - create new one
                result = SimpleOTPManager.create_help_access(str(mobile))
                if result:
                    encrypted_id, otp, help_url = result
        else:
            # No existing OTP - create new one
            result = SimpleOTPManager.create_help_access(str(mobile))
            if result:
                encrypted_id, otp, help_url = result

    except AptiboBusinessCommunity.DoesNotExist:
        # Member not found or not allowed to use the system
        print(f"Member with mobile {mobile} not found or not allowed")
        return None, None, None
    except Exception as e:
        # Handle any other unexpected errors
        print(f"Error creating WhatsApp URL: {str(e)}")
        return None, None, None

    return encrypted_id, otp, help_url
def get_recent_message_count(mobile, days_back=2):
    """
    Get total count of messages (both inbound and outbound) for a mobile number
    in the last specified days

    Args:
        mobile (str): The mobile number
        days_back (int): Number of days to check back

    Returns:
        int: Total message count
    """
    from datetime import timedelta
    from django.utils import timezone

    # Calculate the date range
    end_date = timezone.now()
    start_date = end_date - timedelta(days=days_back)

    # Count messages (both inbound and outbound) for this mobile in the date range
    message_count = Message.objects.filter(
        fromId=mobile,
        timestamp__range=[start_date, end_date]
    ).count()

    return message_count
def has_recent_same_message(mobile, message_template, days_back=2):
    """
    Check if the same message template was sent to this mobile number recently
    (today or yesterday by default)

    Args:
        mobile (str): The mobile number
        message_template (str): The message template name
        days_back (int): Number of days to check back

    Returns:
        bool: True if same message was sent recently, False otherwise
    """
    from datetime import timedelta
    from django.utils import timezone

    # Calculate the date range
    end_date = timezone.now()
    start_date = end_date - timedelta(days=days_back)

    # Check for messages with same template to same mobile in the date range
    recent_messages = Message.objects.filter(
        fromId=mobile,
        text=message_template,
        direction='outbound',
        status='accepted',
        timestamp__range=[start_date, end_date]
    ).exists()

    return recent_messages
def get_questions_for_mobile(mobile, category=None):
    """
    Get questions for a mobile number, optionally filtered by category
    Returns questions that haven't been answered yet
    """
    answered_question_ids = AptiboCommunity_Answers.objects.filter(
        mobile=mobile
    ).values_list('question_id', flat=True)

    questions = AptiboCommunity_Questions.objects.filter(
        is_active=True
    ).exclude(id__in=answered_question_ids)

    if category:
        questions = questions.filter(category=category)

    return questions.order_by('category', 'display_order')
def get_unanswered_questions_count(mobile, category=None):
    """
    Get count of unanswered questions for a mobile
    """
    return get_questions_for_mobile(mobile, category).count()


def check_business_age_restriction(aptibo_business):
    """
    Check if business is older than 7 days to allow certain operations
    Returns: (is_allowed, days_passed, message)
    """
    if not aptibo_business or not aptibo_business.created_at:
        return False, 0, "Business creation date not found"

    current_time = timezone.now()
    days_passed = (current_time - aptibo_business.created_at).days

    if days_passed < 7:
        return False, days_passed, f"This service will be available after 7 days. Currently on day {days_passed + 1}."
    else:
        return True, days_passed, "Service is available"
def get_aptiboship_business_summary(aptibo_business):
    """
    Comprehensive function to analyze Aptiboship plans and components for a business
    Returns detailed summary with counts and status distribution
    """
    from django.utils import timezone
    from datetime import timedelta
    from django.db.models import Count, Q

    try:
        # Get all plans for this business
        business_stages = AptiboshipBusinessStage.objects.filter(
            aptibo_business=aptibo_business
        )

        if not business_stages.exists():
            return {
                'success': False,
                'message': 'No Aptiboship plans created yet for this business.',
                'total_plans': 0,
                'total_components': 0,
                'component_status_distribution': {},
                'pending_components_count': 0,
                'overdue_components_count': 0,
                'active_plans_count': 0
            }

        # Get all stage plans for these business stages
        stage_plans = AptiboshipStagePlan.objects.filter(
            business_stage__in=business_stages
        )

        # Get all plan book components across all plans
        all_plan_books = AptiboPlanBook.objects.filter(
            stage_plan__in=stage_plans
        )

        # Basic counts
        total_plans = stage_plans.count()
        total_components = all_plan_books.count()

        # Count active plans (plans that are not completed/cancelled)
        active_plans = stage_plans.exclude(
            status__in=['completed', 'cancelled']
        ).count()

        # Component status distribution
        status_distribution = all_plan_books.values(
            'component_status'
        ).annotate(
            count=Count('id')
        ).order_by('component_status')

        # Convert to dictionary for easier access
        status_distribution_dict = {
            item['component_status']: item['count']
            for item in status_distribution
        }

        # Count pending components
        pending_components_count = all_plan_books.filter(
            component_status__in=['pending', 'in_progress']
        ).count()

        # Count overdue components
        today = timezone.now().date()
        overdue_components_count = 0

        for component in all_plan_books.filter(
                component_status__in=['pending', 'in_progress'],
                activated_date__isnull=False,
                estimated_time_days__gt=0
        ):
            due_date = component.activated_date.date() + timedelta(days=component.estimated_time_days)
            if today > due_date:
                overdue_components_count += 1

        # Generate summary message
        if total_plans == 0:
            summary_message = "No detailed plans created yet."
        else:
            completed_components = status_distribution_dict.get('completed', 0)
            completion_rate = (completed_components / total_components * 100) if total_components > 0 else 0

            summary_message = (
                f"Business has {total_plans} plan(s) with {total_components} total components. "
                f"{active_plans} plan(s) are currently active. "
                f"Progress: {completed_components}/{total_components} components completed ({completion_rate:.1f}%). "
            )

            if pending_components_count > 0:
                summary_message += f"{pending_components_count} components pending. "

            if overdue_components_count > 0:
                summary_message += f"⚠️ {overdue_components_count} components are overdue."
            else:
                summary_message += "No overdue components."

        return {
            'success': True,
            'message': summary_message,
            'total_plans': total_plans,
            'total_components': total_components,
            'active_plans_count': active_plans,
            'component_status_distribution': status_distribution_dict,
            'pending_components_count': pending_components_count,
            'overdue_components_count': overdue_components_count,
            'detailed_breakdown': {
                'plans_by_status': stage_plans.values('status').annotate(count=Count('id')),
                'components_by_plan_type': all_plan_books.values(
                    'stage_plan__plan_name',
                    'component_status'
                ).annotate(count=Count('id'))
            }
        }

    except Exception as e:
        return {
            'success': False,
            'message': f'Error analyzing business plans: {str(e)}',
            'total_plans': 0,
            'total_components': 0,
            'component_status_distribution': {},
            'pending_components_count': 0,
            'overdue_components_count': 0,
            'active_plans_count': 0
        }




### BULK BUSINESS NOTIFICATION ENDS #######
@login_required
@user_passes_test(is_superuser)
def upload_aptiboship_files(request):
    # Get all active program stages for the dropdown
    program_stages = AptiboshipProgramStage.objects.filter(is_active=True).order_by('display_order')

    # Get all files for display
    all_files = AptiboshipProgramStageFiles.objects.all().order_by('-created_at')

    editing_file = None

    if request.method == 'POST':
        try:
            # Get form data
            file_id = request.POST.get('file_id')
            program_stage_id = request.POST.get('program_stage')
            file_name = request.POST.get('file_name')
            file_description = request.POST.get('file_description')
            media_file = request.FILES.get('media_file')
            video_link = request.POST.get('video_link')
            document_link = request.POST.get('document_link')
            is_show_for_aptiboship_only = request.POST.get('is_show_for_aptiboship_only') == 'on'
            is_show_for_existing = request.POST.get('is_show_for_existing') == 'on'
            display_order = request.POST.get('display_order', 0)
            is_active = request.POST.get('is_active') == 'on'

            # Validate required fields
            if not program_stage_id or not file_name:
                messages.error(request, 'Program Stage and File Name are required.')
                return render(request, 'upload_aptiboship_files.html', {
                    'program_stages': program_stages,
                    'all_files': all_files,
                    'editing_file': editing_file
                })

            # Get program stage instance
            try:
                program_stage = AptiboshipProgramStage.objects.get(id=program_stage_id)
            except AptiboshipProgramStage.DoesNotExist:
                messages.error(request, 'Invalid program stage selected.')
                return render(request, 'upload_aptiboship_files.html', {
                    'program_stages': program_stages,
                    'all_files': all_files,
                    'editing_file': editing_file
                })

            # Determine file type
            file_type = None
            if media_file:
                # Simple file type detection based on extension
                file_extension = media_file.name.split('.')[-1].lower()
                if file_extension in ['mp4', 'avi', 'mov', 'wmv']:
                    file_type = 'video'
                elif file_extension in ['pdf', 'doc', 'docx', 'txt']:
                    file_type = 'document'
                elif file_extension in ['jpg', 'jpeg', 'png', 'gif']:
                    file_type = 'image'
                else:
                    file_type = 'file'
            elif video_link:
                file_type = 'video_link'
            elif document_link:
                file_type = 'document_link'

            if file_id:  # Editing existing file
                try:
                    stage_file = AptiboshipProgramStageFiles.objects.get(id=file_id)
                    stage_file.program_stage = program_stage
                    stage_file.file_name = file_name
                    stage_file.file_description = file_description
                    stage_file.video_link = video_link
                    stage_file.document_link = document_link
                    stage_file.is_show_for_aptiboship_only = is_show_for_aptiboship_only
                    stage_file.is_show_for_existing = is_show_for_existing
                    stage_file.file_type = file_type
                    stage_file.display_order = int(display_order)
                    stage_file.is_active = is_active

                    # Only update media_file if a new one was uploaded
                    if media_file:
                        stage_file.media_file = media_file

                    stage_file.save()
                    messages.success(request, f'File "{file_name}" has been updated successfully!')

                except AptiboshipProgramStageFiles.DoesNotExist:
                    messages.error(request, 'File not found.')
            else:  # Creating new file
                stage_file = AptiboshipProgramStageFiles(
                    program_stage=program_stage,
                    file_name=file_name,
                    file_description=file_description,
                    media_file=media_file,
                    video_link=video_link,
                    document_link=document_link,
                    is_show_for_aptiboship_only=is_show_for_aptiboship_only,
                    is_show_for_existing=is_show_for_existing,
                    file_type=file_type,
                    display_order=int(display_order),
                    is_active=is_active
                )

                stage_file.save()
                messages.success(request, f'File "{file_name}" has been uploaded successfully!')

            # Refresh files list
            all_files = AptiboshipProgramStageFiles.objects.all().order_by('-created_at')

        except Exception as e:
            messages.error(request, f'Error processing file: {str(e)}')

    context = {
        'program_stages': program_stages,
        'all_files': all_files,
        'editing_file': editing_file
    }

    return render(request, 'upload_aptiboship_files.html', context)


def create_missing_community_members():
    """
    Create missing AptiboBusinessCommunity records from all related tables
    """
    tables_to_check = {
        'aptibo_business': {
            'model': AptiboBusiness,
            'mobile_field': 'customer__phone1',
            'name_field': 'customer__name'
        },
        'aptibo_business_users': {
            'model': AptiboBusinessUser,
            'mobile_field': 'customer__phone1',
            'name_field': 'customer__name'
        },
        'messages': {
            'model': Message,
            'mobile_field': 'fromId',
            'name_field': 'customer__name'
        },
        'stage_communications': {
            'model': AptiboshipStageCommunication,
            'mobile_field': 'business_stage__aptibo_business__customer__phone1',
            'name_field': 'business_stage__aptibo_business__customer__name'
        },
        'challenge_data': {
            'model': aptibo_challange_data,
            'mobile_field': 'mobile_number',
            'name_field': 'name'
        },
        'contest_data': {
            'model': aptibo_contest_data,
            'mobile_field': 'mobile_number',
            'name_field': 'name'
        },
        'aptiboship_data': {
            'model': aptibo_aptiboship_data,
            'mobile_field': 'mobile_number',
            'name_field': 'name'
        },
        'visitor_prebooks': {
            'model': Visitor_Prebook,
            'mobile_field': 'mobile',
            'name_field': 'name'
        }
    }

    created_count = 0
    updated_count = 0

    for table_name, config in tables_to_check.items():
        try:
            # Get distinct mobile numbers from this table
            mobiles = config['model'].objects.filter(
                **{f"{config['mobile_field']}__isnull": False}
            ).values_list(config['mobile_field'], flat=True).distinct()

            for mobile in mobiles:
                if not mobile or mobile.strip() == '':
                    continue

                mobile = mobile.strip()

                # Get name if available
                name = "Unknown"
                try:
                    if 'name_field' in config:
                        name_obj = config['model'].objects.filter(
                            **{f"{config['mobile_field']}": mobile}
                        ).first()
                        if name_obj:
                            name = getattr(name_obj, config['name_field'].split('__')[0])
                            if hasattr(name, 'name'):  # For related fields
                                name = name.name
                except:
                    name = "Unknown"

                # Check if community member already exists
                community_member, created = AptiboBusinessCommunity.objects.get_or_create(
                    mobile=mobile,
                    defaults={
                        'name': name or "Unknown",
                        'source_id': f'auto_{table_name}',
                        'first_msg': f'Auto-created from {table_name}',
                        'source_key': 'system',
                        'program_code': table_name
                    }
                )

                if not created:
                    # Update existing record - add table to program_code if not already there
                    current_program_codes = community_member.program_code.split(
                        ',') if community_member.program_code else []
                    if table_name not in current_program_codes:
                        current_program_codes.append(table_name)
                        community_member.program_code = ','.join(current_program_codes)
                        community_member.save()
                        updated_count += 1
                else:
                    created_count += 1

        except Exception as e:
            print(f"Error processing {table_name}: {e}")
            continue

    return created_count, updated_count


def toggle_aptibot_permission(mobile, is_permitted, permission_comment, user):
    """
    Simple function to create or update AptibotPermitted entry
    """
    try:
        aptibot_entry, created = AptibotPermitted.objects.get_or_create(
            mobile_number=mobile,
            defaults={
                'is_permitted': is_permitted,
                'permission_comment': permission_comment,
                'permitted_dt': timezone.now().date() if is_permitted else None
            }
        )

        if not created:
            # Update existing entry
            aptibot_entry.is_permitted = is_permitted
            aptibot_entry.permission_comment = permission_comment
            aptibot_entry.permitted_dt = timezone.now().date() if is_permitted else None
            aptibot_entry.save()

        return True, aptibot_entry
    except Exception as e:
        return False, str(e)


@login_required
@user_passes_test(is_superuser)
def edit_aptiboship_file(request, file_id):
    try:
        editing_file = AptiboshipProgramStageFiles.objects.get(id=file_id)
        program_stages = AptiboshipProgramStage.objects.filter(is_active=True).order_by('display_order')
        all_files = AptiboshipProgramStageFiles.objects.all().order_by('-created_at')

        context = {
            'program_stages': program_stages,
            'all_files': all_files,
            'editing_file': editing_file
        }

        return render(request, 'upload_aptiboship_files.html', context)

    except AptiboshipProgramStageFiles.DoesNotExist:
        messages.error(request, 'File not found.')
        return redirect('upload_aptiboship_files')


@login_required
@user_passes_test(is_superuser)
def delete_aptiboship_file(request, file_id):
    try:
        stage_file = AptiboshipProgramStageFiles.objects.get(id=file_id)
        file_name = stage_file.file_name
        stage_file.delete()
        messages.success(request, f'File "{file_name}" has been deleted successfully!')
    except AptiboshipProgramStageFiles.DoesNotExist:
        messages.error(request, 'File not found.')

    return redirect('upload_aptiboship_files')




def search_mobile_number_across_tables(mobile_number):
    """
    Search for mobile number across all relevant tables
    """
    results = {
        'mobile_number': mobile_number,
        'found_records': False,
        'tables': {}
    }

    # Define search patterns for different field names
    mobile_fields = ['mobile', 'mobile_number', 'phone', 'phone1', 'phone2', 'phone3', 'whatsapp', 'fromId']

    # Search in each model


    # List of models to search (you can expand this list)
    models_to_search = [
        ('Customer', Customer, ['phone1', 'phone2', 'phone3']),
        ('Lead', Lead, ['mobile', 'whatsapp', 'lead_contact_mobile2']),
        ('AptiboBusinessCommunity', AptiboBusinessCommunity, ['mobile']),
        ('AptibotPermitted', AptibotPermitted, ['mobile_number']),
        ('Profile', Profile, ['phone']),
        ('Message', Message, ['fromId']),
        ('ReferralHeader', ReferralHeader, ['phone']),
        ('PageLead', PageLead, ['whatsapp_number']),
        ('Visitors', Visitors, ['mobile']),
        ('Visitor_Prebook', Visitor_Prebook, ['mobile']),
        ('aptibo_challange_data', aptibo_challange_data, ['mobile_number']),
        ('aptibo_contest_data', aptibo_contest_data, ['mobile_number']),
        ('aptibo_aptiboship_data', aptibo_aptiboship_data, ['mobile_number']),
        ('hook_data_log', hook_data_log, ['mobile_number']),
    ]

    for model_name, model, search_fields in models_to_search:
        try:
            # Build query for this model
            query = Q()
            for field in search_fields:
                if hasattr(model, field):
                    query |= Q(**{f'{field}__icontains': mobile_number})

            if query:
                records = model.objects.filter(query)
                if records.exists():
                    record_list = []
                    for record in records[:10]:  # Limit to 10 records
                        record_data = {'id': record.id}
                        for field in search_fields:
                            if hasattr(record, field):
                                value = getattr(record, field)
                                if value and mobile_number in str(value):
                                    record_data[field] = value
                        record_list.append(record_data)
                    results['tables'][model_name] = {
                        'count': records.count(),
                        'fields': search_fields,
                        'records': record_list
                        # Limit to 10 records
                    }
                    results['found_records'] = True

        except Exception as e:
            print(f"Error searching {model_name}: {str(e)}")
            continue

    return results


def delete_mobile_number_records(mobile_number):
    """
    Delete all records related to a mobile number with proper relationship handling
    """
    results = {
        'success': False,
        'deleted_count': 0,
        'errors': [],
        'deleted_tables': {}
    }

    try:
        with transaction.atomic():
            # Define deletion order to handle dependencies
            deletion_order = [
                # Start with dependent tables
                ('Message', Message, ['fromId']),
                ('LeadCosting', LeadCosting, []),  # Will be handled via Lead
                ('Lead_Invoice_Header', Lead_Invoice_Header, []),  # Will be handled via Lead
                ('Lead', Lead, ['mobile', 'whatsapp', 'lead_contact_mobile2']),
                ('AptiboBusinessCommunity', AptiboBusinessCommunity, ['mobile']),
                ('AptibotPermitted', AptibotPermitted, ['mobile_number']),
                ('PageLead', PageLead, ['whatsapp_number']),
                ('ReferralHeader', ReferralHeader, ['phone']),
                ('Visitors', Visitors, ['mobile']),
                ('Visitor_Prebook', Visitor_Prebook, ['mobile']),
                ('aptibo_challange_data', aptibo_challange_data, ['mobile_number']),
                ('aptibo_contest_data', aptibo_contest_data, ['mobile_number']),
                ('aptibo_aptiboship_data', aptibo_aptiboship_data, ['mobile_number']),
                ('hook_data_log', hook_data_log, ['mobile_number']),
                # Customer should be last as it might be referenced by other tables
                ('Customer', Customer, ['phone1', 'phone2', 'phone3']),
            ]

            for model_name, model, search_fields in deletion_order:
                try:
                    # Build query for this model
                    query = Q()
                    for field in search_fields:
                        if hasattr(model, field):
                            query |= Q(**{f'{field}__icontains': mobile_number})

                    if query:
                        records = model.objects.filter(query)
                        count = records.count()

                        if count > 0:
                            # Delete records
                            deleted_count, _ = records.delete()
                            results['deleted_tables'][model_name] = deleted_count
                            results['deleted_count'] += deleted_count

                except Exception as e:
                    results['errors'].append(f"Error deleting from {model_name}: {str(e)}")
                    continue

            results['success'] = True

    except Exception as e:
        results['errors'].append(f"Transaction error: {str(e)}")
        results['success'] = False

    return results

def superuser_password_reset_aptibo(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')

            # Find the user by username
            try:
                user = User.objects.get(username=username)

                # Check if user is a superuser
                if not user.is_superuser:
                    return JsonResponse({
                        'success': False,
                        'message': 'This user is not a superuser'
                    })

                # Generate a new random password
                new_password = get_random_string(10)

                # Update the user's password
                user.set_password(new_password)
                user.save()
                print('pass',new_password)
                # Send password via WhatsApp
                # You need to have the user's phone number stored somewhere
                # For this example, I'm assuming it's in the profile
                try:
                    profile = Profile.objects.get(user=user)
                    if profile.phone:
                        sendWhatsAppMessage(profile.phone, '', str(new_password))
                    else:
                        # If no phone in profile, try to get from username if it's a phone number
                        if username.isdigit() and len(username) >= 10:

                            sendWhatsAppMessage(username, '', str(new_password))
                        else:
                            return JsonResponse({
                                'success': False,
                                'message': 'No phone number associated with this user'
                            })
                except Profile.DoesNotExist:
                    # If no profile, try to get from username if it's a phone number
                    if username.isdigit() and len(username) >= 10:
                        sendWhatsAppMessage(username, '', str(new_password))
                        sendWhatsAppMessage('917012644461', '', str(new_password))
                    else:
                        return JsonResponse({
                            'success': False,
                            'message': 'No phone number associated with this user'
                        })

                return JsonResponse({
                    'success': True,
                    'message': 'Password reset successful'
                })

            except User.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'message': 'No user found with this username'
                })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Error resetting password: {str(e)}'
            })

    return JsonResponse({
        'success': False,
        'message': 'Invalid request method'
    })


@login_required
@user_passes_test(is_superuser)
def superuser_logout_aptibo(request):
    if request.method == 'POST':
        logout(request)
        return redirect('superuser_login_aptibo')
    return redirect('superuser_dashboard_aptibo')

def sendWhatsAppMessage(phoneNumber, nm, msg):
    # msg=re.sub(r"[\n\t]*", "", str(msg))

    # WABA_API_KEY = ''
    # WABA_PHN_ID = ''
    token = 'Bearer ' + WABA_API_KEY
    url = 'https://graph.facebook.com/v15.0/' + WABA_PHN_ID + '/messages'
    message = 'Hello there, this was sent from Django'
    headers = {"Authorization": token}
    payload = {"messaging_product": "whatsapp",
               "recipient_type": "individual",
               "to": phoneNumber,
               "type": "text",
               "text": {"body": msg}
               }

    response = requests.post(url, headers=headers, json=payload)
    print(response.json())

    msgst = None
    msgid = None
    try:
        s = str(response.json()).replace("\'", "\"")
        data = json.loads(s)
        if data['messaging_product'] == 'whatsapp':
            for entry in data['messages']:
                msgid = entry['id']
                try:
                    msgst = entry['message_status']
                except Exception as stError:
                    msgst = 'No Status response'
    except Exception as error:
        msgst = "Error Response"
        print(response.json())



    return response.json()


# Add to views.py

@login_required
@user_passes_test(is_superuser)
def superuser_business_detail_aptibo(request, business_id):
    """View to get detailed information about a specific AptiboBusiness"""
    business = get_object_or_404(AptiboBusiness, pk=business_id)

    # Serialize the business data
    business_data = {
        'id': business.id,
        'business_name': business.business_name,
        'customer_name': business.customer.name,
        'customer_phone': business.customer.phone1,
        'location': business.location,
        'address': business.address,
        'business_operation_areas': business.business_operation_areas,
        'vision': business.vision,
        'problems_facing': business.problems_facing,
        'other_locations': business.other_locations,
        'main_products_service': business.main_products_service,
        'sub_products_service': business.sub_products_service,
        'total_staff': business.total_staff,
        'ai_lang': business.ai_lang,
        'annual_turnover': str(business.annual_turnover) if business.annual_turnover else '',
        'aptibo_stage': business.aptibo_stage,
        'notes': business.notes,
        'web_ai_configured': business.web_ai_configured,
        'aptibo_ai_configured': business.aptibo_ai_configured,
        'need_payment': business.need_payment,
        'showplans': business.showplans,
        'created_at': business.created_at.strftime('%Y-%m-%d %H:%M:%S'),
        'updated_at': business.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
    }

    return JsonResponse({'business': business_data})


@login_required
@user_passes_test(is_superuser)
def superuser_update_business_aptibo(request, business_id):
    """View to update an AptiboBusiness"""
    if request.method == 'POST':
        business = get_object_or_404(AptiboBusiness, pk=business_id)

        try:
            # Update all fields from the form
            business.business_name = request.POST.get('business_name', business.business_name)
            business.location = request.POST.get('location', business.location)
            business.address = request.POST.get('address', business.address)
            business.business_operation_areas = request.POST.get('business_operation_areas',
                                                                 business.business_operation_areas)
            business.vision = request.POST.get('vision', business.vision)
            business.problems_facing = request.POST.get('problems_facing', business.problems_facing)
            business.other_locations = request.POST.get('other_locations', business.other_locations)
            business.main_products_service = request.POST.get('main_products_service', business.main_products_service)
            business.sub_products_service = request.POST.get('sub_products_service', business.sub_products_service)
            business.ai_lang = request.POST.get('ai_lang', business.ai_lang)
            business.notes = request.POST.get('notes', business.notes)
            # business.aptibo_stage = request.POST.get('aptibo_stage', business.aptibo_stage)

            # Handle numeric fields
            total_staff = request.POST.get('total_staff')
            if total_staff:
                business.total_staff = int(total_staff)

            annual_turnover = request.POST.get('annual_turnover')
            if annual_turnover:
                business.annual_turnover = Decimal(annual_turnover)

            # Handle boolean fields
            business.web_ai_configured = 'web_ai_configured' in request.POST
            business.aptibo_ai_configured = 'aptibo_ai_configured' in request.POST
            business.need_payment = 'need_payment' in request.POST
            business.showplans = 'showplans' in request.POST

            business.save()

            return JsonResponse({'success': True, 'message': 'Business updated successfully'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error updating business: {str(e)}'})

    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@login_required
@user_passes_test(is_superuser)
def superuser_delete_business_aptibo(request, business_id):
    """View to delete an AptiboBusiness and all related data"""
    if request.method == 'POST':
        business = get_object_or_404(AptiboBusiness, pk=business_id)

        try:
            # Store customer phone for later use
            customer_phone = business.customer.phone1
            customer = business.customer

            # 1. Delete all AptiboBusinessUser records and related data
            business_users = AptiboBusinessUser.objects.filter(business=business)
            user_ids_to_delete = []

            for business_user in business_users:
                # Delete stage info and logs
                AptiboBusinessUser_Stage.objects.filter(business_user=business_user).delete()
                AptiboBusinessUser_StageLog.objects.filter(user_stage__business_user=business_user).delete()

                # Collect user IDs for potential deletion
                if business_user.customer and business_user.customer.phone1:
                    try:
                        profile = Profile.objects.get(phone=business_user.customer.phone1)
                        user_ids_to_delete.append(profile.user_id)
                    except Profile.DoesNotExist:
                        pass

            # Delete business users
            business_users.delete()

            # 2. Delete leads associated with this business and their related data
            leads = Lead.objects.filter(aptibo_business=business)
            for lead in leads:
                # Delete related objects for each lead
                Lead_Invoice_Header.objects.filter(lead=lead).delete()
                LeadCosting.objects.filter(lead=lead).delete()
                Assessment_Answer.objects.filter(lead=lead).delete()
                OperationHead.objects.filter(lead=lead).delete()
                CustomerSupportHead.objects.filter(lead=lead).delete()
                LeadCallLog.objects.filter(lds=lead).delete()
                Lead_GptHistory.objects.filter(lds=lead).delete()
                LeadFeedback.objects.filter(lead=lead).delete()
                Payment.objects.filter(lead=lead).delete()
            leads.delete()

            # 3. Delete operational areas and related works
            operational_areas = Business_Operational_Areas.objects.filter(aptibo_business=business)
            for area in operational_areas:
                # FIRST: Find all service work sequences linked to this operational area
                service_sequences = ServiceWorkSequence.objects.filter(service=area)

                # SECOND: Get all works referenced in these sequences
                works_to_delete = Business_Works_Operation_Master.objects.filter(
                    id__in=service_sequences.values('work_id')
                )

                # THIRD: Delete the works referenced in service sequences
                works_to_delete.delete()

                # FOURTH: Delete the service work sequences
                service_sequences.delete()

                # FIFTH: Delete any remaining works directly linked to the operational area
                Business_Works_Operation_Master.objects.filter(operational_area=area).delete()

                # SIXTH: Delete service cost breakdowns
                ServiceCostBreakdown.objects.filter(service=area).delete()
            operational_areas.delete()

            # 4. Delete cash bank transactions and related details
            cashbank_headers = CashBankTransHeader.objects.filter(aptibo_business=business)
            for header in cashbank_headers:
                CashBankTransDetail.objects.filter(header=header).delete()
                CreditDebitNote.objects.filter(transaction=header).delete()
                CreditDebitAdjustHistory.objects.filter(
                    models.Q(credit_debit_note__transaction=header) |
                    models.Q(adjustment_transaction=header)
                ).delete()
            cashbank_headers.delete()

            # 5. Delete business wheel components and related data
            BusinessWheelHead.objects.filter(business=business).delete()
            WheelComponents.objects.filter(aptibo_business=business).delete()
            AptiboBusinessAreaReqByOwner.objects.filter(business=business).delete()

            # 6. Delete business work heads
            BusinessWorkHead.objects.filter(aptibo_business=business).delete()

            # 7. Delete team operations
            AptiboTeamOperations.objects.filter(aptibo_business=business).delete()

            # 8. Delete business stage info
            AptiboBusiness_Stage.objects.filter(business=business).delete()
            AptiboBusiness_StageLog.objects.filter(business_stage__business=business).delete()

            # 9. Delete payment gateway transactions
            try:
                pg =PaymentGatewayTransaction.objects.get(aptibo_business=business)
                if pg:
                    pg.aptibo_business = None
                    pg.save()
            except Exception as e:
                n=''

            # 10. Delete pricing page logs
            PricingPageLog.objects.filter(aptibo_business=business).delete()

            # 11. Delete the business itself
            business.delete()

            # 12. Delete customer and related profiles/users if no other relationships exist
            if not AptiboBusiness.objects.filter(customer=customer).exists():
                # Check if customer has other relationships
                has_other_relationships = (
                        Lead.objects.filter(customer=customer).exists() or
                        Business_Transaction.objects.filter(
                            models.Q(from_account_customer=customer) |
                            models.Q(to_account_customer=customer)
                        ).exists() or
                        CashBankTransHeader.objects.filter(customer=customer).exists()
                        # or PaymentGatewayTransaction.objects.filter(customer=customer).exists()
                )

                if not has_other_relationships:
                    # Delete customer
                    customer.delete()

                    # Delete associated user and profile if exists
                    try:
                        profile = Profile.objects.get(user__username=customer_phone)
                        user = profile.user
                        profile.delete()
                        user.delete()
                    except (Profile.DoesNotExist, User.DoesNotExist):
                        pass

            # 13. Delete any orphaned users/profiles collected earlier
            for user_id in user_ids_to_delete:
                try:
                    user = User.objects.get(id=user_id)

                    # Check if user has other relationships
                    has_other_relationships = (
                            Profile.objects.filter(user=user).exclude(roles__name='superadmin').exists() or
                            Lead.objects.filter(created_by=user).exists() or
                            Lead.objects.filter(assigned_to=user).exists() or
                            Lead.objects.filter(updated_by=user).exists() or
                            Business_Transaction.objects.filter(created_by=user).exists() or
                            CashBankTransHeader.objects.filter(created_by=user).exists()
                    )

                    if not has_other_relationships:
                        Profile.objects.filter(user=user).delete()
                        user.delete()
                except User.DoesNotExist:
                    pass

            return JsonResponse({'success': True, 'message': 'Business and all related data deleted successfully'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error deleting business: {str(e)}'})

    return JsonResponse({'success': False, 'message': 'Invalid request method'})


def visitor_analysis(request):
    # Get search filter from request
    search_term = request.GET.get('search', '').strip()
    data_type = request.GET.get('data_type', 'all')

    # Base query for visitors with messages
    visitors_query = Visitors.objects.all()

    # Apply search filter if provided
    if search_term:
        visitors_query = visitors_query.filter(
            messages__message_str__icontains=search_term
        ).distinct()

    visitor_data = []
    total_count = visitors_query.count()

    for visitor in visitors_query:
        # Initialize data objects
        aptiboship = None
        contest = None
        prebook = None
        challenge = None

        # Only fetch data if specific data type is selected or 'all'
        if data_type in ['all', 'aptiboship']:
            aptiboship = aptibo_aptiboship_data.objects.filter(
                mobile_number=visitor.mobile
            ).first()

        if data_type in ['all', 'contest']:
            contest = aptibo_contest_data.objects.filter(
                mobile_number=visitor.mobile
            ).first()

        if data_type in ['all', 'prebook']:
            prebook = Visitor_Prebook.objects.filter(
                mobile=visitor.mobile
            ).first()

        if data_type in ['all', 'challenge']:
            challenge = aptibo_challange_data.objects.filter(
                mobile_number=visitor.mobile
            ).first()

        visitor_data.append({
            'visitor_id': visitor.id,
            'visitor_name': visitor.name or 'Anonymous',
            'visitor_mobile': visitor.mobile,
            'aptiboship_name': aptiboship.name if aptiboship else '',
            'aptiboship_data_msg': aptiboship.data_msg if aptiboship else '',
            'contest_name': contest.name if contest else '',
            'contest_data_msg': contest.data_msg if contest else '',
            'prebook_desc': prebook.desc if prebook else '',
            'challenge_name': challenge.name if challenge else '',
            'challenge_data_msg': challenge.data_msg if challenge else '',
        })

    # Excel download functionality
    if request.GET.get('export') == 'excel':
        import csv
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="visitor_analysis_{search_term or "all"}.csv"'

        writer = csv.writer(response)
        # Write headers
        writer.writerow([
            'Visitor ID', 'Visitor Name', 'Mobile Number',
            'Aptiboship Name', 'Aptiboship Data Msg',
            'Contest Name', 'Contest Data Msg',
            'Prebook Desc',
            'Challenge Name', 'Challenge Data Msg',
            'Search Term', 'Data Type Filter'
        ])

        # Write data
        for data in visitor_data:
            writer.writerow([
                data['visitor_id'],
                data['visitor_name'],
                data['visitor_mobile'],
                data['aptiboship_name'],
                data['aptiboship_data_msg'],
                data['contest_name'],
                data['contest_data_msg'],
                data['prebook_desc'],
                data['challenge_name'],
                data['challenge_data_msg'],
                search_term,
                data_type
            ])

        return response

    context = {
        'visitor_data': visitor_data,
        'total_count': total_count,
        'search_term': search_term,
        'data_type': data_type,
        'data_types': [
            ('all', 'All Data'),
            ('aptiboship', 'Aptiboship Only'),
            ('contest', 'Contest Only'),
            ('prebook', 'Prebook Only'),
            ('challenge', 'Challenge Only'),
        ]
    }
    return render(request, 'visitor_analysis.html', context)

def get_business_details_by_mobile(mobile_number):
    """
    Get AptiboBusiness details and current plan for a mobile number
    Returns: dict with actual Django objects for business, user, and current plan
    """
    # Normalize mobile number (remove spaces, keep last 10 digits)
    clean_mobile = ''.join(filter(str.isdigit, mobile_number))

    result = {
        'success': False,
        'is_valid_business': False,  # Single boolean flag
        'summary_msg': '',           # Summary message
        'mobile_number': mobile_number,
        'clean_mobile': clean_mobile,
        'customer': None,           # Actual Customer object
        'profile': None,            # Actual Profile object
        'user': None,               # Actual User object
        'aptibo_business': None,    # Actual AptiboBusiness object
        'aptibo_business_user': None, # Actual AptiboBusinessUser object
        'current_plan': None,       # Actual AptiboBusinessCurrentPlan object
        'errors': [],
        'warnings': []
    }

    try:
        with transaction.atomic():
            # Step 1: Find customers with matching phone (last 10 digits)
            customers = Customer.objects.filter(
                Q(phone1__endswith=clean_mobile)
            ).distinct()

            if not customers.exists():
                result['errors'].append("No customer found with this mobile number")
                result['summary_msg'] = "Invalid: No customer found"
                return result

            if customers.count() > 1:
                MultipleRecordsLog.objects.get_or_create(
                    mobile_number=mobile_number,
                    issue_type="Multiple customers found",
                    defaults={
                        'record_count': customers.count(),
                        'checked_tables': "Customer"
                    }
                )
                result['warnings'].append(f"Found {customers.count()} customers, using first match")

            result['customer'] = customers.first()

            # Step 2: Find profile with matching phone
            profiles = Profile.objects.filter(phone__endswith=clean_mobile)

            if not profiles.exists():
                result['errors'].append("No profile found with this mobile number")
                result['summary_msg'] = "Invalid: No profile found"
                return result

            if profiles.count() > 1:
                MultipleRecordsLog.objects.get_or_create(
                    mobile_number=mobile_number,
                    issue_type="Multiple profiles found",
                    defaults={
                        'record_count': profiles.count(),
                        'checked_tables': "Profile"
                    }
                )
                result['warnings'].append(f"Found {profiles.count()} profiles, using first match")

            result['profile'] = profiles.first()

            # Step 3: Verify user is linked to profile
            if not result['profile'].user:
                result['errors'].append("Profile has no linked user")
                result['summary_msg'] = "Invalid: Profile has no linked user"
                return result

            result['user'] = result['profile'].user

            # Step 4: Find AptiboBusiness for the customer
            aptibo_businesses = AptiboBusiness.objects.filter(customer=result['customer'])

            if not aptibo_businesses.exists():
                result['errors'].append("No AptiboBusiness found for this customer")
                result['summary_msg'] = "Invalid: No business found for customer"
                return result

            if aptibo_businesses.count() > 1:
                MultipleRecordsLog.objects.get_or_create(
                    mobile_number=mobile_number,
                    issue_type="Multiple AptiboBusiness found",
                    defaults={
                        'record_count': aptibo_businesses.count(),
                        'checked_tables': "AptiboBusiness"
                    }
                )
                result['warnings'].append(f"Found {aptibo_businesses.count()} businesses, using first match")

            result['aptibo_business'] = aptibo_businesses.first()

            # Step 5: Find AptiboBusinessUser for same business
            business_users = AptiboBusinessUser.objects.filter(
                customer=result['customer'],
                business=result['aptibo_business']
            )

            if not business_users.exists():
                result['errors'].append("No AptiboBusinessUser found for this business")
                result['summary_msg'] = "Invalid: No business user found"
                return result

            if business_users.count() > 1:
                MultipleRecordsLog.objects.get_or_create(
                    mobile_number=mobile_number,
                    issue_type="Multiple AptiboBusinessUser found",
                    defaults={
                        'record_count': business_users.count(),
                        'checked_tables': "AptiboBusinessUser"
                    }
                )
                result['warnings'].append(f"Found {business_users.count()} business users, using first match")

            result['aptibo_business_user'] = business_users.first()

            # Step 6: Get current plan
            current_plans = AptiboBusinessCurrentPlan.objects.filter(
                aptibo_business=result['aptibo_business']
            )

            if not current_plans.exists():
                result['warnings'].append("No current plan found for this business")
                result['summary_msg'] = "Valid business but no current plan"
            else:
                if current_plans.count() > 1:
                    MultipleRecordsLog.objects.get_or_create(
                        mobile_number=mobile_number,
                        issue_type="Multiple current plans found",
                        defaults={
                            'record_count': current_plans.count(),
                            'checked_tables': "AptiboBusinessCurrentPlan"
                        }
                    )
                    result['warnings'].append(f"Found {current_plans.count()} current plans, using first match")

                result['current_plan'] = current_plans.first()
                result['summary_msg'] = "Valid business with current plan"

            # Mark as successful and valid
            result['success'] = True
            result['is_valid_business'] = True

    except Exception as e:
        result['errors'].append(f"System error: {str(e)}")
        result['summary_msg'] = f"System error: {str(e)}"

    return result


def check_business_payment_status(aptibo_business):
    """
    Enhanced payment status check for AptiboBusiness with additional validation rules
    """
    debug_lines = []

    def add_debug(msg):
        debug_lines.append(msg)
        print(msg)

    result = {
        'business_name': aptibo_business.business_name,
        'is_usage_allowed': False,
        'reason': '',
        'counts': {},
        'has_valid_payment': False,
        'individual_limits_exceeded': False,
        'due_payment_exists': False
    }

    try:
        add_debug(f"=== Payment Status for {aptibo_business.business_name} ===")

        # 1. Count usage records
        add_debug("📊 USAGE COUNT:")
        lead_count = aptibo_business.leads.count()
        transaction_count = aptibo_business.cashbankhead_aptibo.count()
        work_count = aptibo_business.work_heads.count()

        message_count = 0
        if aptibo_business.customer:
            message_count = Message.objects.filter(customer=aptibo_business.customer).count()

        result['counts'] = {
            'leads': lead_count,
            'transactions': transaction_count,
            'work_heads': work_count,
            'messages': message_count
        }

        # ENHANCEMENT 3: Check individual usage limits instead of total
        add_debug("🔍 INDIVIDUAL USAGE LIMITS CHECK:")
        lead_limit_exceeded = lead_count > 3
        transaction_limit_exceeded = transaction_count > 3
        work_limit_exceeded = work_count > 3
        message_limit_exceeded = message_count > 20

        # Track if any individual limit is exceeded
        individual_limits_exceeded = any([
            lead_limit_exceeded,
            transaction_limit_exceeded,
            work_limit_exceeded,
            message_limit_exceeded
        ])

        result['individual_limits_exceeded'] = individual_limits_exceeded
        result['limit_details'] = {
            'lead_limit_exceeded': lead_limit_exceeded,
            'transaction_limit_exceeded': transaction_limit_exceeded,
            'work_limit_exceeded': work_limit_exceeded,
            'message_limit_exceeded': message_limit_exceeded
        }

        add_debug(f"   • Leads: {lead_count}/3 {'❌ EXCEEDED' if lead_limit_exceeded else '✅ OK'}")
        add_debug(f"   • Transactions: {transaction_count}/3 {'❌ EXCEEDED' if transaction_limit_exceeded else '✅ OK'}")
        add_debug(f"   • Work Heads: {work_count}/3 {'❌ EXCEEDED' if work_limit_exceeded else '✅ OK'}")
        add_debug(f"   • Messages: {message_count}/20 {'❌ EXCEEDED' if message_limit_exceeded else '✅ OK'}")

        # If no individual limits are exceeded, allow usage immediately
        if not individual_limits_exceeded:
            result['is_usage_allowed'] = True
            result['reason'] = 'Allowed: Within all individual usage limits'
            add_debug("✅ USAGE ALLOWED: Within all individual usage limits")
        else:
            add_debug("⚠️  One or more individual usage limits exceeded")

            # ENHANCEMENT 1 & 2: Check for valid payments with multiple conditions
            one_year_ago = timezone.now() - timedelta(days=370)
            valid_payment_found = False
            payment_source = ""

            # Check 1: Direct payment for this business
            direct_payments = PaymentGatewayTransaction.objects.filter(
                aptibo_business=aptibo_business,
                status='CHARGED',
                created_at__gte=one_year_ago
            ).order_by('-created_at')

            if direct_payments.exists():
                latest_payment = direct_payments.first()
                valid_payment_found = True
                payment_source = "current_business"
                add_debug(f"✅ VALID PAYMENT: Direct payment for this business")
                add_debug(f"   • Payment Date: {latest_payment.created_at.strftime('%Y-%m-%d')}")
                add_debug(f"   • Amount: ₹{latest_payment.amount}")
                if latest_payment.payment_plan:
                    add_debug(f"   • Plan: {latest_payment.payment_plan.name}")

            # ENHANCEMENT 1: Check 2: Payment for same customer but different business
            if not valid_payment_found and aptibo_business.customer:
                customer_payments = PaymentGatewayTransaction.objects.filter(
                    customer=aptibo_business.customer,
                    status='CHARGED',
                    created_at__gte=one_year_ago
                ).exclude(aptibo_business=aptibo_business).order_by('-created_at')

                if customer_payments.exists():
                    latest_payment = customer_payments.first()
                    valid_payment_found = True
                    payment_source = "different_business"
                    add_debug(f"✅ VALID PAYMENT: Payment found for same customer but different business")
                    add_debug(f"   • Payment Date: {latest_payment.created_at.strftime('%Y-%m-%d')}")
                    add_debug(f"   • Amount: ₹{latest_payment.amount}")
                    if latest_payment.payment_plan:
                        add_debug(f"   • Plan: {latest_payment.payment_plan.name}")
                    if latest_payment.aptibo_business:
                        add_debug(f"   • Business: {latest_payment.aptibo_business.business_name}")

            # ENHANCEMENT 2: Check for due payments in current plans
            due_payment_exists = False
            current_plans = AptiboBusinessCurrentPlan.objects.filter(
                aptibo_business=aptibo_business
            )

            if current_plans.exists():
                for current_plan in current_plans:
                    # Check if there's no payment gateway transaction linked to this current plan
                    if not current_plan.payment_gateway_transaction:
                        due_payment_exists = True
                        add_debug(
                            f"⚠️  DUE PAYMENT: Current plan '{current_plan.selected_payment_plan.name}' has no linked payment")
                        break

            result['due_payment_exists'] = due_payment_exists

            # Final decision logic
            if valid_payment_found and not due_payment_exists:
                result['has_valid_payment'] = True
                result['is_usage_allowed'] = True

                if payment_source == "current_business":
                    result['reason'] = 'Allowed: Valid payment for this business'
                else:
                    result['reason'] = 'Allowed: Valid payment for same customer (different business)'

                add_debug("✅ USAGE ALLOWED: Valid payment found and no due payments")

            elif valid_payment_found and due_payment_exists:
                result['has_valid_payment'] = True
                result['is_usage_allowed'] = False
                result['reason'] = 'Blocked: Valid payment exists but new plan has due payment'
                add_debug("🚫 USAGE BLOCKED: Valid payment exists but new plan has due payment")

            else:
                result['is_usage_allowed'] = False
                result['reason'] = 'Blocked: Usage exceeds limits and no valid payment'
                add_debug("🚫 USAGE BLOCKED: Exceeds limits & no valid payment in last 12 months")
                add_debug("💡 Action: Make a payment to continue using services")



        # Update business record
        # ENHANCEMENT: Check for payment exemption before setting need_payment
        def is_exempt_from_payment(aptibo_business):
            """
            Check if business is exempt from payment based on exempt_payment_code
            """
            if not aptibo_business.exempt_payment_code:
                return False

            # Hardcoded list of exemption codes
            EXEMPTION_CODES = [
                'LAUNCH_WEEK'
                'INTERNAL_DEV',
                'TEST_ACCOUNT',
                'PARTNER_BUSINESS',
                'SPECIAL_OFFER_2024',
                'SUPERADMIN_EXEMPT'
            ]

            exempt_codes = [code.strip().upper() for code in aptibo_business.exempt_payment_code.split(',')]

            for code in exempt_codes:
                if code in EXEMPTION_CODES:
                    add_debug(f"🛡️  PAYMENT EXEMPTION: Code '{code}' found - business exempt from payment requirements")
                    return True

            return False

        # Check for exemption before setting need_payment
        is_exempt = is_exempt_from_payment(aptibo_business)

        if is_exempt:
            aptibo_business.need_payment = False
            aptibo_business.need_payment_reason = f"Exempt: {aptibo_business.exempt_payment_code}"
            result['is_usage_allowed'] = True  # Override to allow usage for exempt businesses
            result['reason'] = f"Allowed: Payment exempt ({aptibo_business.exempt_payment_code})"
            add_debug("✅ USAGE ALLOWED: Business is exempt from payment requirements")
        else:
            aptibo_business.need_payment = not result['is_usage_allowed']
            aptibo_business.need_payment_reason = result['reason']

        aptibo_business.payment_status_debug = "\n".join(debug_lines)
        aptibo_business.save()

        add_debug(f"=== Analysis completed ===")


        # add_debug(f"=== Analysis completed ===")
        result['debug_info'] = "\n".join(debug_lines)

        return result

    except Exception as e:
        error_msg = f"❌ ERROR: {str(e)}"
        debug_lines.append(error_msg)

        result['error'] = str(e)
        result['is_usage_allowed'] = False
        result['reason'] = f'System error: {str(e)}'

        aptibo_business.need_payment = True
        aptibo_business.need_payment_reason = result['reason']
        aptibo_business.payment_status_debug = "\n".join(debug_lines)
        aptibo_business.save()

        return result


# def check_business_payment_status(aptibo_business):
#     """
#     Simplified payment status check for AptiboBusiness
#     """
#     debug_lines = []
#
#     def add_debug(msg):
#         debug_lines.append(msg)
#         print(msg)
#
#     result = {
#         'business_name': aptibo_business.business_name,
#         'is_usage_allowed': False,
#         'reason': '',
#         'counts': {},
#         'has_valid_payment': False
#     }
#
#     try:
#         add_debug(f"=== Payment Status for {aptibo_business.business_name} ===")
#
#         # 1. Count usage records
#         add_debug("📊 USAGE COUNT:")
#         lead_count = aptibo_business.leads.count()
#         transaction_count = aptibo_business.cashbankhead_aptibo.count()
#         work_count = aptibo_business.work_heads.count()
#
#         message_count = 0
#         if aptibo_business.customer:
#             message_count = Message.objects.filter(customer=aptibo_business.customer).count()
#
#         result['counts'] = {
#             'leads': lead_count,
#             'transactions': transaction_count,
#             'work_heads': work_count,
#             'messages': message_count
#         }
#
#         total_usage = lead_count + transaction_count + work_count + message_count
#         add_debug(f"   • Total Usage: {total_usage} records")
#         add_debug(
#             f"   • Breakdown - Leads: {lead_count}, Transactions: {transaction_count}, Work: {work_count}, Messages: {message_count}")
#
#         # 2. Check if usage exceeds limits
#         usage_exceeds_limit = total_usage > 1
#
#         if not usage_exceeds_limit:
#             result['is_usage_allowed'] = True
#             result['reason'] = 'Allowed: Within free usage limits'
#             add_debug("✅ USAGE ALLOWED: Within free limits (≤10 records)")
#         else:
#             add_debug(f"⚠️  Usage exceeds free limits: {total_usage} > 10")
#
#             # 3. Check for valid payment in last 12 months
#             one_year_ago = timezone.now() - timedelta(days=370)
#
#             valid_payments = PaymentGatewayTransaction.objects.filter(
#                 Q(aptibo_business=aptibo_business) | Q(aptibo_business_user__business=aptibo_business),
#                 status='CHARGED',
#                 created_at__gte=one_year_ago
#             ).order_by('-created_at')
#
#             if valid_payments.exists():
#                 latest_payment = valid_payments.first()
#                 result['has_valid_payment'] = True
#                 result['is_usage_allowed'] = True
#                 result['reason'] = f'Allowed: Valid payment on {latest_payment.created_at.strftime("%Y-%m-%d")}'
#                 add_debug(f"✅ USAGE ALLOWED: Valid payment found within last 12 months")
#                 add_debug(f"   • Payment Date: {latest_payment.created_at.strftime('%Y-%m-%d')}")
#                 add_debug(f"   • Amount: ₹{latest_payment.amount}")
#                 if latest_payment.payment_plan:
#                     add_debug(f"   • Plan: {latest_payment.payment_plan.name}")
#             else:
#                 result['is_usage_allowed'] = False
#                 result['reason'] = 'Blocked: Usage exceeds limits and no valid payment'
#                 add_debug("🚫 USAGE BLOCKED: Exceeds limits & no valid payment in last 12 months")
#                 add_debug("💡 Action: Make a payment to continue using services")
#
#         # Update business record
#         aptibo_business.need_payment = not result['is_usage_allowed']
#         aptibo_business.need_payment_reason = result['reason']
#         aptibo_business.payment_status_debug = "\n".join(debug_lines)
#         aptibo_business.save()
#
#         add_debug(f"=== Analysis completed ===")
#         result['debug_info'] = "\n".join(debug_lines)
#
#         return result
#
#     except Exception as e:
#         error_msg = f"❌ ERROR: {str(e)}"
#         debug_lines.append(error_msg)
#
#         result['error'] = str(e)
#         result['is_usage_allowed'] = False
#         result['reason'] = f'System error: {str(e)}'
#
#         aptibo_business.need_payment = True
#         aptibo_business.need_payment_reason = result['reason']
#         aptibo_business.payment_status_debug = "\n".join(debug_lines)
#         aptibo_business.save()
#
#         return result


def sendWhatsAppTempMessage_Poke_Url_one_parameter(phoneNumber,url_str,temp_nm,p1):
    dynamic_url = url_str

    token = 'Bearer ' + WABA_API_KEY
    url = 'https://graph.facebook.com/v15.0/' + WABA_PHN_ID + '/messages'
    message = 'Hello there, this was sent from Django'
    headers = {"Authorization": token}
    payload = {"messaging_product": "whatsapp",
               "recipient_type": "individual",
               "to": phoneNumber,
               "type": "template",
               "template": {
                   "name": temp_nm,
                   "language": {
                       # "code": "en_GB",
                       "code": "en_US",
                   },
                   "components": [
                       {
                           "type": "body",
                           "parameters": [
                               {
                                   "type": "text",
                                   "text": str(p1)
                               }


                           ]},

                       {
                           "type": "button",
                           "sub_type": "url",
                           "index": "0",
                           "parameters": [
                               {
                                   "type": "text",
                                   "text": dynamic_url
                               }
                           ]
                       }

                   ]
               }
               }

    response = requests.post(url, headers=headers, json=payload)
    print(response.json())

    msgst = None
    msgid = None
    accepted= False
    try:
        s = str(response.json()).replace("\'", "\"")
        data = json.loads(s)
        if data['messaging_product'] == 'whatsapp':
            for entry in data['messages']:
                msgid = entry['id']
                try:
                    msgst = entry['message_status']
                except Exception as stError:
                    msgst = 'No Status response'

                if msgst == 'accepted':
                    accepted= True
                    print('vb', 'working')

    except Exception as error:
        msgst = "Error Response"
        print(response.json())

        # Save the outbound message
    saved_message = save_outbound_message(
        phoneNumber=phoneNumber,
        message_content=temp_nm,
        msgid=msgid,
        status=msgst,
        message_type='template'
        # user=user
    )

    return str(response.json()),accepted


def sendWhatsAppTempMessage_Poke_Url_two_parameter(phoneNumber,url_str,temp_nm,p1,p2):
    dynamic_url = url_str

    token = 'Bearer ' + WABA_API_KEY
    url = 'https://graph.facebook.com/v15.0/' + WABA_PHN_ID + '/messages'
    message = 'Hello there, this was sent from Django'
    headers = {"Authorization": token}
    payload = {"messaging_product": "whatsapp",
               "recipient_type": "individual",
               "to": phoneNumber,
               "type": "template",
               "template": {
                   "name": temp_nm,
                   "language": {
                       # "code": "en_GB",
                       "code": "en_US",
                   },
                   "components": [
                       {
                           "type": "body",
                           "parameters": [
                               {
                                   "type": "text",
                                   "text": str(p1)
                               },
                               {
                                   "type": "text",
                                   "text": str(p2)
                               }

                           ]},

                       {
                           "type": "button",
                           "sub_type": "url",
                           "index": "0",
                           "parameters": [
                               {
                                   "type": "text",
                                   "text": dynamic_url
                               }
                           ]
                       }

                   ]
               }
               }

    response = requests.post(url, headers=headers, json=payload)
    print(response.json())

    msgst = None
    msgid = None
    accepted= False
    try:
        s = str(response.json()).replace("\'", "\"")
        data = json.loads(s)
        if data['messaging_product'] == 'whatsapp':
            for entry in data['messages']:
                msgid = entry['id']
                try:
                    msgst = entry['message_status']
                except Exception as stError:
                    msgst = 'No Status response'

                if msgst == 'accepted':
                    accepted= True
                    print('vb', 'working')

    except Exception as error:
        msgst = "Error Response"
        print(response.json())

        # Save the outbound message
    saved_message = save_outbound_message(
        phoneNumber=phoneNumber,
        message_content=temp_nm,
        msgid=msgid,
        status=msgst,
        message_type='template'
        # user=user
    )

    return str(response.json()),accepted


# def sendWhatsAppTempMessage_Reg_Poke_Url(phoneNumber,url_str,temp_nm):
#     dynamic_url = url_str
#
#     token = 'Bearer ' + WABA_API_KEY
#     url = 'https://graph.facebook.com/v15.0/' + WABA_PHN_ID + '/messages'
#     message = 'Hello there, this was sent from Django'
#     headers = {"Authorization": token}
#     payload = {"messaging_product": "whatsapp",
#                "recipient_type": "individual",
#                "to": phoneNumber,
#                "type": "template",
#                "template": {
#                    "name": temp_nm,
#                    "language": {
#                        # "code": "en_GB",
#                        "code": "en_US",
#                    },
#                    "components": [
#
#                        {
#                            "type": "button",
#                            "sub_type": "url",
#                            "index": "0",
#                            "parameters": [
#                                {
#                                    "type": "text",
#                                    "text": dynamic_url
#                                }
#                            ]
#                        }
#
#                    ]
#                }
#                }
#
#     response = requests.post(url, headers=headers, json=payload)
#     print(response.json())
#
#     msgst = None
#     msgid = None
#     accepted= False
#     try:
#         s = str(response.json()).replace("\'", "\"")
#         data = json.loads(s)
#         if data['messaging_product'] == 'whatsapp':
#             for entry in data['messages']:
#                 msgid = entry['id']
#                 try:
#                     msgst = entry['message_status']
#                 except Exception as stError:
#                     msgst = 'No Status response'
#
#                 if msgst == 'accepted':
#                     accepted= True
#                     print('vb', 'working')
#
#     except Exception as error:
#         msgst = "Error Response"
#         print(response.json())
#
#         # Save the outbound message
#     saved_message = save_outbound_message(
#         phoneNumber=phoneNumber,
#         message_content=temp_nm,
#         msgid=msgid,
#         status=msgst,
#         message_type='template'
#         # user=user
#     )
#
#     return str(response.json()),accepted


def sendWhatsApp_aptibo_welcome_reg(phoneNumber,temp_nm):
    token = 'Bearer ' + WABA_API_KEY
    url = 'https://graph.facebook.com/v15.0/' + WABA_PHN_ID + '/messages'
    headers = {"Authorization": token}
    stf_msg = ''

    # Define the template name and flow parameters
    aptibo_user_reg_msg_1_flw = settings.aptibo_user_reg_msg_1_flw

    flow_id = aptibo_user_reg_msg_1_flw  # Replace with your actual flow ID
    flow_token = "unused"  # Replace with your actual flow token
    screen_name = "Register"  # Replace with the screen name in the flow

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phoneNumber,
        "type": "template",
        "template": {
            "name": str(temp_nm),  # Template name
            "language": {
                # "code": "en",  # Language code
                "code": "en_US",
            },
            "components": [

                {
                    "type": "button",
                    "sub_type": "flow",
                    "index": "0",
                    "parameters": [
                        {
                            "type": "action",
                            "action": {
                                "flow_token": flow_id,

                            }
                        }
                    ]
                }

            ]
        }
    }
    response = requests.post(url, headers=headers, json=payload)
    print(response.json())

    msgst = None
    msgid = None
    accepted = False
    try:
        s = str(response.json()).replace("\'", "\"")
        data = json.loads(s)
        if data['messaging_product'] == 'whatsapp':
            for entry in data['messages']:
                msgid = entry['id']
                try:
                    msgst = entry['message_status']
                except Exception as stError:
                    msgst = 'No Status response'

                if msgst == 'accepted':
                    accepted = True
                    print('vb', 'working')

    except Exception as error:
        msgst = "Error Response"
        print(response.json())

        # Save the outbound message
    saved_message = save_outbound_message(
        phoneNumber=phoneNumber,
        message_content=str(temp_nm),
        msgid=msgid,
        status=msgst,
        message_type='template'
        # user=user
    )

    return str(response.json()), accepted


def save_outbound_message(phoneNumber, message_content, msgid=None, status=None, message_type='text', media_url=None,
                          media_file=None, customer=None, user=None):
    """
    Save outbound WhatsApp message to Message model

    Args:
        phoneNumber (str): Recipient's phone number
        message_content (str): The message text/content
        msgid (str, optional): WhatsApp message ID
        status (str, optional): Message status from WhatsApp API
        message_type (str): Type of message - 'text', 'image', 'video', etc.
        media_url (str, optional): URL for media files
        media_file (File, optional): Media file object
        customer (Customer, optional): Customer object if available
        user (User, optional): User who sent the message

    Returns:
        Message: The saved Message object or None if failed
    """
    try:


        # Generate message ID if not provided
        if not msgid:
            # Create a meaningful temporary ID
            clean_phone = ''.join(filter(str.isdigit, phoneNumber))[-10:]  # Last 10 digits
            timestamp = int(timezone.now().timestamp())
            msgid = f"temp_outbound_{clean_phone}_{timestamp}"

        # Find customer if not provided
        if not customer:
            try:
                clean_phone = ''.join(filter(str.isdigit, phoneNumber))
                customer = Customer.objects.filter(phone1=clean_phone).first()
            except Exception as e:
                print(f"Error finding customer for {phoneNumber}: {e}")

        # Set default status if not provided
        if not status:
            status = 'sent'

        # Create and save Message record
        message_record = Message(
            customer=customer,
            message_id=msgid,
            message_type=message_type,
            direction='outbound',
            text=message_content,
            media_url=media_url,
            media_file=media_file,
            timestamp=timezone.now(),
            status=status,
            fromId=phoneNumber,
            user=user,
            rcvd_msg_file_nm=None,  # Not applicable for outbound
        )

        message_record.save()
        print(f"✓ Outbound message saved: {msgid} to {phoneNumber}")
        return message_record

    except Exception as e:
        print(f"✗ Error saving outbound message: {e}")
        return None
