resource "yandex_storage_bucket" "picture" {
  bucket        = var.bucket_name
  folder_id     = var.folder_id
  max_size      = 10485760
  force_destroy = true
  anonymous_access_flags {
    read        = true
    list        = false
    config_read = false
  }
}
resource "yandex_storage_object" "picture" {
  bucket       = yandex_storage_bucket.picture.bucket
  key          = "koala.png"
  source       = "${path.module}/assets/koala.png"
  source_hash  = filemd5("${path.module}/assets/koala.png")
  content_type = "image/png"
}
locals {
  picture_url = "https://storage.yandexcloud.net/${yandex_storage_bucket.picture.bucket}/${yandex_storage_object.picture.key}"
}
