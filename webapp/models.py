import base64
from decimal import Decimal
from urllib import request

from django.contrib.auth import get_user_model
from django.core.files.storage import FileSystemStorage
import os

from django.core.exceptions import ValidationError
from django.db import models

# Create your models here.
# core/models.py
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import FileExtensionValidator
from django.db.models import TextField, Sum
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from django.template.defaultfilters import filesizeformat
from django.utils import timezone

from django.urls import reverse
from django.template.loader import render_to_string
from django.utils.crypto import get_random_string
from xhtml2pdf import pisa
from django.http import HttpResponse
from io import BytesIO
from django.http import HttpResponse

from browsap import settings

from django.db.models import Q  # Add this import
from django.core.exceptions import ValidationError
from django.utils.text import Truncator

# Define a Role model to store user roles
# Add this simple logging model

class DeletionAttemptLog(models.Model):
    """
    Simple log for deletion attempts
    """
    table_name = models.CharField(max_length=100)
    record_id = models.CharField(max_length=100)
    attempted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Deletion Attempt Log"
        verbose_name_plural = "Deletion Attempt Logs"
        ordering = ['-attempted_at']

    def __str__(self):
        return f"Deletion attempt on {self.table_name} record {self.record_id}"


# Simple deletion prevention mixin
class PreventDeletionMixin:
    """
    Simple mixin to prevent deletion and log attempts
    """

    def delete(self, *args, **kwargs):
        # Log the attempt
        try:
            DeletionAttemptLog.objects.create(
                table_name=self.__class__.__name__,
                record_id=str(self.pk)
            )
        except:
            pass  # If logging fails, still prevent deletion

        # Prevent deletion
        raise PermissionError("Deletion not allowed for this record")


class Role(models.Model):
    name = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.name


# Update the Profile model
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    roles = models.ManyToManyField(Role, blank=True)  # Many-to-Many relationship for roles
    phone = models.CharField(max_length=15, blank=True)
    otp = models.TextField(blank=True, null=True)
    get_bot_notification= models.BooleanField(default=True)
    mark_as_online_to_chat_as_bot = models.BooleanField(default=False)

    work_operations = models.ManyToManyField(
        'Business_Works_Operation_Master',
        related_name='staff_profiles',
        blank=True
    )

    def get_account_display(self):
        return f"User: {self.user.first_name} ({self.user.username})"

    def __str__(self):
        return f"{self.user.username} - {', '.join([role.name for role in self.roles.all()])}"




class BusinessConfigure(models.Model):
    office_contact_phn = models.CharField(max_length=20, blank=True)
    office_chat_link = models.URLField(blank=True)
    company_taxno = models.CharField(max_length=50, blank=True)
    company_phn_accounts = models.CharField(max_length=20, blank=True)
    company = models.CharField(max_length=100, blank=True)
    company_loc = models.CharField(max_length=100, blank=True)
    company_address = models.TextField(blank=True)
    company_state = models.CharField(max_length=100, blank=True)
    superadmin_phn = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'roles__name': 'superadmin'},
        related_name='business_config'
    )
    referral_system_enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    logo = models.ImageField(upload_to='images/', blank=True, null=True)

    class Meta:
        verbose_name = "Business Configuration"
        verbose_name_plural = "Business Configuration"

    def save(self, *args, **kwargs):
        if BusinessConfigure.objects.exists() and not self.pk:
            raise ValidationError("Only one business configuration is allowed")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Business Configuration - {self.company}"


class Customer(models.Model):
    STATUS_CHOICES = [('new', 'New Lead'),
                      ('enquiry', 'Enquiry'),
                      ('customer', 'customer'),
                      ('customer_x', 'customer_x'),
                      ('customer_n', 'customer_n'),
                      ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    name = models.CharField(max_length=100)
    phone1 = models.CharField(max_length=15)
    phone2 = models.CharField(max_length=15)
    phone3 = models.CharField(max_length=15)
    description = models.TextField(blank=True)
    needAssessment = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    isPartnerCustomer=models.BooleanField(default=False)
    partner_customer_stage = models.TextField(blank=True,default='Referring',null=True)

    def __str__(self):
        return self.name



class Consulting_AptiboBusiness(models.Model):
    APTIBO_STAGE_CHOICES = [
        ('planning', 'Planning Stage'),
        ('startup', 'Startup Phase'),
        ('operational', 'Operational'),
        ('expanding', 'Expanding'),
        ('mature', 'Mature Business'),
        ('dormant', 'Dormant/Inactive'),
    ]


    # Reference to Customer (via phone1) with unique constraint
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='apt_consulting_business',
        limit_choices_to=~models.Q(phone1=''),  # Ensure phone1 is not empty
        help_text="Customer must have a unique phone number"
    )

    # Business information fields (all optional except name)
    business_name = models.CharField(max_length=255,blank=True,null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    business_operation_areas = models.TextField(blank=True, null=True, help_text="Areas of business operations")
    vision = models.TextField(blank=True, null=True)
    problems_facing = models.TextField(blank=True, null=True)
    other_locations = models.TextField(blank=True, null=True, help_text="Other branches/locations")
    main_products_service = models.TextField(blank=True, help_text="Comma separated list of Main Selling Products / Service  (max 10 items)")
    sub_products_service = models.TextField(blank=True, help_text="Comma separated list of Less Selling Products / Service (max 10 items)")
    total_staff = models.PositiveIntegerField(blank=True, null=True)
    ai_lang = models.TextField(blank=True, null=True,default='ENGLISH')
    address=models.TextField(blank=True, null=True)
    present_situation = models.TextField(blank=True, null=True)
    proposed_business_start_dt=models.DateField(blank=True, null=True)
    avg_time_per_day = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        blank=True,
        null=True,
        help_text="Avg time can be spend to work for the business as an owner"
    )
    proposed_work_start_dt = models.DateField(blank=True, null=True)

    annual_turnover = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        blank=True,
        null=True,
        help_text="Annual turnover in local currency"
    )
    aptibo_stage = models.CharField(
        max_length=20,
        choices=APTIBO_STAGE_CHOICES,
        default='planning',
        help_text="Current stage of the business"
    )

    # In models.py, add to AptiboBusiness model
    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_generated_at = models.DateTimeField(blank=True, null=True)

    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # class Meta:
    #     verbose_name = "Aptibo Business"
    #     verbose_name_plural = "Aptibo Businesses"
    #     constraints = [
    #         models.UniqueConstraint(
    #             fields=['customer'],
    #             name='unique_customer_business',
    #             violation_error_message="A business already exists for this customer"
    #         )
    #     ]

    def __str__(self):
        return f"{self.business_name} (Customer: {self.customer.name})"

    def clean(self):
        # Ensure customer has a phone number
        if not self.customer.phone1:
            raise ValidationError("Customer must have a phone number to create a business profile")

    @property
    def main_products_service_list(self):
        if not self.main_products_service:
            return []
        return [s.strip() for s in self.main_products_service.split(',') if s.strip()]

    @property
    def sub_products_service_list(self):
        if not self.sub_products_service:
            return []
        return [s.strip() for s in self.sub_products_service.split(',') if s.strip()]

class AptibotPermitted(models.Model):
    """
    Table to track mobile number permissions for Aptibot
    """
    mobile_number = models.CharField(max_length=15, unique=True)
    permitted_dt = models.DateField(null=True, blank=True)
    is_permitted = models.BooleanField(default=False)
    permission_comment = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aptibot Permitted"
        verbose_name_plural = "Aptibot Permitted"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.mobile_number} - {'Permitted' if self.is_permitted else 'Not Permitted'}"

class AptiboBusinessCommunity(models.Model):
    """
    Table to track business community members and their interactions
    """
    mobile = models.CharField(max_length=15, unique=True)
    name = models.CharField(max_length=100)
    source_id = models.CharField(max_length=100)
    first_msg = models.TextField()
    source_key = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_count = models.PositiveIntegerField(default=0)
    allow_usage = models.BooleanField(default=True)
    block_msg = models.TextField(default='')
    allow_refer = models.BooleanField(default=False)
    referred_by_phn=models.CharField(max_length=15, null=True, blank=True)
    # Add these fields to your AptiboBusinessCommunity model
    last_operation = models.TextField(blank=True, null=True, help_text="Last operation performed")
    operation_status = models.CharField(max_length=50, blank=True, null=True, help_text="Status of last operation")

    program_code = models.TextField(blank=True, null=True, help_text="Comma separated source tables")

    # New OTP fields for help page access
    help_otp = models.CharField(max_length=10, blank=True, null=True)
    help_otp_created = models.DateTimeField(blank=True, null=True)
    help_otp_expires = models.DateTimeField(blank=True, null=True)
    help_otp_used = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Aptibo Business Community"
        verbose_name_plural = "Aptibo Business Communities"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} - {self.mobile}"

    def save(self, *args, **kwargs):
        # Increment updated_count if this is an update (not a new record)
        if self.pk:
            self.updated_count += 1
        super().save(*args, **kwargs)


def create_or_update_aptibo_business_community(mobile, name, source_id, first_msg, source_key, allow_usage=True,
                                               block_msg=''):
    """
    Simple function to create or update AptiboBusinessCommunity record
    Creates new record for new mobile, updates existing record for same mobile

    Args:
        mobile (str): Mobile number (unique identifier)
        name (str): Name of the community member
        source_id (str): Source identifier
        first_msg (str): First message content
        source_key (str): Source key
        allow_usage (bool): Whether to allow usage (default True)
        block_msg (str): Block message (default empty string)

    Returns:
        tuple: (success: bool, instance: AptiboBusinessCommunity or None, message: str)
    """
    try:
        # Try to get existing record by mobile
        instance, created = AptiboBusinessCommunity.objects.get_or_create(
            mobile=mobile,
            defaults={
                'name': name,
                'source_id': source_id,
                'first_msg': first_msg,
                'source_key': source_key,
                'allow_usage': allow_usage,
                'block_msg': block_msg
            }
        )

        if not created:
            # Update existing record
            instance.name = name
            instance.source_id = source_id
            instance.first_msg = first_msg
            instance.source_key = source_key
            instance.allow_usage = allow_usage
            instance.block_msg = block_msg
            # updated_count and updated_at are handled automatically in save() method
            instance.save()

        action = "created" if created else "updated"
        return True, instance, f"Record {action} successfully"

    except Exception as e:
        # Return failure with error message - you can log this to your error table in the view
        return False, None, f"Error: {str(e)}"

class AptiboBusiness(models.Model):
    APTIBO_STAGE_CHOICES = [
        ('planning', 'Planning Stage'),
        ('startup', 'Startup Phase'),
        ('operational', 'Operational'),
        ('expanding', 'Expanding'),
        ('mature', 'Mature Business'),
        ('dormant', 'Dormant/Inactive'),
    ]


    # Reference to Customer (via phone1) with unique constraint
    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE,
        related_name='aptibo_business',
        limit_choices_to=~models.Q(phone1=''),  # Ensure phone1 is not empty
        help_text="Customer must have a unique phone number"
    )

    # Business information fields (all optional except name)
    business_name = models.CharField(max_length=255,blank=True,null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    business_operation_areas = models.TextField(blank=True, null=True, help_text="Areas of business operations")
    vision = models.TextField(blank=True, null=True)
    problems_facing = models.TextField(blank=True, null=True)
    other_locations = models.TextField(blank=True, null=True, help_text="Other branches/locations")
    main_products_service = models.TextField(blank=True, help_text="Comma separated list of Main Selling Products / Service  (max 10 items)")
    sub_products_service = models.TextField(blank=True, help_text="Comma separated list of Less Selling Products / Service (max 10 items)")
    total_staff = models.PositiveIntegerField(blank=True, null=True)
    ai_lang = models.TextField(blank=True, null=True,default='Malayalam')
    address=models.TextField(blank=True, null=True)
    present_situation = models.TextField(blank=True, null=True)
    proposed_business_start_dt = models.DateField(blank=True, null=True)
    avg_time_per_day = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        blank=True,
        null=True,
        help_text="Avg time can be spend to work for the business as an owner"
    )
    proposed_work_start_dt = models.DateField(blank=True, null=True)

    annual_turnover = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        blank=True,
        null=True,
        help_text="Annual turnover in local currency"
    )
    aptibo_stage = models.CharField(
        max_length=20,
        choices=APTIBO_STAGE_CHOICES,
        default='planning',
        help_text="Current stage of the business"
    )

    # In models.py, add to AptiboBusiness model
    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_generated_at = models.DateTimeField(blank=True, null=True)

    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # In models.py, add to AptiboBusiness model
    web_ai_configured = models.BooleanField(default=False)
    aptibo_ai_configured = models.BooleanField(default=False)

    need_payment = models.BooleanField(default=False)
    need_payment_reason = models.TextField(blank=True, null=True)


    showplans =models.BooleanField(default=False)
    consulting_business = models.ForeignKey(
        'Consulting_AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='aptibo_businesses'
    )
    is_customised = models.BooleanField(default=False)
    is_direct_product = models.BooleanField(default=False)
    is_marked_to_start= models.BooleanField(default=False)

    payment_status_debug = models.TextField(
        blank=True,
        null=True,
        verbose_name="Payment Status Details",
        help_text="Detailed information about payment status and usage limits for customer viewing"
    )

    major_customer_sectors = models.TextField(
        blank=True,
        null=True,
        help_text="Major customer sectors or industries served"
    )

    number_of_owners = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="Number of business owners/partners"
    )

    investment_details = models.TextField(
        blank=True,
        null=True,
        help_text="Investment details and capital information"
    )

    BUSINESS_SIZE_CHOICES = [
        ('micro', 'Micro Business'),
        ('small', 'Small Business'),
        ('medium', 'Medium Business'),
        ('enterprise', 'Enterprise'),
    ]

    business_size = models.CharField(
        max_length=20,
        choices=BUSINESS_SIZE_CHOICES,
        blank=True,
        null=True,
        help_text="Size classification of the business"
    )

    time_like_to_spend = models.TextField(
        blank=True,
        null=True,
        help_text="Preferred time commitment for business activities"
    )

    exempt_payment_code = models.TextField(
        blank=True,
        null=True,
        verbose_name="Exempt Payment Code",
        help_text="Special code that exempts this business from payment requirements"
    )

    class Meta:
        verbose_name = "Aptibo Business"
        verbose_name_plural = "Aptibo Businesses"
        constraints = [
            models.UniqueConstraint(
                fields=['customer'],
                name='unique_customer_business',
                violation_error_message="A business already exists for this customer"
            )
        ]

    def __str__(self):
        return f"{self.business_name} (Customer: {self.customer.name})"

    def clean(self):
        # Ensure customer has a phone number
        if not self.customer.phone1:
            raise ValidationError("Customer must have a phone number to create a business profile")

    @property
    def main_products_service_list(self):
        if not self.main_products_service:
            return []
        return [s.strip() for s in self.main_products_service.split(',') if s.strip()]

    @property
    def sub_products_service_list(self):
        if not self.sub_products_service:
            return []
        return [s.strip() for s in self.sub_products_service.split(',') if s.strip()]

class AptiboBusinessUser(models.Model):
    ROLE_CHOICES = [
        ('marketing', 'marketing'),
        ('sales', 'Sales'),
        ('operation', 'operation'),
        ('accountant', 'accountant'),
        ('hr', 'HR'),
        ('rd', 'rd'),
        ('ownership', 'Ownership'),
        ('management', 'Management'),
        ('investor', 'investor'),
        ('consultant', 'Consultant'),
        ('superadmin', 'superadmin'),
        ('teamlead', 'teamlead'),
        ('customer', 'customer')
    ]

    # Reference to Customer (via phone1)
    customer = models.OneToOneField(
        Customer,
        on_delete=models.CASCADE,
        related_name='aptibo_business_user',
        limit_choices_to=~models.Q(phone1=''),  # Ensure phone1 is not empty
        help_text="Customer must have a unique phone number"
    )

    # Reference to AptiboBusiness
    business = models.ForeignKey(
        AptiboBusiness,
        on_delete=models.CASCADE,
        related_name='business_users'
    )

    # Roles (can select multiple)
    roles = models.JSONField(
        default=list,
        help_text="List of roles for this user in the business"
    )

    # Additional fields
    is_active = models.BooleanField(default=True)
    join_date = models.DateField(default=timezone.now)
    leave_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_business_reg_owner=models.BooleanField(default=False)
    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_generated_at = models.DateTimeField(blank=True, null=True)
    last_interaction = models.DateTimeField(blank=True, null=True)
    class Meta:
        verbose_name = "Aptibo Business User"
        verbose_name_plural = "Aptibo Business Users"
        constraints = [
            models.UniqueConstraint(
                fields=['customer'],
                name='unique_customer_business_user',
                violation_error_message="This customer is already associated with a business"
            )
        ]

    def __str__(self):
        return f"{self.customer.name} in {self.business.business_name} ({', '.join(self.roles)})"

    def clean(self):
        # Ensure customer has a phone number
        if not self.customer.phone1:
            raise ValidationError("Customer must have a phone number to be a business user")

        # Validate roles
        if not isinstance(self.roles, list):
            raise ValidationError("Roles must be a list")

        invalid_roles = set(self.roles) - {role[0] for role in self.ROLE_CHOICES}
        if invalid_roles:
            raise ValidationError(f"Invalid roles selected: {', '.join(invalid_roles)}")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


# New Table 1: Business_Operational_Areas:L
class Business_Operational_Areas(models.Model):
    Name = models.CharField(max_length=100)
    Description = models.TextField(blank=True)
    is_payment_after_sale = models.BooleanField(default=False)
    is_work_or_item_cost = models.BooleanField(default=False)
    Cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    users = models.ManyToManyField(Profile, related_name='business_areas',
                                   blank=True)  # Many-to-Many relation with Profile

    due_days = models.IntegerField(default=0,blank=True,null=True)

    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='operational_areas'
    )

    def __str__(self):
        return self.Name


# New Table 2: Business_Works_Operation_Master
class Business_Works_Operation_Master(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('archived', 'Archived'),
    ]

    Name = models.CharField(max_length=100)
    Cost_Per_Qty = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    Qty_Unit = models.CharField(max_length=50)
    Max_Qty = models.IntegerField(default=1)
    Limit_Qty=models.IntegerField(default=0)
    Max_Duration_TimeSpan = models.DurationField(null=True, blank=True)
    is_part_sale = models.BooleanField(default=False)
    isPaid = models.BooleanField(default=False)
    Short_Name = models.CharField(max_length=50, blank=True)
    Execution_Order = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)
    Description = models.TextField(blank=True)
    TodoList = models.TextField(blank=True)
    SOP_Doc = models.FileField(upload_to='sop_docs/', blank=True, null=True,
                               validators=[FileExtensionValidator(['pdf', 'doc', 'docx'])])
    operational_area = models.ForeignKey(Business_Operational_Areas, on_delete=models.CASCADE,
                                         related_name='works_operations', null=True, blank=True)

    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.CASCADE,
        related_name='works_operations',
        null=True,
        blank=True,
        help_text="Direct reference to the business this work operation belongs to"
    )

    # List fields
    status_list = models.TextField(blank=True, help_text="Comma separated list of statuses (max 10 items)")
    activity_list = models.TextField(blank=True, help_text="Comma separated list of activities (max 10 items)")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')

    # New boolean fields
    isHrly_Count = models.BooleanField(default=False, verbose_name="Hourly Count")
    isDay_Count_Work = models.BooleanField(default=False, verbose_name="Daily Count Work")
    NoCount_Work = models.BooleanField(default=False, verbose_name="No Count Work")
    Allow_Multiple_Staff_Same_Work_Same_Time = models.BooleanField(
        default=False,
        verbose_name="Allow Multiple Staff Same Work Same Time"
    )
    Notify_Staff = models.BooleanField(default=True, verbose_name="Notify Staff")
    Notify_Teamlead = models.BooleanField(default=False, verbose_name="Notify Teamlead")
    Self_Assign = models.BooleanField(default=False, verbose_name="Self Assign")

    # Reference fields
    ref_field_4 = models.TextField(blank=True)
    ref_field_5 = models.TextField(blank=True)
    ref_field_6 = models.TextField(blank=True)



    def __str__(self):
        return self.Name

    def get_status_list(self):
        return [s.strip() for s in self.status_list.split(',') if s.strip()] if self.status_list else []

    def get_activity_list(self):
        return [a.strip() for a in self.activity_list.split(',') if a.strip()] if self.activity_list else []


class ServiceWorkSequence(models.Model):
    service = models.ForeignKey(
        Business_Operational_Areas,
        on_delete=models.CASCADE,
        related_name='work_sequences'
    )
    parent_work = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='child_works'
    )
    work = models.ForeignKey(
        Business_Works_Operation_Master,
        on_delete=models.CASCADE,
        related_name='service_sequences'
    )
    sequence_number = models.CharField(max_length=20)
    execution_order = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)
    is_mandatory = models.BooleanField(default=True)

    # New notification fields
    notify_staff = models.BooleanField(default=True, verbose_name="Notify assigned staff")
    notify_teamlead = models.BooleanField(default=False, verbose_name="Notify teamlead only")
    allow_self_assignment = models.BooleanField(default=False, verbose_name="Allow staff to self-assign")

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['execution_order']
        unique_together = ('service', 'sequence_number')
        verbose_name = "Service Work Sequence"
        verbose_name_plural = "Service Work Sequences"

    def __str__(self):
        return f"{self.service.Name} - {self.sequence_number} {self.work.Name}"

