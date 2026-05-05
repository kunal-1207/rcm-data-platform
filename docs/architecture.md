# Healthcare Revenue Cycle Management (RCM) - Architecture Design

## 1. End-to-End Architecture

The system is designed as a modern, production-grade AWS Data Platform. It leverages serverless and managed components for data ingestion and storage, and a Kubernetes-based containerized environment for resilient compute processing.

```mermaid
graph TD
    subgraph Data Sources
        API[External APIs]
        DB[(PostgreSQL)]
        CSV[Flat Files]
    end

    subgraph Ingestion Layer
        LAMBDA[AWS Lambda / Glue]
        DB --> LAMBDA
        API --> LAMBDA
        CSV --> LAMBDA
    end

    subgraph Storage & Medallion Data Lake S3
        BRONZE[(Bronze / Raw)]
        SILVER[(Silver / Cleansed)]
        GOLD[(Gold / Aggregated)]
        LAMBDA --> BRONZE
    end

    subgraph Processing Layer EKS
        EKS_TRANSFORM[EKS PySpark Jobs]
        BRONZE --> EKS_TRANSFORM
        EKS_TRANSFORM --> SILVER
        EKS_TRANSFORM --> GOLD
    end

    subgraph Serving Layer
        ATHENA[AWS Athena]
        GOLD --> ATHENA
    end

    subgraph Orchestration & CI/CD
        STEP[AWS Step Functions]
        GHA[GitHub Actions]
    end

    subgraph Security & Monitoring
        IAM[AWS IAM / IRSA]
        KMS[AWS KMS]
        CW[CloudWatch]
        SNS[AWS SNS]
    end
```

## 2. Data Flow

1. **Ingestion**: Raw healthcare data (Patients, Claims, Payments) from PostgreSQL, APIs, and CSV files is ingested periodically using AWS Lambda (or Glue).
2. **Raw Storage (Bronze)**: Ingested data is dumped as-is (e.g., in JSON/CSV format) into the `Bronze S3 bucket` maintaining a historical raw record.
3. **Transformation (Silver)**: PySpark jobs running on an EKS Cluster read from Bronze, deduplicate, standardize dates/currencies, enforce schema validations, and handle NULL values. This cleansed data is stored in the `Silver S3 bucket` (Parquet format).
4. **Aggregation (Gold)**: Further EKS jobs aggregate the data (e.g., "Total Denied Claims by Provider", "Average Payment Delay"). This business-level data is saved to the `Gold S3 bucket`.
5. **Serving**: AWS Athena is mapped over the Gold (and optionally Silver) bucket to allow analytics, BI tool connections, and ad-hoc SQL querying.

## 3. Service Justification

| Component | AWS Service | Justification |
| :--- | :--- | :--- |
| **Data Lake Storage** | Amazon S3 | Highly durable, scalable, and cost-effective for large healthcare datasets. Integrates natively with all AWS analytics tools. |
| **Ingestion** | AWS Lambda | Serverless, event-driven, cost-effective for pulling APIs, transferring CSVs, or lightweight DB queries. |
| **Data Processing** | Amazon EKS (Kubernetes) | Required by project constraints. Provides a robust, self-healing environment for running compute-heavy PySpark jobs in Docker containers. Allows horizontal scaling (HPA) and granular resource control. |
| **Analytics/Serving** | Amazon Athena | Serverless interactive query service. No need to provision a Redshift cluster just for querying Gold-layer Parquet files, reducing overhead. |
| **Orchestration** | AWS Step Functions | Native integration with Lambda and EKS. Provides visual state machine tracking, built-in retry mechanisms, and error handling. |
| **Infrastructure as Code** | Terraform | Cloud-agnostic syntax, declarative state management. Standard in DevOps workflows. |

## 4. Medallion Mapping

- **Bronze Layer (Raw Data)**
  - Path structure: `s3://<prefix>-bronze/source_system/entity/YYYY/MM/DD/`
  - Purpose: Immutable raw history. Data is appended only.
- **Silver Layer (Cleansed Data)**
  - Path structure: `s3://<prefix>-silver/entity/`
  - Format: Parquet (snappy compressed)
  - Purpose: Single source of truth. Deduplicated, typed, and clean schemas.
- **Gold Layer (Aggregated Analytics)**
  - Path structure: `s3://<prefix>-gold/aggregations/`
  - Format: Parquet
  - Purpose: Business-level reporting (e.g., Monthly Revenue, Claim Denial Rates).

## 5. Security Layer

- **Encryption at Rest**: All S3 buckets are encrypted using AWS KMS.
- **Encryption in Transit**: TLS 1.2+ enforced via bucket policies.
- **IAM / Least Privilege**: 
  - AWS Lambda uses execution roles with only `s3:PutObject` for Bronze.
  - EKS uses **IRSA** (IAM Roles for Service Accounts) so pods only have access to specific S3 paths, avoiding node-level overly permissive roles.
- **Secrets Management**: AWS Secrets Manager stores DB credentials, injected into EKS pods and Lambdas at runtime.

## 6. Monitoring Layer

- **CloudWatch Metrics & Logs**: Container stdout/stderr (via Fluent Bit/CloudWatch agent) and Lambda logs flow to CloudWatch.
- **Alarms & SNS**: CloudWatch Alarms are configured for job failures, high container CPU, and Lambda execution errors, which trigger an SNS topic for email/Slack notifications.

## 7. Kubernetes Integration Layer (Self-Healing)

- **Cluster Setup**: Managed EKS control plane with managed node groups.
- **Resilience**: Deployments for ingestion and processing use `replicas` and `Always` restart policies. If a pod crashes due to an OOM error or app panic, the `ReplicaSet` recreates it instantly.
- **Health Checks**: `livenessProbes` and `readinessProbes` ensure traffic is not routed to unhealthy containers.
- **Auto-scaling**: `HorizontalPodAutoscaler (HPA)` monitors CPU/Memory and scales up PySpark worker pods during heavy transformation loads.
