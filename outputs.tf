output "bucket_name" { value = yandex_storage_bucket.picture.bucket }
output "picture_url" { value = local.picture_url }
output "instance_group_id" { value = yandex_compute_instance_group.lamp.id }
output "target_group_id" { value = yandex_compute_instance_group.lamp.load_balancer[0].target_group_id }
output "load_balancer_id" { value = yandex_lb_network_load_balancer.web.id }
output "load_balancer_ip" {
  value = one(one(yandex_lb_network_load_balancer.web.listener).external_address_spec).address
}
output "instances" { value = yandex_compute_instance_group.lamp.instances }
