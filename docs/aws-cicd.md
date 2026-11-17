# GitHub Actions deployment

The workflow tests pull requests and main-branch updates. After verification, a main-branch run streams a checked release over SSH to the existing EC2 instance. AWS accounts whose managed policies restrict IAM identity providers can use this deployment path without changing their account plan or AWS permissions.

The runtime must first be prepared using [AWS deployment](aws-deployment.md). Corpus files, saved vectors, calibration, PostgreSQL data, model weights and application credentials stay on the host. Release packages contain application source and built frontend assets. They exclude local settings, private keys, generated data, dependencies and Git history.

## Restricted deployment account

Create a separate Ed25519 key pair on a trusted computer. Keep the private key out of the repository and off the EC2 host. Copy only the public key to the host, then install the deployment transport from reviewed source:

```bash
sudo bash deploy/ssh/install.sh /path/to/deployment-key.pub
```

The installer creates `trustmed-deploy`, a root-owned authorized-keys file with a forced command, and a validating activation wrapper. The deployment key cannot request a shell, SFTP, a pseudo-terminal, agent forwarding or port forwarding. The receiver accepts only `deploy <40-character-commit-sha> <64-character-sha256>` followed by the archive on stdin. Uploads have a 16 MiB size limit and a 120-second deadline.

The archive's checksum is verified before activation and again while copying into the root-owned upload store. Symlinks, wrong ownership and writable upload files are rejected. A sudo rule permits only the fixed validating wrapper; the existing archive extractor, health checks and rollback control activation. Root-run Docker commands use the separately installed `/etc/trustmed/runtime/postgres.compose.yml`, never Compose files from an uploaded release. The deployment key can change application code and access its credentials and data, so treat it as privileged.

SSH password authentication, keyboard-interactive authentication and direct root login are disabled. Your separate Ubuntu administrator key remains available. The public SSH host key must be pinned in GitHub before deployment.

GitHub-hosted runners have changing source IP addresses. The instance's SSH security-group rule must permit the chosen runner network. For this short-lived demo, port 22 is reachable over IPv4 and accepts keys only. A stable runner network can use a narrower allowlist. HTTP and HTTPS rules serve the password-protected website; PostgreSQL and the Python API remain private.

## Repository configuration

Set these Actions variables:

| Variable | Value |
| --- | --- |
| `DEPLOY_HOST` | Instance public IPv4 or hostname |
| `DEPLOY_SSH_PORT` | `22`, unless another SSH port is configured |
| `DEPLOY_SSH_HOST_KEY` | One complete known_hosts record: `<host> ssh-ed25519 <public-key>` |

Set the Actions secret `DEPLOY_SSH_KEY` to the dedicated private key. For a nonstandard port, the known_hosts host field is `[host]:port`. Obtain the public host key through a previously verified administrative connection, not an unchecked network scan. The workflow requires strict host-key verification and does not accept an unknown or changed host key.

Application API keys and database passwords remain in `/etc/trustmed/server.env`. GitHub needs only the dedicated deployment key. Missing deployment configuration is reported explicitly; it does not turn a successful build into a claim that deployment happened.

## Workflow behavior

The verification job runs the Python suite with lightweight test dependencies, frontend unit tests, and the TypeScript/Vite production build. It does not download an embedding model or establish clinical accuracy. Live integration checks remain opt-in.

The release is packaged from tracked source with the built `frontend/dist`, validated against excluded paths, and assigned a SHA-256 digest. A GitHub workflow artifact transfers it to the deploy job. Deployments run only for main, are serialized, and do not cancel an activation already in progress.

The deploy job writes its private key to a mode-0600 temporary file, validates the pinned host record and artifact digest, and streams the archive through the forced command. Temporary authentication files are removed even on failure. Success is recorded only when remote API/database/Nginx checks pass. The host retains verified archives in `/opt/trustmed/upload-store` for rollback.

Activation preserves the shared Python environment, imported corpus and database. Dependency changes, migrations, the installed PostgreSQL Compose file and service changes require separate host maintenance. Public HTTPS and its team password are installed independently and survive source activation. See the runtime guide for health checks and rollback.

Anyone who can change trusted main-branch code or its workflow can affect deployment. Require review and the verify job before merging. Rotate a deployment key by replacing the root-owned public key on the instance and updating the encrypted repository secret. Never paste the private key into workflow commands or logs.

## Verify the setup

After installing the restricted account, first verify that an attempted shell command is rejected. Then stream one reviewed archive from a trusted computer and compare `/opt/trustmed/current/.release-sha` with its commit. Check the API, public HTTPS authentication and one deliberate chat request.

Open a pull request and require the hosted verification job. After merging, inspect the deploy job and the recorded host commit. A passing local build or prepared workflow does not establish that a GitHub-hosted runner can reach SSH or activate a release.