class Course(models.Model):
    name = models.CharField(max_length=100)
    fee = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


# =============================================================================
# NEW ENHANCEMENT: LeadSource Model for dynamic lead source management
# =============================================================================
class LeadSource(models.Model):
    """
    Independent table for managing lead sources dynamically.
    No foreign key relationships to maintain independence.
    """
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]

    name = models.CharField(max_length=100, unique=True, verbose_name="Source Name")
    code = models.CharField(max_length=50, unique=True, verbose_name="Source Code")
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default='active',
        verbose_name="Status"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created Time")

    class Meta:
        verbose_name = "Lead Source"
        verbose_name_plural = "Lead Sources"
        ordering = ['name']
        db_table = 'lead_source'

    def __str__(self):
        return f"{self.name} ({self.code})"


# =============================================================================
# END OF NEW ENHANCEMENT
# =============================================================================

class Lead(models.Model):
    STATUS_CHOICES = [
        ('new', 'new lead'),
        ('enquiry', 'enquiry'),
        ('discussion','discussion'),
        ('interested', 'interested'),
        ('not_interested', 'not_interested'),
        ('followup', 'followup'),
        ('rejected', 'rejected'),
        ('postponed','postponed'),
        ('not_reachable', 'not_reachable'),
        ('doubtful', 'doubtful'),
        ('sold', 'sold'),
        ('sales_closed', 'sales_closed')
    ]
    STATUS_INDICATION = [
        ('cold', 'cold'),
        ('warm', 'warm'),
        ('hot', 'hot'),
        ('negative', 'negative')
    ]
    LEAD_SOURCE = [
        ('social', 'social'),
        ('link', 'link'),
        ('referral', 'referral'),
        ('direct', 'direct'),
        ('website', 'website'),
        ('offline_ads', 'offline_ads'),
        ('mouth', 'mouth')
    ]

    name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15)
    age = models.CharField(max_length=15,null=True,blank=True)
    student_class = models.CharField(max_length=50,null=True,blank=True)
    school = models.CharField(max_length=100,null=True,blank=True)
    whatsapp = models.CharField(max_length=15)
    care_of = models.TextField(blank=True,null=True)
    son_d_of= models.TextField(blank=True,null=True)
    plc_dst = models.TextField(blank=True,null=True)
    reg_no = models.TextField(blank=True, null=True)
    interest_assessment = models.BooleanField(default=False)
    next_call_back=models.TextField(blank=True,null=True)
    nxt_call_dt = models.DateTimeField(blank=True,null=True)
    assessment_dt = models.TextField(blank=True,null=True)
    lead_note_sm = models.TextField(blank=True)
    business_area_field=models.ForeignKey(Business_Operational_Areas, on_delete=models.CASCADE,null=True,blank=True,related_name='dealbusinessarea')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    assigned_to = models.ForeignKey(User, on_delete=models.CASCADE,null=True,blank=True,related_name='assignedlead')
    customer =models.ForeignKey(Customer, on_delete=models.CASCADE,null=True,blank=True)
    lead_contact_address = models.TextField(blank=True,null=True)
    lead_contact_mobile2 =  models.CharField(max_length=15,blank=True,null=True)
    lead_dob = models.DateTimeField(blank=True,null=True)
    prefered_servc = models.TextField(blank=True,null=True)
    lead_ed_quali= models.TextField(blank=True,null=True)
    lead_lst_institute = models.TextField(blank=True, null=True)
    lead_contact_email = models.TextField(blank=True,null=True)
    lead_auto_gen_reg_no= models.TextField(blank=True, null=True)


    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)
    status_indication = models.CharField(max_length=50, choices=STATUS_INDICATION,blank=True,null=True)
    lead_source = models.CharField(max_length=50, choices=LEAD_SOURCE, blank=True, null=True)


    opr_strt_dt=models.DateTimeField(null=True,blank=True)
    client_exsiting_reg_no=models.TextField(null=True,blank=True)
    client_collected_payment=models.DecimalField(max_digits=10, decimal_places=2,default=0.00)
    assigned_opr_stf_nm=models.TextField(null=True,blank=True)


    service_product_nm = models.TextField(blank=True,null=True)

    isMarketing = models.BooleanField(default=False)
    isSales =models.BooleanField(default=False)
    isAccounts = models.BooleanField(default=False)
    isOperations = models.BooleanField(default=False)
    # This represent service delevered/Product delivered leads,which is under warranty/no warranty service
    isCustomerX = models.BooleanField(default=False)

    isBasicChatBotDone = models.BooleanField(default=False)
    chatBotStage = models.TextField(blank=True, null=True)

    # This represent inactive leads,which was satisfied the service no contact
    isCustomerCommunity = models.BooleanField(default=False)

    ref_field_1 = models.TextField()
    ref_field_2 = models.TextField()
    ref_field_3 = models.TextField()

    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='updated_leads')
    updated_at = models.DateTimeField(auto_now=True)

    lead_avg_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        verbose_name="Lead Avg Cost"
    )

    discount_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        verbose_name="Discount Amount"
    )
    tax_slabs = models.ManyToManyField(
        'TaxSlab',
        related_name='leads',
        blank=True
    )
    nxt_pay_chk_dt = models.DateTimeField(blank=True, null=True)

    pic = models.ImageField(
        upload_to='lead_pics/',
        blank=True,
        null=True,
        verbose_name="Customer Picture"
    )

    aptibo_business = models.ForeignKey(
        AptiboBusiness,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='leads',
        verbose_name="Associated Business"
    )



    @property
    def has_uninvoiced_costings(self):
        """Returns True if there are any cost items without an invoice header"""
        return self.costings.filter(invoice_header__isnull=True).exists()

    def __str__(self):
        return f"{self.name} - {self.get_status_display()}"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['name', 'mobile', 'aptibo_business'],
                name='unique_lead_name_mobile_business',
                condition=~Q(status='archived'),  # Only enforce for non-archived leads
                violation_error_message="Lead with this name and mobile already exists for this business."
            )
        ]

    def clean(self):
        # Additional validation at the model level
        if not self._state.adding:  # Only check for new leads
            return

        # ENHANCEMENT: Include aptibo_business in uniqueness check when available
        query = Lead.objects.filter(
            name=self.name,
            mobile=self.mobile
        ).exclude(status='archived')

        # If aptibo_business is set, include it in the uniqueness check
        if self.aptibo_business:
            query = query.filter(aptibo_business=self.aptibo_business)
            # This allows same name+mobile for different businesses
        else:
            # If no aptibo_business, check across all leads without business
            query = query.filter(aptibo_business__isnull=True)

        if query.exists():
            if self.aptibo_business:
                raise ValidationError(
                    f"Lead with this name and mobile already exists for business: {self.aptibo_business.business_name}"
                )
            else:
                raise ValidationError("Lead with this name and mobile already exists.")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    @property
    def display_preferred_service(self):
        if not self.prefered_servc:
            return ""
        # Limit to 20 chars if needed
        return self.prefered_servc[:20] + ("..." if len(self.prefered_servc) > 20 else "")

    @property
    def display_product_name(self):
        if not self.service_product_nm:
            return ""
        # Limit to 20 chars if needed
        return self.service_product_nm[:20] + ("..." if len(self.service_product_nm) > 20 else "")
class Lead_Invoice_Header(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name='invoices')
    doc_no = models.CharField(
        max_length=15,
        unique=True,
        blank=True,
        editable=False,
        verbose_name="Document Number"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    description = models.TextField(blank=True, null=True)
    is_performa = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.doc_no} - {self.lead.name}"

    class Meta:
        ordering = ['-created_at']


@receiver(pre_save, sender=Lead_Invoice_Header)
def generate_invoice_doc_no(sender, instance, **kwargs):
    if not instance.doc_no:
        now = timezone.now()
        month_part = now.strftime('%m')  # 2-digit month
        year_part = now.strftime('%y')  # 2-digit year

        # Get the last document number for this month/year
        last_invoice = Lead_Invoice_Header.objects.filter(
            doc_no__startswith=f'SINV{month_part}{year_part}'
        ).order_by('-doc_no').first()

        if last_invoice:
            # Extract the sequence number and increment
            last_sequence = int(last_invoice.doc_no[8:14])
            next_sequence = last_sequence + 1
        else:
            # First document of the month/year
            next_sequence = 1

        # Format with leading zeros (6 digits)
        sequence_str = f"{next_sequence:06d}"

        # Set the document number
        instance.doc_no = f"SINV{month_part}{year_part}{sequence_str}"


class LeadCosting(models.Model):
    COST_TYPES = [
        ('service', 'Service Cost'),
        ('work', 'Work Cost'),
        ('tax', 'Tax Cost'),
        ('additional', 'Additional Cost'),
    ]

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name='costings')
    cost_type = models.CharField(max_length=20, choices=COST_TYPES)
    cost_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    estimated_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    description = models.TextField(blank=True, null=True)

    # For work costs
    work_operation = models.ForeignKey(
        'Business_Works_Operation_Master',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit = models.CharField(max_length=50, blank=True, null=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # For tax costs
    tax_slab = models.ForeignKey(
        'TaxSlab',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    tax_value = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_type = models.CharField(max_length=20, blank=True, null=True)

    # For additional costs
    item_name = models.CharField(max_length=255, blank=True, null=True)

    is_included = models.BooleanField(default=True)
    approved_by_customer = models.BooleanField(default=False)
    mark_as_paid = models.BooleanField(default=False)
    bill_no = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    invoice_header = models.ForeignKey(
        Lead_Invoice_Header,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cost_items'
    )


    class Meta:
        ordering = ['cost_type', 'created_at']

    def __str__(self):
        return f"{self.get_cost_type_display()} - {self.cost_amount}"

class DealsAssessment(models.Model):
    question = models.TextField()
    option1 = models.CharField(max_length=255, blank=True, null=True)
    option2 = models.CharField(max_length=255, blank=True, null=True)
    option3 = models.CharField(max_length=255, blank=True, null=True)
    option4 = models.CharField(max_length=255, blank=True, null=True)
    correct_answer = models.CharField(max_length=255, blank=True, null=True)
    score = models.FloatField(default=1.00)
    execution_order_in_work = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)
    work_operation = models.ForeignKey(
        'Business_Works_Operation_Master',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deals_assessments'
    )

    def __str__(self):
        return self.question

class Assessment_Answer(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name='lead_assessment')
    deal_assessment = models.ForeignKey(DealsAssessment, on_delete=models.CASCADE)
    selected_answer = models.CharField(max_length=255)  # Store the selected answer (e.g., "option1")
    given_answer = models.TextField(blank=True,null=True)
    is_correct = models.BooleanField(default=False)  # Whether the selected answer is correct
    score = models.IntegerField(default=0)  # Score for this attempt (1 if correct, 0 otherwise)
    attempted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.customer.name} - {self.quiz.question}"



class OperationHead(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, blank=True, null=True, related_name='operation_heads')
    conducted_by = models.ForeignKey(User, on_delete=models.CASCADE,blank=True,null=True)
    operation_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    additional_field1 = models.TextField(blank=True)
    additional_field2 = models.TextField(blank=True)
    additional_field3 = models.TextField(blank=True)
    additional_field4 = models.TextField(blank=True)
    additional_field5 = models.TextField(blank=True)

    scheduled_start_date = models.DateField(null=True, blank=True)
    scheduled_time_slot = models.CharField(max_length=20, blank=True)


    nxt_chk_dt = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('started', 'started'),
        ('completed', 'completed'),
        ('cancelled', 'cancelled'),
        ('live', 'live'),
        ('whatsapp', 'whatsapp')
    ], default='pending')

    ref_field_1 = models.TextField()
    ref_field_2 = models.TextField()
    ref_field_3 = models.TextField()

    business_wrk_area_field = models.ForeignKey(Business_Works_Operation_Master, on_delete=models.CASCADE, null=True,
                                                blank=True, related_name='operationheadwrkarea')

    Completed_Wrk_Qty = models.DecimalField(max_digits=20, decimal_places=2, default=0.00,null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class OperationLog(models.Model):
    operation = models.ForeignKey(OperationHead, related_name='operationlog', on_delete=models.CASCADE)
    # question = models.ForeignKey(Question, on_delete=models.CASCADE,blank=True,null=True)
    operation_area =models.TextField()
    operation_note = models.TextField()
    business_wrk_area_field = models.ForeignKey(Business_Works_Operation_Master, on_delete=models.CASCADE, null=True,
                                                blank=True, related_name='oprwrkarea')
    status_log = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('started', 'started'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('live', 'live'),
        ('whatsapp', 'whatsapp')
    ], default='completed')

    completion_status_log = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('started', 'started'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled')
    ], default='completed')

    ref_field_1 = models.TextField()
    ref_field_2 = models.TextField()
    ref_field_3 = models.TextField()

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='operation_logs'
    )

    alternative_usr = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alternative_logs'
    )

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)




class PaymentMod(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name



class Payment(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE)
    # course = models.ForeignKey(Course, on_delete=models.CASCADE,null=True,blank=True)
    pay_invoice_num = models.CharField(max_length=255, unique=True)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2)
    balance = models.DecimalField(max_digits=10, decimal_places=2)
    operation_started = models.BooleanField(default=False)
    payment_date = models.DateTimeField(default=timezone.now)
    notes = models.TextField()
    business_area_field = models.ForeignKey(Business_Operational_Areas, on_delete=models.CASCADE, null=True, blank=True,
                                            related_name='paymentbusinessarea')
    nxt_chk_dt = models.DateTimeField(blank=True, null=True)
    pay_refno = models.TextField()
    pay_mod = models.TextField()
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('paid', 'paid'),
        ('partial_paid', 'partial_paid'),
        ('cancelled', 'Cancelled')
    ], default='pending')

    ref_field_1 = models.TextField()
    payment_stat= models.TextField()
    payment_mode = models.ForeignKey(PaymentMod, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='payments')
    doc_no = models.CharField(
        max_length=15,
        unique=True,
        blank=True,
        null=True,
        editable=False,
        verbose_name="Document Number"
    )
    transaction_reference = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Reference to linked CashBank transaction"
    )

    cash_bank = models.ForeignKey(
        'CashBank',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Cash/Bank Account"
    )


@receiver(pre_save, sender=Payment)
def generate_payment_doc_no(sender, instance, **kwargs):
    if not instance.doc_no:
        now = timezone.now()
        date_part = now.strftime('%d%m%y')  # DDMMYY format

        # Get the last document number for today
        last_payment = Payment.objects.filter(
            doc_no__startswith=f'RPT{date_part}'
        ).order_by('-doc_no').first()

        if last_payment:
            # Extract the sequence number and increment
            last_sequence = int(last_payment.doc_no[9:15])
            next_sequence = last_sequence + 1
        else:
            # First document of the day
            next_sequence = 1

        # Format with leading zeros (6 digits)
        sequence_str = f"{next_sequence:06d}"

        # Set the document number
        instance.doc_no = f"RPT{date_part}{sequence_str}"

class PaymentLog(models.Model):
    pay = models.ForeignKey(Payment, related_name='paylog', on_delete=models.CASCADE)
    # question = models.ForeignKey(Question, on_delete=models.CASCADE,blank=True,null=True)
    payment_area =models.TextField()
    payment_note = models.TextField()
    ref_field_1 = models.TextField()
    payment_stat = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class CustomerSupportHead(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, blank=True, null=True,
                             related_name='customer_support_heads')
    conducted_by = models.ForeignKey(User, on_delete=models.CASCADE,blank=True,null=True)
    support_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
    additional_field1 = models.TextField(blank=True)
    additional_field2 = models.TextField(blank=True)
    additional_field3 = models.TextField(blank=True)
    additional_field4 = models.TextField(blank=True)
    additional_field5 = models.TextField(blank=True)

    nxt_chk_dt = models.DateTimeField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('started', 'started'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled')
    ], default='pending')
    support_typ = models.CharField(max_length=20, choices=[
        ('warranty', 'warranty'),
        ('non_warranty', 'non warranty')
    ], default='warranty')
    business_wrk_area_field = models.ForeignKey(Business_Works_Operation_Master, on_delete=models.CASCADE, null=True,
                                                blank=True, related_name='supportheadwrkarea')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class CustomerSupportLog(models.Model):
    custsupport = models.ForeignKey(CustomerSupportHead, related_name='custsupportlog', on_delete=models.CASCADE)
    # question = models.ForeignKey(Question, on_delete=models.CASCADE,blank=True,null=True)
    support_area =models.TextField()
    business_wrk_area_field = models.ForeignKey(Business_Works_Operation_Master, on_delete=models.CASCADE, null=True,
                                                blank=True, related_name='supportwrkarea')
    support_note = models.TextField()
    status_log = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('started', 'started'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled')
    ], default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)





class hook_data_log(models.Model):
    mobile_number = models.TextField(blank=True)
    data_msg = models.TextField(blank=True)
    data_msg_typ = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


# In models.py - Add to user_login_details model
class user_login_details(models.Model):
    stf = models.ForeignKey(User, on_delete=models.CASCADE)
    leave_rsn = models.TextField()
    leave_type = models.TextField()
    leave_mod = models.TextField()
    stf_login_dt_time = models.DateTimeField(auto_now_add=True)

    # NEW ENHANCEMENT: Add logout tracking fields
    stf_logout_dt_time = models.DateTimeField(null=True, blank=True)
    login_status = models.CharField(
        max_length=20,
        choices=[
            ('logged_in', 'Logged In'),
            ('logged_out', 'Logged Out'),
            ('late_login', 'Late Login'),
            ('auto_logout', 'Auto Logged Out')
        ],
        default='logged_in'
    )
    session_duration = models.DurationField(null=True, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        # Calculate session duration if logout time is set
        if self.stf_logout_dt_time and self.stf_login_dt_time:
            self.session_duration = self.stf_logout_dt_time - self.stf_login_dt_time

        # Determine login status based on time
        if not self.pk:  # Only for new records
            login_time = self.stf_login_dt_time
            if login_time.hour > 9 or (login_time.hour == 9 and login_time.minute > 15):
                self.login_status = 'late_login'

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.stf.username} - {self.stf_login_dt_time.date()}"

    class Meta:
        verbose_name = "User Login Detail"
        verbose_name_plural = "User Login Details"
        ordering = ['-stf_login_dt_time']

class LeadCallLog(models.Model):
    lds = models.ForeignKey(Lead, on_delete=models.CASCADE)
    call_user = models.ForeignKey(User, on_delete=models.CASCADE)
    notes = models.TextField()
    insight_txt=models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    stat=models.TextField()

class Lead_GptHistory(models.Model):
    lds = models.ForeignKey(Lead, on_delete=models.CASCADE)
    call_user = models.ForeignKey(User, on_delete=models.CASCADE)
    prmopt_txt = models.TextField()
    response_txt=models.TextField()
    history_data= models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    stat=models.TextField()

class Business_AI_System(models.Model):
    system_config = models.TextField()

class Customer_GptHistory(models.Model):
    cust = models.ForeignKey(Customer, on_delete=models.CASCADE)
    prmopt_txt = models.TextField()
    response_txt=models.TextField()
    history_data= models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    stat=models.TextField()

class error_log(models.Model):
    error_location = models.TextField(null=True, blank=True)
    error_data = models.TextField(null=True, blank=True)
    created = models.DateField(auto_now_add=True)


class SummaryAccountGroup(models.Model):
    GROUP_TYPES = [
        ('balance_sheet', 'Balance Sheet'),
        ('profit_loss', 'Profit & Loss'),
        ('trial_balance', 'Trial Balance')
    ]

    BALANCE_SHEET_CATEGORIES = [
        ('asset', 'Asset'),
        ('liability', 'Liability'),
        ('equity', 'Equity')
    ]

    PROFIT_LOSS_CATEGORIES = [
        ('revenue', 'Revenue'),
        ('expense', 'Expense'),
        ('other_income', 'Other Income'),
        ('other_expense', 'Other Expense')
    ]

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    group_type = models.CharField(max_length=20, choices=GROUP_TYPES)
    category = models.CharField(max_length=20, blank=True, null=True)  # For BS/PL categorization
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'name']


    def get_category_display(self):
        if not self.category:
            return ""

        all_categories = dict(self.BALANCE_SHEET_CATEGORIES + self.PROFIT_LOSS_CATEGORIES)
        return all_categories.get(self.category, self.category)

    def __str__(self):
        return f"{self.code} - {self.name} ({self.get_group_type_display()})"


