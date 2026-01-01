from django.core.management.base import BaseCommand
from livrago.models import User

class Command(BaseCommand):
    help = 'Met à jour les rôles des superusers existants'

    def handle(self, *args, **options):
        # Récupérer tous les superusers
        superusers = User.objects.filter(is_superuser=True)
        
        # Mettre à jour leur rôle
        for user in superusers:
            if user.role != 'admin':
                user.role = 'admin'
                user.save(update_fields=['role'])
                self.stdout.write(
                    self.style.SUCCESS(f'Rôle mis à jour pour {user.username}')
                )
        
        self.stdout.write(
            self.style.SUCCESS('Mise à jour des rôles terminée')
        ) 