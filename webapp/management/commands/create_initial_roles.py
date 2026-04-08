from django.core.management.base import BaseCommand
from webapp.models import Role

class Command(BaseCommand):
    help = 'Create initial roles'

    def handle(self, *args, **kwargs):
        roles = ['superadmin', 'marketing', 'sales', 'operation', 'accountant', 'teamlead', 'hr', 'rd', 'investor', 'customer']
        for role_name in roles:
            Role.objects.get_or_create(name=role_name)
        self.stdout.write(self.style.SUCCESS('Roles created successfully'))