class AccountHeadSubs(models.Model):
    ACCOUNT_GROUP_CHOICES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
        ('asset', 'Asset'),
        ('liability', 'Liability'),
        ('equity', 'Equity'),
    ]
    accCode = models.CharField(max_length=20, unique=True)
    accShortCode = models.CharField(max_length=50, blank=True)
    accDisplayName = models.CharField(max_length=100)
    account_grp = models.CharField(max_length=50)  # income, expense, debit_note, credit_note
    summary_group = models.ForeignKey(
        SummaryAccountGroup,
        on_delete=models.PROTECT,
        related_name='account_heads',null=True,blank=True
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Account Head"
        verbose_name_plural = "Account Heads"
        ordering = ['accCode']

    def __str__(self):
        return f"{self.accCode} - {self.accDisplayName}"
class Department(models.Model):
    depCode = models.TextField(blank=True,null=True)
    depName = models.TextField(blank=True,null=True)
    depDesc = models.TextField(blank=True,null=True)
    # account_grp=models.TextField(blank=True) #the trans_type,income,expense,debit_note,creadit_note

class CashBank(models.Model):
    STATUS_CHOICES = [('new', 'New Lead'),
                      ('regular', 'regular')
                      ]

    TYPE_CHOICES = [
        ('cash', 'Cash'),
        ('bank', 'Bank'),
    ]

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='cash')  # ⭐⭐⭐ ADD THIS FIELD

    description = models.TextField(blank=True)

    account_head = models.ForeignKey(
        'AccountHeadSubs',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cash_bank_accounts'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Supplier(models.Model):
    STATUS_CHOICES = [('new', 'New Lead'),
                      ('regular', 'regular')
                      ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    name = models.CharField(max_length=100)
    phone1 = models.CharField(max_length=15)
    phone2 = models.CharField(max_length=15)
    phone3 = models.CharField(max_length=15)
    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name



class Business_Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('income', 'Income'),
        ('expense', 'Expense'),
        ('debit_note', 'Debit Note'),
        ('credit_note', 'Credit Note'),
        ('contra', 'Contra'),
        ('other', 'other'),
    ]

    doc_no = models.CharField(max_length=20, unique=True, editable=False)  # Changed from 12 to 20
    doc_type = models.CharField(max_length=2, editable=False)
    doc_sequence = models.PositiveIntegerField(default=0, editable=False)

    trans_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    narration = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at = models.DateTimeField(default=timezone.now)
    created_at_system = models.DateTimeField(auto_now_add=True)

    # Account references with proper foreign keys
    from_account_cashbank = models.ForeignKey(
        'CashBank', on_delete=models.PROTECT,
        null=True, blank=True, related_name='from_transactions'
    )
    from_account_supplier = models.ForeignKey(
        'Supplier', on_delete=models.PROTECT,
        null=True, blank=True, related_name='from_transactions'
    )
    from_account_customer = models.ForeignKey(
        'Customer', on_delete=models.PROTECT,
        null=True, blank=True, related_name='from_transactions'
    )

    to_account_cashbank = models.ForeignKey(
        'CashBank', on_delete=models.PROTECT,
        null=True, blank=True, related_name='to_transactions'
    )
    to_account_supplier = models.ForeignKey(
        'Supplier', on_delete=models.PROTECT,
        null=True, blank=True, related_name='to_transactions'
    )
    to_account_customer = models.ForeignKey(
        'Customer', on_delete=models.PROTECT,
        null=True, blank=True, related_name='to_transactions'
    )

    from_account_profile = models.ForeignKey(
        'Profile', on_delete=models.PROTECT,
        null=True, blank=True, related_name='from_transactions_profile'
    )
    to_account_profile = models.ForeignKey(
        'Profile', on_delete=models.PROTECT,
        null=True, blank=True, related_name='to_transactions_profile'
    )

    account_group = models.ForeignKey(
        'AccountHeadSubs', on_delete=models.PROTECT,
        null=True, blank=True
    )

    department = models.ForeignKey(
        'Department', on_delete=models.PROTECT,
        null=True, blank=True
    )

    # Text fields for display (denormalized from related objects)
    payment_mod = models.CharField(max_length=255, editable=False,blank=True,null=True)
    from_account_text = models.CharField(max_length=255, editable=False)
    to_account_text = models.CharField(max_length=255, editable=False)
    account_group_text = models.CharField(max_length=255, editable=False)
    bill_discount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    paid_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        verbose_name="Paid Amount"
    )

    invoice_num = models.TextField(blank=True,null=True)


    @property
    def bill_balance(self):
        return self.total_amount - self.paid_amount
    def save(self, *args, **kwargs):
        # Update total amount with bill discount
        if self.pk:  # Only for existing transactions
            items_total = sum(item.amount for item in self.items.all())
            self.total_amount = items_total - self.bill_discount
        super().save(*args, **kwargs)

    def get_print_context(self):
        """Returns context data for printing"""
        return {
            'transaction': self,
            'items': self.items.all(),
            'title': f"Transaction {self.doc_no}"
        }

    def get_print_url(self):
        """Returns URL for print preview"""
        return reverse('transaction_print', args=[self.pk])

    def get_pdf_url(self):
        """Returns URL for PDF download"""
        return reverse('transaction_pdf', args=[self.pk])

    def generate_pdf(self):
        """Generates PDF content (used by the view)"""
        html_string = render_to_string('transactions/print_template.html', self.get_print_context())
        pdf = BytesIO()
        pisa.CreatePDF(html_string, dest=pdf, encoding='UTF-8')
        return pdf.getvalue()

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Transaction"
        verbose_name_plural = "Transactions"

    def save(self, *args, **kwargs):
        # Update text fields from related objects before saving
        if self.from_account_cashbank:
            self.from_account_text = f"Cash/Bank: {self.from_account_cashbank.name}"
        elif self.from_account_supplier:
            self.from_account_text = f"Supplier: {self.from_account_supplier.name}"
        elif self.from_account_customer:
            self.from_account_text = f"Customer: {self.from_account_customer.name}"
        elif self.from_account_profile:
            self.from_account_text = f"User: {self.from_account_profile.user.first_name} ({self.from_account_profile.user.username})"


        if self.to_account_cashbank:
            self.to_account_text = f"Cash/Bank: {self.to_account_cashbank.name}"
        elif self.to_account_supplier:
            self.to_account_text = f"Supplier: {self.to_account_supplier.name}"
        elif self.to_account_customer:
            self.to_account_text = f"Customer: {self.to_account_customer.name}"
        elif self.to_account_profile:
            self.to_account_text = f"User: {self.to_account_profile.user.first_name} ({self.to_account_profile.user.username})"


        if self.account_group:
            self.account_group_text = self.account_group.accDisplayName

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.doc_no} - {self.get_trans_type_display()} - {self.total_amount}"


@receiver(pre_save, sender=Business_Transaction)
def generate_document_number(sender, instance, **kwargs):
    if not instance.doc_no:
        # Get current date components
        if not instance.doc_no:
            # Get current date components
            now = timezone.now()
            month = now.strftime('%m')
            day = now.strftime('%d')
            year_short = now.strftime('%y')

            # Get transaction type prefix (first 2 letters)
            type_prefix = instance.trans_type[:2].upper()

            # Get next sequence number
            last_trans = Business_Transaction.objects.filter(
                doc_type=type_prefix,
                created_at__year=now.year,
                created_at__month=now.month,
                created_at__day=now.day
            ).order_by('-doc_sequence').first()

            next_sequence = (last_trans.doc_sequence + 1) if last_trans else 1

            # Format sequence with leading zeros (5 digits)
            sequence_str = f"{next_sequence:05d}"

            # Set document fields (format: TTDDMMYYXXXXX)
            instance.doc_type = type_prefix
            instance.doc_sequence = next_sequence
            instance.doc_no = f"{type_prefix}{day}{month}{year_short}{sequence_str}"

class Business_Transaction_Details(models.Model):
    transaction = models.ForeignKey(Business_Transaction, related_name='items', on_delete=models.CASCADE)
    item_name = models.CharField(max_length=255)
    item_category = models.CharField(max_length=100, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    amount = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

    class Meta:
        verbose_name = "Transaction Item"
        verbose_name_plural = "Transaction Items"

    def save(self, *args, **kwargs):
        self.amount = (self.quantity * self.price) - self.discount
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.item_name} - {self.amount}"


class FacebookLead(models.Model):
    lead_id = models.CharField(max_length=100, unique=True)
    ad_id = models.CharField(max_length=100, blank=True, null=True)  # New field for ad ID
    created_time = models.DateTimeField()
    form_id = models.CharField(max_length=100)
    full_data = models.JSONField()

    # Extracted fields
    mobile_number = models.CharField(max_length=20, blank=True, null=True)
    service_name = models.CharField(max_length=100, blank=True, null=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_time']
        verbose_name = 'Facebook Lead'
        verbose_name_plural = 'Facebook Leads'

    def __str__(self):
        return f"Lead {self.lead_id} (Ad: {self.ad_id})"


class LeadFetchLog(models.Model):
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    leads_fetched = models.PositiveIntegerField()
    duration_seconds = models.FloatField()
    status = models.CharField(max_length=20, choices=[
        ('success', 'Success'),
        ('partial', 'Partial Success'),
        ('failed', 'Failed')
    ])
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Lead Fetch Log'
        verbose_name_plural = 'Lead Fetch Logs'

    def __str__(self):
        return f"Fetch at {self.created_at} ({self.status})"


class TaxSlabHeader(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    valid_from = models.DateField()
    valid_to = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.valid_from} to {self.valid_to or 'Present'})"

    class Meta:
        ordering = ['-valid_from']
        verbose_name = "Tax Slab Header"
        verbose_name_plural = "Tax Slab Headers"

    def is_active(self):
        today = timezone.now().date()
        return (
            self.status == 'active' and
            self.valid_from <= today and
            (self.valid_to is None or self.valid_to >= today)
        )


class TaxSlab(models.Model):
    TAX_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]

    header = models.ForeignKey(
        TaxSlabHeader,
        on_delete=models.CASCADE,
        related_name='slabs'
    )
    name = models.CharField(max_length=100)
    tax_type = models.CharField(max_length=10, choices=TAX_TYPE_CHOICES)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    priority = models.PositiveSmallIntegerField(
        default=0,
        help_text="Higher priority gets applied first"
    )
    operational_areas = models.ManyToManyField(
        'Business_Operational_Areas',
        related_name='tax_slabs',
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.get_tax_type_display()}: {self.value})"

    class Meta:
        ordering = ['-priority', 'name']
        verbose_name = "Tax Slab"
        verbose_name_plural = "Tax Slabs"


class AptiboBusinessAddressBook(PreventDeletionMixin, models.Model):
    name = models.CharField(max_length=255)
    mobile = models.CharField(max_length=20)
    address = models.TextField(blank=True, null=True)
    gst = models.CharField(max_length=50, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    isCustomer = models.BooleanField(default=False)
    isSupplier = models.BooleanField(default=False)
    isEmployee = models.BooleanField(default=False)
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.CASCADE,
        related_name='address_books'
    )
    pic = models.ImageField(upload_to='addressbook_pics/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Address Book"
        verbose_name_plural = "Address Book"
        unique_together = ['mobile', 'aptibo_business']

    def __str__(self):
        return f"{self.name} - {self.mobile}"

class AddressBook_AptiboUser_Link(models.Model):
    """
    Links AptiboBusinessAddressBook (customers) with AptiboBusinessUser
    """
    address_book = models.ForeignKey(
        'AptiboBusinessAddressBook',
        on_delete=models.CASCADE,
        related_name='user_links',
        limit_choices_to={'isCustomer': True}
    )
    aptibo_business_user = models.ForeignKey(
        'AptiboBusinessUser',
        on_delete=models.CASCADE,
        related_name='address_book_links'
    )
    assigned_date = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Address Book User Link"
        verbose_name_plural = "Address Book User Links"
        unique_together = ['address_book', 'aptibo_business_user']
        ordering = ['-assigned_date']

    def __str__(self):
        return f"{self.address_book.name} - {self.aptibo_business_user.customer.name}"

    def clean(self):
        # Ensure address book belongs to the same business as the user
        if (self.address_book.aptibo_business !=
            self.aptibo_business_user.business):
            raise ValidationError("Address book and user must belong to the same business")



# Update CashBankTransHeader to include address_party
class CashBankTransHeader(models.Model):
    TRANSACTION_TYPES = [
        ('inc', 'Income'),
        ('exp', 'Expense'),
        ('rpy','repayment'),
        ('cap', 'Capital'),
        ('lon', 'Loan'),
        ('len', 'Lending'),
        ('dep', 'Deposit(+)'),
        ('wit', 'Withdrawal'),
        ('adj', 'Adjustment(-)'),
        ('tra', 'Transfer'),
        ('opn','Opening'),
        ('prt', 'Purchase Return'),
        ('srt', 'Sale Return')

    ]

    doc_num = models.CharField(max_length=20, unique=True, editable=False)
    trans_date = models.DateField(default=timezone.now)
    trans_type = models.CharField(max_length=3, choices=TRANSACTION_TYPES)
    cash_bank = models.ForeignKey(CashBank, on_delete=models.PROTECT)

    is_taxable = models.BooleanField(
        default=False,
        blank=True,
        null=True,
        verbose_name="Is Taxable"
    )

    is_tax_inclusive = models.BooleanField(
        default=False,
        verbose_name="Tax Inclusive",
        help_text="If checked, tax is included in the total amount"
    )


    tax_slab_header = models.ForeignKey(
        TaxSlabHeader,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Tax Slab Header"
    )

    # Party fields (only one should be set)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, null=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True)
    party_text = models.CharField(max_length=255, blank=True, null=True)

    # NEW FIELD: Address Book Party
    address_party = models.ForeignKey(
        AptiboBusinessAddressBook,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="Address Book Party"
    )

    account_subgroup = models.CharField(max_length=255, blank=True, null=True)
    account_group = models.ForeignKey(AccountHeadSubs, on_delete=models.PROTECT, null=True, blank=True)
    narration = models.TextField(blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    bal_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='created_trans')
    payment_reference = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Reference to linked CashBank transaction")

    department = models.ForeignKey(
        'Department',
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cashbankhead_aptibo'
    )

    class Meta:
        ordering = ['-trans_date', '-created_at']
        verbose_name = "Cash/Bank Transaction"
        verbose_name_plural = "Cash/Bank Transactions"

    def __str__(self):
        return f"{self.doc_num} - {self.get_trans_type_display()} - {self.total_amount}"

    def get_party_display(self):
        if self.supplier:
            return f"Supplier: {self.supplier.name}"
        elif self.customer:
            return f"Customer: {self.customer.name}"
        elif self.user:
            return f"User: {self.user.username} # {self.user.first_name} "
        elif self.address_party:
            return f" {self.address_party.name}"
        return self.party_text or "N/A"

    def save(self, *args, **kwargs):
        if not self.account_subgroup or self.account_subgroup in ('', '-'):
            if self.trans_type == 'inc':
                self.account_subgroup = 'Service Income'
            elif self.trans_type == 'exp':
                self.account_subgroup = 'Other Expense'

        if not self.doc_num:
            now = timezone.now()
            date_part = now.strftime('%d%m%y')
            type_prefix = self.trans_type.upper()

            # Get last sequence for this type and date
            last_trans = CashBankTransHeader.objects.filter(
                doc_num__startswith=f"{type_prefix}{date_part}"
            ).order_by('-doc_num').first()

            if last_trans:
                last_seq = int(last_trans.doc_num[9:15])
                new_seq = last_seq + 1
            else:
                new_seq = 1

            self.doc_num = f"{type_prefix}{date_part}{new_seq:06d}"

        if self._state.adding or 'paid_amount' in kwargs.get('update_fields', []):
            if self.paid_amount == 0 and self.total_amount > 0:
                # For new transactions, set paid_amount equal to total_amount
                self.paid_amount = self.total_amount

            # Always calculate balance
            self.bal_amount = self.total_amount - self.paid_amount

        super().save(*args, **kwargs)


class CashBankTransDetail(models.Model):
    header = models.ForeignKey(CashBankTransHeader, related_name='items', on_delete=models.CASCADE)
    item_name = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    amount = models.DecimalField(max_digits=10, decimal_places=2, editable=False)

    class Meta:
        verbose_name = "Transaction Item"
        verbose_name_plural = "Transaction Items"

    def save(self, *args, **kwargs):
        # Calculate item amount first
        self.amount = self.quantity * self.price
        super().save(*args, **kwargs)

        # Update header total
        header = self.header
        header.total_amount = sum(item.amount for item in header.items.all())

        # For NEW transactions only: if paid_amount is 0, set it to total_amount
        if header.paid_amount == 0:
            header.paid_amount = header.total_amount

        # Always calculate balance
        header.bal_amount = header.total_amount - header.paid_amount

        header.save()

    def __str__(self):
        return f"{self.item_name} - {self.amount}"

class TaxDetails(models.Model):
    """
    Stores tax details for taxable transactions
    """
    transaction_header = models.ForeignKey(
        CashBankTransHeader,
        on_delete=models.CASCADE,
        related_name='tax_details',
        verbose_name="Transaction Header Reference"
    )
    tax_header = models.ForeignKey(
        TaxSlabHeader,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Tax Header Reference"
    )
    tax_item = models.CharField(
        max_length=255,
        verbose_name="Tax Item"
    )
    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Tax Amount"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Tax Detail"
        verbose_name_plural = "Tax Details"
        ordering = ['-created_at']

    def __str__(self):
        return f"Tax for {self.transaction_header.doc_num} - {self.tax_item}: {self.tax_amount}"

# Add to models.py
class CreditDebitNote(models.Model):
    NOTE_TYPES = [
        ('credit', 'Credit Note'),
        ('debit', 'Debit Note'),
    ]

    transaction = models.ForeignKey(
        CashBankTransHeader,
        on_delete=models.CASCADE,
        related_name='notes'
    )
    note_type = models.CharField(max_length=10, choices=NOTE_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)

    # NEW FIELDS
    last_updated = models.DateTimeField(auto_now=True)
    next_chk_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_note_type_display()} for {self.transaction.doc_num} - {self.amount}"

    def save(self, *args, **kwargs):
        # Set next_chk_date to created_at date if not provided
        if not self.next_chk_date and self._state.adding:
            self.next_chk_date = timezone.now().date()
        super().save(*args, **kwargs)


class CreditDebitAdjustHistory(models.Model):
    credit_debit_note = models.ForeignKey(
        CreditDebitNote,
        on_delete=models.CASCADE,
        related_name='adjustment_history'
    )
    adjustment_transaction = models.ForeignKey(
        CashBankTransHeader,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='adjusted_notes'
    )
    adjusted_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    adjustment_date = models.DateTimeField(
        null=True,
        blank=True
    )
    adjusted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-adjustment_date', '-created_at']
        verbose_name = "Credit/Debit Adjustment History"
        verbose_name_plural = "Credit/Debit Adjustment Histories"

    def __str__(self):
        return f"Adjustment for {self.credit_debit_note} - {self.adjusted_amount}"

class AddressBook_Billings(models.Model):
    """
    Table to track billings for AptiboBusinessAddressBook
    """
    address_book = models.ForeignKey(
        AptiboBusinessAddressBook,
        on_delete=models.CASCADE,
        related_name='billings'
    )
    operational_area = models.ForeignKey(
        Business_Operational_Areas,
        on_delete=models.CASCADE,
        related_name='address_book_billings'
    )
    cashbank_trans_header = models.ForeignKey(
        CashBankTransHeader,
        on_delete=models.CASCADE,  # Changed to CASCADE for automatic deletion
        related_name='address_book_billings'
    )
    credit_debit_note = models.ForeignKey(
        CreditDebitNote,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='address_book_billings'
    )
    original_amount = models.DecimalField(max_digits=12, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    final_amount = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField()
    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Address Book Billing"
        verbose_name_plural = "Address Book Billings"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.address_book.name} - {self.operational_area.Name} - {self.final_amount}"


class CustomerFeedbackCategory(models.Model):
    """
    Master table to store different types of feedback categories
    """
    FEEDBACK_TYPES = [
        ('price', 'Price Related'),
        ('experience', 'Customer Experience'),
        ('branding', 'Brand Awareness'),
        ('service', 'Service Related'),
        ('competition', 'Competition Related'),
        ('suggestion', 'Customer Suggestion'),
    ]

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    feedback_type = models.CharField(max_length=20, choices=FEEDBACK_TYPES)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Feedback Category"
        verbose_name_plural = "Feedback Categories"
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class LeadFeedback(models.Model):
    """
    Table to store feedback items linked to leads and call logs
    """
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    lead = models.ForeignKey(
        Lead,
        on_delete=models.CASCADE,
        related_name='feedbacks',
        null=True,
        blank=True
    )
    call_log = models.ForeignKey(
        LeadCallLog,
        on_delete=models.SET_NULL,
        related_name='feedbacks',
        null=True,
        blank=True
    )
    feedback_category = models.ForeignKey(
        CustomerFeedbackCategory,
        on_delete=models.PROTECT,
        related_name='lead_feedbacks'
    )
    notes = models.TextField(blank=True)
    severity = models.CharField(
        max_length=20,
        choices=SEVERITY_CHOICES,
        default='medium'
    )
    is_resolved = models.BooleanField(default=False)
    resolved_notes = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_feedbacks'
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='created_feedbacks'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Lead Feedback"
        verbose_name_plural = "Lead Feedbacks"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.lead.name if self.lead else 'No Lead'} - {self.feedback_category.name}"

