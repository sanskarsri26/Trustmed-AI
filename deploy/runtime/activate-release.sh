#!/usr/bin/env bash
set -Eeuo pipefail
umask 027

if [[ "$EUID" -ne 0 || "$#" -ne 2 || ! "$2" =~ ^[0-9a-f]{40}$ ]]; then
    echo "Usage: sudo /opt/trustmed/bin/activate-release.sh <release.tar.gz> <40-character-commit-sha>" >&2
    exit 2
fi

archive="$(realpath -e -- "$1")"
sha="$2"
base=/opt/trustmed
release="$base/releases/$sha"
current="$base/current"
env_file=/etc/trustmed/server.env
compose_file=/etc/trustmed/runtime/postgres.compose.yml
old_release=
switched=0

exec 9>/run/lock/trustmed-deploy.lock
flock -n 9 || { echo "Another release activation is running." >&2; exit 1; }

for command in python3 curl docker systemctl nginx cmp runuser; do
    command -v "$command" >/dev/null || { echo "Missing command: $command" >&2; exit 1; }
done
[[ -f "$archive" ]] || { echo "Release archive is missing." >&2; exit 1; }
[[ -x "$base/venv/bin/python" ]] || { echo "Prepare /opt/trustmed/venv first." >&2; exit 1; }
[[ -f "$env_file" && ! -L "$env_file" ]] || { echo "Install /etc/trustmed/server.env first." >&2; exit 1; }
[[ "$(stat -c '%U:%G:%a' "$env_file")" == root:trustmed:640 ]] || {
    echo "server.env must be owned by root:trustmed with mode 0640." >&2
    exit 1
}
[[ -f "$compose_file" && ! -L "$compose_file" && "$(stat -c '%U:%G:%a' "$compose_file")" == root:root:644 ]] || {
    echo "Install the root-owned /etc/trustmed/runtime/postgres.compose.yml first." >&2
    exit 1
}
[[ -f /etc/systemd/system/trustmed-api.service && -f /etc/systemd/system/trustmed-postgres.service && -L /etc/nginx/sites-enabled/trustmed ]] || {
    echo "Install the runtime service and Nginx site first." >&2
    exit 1
}
[[ -d "$base/releases" && ! -L "$base/releases" ]] || {
    echo "The releases directory must be a real directory." >&2
    exit 1
}
if [[ -e "$current" || -L "$current" ]]; then
    [[ -L "$current" ]] || { echo "current must be a symbolic link." >&2; exit 1; }
    old_release="$(readlink -f -- "$current")"
    [[ "$old_release" =~ ^/opt/trustmed/releases/[0-9a-f]{40}$ && -d "$old_release" ]] || {
        echo "current points outside the release store." >&2
        exit 1
    }
fi

link_release() {
    local target="$1"
    local link="$base/.current-$$"
    [[ ! -e "$link" && ! -L "$link" ]] || return 1
    ln -s -- "$target" "$link"
    mv -Tf -- "$link" "$current"
}

wait_for_api() {
    local deadline=$((SECONDS + 600))
    while (( SECONDS < deadline )); do
        if curl --silent --fail --connect-timeout 2 --max-time 5 http://127.0.0.1:8765/health >/dev/null 2>&1; then
            return 0
        fi
        if systemctl is-failed --quiet trustmed-api.service; then
            return 1
        fi
        sleep 3
    done
    return 1
}

check_nginx() {
    local expected="$1/frontend/dist/index.html"
    curl --silent --fail --connect-timeout 2 --max-time 10 http://127.0.0.1/api/health >/dev/null &&
        curl --silent --fail --connect-timeout 2 --max-time 10 http://127.0.0.1/ | cmp -s -- - "$expected"
}

on_exit() {
    local status="$?"
    trap - EXIT INT TERM
    if [[ "$status" -ne 0 && "$switched" -eq 1 ]]; then
        echo "Activation failed; restoring the previous release." >&2
        if [[ -n "$old_release" ]]; then
            if link_release "$old_release" &&
                systemctl reset-failed trustmed-api.service trustmed-postgres.service &&
                systemctl restart trustmed-api.service && wait_for_api && check_nginx "$old_release"; then
                echo "Previous release restored." >&2
            else
                echo "Recovery failed. Inspect the current symlink and trustmed-api.service locally." >&2
            fi
        else
            systemctl stop trustmed-api.service || true
            [[ ! -L "$current" ]] || unlink -- "$current"
            echo "No previous release exists; the API is stopped." >&2
        fi
    fi
    exit "$status"
}
trap on_exit EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if [[ -e "$release" || -L "$release" ]]; then
    [[ -d "$release" && ! -L "$release" && -f "$release/.release-sha" && "$(cat -- "$release/.release-sha")" == "$sha" ]] || {
        echo "Existing release directory does not match its commit marker." >&2
        exit 1
    }
else
    staging="$(mktemp -d "$base/releases/.staging-$sha.XXXXXX")"
    if ! python3 "$base/bin/extract-release.py" "$archive" "$staging"; then
        echo "The failed staging directory was preserved at $staging." >&2
        exit 1
    fi
    printf '%s\n' "$sha" > "$staging/.release-sha"
    chown -R root:trustmed -- "$staging"
    chmod 0755 -- "$staging"
    mv -T -- "$staging" "$release"
fi

for file in pyproject.toml scripts/serve_voyager_chat.py configs/retrieval.yaml configs/terminology_demo.yaml frontend/dist/index.html; do
    [[ -f "$release/$file" ]] || { echo "Release is missing $file." >&2; exit 1; }
done
for artifact in \
    /srv/trustmed/artifacts/corpus/authoritative-v2-next/chunks.jsonl \
    /srv/trustmed/artifacts/embeddings/authoritative-v2-next/manifest.json \
    /srv/trustmed/artifacts/calibration/trustscore_calibration_v1.json; do
    runuser -u trustmed -- test -r "$artifact" || { echo "The service cannot read $artifact." >&2; exit 1; }
done
nginx -t
"$base/venv/bin/python" -m pip check
TRUSTMED_DB_PORT=55432 docker compose --project-name trustmed --env-file "$env_file" \
    --file "$compose_file" \
    up --detach --no-deps --wait --wait-timeout 90 postgres

link_release "$release"
switched=1
systemctl reset-failed trustmed-api.service trustmed-postgres.service
systemctl restart trustmed-api.service
systemctl reload nginx.service
if ! wait_for_api || ! check_nginx "$release"; then
    echo "Release readiness checks failed." >&2
    exit 1
fi
switched=0
echo "Activated $sha; API, database connection and Nginx checks passed."
