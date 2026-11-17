# Single-instance AWS deployment

TrustMedAI runs on an Ubuntu 24.04 x86-64 EC2 instance with 8 GiB RAM. Nginx serves the built frontend and forwards `/api/` to the native Python service. PostgreSQL 17 is the only required container. Voyager remains the external generation and verification provider.

| Component | Location |
| --- | --- |
| Source releases | `/opt/trustmed/releases/<40-character-commit-sha>` |
| Active release | `/opt/trustmed/current` |
| Python 3.12 environment | `/opt/trustmed/venv` |
| Activation command | `/opt/trustmed/bin/activate-release.sh` |
| Private configuration | `/etc/trustmed/server.env`, owned by `root:trustmed`, mode `0640` |
| Installed PostgreSQL Compose file | `/etc/trustmed/runtime/postgres.compose.yml`, owned by `root:root`, mode `0644` |
| Authoritative corpus | `/srv/trustmed/artifacts/corpus/authoritative-v2-next` |
| Saved embeddings | `/srv/trustmed/artifacts/embeddings/authoritative-v2-next` |
| Calibration | `/srv/trustmed/artifacts/calibration/trustscore_calibration_v1.json` |
| Model cache | `/var/cache/trustmed/huggingface` |

The API binds to `127.0.0.1:8765`; PostgreSQL binds to `127.0.0.1:55432`. Nginx listens on loopback port 80 only. Preview through an SSH tunnel while setting up HTTPS, authentication and public access. This runtime configuration does not change AWS networking or grant IAM permissions.

## Prepare the host

Install Python 3.12 with venv support, Docker Engine with the Compose plugin, Nginx, curl and standard Ubuntu utilities. Create a system account and the private configuration directory:

```bash
sudo useradd --system --home-dir /nonexistent --shell /usr/sbin/nologin trustmed
sudo install -d -o root -g trustmed -m 0755 /opt/trustmed /opt/trustmed/releases
sudo install -d -o root -g trustmed -m 0750 /etc/trustmed
sudo python3.12 -m venv /opt/trustmed/venv
```

Use an existing account if it has already been created. Install CPU-only PyTorch before installing the release's Python dependencies; the instance has no GPU. Install the project with its `database`, `orchestration`, `embeddings` and `graph` extras from a reviewed staging checkout. The browser server imports the Neo4j client even when a graph service is not configured. For example, replace `/path/to/staged-source` with the directory containing `pyproject.toml`:

```bash
sudo /opt/trustmed/venv/bin/python -m pip install --upgrade pip
sudo /opt/trustmed/venv/bin/python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
sudo /opt/trustmed/venv/bin/python -m pip install '/path/to/staged-source[database,orchestration,embeddings,graph]'
sudo /opt/trustmed/venv/bin/python -m pip check
```

Use a regular installation. The service loads the active release's `src` directory through `PYTHONPATH`. Activation deliberately preserves the shared venv. Review and install dependency changes before deploying a release that needs them; a source rollback does not undo changes to Python packages.

Create `/etc/trustmed/server.env` privately on the instance with the following variables. Supply the actual password and Voyager key through a private channel. Do not commit this file or print it in deployment logs. Use simple `NAME=value` lines, without shell commands or `export`, so systemd and Compose can both read it.

```dotenv
TRUSTMED_DB_HOST=127.0.0.1
TRUSTMED_DB_PORT=55432
TRUSTMED_DB_NAME=trustmed
TRUSTMED_DB_USER=trustmed
TRUSTMED_DB_PASSWORD=<private-database-password>
TRUSTMED_VOYAGER_API_KEY=<private-voyager-key>
TRUSTMED_VOYAGER_MODEL=qwen3-30b-a3b
TRUSTMED_VOYAGER_TIMEOUT_SECONDS=90
TRUSTMED_VOYAGER_MAX_RETRIES=1
```

Use the exact supported Voyager model ID from the authenticated catalog. The two Voyager settings above keep each request attempt bounded; Nginx allows 600 seconds without upstream response data. Set ownership and permissions after securely writing the file:

