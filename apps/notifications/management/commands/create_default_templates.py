# apps/notifications/management/commands/create_default_templates.py
from django.core.management.base import BaseCommand
from apps.notifications.models import MessageTemplate

class Command(BaseCommand):
    help = 'Crée les templates de messages par défaut'

    def handle(self, *args, **options):
        templates = [
            {
                'code': 'WELCOME_TENANT_SMS',
                'nom': 'Bienvenue Locataire SMS',
                'type_notification': 'welcome_tenant',
                'canal': 'sms',
                'message_template': 'Bienvenue chez Seyni Properties ! Login: {{username}}, Mot de passe: {{password}}. Portail: {{url_portail}}'
            },
            {
                'code': 'PAYMENT_REMINDER_SMS',
                'nom': 'Rappel Paiement SMS',
                'type_notification': 'payment_reminder',
                'canal': 'sms',
                'message_template': 'Rappel: Votre loyer de {{montant}} FCFA arrive à échéance le {{date_echeance}}. Bien: {{bien_nom}}'
            },
            {
                'code': 'WELCOME_TENANT_EMAIL',
                'nom': 'Bienvenue Locataire Email',
                'type_notification': 'welcome_tenant',
                'canal': 'email',
                'sujet_template': 'Bienvenue chez Seyni Properties',
                'message_template': '''Bonjour {{prenom}},

Bienvenue chez Seyni Properties !

Vos identifiants:
Login: {{username}}
Mot de passe: {{password}}

Portail: {{url_portail}}

Cordialement,
L'équipe Seyni Properties'''
            }
        ]

        created_count = 0
        for template_data in templates:
            template, created = MessageTemplate.objects.get_or_create(
                code=template_data['code'],
                defaults=template_data
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'✅ {created_count} templates créés'
            )
        )