#
# @receiver(post_save, sender=Lead)
# def create_addressbook_from_lead(sender, instance, created, **kwargs):
#     if created and instance.aptibo_business and instance.mobile:
#         # Get or create address book entry for lead
#         AptiboBusinessAddressBook.objects.get_or_create(
#             mobile=instance.mobile,
#             aptibo_business=instance.aptibo_business,
#             defaults={
#                 'name': instance.name,  # Use lead's name
#                 'address': instance.address if hasattr(instance, 'address') and instance.address else '',
#                 'isCustomer': True,
#                 'email': instance.email if hasattr(instance, 'email') and instance.email else '',
#             }
#         )
@receiver(post_save, sender=Lead)
def create_addressbook_from_lead(sender, instance, created, **kwargs):
    if created and instance.aptibo_business and instance.mobile:
        try:
            # Get or create address book entry for lead
            address_book, address_created = AptiboBusinessAddressBook.objects.get_or_create(
                mobile=instance.mobile,
                aptibo_business=instance.aptibo_business,
                defaults={
                    'name': instance.name,  # Use lead's name
                    'address': instance.lead_contact_address if instance.lead_contact_address else '',
                    'isCustomer': True,
                    'email': instance.lead_contact_email if instance.lead_contact_email else '',
                }
            )

            # If address book was created or found, try to create the user link
            if address_book and instance.created_by:
                try:
                    # Find the AptiboBusinessUser for the lead creator
                    # Match by phone number: aptibobusinessuser.customer.phone1 = user.profile.phone
                    user_profile = getattr(instance.created_by, 'profile', None)
                    if user_profile and user_profile.phone:
                        # Find AptiboBusinessUser with same phone number and same business
                        aptibo_business_user = AptiboBusinessUser.objects.filter(
                            customer__phone1=user_profile.phone,
                            business=instance.aptibo_business
                        ).first()

                        if aptibo_business_user:
                            # Create or update the link
                            AddressBook_AptiboUser_Link.objects.get_or_create(
                                address_book=address_book,
                                aptibo_business_user=aptibo_business_user,
                                defaults={
                                    'notes': f'Auto-linked from lead creation by {instance.created_by.username}'
                                }
                            )

                except AptiboBusinessUser.DoesNotExist:
                    # Silently continue if no matching business user found
                    pass
                except Exception as e:
                    # Log the error but don't break the lead creation
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.warning(f"Failed to create AddressBook_AptiboUser_Link for lead {instance.id}: {str(e)}")

        except Exception as e:
            # Log the error but don't break the lead creation
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to create address book for lead {instance.id}: {str(e)}")

@receiver(post_save, sender=AptiboBusinessUser)
def create_addressbook_from_business_user(sender, instance, created, **kwargs):
    if created and instance.business and instance.customer:
        # Get or create address book entry for business user
        AptiboBusinessAddressBook.objects.get_or_create(
            mobile=instance.customer.phone1,
            aptibo_business=instance.business,
            defaults={
                'name': instance.customer.name,
                'isEmployee': True,
                'email': instance.customer.email if hasattr(instance.customer, 'email') else '',
            }
        )




# Here the referral Management system starts working  ## this is indipendant and do not connects with aptibot models...

class ReferralProgram(models.Model):
    CURRENCY_CHOICES = [
        ('INR', 'Indian Rupee'),
        ('USD', 'US Dollar'),
    ]

    program_code = models.CharField(max_length=20, unique=True)
    program_name = models.CharField(max_length=100)
    business_id = models.CharField(max_length=50)
    base_cost = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='INR')
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.program_code} - {self.program_name}"


class ReferralHeader(models.Model):
    objects = None
    PAYMENT_METHOD_CHOICES = [
        ('GPay', 'Google Pay'),
        ('PhonePe', 'PhonePe'),
        ('Bank', 'Bank Transfer'),
        ('Cash', 'Cash'),
        ('Other', 'Other'),
    ]
    referral_code = models.CharField(max_length=20, unique=True, blank=True)

    phone = models.CharField(max_length=15, unique=True)
    name = models.CharField(max_length=100)
    address = models.TextField(blank=True)
    bank_account_details = models.TextField(blank=True)
    preferred_payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    total_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_eligible = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    business_id = models.CharField(max_length=50)
    owner_name = models.CharField(max_length=100, blank=True)
    owner_phone = models.CharField(max_length=15, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('phone', 'business_id')

    def total_leads_created(self):
        return self.created_leads.count()

    def total_interests_generated(self):
        return self.created_leads.aggregate(total=Sum('interest_count'))['total'] or 0

    def save(self, *args, **kwargs):
        if not self.referral_code:
            # Generate 8-character unambiguous code
            chars = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ'
            self.referral_code = get_random_string(8, chars)
            while ReferralHeader.objects.filter(referral_code=self.referral_code).exists():
                self.referral_code = get_random_string(8, chars)
        super().save(*args, **kwargs)

    def get_short_referral_url(self, request=None):
        domain = getattr(settings, 'SHORT_DOMAIN', 'aptibo.com')
        scheme = 'https' if request and request.is_secure() else 'http'
        return f"{scheme}://{domain}/bc/r/{self.referral_code}"

class ReferralPayment(models.Model):
    PAYMENT_MODE_CHOICES = [
        ('GPay', 'Google Pay'),
        ('PhonePe', 'PhonePe'),
        ('Bank', 'Bank Transfer'),
        ('Cash', 'Cash'),
        ('Other', 'Other'),
    ]

    referral_header = models.ForeignKey(ReferralHeader, on_delete=models.CASCADE, related_name='payments')
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    referral_program = models.ForeignKey(ReferralProgram, on_delete=models.SET_NULL, null=True, blank=True)
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_MODE_CHOICES)
    payment_date = models.DateField()
    reference_no = models.CharField(max_length=50)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment {self.reference_no} - {self.amount_paid}"


class ReferralProgramAssignment(models.Model):
    CREATION_MODE_CHOICES = [
        ('Manual', 'Manual Entry'),
        ('Auto', 'Automatic Assignment'),
    ]

    referral_program = models.ForeignKey(ReferralProgram, on_delete=models.CASCADE)
    referral_header = models.ForeignKey(ReferralHeader, on_delete=models.CASCADE, related_name='program_assignments')
    eligible_amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    creation_mode = models.CharField(max_length=20, choices=CREATION_MODE_CHOICES, default='Manual')
    creation_reference_id = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return f"{self.referral_program} for {self.referral_header}"



class ReferPageHeader(models.Model):
    businessid = models.CharField(max_length=20)
    short_name = models.CharField(max_length=50, blank=True)  # New field


    media_content = models.FileField(upload_to='referral_media/', blank=True, null=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # New fields
    lead_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lead_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lead_terms = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Referral Page Header"
        verbose_name_plural = "Referral Page Headers"

    def __str__(self):
        return f"Referral Content - {self.businessid}"

class BusinessConfigLog(models.Model):
    ACTION_CHOICES = [
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    model_name = models.CharField(max_length=50)
    record_id = models.CharField(max_length=20)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    field_name = models.CharField(max_length=50, blank=True)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    lead_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lead_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lead_terms = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    commission_stage = models.BooleanField(default=False, verbose_name="Ready for commission payment")

    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Configuration Log"
        verbose_name_plural = "Configuration Logs"

    def __str__(self):
        return f"{self.user} {self.action}d {self.model_name} at {self.timestamp}"


class PageLead(models.Model):
    business = models.ForeignKey(
        'BusinessConfigure',
        on_delete=models.CASCADE,
        related_name='page_leads'
    )
    referrer = models.ForeignKey(
        'ReferralHeader',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='referred_leads'
    )
    created_by_referrer = models.ForeignKey(
        'ReferralHeader',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_leads',
        editable=False
    )
    whatsapp_number = models.CharField(max_length=15)
    name = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Financial fields
    lead_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lead_commission = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lead_terms = models.TextField(blank=True)

    # Status fields
    is_active = models.BooleanField(default=True)
    commission_stage = models.BooleanField(
        default=False,
        verbose_name="Ready for commission payment"
    )
    interest_count = models.PositiveIntegerField(
        default=1,
        verbose_name="Number of interests"
    )

    class Meta:
        verbose_name = "Page Lead"
        verbose_name_plural = "Page Leads"
        ordering = ['-created_at']
        unique_together = ('business', 'whatsapp_number')

    def __str__(self):
        referrer_name = self.referrer.name if self.referrer else "Direct"
        created_by = self.created_by_referrer.name if self.created_by_referrer else "System"
        return (
            f"Lead #{self.id}: {self.whatsapp_number} "
            f"(Ref: {referrer_name}, "
            f"Created By: {created_by}, "
            f"Interests: {self.interest_count})"
        )

    def save(self, *args, **kwargs):
        # Ensure created_by_referrer is set on first save if referrer exists
        if not self.pk and self.referrer and not self.created_by_referrer:
            self.created_by_referrer = self.referrer
        super().save(*args, **kwargs)

class ServiceCostBreakdown(models.Model):
    service = models.ForeignKey(
        Business_Operational_Areas,
        on_delete=models.CASCADE,
        related_name='cost_breakdowns'
    )
    item_name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    amount = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.amount = self.quantity * self.unit_price
        super().save(*args, **kwargs)
        # Update parent service cost
        self.service.Cost = self.service.cost_breakdowns.aggregate(
            total=Sum('amount')
        )['total'] or 0
        self.service.save()

    def __str__(self):
        return f"{self.item_name} - {self.amount}"


class PaymentItem(models.Model):
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Payment Item"
        verbose_name_plural = "Payment Items"
        ordering = ['name']

User = get_user_model()



class Message(models.Model):
    MESSAGE_TYPES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('document', 'Document'),
        ('location', 'Location'),
        ('contact', 'Contact'),
        ('sticker', 'Sticker'),
        ('unknown', 'Unknown'),
    ]

    DIRECTION_CHOICES = [
        ('inbound', 'Inbound'),
        ('outbound', 'Outbound'),
    ]

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE,null=True,blank=True, related_name='messages')
    message_id = models.CharField(max_length=255, unique=True)
    message_type = models.CharField(max_length=30, choices=MESSAGE_TYPES)
    direction = models.CharField(max_length=8, choices=DIRECTION_CHOICES)
    text = models.TextField(blank=True, null=True)
    media_id = models.URLField(blank=True, null=True)
    media_url = models.URLField(blank=True, null=True)
    media_file = models.FileField(upload_to='whatsapp_media/', blank=True, null=True)
    timestamp = models.DateTimeField()
    status = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='messages')
    fromId=models.TextField(blank=True, null=True)
    rcvd_msg_file_nm=models.TextField(blank=True, null=True)
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='message_aptibo_community'
    )
    def __str__(self):
        return f"{self.customer.phone1} - {self.get_message_type_display()} - {self.timestamp}"

    class Meta:
        ordering = ['timestamp']

    # models.py (add to Message model)
    def save(self, *args, **kwargs):
        # If we have a media_url but no media_file, download it
        if self.media_url and not self.media_file:
            try:
                from urllib.request import urlretrieve
                import os
                from django.core.files import File

                # Download the file
                result = urlretrieve(self.media_url)

                # Get filename from URL or generate one
                filename = os.path.basename(self.media_url.split('?')[0]) or f"media_{self.message_id}"

                # Save to media_file field
                with open(result[0], 'rb') as f:
                    self.media_file.save(filename, File(f))

                # Clean up temp file
                os.unlink(result[0])

            except Exception as e:
                print(f"Failed to download media: {str(e)}")

        super().save(*args, **kwargs)


# models.py
class SystemDeletionLog(models.Model):
    deleted_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deletion_logs'
    )
    deleted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='performed_deletions'
    )
    deletion_time = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('partial', 'Partial Success')
    ])
    message = models.TextField()
    reassigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reassignment_logs'
    )
    affected_tables = models.JSONField(default=dict)

    class Meta:
        ordering = ['-deletion_time']
        verbose_name = "Deletion Log"
        verbose_name_plural = "Deletion Logs"

    def __str__(self):
        return f"Deletion of {self.deleted_user} by {self.deleted_by} at {self.deletion_time}"


# Add to models.py
class HRSettings(models.Model):
    PAYMENT_TYPES = [
        ('monthly', 'Monthly Salary'),
        ('hourly', 'Hourly Wage'),
        ('daily', 'Daily Wage'),
        ('commission', 'Commission Based'),
    ]

    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE,
        related_name='hr_settings'
    )
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPES)
    monthly_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    notes = models.TextField(blank=True)

    # For commission-based
    commission_terms = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"HR Settings for {self.profile.user.username}"


class SalaryComponent(models.Model):
    hr_settings = models.ForeignKey(
        HRSettings,
        on_delete=models.CASCADE,
        related_name='salary_components'
    )
    name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    is_addition = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name}: {'+' if self.is_addition else '-'}{self.amount}"


class WorkRate(models.Model):
    hr_settings = models.ForeignKey(
        HRSettings,
        on_delete=models.CASCADE,
        related_name='work_rates'
    )
    work_operation = models.ForeignKey(
        Business_Works_Operation_Master,
        on_delete=models.CASCADE
    )
    rate = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ('hr_settings', 'work_operation')

    def __str__(self):
        return f"{self.work_operation.Name} @ {self.rate}"


class ProfileQuality(models.Model):
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='qualities'
    )
    quality = models.CharField(max_length=255)

    def __str__(self):
        return self.quality


class Target(models.Model):
    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='targets'
    )
    name = models.CharField(max_length=255)
    value = models.CharField(max_length=100)
    deadline = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.value})"

