from django.db import IntegrityError
from .models import ReferralHeader, ReferralProgram, ReferralPayment, ReferralProgramAssignment


def create_referral_header(referral_data):
    """
    Creates a new ReferralHeader entry
    Required fields: name, phone, business_id
    Returns: (success: bool, message: str, instance: ReferralHeader or None)
    """
    required_fields = ['name', 'phone', 'business_id']
    missing_fields = [field for field in required_fields if field not in referral_data]

    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}", None

    try:
        referral = ReferralHeader.objects.create(
            name=referral_data['name'],
            phone=referral_data['phone'],
            business_id=referral_data['business_id'],
            address=referral_data.get('address', ''),
            bank_account_details=referral_data.get('bank_account_details', ''),
            preferred_payment_method=referral_data.get('preferred_payment_method', 'Bank'),
            owner_name=referral_data.get('owner_name', ''),
            owner_phone=referral_data.get('owner_phone', '')
        )
        return True, f"Referral header created successfully", referral
    except IntegrityError:
        return False, "Referral with this phone and business ID already exists", None
    except Exception as e:
        return False, f"Error creating referral header: {str(e)}", None


def create_referral_program(program_data):
    """
    Creates a new ReferralProgram entry
    Required fields: program_code, program_name, business_id, base_cost
    Returns: (success: bool, message: str, instance: ReferralProgram or None)
    """
    required_fields = ['program_code', 'program_name', 'business_id', 'base_cost']
    missing_fields = [field for field in required_fields if field not in program_data]

    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}", None

    try:
        program = ReferralProgram.objects.create(
            program_code=program_data['program_code'],
            program_name=program_data['program_name'],
            business_id=program_data['business_id'],
            base_cost=program_data['base_cost'],
            currency=program_data.get('currency', 'INR'),
            is_active=program_data.get('is_active', True)
        )
        return True, f"Referral program created successfully", program
    except IntegrityError:
        return False, "Program with this code already exists", None
    except Exception as e:
        return False, f"Error creating referral program: {str(e)}", None


def create_referral_payment(payment_data):
    """
    Creates a new ReferralPayment entry
    Required fields: referral_header_id, amount_paid, payment_date, reference_no
    Returns: (success: bool, message: str, instance: ReferralPayment or None)
    """
    required_fields = ['referral_header_id', 'amount_paid', 'payment_date', 'reference_no']
    missing_fields = [field for field in required_fields if field not in payment_data]

    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}", None

    try:
        referral_header = ReferralHeader.objects.get(id=payment_data['referral_header_id'])
    except ReferralHeader.DoesNotExist:
        return False, "Referral header not found", None

    try:
        referral_program = None
        if 'referral_program_id' in payment_data:
            referral_program = ReferralProgram.objects.get(id=payment_data['referral_program_id'])

        payment = ReferralPayment.objects.create(
            referral_header=referral_header,
            amount_paid=payment_data['amount_paid'],
            referral_program=referral_program,
            payment_mode=payment_data.get('payment_mode', 'Bank'),
            payment_date=payment_data['payment_date'],
            reference_no=payment_data['reference_no'],
            notes=payment_data.get('notes', '')
        )

        # Update referral header totals
        referral_header.total_paid += payment.amount_paid
        referral_header.balance = referral_header.total_eligible - referral_header.total_paid
        referral_header.save()

        return True, f"Payment recorded successfully", payment
    except Exception as e:
        return False, f"Error creating referral payment: {str(e)}", None


def create_referral_assignment(assignment_data):
    """
    Creates a new ReferralProgramAssignment entry
    Required fields: referral_program_id, referral_header_id, eligible_amount
    Returns: (success: bool, message: str, instance: ReferralProgramAssignment or None)
    """
    required_fields = ['referral_program_id', 'referral_header_id', 'eligible_amount']
    missing_fields = [field for field in required_fields if field not in assignment_data]

    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}", None

    try:
        referral_program = ReferralProgram.objects.get(id=assignment_data['referral_program_id'])
        referral_header = ReferralHeader.objects.get(id=assignment_data['referral_header_id'])
    except ReferralProgram.DoesNotExist:
        return False, "Referral program not found", None
    except ReferralHeader.DoesNotExist:
        return False, "Referral header not found", None

    try:
        assignment = ReferralProgramAssignment.objects.create(
            referral_program=referral_program,
            referral_header=referral_header,
            eligible_amount=assignment_data['eligible_amount'],
            creation_mode=assignment_data.get('creation_mode', 'Manual'),
            creation_reference_id=assignment_data.get('creation_reference_id', '')
        )

        # Update referral header totals
        referral_header.total_eligible += assignment.eligible_amount
        referral_header.balance = referral_header.total_eligible - referral_header.total_paid
        referral_header.save()

        return True, f"Program assignment created successfully", assignment
    except Exception as e:
        return False, f"Error creating program assignment: {str(e)}", None