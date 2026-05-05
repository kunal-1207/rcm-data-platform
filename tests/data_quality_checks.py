import argparse
import logging
from pyspark.sql import SparkSession
from pyspark.sql.functions import col

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_spark_session():
    return SparkSession.builder.appName("DataQualityChecks").getOrCreate()

def validate_silver_layer(spark, silver_bucket):
    """
    Validates data quality constraints on the Silver Layer.
    Acts as an alternative to Great Expectations for environments where heavy dependencies are an issue.
    """
    logger.info("Starting Data Quality checks on Silver Layer...")
    
    # 1. Check Patients Data Quality
    patients_df = spark.read.parquet(f"{silver_bucket}/patients/")
    patient_nulls = patients_df.filter(col("patient_id").isNull() | col("insurance_provider").isNull()).count()
    if patient_nulls > 0:
        raise ValueError(f"Data Quality Validation Failed: Found {patient_nulls} nulls in critical Patient columns.")
        
    patient_duplicates = patients_df.groupBy("patient_id").count().filter(col("count") > 1).count()
    if patient_duplicates > 0:
        raise ValueError(f"Data Quality Validation Failed: Found {patient_duplicates} duplicate patient records.")

    # 2. Check Claims Data Quality
    claims_df = spark.read.parquet(f"{silver_bucket}/claims/")
    claim_amount_invalid = claims_df.filter(col("claim_amount") < 0).count()
    if claim_amount_invalid > 0:
        raise ValueError(f"Data Quality Validation Failed: Found {claim_amount_invalid} claims with negative amounts.")
        
    logger.info("All Data Quality Checks Passed Successfully.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Data Quality Validation")
    parser.add_argument("--silver_bucket", required=True, help="S3 URI of the Silver bucket")
    args = parser.parse_args()
    
    spark = create_spark_session()
    validate_silver_layer(spark, args.silver_bucket)
    spark.stop()