class PayrollItemAccountLinks(models.Model):
    """
    Table to link payroll items with accounts and departments
    """
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=255)
    department = models.ForeignKey(
        'Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Department"
    )
    account_sub_group = models.CharField(
        max_length=255,
        verbose_name="Account Sub Group"
    )
    work_default = models.ForeignKey(
        'Business_Works_Operation_Master',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Work Default"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    is_work_auto_link = models.BooleanField(default=False)


    class Meta:
        verbose_name = "Payroll Item Account Link"
        verbose_name_plural = "Payroll Item Account Links"
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"

class Payroll(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='payrolls')
    month = models.PositiveSmallIntegerField()  # 1-12
    year = models.PositiveSmallIntegerField()
    base_salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    work_earnings = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    additional_earnings = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        unique_together = ('profile', 'month', 'year')
        ordering = ['-year', '-month']

    def __str__(self):
        return f"Payroll for {self.profile.user.get_full_name()} - {self.month}/{self.year}"

    def delete(self, *args, **kwargs):
        # Add any pre-deletion logic here if needed
        super().delete(*args, **kwargs)

class PayrollItem(models.Model):
    payroll = models.ForeignKey(Payroll, on_delete=models.CASCADE, related_name='items')
    name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_addition = models.BooleanField(default=True)
    notes = models.TextField(blank=True)
    # NEW: Reference to PayrollItemAccountLinks (optional)
    account_link = models.ForeignKey(
        PayrollItemAccountLinks,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payroll_items'
    )
    def __str__(self):
        return f"{self.name} ({'+' if self.is_addition else '-'}{self.amount})"


# PG APP DB STRUCTURE STARTS HERE,
# THE Payment gateway app should be separat model struction which may be linked with Lead / Customer table.
# And this is not mandatory also.
########  PAYMENT GATEWAY AND PAYMENT PLAN MANAGMENT TABLES  STARTS HERE ######
class PaymentPlan(models.Model):
    """Predefined payment amounts/plans"""
    PAYMENT_PERIOD_CHOICES = [
        ('one_time', 'One Time'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('half_yearly', 'Half Yearly'),
        ('yearly', 'Yearly'),
        ('three_year', '3 Year'),
        ('pay_as_you_go', 'Pay As You go'),
    ]
    name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True)

    # Add the new payment_period field
    payment_period = models.CharField(
        max_length=20,
        choices=PAYMENT_PERIOD_CHOICES,
        default='yearly',  # Default value as requested
        blank=True,  # Not mandatory
        null=True,  # Not mandatory
        verbose_name="Payment Period"
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Income account link (commented for future accounting integration)
    # income_account = models.ForeignKey(
    #     'AccountHeadSubs',
    #     on_delete=models.PROTECT,
    #     related_name='payment_plans',
    #     limit_choices_to={'account_grp': 'income'}
    # )

    is_custom_proposal = models.BooleanField(
        default=False,
        verbose_name="Is Custom Proposal",
        help_text="Whether this plan is a custom proposal for specific businesses"
    )

    class Meta:
        ordering = ['amount']
        verbose_name = "Payment Plan"
        verbose_name_plural = "Payment Plans"

    def __str__(self):
        return f"{self.name} - {self.amount}"
class PaymentGatewayConfig(models.Model):
    """Configuration for payment gateways"""
    GATEWAY_CHOICES = [
        ('hdfc', 'HDFC Bank'),
        ('razorpay', 'Razorpay'),
        ('paytm', 'PayTM'),
        ('stripe', 'Stripe'),
    ]

    name = models.CharField(max_length=100)
    gateway = models.CharField(max_length=20, choices=GATEWAY_CHOICES)
    merchant_id = models.CharField(max_length=100)
    api_key = models.CharField(max_length=255)
    secret_key = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Payment Gateway Configuration"
        verbose_name_plural = "Payment Gateway Configurations"

    def __str__(self):
        return f"{self.get_gateway_display()} - {self.name}"


class PaymentGatewayTransaction(models.Model):
    """Main payment gateway transaction record"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('partially_refunded', 'Partially Refunded'),
    ]

    # Link to existing system - Only Lead and Customer for now
    lead = models.ForeignKey(
        Lead,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gateway_payments'
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gateway_payments'
    )
    payment_plan = models.ForeignKey(
        PaymentPlan,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gateway_transactions',
        verbose_name="Payment Plan"
    )
    # NEW: Add references to AptiboBusiness and AptiboBusinessUser (optional)
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gateway_payments'
    )
    aptibo_business_user = models.ForeignKey(
        'AptiboBusinessUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gateway_payments'
    )

    pay_initiation_trans_id = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Reference to pricing page log transaction ID"
    )
    referral_source = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="URL or identifier of the page that initiated this payment"
    )
    return_parameters = models.JSONField(
        default=dict,
        blank=True,
        help_text="Parameters needed to return after payment completion"
    )
    # CashBankTransHeader integration (commented for future use)
    # cashbank_transaction = models.ForeignKey(
    #     'CashBankTransHeader',
    #     on_delete=models.SET_NULL,
    #     null=True,
    #     blank=True,
    #     related_name='gateway_payments'
    # )

    # Payment gateway fields
    gateway = models.ForeignKey(
        PaymentGatewayConfig,
        on_delete=models.PROTECT,
        related_name='transactions',
        blank=True,
        null=True
    )
    order_id = models.CharField(max_length=100, unique=True)
    gateway_transaction_id = models.CharField(max_length=100, blank=True, null=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Customer details
    customer_name = models.CharField(max_length=100, blank=True)
    customer_email = models.EmailField(blank=True)
    customer_phone = models.CharField(max_length=15, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    payment_date = models.DateTimeField(null=True, blank=True)

    # Additional fields
    description = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Payment Gateway Transaction"
        verbose_name_plural = "Payment Gateway Transactions"

    def __str__(self):
        return f"{self.order_id} - {self.amount} {self.currency} ({self.status})"

    # Add a method to PaymentGatewayTransaction to get plan details
    def get_plan_details(self):
        if self.payment_plan:
            return {
                'name': self.payment_plan.name,
                'amount': self.payment_plan.amount,
                'description': self.payment_plan.description,
                'is_custom_proposal': self.payment_plan.is_custom_proposal
            }
        return None

    # Add this to your PaymentGatewayTransaction model

    # CashBank integration method (commented for future use)
    # def create_cashbank_transaction(self):
    #     """Creates a CashBankTransHeader record when payment is successful"""
    #     if self.status != 'success' or self.cashbank_transaction:
    #         return
    #
    #     from django.utils import timezone
    #
    #     # Create the CashBank transaction
    #     cashbank_trans = CashBankTransHeader.objects.create(
    #         trans_type='inc',  # Income transaction
    #         trans_date=timezone.now().date(),
    #         cash_bank=CashBank.objects.get(name='Payment Gateway Account'),
    #         customer=self.customer,
    #         account_group=AccountHeadSubs.objects.get(accCode='PGATEWAY'),
    #         narration=f"Payment received via {self.gateway.get_gateway_display()} - Order {self.order_id}",
    #         total_amount=self.amount,
    #         created_by=self.customer.user if self.customer and hasattr(self.customer, 'user') else None
    #     )
    #
    #     # Create transaction detail
    #     CashBankTransDetail.objects.create(
    #         header=cashbank_trans,
    #         item_name=f"Payment for Order {self.order_id}",
    #         quantity=1,
    #         price=self.amount,
    #         amount=self.amount
    #     )
    #
    #     self.cashbank_transaction = cashbank_trans
    #     self.save()
    #     return cashbank_trans


class PaymentGatewayResponse(models.Model):
    """Logs all responses from payment gateway"""
    transaction = models.ForeignKey(
        PaymentGatewayTransaction,
        on_delete=models.CASCADE,
        related_name='responses'
    )
    stage = models.CharField(max_length=200)  # e.g., 'initiate', 'callback', 'status_check'
    raw_data = models.TextField()
    processed_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Payment Gateway Response"
        verbose_name_plural = "Payment Gateway Responses"

    def __str__(self):
        return f"{self.transaction.order_id} - {self.stage}"


class PaymentGatewayRefund(models.Model):
    """Tracks refunds processed through gateway"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
    ]

    transaction = models.ForeignKey(
        PaymentGatewayTransaction,
        on_delete=models.CASCADE,
        related_name='refunds'
    )
    refund_id = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reason = models.TextField(blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    # CashBankTransHeader integration (commented for future use)
    # cashbank_transaction = models.ForeignKey(
    #     'CashBankTransHeader',
    #     on_delete=models.SET_NULL,
    #     null=True,
    #     blank=True,
    #     related_name='gateway_refunds'
    # )

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Payment Gateway Refund"
        verbose_name_plural = "Payment Gateway Refunds"

    def __str__(self):
        return f"Refund {self.refund_id} for {self.transaction.order_id}"

    # CashBank integration method (commented for future use)
    # def create_refund_transaction(self):
    #     """Creates a CashBankTransHeader record when refund is processed"""
    #     if self.status != 'success' or self.cashbank_transaction:
    #         return
    #
    #     from django.utils import timezone
    #
    #     # Create the CashBank transaction for refund
    #     cashbank_trans = CashBankTransHeader.objects.create(
    #         trans_type='exp',  # Expense transaction
    #         trans_date=timezone.now().date(),
    #         cash_bank=CashBank.objects.get(name='Payment Gateway Account'),
    #         customer=self.transaction.customer,
    #         account_group=AccountHeadSubs.objects.get(accCode='PGATEWAY_REFUND'),
    #         narration=f"Refund processed via {self.transaction.gateway.get_gateway_display()} - Refund {self.refund_id}",
    #         total_amount=self.amount,
    #         created_by=self.transaction.customer.user if self.transaction.customer and hasattr(self.transaction.customer, 'user') else None
    #     )
    #
    #     # Create transaction detail
    #     CashBankTransDetail.objects.create(
    #         header=cashbank_trans,
    #         item_name=f"Refund for Order {self.transaction.order_id}",
    #         quantity=1,
    #         price=self.amount,
    #         amount=self.amount
    #     )
    #
    #     self.cashbank_transaction = cashbank_trans
    #     self.save()
    #     return cashbank_trans




class payment_gateway_error_log(models.Model):
    error_location = models.TextField(null=True, blank=True)
    error_data = models.TextField(null=True, blank=True)
    created = models.DateField(auto_now_add=True)


class PricingPageLog(models.Model):
    """
    Tracks pricing page loads for AptiboBusiness and AptiboBusinessUser combinations
    """
    aptibo_business = models.ForeignKey(
        AptiboBusiness,
        on_delete=models.CASCADE,
        related_name='pricing_page_logs'
    )
    aptibo_business_user = models.ForeignKey(
        AptiboBusinessUser,
        on_delete=models.CASCADE,
        related_name='pricing_page_logs'
    )
    payment_plan = models.ForeignKey(
        PaymentPlan,
        on_delete=models.CASCADE,
        related_name='pricing_page_logs',
        null=True,
        blank=True
    )
    referral_source = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="URL or identifier of the page that referred to this pricing page"
    )
    return_parameters = models.JSONField(
        default=dict,
        blank=True,
        help_text="Parameters needed to return to the referral source"
    )
    page_load_count = models.PositiveIntegerField(default=1)
    pay_initiation_trans_id = models.CharField(
        max_length=100,
        unique=True,
        blank=True,
        null=True,
        help_text="Unique transaction ID generated when payment is initiated"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Pricing Page Log"
        verbose_name_plural = "Pricing Page Logs"
        unique_together = ('aptibo_business', 'aptibo_business_user', 'payment_plan')
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.aptibo_business.business_name} - {self.aptibo_business_user.customer.name} - Loads: {self.page_load_count}"

    def generate_pay_initiation_id(self):
        """Generate unique payment initiation transaction ID"""
        if not self.pay_initiation_trans_id:
            timestamp = timezone.now().strftime('%y%m%d%H%M%S')
            business_code = str(self.aptibo_business.id)[-4:].zfill(4)
            user_code = str(self.aptibo_business_user.id)[-4:].zfill(4)
            plan_code = str(self.payment_plan.id)[-3:].zfill(3) if self.payment_plan else '000'

            self.pay_initiation_trans_id = f"PAYINIT{business_code}{user_code}{plan_code}{timestamp}"

        return self.pay_initiation_trans_id


class AptiboBusinessCurrentPlan(models.Model):
    PLAN_STATUS_CHOICES = [
        ('trail', 'Trail'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('suspended', 'Suspended'),
        ('cancelled', 'Cancelled'),
        ('pending_renewal', 'Pending Renewal'),
    ]

    USAGE_STATUS_CHOICES = [
        ('within_limit', 'Within Limit'),
        ('approaching_limit', 'Approaching Limit'),
        ('over_usage', 'Over Usage'),
        ('critical_usage', 'Critical Usage'),
    ]

    # CHANGED: Regular primary key + unique constraint instead of OneToOne as primary key
    id = models.AutoField(primary_key=True)

    aptibo_business = models.ForeignKey(
        AptiboBusiness,
        on_delete=models.CASCADE,
        related_name='current_plans',  # CHANGED: plural name
        verbose_name="Aptibo Business"
    )

    # Plan Information
    selected_payment_plan = models.ForeignKey(
        'PaymentPlan',  # CHANGED: String reference to avoid migration issues
        on_delete=models.PROTECT,
        related_name='current_business_plans',
        verbose_name="Selected Payment Plan"
    )

    # CHANGED: Make payment gateway optional and use string reference
    payment_gateway_transaction = models.ForeignKey(
        'PaymentGatewayTransaction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='business_current_plans',
        verbose_name="Payment Gateway Transaction"
    )

    # Validity Period
    plan_start_date = models.DateTimeField(
        default=timezone.now,
        verbose_name="Plan Start Date"
    )
    plan_end_date = models.DateTimeField(
        verbose_name="Plan End Date"
    )

    # CHANGED: Reduced precision to match existing patterns
    usage_limit = models.DecimalField(
        max_digits=12,  # CHANGED: Matches existing max_digits
        decimal_places=2,
        default=0.00,
        verbose_name="Usage Limit"
    )
    current_usage = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        verbose_name="Current Usage"
    )
    usage_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        verbose_name="Usage Percentage",
        help_text="Percentage of usage against limit"
    )

    # Over Usage Details
    over_usage_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0.00,
        verbose_name="Over Usage Amount"
    )
    over_usage_charges = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0.00,
        verbose_name="Over Usage Charges"
    )
    over_usage_status = models.CharField(
        max_length=20,
        choices=USAGE_STATUS_CHOICES,
        default='within_limit',
        verbose_name="Usage Status"
    )

    # Plan Suggestions
    next_suggested_plan = models.ForeignKey(
        PaymentPlan,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='suggested_for_businesses',
        verbose_name="Next Suggested Plan"
    )
    suggestion_reason = models.TextField(
        blank=True,
        null=True,
        verbose_name="Suggestion Reason",
        help_text="Why this plan is suggested"
    )
    suggestion_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        verbose_name="Suggestion Score",
        help_text="Relevance score for suggested plan (0-100)"
    )

    # Usage Duration
    days_since_using = models.IntegerField(
        default=0,
        verbose_name="Days Since Using",
        help_text="Number of days since plan activation"
    )
    total_active_days = models.IntegerField(
        default=0,
        verbose_name="Total Active Days",
        help_text="Total days the plan has been active"
    )

    # Status and Metadata
    plan_status = models.CharField(
        max_length=20,
        choices=PLAN_STATUS_CHOICES,
        default='active',
        verbose_name="Plan Status"
    )
    auto_renew = models.BooleanField(
        default=False,
        verbose_name="Auto Renew"
    )
    last_usage_update = models.DateTimeField(
        auto_now=True,
        verbose_name="Last Usage Update"
    )
    next_billing_date = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Next Billing Date"
    )

    # Additional Fields
    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Additional Notes"
    )
    special_terms = models.TextField(
        blank=True,
        null=True,
        verbose_name="Special Terms"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aptibo Business Current Plan"
        verbose_name_plural = "Aptibo Business Current Plans"
        ordering = ['-plan_start_date']
        # CHANGED: Use unique constraint instead of OneToOne primary key
        # constraints = [
        #     models.UniqueConstraint(
        #         fields=['aptibo_business'],
        #         condition=models.Q(plan_status='active'),
        #         name='unique_active_plan_per_business'
        #     )
        # ]
        indexes = [
            models.Index(fields=['aptibo_business', 'plan_status']),
            models.Index(fields=['plan_end_date']),
            models.Index(fields=['over_usage_status']),
        ]

    def __str__(self):
        return f"{self.aptibo_business.business_name} - {self.selected_payment_plan.name} ({self.get_plan_status_display()})"

    def save(self, *args, **kwargs):
        # Calculate usage percentage
        if self.usage_limit > 0:
            self.usage_percentage = (self.current_usage / self.usage_limit) * 100
        else:
            self.usage_percentage = 0

        # Calculate over usage
        if self.current_usage > self.usage_limit:
            self.over_usage_amount = self.current_usage - self.usage_limit
            self.over_usage_status = 'over_usage'
        else:
            self.over_usage_amount = 0
            if self.usage_percentage >= 90:
                self.over_usage_status = 'critical_usage'
            elif self.usage_percentage >= 80:
                self.over_usage_status = 'approaching_limit'
            else:
                self.over_usage_status = 'within_limit'

        # Calculate days since using
        if self.plan_start_date:
            days_used = (timezone.now() - self.plan_start_date).days
            self.days_since_using = max(0, days_used)
            self.total_active_days = self.days_since_using

        super().save(*args, **kwargs)

    @property
    def is_active(self):
        """Check if plan is currently active"""
        now = timezone.now()
        return (self.plan_status == 'active' and
                self.plan_start_date <= now <= self.plan_end_date)

    @property
    def days_remaining(self):
        """Calculate days remaining in plan"""
        if self.plan_end_date:
            remaining = (self.plan_end_date - timezone.now()).days
            return max(0, remaining)
        return 0

    @property
    def usage_summary(self):
        """Get usage summary"""
        return {
            'current_usage': float(self.current_usage),
            'usage_limit': float(self.usage_limit),
            'usage_percentage': float(self.usage_percentage),
            'over_usage': float(self.over_usage_amount),
            'status': self.over_usage_status
        }

    def get_payment_transactions(self):
        """
        Get payment transactions related to this current plan
        """
        return PaymentGatewayTransaction.objects.filter(
            Q(aptibo_business=self.aptibo_business) |
            Q(payment_plan=self.selected_payment_plan),
            status='success'
        ).order_by('-created_at')

class AptiboBusinessPlanLog(models.Model):
    """
    Logs all changes to AptiboBusiness current plans
    """
    ACTION_CHOICES = [
        ('create', 'Plan Created'),
        ('update', 'Plan Updated'),
        ('renew', 'Plan Renewed'),
        ('upgrade', 'Plan Upgraded'),
        ('downgrade', 'Plan Downgraded'),
        ('suspend', 'Plan Suspended'),
        ('resume', 'Plan Resumed'),
        ('cancel', 'Plan Cancelled'),
        ('usage_update', 'Usage Updated'),
        ('over_usage', 'Over Usage Detected'),
        ('suggestion_added', 'Suggestion Added'),
        ('auto_renew_changed', 'Auto Renew Changed'),
    ]

    current_plan = models.ForeignKey(
        'AptiboBusinessCurrentPlan',  # CHANGED: String reference
        on_delete=models.CASCADE,
        related_name='plan_logs',
        verbose_name="Current Plan"
    )

    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name="Action Performed"
    )

    # Changed Fields Tracking
    changed_fields = models.JSONField(
        default=dict,
        verbose_name="Changed Fields",
        help_text="Fields that were changed in this action"
    )

    # Previous and New Values
    previous_values = models.JSONField(
        default=dict,
        verbose_name="Previous Values",
        help_text="Values before the change"
    )
    new_values = models.JSONField(
        default=dict,
        verbose_name="New Values",
        help_text="Values after the change"
    )

    # Usage Snapshot
    usage_snapshot = models.JSONField(
        default=dict,
        verbose_name="Usage Snapshot",
        help_text="Usage details at the time of logging"
    )

    # Payment Reference (if applicable)
    payment_gateway_transaction = models.ForeignKey(
        PaymentGatewayTransaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='plan_log_entries',
        verbose_name="Related Payment Transaction"
    )

    # Metadata
    performed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='performed_plan_changes',
        verbose_name="Performed By"
    )
    system_triggered = models.BooleanField(
        default=False,
        verbose_name="System Triggered",
        help_text="Whether this action was triggered automatically by the system"
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="IP Address"
    )
    user_agent = models.TextField(
        blank=True,
        null=True,
        verbose_name="User Agent"
    )

    notes = models.TextField(
        blank=True,
        null=True,
        verbose_name="Additional Notes"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Aptibo Business Plan Log"
        verbose_name_plural = "Aptibo Business Plan Logs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['current_plan', 'created_at']),
            models.Index(fields=['action', 'created_at']),
            models.Index(fields=['performed_by', 'created_at']),
        ]

    def __str__(self):
        return f"Log for {self.current_plan} - {self.get_action_display()} at {self.created_at}"

    def save(self, *args, **kwargs):
        # Add usage snapshot if not provided
        if not self.usage_snapshot and self.current_plan:
            self.usage_snapshot = self.current_plan.usage_summary

        super().save(*args, **kwargs)

class PaymentPlanFeature(models.Model):
    """
    Features for PaymentPlan (One PaymentPlan can have multiple features)
    """
    payment_plan = models.ForeignKey(
        'PaymentPlan',
        on_delete=models.CASCADE,
        related_name='features',
        verbose_name="Payment Plan"
    )
    feature_name = models.CharField(
        max_length=255,
        verbose_name="Feature Name"
    )
    feature_description = models.TextField(
        blank=True,
        null=True,
        verbose_name="Feature Description"
    )
    is_available = models.BooleanField(
        default=True,
        verbose_name="Is Available"
    )
    display_order = models.PositiveIntegerField(
        default=0,
        verbose_name="Display Order"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Payment Plan Feature"
        verbose_name_plural = "Payment Plan Features"
        ordering = ['payment_plan', 'display_order', 'feature_name']
        indexes = [
            models.Index(fields=['payment_plan', 'is_available']),
        ]

    def __str__(self):
        return f"{self.payment_plan.name} - {self.feature_name}"

class AptiboBusinessProposalFile(models.Model):
    """
    Store proposal files for AptiboBusinessCurrentPlan (Optional - One to Many)
    """
    FILE_TYPE_CHOICES = [
        ('proposal', 'Proposal Document'),
        ('quotation', 'Quotation'),
        ('contract', 'Contract'),
        ('custom', 'Custom Document'),
        ('other', 'Other'),
        ('invoice','invoice')
    ]

    inv_amount = models.DecimalField(max_digits=10, decimal_places=2,default=0.0)
    inv_due_date = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Invoice Due Date"
    )
    current_plan = models.ForeignKey(
        'AptiboBusinessCurrentPlan',
        on_delete=models.CASCADE,
        related_name='proposal_files',
        verbose_name="Current Plan"
    )
    file_name = models.CharField(
        max_length=255,
        verbose_name="File Name"
    )
    file_description = models.TextField(
        blank=True,
        null=True,
        verbose_name="File Description"
    )
    file_type = models.CharField(
        max_length=20,
        choices=FILE_TYPE_CHOICES,
        default='proposal',
        verbose_name="File Type"
    )
    file_attachment = models.FileField(
        upload_to='business_proposals/%Y/%m/%d/',
        verbose_name="File Attachment"
    )
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_proposals',
        verbose_name="Uploaded By"
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(
        default=True,
        verbose_name="Is Active"
    )

    class Meta:
        verbose_name = "Business Proposal File"
        verbose_name_plural = "Business Proposal Files"
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['current_plan', 'file_type']),
            models.Index(fields=['uploaded_at']),
        ]

    def __str__(self):
        return f"{self.current_plan.aptibo_business.business_name} - {self.file_name}"


########  PAYMENT GATEWAY AND PAYMENT PLAN MANAGMENT TABLES  ENDS HERE ######


class AptiboBusiness_Stage(models.Model):
    STAGE_CHOICES = [
        ('initial', 'initial'),
        ('registered', 'registered'),
        ('Recorded_demo', 'Recorded_demo'),
        ('Live_demo', 'Live_demo'),
        ('owner_configure', 'owner_configure'),
        ('team_build', 'team_build'),
        ('Active_Free', 'Active_Free'),
        ('Inactive_Free', 'Inactive_Free'),
        ('Active_Paid', 'Active_Paid'),
        ('Training', 'Training'),
        ('Inactive_Paid', 'Inactive_Paid'),
        ('Suspended','Suspended'),
        ('Removed','Removed')
    ]

    business = models.OneToOneField(
        AptiboBusiness,
        on_delete=models.CASCADE,
        related_name='stage_info',
        primary_key=True
    )
    current_stage = models.CharField(
        max_length=20,
        choices=STAGE_CHOICES,
        default='initial'
    )
    stage_note = models.TextField(blank=True, null=True)
    stage_reached_date = models.DateTimeField(default=timezone.now)
    stage_updated_dt = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Business Stage"
        verbose_name_plural = "Business Stages"

    def __str__(self):
        return f"{self.business.business_name} - {self.get_current_stage_display()}"


class AptiboBusiness_StageLog(models.Model):
    business_stage = models.ForeignKey(
        AptiboBusiness_Stage,
        on_delete=models.CASCADE,
        related_name='stage_logs'
    )
    previous_stage = models.CharField(max_length=20, blank=True, null=True)
    new_stage = models.CharField(max_length=20)
    change_note = models.TextField(blank=True, null=True)
    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    change_date = models.DateTimeField(default=timezone.now)
    system_note = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-change_date']
        verbose_name = "Business Stage Log"
        verbose_name_plural = "Business Stage Logs"

    def __str__(self):
        return f"{self.business_stage.business.business_name}: {self.previous_stage or 'None'} → {self.new_stage}"

    @property
    def file_exists(self):
        """Check if the physical file exists"""
        if self.file_attachment:
            return self.file_attachment.storage.exists(self.file_attachment.name)
        return False

    @property
    def file_size_display(self):
        """Get file size with proper handling for missing files"""
        if self.file_attachment and self.file_exists:
            try:
                return filesizeformat(self.file_attachment.size)
            except (ValueError, OSError):
                return "Size unknown"
        return "File missing"

    def get_file_url(self):
        """Get file URL only if file exists"""
        if self.file_attachment and self.file_exists:
            return self.file_attachment.url
        return None

class AptiboBusinessUser_Stage(models.Model):
    USER_STAGE_CHOICES = [
        ('initiated','initiated'),
        ('evaluation','evaluation'),
        ('registered', 'registered'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('Notice', 'Notice Period'),
        ('Left_No_Notice', 'Left_No_Notice'),
        ('Left', 'Left'),
        ('Suspended', 'Suspended'),
        ('Removed', 'Removed'),
        ('Leave','Leave'),
        ('Warning','Warning'),
        ('Training','Training')
    ]

    business_user = models.OneToOneField(
        'AptiboBusinessUser',
        on_delete=models.CASCADE,
        related_name='stage_info',
        primary_key=True
    )
    current_stage = models.CharField(
        max_length=20,
        choices=USER_STAGE_CHOICES,
        default='initiated'
    )
    stage_note = models.TextField(blank=True, null=True)
    stage_reached_date = models.DateTimeField(default=timezone.now)
    stage_updated_dt = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Business User Stage"
        verbose_name_plural = "Business User Stages"

    def __str__(self):
        return f"{self.business_user.customer.name} - {self.get_current_stage_display()}"


class AptiboBusinessUser_StageLog(models.Model):
    user_stage = models.ForeignKey(
        AptiboBusinessUser_Stage,
        on_delete=models.CASCADE,
        related_name='stage_logs'
    )
    previous_stage = models.CharField(max_length=20, blank=True, null=True)
    new_stage = models.CharField(max_length=20)
    change_note = models.TextField(blank=True, null=True)
    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    change_date = models.DateTimeField(default=timezone.now)
    system_note = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-change_date']
        verbose_name = "Business User Stage Log"
        verbose_name_plural = "Business User Stage Logs"

    def __str__(self):
        return f"{self.user_stage.business_user.customer.name}: {self.previous_stage or 'None'} → {self.new_stage}"


class BusinessWheels(models.Model):
    """
    Master table for business wheels that represent core functional areas of a business
    """
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Business Wheel"
        verbose_name_plural = "Business Wheels"
        ordering = ['name']

    def __str__(self):
        return f"{self.code} - {self.name}"

    @classmethod
    def create_default_wheels(cls):
        """
        Creates default business wheels if they don't exist
        """
        default_wheels = [
            {'name': 'Marketing', 'code': 'MKT'},
            {'name': 'Sales', 'code': 'SAL'},
            {'name': 'Operation', 'code': 'OPS'},
            {'name': 'Accounts', 'code': 'ACC'},
            {'name': 'HR', 'code': 'HR'},
            {'name': 'R&D', 'code': 'RND'},
            {'name': 'Management', 'code': 'MGT'},
            {'name': 'Ownership', 'code': 'OWN'},
            {'name': 'Investments', 'code': 'INV'},
        ]

        created_count = 0
        for wheel_data in default_wheels:
            wheel, created = cls.objects.get_or_create(
                name=wheel_data['name'],
                defaults={
                    'code': wheel_data['code'],
                    'description': f"Default {wheel_data['name']} business wheel"
                }
            )
            if created:
                created_count += 1
        return created_count

@receiver(post_save, sender=AptiboBusiness)
def create_default_wheels_for_new_business(sender, instance, created, **kwargs):
    """
    Create default wheels when a new AptiboBusiness is created
    """
    if created:
        BusinessWheels.create_default_wheels()

class BusinessWheelHead(models.Model):
    REQ_STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('archived', 'Archived'),
    ]

    business = models.ForeignKey(
        AptiboBusiness,
        on_delete=models.CASCADE,
        related_name='wheel_heads'
    )
    wheel = models.ForeignKey(
        BusinessWheels,
        on_delete=models.PROTECT,
        related_name='business_heads'
    )
    created_dt = models.DateTimeField(auto_now_add=True)
    req_note = models.TextField(
        blank=True,
        null=True,
        help_text="Notes about why this wheel is being added to the business"
    )
    req_status_code = models.CharField(
        max_length=20,
        choices=REQ_STATUS_CHOICES,
        default='draft'
    )
    description = models.TextField(
        blank=True,
        null=True,
        help_text="Detailed description of this wheel's implementation for the business"
    )
    health_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text="Calculated health score (0-100) for this wheel in the business"
    )
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_wheel_heads'
    )
    updated_at = models.DateTimeField(auto_now=True)

    primary_responsible_user = models.ForeignKey(
        'AptiboBusinessUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='responsible_wheel_heads'
    )

    class Meta:
        verbose_name = "Business Wheel Head"
        verbose_name_plural = "Business Wheel Heads"
        unique_together = ('business', 'wheel')
        ordering = ['business', 'wheel']

    def __str__(self):
        return f"{self.business.business_name} - {self.wheel.name} ({self.get_req_status_code_display()})"

    def clean(self):
        # Ensure a business can't have the same wheel assigned twice
        if BusinessWheelHead.objects.filter(
                business=self.business,
                wheel=self.wheel
        ).exclude(pk=self.pk).exists():
            raise ValidationError("This wheel is already assigned to the business")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class BusinessWheelDetails(models.Model):
    UPDATE_TYPE_CHOICES = [
        ('create', 'Creation'),
        ('status_change', 'Status Change'),
        ('health_update', 'Health Score Update'),
        ('note_update', 'Note Update'),
        ('description_update', 'Description Update'),
        ('activation', 'Activation/Deactivation'),
        ('other', 'Other Update'),
    ]

    wheel_head = models.ForeignKey(
        BusinessWheelHead,
        on_delete=models.CASCADE,
        related_name='details'
    )
    update_type = models.CharField(
        max_length=20,
        choices=UPDATE_TYPE_CHOICES,
        help_text="Type of update being recorded"
    )
    previous_status = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text="Status before this update"
    )
    new_status = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text="Status after this update"
    )
    previous_health_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Health score before this update"
    )
    new_health_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Health score after this update"
    )
    notes = models.TextField(
        blank=True,
        null=True,
        help_text="Detailed notes about this update"
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='wheel_updates'
    )
    updated_at = models.DateTimeField(auto_now_add=True)
    system_notes = models.TextField(
        blank=True,
        null=True,
        help_text="Automated system notes about this update"
    )

    class Meta:
        verbose_name = "Business Wheel Detail"
        verbose_name_plural = "Business Wheel Details"
        ordering = ['-updated_at']

    def __str__(self):
        return f"Update for {self.wheel_head} - {self.get_update_type_display()} at {self.updated_at}"


