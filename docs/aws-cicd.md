# GitHub Actions deployment

`.github/workflows/deploy.yml` builds and tests every push to `main`. Once the AWS settings below exist, the same run uploads a release to a private S3 bucket and activates it on one EC2 instance through Systems Manager. Use **Actions → Build and deploy → Run workflow → main** to redeploy the current main commit. Runs are serialized; an active deployment is allowed to finish.

The host must first be prepared using [AWS deployment](aws-deployment.md). The application, PostgreSQL data, model files, corpus, and host configuration remain on the instance. Deployment packages contain tracked application source, scripts, configurations, migrations, deployment files, and the built `frontend/dist`. They exclude `.git`, `.env` files, `.local`, data, model weights, and dependencies. Runtime credentials stay in the root-owned host environment file.

## AWS setup

Use the same AWS account and region for the bucket, instance, and roles. The default region is `us-east-2`. All JSON files in `deploy/iam` are templates: replace every `<...>` value before applying them.

1. Create a dedicated S3 bucket with all four **Block Public Access** settings enabled, **Bucket owner enforced** object ownership, and default SSE-S3 (`AES256`) encryption. Apply `artifact-bucket-policy.json` to require TLS and explicit AES256 uploads. A lifecycle rule can expire `releases/` objects after a suitable retention period, such as 30 days.
2. Create an EC2 role using `ec2-trust.json`. Attach AWS's `AmazonSSMManagedInstanceCore` managed policy and the scoped `ec2-artifact-read-policy.json`. Add the role to an instance profile and attach that profile to the deployment instance. Require IMDSv2 on the instance.
3. Install and start SSM Agent and AWS CLI v2 on the host. Allow outbound HTTPS to the regional Systems Manager endpoints and S3, either through Internet/NAT access or appropriate VPC endpoints. Confirm the instance appears **Online** in Systems Manager. No inbound SSH rule is needed for this workflow.
4. Tag the instance `TrustMedDeploy=production`. The deployment policy checks both this tag and the exact instance ARN.
5. Add the IAM OIDC provider `https://token.actions.githubusercontent.com` with audience `sts.amazonaws.com`. Create a separate GitHub deployment role using `github-oidc-trust.json`; attach `github-deploy-policy.json`. This role can upload only under the bucket's `releases/` prefix and send `AWS-RunShellScript` commands only to the designated instance. The EC2 role can read only that artifact prefix in S3.

SSM's `GetCommandInvocation` action does not support resource-level restriction, so its status-read statement uses `Resource: "*"`. The workflow requests only status and prints no command output. See the [AWS Systems Manager authorization reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_ssm.html) and [tag-based Run Command restrictions](https://docs.aws.amazon.com/systems-manager/latest/userguide/run-command-setting-up.html#run-command-setting-up-cmdsec).

## Match the GitHub OIDC subject

Set `<EXACT_MAIN_BRANCH_SUBJECT>` to the exact subject emitted for this repository's `main` branch. The workflow deliberately has no GitHub job `environment`, because adding one changes the subject's branch context.

For the legacy format, the value is:

```text
repo:sanskarsri26/Trustmed-AI:ref:refs/heads/main
```

For the immutable format, substitute the real numeric owner and repository IDs:

```text
repo:sanskarsri26@<OWNER_ID>/Trustmed-AI@<REPOSITORY_ID>:ref:refs/heads/main
```

Repositories created, renamed, or transferred after July 15, 2026 use immutable subjects; older repositories can opt in. Check this repository's Actions OIDC settings and any subject customization before selecting the format. Read the IDs with an authenticated GitHub CLI session if needed:

```sh
gh api repos/sanskarsri26/Trustmed-AI \
  --jq '{owner: .owner.login, owner_id: .owner.id, repository: .name, repository_id: .id, created_at: .created_at}'
```

Keep the trust policy's `StringEquals` match exact and its audience `sts.amazonaws.com`. A repository's creation date alone does not reveal later opt-ins, renames, transfers, or custom subjects. The configured subject must match the emitted claim. See [GitHub's OIDC reference](https://docs.github.com/en/actions/reference/security/oidc#immutable-subject-claims) and [OIDC with AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws).

## Repository variables

In **Settings → Secrets and variables → Actions → Variables**, add:

| Variable | Value |
| --- | --- |
| `AWS_REGION` | `us-east-2`, or the selected region |
| `AWS_DEPLOY_ROLE_ARN` | ARN of the GitHub OIDC deployment role |
| `AWS_DEPLOY_BUCKET` | Private artifact bucket name, without `s3://` |
| `AWS_INSTANCE_ID` | Exact managed EC2 instance ID |

These values identify infrastructure and are not credentials. No AWS access key, secret access key, SSH private key, database password, or model API token belongs in the workflow. GitHub obtains temporary AWS credentials through OIDC; the instance uses its attached role to download the artifact.

With any required variable missing, the tests and build still run, and the deployment job is skipped. A manual run from a branch other than `main` also skips deployment. Protect `main` with pull-request review and require the `verify` job before merging. Anyone who can change trusted main-branch code or this workflow can deploy code to the designated host.

## Release behavior

The verification job runs the Python suite with the declared test, database, graph, and orchestration dependencies, omitting the heavyweight `sentence-transformers` installation. The tests use fake encoders; live Neo4j, opt-in PostgreSQL/Sol tests, real embeddings, and model inference are not established by a passing CI run. Frontend unit tests and a TypeScript/Vite production build must also pass. The host's Python environment and model installation are prepared separately; dependency or system-service changes require the maintenance steps in the deployment guide.

The checked release is retained as a GitHub workflow artifact for three days. The deployment job validates its SHA-256 checksum, uploads it to `s3://<bucket>/releases/<commit>/<run>-<attempt>.tar.gz` with SSE-S3 encryption, then submits a Run Command to the exact configured instance. The host downloads it using its own role, verifies the checksum again, and runs:

```sh
/opt/trustmed/bin/activate-release.sh /var/lib/trustmed/deploy/<release>.tar.gz <40-character-commit-sha>
```

The activation script checks the archive, switches the release, restarts the service, and runs readiness checks with rollback on failure. Nginx's initial configuration listens on loopback for an SSH preview; public DNS and HTTPS are separate host setup steps. This workflow does not change the host firewall, publish a public endpoint, run database migrations, or install new Python dependencies.

The action references are pinned to complete upstream commit SHAs. When updating them, verify the new commit in the official [actions](https://github.com/actions) or [aws-actions](https://github.com/aws-actions/configure-aws-credentials) repository and review the release notes.

## Check a deployment

The Actions summary records the deployed commit and Systems Manager command ID only after the remote activation succeeds. The status polling budget is 35 minutes; the remote command has a two-minute delivery timeout and a 30-minute execution limit to allow readiness checks and rollback. On failure, inspect that command in Systems Manager and the host's `trustmed-api.service` logs, then follow the rollback instructions in [AWS deployment](aws-deployment.md). Application logs and environment values are not copied into Actions output.

Before enabling automatic deployment, complete one manual run on `main`, verify the commit recorded in `/opt/trustmed/current/.release-sha`, and check the UI and `/health` through the host access method. Local validation of these files does not confirm that the AWS roles, bucket, SSM connection, or production application are configured.
