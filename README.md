# 🏠 Home Server

Self-hosted infrastructure running on a **Raspberry Pi 5** (arm64, Raspberry Pi OS). Every service is a Docker Compose *stack* in its own folder, managed with [Dockge](https://github.com/louislam/dockge). Services sit behind **Traefik**, are published through a **Cloudflare Tunnel** (no open router ports for HTTP), and are protected by **Authentik** single sign-on.

> This repository contains **configuration only**. Secrets live in each stack's git-ignored `.env` (see the `.env.example` files), and runtime data (databases, volumes, certificates) is never committed.

---

## Contents

- [Architecture](#-architecture)
- [Services](#-services)
- [Repository layout](#-repository-layout)
- [Conventions](#-conventions)
- [Setting up from scratch](#-setting-up-from-scratch)
- [Adding a new protected app](#-adding-a-new-protected-app)
- [Security notes](#-security-notes)
- [Backups & maintenance](#-backups--maintenance)
- [Related projects](#-related-projects)

---

## 🧭 Architecture

```mermaid
flowchart LR
    user([Browser / App]) -->|HTTPS| cf[Cloudflare edge<br/>wildcard DNS *.domain]
    cf -->|Cloudflare Tunnel| cfd[cloudflared]
    cfd -->|http :80 'web'| traefik[Traefik v3]
    lan([LAN / Tailscale]) -->|https :443 'websecure'<br/>Let's Encrypt DNS-01| traefik
    lan -->|DNS :53| adg[AdGuard Home<br/>DNS rewrites]

    traefik -->|forwardAuth| ak[Authentik<br/>SSO · OIDC · LDAP]
    traefik --> apps[Dockge · Dozzle · Grafana · Uptime Kuma<br/>Home Assistant · Nextcloud · Vaultwarden<br/>Matrix/Element · Kasm]

    ddns[cloudflare-ddns] -. updates A record .-> cf
    wt[Watchtower] -. nightly image updates .-> apps
```

| Layer | How it works |
|---|---|
| **Ingress (internet)** | A wildcard DNS record and a single wildcard tunnel rule (`*.domain → http://traefik:80`) send every subdomain to Traefik. A new subdomain only needs Traefik labels: no DNS or tunnel changes. |
| **Ingress (local)** | AdGuard Home rewrites the domains to the Pi's LAN IP, so LAN and Tailscale clients hit Traefik directly on `:443` with real Let's Encrypt certificates (Cloudflare DNS-01 challenge). |
| **Routing** | Traefik's Docker provider reads container labels. Each app defines a `web` router (tunnel) and a `websecure` router (local HTTPS). File-based config lives in `traefik/dynamic_conf/`. |
| **Authentication** | Authentik's embedded outpost provides the `authentik-auth@file` forward-auth middleware. Apps that support it use OIDC (Kasm, Matrix) or LDAP (Nextcloud) against Authentik instead. |
| **Updates** | Watchtower updates opted-in containers at 03:00. Critical stacks (Authentik, Matrix, Traefik) are pinned or excluded and updated by hand. |

---

## 📦 Services

| Stack | Subdomain | Access | Purpose |
|---|---|---|---|
| [`traefik`](traefik/) | `proxy.` | LAN-only + Authentik | Reverse proxy, TLS (Let's Encrypt via Cloudflare DNS), dashboard |
| [`cloudflared`](cloudflared/) | – | – | Cloudflare Tunnel connector (remotely managed) |
| [`cloudflare-ddns`](cloudflare-ddns/) | `ip.` | – | Keeps a DNS-only A record pointed at the home IP |
| [`authentik`](authentik/) | `auth.` | Public login page | SSO identity provider, forward auth, OIDC, LDAP outpost (`3890`/`6360`) |
| [`adguardhome`](adguardhome/) | `dns.` | AdGuard login | Network-wide ad-blocking DNS (`:53`) and local DNS rewrites |
| [`dockge`](dockge/) | `compose.` | Authentik | Web UI to manage all compose stacks in this repo |
| [`dozzle`](dozzle/) | `logs.` | Authentik (header auth) | Live container logs |
| [`grafana`](grafana/) | `monitor.` | Authentik (auth proxy) | Dashboards and monitoring |
| [`uptime-kuma`](uptime-kuma/) | `status.` | Public status page, admin behind Authentik | Uptime monitoring and status page |
| [`homeassistant`](homeassistant/) | `home.` | Authentik | Home automation (host network, for mDNS/SSDP discovery) |
| [`nextcloud`](nextcloud/) | `cloud.` | Nextcloud login (LDAP via Authentik) | Files, calendar, contacts (PostgreSQL + Redis) |
| [`vaultwarden`](vaultwarden/) | `vault.` | Bitwarden login, sign-ups disabled | Password manager (Bitwarden-compatible) |
| [`matrix`](matrix/) | `matrix.`, `chat.` | Authentik SSO | Synapse homeserver, Element Web, 3× WhatsApp bridges. See [matrix/README.md](matrix/README.md) |
| [`kasm`](kasm/) | `kasm.` | Kasm login (Authentik OIDC) | Browser-based remote workspaces |
| [`fileserver`](fileserver/) | – (SMB `:445`, LAN/Tailscale only) | Samba users | Samba file shares (Storage, Public, Photos, backups, per-user homes), macOS-optimised |
| [`minecraft`](minecraft/) | – (`:25565`) | Game whitelist | Fabric Minecraft server |
| [`watchtower`](watchtower/) | – | – | Automatic image updates at 03:00 |

---

## 🗂 Repository layout

```text
home-server/
├── README.md                  ← you are here
├── .gitignore                 ← allow-list: only the stacks below are tracked
├── <stack>/
│   ├── compose.yaml           ← or docker-compose.yml
│   ├── .env.example           ← template for secrets (copy to .env)
│   └── <data dirs>/           ← runtime data, git-ignored
├── traefik/dynamic_conf/      ← file-provider config: middlewares, non-Docker routes
├── authentik/setup_authentik_apps.py   ← creates forward-auth apps via `ak shell`
└── kasm/setup_authentik_kasm.py        ← creates the Kasm OIDC provider via `ak shell`
```

---

## 📐 Conventions

- **One external network.** Everything that Traefik routes to joins the shared `proxy` network. Databases sit on a private per-stack network (e.g. `authentik-backend`, `matrix-internal`) and never on `proxy`.
- **Two routers per app:**
  ```yaml
  # Cloudflare Tunnel → Traefik :80
  - "traefik.http.routers.app.rule=Host(`app.example.com`)"
  - "traefik.http.routers.app.entrypoints=web"
  - "traefik.http.routers.app.middlewares=authentik-auth@file"
  # LAN / Tailscale → Traefik :443
  - "traefik.http.routers.app-secure.rule=Host(`app.example.com`)"
  - "traefik.http.routers.app-secure.entrypoints=websecure"
  - "traefik.http.routers.app-secure.tls.certresolver=cloudflare"
  - "traefik.http.routers.app-secure.middlewares=authentik-auth@file"
  ```
- **Opt-out by default.** `providers.docker.exposedByDefault=false`, so only containers with `traefik.enable=true` are routed.
- **Hardening.** `no-new-privileges`, no published ports unless needed (DNS, LDAP, Minecraft), and log rotation (`json-file`, 10 MB × 3–5) on every container.
- **Updates.** `com.centurylinklabs.watchtower.enable=false` on anything that must be upgraded manually (databases, Authentik, Matrix, locally built images).

---

## 🚀 Setting up from scratch

1. **Install Docker** and the Compose plugin, then create the shared network:
   ```bash
   docker network create proxy
   ```
2. **Create secrets** for every stack that has a template:
   ```bash
   for f in */.env.example; do cp -n "$f" "${f%.example}"; done
   # then edit each .env (openssl rand -base64 36 makes good secrets)
   cp -n homeassistant/config/secrets.yaml.example homeassistant/config/secrets.yaml
   ```
3. **Cloudflare:**
   - Create a remotely-managed tunnel and put its token in `cloudflared/.env`.
   - Add the public hostnames `*.yourdomain` and `yourdomain`, both pointing to `http://traefik:80`.
   - Create scoped API tokens for Traefik (DNS-01) and cloudflare-ddns.
4. **Start the core in order:**
   ```bash
   (cd traefik && docker compose up -d)
   (cd cloudflared && docker compose up -d)
   (cd authentik && docker compose up -d)
   (cd adguardhome && docker compose up -d)
   ```
   Then start the remaining stacks (or use Dockge at `compose.yourdomain`).
5. **Authentik:** finish the initial setup at `https://auth.yourdomain/if/flow/initial-setup/`, then create a forward-auth provider for each protected app (see below).
6. **Local DNS:** in AdGuard Home add a DNS rewrite `*.yourdomain → <server LAN IP>` and point your router's DNS at the Pi.

> Replace `shravsun.com` in the compose labels with your own domain if you reuse this setup.

---

## ➕ Adding a new protected app

1. Give the container the `proxy` network and the two-router labels above with `middlewares=authentik-auth@file`.
2. In Authentik, either:
   - edit `authentik/setup_authentik_apps.py` and run `docker exec -i authentik-worker ak shell < authentik/setup_authentik_apps.py`, **or**
   - in the Admin UI, go to **Applications → Applications → Create with provider**, choose **Proxy Provider → Forward auth (single application)**, and set the external host to `https://app.yourdomain`. Then add the application to **Outposts → authentik Embedded Outpost**.
3. Optional: bind groups or users under the application's **Policy / Group / User Bindings** to restrict who can sign in.
4. `docker compose up -d`. No DNS or tunnel changes are needed, thanks to the wildcard.

---

## 🔒 Security notes

- **Never commit `.env`**, `traefik/certs/acme.json`, `homeassistant/config/secrets.yaml`, or anything under the data directories. The allow-list `.gitignore` enforces this.
- The Traefik dashboard is reachable only over `websecure` from private ranges (`lan-only@file`) **and** behind Authentik.
- Uptime Kuma exposes only status-page paths publicly; its admin UI and `socket.io` stay behind Authentik.
- Authentik's PostgreSQL and Redis are isolated on `authentik-backend` with no published ports.
- Header-based auth (Dozzle, Grafana) relies on Traefik overwriting `X-authentik-*` headers through the forward-auth middleware. Never expose those containers without it.

---

## 💾 Backups & maintenance

| What | Where |
|---|---|
| Authentik / Matrix / Nextcloud databases | `*/postgres/`, `nextcloud/db/`. Use `pg_dump` rather than copying the folder while running |
| Vaultwarden | `vaultwarden/data/` (SQLite + attachments) |
| Home Assistant | `homeassistant/config/` (built-in backups also work) |
| Certificates | `traefik/certs/acme.json` (re-issued automatically if lost) |
| Matrix signing keys | `matrix/synapse/*.signing.key`. **Losing these breaks federation identity** |

Useful commands:

```bash
docker compose -f <stack>/compose.yaml pull && docker compose -f <stack>/compose.yaml up -d   # manual update
docker logs -f <container>                                                                    # or use Dozzle
```

---

## 🔗 Related projects

These run on the same server but live in their own repositories:

- **exam-timetable**: exam schedule viewer with notes and a results-day countdown
- **family-tree**: browser-based family tree editor
- **text-page**: a minimal writing page with optional private, signed-in notes
- **homepage**, **portfolio**, **services**, **smartplant**: personal sites and tools

---

## ✍️ Authors

_This entire infrastructure and setup was done solely by myself. AI assisted in anonymising the code and making the code clearer to read by adding comments. AI was also used to write this summary file._
