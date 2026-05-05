# -------------------------------------------------------------
# Amazon ECR Repository for Spark Jobs
# -------------------------------------------------------------

resource "aws_ecr_repository" "spark_jobs" {
  name                 = "${var.project_name}-spark-jobs-${var.environment}"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "spark_jobs_lifecycle" {
  repository = aws_ecr_repository.spark_jobs.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep last 30 images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 30
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}

output "ecr_repository_url" {
  description = "The URL of the ECR repository"
  value       = aws_ecr_repository.spark_jobs.repository_url
}
