from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import DEFAULT_DB_ALIAS
from django.core.management.commands.createsuperuser import Command as CreateSuperUserCommand

User = get_user_model()

class Command(CreateSuperUserCommand):
    help = 'Crée un superutilisateur avec le rôle admin'

    def handle(self, *args, **options):
        super().handle(*args, **options)
        
        # Récupérer le dernier superutilisateur créé
        user = User.objects.filter(is_superuser=True).latest('date_joined')
        
        # Mettre à jour son rôle
        if user.role != 'admin':
            user.role = 'admin'
            user.save(update_fields=['role'])
            self.stdout.write(
                self.style.SUCCESS(f'Rôle admin attribué à {user.username}')
            ) 