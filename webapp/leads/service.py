import re
from datetime import datetime, timedelta
from django.utils import timezone
import requests
from django.conf import settings
from webapp.models import *



def extract_mobile_number(field_values):
    """Extract mobile number from lead data"""
    mobile_pattern = r'(\+?\d[\d -]{8,}\d)'
    for value in field_values:
        if not value:
            continue
        match = re.search(mobile_pattern, str(value))
        if match:
            return match.group(1).strip()
    return None


def extract_service_name(field_values):
    """Extract service name from lead data"""
    service_keywords = ['service', 'treatment', 'procedure', 'interested in', 'looking for']
    for value in field_values:
        if not value:
            continue
        value_str = str(value).lower()
        for keyword in service_keywords:
            if keyword in value_str:
                return value
    return None


def fetch_and_store_lead(lead_id):
    """Fetch complete lead details and store in database"""
    try:
        # Check if lead already exists
        if FacebookLead.objects.filter(lead_id=lead_id).exists():
            return False

        # Fetch lead details from Facebook
        response = requests.get(
            f"https://graph.facebook.com/v19.0/{lead_id}",
            params={
                "access_token": settings.PAGE_ACCESS_TOKEN,
                "fields": "id,created_time,form_id,ad_id,field_data"
            }
        )
        response.raise_for_status()
        lead_data = response.json()

        # Extract all field values for searching
        field_values = [field.get('values', []) for field in lead_data.get('field_data', [])]
        flat_values = [item for sublist in field_values for item in sublist]

        # Create new lead record
        FacebookLead.objects.create(
            lead_id=lead_data['id'],
            ad_id=lead_data.get('ad_id'),
            created_time=datetime.strptime(lead_data['created_time'], '%Y-%m-%dT%H:%M:%S%z'),
            form_id=lead_data.get('form_id', ''),
            full_data=lead_data,
            mobile_number=extract_mobile_number(flat_values),
            service_name=extract_service_name(flat_values)
        )
        return True

    except Exception as e:
        print(f"❌ Error processing lead {lead_id}: {str(e)}")
        return False


def fetch_latest_leads(limit=10):
    """Fetch and process leads created since last fetch"""
    fetch_start = timezone.now()
    last_fetch_time = get_last_fetch_time()
    status = 'success'
    error_msg = None
    processed_count = 0

    try:
        since_time = last_fetch_time.strftime('%Y-%m-%dT%H:%M:%S%z') if last_fetch_time else None

        # Get all leadgen forms
        forms_response = requests.get(
            f"https://graph.facebook.com/v19.0/{settings.PAGE_ID}/leadgen_forms",
            params={
                "access_token": settings.PAGE_ACCESS_TOKEN,
                "fields": "id",
                "limit": 50
            }
        )
        forms_response.raise_for_status()

        # Process each form's leads
        all_leads = []
        for form in forms_response.json().get("data", []):
            params = {
                "access_token": settings.PAGE_ACCESS_TOKEN,
                "fields": "created_time,id",
                "limit": limit * 2
            }
            if since_time:
                params["since"] = since_time

            leads_response = requests.get(
                f"https://graph.facebook.com/v19.0/{form['id']}/leads",
                params=params
            )
            leads_data = leads_response.json().get("data", [])
            all_leads.extend(leads_data)

        # Filter and process leads
        for lead in sorted(all_leads, key=lambda x: x['created_time'], reverse=True):
            if processed_count < limit and fetch_and_store_lead(lead['id']):
                processed_count += 1

        if processed_count == 0 and len(all_leads) > 0:
            status = 'partial'
            error_msg = "No new leads found despite API returning results"

    except requests.exceptions.RequestException as e:
        status = 'failed'
        error_msg = f"API Request failed: {str(e)}"
        print(f"❌ {error_msg}")
    except Exception as e:
        status = 'failed'
        error_msg = f"Unexpected error: {str(e)}"
        print(f"❌ {error_msg}")
    finally:
        # Create log entry
        fetch_end = timezone.now()
        LeadFetchLog.objects.create(
            start_time=fetch_start,
            end_time=fetch_end,
            leads_fetched=processed_count,
            duration_seconds=(fetch_end - fetch_start).total_seconds(),
            status=status,
            error_message=error_msg
        )
        return processed_count


def get_last_fetch_time():
    """
    Get the time of the last successful fetch from logs.
    If no logs exist, return 24 hours ago as default.
    """
    last_log = LeadFetchLog.objects.filter(status='success').order_by('-created_at').first()
    if last_log:
        return last_log.end_time
    else:
        # Default to 24 hours ago if no logs exist
        return timezone.now() - timedelta(days=1)