class WheelComponents(models.Model):
    """
    Components that make up each business wheel with tracking configurations
    """
    COMPONENT_TYPE_CHOICES = [
        ('quantity', 'Quantity'),
        ('descriptive', 'Descriptive'),
        ('media', 'Media'),
        ('checklist', 'Checklist'),
    ]

    UPDATE_INTERVAL_CHOICES = [
        ('hourly', 'Hourly'),
        ('daily', 'Daily'),
        ('alternate_day', 'Alternate Day'),
        ('alternate_week','alternate_week'),
        ('2days', 'Every 2 Days'),
        ('weekly', 'Weekly'),
        ('specified_day', 'Specified Day of Week'),
        ('specified_dates', 'Specified Dates'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('half_year', 'Half Yearly'),
        ('yearly', 'Yearly'),
    ]

    is_for_planning = models.BooleanField(
        default=False,
        help_text="Indicates if this component is used only for planning, not for execution"
    )
    wheel = models.ForeignKey(
        BusinessWheels,
        on_delete=models.CASCADE,
        related_name='components'
    )
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True, null=True)
    component_type = models.CharField(
        max_length=20,
        choices=COMPONENT_TYPE_CHOICES,
        default='quantity'
    )
    default_update_interval = models.CharField(
        max_length=20,
        choices=UPDATE_INTERVAL_CHOICES,
        default='daily'
    )
    # For specified day/dates
    update_specific_day = models.CharField(
        max_length=10,
        blank=True,
        null=True,
        help_text="Day name (e.g., Monday) or comma-separated dates (e.g., 1,15)"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='wheel_components'
    )

    class Meta:
        verbose_name = "Wheel Component"
        verbose_name_plural = "Wheel Components"
        ordering = ['wheel__name', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['wheel', 'name'],
                name='unique_wheel_component_name'
            ),
            models.UniqueConstraint(
                fields=['wheel', 'code'],
                name='unique_wheel_component_code'
            )
        ]

    def __str__(self):
        return f"{self.wheel.name} - {self.name} ({self.get_component_type_display()})"

    def clean(self):
        # Validate specific day/dates based on interval selection
        if self.default_update_interval in ['specified_day', 'specified_dates'] and not self.update_specific_day:
            raise ValidationError(
                f"Specific day/dates must be provided for {self.get_default_update_interval_display()} interval"
            )

        if self.default_update_interval == 'specified_day':
            valid_days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            if self.update_specific_day not in valid_days:
                raise ValidationError(
                    f"Specified day must be one of: {', '.join(valid_days)}"
                )

        if self.default_update_interval == 'specified_dates':
            try:
                dates = [int(d.strip()) for d in self.update_specific_day.split(',')]
                if any(d < 1 or d > 31 for d in dates):
                    raise ValidationError("Dates must be between 1 and 31")
            except ValueError:
                raise ValidationError("Specified dates must be comma-separated numbers (e.g., '1,15')")


class WheelComponentChecklist(models.Model):
    """
    Checklist items for wheel components that have type='checklist'
    This is an optional table that only applies when the component type is checklist
    """
    component = models.ForeignKey(
        WheelComponents,
        on_delete=models.CASCADE,
        related_name='checklist_items',
        limit_choices_to={'component_type': 'checklist'}
    )
    item_name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    is_required = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='checklist_items'
    )

    class Meta:
        verbose_name = "Component Checklist Item"
        verbose_name_plural = "Component Checklist Items"
        ordering = ['component', 'display_order', 'item_name']
        constraints = [
            models.UniqueConstraint(
                fields=['component', 'item_name'],
                name='unique_checklist_item_name'
            )
        ]

    def __str__(self):
        return f"{self.component.name} - {self.item_name}"

    def clean(self):
        # Ensure the parent component is of type 'checklist'
        if self.component.component_type != 'checklist':
            raise ValidationError(
                "Checklist items can only be added to components with type 'checklist'"
            )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

class BusWheelComponentMovementHead(models.Model):
    """
    Tracks the execution and approval of wheel component movements
    """
    APPROVAL_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('revised', 'Revised'),
    ]

    component = models.ForeignKey(
        WheelComponents,
        on_delete=models.CASCADE,
        related_name='movement_heads'

    )
    aptibo_business = models.ForeignKey(  # NEW MANDATORY FIELD
        'AptiboBusiness',
        on_delete=models.CASCADE,
        related_name='component_movements',
        null=True,  # Allow null initially
        blank=True,
    )
    component_business_desc = models.TextField(blank=True, null=True)


    target = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Target value for this movement period for quantity WheelComponents"
    )
    target_log_count = models.PositiveIntegerField(
        default=0,
        help_text="Expected number of log entries for this period"
    )
    period = models.CharField(
        max_length=20,
        default='daily',  # Changed from lambda to simple default
        help_text="Update interval period for this movement"
    )
    assigned_stf = models.ForeignKey(
        'AptiboBusinessUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_movements',
        help_text="Staff member responsible for this component movement"
    )
    execution_result = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.0,
        help_text="Actual achieved result"
    )
    level1_approval = models.CharField(
        max_length=20,
        choices=APPROVAL_STATUS_CHOICES,
        default='pending',
        verbose_name="Level 1 Approval Status"
    )
    level2_approval = models.CharField(
        max_length=20,
        choices=APPROVAL_STATUS_CHOICES,
        default='pending',
        verbose_name="Level 2 Approval Status"
    )

    # NEW FIELDS ADDED
    is_targetType = models.BooleanField(
        default=False,
        help_text="Indicates if this is a target type movement"
    )
    duration_timespan = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Duration in days for this movement"
    )

    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)
    # descriptive_remarks=
    # target_qty_remarks=
    # chklst_completion_remarks=
    class Meta:
        verbose_name = "Business Wheel Component Movement"
        verbose_name_plural = "Business Wheel Component Movements"
        ordering = ['-created_date']
        indexes = [
            models.Index(fields=['component', 'created_date']),
            models.Index(fields=['assigned_stf', 'level1_approval']),
        ]

    def __str__(self):
        return f"{self.component} Movement - {self.created_date.strftime('%Y-%m-%d')}"

    def save(self, *args, **kwargs):
        # Set default period from component if not specified
        if self.period == 'daily':  # Only override if using default
            self.period = self.component.default_update_interval
        super().save(*args, **kwargs)


class BusWheelComponentMovementLog(models.Model):
    """
    Logs individual activities for component movements
    """
    # Response remarks choices
    RESPONSE_REMARKS_CHOICES = [
        ('work_load', 'Unable to answer due to work load'),
        ('data_not_available', 'Data not available'),
        ('need_time', 'Need time to answer'),
        ('response_given', 'Response Given'),
    ]

    # Target remarks choices
    TARGET_REMARKS_CHOICES = [
        ('not_realistic', 'Not realistic target'),
        ('lack_staff', 'Lack of work force/staff'),
        ('cash_flow', 'Cash flow issue'),
        ('personal_issue', 'Other personal issue'),
        ('work_load_issue', 'Work load issue'),
    ]
    component_movement = models.ForeignKey(
        BusWheelComponentMovementHead,
        on_delete=models.CASCADE,
        related_name='movement_logs'
    )
    activity_desc = models.TextField(
        verbose_name="Activity Description"
    )
    upd_usr = models.ForeignKey(
        'AptiboBusinessUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='component_logs',
        verbose_name="Updating User"
    )

    # NEW FIELDS ADDED
    staff_response_txt = models.TextField(
        blank=True,
        null=True,
        help_text="Staff response text"
    )
    is_unable_to_answer = models.BooleanField(
        default=False,
        help_text="Unable to answer the query"
    )
    not_accurate = models.BooleanField(
        default=False,
        help_text="Response is not accurate"
    )
    response_remarks = models.CharField(
        max_length=20,
        choices=RESPONSE_REMARKS_CHOICES,
        default='response_given',
        help_text="Remarks about the response"
    )
    attachment = models.FileField(
        upload_to='wheel_component_attachments/',
        null=True,
        blank=True,
        help_text="Attached file for this log entry"
    )
    is_TargetAchieved = models.BooleanField(
        default=False,
        help_text="Target was achieved"
    )
    target_remarks = models.CharField(
        max_length=20,
        choices=TARGET_REMARKS_CHOICES,
        null=True,
        blank=True,
        help_text="Remarks about target achievement"
    )

    is_part_of_movement =models.BooleanField(
        default=True,
        help_text="Indicates this log is considered for marking movements"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    backend_upd_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='backend_log_updates'
    )
    class Meta:
        verbose_name = "Component Movement Log"
        verbose_name_plural = "Component Movement Logs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['component_movement', 'created_at']),
        ]

    def __str__(self):
        return f"Log for {self.component_movement} by {self.upd_usr or 'System'}"

class AptiboBusinessAreaReqByOwner(models.Model):
    """
    Tracks business area requirements requested by business owners
    """
    req_code = models.CharField(max_length=20, unique=True, editable=False)
    req_desc = models.TextField(blank=True, null=True)
    req_created_at = models.DateTimeField(auto_now_add=True)

    business = models.ForeignKey(
        AptiboBusiness,
        on_delete=models.CASCADE,
        related_name='area_requirements'
    )
    wheel = models.ForeignKey(
        BusinessWheels,
        on_delete=models.CASCADE,
        related_name='business_requirements'
    )

    # Requirement status fields
    no_need = models.BooleanField(default=False, help_text="Business doesn't need this area")
    need = models.BooleanField(default=False, help_text="Business needs this area")
    fully_available = models.BooleanField(default=False, help_text="Business already has this area fully available")
    custom_req = models.TextField(blank=True, null=True, help_text="Custom requirements description")

    system_usage = models.TextField(blank=True, null=True, help_text="System usage notes")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Business Area Requirement"
        verbose_name_plural = "Business Area Requirements"
        unique_together = ('business', 'wheel')
        ordering = ['-req_created_at']

    def __str__(self):
        return f"{self.business.business_name} - {self.wheel.name} Requirement"

    def save(self, *args, **kwargs):
        if not self.req_code:
            # Generate unique code: BR + business_id + wheel_code + timestamp
            timestamp = timezone.now().strftime('%y%m%d%H%M')
            self.req_code = f"BR{self.business_id}{self.wheel.code[:3]}{timestamp}"

        # Ensure only one status is True
        status_fields = ['no_need', 'need', 'fully_available']
        true_fields = [field for field in status_fields if getattr(self, field)]

        if len(true_fields) > 1:
            raise ValidationError("Only one of no_need, need, or fully_available can be True")

        super().save(*args, **kwargs)


class AptiboBusinessAreaReqByOwner_ChangeLog(models.Model):
    """
    Tracks changes to business area requirements
    """
    CHANGE_TYPE_CHOICES = [
        ('create', 'Creation'),
        ('update', 'Update'),
        ('status_change', 'Status Change'),
        ('note_update', 'Note Update'),
    ]

    requirement = models.ForeignKey(
        AptiboBusinessAreaReqByOwner,
        on_delete=models.CASCADE,
        related_name='change_logs'
    )
    change_type = models.CharField(max_length=20, choices=CHANGE_TYPE_CHOICES)

    # Track changes to boolean fields
    no_need_old = models.BooleanField(null=True)
    no_need_new = models.BooleanField(null=True)
    need_old = models.BooleanField(null=True)
    need_new = models.BooleanField(null=True)
    fully_available_old = models.BooleanField(null=True)
    fully_available_new = models.BooleanField(null=True)

    # Track changes to text fields
    custom_req_old = models.TextField(blank=True, null=True)
    custom_req_new = models.TextField(blank=True, null=True)
    system_usage_old = models.TextField(blank=True, null=True)
    system_usage_new = models.TextField(blank=True, null=True)

    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    change_note = models.TextField(blank=True, null=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Business Area Requirement Change Log"
        verbose_name_plural = "Business Area Requirement Change Logs"
        ordering = ['-changed_at']

    def __str__(self):
        return f"Change to {self.requirement} at {self.changed_at}"


@receiver(post_save, sender=AptiboBusinessAreaReqByOwner)
def create_requirement_change_log(sender, instance, created, **kwargs):
    """
    Automatically create change log when requirement is created or updated
    """
    change_type = 'create' if created else 'update'

    if not created:
        # For updates, we need to compare with previous version
        try:
            old_instance = AptiboBusinessAreaReqByOwner.objects.get(pk=instance.pk)
        except AptiboBusinessAreaReqByOwner.DoesNotExist:
            return

        # Check if any status fields changed
        status_fields_changed = any(
            getattr(instance, field) != getattr(old_instance, field)
            for field in ['no_need', 'need', 'fully_available']
        )

        if status_fields_changed:
            change_type = 'status_change'

    # Create the change log
    AptiboBusinessAreaReqByOwner_ChangeLog.objects.create(
        requirement=instance,
        change_type=change_type,
        no_need_old=getattr(old_instance, 'no_need', None) if not created else None,
        no_need_new=instance.no_need,
        need_old=getattr(old_instance, 'need', None) if not created else None,
        need_new=instance.need,
        fully_available_old=getattr(old_instance, 'fully_available', None) if not created else None,
        fully_available_new=instance.fully_available,
        custom_req_old=getattr(old_instance, 'custom_req', None) if not created else None,
        custom_req_new=instance.custom_req,
        system_usage_old=getattr(old_instance, 'system_usage', None) if not created else None,
        system_usage_new=instance.system_usage,
        changed_by=instance._current_user if hasattr(instance, '_current_user') else None,
        change_note=getattr(instance, '_change_note', None)
    )



class Team(models.Model):
    """
    Represents a team that can contain multiple profiles.
    Teams can be created only by users with teamlead or superadmin roles.
    """
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True, help_text="Short code for the team")
    description = models.TextField(blank=True, null=True)
    members = models.ManyToManyField(
        Profile,
        related_name='teams',
        through='TeamMembership',
        through_fields=('team', 'profile'),
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_teams',
        limit_choices_to={'profile__roles__name__in': ['teamlead', 'superadmin']}
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Team"
        verbose_name_plural = "Teams"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"

    def clean(self):
        # Validate that creator has proper role (handled by limit_choices_to but extra protection)
        if (self.created_by and
            not self.created_by.profile.roles.filter(name__in=['teamlead', 'superadmin']).exists()):
            raise ValidationError("Only users with teamlead or superadmin roles can create teams")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class TeamMembership(models.Model):
    """
    Intermediate model for Team-Profile relationship with additional metadata
    """
    ROLE_CHOICES = [
        ('member', 'Member'),
        ('teamlead', 'Team Lead'),
        ('admin', 'Admin'),
    ]

    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='member',
        help_text="Role of the member in this team"
    )
    joined_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    added_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='added_memberships',
        limit_choices_to={'profile__roles__name__in': ['teamlead', 'superadmin']}
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Team Membership"
        verbose_name_plural = "Team Memberships"
        unique_together = ('team', 'profile')
        ordering = ['team', '-role', 'joined_at']

    def __str__(self):
        return f"{self.profile.user.username} in {self.team.name} as {self.get_role_display()}"

    def clean(self):
        # Validate that adder has proper role
        if (self.added_by and
            not self.added_by.profile.roles.filter(name__in=['teamlead', 'superadmin']).exists()):
            raise ValidationError("Only users with teamlead or superadmin roles can add team members")

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)


class MultipleRecordsLog(models.Model):
    """
    Simple table to log multiple record found issues
    """
    mobile_number = models.CharField(max_length=15)
    issue_type = models.CharField(max_length=100)
    record_count = models.IntegerField()
    checked_tables = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'multiple_records_log'
        verbose_name = "Multiple Records Log"

# @receiver(post_save, sender=AptiboBusiness)
# def create_operational_areas_from_products(sender, instance, created, **kwargs):
#     if created:
#         # Use sets to avoid duplicates from main and sub products
#         unique_products = set()
#
#         # Process main products
#         if instance.main_products_service:
#             unique_products.update(instance.main_products_service_list)
#
#         # Process sub products
#         if instance.sub_products_service:
#             unique_products.update(instance.sub_products_service_list)
#
#         # Create areas only for unique products
#         for product in unique_products:
#             create_operational_area(product, instance)
#
#
# def create_operational_area(product_name, aptibo_business):
#     product_name = product_name.strip()
#
#     # Generate consistent code
#     if len(product_name) >= 6:
#         code = (product_name[:4] + product_name[-2:]).upper()
#     else:
#         business_chars = aptibo_business.business_name.replace(" ", "")[:6]
#         code = (product_name + business_chars)[:6].upper()
#
#     # Create consistent name (using code as name since Name field is CharField)
#     name = code
#
#     # Check if operational area with this code/name already exists for this business
#     existing_area = Business_Operational_Areas.objects.filter(
#         Name=name,
#         aptibo_business=aptibo_business
#     ).first()
#
#     if existing_area:
#         # Update description if needed (optional)
#         if existing_area.Description != product_name:
#             existing_area.Description = product_name
#             existing_area.save()
#         return
#
#     # Create new operational area if it doesn't exist
#     Business_Operational_Areas.objects.create(
#         Name=name,
#         Description=product_name,
#         Cost=0.00,
#         is_payment_after_sale=True,
#         is_work_or_item_cost=True,
#         due_days=0,
#         aptibo_business=aptibo_business
#     )


class BusinessWorkHead(models.Model):
    STATUS_CHOICES = [
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('suspended', 'Suspended'),
        ('ongoing', 'Ongoing'),
    ]

    DURATION_MODE_CHOICES = [
        ('days', 'Days'),
        ('hours', 'Hours'),
    ]

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='business_work_heads'
    )
    work = models.ForeignKey(
        'Business_Works_Operation_Master',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='work_heads'
    )
    lead = models.ForeignKey(
        Lead,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='work_heads'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ongoing'
    )
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    nxt_chk_dt = models.DateTimeField(null=True, blank=True)

    scheduled_start = models.DateTimeField(null=True, blank=True)
    completed_activity_count = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    duration_mode = models.CharField(
        max_length=10,
        choices=DURATION_MODE_CHOICES,
        default='hours'
    )
    duration_figure = models.PositiveIntegerField(default=1)
    allotted_timeslot = models.CharField(max_length=100, blank=True, null=True)
    ref_field = models.TextField(blank=True, null=True)
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='work_heads'
    )
    activity_status_count = models.TextField(blank=True, null=True, verbose_name="Activity/Status Summary")


    class Meta:
        verbose_name = "Business Work Head"
        verbose_name_plural = "Business Work Heads"
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['profile', 'work', 'lead'],
                condition=models.Q(status='ongoing'),
                name='unique_ongoing_work_per_profile_work_lead'
            )
        ]

    def __str__(self):
        return f"Work Head #{self.id} - {self.get_status_display()}"

    def clean(self):
        super().clean()

        # Only validate if work is set (as per requirements)
        if self.work:
            # Check for existing ongoing work heads with same profile, work and lead
            query = BusinessWorkHead.objects.filter(
                profile=self.profile,
                work=self.work,
                lead=self.lead,
                status='ongoing'
            )

            # Exclude current instance if updating
            if self.pk:
                query = query.exclude(pk=self.pk)

            if query.exists():
                raise ValidationError(
                    "An ongoing work head already exists for this combination of "
                    "profile, work and lead. Only one ongoing work head is allowed."
                )


