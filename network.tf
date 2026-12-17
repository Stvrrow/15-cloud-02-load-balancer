resource "yandex_vpc_network" "main" {
  name = "${var.name_prefix}-vpc"
}
resource "yandex_vpc_subnet" "public" {
  name           = "public"
  zone           = var.zone
  network_id     = yandex_vpc_network.main.id
  v4_cidr_blocks = ["192.168.10.0/24"]
}
resource "yandex_vpc_security_group" "web" {
  name       = "${var.name_prefix}-web-sg"
  network_id = yandex_vpc_network.main.id
  ingress {
    protocol       = "TCP"
    port           = 80
    v4_cidr_blocks = ["0.0.0.0/0"]
    description    = "Public web page and HTTP health checks"
  }
  ingress {
    protocol       = "TCP"
    port           = 22
    v4_cidr_blocks = [var.ssh_ingress_cidr]
    description    = "SSH from administrative client"
  }
  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}
