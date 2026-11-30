# Immutable tags: CI pushes by commit SHA, so a tag always names one image.
resource "aws_ecr_repository" "images" {
  for_each = toset(["praxis", "praxis-victim"])

  name                 = "${var.name}/${each.value}"
  image_tag_mutability = "IMMUTABLE"
  force_delete         = true

  image_scanning_configuration {
    scan_on_push = true
  }
}
