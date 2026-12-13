"""Illustrative monthly infrastructure estimates for the default Terraform sizes.

These estimates deliberately use local assumptions: cloud billing catalogs require
account access and are not directly comparable across usage patterns. The printed
summary states which components are included and excluded.
"""

from typing import Dict


class CostEstimator:
    """Estimate baseline compute, disk, and optional managed database costs."""

    HOURS_PER_MONTH = 730

    AWS_COMPUTE_HOURLY = {
        "t3.medium": {"us-east-1": 0.0416, "us-west-2": 0.0416},
        "t3.large": {"us-east-1": 0.0832, "us-west-2": 0.0832},
    }
    AWS_DATABASE_HOURLY = {
        "db.t3.micro": {"us-east-1": 0.017, "us-west-2": 0.017},
        "db.t3.small": {"us-east-1": 0.034, "us-west-2": 0.034},
    }
    GCP_COMPUTE_HOURLY = {
        "n1-standard-1": {"us-east1": 0.0475, "us-west1": 0.0475},
        "n1-standard-2": {"us-east1": 0.095, "us-west1": 0.095},
    }
    GCP_DATABASE_HOURLY = {
        "db-f1-micro": {"us-east1": 0.015, "us-west1": 0.015},
        "db-g1-small": {"us-east1": 0.025, "us-west1": 0.025},
    }

    def __init__(self, cloud: str, environment: str, enable_db: bool = False):
        self.cloud = cloud.lower()
        self.environment = environment.lower()
        self.enable_db = enable_db
        self.region = self._get_region()

    def _get_region(self) -> str:
        region_map = {
            "aws": {"dev": "us-east-1", "staging": "us-west-2", "prod": "us-west-2"},
            "gcp": {"dev": "us-east1", "staging": "us-west1", "prod": "us-west1"},
        }
        return region_map.get(self.cloud, {}).get(self.environment, "us-east-1")

    def _get_instance_type(self) -> str:
        instance_map = {
            "aws": {"dev": "t3.medium", "staging": "t3.large", "prod": "t3.large"},
            "gcp": {"dev": "n1-standard-1", "staging": "n1-standard-2", "prod": "n1-standard-2"},
        }
        return instance_map.get(self.cloud, {}).get(self.environment, "t3.medium")

    def _get_db_instance_type(self) -> str:
        db_map = {
            "aws": {"dev": "db.t3.micro", "staging": "db.t3.small", "prod": "db.t3.small"},
            "gcp": {"dev": "db-f1-micro", "staging": "db-g1-small", "prod": "db-g1-small"},
        }
        return db_map.get(self.cloud, {}).get(self.environment, "db.t3.micro")

    def _build_estimate(self, compute_rates: Dict, database_rates: Dict, disk_rate: float) -> Dict:
        instance_type = self._get_instance_type()
        instance_count = 2 if self.environment == "prod" else 1
        instance_hourly = compute_rates.get(instance_type, {}).get(self.region)
        if instance_hourly is None:
            raise ValueError(f"No estimate rate for {instance_type} in {self.region}")

        compute_monthly = instance_hourly * instance_count * self.HOURS_PER_MONTH
        disk_gb = 30 * instance_count
        storage_monthly = disk_gb * disk_rate

        database_type = self._get_db_instance_type() if self.enable_db else None
        database_monthly = 0.0
        if self.enable_db:
            database_hourly = database_rates.get(database_type, {}).get(self.region)
            if database_hourly is None:
                raise ValueError(f"No estimate rate for {database_type} in {self.region}")
            database_monthly = database_hourly * self.HOURS_PER_MONTH
            disk_gb += 20
            storage_monthly += 20 * disk_rate

        monthly = compute_monthly + storage_monthly + database_monthly
        return {
            "compute": {
                "instances": instance_count,
                "type": instance_type,
                "hourly": instance_hourly,
                "monthly": compute_monthly,
            },
            "storage": {"gb": disk_gb, "monthly": storage_monthly},
            "data_transfer": {"monthly": 0.0, "included": False},
            "database": {
                "enabled": self.enable_db,
                "type": database_type,
                "monthly": database_monthly,
            },
            "total_monthly": monthly,
            "total_yearly": monthly * 12,
            "estimate_scope": "compute, boot/database disk, and optional managed database only",
        }

    def _estimate_aws_cost(self) -> Dict:
        return self._build_estimate(
            self.AWS_COMPUTE_HOURLY,
            self.AWS_DATABASE_HOURLY,
            disk_rate=0.10,
        )

    def _estimate_gcp_cost(self) -> Dict:
        return self._build_estimate(
            self.GCP_COMPUTE_HOURLY,
            self.GCP_DATABASE_HOURLY,
            disk_rate=0.17,
        )

    def estimate(self) -> Dict:
        if self.cloud == "aws":
            return self._estimate_aws_cost()
        if self.cloud == "gcp":
            return self._estimate_gcp_cost()
        raise ValueError(f"Unsupported cloud provider: {self.cloud}")

    def print_summary(self, cost_summary: Dict):
        rows = [
            ("Compute", f"{cost_summary['compute']['instances']}x {cost_summary['compute']['type']}", cost_summary["compute"]["monthly"]),
            ("Storage", f"{cost_summary['storage']['gb']} GB", cost_summary["storage"]["monthly"]),
        ]
        if cost_summary["database"]["enabled"]:
            rows.append(("Database", cost_summary["database"]["type"], cost_summary["database"]["monthly"]))

        component_width = max(len("Component"), *(len(row[0]) for row in rows))
        details_width = max(len("Details"), *(len(row[1]) for row in rows))
        line = f"+{'-' * (component_width + 2)}+{'-' * (details_width + 2)}+-------------------+"
        print("\n" + line)
        print(f"| {'Component':<{component_width}} | {'Details':<{details_width}} | Monthly (USD)      |")
        print(line)
        for component, details, monthly in rows:
            print(f"| {component:<{component_width}} | {details:<{details_width}} | ${monthly:>16.2f} |")
        print(line)
        print(
            f"| {'Baseline monthly':<{component_width}} | {'':<{details_width}} | "
            f"${cost_summary['total_monthly']:>16.2f} |"
        )
        print(
            f"| {'Baseline yearly':<{component_width}} | {'':<{details_width}} | "
            f"${cost_summary['total_yearly']:>16.2f} |"
        )
        print(line)
        print("Estimate includes compute, disks, and optional managed database only.")
        print("It excludes NAT, load balancers, network egress, taxes, support, discounts, and usage variation.\n")
