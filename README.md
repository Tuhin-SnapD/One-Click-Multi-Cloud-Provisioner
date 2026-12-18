# One Click Multi-Cloud Provisioner

**A practical Terraform and Ansible starter for deploying the same small web service to AWS or Google Cloud.** The CLI provisions a network and compute instances, installs a Flask API behind Nginx and Gunicorn, adds Prometheus monitoring, and checks the app health endpoint before reporting success.

> This repository is an infrastructure starter, not a turnkey production platform. Review the plan and estimated costs, configure restricted access and remote Terraform state, and add TLS and your organization’s operational controls before using it for production workloads.

![Architecture overview](docs/images/architecture.svg)

[![CI](https://github.com/Tuhin-SnapD/One-Click-Multi-Cloud-Provisioner/actions/workflows/central-ci.yml/badge.svg)](https://github.com/Tuhin-SnapD/One-Click-Multi-Cloud-Provisioner/actions/workflows/central-ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Terraform](https://img.shields.io/badge/terraform-%3E%3D1.6-7B42BC.svg)](terraform)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](requirements.txt)

> **Status:** a working starter, not a platform. One command provisions a network and a single compute instance on AWS or Google Cloud, installs a Flask API behind Nginx and Gunicorn with Prometheus monitoring, and checks the health endpoint before reporting success. State, secret handling and cost scope are documented below; scaling, upgrades and multi-environment promotion are out of scope.

## What it provisions

| Layer | AWS | Google Cloud |
| --- | --- | --- |
| Network | VPC, public and private subnets, internet gateway, optional NAT gateway | VPC, public and private subnets, optional Cloud NAT |
| App compute | Ubuntu 22.04 EC2 instances with encrypted root disks | Ubuntu 22.04 Compute Engine instances |
| Optional database | Encrypted MySQL RDS in private subnets | Private-IP MySQL Cloud SQL |
| App runtime | Flask API served by Gunicorn on localhost, reverse proxied by Nginx on port 80 | Same |
| Monitoring | Prometheus on the first instance; Node Exporter on each instance | Same |

### Service endpoints

| Endpoint | Access |
| --- | --- |
| `http://<instance-ip>/` | Public sample app status |
| `http://<instance-ip>/healthz` | Health check used after deployment |
| `http://<instance-ip>/api/status` | Sample service metadata |
| `http://<first-instance-ip>:9090` | Prometheus, only when an administrator CIDR is configured |
| Port `9100` | Node Exporter, restricted to the private network |
| Port `22` | SSH, restricted to the configured administrator CIDR list |

HTTPS is not configured in this starter. Add a certificate and an HTTPS termination layer before exposing a production service.

## Screenshots

The CLI visual is rendered from the actual `--help` output; it shows interface options, not a claim that cloud resources have already been deployed. The architecture image shows the deployment flow and resulting service components.

![CLI screen preview](docs/images/cli-preview.svg)

![Local application status page](docs/images/app-status.png)

![Provisioning workflow](docs/images/architecture.svg)

The app image is rendered locally from the Flask home route. It does not imply that cloud resources have been provisioned.

## Requirements

- Python 3.9 or newer
- Terraform 1.5 or newer
- [Ansible](https://docs.ansible.com/projects/ansible/latest/installation_guide/) on a Linux control node. On Windows, use WSL 2 and run the full workflow from WSL.
- An AWS account and credentials for AWS deployments, or a Google Cloud project with billing enabled and credentials for GCP deployments.
- An existing AWS EC2 key pair for AWS, or an OpenSSH public key for GCP.

Terraform handles cloud authentication through its normal provider credential chains. AWS CLI and Google Cloud CLI are optional but useful for configuring and checking credentials.

## Quick start

### 1. Clone the repository

```bash
git clone https://github.com/Tuhin-SnapD/One-Click-Multi-Cloud-Provisioner.git oneclick
cd oneclick
```

### 2. Install Python development dependencies

Linux or WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
python setup.py install-dev-deps
python -m pip install ansible-core
```

Install Terraform in WSL by following the [official Terraform CLI install guide](https://developer.hashicorp.com/terraform/install). On Windows, start WSL 2 and run the commands from the repository directory mounted under `/mnt/c/...`, or clone the repository inside the WSL filesystem. Install Terraform and Ansible inside WSL as well.

### Local application preview

The sample service runs locally without cloud credentials:

```bash
python app/app.py
```

Open `http://127.0.0.1:5000`. The local command uses Flask's development server; cloud deployments use Gunicorn behind Nginx.

### 3. Configure AWS or GCP

Copy the example for the cloud you will deploy to:

```bash
cp terraform/aws/terraform.tfvars.example terraform/aws/terraform.tfvars
# or
cp terraform/gcp/terraform.tfvars.example terraform/gcp/terraform.tfvars
```

Edit the selected file before provisioning:

- AWS: set `key_pair_name` to an existing EC2 key pair.
- GCP: set `gcp_project_id` and replace `ssh_public_key` with your public key.
- For both: replace the example `ssh_allowed_cidrs` value with your public IP in `/32` form. Set `monitoring_allowed_cidrs` if you need to open the Prometheus UI.
- Optional overrides include `instance_count`, `instance_type`, subnets, and region.

Configure credentials with your normal provider method, for example `aws configure` or `gcloud auth application-default login`.

If you enable a managed database, provide a unique password through the environment. Do not put it in `terraform.tfvars` or commit it:

```bash
read -s TF_VAR_db_password
export TF_VAR_db_password
```

### 4. Plan and deploy

The default command shows the Terraform plan and asks Terraform for interactive approval before applying it. Ansible connects using your SSH agent/default key, or the private key supplied with `--ssh-private-key`.

```bash
python scripts/provision.py --cloud aws --env dev --ssh-private-key ~/.ssh/my-ec2-key.pem
```

For GCP, use the same command with `--cloud gcp`. If your GCP public key uses a different login name, pass `--ansible-user` to match `ssh_user` in the GCP tfvars file.

For a deployment with a managed database:

```bash
python scripts/provision.py --cloud gcp --env staging --enable-db --ssh-private-key ~/.ssh/id_ed25519
```

For a non-interactive run, explicitly opt in to Terraform’s automatic approval:

```bash
python scripts/provision.py --cloud aws --env dev --auto-approve --ssh-private-key ~/.ssh/my-ec2-key.pem
```

Use `--skip-costs` to omit the baseline estimate. It does not change Terraform’s plan or resources.

After Terraform applies, the CLI creates an Ansible inventory from the actual public and private IP outputs, deploys the application and monitoring, and checks `/healthz`. It exits with an error if Terraform returns no instance IPs or Ansible fails.

### 5. Verify the service

The CLI prints Terraform outputs after deployment. Open an `application_urls` entry and check `/healthz` or `/api/status`. The Prometheus URL is printed only when `monitoring_allowed_cidrs` is configured.

## Environment defaults

| Environment | AWS compute | GCP compute | Instances |
| --- | --- | --- | ---: |
| `dev` | `t3.medium` | `n1-standard-1` | 1 |
| `staging` | `t3.large` | `n1-standard-2` | 1 |
| `prod` | `t3.large` | `n1-standard-2` | 2 |

The provisioner creates/selects a Terraform workspace for the selected environment and passes that environment explicitly, so `dev`, `staging`, and `prod` have separate state. Terraform locals and the baseline estimator use the same size and count defaults. Explicit tfvars values override instance sizes and counts; compare those overrides with the estimate before applying.

Default regions are `us-east-1` / `us-east1` for `dev` and `us-west-2` / `us-west1` for `staging` and `prod` (AWS / Google Cloud respectively). Region and zone variables can be overridden in the selected tfvars file.

## Cost estimate scope

The estimator is a **baseline**, not a live price quote. It uses local example rates for compute, disk, and the optional managed database. It excludes NAT gateways, load balancers, network egress, taxes, support, discounts, and usage variation. Use the cloud provider’s pricing calculator for a complete forecast.

## Drift detection

Initialize the cloud’s Terraform directory once, then run a read-only plan check:

```bash
python scripts/drift_detector.py --cloud aws --env dev
python scripts/drift_detector.py --cloud gcp --env staging
```

Reports are written under `reports/`, which is ignored by Git. The detector reports Terraform errors separately from a clean no-drift result. Email alerts can be configured with `--email-config`; keep SMTP credentials outside the repository.

## State and secret handling

- Terraform state can contain database credentials and other sensitive values. `sensitive = true` hides values in selected CLI output; it does not encrypt state.
- The default backend is local for a single-user development setup. Before team or production use, configure a secured S3 or GCS backend with encryption, access controls, and state locking.
- Terraform state, plan files, tfvars, inventories, credentials, and local test artifacts are excluded from Git.
- SSH and Prometheus access are restricted to explicit CIDR lists. Do not use `0.0.0.0/0` for administrative access.
- The GCP VM service account has no project-wide instance administration role.
- The sample app runs as an unprivileged service account and is served through Nginx and Gunicorn; it is an example API, not an application framework for your product.

## Tests and validation

Run the Python suite:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The GitHub Actions workflow runs Python tests, validates both Terraform configurations without a remote backend, checks Ansible syntax, and smoke-checks the CLI help. No cloud resources are created by CI.

## Repository layout

```text
.
├── ansible/                  # App, Nginx, Prometheus, and Node Exporter roles
├── app/                      # Locally runnable sample status application
├── docs/images/              # README architecture and CLI visuals
├── modules/                  # Cost estimate and drift-report logic
├── scripts/                  # Provisioning and drift-detection CLIs
├── terraform/aws/            # AWS VPC, EC2, and optional RDS
├── terraform/gcp/            # GCP VPC, Compute Engine, and optional Cloud SQL
├── tests/                    # Python unit and integration tests
├── requirements-dev.txt
└── README.md
```

## Cleanup

To remove a development environment, change into its Terraform directory and use the same tfvars and credentials used to create it:

```bash
cd terraform/aws
terraform workspace select dev
terraform destroy -var-file=terraform.tfvars -var="environment=dev"
```

For GCP, use `terraform/gcp`. Select the matching environment workspace and pass `-var="environment=<env>"`. If the environment includes a database, also pass `-var="enable_db=true"` and provide `TF_VAR_db_password`. Production Cloud SQL has deletion protection enabled; review backups and retention before changing that setting.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
