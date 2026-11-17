#!/usr/bin/env bash
set -Eeuo pipefail
umask 027

if [[ "$EUID" -ne 0 || "$#" -ne 0 ]]; then
    echo "Usage: sudo bash deploy/runtime/install-runtime.sh" >&2
    exit 2
fi

runtime_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
for command in install systemctl nginx python3 curl flock docker; do
    command -v "$command" >/dev/null || { echo "Missing command: $command" >&2; exit 1; }
done
id trustmed >/dev/null 2>&1 || { echo "Create the trustmed account first." >&2; exit 1; }
docker compose version >/dev/null

install -d -o root -g trustmed -m 0755 /opt/trustmed /opt/trustmed/bin /opt/trustmed/releases
install -d -o root -g trustmed -m 0750 /etc/trustmed
install -d -o root -g root -m 0755 /etc/trustmed/runtime
install -m 0644 -o root -g root "$runtime_dir/postgres.compose.yml" /etc/trustmed/runtime/postgres.compose.yml
install -m 0755 -o root -g root "$runtime_dir/activate-release.sh" /opt/trustmed/bin/activate-release.sh
install -m 0755 -o root -g root "$runtime_dir/extract-release.py" /opt/trustmed/bin/extract-release.py
install -m 0644 -o root -g root "$runtime_dir/trustmed-api.service" /etc/systemd/system/trustmed-api.service
install -m 0644 -o root -g root "$runtime_dir/trustmed-postgres.service" /etc/systemd/system/trustmed-postgres.service

site=/etc/nginx/sites-available/trustmed
enabled=/etc/nginx/sites-enabled/trustmed
default=/etc/nginx/sites-enabled/default
backup="$(mktemp /etc/nginx/sites-available/.trustmed-backup.XXXXXX)"
had_site=0
had_enabled=0
removed_default=0
[[ ! -e "$site" ]] || { cp -p -- "$site" "$backup"; had_site=1; }
if [[ -e "$enabled" || -L "$enabled" ]]; then
    [[ -L "$enabled" && "$(readlink -f -- "$enabled")" == "$site" ]] || {
        echo "The enabled TrustMedAI site must point to $site." >&2
        exit 1
    }
    had_enabled=1
fi
if [[ -L "$default" && "$(readlink -f -- "$default")" == /etc/nginx/sites-available/default ]]; then
    unlink -- "$default"
    removed_default=1
fi
install -m 0644 -o root -g root "$runtime_dir/trustmed.nginx.conf" "$site"
[[ "$had_enabled" -eq 1 ]] || ln -s -- "$site" "$enabled"
if ! nginx -t; then
    if [[ "$had_site" -eq 1 ]]; then cp -p -- "$backup" "$site"; else unlink -- "$site"; fi
    [[ "$had_enabled" -eq 1 ]] || unlink -- "$enabled"
    [[ "$removed_default" -eq 0 ]] || ln -s /etc/nginx/sites-available/default "$default"
    unlink -- "$backup"
    echo "Nginx configuration rejected; restored the previous site." >&2
    exit 1
fi
unlink -- "$backup"
systemctl daemon-reload
systemctl enable docker.service nginx.service trustmed-postgres.service trustmed-api.service >/dev/null
systemctl restart nginx.service
echo "Runtime installed. Activate a release after preparing its dependencies, database and artifacts."
