# Matrix Hub — Self-Hosted Stack

## Architecture

```
Federation (matrix.org, etc.) ──┐
                                ▼
chat.shravsun.com  →  Element Web  ←→  Synapse (shravsun.com)  ←→  mautrix-wa1  ←→  WhatsApp Account 1
                                    (matrix.shravsun.com)      ←→  mautrix-wa2  ←→  WhatsApp Account 2
                                                               ←→  mautrix-wa3  ←→  WhatsApp Account 3
```

All services run in Docker on the `matrix-internal` network, with Element and Synapse exposed via Traefik.
Matrix Homeserver domain is `shravsun.com`, with `.well-known` delegation pointing client & federation endpoints to `matrix.shravsun.com`.

---

## Service Overview

| Service | Container Name | Description |
|---|---|---|
| PostgreSQL | `matrix-postgres` | Database for Synapse and all 3 WhatsApp bridges |
| Synapse | `matrix-synapse` | Matrix Homeserver (`server_name: shravsun.com`) |
| Element Web | `matrix-element` | Web UI at `chat.shravsun.com` & `.well-known` server |
| Bridge 1 | `matrix-whatsapp-1` | Mautrix WhatsApp bridge #1 (`@whatsappbot1:shravsun.com`) |
| Bridge 2 | `matrix-whatsapp-2` | Mautrix WhatsApp bridge #2 (`@whatsappbot2:shravsun.com`) |
| Bridge 3 | `matrix-whatsapp-3` | Mautrix WhatsApp bridge #3 (`@whatsappbot3:shravsun.com`) |

---

## Logging In & Using the Stack

### Step 1 — Log In with Authentik SSO
1. Open `https://chat.shravsun.com` in your browser.
2. Click **Continue with Authentik SSO**.
3. Sign in with your Authentik credentials (`<your-username>`).
4. You will be logged in with Matrix ID **`@<your-username>:shravsun.com`**.

---

### Step 2 — Link your WhatsApp Accounts

1. In Element, start a direct message with each bridge bot:
   - **Account 1**: `@whatsappbot1:shravsun.com`
   - **Account 2**: `@whatsappbot2:shravsun.com`
   - **Account 3**: `@whatsappbot3:shravsun.com`
2. Send `login` in each bot chat.
3. The bot will send a QR code directly into the room.
4. Scan the QR code using WhatsApp on your phone:
   **WhatsApp → Settings / Menu → Linked Devices → Link a Device**.
5. Your WhatsApp chats and contacts will sync into Element automatically.

---

### Step 3 — Talking to Other Matrix Users (Federation)

Because federation is enabled and `.well-known` delegation is configured:
- You can start direct chats or join rooms on external servers like `matrix.org`:
  - Invite any user by their full MXID, e.g. `@someone:matrix.org`.
  - External users can message or invite you using your Matrix ID: **`@<your-username>:shravsun.com`**.
  - Explore public rooms via the Room Directory (includes `shravsun.com` and `matrix.org`).

---

## Useful Commands

```bash
# View logs
docker logs -f matrix-synapse
docker logs -f matrix-whatsapp-1
docker logs -f matrix-whatsapp-2
docker logs -f matrix-whatsapp-3

# Restart a bridge
docker compose -f ./compose.yaml restart mautrix-wa1

# Check bridge status — send message to bot:
# "ping"  → check connection status
# "help"  → list all available bridge commands
```
