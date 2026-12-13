# GCP Infrastructure Configuration
# This file defines the main infrastructure components for GCP

terraform {
  required_version = ">= 1.5"
  
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
  
  # Configure a secured GCS backend before using shared or production state.
}

provider "google" {
  project = var.gcp_project_id
  region  = local.gcp_region
  zone    = local.gcp_zone
}

locals {
  gcp_region     = coalesce(var.gcp_region, var.environment == "dev" ? "us-east1" : "us-west1")
  gcp_zone       = coalesce(var.gcp_zone, var.environment == "dev" ? "us-east1-b" : "us-west1-b")
  instance_count = coalesce(var.instance_count, var.environment == "prod" ? 2 : 1)
  machine_type   = coalesce(var.instance_type, var.environment == "dev" ? "n1-standard-1" : "n1-standard-2")
  db_tier        = coalesce(var.db_instance_tier, var.environment == "dev" ? "db-f1-micro" : "db-g1-small")
}

# VPC Network
resource "google_compute_network" "main" {
  name                    = "${var.environment}-vpc"
  auto_create_subnetworks = false
  routing_mode            = "REGIONAL"

  depends_on = [google_project_service.compute]
}

# Public Subnet
resource "google_compute_subnetwork" "public" {
  count         = length(var.public_subnet_cidrs)
  name          = "${var.environment}-public-subnet-${count.index + 1}"
  ip_cidr_range = var.public_subnet_cidrs[count.index]
  region        = local.gcp_region
  network       = google_compute_network.main.id

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5
  }
}

# Private Subnet
resource "google_compute_subnetwork" "private" {
  count         = length(var.private_subnet_cidrs)
  name          = "${var.environment}-private-subnet-${count.index + 1}"
  ip_cidr_range = var.private_subnet_cidrs[count.index]
  region        = local.gcp_region
  network       = google_compute_network.main.id

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5
  }
}

# Cloud Router for NAT
resource "google_compute_router" "main" {
  count   = var.enable_nat ? 1 : 0
  name    = "${var.environment}-router"
  region  = local.gcp_region
  network = google_compute_network.main.id
}

# Cloud NAT
resource "google_compute_router_nat" "main" {
  count                              = var.enable_nat ? 1 : 0
  name                               = "${var.environment}-nat"
  router                             = google_compute_router.main[0].name
  region                             = local.gcp_region
  nat_ip_allocate_option             = "AUTO_ONLY"
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"

  log_config {
    enable = true
    filter = "ERRORS_ONLY"
  }
}

# Firewall Rule - Allow SSH
resource "google_compute_firewall" "allow_ssh" {
  count   = length(var.ssh_allowed_cidrs) > 0 ? 1 : 0
  name    = "${var.environment}-allow-ssh"
  network = google_compute_network.main.name

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }

  source_ranges = var.ssh_allowed_cidrs
  target_tags   = ["ssh"]
}

# Firewall Rule - Allow HTTP
resource "google_compute_firewall" "allow_http" {
  name    = "${var.environment}-allow-http"
  network = google_compute_network.main.name

  allow {
    protocol = "tcp"
    ports    = ["80"]
  }

  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["http"]
}

# Firewall Rule - Allow the Prometheus UI only from configured administrator CIDRs
resource "google_compute_firewall" "allow_prometheus_ui" {
  count   = length(var.monitoring_allowed_cidrs) > 0 ? 1 : 0
  name    = "${var.environment}-allow-prometheus-ui"
  network = google_compute_network.main.name

  allow {
    protocol = "tcp"
    ports    = ["9090"]
  }

  source_ranges = var.monitoring_allowed_cidrs
  target_tags   = ["prometheus"]
}

resource "google_compute_firewall" "allow_node_exporter" {
  name    = "${var.environment}-allow-node-exporter"
  network = google_compute_network.main.name

  allow {
    protocol = "tcp"
    ports    = ["9100"]
  }

  source_ranges = [var.vpc_cidr]
  target_tags   = ["node-exporter"]
}

# Firewall Rule - Allow Internal
resource "google_compute_firewall" "allow_internal" {
  name    = "${var.environment}-allow-internal"
  network = google_compute_network.main.name

  allow {
    protocol = "icmp"
  }

  allow {
    protocol = "tcp"
    ports    = ["0-65535"]
  }

  allow {
    protocol = "udp"
    ports    = ["0-65535"]
  }

  source_ranges = [var.vpc_cidr]
}

