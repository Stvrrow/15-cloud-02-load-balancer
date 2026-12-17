resource "yandex_compute_instance_group" "lamp" {
  name                = "${var.name_prefix}-lamp"
  folder_id           = var.folder_id
  service_account_id  = var.service_account_id
  deletion_protection = false
  instance_template {
    name        = "${var.name_prefix}-{instance.short_id}"
    hostname    = "${var.name_prefix}-{instance.short_id}"
    platform_id = "standard-v3"
    resources {
      cores         = 2
      memory        = 2
      core_fraction = 20
    }
    scheduling_policy {
      preemptible = true
    }
    boot_disk {
      mode = "READ_WRITE"
      initialize_params {
        image_id = var.lamp_image_id
        size     = 5
        type     = "network-hdd"
      }
    }
    network_interface {
      network_id         = yandex_vpc_network.main.id
      subnet_ids         = [yandex_vpc_subnet.public.id]
      nat                = true
      security_group_ids = [yandex_vpc_security_group.web.id]
    }
    metadata = {
      user-data = templatefile("${path.module}/cloud-init.yaml.tftpl", {
        ssh_public_key = trimspace(file(pathexpand(var.ssh_public_key_path)))
        picture_url    = local.picture_url
      })
      serial-port-enable = "0"
    }
    labels = { homework = "15-2" }
  }
  scale_policy {
    fixed_scale { size = 3 }
  }
  allocation_policy { zones = [var.zone] }
  deploy_policy {
    max_unavailable  = 1
    max_expansion    = 0
    max_creating     = 3
    max_deleting     = 1
    startup_duration = 30
  }
  health_check {
    interval            = 5
    timeout             = 2
    healthy_threshold   = 2
    unhealthy_threshold = 3
    http_options {
      port = 80
      path = "/health"
    }
  }
  max_checking_health_duration = 300
  load_balancer {
    target_group_name    = "${var.name_prefix}-targets"
    ignore_health_checks = true
  }
  timeouts {
    create = "20m"
    update = "20m"
    delete = "15m"
  }
}
