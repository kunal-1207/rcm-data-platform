import argparse
import logging
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_timestamp, current_timestamp, lit
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, DateType, TimestampType

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Predefined Schemas for Validation
SCHEMAS = {
    "patients": StructType([
        StructField("patient_id", StringType(), False),
        StructField("first_name", StringType(), True),
        StructField("last_name", StringType(), True),
        StructField("dob", StringType(), True), # Handled as string initially
        StructField("gender", StringType(), True),
        StructField("address", StringType(), True),
        StructField("city", StringType(), True),
        StructField("state", StringType(), True),
        StructField("zip_code", StringType(), True),
        StructField("insurance_provider", StringType(), True)
    ]),
    "claims": StructType([
        StructField("claim_id", StringType(), False),
        StructField("patient_id", StringType(), False),
        StructField("provider_id", StringType(), True),
        StructField("diagnosis_code", StringType(), True),
        StructField("procedure_code", StringType(), True),
        StructField("service_date", StringType(), True),
        StructField("claim_amount", DoubleType(), True),
        StructField("status", StringType(), True),
        StructField("submitted_date", StringType(), True)
    ]),
    "payments": StructType([
        StructField("payment_id", StringType(), False),
        StructField("claim_id", StringType(), False),
        StructField("amount_paid", DoubleType(), True),
        StructField("payment_date", StringType(), True),
        StructField("payment_method", StringType(), True)
    ])
}

def create_spark_session(app_name="BronzeToSilver"):
    """Creates and returns a Spark session."""
    return SparkSession.builder \
        .appName(app_name) \
        .getOrCreate()

def clean_and_validate(spark, df, entity_name):
    """
    Cleans data, deduplicates, handles nulls, and validates schema.
    """
    logger.info(f"Processing data for entity: {entity_name}")
    
    # 1. Deduplicate based on primary key
    if entity_name == "patients":
        df = df.dropDuplicates(["patient_id"])
    elif entity_name == "claims":
        df = df.dropDuplicates(["claim_id"])
    elif entity_name == "payments":
        df = df.dropDuplicates(["payment_id"])

    # 2. Handle Nulls (Imputation)
    if entity_name == "patients":
        df = df.fillna({"insurance_provider": "UNKNOWN", "gender": "U"})
    elif entity_name == "claims":
        df = df.fillna({"status": "UNKNOWN", "claim_amount": 0.0})
    
    # 3. Add audit columns
    df = df.withColumn("processed_timestamp", current_timestamp())

    return df

def process_entity(spark, bronze_path, silver_path, entity_name):
    """Reads from Bronze, transforms, and writes to Silver."""
    try:
        # Assuming JSON for DB/API ingestion. Adjust format based on data.
        logger.info(f"Reading from {bronze_path}")
        # We enforce the schema during read
        df = spark.read.schema(SCHEMAS[entity_name]).json(bronze_path)
        
        # Clean data
        cleaned_df = clean_and_validate(spark, df, entity_name)
        
        # Write to Silver as Parquet
        logger.info(f"Writing to {silver_path}")
        cleaned_df.write \
            .mode("overwrite") \
            .partitionBy("processed_timestamp") \
            .parquet(silver_path)
            
        logger.info(f"Successfully processed {entity_name}")
    except Exception as e:
        logger.error(f"Failed to process {entity_name}: {e}")
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bronze to Silver Transformation")
    parser.add_argument("--bronze_bucket", required=True, help="S3 URI of the Bronze bucket")
    parser.add_argument("--silver_bucket", required=True, help="S3 URI of the Silver bucket")
    parser.add_argument("--entity", required=True, choices=["patients", "claims", "payments"], help="Entity to process")
    
    args = parser.parse_args()
    
    spark = create_spark_session(f"Transform_{args.entity.capitalize()}")
    
    # E.g., s3://rcm-bronze-dev-xyz/postgresql/patients/*/*/*/*.json
    bronze_path = f"{args.bronze_bucket}/*/{args.entity}/*/*/*/*.json"
    silver_path = f"{args.silver_bucket}/{args.entity}/"
    
    process_entity(spark, bronze_path, silver_path, args.entity)
    spark.stop()
