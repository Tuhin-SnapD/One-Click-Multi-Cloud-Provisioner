#!/usr/bin/env python3
"""
One-Click Multi-Cloud Provisioner
Main entry point for provisioning infrastructure on AWS and GCP
"""

import os
import sys
import subprocess
import argparse
import json
import platform
from pathlib import Path

# Fix Windows encoding issues
if platform.system() == "Windows":
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')
    if sys.stderr.encoding != 'utf-8':
        sys.stderr.reconfigure(encoding='utf-8')

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from modules.cost_estimator import CostEstimator
except ImportError:
    CostEstimator = None


class Provisioner:
    """Main provisioner class that orchestrates Terraform and Ansible"""
    
    def __init__(
        self,
        cloud: str,
        environment: str,
        enable_db: bool = False,
        skip_costs: bool = False,
        auto_approve: bool = False,
        ssh_private_key: str = "",
        ansible_user: str = "ubuntu",
    ):
        self.cloud = cloud.lower()
        self.environment = environment.lower()
        self.enable_db = enable_db
        self.skip_costs = skip_costs
        self.auto_approve = auto_approve
        self.ssh_private_key = ssh_private_key
        self.ansible_user = ansible_user
        self.project_root = Path(__file__).parent.parent
        self.terraform_dir = self.project_root / "terraform" / self.cloud
        self.ansible_dir = self.project_root / "ansible"
        
        # Validate cloud provider
        if self.cloud not in ["aws", "gcp"]:
            raise ValueError(f"Unsupported cloud provider: {cloud}. Supported: aws, gcp")
        
        # Validate environment
        if self.environment not in ["dev", "staging", "prod"]:
            raise ValueError(f"Unsupported environment: {environment}. Supported: dev, staging, prod")
    
    def check_prerequisites(self):
        """Check if required tools are installed"""
        required_tools = {
            "terraform": ["terraform", "version"],
            "python": [sys.executable, "--version"],
        }
        
        ansible_available = False
        try:
            subprocess.run(["ansible-playbook", "--version"], capture_output=True, check=True)
            ansible_available = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            if platform.system() == "Windows":
                print("Ansible is not supported as a native Windows control node. Run this project inside WSL 2.")
        
        missing_tools = []
        for tool, check_cmd in required_tools.items():
            try:
                subprocess.run(check_cmd, capture_output=True, check=True)
            except (subprocess.CalledProcessError, FileNotFoundError):
                missing_tools.append(tool)
        
        if not ansible_available:
            missing_tools.append("ansible")
        
        if missing_tools:
            print(f"❌ Missing required tools: {', '.join(missing_tools)}")
            print("Install Terraform and Ansible for this operating system; then verify with: python setup.py check")
            sys.exit(1)
        
        print("✅ All prerequisites met")
    
    def initialize_terraform(self):
        """Initialize Terraform in the cloud-specific directory"""
        print(f"\n🔧 Initializing Terraform for {self.cloud.upper()}...")
        try:
            terraform_env = self._terraform_environment()
            subprocess.run(
                ["terraform", "init", "-input=false"],
                cwd=self.terraform_dir,
                env=terraform_env,
                check=True,
            )
            selected = subprocess.run(
                ["terraform", "workspace", "select", self.environment],
                cwd=self.terraform_dir,
                env=terraform_env,
                capture_output=True,
                text=True,
                check=False,
            )
            if selected.returncode != 0:
                subprocess.run(
                    ["terraform", "workspace", "new", self.environment],
                    cwd=self.terraform_dir,
                    env=terraform_env,
                    check=True,
                )
            print("✅ Terraform initialized successfully")
        except subprocess.CalledProcessError as e:
            print(f"❌ Terraform initialization failed: {e}")
            sys.exit(1)
    
    def plan_terraform(self):
        """Run Terraform plan"""
        print(f"\n📋 Running Terraform plan for {self.cloud.upper()}...")
        
        env = self._terraform_environment()
        
        try:
            result = subprocess.run(
                [
                    "terraform", "plan", "-input=false",
                    "-var", f"environment={self.environment}",
                    "-var", f"enable_db={str(self.enable_db).lower()}",
                ],
                cwd=self.terraform_dir,
                env=env,
                check=True
            )
            print("✅ Terraform plan completed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Terraform plan failed: {e}")
            return False
    
    def apply_terraform(self):
        """Apply Terraform configuration"""
        print(f"\n🚀 Applying Terraform configuration for {self.cloud.upper()}...")
        
        env = self._terraform_environment()
        command = [
            "terraform", "apply", "-input=false",
            "-var", f"environment={self.environment}",
            "-var", f"enable_db={str(self.enable_db).lower()}",
        ]
        if self.auto_approve:
            command.append("-auto-approve")
        
        try:
            subprocess.run(
                command,
                cwd=self.terraform_dir,
                env=env,
                check=True
            )
            print("✅ Terraform apply completed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Terraform apply failed: {e}")
            return False
    
    def get_terraform_outputs(self) -> dict:
        """Get Terraform outputs as JSON"""
        try:
            result = subprocess.run(
                ["terraform", "output", "-json"],
                cwd=self.terraform_dir,
                env=self._terraform_environment(),
                capture_output=True,
                text=True,
                check=True
            )
            return json.loads(result.stdout)
        except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError):
            return {}

    def _terraform_environment(self) -> dict:
        """Return Terraform inputs without changing the process environment."""
        env = os.environ.copy()
        env.pop("TF_WORKSPACE", None)
        return env
    
    def run_ansible(self):
        """Run Ansible playbooks for application deployment"""
        print(f"\n📦 Running Ansible playbooks...")
        
        # Get Terraform outputs to pass to Ansible
        outputs = self.get_terraform_outputs()
        
        # Create inventory file dynamically
        inventory_file = self.ansible_dir / "inventory" / f"{self.cloud}-{self.environment}.ini"
        inventory_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Extract instance IPs from Terraform outputs
        instance_ips = []
        private_ips = []
        if self.cloud == "aws":
            if "instance_public_ips" in outputs:
                instance_ips = outputs["instance_public_ips"]["value"]
            if "instance_private_ips" in outputs:
                private_ips = outputs["instance_private_ips"]["value"]
        elif self.cloud == "gcp":
            if "instance_ips" in outputs:
                instance_ips = outputs["instance_ips"]["value"]
            if "instance_internal_ips" in outputs:
                private_ips = outputs["instance_internal_ips"]["value"]

        if not instance_ips:
            print("❌ Terraform returned no instance IPs. Check that apply completed and outputs exist.")
            return False
        
        # Create inventory content
        inventory_content = "[app_servers]\n"
        for idx, ip in enumerate(instance_ips, 1):
            private_ip = private_ips[idx - 1] if idx <= len(private_ips) else ip
            inventory_content += (
                f"instance{idx} ansible_host={ip} ansible_private_ip={private_ip} "
                f"ansible_user={self.ansible_user} ansible_python_interpreter=/usr/bin/python3\n"
            )
        inventory_content += "\n[prometheus_server]\ninstance1\n"
        
        inventory_file.write_text(inventory_content)
        
        # Run Ansible playbook
        playbook = self.ansible_dir / "playbooks" / "deploy.yml"
        
        command = [
            "ansible-playbook",
            "-i", str(inventory_file),
            str(playbook),
            "-e", f"cloud_provider={self.cloud}",
            "-e", f"environment={self.environment}",
        ]
        if self.ssh_private_key:
            command.extend(["--private-key", self.ssh_private_key])

        try:
            subprocess.run(
                command,
                cwd=self.ansible_dir,
                check=True
            )
            print("✅ Ansible deployment completed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ Ansible deployment failed: {e}")
            return False
    
    def estimate_costs(self):
        """Estimate infrastructure costs"""
        if self.skip_costs:
            print("Skipping cost estimate as requested.")
            return
        if CostEstimator is None:
            print("⚠️  Cost estimator module not available, skipping cost estimation")
            return
        
        print(f"\n💰 Estimating infrastructure costs for {self.cloud.upper()}...")
        
        try:
            estimator = CostEstimator(self.cloud, self.environment, self.enable_db)
            cost_summary = estimator.estimate()
            estimator.print_summary(cost_summary)
        except Exception as e:
            print(f"⚠️  Cost estimation failed: {e}")
            print("Continuing with provisioning...")
    
    def provision(self):
        """Main provisioning workflow"""
        print(f"\n{'='*60}")
        print(f"🚀 Starting Multi-Cloud Provisioning")
        print(f"   Cloud: {self.cloud.upper()}")
        print(f"   Environment: {self.environment.upper()}")
        print(f"   Database: {'Enabled' if self.enable_db else 'Disabled'}")
        print(f"{'='*60}\n")
        
        # Step 1: Check prerequisites
        self.check_prerequisites()
        
        # Step 2: Estimate costs
        self.estimate_costs()
        
        # Step 3: Initialize Terraform
        self.initialize_terraform()
        
        # Step 4: Plan Terraform
        if not self.plan_terraform():
            sys.exit(1)
        
        # Step 5: Apply Terraform
        if not self.apply_terraform():
            sys.exit(1)
        
        # Step 6: Run Ansible
        if not self.run_ansible():
            print("❌ Infrastructure was applied, but application deployment failed.")
            sys.exit(1)
        
        print(f"\n{'='*60}")
        print(f"✅ Provisioning completed successfully!")
        print(f"{'='*60}\n")
        
        # Print outputs
        outputs = self.get_terraform_outputs()
        if outputs:
            print("📊 Infrastructure Outputs:")
            for key, value in outputs.items():
                print(f"   {key}: {value.get('value', 'N/A')}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="One-Click Multi-Cloud Provisioner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python provision.py --cloud aws --env staging
  python provision.py --cloud gcp --env prod --enable-db
  python provision.py --cloud aws --env dev
        """
    )
    
    parser.add_argument(
        "--cloud",
        required=True,
        choices=["aws", "gcp"],
        help="Cloud provider (aws or gcp)"
    )
    
    parser.add_argument(
        "--env",
        required=True,
        choices=["dev", "staging", "prod"],
        help="Environment (dev, staging, or prod)"
    )
    
    parser.add_argument(
        "--enable-db",
        action="store_true",
        help="Enable database provisioning (RDS for AWS, CloudSQL for GCP)"
    )
    
    parser.add_argument(
        "--skip-costs",
        action="store_true",
        help="Skip cost estimation"
    )

    parser.add_argument(
        "--auto-approve",
        action="store_true",
        help="Apply Terraform without an interactive confirmation"
    )

    parser.add_argument(
        "--ssh-private-key",
        help="Private SSH key file for Ansible (omit to use your SSH agent/default key)"
    )

    parser.add_argument(
        "--ansible-user",
        default="ubuntu",
        help="SSH user configured for the cloud instances (default: ubuntu)"
    )
    
    args = parser.parse_args()
    
    try:
        provisioner = Provisioner(
            cloud=args.cloud,
            environment=args.env,
            enable_db=args.enable_db,
            skip_costs=args.skip_costs,
            auto_approve=args.auto_approve,
            ssh_private_key=args.ssh_private_key or "",
            ansible_user=args.ansible_user,
        )
        provisioner.provision()
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

