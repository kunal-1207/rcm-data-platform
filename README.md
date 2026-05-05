# Healthcare Revenue Cycle Management - AWS Data Platform

This repository houses a production-grade, end-to-end AWS Data Platform for Healthcare Revenue Cycle Management (RCM), built with robust DevOps practices and a self-healing Kubernetes integration.

## Architecture

Please review the comprehensive architecture document located at [docs/architecture.md](./docs/architecture.md).
It includes:
- End-to-End Medallion Flow (Bronze → Silver → Gold)
- Service Justification
- S3 Encryption and Security layers

## Setup Guide

### Local Development Setup
1. **Clone the repository** and navigate to the root directory.
2. **Virtual Environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **Database Simulation**:
   ```bash
   docker-compose up -d
   ```
4. **Mock Data Generation**:
   Populate the local Postgres DB or local `/data/raw` fallback directory with test data.
   ```bash
   python src/generate_mock_data.py
   ```

### AWS Deployment Setup
1. **Configure AWS CLI**:
   Ensure your local AWS profile is configured with appropriate Admin permissions.
   ```bash
   aws configure --profile healthcare_rcm_profile
   export AWS_PROFILE=healthcare_rcm_profile
   ```
2. **Deploy Infrastructure**:
   Navigate to the `infra` directory and apply the Terraform configuration.
   ```bash
   cd infra
   terraform init
   terraform apply
   ```
   *(Note: This provisions S3 buckets, KMS keys, EKS clusters, RDS instances, Step Functions, and ECR. Review the plan carefully before typing `yes`).*

## Run Instructions

### 1. CI/CD Orchestration
Once the infrastructure is live, push code to the `main` branch. GitHub Actions will automatically:
- Run Terraform formatting and validation.
- Build the `pyspark` Docker image.
- Push the image to Amazon ECR.
- Deploy the updated Pods to the EKS Cluster using `kubectl`.

### 2. Manual Invocation
To trigger the entire data pipeline manually (Ingestion -> Transform -> Aggregation):
1. Navigate to the **AWS Step Functions** console.
2. Locate the `rcm-platform-pipeline-dev` state machine.
3. Click **Start Execution**.
4. The visual graph will show the parallel API/CSV/DB ingestions, followed by the EKS PySpark processing jobs.

## Production Checklist

Before releasing this platform to a live production environment, ensure the following are completed:
- [ ] **KMS Master Keys**: Ensure strict IAM boundaries on the KMS key. Remove any generic administrative access.
- [ ] **Secrets Manager**: Rotate the randomly generated RDS passwords immediately upon production deployment.
- [ ] **EKS IRSA Verification**: Confirm that the OIDC provider is properly linked so the `rcm-spark-sa` service account successfully assumes the S3 read/write role.
- [ ] **VPC / Networking**: Ensure all RDS and EKS nodes are placed in **Private Subnets**, routed through a NAT Gateway, with strict Security Groups blocking external access.
- [ ] **CloudWatch Monitoring**: Verify the email subscriptions for the SNS Alerts topic (`rcm-alerts`) have been confirmed by the operations team.
- [ ] **Data Quality**: Ensure `tests/data_quality_checks.py` runs cleanly against sample real-world payloads.
- [ ] **Remote Terraform State**: Uncomment the `backend "s3"` block in `infra/main.tf` to store state files centrally rather than locally.

## Testing
Run local unit tests to verify transformation logic:
```bash
pytest tests/test_silver_transform.py
```
*(Requires Java/PySpark environment variables to be configured).*
