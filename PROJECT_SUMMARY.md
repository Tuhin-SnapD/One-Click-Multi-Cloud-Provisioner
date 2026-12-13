# Project Summary

One Click Multi-Cloud Provisioner is an infrastructure starter for deploying a sample web API on AWS or Google Cloud.

## Included

- Terraform modules for provider networking, compute, and optional managed MySQL.
- Environment workspaces for separate development, staging, and production state.
- Ansible deployment of a Flask sample API behind Nginx and Gunicorn.
- Prometheus on the first application instance and Node Exporter on each instance.
- A Python orchestration CLI, scoped baseline cost estimate, and Terraform drift report.
- Python, Terraform, and Ansible validation in CI.

## Deployment safeguards

- Terraform plans are shown before apply by default. Automatic approval requires `--auto-approve`.
- SSH and Prometheus ingress require explicit restricted CIDR configuration.
- Database passwords have no repository default and must be supplied through Terraform's environment variables.
- Generated state, plan files, credentials, inventory, and reports are excluded from Git.

## Current limitations

- The sample app is a starter API, not a complete customer-facing product.
- HTTPS, remote state, organization-level identity controls, and production monitoring/alert routing must be configured by each deployment.
- Cost figures are illustrative baselines and exclude several usage-dependent services.
- A live AWS or GCP account is required to verify a real cloud deployment.

See [README.md](README.md) for setup, configuration, screenshots, deployment, validation, and cleanup instructions.
