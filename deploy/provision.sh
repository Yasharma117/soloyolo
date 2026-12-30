#!/bin/bash
# Prepares a fresh Ubuntu or Debian VM for the soloyolo cloud service (docs/DEPLOY.md). Run it once, as root, on
# the VM itself:  sudo bash provision.sh <deploy-user> "<that user's SSH public key>"
# It installs Docker from Docker's own apt repository, makes a user the deploy workflow logs in as, and opens only
# SSH, HTTP and HTTPS. It doesn't touch SSH settings, encrypt the disk or start anything.
set -euo pipefail
USER_NAME=${1:?usage: provision.sh <deploy-user> "<ssh public key>"}
PUBKEY=${2:?usage: provision.sh <deploy-user> "<ssh public key>"}
[ "$(id -u)" -eq 0 ] || { echo "Run as root (sudo)." >&2; exit 1; }

# shellcheck source=/dev/null
. /etc/os-release
apt-get update
apt-get install -y ca-certificates curl ufw
install -m 0755 -d /etc/apt/keyrings
curl -fsSL "https://download.docker.com/linux/$ID/gpg" -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/$ID $VERSION_CODENAME stable" \
  > /etc/apt/sources.list.d/docker.list
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

id "$USER_NAME" >/dev/null 2>&1 || useradd --create-home --shell /bin/bash "$USER_NAME"
usermod -aG docker "$USER_NAME"  # docker access is root access on this machine: keep this user for deploys only
install -d -m 700 -o "$USER_NAME" -g "$USER_NAME" "/home/$USER_NAME/.ssh"
grep -qxF "$PUBKEY" "/home/$USER_NAME/.ssh/authorized_keys" 2>/dev/null || echo "$PUBKEY" >> "/home/$USER_NAME/.ssh/authorized_keys"
chown "$USER_NAME:$USER_NAME" "/home/$USER_NAME/.ssh/authorized_keys"
chmod 600 "/home/$USER_NAME/.ssh/authorized_keys"

ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 443/udp
ufw --force enable

echo "Done. For the DEPLOY_KNOWN_HOSTS secret, run this on your own computer: ssh-keyscan $(hostname -I | awk '{print $1}')"