# Compute Instances
resource "google_compute_instance" "app" {
  count        = local.instance_count
  name         = "${var.environment}-app-instance-${count.index + 1}"
  machine_type = local.machine_type
  zone         = local.gcp_zone

  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2204-lts"
      size  = 30
      type  = "pd-ssd"
    }
  }

  network_interface {
    network    = google_compute_network.main.name
    subnetwork = google_compute_subnetwork.public[count.index % length(google_compute_subnetwork.public)].name

    access_config {
      # Ephemeral public IP
    }
  }

  metadata = {
    ssh-keys = "${var.ssh_user}:${trimspace(var.ssh_public_key)}"
  }

  metadata_startup_script = <<-EOF
    #!/bin/bash
    apt-get update
    apt-get install -y python3 python3-pip
  EOF

  tags = concat(["ssh", "http", "node-exporter"], count.index == 0 ? ["prometheus"] : [])

  service_account {
    email  = google_service_account.instance.email
    scopes = [
      "https://www.googleapis.com/auth/logging.write",
      "https://www.googleapis.com/auth/monitoring.write",
    ]
  }
}

# Service Account for Instances
resource "google_service_account" "instance" {
  account_id   = "${var.environment}-instance-sa"
  display_name = "Service Account for Compute Instances"
}

# Cloud SQL Instance (MySQL)
resource "google_sql_database_instance" "main" {
  count            = var.enable_db ? 1 : 0
  name             = "${var.environment}-db-instance"
  database_version = "MYSQL_8_0"
  region           = local.gcp_region

  settings {
    tier              = local.db_tier
    availability_type = var.environment == "prod" ? "REGIONAL" : "ZONAL"
    disk_type         = "PD_SSD"
    disk_size         = 20
    disk_autoresize   = true

    backup_configuration {
      enabled                        = true
      start_time                     = "03:00"
      point_in_time_recovery_enabled = var.environment == "prod"
    }

    ip_configuration {
      ipv4_enabled                                  = false
      private_network                               = google_compute_network.main.id
      enable_private_path_for_google_cloud_services = true
    }

    database_flags {
      name  = "max_connections"
      value = "100"
    }
  }

  deletion_protection = var.environment == "prod"

  lifecycle {
    precondition {
      condition     = nonsensitive(length(var.db_password)) >= 16
      error_message = "Set TF_VAR_db_password to a unique password of at least 16 characters before enabling the database."
    }
  }

  depends_on = [
    google_service_networking_connection.private_vpc_connection,
    google_project_service.sqladmin
  ]
}

# Cloud SQL Database
resource "google_sql_database" "main" {
  count    = var.enable_db ? 1 : 0
  name     = var.db_name
  instance = google_sql_database_instance.main[0].name
}

# Cloud SQL User
resource "google_sql_user" "main" {
  count    = var.enable_db ? 1 : 0
  name     = var.db_username
  instance = google_sql_database_instance.main[0].name
  password = var.db_password
}

# Private Service Connection for Cloud SQL
resource "google_compute_global_address" "private_ip_address" {
  count         = var.enable_db ? 1 : 0
  name          = "${var.environment}-private-ip"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 16
  network       = google_compute_network.main.id
}

resource "google_service_networking_connection" "private_vpc_connection" {
  count                   = var.enable_db ? 1 : 0
  network                 = google_compute_network.main.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.private_ip_address[0].name]

  depends_on = [google_project_service.servicenetworking]
}

# Enable required APIs
resource "google_project_service" "compute" {
  project = var.gcp_project_id
  service = "compute.googleapis.com"

  disable_dependent_services = false
}

resource "google_project_service" "sqladmin" {
  count   = var.enable_db ? 1 : 0
  project = var.gcp_project_id
  service = "sqladmin.googleapis.com"

  disable_dependent_services = false
}

resource "google_project_service" "servicenetworking" {
  count   = var.enable_db ? 1 : 0
  project = var.gcp_project_id
  service = "servicenetworking.googleapis.com"

  disable_dependent_services = false
}

