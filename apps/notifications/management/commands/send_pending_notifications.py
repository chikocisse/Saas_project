# apps/notifications/management/commands/send_pending_notifications.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.notifications.models import Notification
from apps.notifications.services import TwilioService

class Command(BaseCommand):
    help = 'Envoie toutes les notifications en attente'

    def handle(self, *args, **options):
        notifications = Notification.objects.filter(
            statut='en_attente',
            date_programmee__lte=timezone.now()
        ).select_related('destinataire')

        twilio_service = TwilioService()
        success_count = 0

        for notification in notifications:
            if notification.canal == 'sms':
                result = twilio_service.send_sms(
                    notification.telephone,
                    notification.message
                )
                if result:
                    notification.statut = 'envoye'
                    notification.date_envoi = timezone.now()
                    notification.response_id = result
                    success_count += 1
                else:
                    notification.statut = 'echec'
                    notification.tentatives += 1

                notification.save()

        self.stdout.write(
            self.style.SUCCESS(
                f'✅ {success_count}/{notifications.count()} notifications envoyées'
            )
        )
