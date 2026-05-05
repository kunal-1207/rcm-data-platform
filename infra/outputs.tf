output "bronze_bucket_name" {
  description = "Name of the Bronze S3 bucket"
  value       = aws_s3_bucket.bronze.id
}

output "silver_bucket_name" {
  description = "Name of the Silver S3 bucket"
  value       = aws_s3_bucket.silver.id
}

output "gold_bucket_name" {
  description = "Name of the Gold S3 bucket"
  value       = aws_s3_bucket.gold.id
}

output "lambda_execution_role_arn" {
  description = "ARN of the Lambda execution role for ingestion"
  value       = aws_iam_role.lambda_ingestion_role.arn
}
