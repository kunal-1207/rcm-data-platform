# -------------------------------------------------------------
# CloudWatch Monitoring & SNS Alerting
# -------------------------------------------------------------

# SNS Topic for Alerts
resource "aws_sns_topic" "rcm_alerts" {
  name = "${var.project_name}-alerts-${var.environment}"
}

# (Optional) Email Subscription - The email address must confirm the subscription manually
resource "aws_sns_topic_subscription" "email_alert" {
  topic_arn = aws_sns_topic.rcm_alerts.arn
  protocol  = "email"
  endpoint  = "admin@example.com" # Placeholder, update for actual deployment
}

# Lambda Error Alarm
resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  alarm_name          = "${var.project_name}-ingestion-errors-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = "60"
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "Alarm when Lambda ingestion has errors"
  alarm_actions       = [aws_sns_topic.rcm_alerts.arn]

  dimensions = {
    FunctionName = aws_lambda_function.ingestion_function.function_name
  }
}

# Step Functions Failure Alarm
resource "aws_cloudwatch_metric_alarm" "sfn_failures" {
  alarm_name          = "${var.project_name}-pipeline-failures-${var.environment}"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "ExecutionsFailed"
  namespace           = "AWS/States"
  period              = "60" # Check every minute
  statistic           = "Sum"
  threshold           = "0"
  alarm_description   = "Alarm when Step Functions Medallion pipeline fails"
  alarm_actions       = [aws_sns_topic.rcm_alerts.arn]

  dimensions = {
    StateMachineArn = aws_sfn_state_machine.rcm_pipeline.arn
  }
}

# Simple CloudWatch Dashboard
resource "aws_cloudwatch_dashboard" "rcm_dashboard" {
  dashboard_name = "${var.project_name}-dashboard-${var.environment}"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        properties = {
          metrics = [
            ["AWS/Lambda", "Invocations", "FunctionName", aws_lambda_function.ingestion_function.function_name],
            [".", "Errors", ".", "."]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "Ingestion Lambda Traffic & Errors"
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 0
        width  = 12
        height = 6
        properties = {
          metrics = [
            ["AWS/States", "ExecutionsSucceeded", "StateMachineArn", aws_sfn_state_machine.rcm_pipeline.arn],
            [".", "ExecutionsFailed", ".", "."]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "Step Functions Executions"
        }
      }
    ]
  })
}
