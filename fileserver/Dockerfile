FROM alpine:3.22

# Samba (with the macOS "fruit" VFS module) + envsubst to render the config template
RUN apk add --no-cache samba gettext-envsubst

# The config template is rendered to /etc/samba/smb.conf by entrypoint.sh at start-up
COPY smb.conf.template /etc/samba/smb.conf.template
COPY entrypoint.sh /entrypoint.sh

# Make the startup script executable
RUN chmod +x /entrypoint.sh

# Expose SMB ports
EXPOSE 139 445

# Run the startup script when the container starts
ENTRYPOINT ["/entrypoint.sh"]
