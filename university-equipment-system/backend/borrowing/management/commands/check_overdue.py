from django.core.management.base import BaseCommand

from borrowing.services import sync_overdue_transactions


class Command(BaseCommand):
    help = "Flag overdue borrowing transactions and create in-app overdue notifications."

    def handle(self, *args, **options):
        count = sync_overdue_transactions()
        self.stdout.write(self.style.SUCCESS(f"Processed {count} newly overdue transaction(s)."))
