pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Python checks') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    python -m pip install --upgrade pip
                    python -m pip install -r requirements-dev.txt
                    python -m pytest -q
                    python scripts/provision.py --help
                    python scripts/drift_detector.py --help
                '''
            }
        }

        stage('Terraform validation') {
            parallel {
                stage('AWS') {
                    steps {
                        dir('terraform/aws') {
                            sh 'terraform init -backend=false -input=false && terraform validate'
                        }
                    }
                }
                stage('Google Cloud') {
                    steps {
                        dir('terraform/gcp') {
                            sh 'terraform init -backend=false -input=false && terraform validate'
                        }
                    }
                }
            }
        }

        stage('Ansible syntax') {
            steps {
                sh '''
                    . .venv/bin/activate
                    python -m pip install ansible-core
                    ansible-playbook ansible/playbooks/deploy.yml --syntax-check
                '''
            }
        }
    }

    post {
        always {
            cleanWs()
        }
    }
}
