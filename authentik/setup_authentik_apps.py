# Creates Authentik forward-auth apps for exam-timetable, family-tree and text-page.
#
# Run (safe to re-run; existing objects are left as they are):
#   docker exec -i authentik-worker ak shell < setup_authentik_apps.py
#
# For each app it creates:
#   - a Proxy provider in "Forward auth (single application)" mode,
#   - an Application using that provider,
#   - the provider is added to the authentik Embedded Outpost,
#   - group bindings restricting who may sign in (no bindings = any user).
# Flows and property mappings are copied from an existing forward-auth provider.

from authentik.core.models import Application, Group
from authentik.outposts.models import Outpost
from authentik.policies.models import PolicyBinding
from authentik.providers.proxy.models import ProxyMode, ProxyProvider

DOMAIN = "shravsun.com"
TEMPLATE_PROVIDER = "Dozzle Logs Provider"  # an existing, working forward-auth provider

APPS = [
    {"name": "Exam Timetable", "slug": "exam-timetable", "host": f"exams.{DOMAIN}",
     "groups": ["Administrators"], "description": "Exam timetable, notes and results-day countdown"},
    {"name": "Family Tree", "slug": "family-tree", "host": f"family.{DOMAIN}",
     "groups": ["Family", "Administrators"], "description": "Family tree editor"},
    {"name": "Text Page", "slug": "text-page", "host": f"text.{DOMAIN}",
     "groups": [], "description": "Private notes for signed-in users (page itself is public)"},
]

template = ProxyProvider.objects.get(name=TEMPLATE_PROVIDER)
outpost = Outpost.objects.get(managed="goauthentik.io/outposts/embedded")

for spec in APPS:
    provider_name = f"{spec['name']} Provider"
    provider, created = ProxyProvider.objects.get_or_create(
        name=provider_name,
        defaults={
            "authorization_flow": template.authorization_flow,
            "invalidation_flow": template.invalidation_flow,
            "external_host": f"https://{spec['host']}",
            "mode": ProxyMode.FORWARD_SINGLE,
            "intercept_header_auth": True,
            "access_token_validity": template.access_token_validity,
            "refresh_token_validity": template.refresh_token_validity,
        },
    )
    if created:
        provider.set_oauth_defaults()
        provider.save()
        provider.property_mappings.set(template.property_mappings.all())
    print(f"{'Created' if created else 'Exists '}  provider     {provider_name} -> {provider.external_host}")

    app, app_created = Application.objects.get_or_create(
        slug=spec["slug"],
        defaults={
            "name": spec["name"],
            "provider": provider,
            "meta_launch_url": f"https://{spec['host']}",
            "meta_description": spec["description"],
        },
    )
    if app.provider_id is None:
        app.provider = provider
        app.save()
    print(f"{'Created' if app_created else 'Exists '}  application  {app.name} ({app.slug})")

    if not outpost.providers.filter(pk=provider.pk).exists():
        outpost.providers.add(provider)
        print(f"Added    provider to outpost '{outpost.name}'")
    else:
        print(f"Exists   provider on outpost '{outpost.name}'")

    for order, group_name in enumerate(spec["groups"]):
        group = Group.objects.get(name=group_name)
        _, binding_created = PolicyBinding.objects.get_or_create(
            target=app, group=group, defaults={"order": order}
        )
        print(f"{'Created' if binding_created else 'Exists '}  binding      {app.slug} -> group '{group_name}'")
    if not spec["groups"]:
        print(f"Note     {app.slug} has no bindings: any authentik user may sign in")

outpost.save()  # triggers an outpost config refresh
print("\nDone. The embedded outpost picks up the new providers within ~30 seconds.")
