#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

if [[ "$EUID" -ne 0 || "$#" -lt 2 || "$#" -gt 3 ]]; then
    echo "Usage: sudo bash deploy/runtime/install-https.sh <domain> <private-credentials.json> [email]" >&2
    exit 2
fi

domain="${1,,}"
credentials="$(realpath -e -- "$2")"
email="${3:-}"
runtime_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
site=/etc/nginx/sites-available/trustmed-https
enabled=/etc/nginx/sites-enabled/trustmed-https
password_file=/etc/nginx/trustmed-team.htpasswd
hook=/etc/letsencrypt/renewal-hooks/deploy/trustmed-nginx-reload

for command in python3 openssl ip nginx systemctl curl flock install; do
    command -v "$command" >/dev/null || { echo "Missing command: $command" >&2; exit 1; }
done
[[ -f "$runtime_dir/trustmed.https.conf.template" ]] || { echo "HTTPS template is missing." >&2; exit 1; }
[[ -L /etc/nginx/sites-enabled/trustmed ]] || { echo "Install the loopback runtime first." >&2; exit 1; }
systemctl is-active --quiet nginx.service || { echo "Start Nginx first." >&2; exit 1; }

exec 9>/run/lock/trustmed-deploy.lock
flock -n 9 || { echo "Another deployment or HTTPS installation is running." >&2; exit 1; }

work="$(mktemp -d /etc/nginx/.trustmed-https.XXXXXX)"
python3 - "$domain" "$credentials" "$email" "$work" <<'PY'
import ipaddress
import json
import os
import re
import socket
import stat
import subprocess
import sys
from pathlib import Path

domain, credential_path, email, work = sys.argv[1:]
labels = domain.split(".")
if len(domain) > 253 or len(labels) < 2 or any(
    not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels
):
    raise SystemExit("Use a valid fully qualified DNS name.")
try:
    addresses = {row[4][0] for row in socket.getaddrinfo(domain, 80, socket.AF_INET)}
except OSError:
    raise SystemExit("The domain has no reachable DNS A record.") from None
if not addresses or not all(ipaddress.ip_address(address).is_global for address in addresses):
    raise SystemExit("The domain must resolve to a public IPv4 address.")
if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
    raise SystemExit("Invalid account email.")
