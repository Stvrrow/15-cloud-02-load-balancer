variable "cloud_id" { type = string }
variable "folder_id" { type = string }
variable "zone" {
  type    = string
  default = "ru-central1-a"
}
variable "service_account_key_file" {
  type      = string
  sensitive = true
}
variable "service_account_id" { type = string }
variable "ssh_public_key_path" { type = string }
variable "ssh_ingress_cidr" {
  type = string
  validation {
    condition     = can(cidrhost(var.ssh_ingress_cidr, 0)) && endswith(var.ssh_ingress_cidr, "/32")
    error_message = "Требуется IPv4-адрес административного клиента с маской /32."
  }
}
variable "bucket_name" { type = string }
variable "name_prefix" {
  type    = string
  default = "clopro-15-2"
}
variable "lamp_image_id" {
  type    = string
  default = "fd827b91d99psvq5fjit"
}
