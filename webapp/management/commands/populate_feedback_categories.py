# management/commands/populate_feedback_categories.py
from django.core.management.base import BaseCommand
from webapp.models import CustomerFeedbackCategory


class Command(BaseCommand):
    help = 'Populates CustomerFeedbackCategory with initial data if empty'

    def handle(self, *args, **options):
        CATEGORIES = [
            # Price Related
            ("PRICE_ISSUE", "Price Issue Mentioned", "Customer mentioned issues with pricing", "price"),

            # Competition Related
            ("COMPETITION", "Competition From Other Brand Mentioned", "Customer mentioned competitor brands",
             "competition"),

            # Customer Experience
            ("NEG_REVIEW", "Negative Review From Other Customer", "Customer shared negative feedback from others",
             "experience"),

            # Service Related
            ("PROD_RELEVANCE", "Product Relevance Issue Mentioned", "Customer said product/service doesn't fit needs",
             "service"),

            # Brand Awareness
            ("BRAND_UNKNOWN", "Brand Not Known Yet", "Customer wasn't aware of our brand", "branding"),

            # Customer Experience (Positive)
            ("POSITIVE_FB", "Positive Feed Back", "Customer shared positive feedback", "experience"),
        ]

        if CustomerFeedbackCategory.objects.count() == 0:
            for code, name, desc, feedback_type in CATEGORIES:
                CustomerFeedbackCategory.objects.create(
                    code=code,
                    name=name,
                    description=desc,
                    feedback_type=feedback_type
                )
            self.stdout.write(self.style.SUCCESS('Successfully populated feedback categories'))
        else:
            self.stdout.write('Feedback categories already exist, skipping population')