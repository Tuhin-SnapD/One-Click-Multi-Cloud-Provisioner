#!/usr/bin/env python3
"""Install Python development dependencies and check local prerequisites."""

import argparse
import platform
import shutil
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


def install_dependencies(development: bool = False) -> int:
    requirements = PROJECT_ROOT / ("requirements-dev.txt" if development else "requirements.txt")
    command = [sys.executable, "-m", "pip", "install", "-r", str(requirements)]
    return subprocess.run(command, check=False).returncode


def check_prerequisites() -> int:
    missing = []
    for tool in ("terraform", "ansible-playbook"):
        if shutil.which(tool) is None:
            missing.append(tool)

    if not missing:
        print("Terraform and Ansible are available.")
        return 0

    print("Missing tools: " + ", ".join(missing))
    if platform.system() == "Windows" and "ansible-playbook" in missing:
        print("Ansible control nodes are not supported natively on Windows. Use WSL 2.")
    print("Install Terraform and Ansible for your operating system, then run this check again.")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="One Click Multi-Cloud Provisioner setup")
    parser.add_argument(
        "command",
        choices=("install-deps", "install-dev-deps", "check"),
        help="install runtime dependencies, development dependencies, or check tools",
    )
    args = parser.parse_args()

    if args.command == "install-deps":
        return install_dependencies()
    if args.command == "install-dev-deps":
        return install_dependencies(development=True)
    return check_prerequisites()


if __name__ == "__main__":
    raise SystemExit(main())
