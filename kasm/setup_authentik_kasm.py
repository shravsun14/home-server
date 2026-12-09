from authentik.providers.oauth2.models import OAuth2Provider
from authentik.core.models import Application
from authentik.flows.models import Flow
import os

try:
    flow = Flow.objects.get(slug="default-provider-authorization-implicit-consent")
except Flow.DoesNotExist:
    flow = Flow.objects.first()

provider, created = OAuth2Provider.objects.get_or_create(
    name="Kasm OIDC",
    defaults={
        "client_id": "kasm-workspaces-client",
        "client_secret": os.urandom(24).hex(),
        "redirect_uris": "https://kasm.shravsun.com/api/oidc_callback",
        "authorization_flow": flow,
        "client_type": "confidential"
    }
)

app, app_created = Application.objects.get_or_create(
    name="Kasm Workspaces",
    slug="kasm-workspaces",
    defaults={
        "provider": provider,
        "meta_publisher": "Kasm Technologies"
    }
)

print("\n" + "="*40)
print("SUCCESS! KASM OIDC CREDENTIALS GENERATED")
print("="*40)
print(f"Client ID: {provider.client_id}")
print(f"Client Secret: {provider.client_secret}")
print(f"Authorization URL: https://auth.shravsun.com/application/o/authorize/")
print(f"Token URL: https://auth.shravsun.com/application/o/token/")
print(f"Userinfo URL: https://auth.shravsun.com/application/o/userinfo/")
print("="*40 + "\n")