try:
    path = Path(credential_path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or stat.S_IMODE(info.st_mode) not in {0o600, 0o640}:
        raise ValueError
    with path.open(encoding="utf-8") as source:
        value = json.load(source)
    if not isinstance(value, dict) or set(value) != {"username", "password"}:
        raise ValueError
    username, password = value["username"], value["password"]
    if not isinstance(username, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", username):
        raise ValueError
    if not isinstance(password, str) or not 16 <= len(password) <= 256 or any(
        not 33 <= ord(character) <= 126 for character in password
    ):
        raise ValueError
except (OSError, ValueError, TypeError, UnicodeError):
    raise SystemExit("Credentials must be a root-owned 0600/0640 JSON file with username and a 16-256 character printable ASCII password without spaces.") from None
try:
    route = json.loads(subprocess.check_output(["ip", "-j", "-4", "route", "get", "1.1.1.1"], text=True))[0]
    address = ipaddress.ip_address(route["prefsrc"])
    if address.version != 4 or address.is_loopback or address.is_unspecified or address.is_multicast:
        raise ValueError
    result = subprocess.run(
        ["openssl", "passwd", "-6", "-stdin"], input=password + "\n",
        text=True, capture_output=True, check=True,
    )
    hashed = result.stdout.strip()
    if not hashed.startswith("$6$") or "\n" in hashed:
        raise ValueError
except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
    raise SystemExit("Could not determine the public listener's local address or hash credentials.") from None
directory = Path(work)
(directory / "bind-address").write_text(str(address), encoding="ascii")
(directory / "htpasswd").write_text(username + ":" + hashed + "\n", encoding="ascii")
PY
bind_address="$(cat -- "$work/bind-address")"

if [[ ! -x /usr/bin/certbot ]]; then
    apt-get update
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends certbot
fi

had_site=0
had_enabled=0
had_password=0
changed=0
if [[ -e "$site" || -L "$site" ]]; then
    [[ -f "$site" && ! -L "$site" ]] || { echo "The HTTPS site must be a regular file." >&2; exit 1; }
    cp -p -- "$site" "$work/previous-site"
    had_site=1
fi
if [[ -e "$enabled" || -L "$enabled" ]]; then
    [[ -L "$enabled" && "$(readlink -f -- "$enabled")" == "$site" ]] || {
        echo "The HTTPS enabled site must point to $site." >&2
        exit 1
    }
    had_enabled=1
fi
if [[ -e "$password_file" || -L "$password_file" ]]; then
    [[ -f "$password_file" && ! -L "$password_file" ]] || { echo "The password file must be a regular file." >&2; exit 1; }
    cp -p -- "$password_file" "$work/previous-password"
    had_password=1
fi

on_exit() {
    local status="$?"
    trap - EXIT INT TERM
    if [[ "$status" -ne 0 && "$changed" -eq 1 ]]; then
        if [[ "$had_site" -eq 1 ]]; then cp -p -- "$work/previous-site" "$site"; else [[ ! -f "$site" ]] || unlink -- "$site"; fi
        if [[ "$had_enabled" -eq 0 && -L "$enabled" ]]; then unlink -- "$enabled"; fi
        if [[ "$had_password" -eq 1 ]]; then
            cp -p -- "$work/previous-password" "$password_file"
        else
            [[ ! -f "$password_file" ]] || unlink -- "$password_file"
        fi
        if nginx -t && systemctl reload nginx.service; then
            echo "HTTPS installation failed; restored the previous public configuration." >&2
        else
            echo "HTTPS recovery needs attention. Inspect Nginx locally; backups are in $work." >&2
        fi
    fi
    exit "$status"
}
trap on_exit EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

install -d -o root -g root -m 0755 /var/lib/letsencrypt /var/lib/letsencrypt/.well-known /var/lib/letsencrypt/.well-known/acme-challenge
cat > "$work/bootstrap.conf" <<EOF
server {
    listen $bind_address:80 default_server;
    server_name $domain;
    server_tokens off;
    access_log off;
    error_log /var/log/nginx/trustmed-https-error.log warn;
    location ^~ /.well-known/acme-challenge/ {
        root /var/lib/letsencrypt;
        default_type text/plain;
        try_files \$uri =404;
    }
    location / { return 503; }
}
EOF
changed=1
install -o root -g root -m 0644 "$work/bootstrap.conf" "$site"
[[ "$had_enabled" -eq 1 ]] || ln -s -- "$site" "$enabled"
nginx -t
systemctl reload nginx.service

account=(--register-unsafely-without-email)
[[ -z "$email" ]] || account=(--email "$email")
/usr/bin/certbot certonly --non-interactive --agree-tos "${account[@]}" \
    --webroot --webroot-path /var/lib/letsencrypt --cert-name "$domain" \
    --domain "$domain" --keep-until-expiring

python3 - "$runtime_dir/trustmed.https.conf.template" "$work/public.conf" "$domain" "$bind_address" <<'PY'
import sys
from pathlib import Path

source, target, domain, address = sys.argv[1:]
rendered = Path(source).read_text(encoding="utf-8").replace("__DOMAIN__", domain).replace("__BIND_ADDRESS__", address)
Path(target).write_text(rendered, encoding="utf-8")
PY
install -o root -g www-data -m 0640 "$work/htpasswd" "$password_file"
install -o root -g root -m 0644 "$work/public.conf" "$site"
nginx -t
systemctl reload nginx.service

python3 - "$domain" "$bind_address" "$credentials" <<'PY'
import base64
import http.client
import json
import socket
import ssl
import sys
import time
from pathlib import Path

domain, address, credential_path = sys.argv[1:]
credentials = json.loads(Path(credential_path).read_text(encoding="utf-8"))
token = base64.b64encode((credentials["username"] + ":" + credentials["password"]).encode("ascii")).decode("ascii")

def status(path, authenticated=False, host=None):
    connection = http.client.HTTPSConnection(domain, timeout=15)
    connection.sock = ssl.create_default_context().wrap_socket(
        socket.create_connection((address, 443), timeout=15), server_hostname=domain,
    )
    headers = {"Host": host or domain}
    if authenticated:
        headers["Authorization"] = "Basic " + token
    try:
        connection.request("GET", path, headers=headers)
        response = connection.getresponse()
        response.read(65536)
        return response.status
    finally:
        connection.close()

try:
    for attempt in range(30):
        try:
            ready = status("/") == 401
        except (OSError, http.client.HTTPException):
            ready = False
        if ready:
            break
        time.sleep(1)
    else:
        raise ValueError("The password-protected TLS listener did not become ready.")
    for path in ("/", "/api/config", "/api/health", "/api/chat"):
        if status(path) != 401:
            raise ValueError("A public UI/API route did not require the team password.")
    if status("/", True) != 200 or status("/api/config", True) != 200:
        raise ValueError("Authenticated UI/API checks failed.")
    try:
        forged = status("/api/config", host="untrusted.invalid")
    except http.client.RemoteDisconnected:
        forged = 444
    if forged not in {400, 401, 403, 421, 444}:
        raise ValueError("Unexpected response to an unrecognized Host header.")
except (OSError, ssl.SSLError, http.client.HTTPException, ValueError) as error:
    raise SystemExit(f"HTTPS verification failed: {error}") from None
PY

install -d -o root -g root -m 0755 /etc/letsencrypt/renewal-hooks/deploy
cat > "$work/renewal-hook" <<'EOF'
#!/bin/sh
set -eu
/usr/sbin/nginx -t
/bin/systemctl reload nginx.service
EOF
install -o root -g root -m 0755 "$work/renewal-hook" "$hook"
systemctl enable --now certbot.timer >/dev/null
changed=0
echo "HTTPS enabled for $domain. Team authentication and public UI/API checks passed."