```bash
sudo chown root:trustmed /etc/trustmed/server.env
sudo chmod 0640 /etc/trustmed/server.env
```

Copy the corpus, embeddings, calibration and pinned encoder cache separately from the source release. The service account needs read access to every parent directory and artifact file, and write access to its model cache. Preserve the corpus manifest, documents and other snapshot files needed for PostgreSQL import. Keep these files outside the release store so a code activation cannot replace the data.

Run schema migrations and import the verified authoritative snapshot before activating the API, following [PostgreSQL persistence](postgresql_persistence.md). Use the same private environment, corpus and embedding paths. The deployment script starts PostgreSQL but does not run migrations or modify the imported corpus. Back up the database before schema changes, and keep schema changes compatible with the previous release when rollback is required.

All production Compose commands must use `--project-name trustmed`, `--env-file /etc/trustmed/server.env`, and the installed `/etc/trustmed/runtime/postgres.compose.yml`. The runtime installer copies this file from reviewed source into a root-owned location outside the release store. Source activation never executes uploaded Compose files as root. This fixes the database volume name as `trustmed_trustmed_postgres` and gives PostgreSQL the `unless-stopped` restart policy. Start only the `postgres` service; Neo4j is optional and is not part of this runtime. The `trustmed-postgres.service` unit starts and checks the container before the API after a host reboot. Docker also restarts the container after a daemon restart. Stopping the unit does not remove the container or its volume. Never use `docker compose down --volumes` on this instance. The first database initialization uses the private password; editing the environment file later does not rotate an existing PostgreSQL role's password.

## Install the runtime

Run this from the reviewed source tree after preparing the host:

```bash
sudo bash deploy/runtime/install-runtime.sh
```

The installer places the root-owned activation tools, PostgreSQL Compose file, systemd units and Nginx site on the instance, validates Nginx, enables the services and starts Nginx. It disables Ubuntu's default Nginx site when that site is the standard symlink. It leaves the API stopped until a release is activated. Re-run it explicitly when changing runtime configuration; source activation does not overwrite the installed services, Compose file, Nginx configuration or activation tool.

## Activate a release

The release archive must contain these paths at its root, with `frontend/dist` already built:

```text
pyproject.toml
alembic.ini
docker-compose.yml
src/
scripts/
configs/
alembic/
deploy/
frontend/dist/
```

Exclude secrets, local configuration, artifacts, virtual environments, dependency caches and Git history. Only regular files and directories are accepted; archive paths cannot traverse outside the release directory. The extractor also enforces a 256 MiB expanded size limit and 20,000 entries. Verify the archive's SHA-256 against the trusted build output before invoking activation; the commit argument identifies the release and is not an archive checksum.

```bash
sudo /opt/trustmed/bin/activate-release.sh \
  /var/lib/trustmed/deploy/<commit-sha>.tar.gz \
  <40-character-commit-sha>
```

Activation takes an exclusive lock, validates the release and required artifacts, checks the existing Python environment and Nginx configuration, and starts the healthy PostgreSQL container. It then atomically replaces `current`, restarts the API, reloads Nginx and waits up to 600 seconds for API readiness. Success requires the API's database health check, the same health check through Nginx, and an exact match between Nginx's `/` response and the selected release's `index.html`.

If activation fails after selecting the release, it restores the previous symlink, restarts the previous API and checks recovery. A first deployment failure stops the API and removes the failed `current` link. Release directories, database volumes, artifacts, secrets and failed staging directories are preserved. Allow at least 30 minutes for an automated activation command so startup and a possible recovery check can finish.

To select a retained release again, invoke the same command with that release's original staged archive and SHA. Existing release directories are reused only when their `.release-sha` marker matches; supplying a rebuilt archive for an existing SHA does not replace its extracted files. Package only trusted source for the named commit. Keep the archives and releases needed for rollback; remove older ones only through a separate, reviewed maintenance step.

## Check the running instance