# In models.py - Add to BusinessWorkHead_Det model
class BusinessWorkHead_Det(models.Model):
    # Existing fields...
    business_head = models.ForeignKey(BusinessWorkHead, on_delete=models.CASCADE, related_name='details')
    activity = models.CharField(max_length=255)
    activity_status = models.CharField(max_length=255)
    activity_date = models.DateTimeField(default=timezone.now)
    other_notes = models.TextField(blank=True, null=True)
    created_date = models.DateTimeField(auto_now_add=True)
    created_user = models.ForeignKey(Profile, on_delete=models.SET_NULL, null=True, related_name='created_work_details')

    # NEW ENHANCEMENT: Confirmation fields
    assigned_user_confirmed = models.BooleanField(default=False)
    assigned_user_confirming_date = models.DateTimeField(null=True, blank=True)
    manager_confirmed = models.BooleanField(default=False)
    manager_confirmed_date = models.DateTimeField(null=True, blank=True)
    customer_confirmed = models.BooleanField(default=False)
    customer_confirmed_date = models.DateTimeField(null=True, blank=True)
    accountant_confirmed = models.BooleanField(default=False)
    accountant_confirmed_date = models.DateTimeField(null=True, blank=True)

    CONFIRMATION_LEVEL_CHOICES = [
        ('Worker', 'Worker'),
        ('Manager', 'Manager'),
        ('Customer', 'Customer'),
        ('Accountant', 'Accountant'),
    ]
    last_confirmation_level = models.CharField(
        max_length=20,
        choices=CONFIRMATION_LEVEL_CHOICES,
        blank=True,
        null=True
    )
    last_confirmation_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Business Work Detail"
        verbose_name_plural = "Business Work Details"
        ordering = ['-activity_date']

    def __str__(self):
        return f"Detail for {self.business_head} - {self.activity}"

    def save(self, *args, **kwargs):

        # Convert to uppercase before saving
        # Convert to uppercase before saving - with proper null checks
        if self.activity and isinstance(self.activity, str):
            self.activity = self.activity.upper()
        if self.activity_status and isinstance(self.activity_status, str):
            self.activity_status = self.activity_status.upper()

        # If activity/status lists are available from the parent work, use them
        if not self.activity and self.business_head.work:
            activities = self.business_head.work.get_activity_list()
            if activities and activities[0]:
                self.activity = activities[0].upper() if isinstance(activities[0], str) else str(activities[0]).upper()

        if not self.activity_status and self.business_head.work:
            statuses = self.business_head.work.get_status_list()
            if statuses and statuses[0]:
                self.activity_status = statuses[0].upper() if isinstance(statuses[0], str) else str(statuses[0]).upper()


        # NEW ENHANCEMENT: Update last_confirmation_level and date when any confirmation changes
        if self.assigned_user_confirmed and not self.last_confirmation_level:
            self.last_confirmation_level = 'Worker'
            self.last_confirmation_date = timezone.now()
        elif self.manager_confirmed and self.last_confirmation_level != 'Manager':
            self.last_confirmation_level = 'Manager'
            self.last_confirmation_date = timezone.now()
        elif self.customer_confirmed and self.last_confirmation_level != 'Customer':
            self.last_confirmation_level = 'Customer'
            self.last_confirmation_date = timezone.now()
        elif self.accountant_confirmed and self.last_confirmation_level != 'Accountant':
            self.last_confirmation_level = 'Accountant'
            self.last_confirmation_date = timezone.now()

        super().save(*args, **kwargs)

        # NEW ENHANCEMENT: Property to check if deletion is allowed

    @property
    def allow_deletion(self):
        """
        Allow deletion only if:
        - No manager confirmation exists
        - No accountant confirmation exists
        - Customer confirmation doesn't block deletion
        """
        return not (self.manager_confirmed or self.accountant_confirmed)

    # NEW ENHANCEMENT: Property to check if any confirmation exists
    @property
    def has_any_confirmation(self):
        return any([
            self.assigned_user_confirmed,
            self.manager_confirmed,
            self.customer_confirmed,
            self.accountant_confirmed
        ])

class BusinessWorkHeadConfirmationForPayRoll(models.Model):
    """
    Table to store activity confirmations for payroll processing
    """
    CONFIRMATION_LEVELS = [
        ('Worker', 'Worker'),
        ('Manager', 'Manager'),
        ('Customer', 'Customer'),
        ('Accountant', 'Accountant'),
    ]

    # Mandatory fields
    date_of_confirmation = models.DateField(verbose_name="Date of Confirmation")
    activity = models.CharField(max_length=500, verbose_name="Activity Description")  # CHANGED: TextField to CharField
    activity_status = models.CharField(max_length=255, verbose_name="Activity Status")
    business_head = models.ForeignKey(
        BusinessWorkHead,
        on_delete=models.CASCADE,
        related_name='payroll_confirmations'
    )
    profile_confirmation = models.BooleanField(
        default=False,
        verbose_name="Business Head Profile Confirmation"
    )
    count = models.PositiveIntegerField(
        default=0,
        verbose_name="Activity Count for Month"
    )

    # Level 1 Confirmation (Optional)
    l1_confirmation = models.BooleanField(default=False, verbose_name="L1 Confirmation")
    l1_confirmed_by = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='l1_confirmations'
    )
    l1_confirmed_date = models.DateTimeField(null=True, blank=True, verbose_name="L1 Confirmed Date")

    # Level 2 Confirmation (Optional - Customer/Lead)
    l2_confirmation = models.BooleanField(default=False, verbose_name="L2 Confirmation")
    l2_confirmed_date = models.DateTimeField(null=True, blank=True, verbose_name="L2 Confirmed Date")

    # Level 3 Confirmation (Optional)
    l3_confirmation = models.BooleanField(default=False, verbose_name="L3 Confirmation")
    l3_confirmed_by = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='l3_confirmations'
    )
    l3_confirmed_date = models.DateTimeField(null=True, blank=True, verbose_name="L3 Confirmed Date")

    # Additional fields
    confirmed_date = models.DateTimeField(auto_now_add=True, verbose_name="Overall Confirmed Date")
    last_confirmed_level = models.CharField(
        max_length=20,
        choices=CONFIRMATION_LEVELS,
        blank=True,
        null=True,
        verbose_name="Last Confirmation Level"
    )

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Business Work Head Confirmation for Payroll"
        verbose_name_plural = "Business Work Head Confirmations for Payroll"
        ordering = ['-date_of_confirmation', 'business_head']
        indexes = [
            models.Index(fields=['date_of_confirmation', 'business_head']),
            models.Index(fields=['activity_status']),
        ]
        # CHANGED: Removed TextField from unique_together, using CharField instead
        unique_together = ['date_of_confirmation', 'business_head', 'activity', 'activity_status']

    def __str__(self):
        return f"{self.date_of_confirmation} - {self.business_head} - {self.activity_status} (Count: {self.count})"

    def clean(self):
        """Validate confirmation dependencies"""
        if self.l1_confirmation and not self.l1_confirmed_date:
            raise ValidationError("L1 confirmed date is required when L1 confirmation is True")

        if self.l2_confirmation and not self.l2_confirmed_date:
            raise ValidationError("L2 confirmed date is required when L2 confirmation is True")

        if self.l3_confirmation and not self.l3_confirmed_date:
            raise ValidationError("L3 confirmed date is required when L3 confirmation is True")

        # Profile confirmation is mandatory
        if not self.profile_confirmation:
            raise ValidationError("Profile confirmation is mandatory")

        # Truncate activity if it exceeds max length
        if len(self.activity) > 500:
            self.activity = self.activity[:497] + "..."


class AptiboTeamOperations(models.Model):
    OPERATION_CHOICES = [
        ('team_operation', 'Team Operation'),
        ('password_reset', 'Password Reset'),
    ]

    STATUS_CHOICES = [
        ('requested', 'Requested'),
        ('cancelled', 'Cancelled'),
        ('left', 'Left'),
        ('accepted', 'Accepted'),
    ]

    aptibo_business = models.ForeignKey(
        AptiboBusiness,
        on_delete=models.CASCADE,
        related_name='team_operations'
    )
    username = models.CharField(max_length=150)
    first_name = models.CharField(max_length=100)
    roles = models.JSONField(default=list)
    phone = models.CharField(max_length=15)
    password = models.CharField(max_length=128)
    staff_approval = models.BooleanField(default=False)
    owner_approval = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='requested')
    desc = models.TextField(blank=True, null=True)
    created_date = models.DateTimeField(auto_now_add=True)
    operation = models.CharField(max_length=20, choices=OPERATION_CHOICES)



    class Meta:
        verbose_name = "Aptibo Team Operation"
        verbose_name_plural = "Aptibo Team Operations"
        ordering = ['-created_date']
        # Add unique constraints for phone and username
        constraints = [
            models.UniqueConstraint(
                fields=['phone'],
                name='unique_phone_team_operation',
                condition=models.Q(status__in=['requested', 'accepted'])
            ),
            models.UniqueConstraint(
                fields=['username'],
                name='unique_username_team_operation',
                condition=models.Q(status__in=['requested', 'accepted'])
            )
        ]

    def __str__(self):
        return f"{self.aptibo_business.business_name} - {self.username} - {self.get_operation_display()}"

    def clean(self):
        """
        Custom validation to ensure phone and username uniqueness
        for active records (not cancelled or left)
        """
        super().clean()

        # Check for duplicate phone in active records
        if self.status in ['requested', 'accepted']:
            phone_query = AptiboTeamOperations.objects.filter(
                phone=self.phone,
                status__in=['requested', 'accepted']
            )
            if self.pk:
                phone_query = phone_query.exclude(pk=self.pk)

            if phone_query.exists():
                raise ValidationError({
                    'phone': 'A team operation with this phone number already exists.'
                })

        # Check for duplicate username in active records
        if self.status in ['requested', 'accepted']:
            username_query = AptiboTeamOperations.objects.filter(
                username=self.username,
                status__in=['requested', 'accepted']
            )
            if self.pk:
                username_query = username_query.exclude(pk=self.pk)

            if username_query.exists():
                raise ValidationError({
                    'username': 'A team operation with this username already exists.'
                })


class AptiboTeamOperationsLog(models.Model):
    team_operation = models.ForeignKey(
        AptiboTeamOperations,
        on_delete=models.CASCADE,
        related_name='operation_logs'
    )
    operation_detail = models.JSONField(default=dict)
    created_date = models.DateTimeField(auto_now_add=True)
    performed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='performed_team_operations'
    )
    notes = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Aptibo Team Operation Log"
        verbose_name_plural = "Aptibo Team Operation Logs"
        ordering = ['-created_date']

    def __str__(self):
        return f"Log for {self.team_operation} at {self.created_date}"


# Create your models here.
class Batch(models.Model):
    BATCH_STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('paused', 'Paused'),
        ('archived', 'Archived'),
    ]

    batch_name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=BATCH_STATUS_CHOICES, default='active')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='batch_created')
    updated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='batch_updated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    valid_from = models.DateField()
    valid_to = models.DateField()
    primary_responsible_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='primary_batches')
    description = models.TextField(blank=True, null=True)
    leads = models.ManyToManyField('Lead', through='BatchLead', blank=True)

    def __str__(self):
        return self.batch_name


class BatchResponsibleUser(models.Model):
    ROLE_CHOICES = [
        ('manager', 'Manager'),
        ('agent', 'Agent'),
        ('supervisor', 'Supervisor'),
        ('reviewer', 'Reviewer'),
    ]

    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    assigned_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('batch', 'user')

    def __str__(self):
        return f"{self.user.username} - {self.role}"


class BatchLead(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    lead = models.ForeignKey('Lead', on_delete=models.CASCADE)
    added_by = models.ForeignKey(User, on_delete=models.CASCADE)
    added_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ('batch', 'lead')

    def __str__(self):
        return f"{self.lead.name} in {self.batch.batch_name}"


# Add to models.py
class ActivityConfirmation(models.Model):
    CONFIRMATION_STATUS = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('rejected', 'Rejected'),
    ]

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='activity_confirmations'
    )
    month = models.PositiveSmallIntegerField()  # 1-12
    year = models.PositiveSmallIntegerField()
    activity_status = models.TextField(blank=True, null=True)
    self_confirmation = models.CharField(max_length=20, choices=CONFIRMATION_STATUS, default='pending')
    self_comments = models.TextField(blank=True, null=True)
    self_confirmation_date = models.DateTimeField(null=True, blank=True)
    level2_confirmation = models.CharField(max_length=20, choices=CONFIRMATION_STATUS, default='pending')
    level2_comments = models.TextField(blank=True, null=True)
    level2_confirmation_date = models.DateTimeField(null=True, blank=True)
    level2_confirmed_by = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='level2_confirmations'
    )
    finalised = models.BooleanField(default=False)
    finalised_date = models.DateTimeField(null=True, blank=True)
    finalised_by = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='finalised_confirmations'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('profile', 'month', 'year')
        verbose_name = "Activity Confirmation"
        verbose_name_plural = "Activity Confirmations"
        ordering = ['-year', '-month', 'profile__user__username']

    def __str__(self):
        return f"{self.profile.user.username} - {self.month}/{self.year}"


class ActivityConfirmationLog(models.Model):
    ACTION_CHOICES = [
        ('create', 'Create'),
        ('update', 'Update'),
        ('self_confirm', 'Self Confirm'),
        ('level2_confirm', 'Level 2 Confirm'),
        ('finalise', 'Finalise'),
    ]

    activity_confirmation = models.ForeignKey(
        ActivityConfirmation,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    changed_by = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    changes = models.JSONField(default=dict)  # Store field changes
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Activity Confirmation Log"
        verbose_name_plural = "Activity Confirmation Logs"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_action_display()} for {self.activity_confirmation}"



class aptibo_challange_data(models.Model):
    """
    Table to store challenge data with mobile number, name, product info
    """
    mobile_number = models.CharField(max_length=15)
    name = models.CharField(max_length=100)
    product_name = models.CharField(max_length=255)
    product_description = models.TextField(blank=True, null=True)
    data_msg = models.TextField(blank=True)

    created_dt = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Aptibo Challenge Data"
        verbose_name_plural = "Aptibo Challenge Data"
        ordering = ['-created_dt']

    def __str__(self):
        return f"{self.name} - {self.product_name}"


class aptibo_contest_data(models.Model):
    """
    Table to store contest data with mobile number, questions and options
    """
    mobile_number = models.CharField(max_length=15)
    name = models.CharField(max_length=100)
    problem=models.TextField(blank=True, null=True)
    question_id = models.TextField(default='0', null=False)
    question = models.TextField(blank=True, null=True)
    opt1 = models.BooleanField(default=False)
    opt2 = models.BooleanField(default=False)
    opt3 = models.BooleanField(default=False)
    opt4 = models.BooleanField(default=False)
    opt5 = models.BooleanField(default=False)
    data_msg = models.TextField(blank=True)

    created_dt = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Aptibo Contest Data"
        verbose_name_plural = "Aptibo Contest Data"
        ordering = ['-created_dt']

    def __str__(self):
        return f"{self.name} - Q{self.question_id}"

class Visitors(models.Model):
    """
       Table to store visitor information
       """
    name = models.CharField(max_length=100, blank=True, null=True)
    mobile = models.CharField(max_length=15)
    desc = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    update_count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Visitor"
        verbose_name_plural = "Visitors"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name or 'Anonymous'} - {self.mobile}"

class Visitor_Prebook(models.Model):
    """
       Table to store visitor information
       """
    name = models.CharField(max_length=100, blank=True, null=True)
    mobile = models.CharField(max_length=15)
    desc = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    update_count = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "VisitorPrebook"
        verbose_name_plural = "VisitorsVisitorPrebook"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name or 'Anonymous'} - {self.mobile}"


class VisitorMessages(models.Model):
    """
    Table to store messages from visitors referenced with Visitor table
    """
    MESSAGE_TYPE_CHOICES = [
        ('txt', 'txt'),
        ('img', 'img'),
        ('audio', 'audio'),
        ('other', 'other'),
    ]

    visitor = models.ForeignKey(
        'Visitors',
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name="Visitor",
        help_text="Reference to the visitor who sent the message"
    )

    message_str = models.TextField(
        verbose_name="Message Content",
        help_text="The actual message content from the visitor"
    )

    type = models.CharField(
        max_length=20,
        choices=MESSAGE_TYPE_CHOICES,
        default='general',
        verbose_name="Message Type",
        help_text="Category of the message"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Created At",
        help_text="Automatically set when message is created"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Updated At",
        help_text="Automatically updated when message is modified"
    )

    class Meta:
        verbose_name = "Visitor Message"
        verbose_name_plural = "Visitor Messages"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['visitor', 'created_at']),
            models.Index(fields=['type', 'created_at']),
            models.Index(fields=['created_at']),
        ]
        db_table = 'visitor_messages'

    def __str__(self):
        visitor_name = self.visitor.name or 'Anonymous'
        message_preview = self.message_str[:50] + "..." if len(self.message_str) > 50 else self.message_str
        return f"{visitor_name} - {self.get_type_display()} - {message_preview}"

    def save(self, *args, **kwargs):
        """
        Custom save method to ensure data integrity
        """
        # Ensure message string is not empty
        if not self.message_str or not self.message_str.strip():
            raise ValueError("Message content cannot be empty")

        # Trim whitespace from message
        self.message_str = self.message_str.strip()

        super().save(*args, **kwargs)

    @property
    def visitor_name(self):
        """Convenience property to get visitor name"""
        return self.visitor.name or 'Anonymous'

    @property
    def visitor_mobile(self):
        """Convenience property to get visitor mobile"""
        return self.visitor.mobile

    @property
    def message_preview(self):
        """Get a shortened preview of the message"""
        return self.message_str[:100] + "..." if len(self.message_str) > 100 else self.message_str

##### THE APTIBOSHIP/APTICAR/APTIYOS DATA STRUCTURE STARTS HERE ############

class aptibo_aptiboship_data(models.Model):
    """
    Table to store contest data with mobile number, questions and options
    """
    mobile_number = models.CharField(max_length=15)
    name = models.CharField(max_length=100)
    problem=models.TextField(blank=True, null=True)
    question_id = models.TextField(default='0', null=False)
    question = models.TextField(blank=True, null=True)
    opt1 = models.BooleanField(default=False)
    opt2 = models.BooleanField(default=False)
    opt3 = models.BooleanField(default=False)
    opt4 = models.BooleanField(default=False)
    opt5 = models.BooleanField(default=False)
    data_msg = models.TextField(blank=True)

    created_dt = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Aptiboship Data"
        verbose_name_plural = "Aptiboship Data"
        ordering = ['-created_dt']

    def __str__(self):
        return f"{self.name} - Q{self.question_id}"


class AptiboshipProgramStage(models.Model):
    """
    Master table for Aptiboship program stages
    """
    STAGE_CHOICES = [
        ('registration', 'Registration'),
        ('introduction', 'Introduction'),
        ('marketing', 'Marketing'),
        ('sales', 'Sales'),
        ('accounts', 'Accounts'),
        ('operation', 'Operation'),
        ('hr', 'HR'),
        ('rnd', 'R&D'),
        ('management', 'Management'),
        ('ownership', 'Ownership'),
        ('certification', 'Certification'),
        ('ready', 'Ready'),
    ]

    stage_code = models.CharField(max_length=20, choices=STAGE_CHOICES, unique=True)
    stage_name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Aptiboship Program Stage"
        verbose_name_plural = "Aptiboship Program Stages"
        ordering = ['display_order']

    def __str__(self):
        return f"{self.stage_name} ({self.stage_code})"


