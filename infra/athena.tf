# -------------------------------------------------------------
# Athena Configuration for Analytics
# -------------------------------------------------------------

# Athena Query Results Bucket
resource "aws_s3_bucket" "athena_results" {
  bucket        = "${var.project_name}-athena-results-${var.environment}-${random_string.suffix.result}"
  force_destroy = true
}

resource "aws_s3_bucket_lifecycle_configuration" "athena_results_lifecycle" {
  bucket = aws_s3_bucket.athena_results.id

  rule {
    id     = "expire_old_results"
    status = "Enabled"

    filter {}

    expiration {
      days = 30
    }
  }
}

# Athena Workgroup
resource "aws_athena_workgroup" "rcm_workgroup" {
  name = "rcm_analytics_${var.environment}"

  configuration {
    enforce_workgroup_configuration    = true
    publish_cloudwatch_metrics_enabled = true

    result_configuration {
      output_location = "s3://${aws_s3_bucket.athena_results.bucket}/output/"
      
      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
  }
  
  # Ensure the bucket exists before creating the workgroup
  depends_on = [aws_s3_bucket.athena_results]
}

# Athena Database
resource "aws_athena_database" "rcm_database" {
  name   = "rcm_db_${var.environment}"
  bucket = aws_s3_bucket.athena_results.bucket
}

# Example Output for Athena Database Name
output "athena_database_name" {
  description = "The name of the Athena database for RCM analytics"
  value       = aws_athena_database.rcm_database.name
}

output "athena_workgroup_name" {
  description = "The Athena workgroup name"
  value       = aws_athena_workgroup.rcm_workgroup.name
}
