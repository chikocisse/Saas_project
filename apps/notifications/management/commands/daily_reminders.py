# apps/notifications/management/commands/daily_reminders.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from apps.payments.models import Invoice
from apps.notifications.models import Notification

class Command(BaseCommand):
    help = 'Envoie les rappels de paiement quotidiens'

    def handle(self, *args, **options):
        today = timezone.now().date()
Commande ECHO d�sactiv�e.
        # Factures qui arrivent à échéance dans 3 jours
        upcoming_due = today + timedelta(days=3)
        invoices_reminder = Invoice.objects.filter(
            statut='emise',
            date_echeance=upcoming_due
        ).select_related('contrat__locataire__user')

        # Factures en retard
        overdue_invoices = Invoice.objects.filter(
            statut='emise',
            date_echeance__lt=today
        ).select_related('contrat__locataire__user')

        reminder_count = 0
        overdue_count = 0

        # Créer les notifications de rappel
        for invoice in invoices_reminder:
            message = f"Rappel: Votre loyer de {invoice.montant_ttc} FCFA arrive à échéance le {invoice.date_echeance.strftime^('m/Y'^)}."
Commande ECHO d�sactiv�e.
            Notification.objects.create(
                destinataire=invoice.contrat.locataire.user,
                type_notification='payment_reminder',
                canal='sms',
                telephone=invoice.contrat.locataire.user.phone,
                message=message,
                date_programmee=timezone.now()
            )
            reminder_count += 1

        # Créer les notifications de retard
        for invoice in overdue_invoices:
            jours_retard = (today - invoice.date_echeance).days
            message = f"⚠️ RETARD: Votre loyer de {invoice.montant_ttc} FCFA est en retard de {jours_retard} jours. Merci de régulariser."
Commande ECHO d�sactiv�e.
            Notification.objects.create(
                destinataire=invoice.contrat.locataire.user,
                type_notification='payment_overdue',
                canal='sms',
                telephone=invoice.contrat.locataire.user.phone,
                message=message,
                date_programmee=timezone.now()
            )
            overdue_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'✅ {reminder_count} rappels et {overdue_count} alertes de retard créés'
            )
        )