```bash
sudo systemctl status trustmed-api.service trustmed-postgres.service nginx.service --no-pager
curl --fail http://127.0.0.1:8765/health
curl --fail http://127.0.0.1/api/health
curl --fail http://127.0.0.1/api/config
```

For a browser preview, forward a local port through the existing SSH connection and open `http://127.0.0.1:8080`:

```bash
ssh -N -L 8080:127.0.0.1:80 ubuntu@<instance-address>
```

The loopback Nginx listener remains private even if a security-group rule allows HTTP. Public access needs a separate reviewed TLS listener and access configuration. A successful deployment health check does not establish public availability.

Use `journalctl -u trustmed-api.service` locally for startup failures. Nginx access logging is disabled. `/api/` strips the prefix and rewrites the upstream Origin to `http://127.0.0.1:8765`, matching the Vite development proxy. NDJSON response buffering and compression are disabled, and request bodies are limited to 64 KiB.

Health checks establish database connectivity and successful startup, including Voyager catalog discovery. They do not exercise an answer, verify corpus provenance in PostgreSQL, or prove answer quality. Run a deliberate end-to-end chat check after the initial data import. See [AWS CI/CD](aws-cicd.md) for the build and SSH release workflow.

## Add public HTTPS and a team password

After activating a healthy release, point a DNS name at the instance's public IPv4 address and allow inbound TCP ports 80 and 443. A test name such as `trustmed.13-59-209-165.sslip.io` can be used while that address belongs to the instance. Keep the address stable or update DNS when replacing the instance.

Create a private, root-owned JSON file outside the source tree, with mode `0600` or `0640`, containing exactly `username` and `password`. The username accepts 1–64 ASCII letters, digits, periods, underscores or hyphens. Use a randomly generated password of 16–256 printable ASCII characters without spaces. Pass the file path to the installer; never put the password in command arguments or deployment logs.

```bash
sudo bash deploy/runtime/install-https.sh \
  trustmed.13-59-209-165.sslip.io \
  /etc/trustmed/team-access.json
```

An optional third argument supplies the Let's Encrypt account email. Without it, the installer registers without an email address. It installs Ubuntu's Certbot package when needed and verifies that the DNS name resolves to public IPv4 addresses. Successful HTTP-01 validation establishes that the name reaches this host.

The public Nginx listeners bind to the primary local IPv4 address used by the instance's default route. On EC2, public IPv4 traffic reaches this private interface through AWS address translation. This keeps `/etc/nginx/sites-enabled/trustmed` and the existing loopback port 80 health checks unchanged. During certificate issuance, public HTTP serves only the ACME webroot and returns `503` for all other paths. Once the certificate is ready, HTTP redirects to the configured HTTPS name.

HTTPS requires the team password for every UI and API route. Unrecognized Host headers are rejected. Passwords are hashed through OpenSSL's standard input; Nginx reads only `/etc/nginx/trustmed-team.htpasswd`, owned by `root:www-data` with mode `0640`. The installer does not display the password. Keep the input JSON private for rotation or manage it separately after installation.

The HTTPS proxy preserves the loopback API's Origin rewrite and unbuffered NDJSON responses. `/api/chat` permits six requests per minute per remote IP, with a burst of two, and returns `429` when the limit is exceeded. Requests are limited to 64 KiB and Nginx access logging remains disabled. The limit is shared by team members using the same public IP.

The installer validates Nginx before each reload, checks the public TLS listener with and without authentication, and verifies that a forged Host header cannot reach the API. It restores the previous public configuration and password hash if setup fails. Existing loopback configuration, source releases, artifacts and database data are preserved. Root-only backup files remain under `/etc/nginx/.trustmed-https.*` for inspection.

Certificate renewal runs through `certbot.timer`; a deploy hook validates and reloads Nginx after renewal. Keep port 80 reachable for future HTTP-01 renewals. Re-run the installer with a new private credentials file to rotate the team password. Source activations continue to use the existing loopback health checks and do not overwrite the public HTTPS site.
