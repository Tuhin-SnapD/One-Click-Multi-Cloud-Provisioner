# Contributing to One-Click Multi-Cloud Provisioner

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to this project.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/Tuhin-SnapD/One-Click-Multi-Cloud-Provisioner.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Test your changes
6. Commit: `git commit -m "Add your feature"`
7. Push: `git push origin feature/your-feature-name`
8. Open a Pull Request

## Development Setup

1. Install development dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   python setup.py install-dev-deps
   ```

   Use WSL 2 for local Ansible control on Windows.

2. Set up pre-commit hooks (optional):
   ```bash
   pip install pre-commit
   pre-commit install
   ```

## Code Style

### Python
- Follow PEP 8
- Use type hints where appropriate
- Maximum line length: 120 characters
- Use `black` for formatting: `black scripts/ modules/`

### Terraform
- Use `terraform fmt` to format files
- Follow HashiCorp's Terraform style guide
- Use meaningful variable and resource names

### Ansible
- Follow Ansible best practices
- Use roles for reusable components
- Keep playbooks idempotent

## Testing

Before submitting a PR, ensure:

1. Python tests pass: `python -m pytest -q`
2. Terraform validates in both provider folders: `terraform init -backend=false` followed by `terraform validate`
3. Ansible syntax is correct: `ansible-playbook ansible/playbooks/deploy.yml --syntax-check`

## Pull Request Process

1. Update README.md if needed
2. Add tests for new features
3. Ensure all CI checks pass
4. Request review from maintainers
5. Address review comments

## Reporting Issues

When reporting issues, please include:

- Description of the issue
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Relevant logs or error messages

## Feature Requests

For feature requests, please:

- Describe the feature clearly
- Explain the use case
- Discuss potential implementation approaches
- Consider backward compatibility

Thank you for contributing! 🎉

