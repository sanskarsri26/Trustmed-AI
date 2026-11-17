#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

[[ "$EUID" -eq 0 && "$#" -eq 1 ]] || { echo 'Usage: sudo bash deploy/ssh/install.sh <public-ed25519-key>' >&2; exit 2; }
directory="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
key_file="$(realpath -e -- "$1")"
[[ -f "$key_file" && ! -L "$key_file" ]] || exit 1
ssh-keygen -l -f "$key_file" >/dev/null
public_key="$(awk 'NR == 1 && $1 == "ssh-ed25519" {print $1 " " $2}' "$key_file")"
[[ -n "$public_key" && "$(wc -l < "$key_file")" -eq 1 ]] || { echo 'Supply one Ed25519 public key.' >&2; exit 1; }

if ! id trustmed-deploy >/dev/null 2>&1; then
    useradd --system --home-dir /var/lib/trustmed-deploy --shell /bin/sh trustmed-deploy
    password_hash="$(openssl rand -base64 48 | openssl passwd -6 -stdin)"
    usermod --password "$password_hash" trustmed-deploy
    unset password_hash
fi
install -d -o root -g root -m 0755 /var/lib/trustmed-deploy /var/lib/trustmed-deploy/.ssh
install -d -o trustmed-deploy -g trustmed-deploy -m 0700 /var/lib/trustmed-deploy/incoming
install -d -o root -g root -m 0700 /opt/trustmed/upload-store
install -o root -g root -m 0755 "$directory/receive-release.py" /opt/trustmed/bin/receive-release.py
install -o root -g root -m 0755 "$directory/activate-upload.py" /opt/trustmed/bin/activate-upload.py
printf 'restrict,command="/opt/trustmed/bin/receive-release.py" %s\n' "$public_key" > /var/lib/trustmed-deploy/.ssh/authorized_keys
chmod 0644 /var/lib/trustmed-deploy/.ssh/authorized_keys

sudoers="$(mktemp)"
printf '%s\n' 'trustmed-deploy ALL=(root) NOPASSWD: /opt/trustmed/bin/activate-upload.py' > "$sudoers"
visudo -cf "$sudoers" >/dev/null
install -o root -g root -m 0440 "$sudoers" /etc/sudoers.d/trustmed-deploy
unlink -- "$sudoers"

configuration=/etc/ssh/sshd_config.d/00-trustmed-hardening.conf
backup="$(mktemp)"
had_configuration=0
[[ ! -f "$configuration" ]] || { cp -p -- "$configuration" "$backup"; had_configuration=1; }
printf '%s\n' 'PasswordAuthentication no' 'KbdInteractiveAuthentication no' 'PermitRootLogin no' 'MaxAuthTries 3' > "$configuration"
chmod 0644 "$configuration"
if ! /usr/sbin/sshd -t; then
    if [[ "$had_configuration" -eq 1 ]]; then cp -p -- "$backup" "$configuration"; else unlink -- "$configuration"; fi
    unlink -- "$backup"
    echo 'SSH configuration rejected; restored previous configuration.' >&2
    exit 1
fi
unlink -- "$backup"
systemctl reload ssh.service
echo 'Restricted deployment key installed; password and root SSH logins are disabled.'
