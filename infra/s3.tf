# -------------------------------------------------------------
# S3 Buckets for Medallion Architecture
# -------------------------------------------------------------

# Random string to avoid bucket naming conflicts globally
resource "random_string" "suffix" {
  length  = 8
  special = false
  upper   = false
}

# 1. Bronze Bucket (Raw Data)
resource "aws_s3_bucket" "bronze" {
  bucket        = "${var.project_name}-bronze-${var.environment}-${random_string.suffix.result}"
  force_destroy = true # For easier cleanup in dev
}

resource "aws_s3_bucket_versioning" "bronze_versioning" {
  bucket = aws_s3_bucket.bronze.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "bronze_encryption" {
  bucket = aws_s3_bucket.bronze.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.rcm_key.arn
    }
  }
}

# 2. Silver Bucket (Cleansed Data)
resource "aws_s3_bucket" "silver" {
  bucket        = "${var.project_name}-silver-${var.environment}-${random_string.suffix.result}"
  force_destroy = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "silver_encryption" {
  bucket = aws_s3_bucket.silver.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.rcm_key.arn
    }
  }
}

# 3. Gold Bucket (Aggregated Data)
resource "aws_s3_bucket" "gold" {
  bucket        = "${var.project_name}-gold-${var.environment}-${random_string.suffix.result}"
  force_destroy = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "gold_encryption" {
  bucket = aws_s3_bucket.gold.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.rcm_key.arn
    }
  }
}
