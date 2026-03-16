from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import ZipelineApiKey, Integration


class Command(BaseCommand):
    help = "Remove Facebook integrations from all API keys and add LinkedIn and HubSpot integrations"

    def handle(self, *args, **options):
        facebook_candidates = ['facebook', 'facebook_ads']
        linkedin_candidates = ['linkedin', 'linkedin_ads']
        hubspot_candidates = ['hubspot', 'hubspot_crm']

        # Find any existing Facebook integrations to remove
        fb_integrations = list(Integration.objects.filter(name__in=facebook_candidates))

        # Ensure LinkedIn integration exists (pick existing or create a sane default)
        linkedin_integration = Integration.objects.filter(name__in=linkedin_candidates).first()
        if not linkedin_integration:
            linkedin_integration = Integration.objects.create(
                name=linkedin_candidates[0],
                display_name="LinkedIn",
                is_active=True,
            )

        # Ensure HubSpot integration exists
        hubspot_integration = Integration.objects.filter(name__in=hubspot_candidates).first()
        if not hubspot_integration:
            hubspot_integration = Integration.objects.create(
                name=hubspot_candidates[0],
                display_name="HubSpot",
                is_active=True,
            )

        total_keys = 0
        total_updated = 0

        with transaction.atomic():
            for key in ZipelineApiKey.objects.select_for_update().all():
                total_keys += 1
                before = set(key.allowed_integrations.values_list('id', flat=True))

                # Remove Facebook-related integrations if present
                if fb_integrations:
                    key.allowed_integrations.remove(*fb_integrations)

                # Add LinkedIn and HubSpot if not already present
                key.allowed_integrations.add(linkedin_integration, hubspot_integration)

                after = set(key.allowed_integrations.values_list('id', flat=True))
                if before != after:
                    total_updated += 1

        self.stdout.write(self.style.SUCCESS(
            f"Processed {total_keys} API keys. Updated {total_updated} keys. "
            f"Removed {len(fb_integrations)} Facebook integration(s) and ensured LinkedIn/HubSpot are present."
        ))

