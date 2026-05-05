# -------------------------------------------------------------
# Security: KMS and Secrets Manager
# -------------------------------------------------------------

# KMS Key for S3 and RDS Encryption
resource "aws_kms_key" "rcm_key" {
  description             = "KMS key for Healthcare RCM data encryption"
  deletion_window_in_days = 30
  enable_key_rotation     = true
}

resource "aws_kms_alias" "rcm_key_alias" {
  name          = "alias/${var.project_name}-key-${var.environment}"
  target_key_id = aws_kms_key.rcm_key.key_id
}

# Secrets Manager for Database Credentials
resource "random_password" "db_password" {
  length           = 16
  special          = true
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

resource "aws_secretsmanager_secret" "db_credentials" {
  name        = "${var.project_name}-db-creds-${var.environment}"
  description = "RDS Postgres credentials for RCM data platform"
}

resource "aws_secretsmanager_secret_version" "db_credentials_version" {
  secret_id     = aws_secretsmanager_secret.db_credentials.id
  secret_string = jsonencode({
    username = "rcm_admin"
    password = random_password.db_password.result
    host     = aws_db_instance.rcm_postgres.address
    port     = aws_db_instance.rcm_postgres.port
    dbname   = aws_db_instance.rcm_postgres.db_name
  })
}