class AptiboshipBusinessStage(models.Model):
    """
    Tracks current stage and progress for each AptiboBusiness in Aptiboship program
    """
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('pending', 'Pending'),
        ('on_hold', 'On Hold'),
    ]

    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.CASCADE,
        related_name='aptiboship_stages'
    )
    program_stage = models.ForeignKey(
        AptiboshipProgramStage,
        on_delete=models.CASCADE,
        related_name='business_stages'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')

    # Stage timing
    stage_start_date = models.DateTimeField(default=timezone.now)
    stage_completed_date = models.DateTimeField(null=True, blank=True)

    # Duration tracking
    days_taken = models.PositiveIntegerField(default=0, help_text="Days taken to complete this stage")
    estimated_duration = models.PositiveIntegerField(default=0, help_text="Estimated days for this stage")

    # Approval and completion
    is_approved_by_business = models.BooleanField(default=False)
    approved_date = models.DateTimeField(null=True, blank=True)
    is_marked_completed_by_system = models.BooleanField(default=False)
    completed_date = models.DateTimeField(null=True, blank=True)

    # Additional info
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aptiboship Business Stage"
        verbose_name_plural = "Aptiboship Business Stages"
        unique_together = ['aptibo_business', 'program_stage']
        ordering = ['program_stage__display_order']

    def __str__(self):
        return f"{self.aptibo_business.business_name} - {self.program_stage.stage_name} ({self.status})"

    def save(self, *args, **kwargs):
        # Calculate days taken if stage is completed
        if self.status == 'completed' and self.stage_completed_date and self.stage_start_date:
            delta = self.stage_completed_date - self.stage_start_date
            self.days_taken = delta.days

        super().save(*args, **kwargs)


class AptiboshipStageCommunication(models.Model):
    """
    Stores communications between system and business for each stage
    """
    COMMUNICATION_TYPE_CHOICES = [
        ('system_to_business', 'System to Business'),
        ('business_to_system', 'Business to System'),
        ('internal_note', 'Internal Note'),
    ]

    business_stage = models.ForeignKey(
        AptiboshipBusinessStage,
        on_delete=models.CASCADE,
        related_name='communications'
    )
    communication_type = models.CharField(max_length=20, choices=COMMUNICATION_TYPE_CHOICES)
    subject = models.CharField(max_length=255)
    message = models.TextField()

    # Reference to AptiboBusinessUser for business communications
    aptibo_business_user = models.ForeignKey(
        'AptiboBusinessUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='aptiboship_communications'
    )

    # Reference to aptibo_aptiboship_data if this communication originated from there
    aptiboship_data = models.ForeignKey(
        'aptibo_aptiboship_data',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='stage_communications'
    )

    # Additional metadata
    is_plan_related = models.BooleanField(default=False)
    requires_response = models.BooleanField(default=False)
    responded = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='aptiboship_communications'
    )

    class Meta:
        verbose_name = "Aptiboship Stage Communication"
        verbose_name_plural = "Aptiboship Stage Communications"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.business_stage} - {self.subject}"


class AptiboshipStagePlan(models.Model):
    """
    Stores plans created for each stage that need business approval
    """
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
    ]

    business_stage = models.ForeignKey(
        AptiboshipBusinessStage,
        on_delete=models.CASCADE,
        related_name='stage_plans'
    )
    plan_name = models.CharField(max_length=255)
    plan_description = models.TextField()
    objective = models.TextField(
        blank=True,
        null=True,
        help_text="Main objective or goal of this plan"
    )

    plan_details = models.JSONField(default=dict, help_text="Structured plan data")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')

    # Approval tracking
    submitted_date = models.DateTimeField(null=True, blank=True)
    approved_by_business = models.BooleanField(default=False)
    approved_date = models.DateTimeField(null=True, blank=True)
    completed_by_system = models.BooleanField(default=False)
    completed_date = models.DateTimeField(null=True, blank=True)

    # Additional info
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aptiboship Stage Plan"
        verbose_name_plural = "Aptiboship Stage Plans"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.business_stage} - {self.plan_name} ({self.status})"


class AptiboshipStageProgress(models.Model):
    """
    Tracks overall progress and history of stage completions
    """
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.CASCADE,
        related_name='aptiboship_progress'
    )
    current_stage = models.ForeignKey(
        AptiboshipProgramStage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='current_businesses'
    )
    overall_progress = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text="Overall progress percentage (0-100)"
    )
    total_stages_completed = models.PositiveIntegerField(default=0)
    total_days_taken = models.PositiveIntegerField(default=0)

    # Program status
    program_status = models.CharField(
        max_length=20,
        choices=[
            ('active', 'Active'),
            ('completed', 'Completed'),
            ('on_hold', 'On Hold'),
            ('dropped', 'Dropped'),
        ],
        default='active'
    )

    program_start_date = models.DateTimeField(default=timezone.now)
    program_completed_date = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    planning_checklist = models.JSONField(
        default=dict,
        blank=True,
        null=True,
        help_text="Stores planning stage checklist completion status"
    )

    planning_checklist_updated = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When the planning checklist was last updated"
    )

    class Meta:
        verbose_name = "Aptiboship Stage Progress"
        verbose_name_plural = "Aptiboship Stage Progress"

    def __str__(self):
        return f"{self.aptibo_business.business_name} - Progress: {self.overall_progress}%"

    def save(self, *args, **kwargs):
        # Calculate overall progress based on completed stages
        total_stages = AptiboshipProgramStage.objects.filter(is_active=True).count()
        if total_stages > 0:
            self.overall_progress = (self.total_stages_completed / total_stages) * 100

        super().save(*args, **kwargs)


##### THE APTIBOSHIP/APTICAR/APTIYOS DATA STRUCTURE CONTINUES HERE ############

class AptiboshipProgramStageFiles(models.Model):
    """
    Stores multiple files related to each Aptiboship program stage
    """
    program_stage = models.ForeignKey(
        AptiboshipProgramStage,
        on_delete=models.CASCADE,
        related_name='stage_files'
    )
    product_code = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        choices=[
            ('lead_management', 'Lead/Customer/Enquiry Management'),
            ('billing_fa', 'Billing and FA'),
            ('work_attendance', 'Work/Attendance Management'),
        ]
    )

    # File fields
    media_file = models.FileField(
        upload_to='aptiboship/stage_files/',
        blank=True,
        null=True,
        help_text="Upload any media file related to this stage"
    )

    video_link = models.CharField(max_length=500, blank=True, null=True)
    document_link = models.CharField(max_length=500, blank=True, null=True)

    # Display control fields
    is_show_for_aptiboship_only = models.BooleanField(
        default=False,
        help_text="Show this file only for Aptiboship program participants"
    )
    is_show_for_existing = models.BooleanField(
        default=True,
        help_text="Show this file for existing businesses"
    )

    # Additional metadata
    file_name = models.CharField(max_length=255, blank=True, null=True)
    file_description = models.TextField(blank=True, null=True)
    file_type = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="File type (e.g., video, document, image, etc.)"
    )

    # Ordering and activation
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aptiboship Program Stage File"
        verbose_name_plural = "Aptiboship Program Stage Files"
        ordering = ['program_stage', 'display_order', 'created_at']

    def __str__(self):
        return f"{self.program_stage.stage_name} - {self.file_name or 'Unnamed File'}"


class AptiboPlanBook(models.Model):
    """
    Stores detailed plan components for Aptiboship stage plans
    """
    COMPONENT_TYPE_CHOICES = [
        ('task', 'Task'),
        ('milestone', 'Milestone'),
        ('deliverable', 'Deliverable'),
        ('review', 'Review'),
        ('approval', 'Approval'),
        ('training', 'Training'),
        ('documentation', 'Documentation'),
    ]

    COMPONENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('on_hold', 'On Hold'),
        ('cancelled', 'Cancelled'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    stage_plan = models.ForeignKey(
        AptiboshipStagePlan,
        on_delete=models.CASCADE,
        related_name='plan_books'
    )

    # Component details
    plan_component_name = models.CharField(max_length=255)
    plan_component_type = models.CharField(
        max_length=20,
        choices=COMPONENT_TYPE_CHOICES,
        default='task'
    )
    plan_component_code = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        help_text="Unique code for this plan component"
    )

    # Time estimation
    estimated_time_days = models.PositiveIntegerField(
        default=0,
        help_text="Estimated time to complete this component in days"
    )

    # Status tracking
    component_status = models.CharField(
        max_length=20,
        choices=COMPONENT_STATUS_CHOICES,
        default='pending'
    )
    component_status_comment = models.TextField(
        blank=True,
        null=True,
        help_text="Comments about the current status"
    )

    # Activation and timing
    activated_date = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When this component was activated/started"
    )
    business_activity_note = models.TextField(
        blank=True,
        null=True,
        verbose_name="Business Activity Note",
        help_text="Notes/description/summary of activity done during schedule"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aptibo Plan Book"
        verbose_name_plural = "Aptibo Plan Books"
        ordering = ['stage_plan', 'created_at']
        indexes = [
            models.Index(fields=['stage_plan', 'component_status']),
            models.Index(fields=['plan_component_code']),
        ]

    def __str__(self):
        return f"{self.stage_plan.plan_name} - {self.plan_component_name} ({self.component_status})"

    def save(self, *args, **kwargs):
        # Set activated date when status changes to in_progress
        if self.component_status == 'in_progress' and not self.activated_date:
            self.activated_date = timezone.now()

        # Generate component code if not provided
        if not self.plan_component_code:
            base_code = f"PLAN_{self.stage_plan.id}_{self.plan_component_type.upper()}"
            count = AptiboPlanBook.objects.filter(
                stage_plan=self.stage_plan,
                plan_component_type=self.plan_component_type
            ).count()
            self.plan_component_code = f"{base_code}_{count + 1:03d}"

        super().save(*args, **kwargs)


class AptiboPlanBookUpdateLog(models.Model):
    """
    Auto-updated log for tracking changes to AptiboPlanBook records
    """
    plan_book = models.ForeignKey(
        AptiboPlanBook,
        on_delete=models.CASCADE,
        related_name='update_logs'
    )

    # Optional reference to business user who made the update
    updated_by_business_user = models.ForeignKey(
        AptiboBusinessUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='plan_book_updates'
    )

    # Change details
    field_changed = models.CharField(max_length=100)
    old_value = models.TextField(blank=True, null=True)
    new_value = models.TextField(blank=True, null=True)

    # Change description
    change_description = models.TextField(
        blank=True,
        null=True,
        help_text="Description of what was changed and why"
    )

    # Metadata
    change_type = models.CharField(
        max_length=20,
        choices=[
            ('create', 'Create'),
            ('update', 'Update'),
            ('status_change', 'Status Change'),
            ('delete', 'Delete'),
        ],
        default='update'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Aptibo Plan Book Update Log"
        verbose_name_plural = "Aptibo Plan Book Update Logs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['plan_book', 'created_at']),
            models.Index(fields=['updated_by_business_user', 'created_at']),
        ]

    def __str__(self):
        return f"Update for {self.plan_book.plan_component_name} at {self.created_at}"


# Add signals to automatically create update logs for AptiboPlanBook changes
@receiver(models.signals.post_save, sender=AptiboPlanBook)
def create_plan_book_update_log(sender, instance, created, **kwargs):
    """
    Automatically create update log when AptiboPlanBook is saved
    """
    if created:
        change_type = 'create'
        field_changed = 'Record Created'
        old_value = None
        new_value = f"Created {instance.plan_component_name}"
    else:
        change_type = 'update'
        # For simplicity, we log general update. For detailed field tracking,
        # you might want to use django-simple-history or similar package
        field_changed = 'General Update'
        old_value = 'Previous state'
        new_value = 'Updated state'

    AptiboPlanBookUpdateLog.objects.create(
        plan_book=instance,
        field_changed=field_changed,
        old_value=old_value,
        new_value=new_value,
        change_type=change_type,
        change_description=f"Plan book component {instance.plan_component_name} was {change_type}d"
    )


@receiver(models.signals.pre_save, sender=AptiboPlanBook)
def track_plan_book_changes(sender, instance, **kwargs):
    """
    Track specific field changes for AptiboPlanBook (basic implementation)
    For detailed field-level tracking, consider using django-simple-history
    """
    if instance.pk:
        try:
            old_instance = AptiboPlanBook.objects.get(pk=instance.pk)

            # Check for status changes
            if old_instance.component_status != instance.component_status:
                AptiboPlanBookUpdateLog.objects.create(
                    plan_book=instance,
                    field_changed='component_status',
                    old_value=old_instance.component_status,
                    new_value=instance.component_status,
                    change_type='status_change',
                    change_description=f"Status changed from {old_instance.component_status} to {instance.component_status}"
                )

        except AptiboPlanBook.DoesNotExist:
            pass


class AptiboCommunity_Questions(models.Model):
    QUESTION_CATEGORY_CHOICES = [
        ('planning', 'Planning Stage'),
        ('started', 'Started Stage'),
        ('general', 'General'),
    ]

    QUESTION_TYPE_CHOICES = [
        ('text', 'Text Answer'),
        ('single_select', 'Single Select'),
        ('multi_select', 'Multiple Select'),
    ]

    question_malayalam = models.TextField(verbose_name="Question in Malayalam")
    question_english = models.TextField(verbose_name="Question in English")
    category = models.CharField(
        max_length=20,
        choices=QUESTION_CATEGORY_CHOICES,
        default='general'
    )
    question_type = models.CharField(
        max_length=20,
        choices=QUESTION_TYPE_CHOICES,
        default='text'
    )
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aptibo Community Question"
        verbose_name_plural = "Aptibo Community Questions"
        ordering = ['category', 'display_order']

    def __str__(self):
        return f"{self.category} - {self.question_english[:50]}..."


class AptiboCommunity_QuestionOptions(models.Model):
    question = models.ForeignKey(
        AptiboCommunity_Questions,
        on_delete=models.CASCADE,
        related_name='options'
    )
    option_text = models.CharField(max_length=255)
    option_value = models.CharField(max_length=100)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Question Option"
        verbose_name_plural = "Question Options"
        ordering = ['question', 'display_order']

    def __str__(self):
        return f"{self.question.question_english[:30]} - {self.option_text}"


class AptiboCommunity_Answers(models.Model):
    mobile = models.CharField(max_length=15, db_index=True)
    question = models.ForeignKey(
        AptiboCommunity_Questions,
        on_delete=models.CASCADE,
        related_name='answers'
    )
    answer_text = models.TextField(verbose_name="Answer Given")
    selected_options = models.JSONField(
        default=list,
        blank=True,
        help_text="Store selected option values for select-type questions"
    )
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Aptibo Community Answer"
        verbose_name_plural = "Aptibo Community Answers"
        unique_together = ['mobile', 'question']
        ordering = ['-answered_at']

    def __str__(self):
        return f"{self.mobile} - {self.answer_text[:30]}..."

class AptibotTrainingBooking(models.Model):
    """
    Table to store Aptibot training bookings
    """
    aptibo_business_community = models.ForeignKey(
        AptiboBusinessCommunity,
        on_delete=models.CASCADE,
        related_name='training_bookings'
    )
    booking_date = models.DateField()
    booking_time = models.CharField(
        max_length=10,
        choices=[('11:30', '11:30 AM'), ('14:30', '2:30 PM')]
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('scheduled', 'Scheduled'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled')
        ],
        default='scheduled'
    )
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Aptibot Training Booking"
        verbose_name_plural = "Aptibot Training Bookings"
        ordering = ['booking_date', 'booking_time']

    def __str__(self):
        return f"{self.aptibo_business_community.name} - {self.booking_date} {self.booking_time}"


######## APTIBOSHIP/APTICAR/APTIYOS CODE ENDS HERE #########




## PROMIS KNOWLDGE BASE

class KnowledgeBaseFolder(models.Model):
    """
    Table to store folder details for knowledge base files
    """
    FOLDER_TYPE_CHOICES = [
        ('public_files', 'Public Files'),
        ('company_files', 'Company Files'),
        ('general', 'General'),
    ]

    name = models.CharField(max_length=255)
    folder_type = models.CharField(max_length=20, choices=FOLDER_TYPE_CHOICES, default='general')
    description = models.TextField(blank=True, null=True)

    # Optional link to AptiboBusiness (can be without business)
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.CASCADE,
        related_name='knowledge_folders',
        null=True,
        blank=True
    )

    # Reference to profile who created the folder
    created_by = models.ForeignKey(
        'Profile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_knowledge_folders'
    )

    parent_folder = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='sub_folders'
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Knowledge Base Folder"
        verbose_name_plural = "Knowledge Base Folders"
        ordering = ['name']
        unique_together = ['name', 'aptibo_business', 'parent_folder']

    def __str__(self):
        business_name = self.aptibo_business.business_name if self.aptibo_business else "General"
        return f"{self.name} - {business_name}"

    @property
    def full_path(self):
        """Generate full folder path"""
        path = []
        current = self
        while current:
            path.insert(0, current.name)
            current = current.parent_folder
        return "/".join(path)


class KnowledgeBaseFile(models.Model):
    """
    Table to store file details for knowledge base
    """
    FILE_TYPE_CHOICES = [
        ('pdf', 'PDF'),
        ('doc', 'Word Document'),
        ('docx', 'Word Document'),
        ('txt', 'Text File'),
        ('csv', 'CSV File'),  # ENHANCEMENT: Add CSV support
        ('xls', 'Excel File'),  # ENHANCEMENT: Add Excel support
        ('xlsx', 'Excel File'),
        ('other', 'Other'),
    ]

    STATUS_CHOICES = [
        ('processing', 'Processing'),
        ('ready', 'Ready for Search'),
        ('error', 'Error'),
        ('archived', 'Archived'),
    ]

    name = models.CharField(max_length=255)
    original_filename = models.CharField(max_length=255)
    file_type = models.CharField(max_length=10, choices=FILE_TYPE_CHOICES)
    file_size = models.PositiveIntegerField(help_text="File size in bytes")

    # File storage path (relative path in storage)
    file_path = models.CharField(max_length=500)

    # Folder reference
    folder = models.ForeignKey(
        KnowledgeBaseFolder,
        on_delete=models.CASCADE,
        related_name='files'
    )

    # Optional link to AptiboBusiness (can be without business)
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.CASCADE,
        related_name='knowledge_files',
        null=True,
        blank=True
    )

    # Reference to profile who uploaded the file
    uploaded_by = models.ForeignKey(
        'Profile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_knowledge_files'
    )

    # OpenAI integration fields
    openai_file_id = models.CharField(max_length=100, blank=True, null=True,
                                      help_text="OpenAI File ID for vector search")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='processing')
    processing_error = models.TextField(blank=True, null=True, help_text="Error message if processing failed")

    # Metadata
    description = models.TextField(blank=True, null=True)
    tags = models.JSONField(default=list, blank=True, help_text="List of tags for better search")

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(blank=True, null=True)

    whatsapp_message = models.ForeignKey(
        'Message',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='knowledge_files',
        help_text="Original WhatsApp message if this file came from WhatsApp"
    )
    document_expiry = models.DateTimeField(
        blank=True,
        null=True,
        help_text="Optional expiry date for this document"
    )

    class Meta:
        verbose_name = "Knowledge Base File"
        verbose_name_plural = "Knowledge Base Files"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.get_file_type_display()})"

    @property
    def full_file_path(self):
        """Get the full file path including folder structure"""
        folder_path = self.folder.full_path if self.folder else ""
        return f"{folder_path}/{self.file_path}" if folder_path else self.file_path

    @property
    def is_searchable(self):
        """Check if file is ready for OpenAI search"""
        return self.status == 'ready' and self.openai_file_id is not None


class KnowledgeBaseSearchLog(models.Model):
    """
    Table to log search queries and responses for analytics
    """
    file = models.ForeignKey(
        KnowledgeBaseFile,
        on_delete=models.CASCADE,
        related_name='search_logs',
        null=True,
        blank=True
    )

    # Optional business context
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='knowledge_search_logs'
    )

    query = models.TextField(help_text="User's search query")
    response = models.TextField(help_text="OpenAI response")
    response_time = models.FloatField(help_text="Response time in seconds")

    # User context
    searched_by = models.ForeignKey(
        'Profile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='knowledge_searches'
    )

    # OpenAI metadata
    openai_model = models.CharField(max_length=50, blank=True, null=True)
    openai_usage = models.JSONField(default=dict, blank=True, help_text="OpenAI usage statistics")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Knowledge Base Search Log"
        verbose_name_plural = "Knowledge Base Search Logs"
        ordering = ['-created_at']

    def __str__(self):
        query_preview = self.query[:50] + "..." if len(self.query) > 50 else self.query
        return f"Search: {query_preview}"


class KnowledgeBaseFileChunk(models.Model):
    """
    Optional table to store file chunks for better search performance
    """
    file = models.ForeignKey(
        KnowledgeBaseFile,
        on_delete=models.CASCADE,
        related_name='chunks'
    )

    chunk_index = models.PositiveIntegerField()
    content = models.TextField(help_text="Text content of the chunk")
    token_count = models.PositiveIntegerField(help_text="Number of tokens in this chunk")

    # OpenAI vector embedding (optional - for advanced search)
    embedding = models.JSONField(null=True, blank=True, help_text="Vector embedding from OpenAI")

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Knowledge Base File Chunk"
        verbose_name_plural = "Knowledge Base File Chunks"
        unique_together = ['file', 'chunk_index']
        ordering = ['file', 'chunk_index']

    def __str__(self):
        return f"{self.file.name} - Chunk {self.chunk_index}"


# ENHANCEMENT 3: Suggestion Queries Table
class SuggestionQuery(models.Model):
    """
    Table to store suggested search queries for knowledge base
    """
    query = models.TextField(help_text="Suggested search query")
    description = models.TextField(blank=True, null=True, help_text="Description of the query")

    # Optional link to AptiboBusiness
    aptibo_business = models.ForeignKey(
        'AptiboBusiness',
        on_delete=models.CASCADE,
        related_name='suggestion_queries',
        null=True,
        blank=True
    )

    # Usage tracking
    usage_count = models.PositiveIntegerField(default=0, help_text="Number of times this query was used")
    last_used = models.DateTimeField(blank=True, null=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Suggestion Query"
        verbose_name_plural = "Suggestion Queries"
        ordering = ['-usage_count', 'query']

    def __str__(self):
        business_name = self.aptibo_business.business_name if self.aptibo_business else "General"
        return f"{self.query[:50]}... - {business_name}"