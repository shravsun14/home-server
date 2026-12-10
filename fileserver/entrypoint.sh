#!/bin/sh
set -e

# 0. Required settings (from .env via docker-compose.yml)
: "${SMB_ADMIN_USER:?SMB_ADMIN_USER must be set in .env}"
: "${SMB_PHOTOS_USERS:?SMB_PHOTOS_USERS must be set in .env}"
: "${SMB_SERVER_STRING:=Home Server}"
export SMB_ADMIN_USER SMB_PHOTOS_USERS SMB_SERVER_STRING

# 1. Render smb.conf from the template. Only the listed variables are replaced,
#    so Samba macros like %S stay intact.
envsubst '${SMB_ADMIN_USER} ${SMB_PHOTOS_USERS} ${SMB_SERVER_STRING}' \
  < /etc/samba/smb.conf.template > /etc/samba/smb.conf

# 2. Create the primary user dynamically when the container starts.
# It is mapped to UID 1000 so that files it creates are owned by the host user.
if ! id -u "$SMB_ADMIN_USER" > /dev/null 2>&1; then
    adduser -D -H -u 1000 "$SMB_ADMIN_USER"
fi

# 3. Re-create unix users for any existing samba users from the persistent DB
if [ -f /var/lib/samba/private/passdb.tdb ]; then
    for user in $(pdbedit -L 2>/dev/null | cut -d: -f1); do
        if ! id -u "$user" > /dev/null 2>&1; then
            adduser -D -H "$user"
        fi
    done
fi

# 4. Start the Samba Daemon
exec smbd --foreground --debug-stdout --no-process-group
