# -------------------------------------------------------------
# Step Functions Orchestration
# -------------------------------------------------------------

resource "aws_iam_role" "step_functions_role" {
  name = "${var.project_name}-sfn-role-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "states.amazonaws.com"
        }
      }
    ]
  })
}

# Attach policies to allow SFN to invoke Lambda and EKS Jobs
resource "aws_iam_role_policy" "step_functions_execution_policy" {
  name = "sfn-execution-policy"
  role = aws_iam_role.step_functions_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = [
          aws_lambda_function.ingestion_function.arn
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "eks:DescribeCluster",
          "eks:RunJob",
          "eks:ListClusters"
        ]
        Resource = "*"
      }
    ]
  })
}

# The State Machine
resource "aws_sfn_state_machine" "rcm_pipeline" {
  name     = "${var.project_name}-pipeline-${var.environment}"
  role_arn = aws_iam_role.step_functions_role.arn

  definition = templatefile("${path.module}/../pipelines/rcm_pipeline.asl.json", {
    IngestionLambdaArn      = aws_lambda_function.ingestion_function.arn
    EksClusterName          = "placeholder_eks_cluster_name"      # Will be updated in Step 12
    EksCertificateAuthority = "placeholder_eks_cert_auth"         # Will be updated in Step 12
    EksEndpoint             = "https://placeholder_eks_endpoint"  # Will be updated in Step 12
    SparkImageUrl           = "placeholder_spark_image_url"       # Will be updated in CI/CD
    BronzeBucketUri         = "s3://${aws_s3_bucket.bronze.bucket}"
    SilverBucketUri         = "s3://${aws_s3_bucket.silver.bucket}"
    GoldBucketUri           = "s3://${aws_s3_bucket.gold.bucket}"
  })
}
