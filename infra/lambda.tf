# -------------------------------------------------------------
# Lambda Ingestion Function
# -------------------------------------------------------------

# Archive the source code for the Lambda
data "archive_file" "ingestion_lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../src/ingestion"
  output_path = "${path.module}/../src/ingestion/lambda_function.zip"
  excludes    = ["requirements.txt", "__pycache__"]
}

resource "aws_lambda_function" "ingestion_function" {
  filename         = data.archive_file.ingestion_lambda_zip.output_path
  function_name    = "${var.project_name}-ingestion-${var.environment}"
  role             = aws_iam_role.lambda_ingestion_role.arn
  handler          = "lambda_function.lambda_handler"
  source_code_hash = data.archive_file.ingestion_lambda_zip.output_base64sha256
  runtime          = "python3.10"
  timeout          = 300 # 5 minutes max
  memory_size      = 256

  environment {
    variables = {
      BRONZE_BUCKET = aws_s3_bucket.bronze.bucket
      # DB credentials should ideally come from Secrets Manager, mapped here
      # For now, using placeholders for local dev
      DB_HOST     = "postgres-service.internal" 
      DB_USER     = "rcm_user"
      DB_PASSWORD = "rcm_password"
      DB_NAME     = "rcm_db"
    }
  }

  vpc_config {
    # If the DB is in a private VPC, define subnets and security groups here
    subnet_ids         = []
    security_group_ids = []
  }
}

# CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "ingestion_lambda_log_group" {
  name              = "/aws/lambda/${aws_lambda_function.ingestion_function.function_name}"
  retention_in_days = 14
}
