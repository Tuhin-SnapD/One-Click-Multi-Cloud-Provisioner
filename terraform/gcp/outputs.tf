# Output definitions for GCP infrastructure

output "vpc_id" {
  description = "ID of the VPC network"
  value       = google_compute_network.main.id
}

output "vpc_name" {
  description = "Name of the VPC network"
  value       = google_compute_network.main.name
}

output "public_subnet_ids" {
  description = "IDs of the public subnets"
  value       = google_compute_subnetwork.public[*].id
}

output "private_subnet_ids" {
  description = "IDs of the private subnets"
  value       = google_compute_subnetwork.private[*].id
}

output "instance_ips" {
  description = "External IP addresses of VM instances"
  value       = google_compute_instance.app[*].network_interface[0].access_config[0].nat_ip
}

output "instance_internal_ips" {
  description = "Internal IP addresses of VM instances"
  value       = google_compute_instance.app[*].network_interface[0].network_ip
}

output "instance_ids" {
  description = "IDs of VM instances"
  value       = google_compute_instance.app[*].id
}

output "application_urls" {
  description = "HTTP application URLs"
  value       = [for instance in google_compute_instance.app : "http://${instance.network_interface[0].access_config[0].nat_ip}"]
}

output "monitoring_url" {
  description = "Prometheus UI on the first instance; access is limited by monitoring_allowed_cidrs"
  value       = length(var.monitoring_allowed_cidrs) > 0 && length(google_compute_instance.app) > 0 ? "http://${google_compute_instance.app[0].network_interface[0].access_config[0].nat_ip}:9090" : null
}

output "cloudsql_connection_name" {
  description = "Cloud SQL instance connection name"
  value       = var.enable_db ? google_sql_database_instance.main[0].connection_name : null
}

output "cloudsql_private_ip" {
  description = "Cloud SQL instance private IP"
  value       = var.enable_db ? google_sql_database_instance.main[0].private_ip_address : null
}

