import argparse
import logging
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, sum, count, avg, round, month, year, when

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_spark_session(app_name="SilverToGold"):
    return SparkSession.builder.appName(app_name).getOrCreate()

def generate_provider_revenue(spark, claims_df, payments_df, gold_path):
    """
    Aggregates Monthly Revenue and Denial Rates by Provider.
    """
    logger.info("Generating Provider Revenue Aggregations...")
    
    # Join Claims and Payments
    joined_df = claims_df.join(payments_df, "claim_id", "left")
    
    # Extract Year/Month from service date
    joined_df = joined_df.withColumn("service_year", year(col("service_date"))) \
                         .withColumn("service_month", month(col("service_date")))
                         
    # Calculate Metrics
    agg_df = joined_df.groupBy("provider_id", "service_year", "service_month") \
        .agg(
            sum("claim_amount").alias("total_billed"),
            sum("amount_paid").alias("total_paid"),
            count("claim_id").alias("total_claims"),
            sum(when(col("status") == "DENIED", 1).otherwise(0)).alias("denied_claims")
        ) \
        .withColumn("denial_rate", round(col("denied_claims") / col("total_claims") * 100, 2)) \
        .withColumn("collection_rate", round(col("total_paid") / col("total_billed") * 100, 2))
        
    agg_path = f"{gold_path}/provider_monthly_revenue/"
    logger.info(f"Writing Provider Revenue to {agg_path}")
    
    agg_df.write \
        .mode("overwrite") \
        .partitionBy("service_year", "service_month") \
        .parquet(agg_path)

def generate_patient_demographics(spark, patients_df, claims_df, gold_path):
    """
    Aggregates Claim statistics by Patient Demographics.
    """
    logger.info("Generating Patient Demographic Aggregations...")
    
    # Join Patients and Claims
    joined_df = patients_df.join(claims_df, "patient_id", "inner")
    
    # Calculate Metrics by Insurance and State
    agg_df = joined_df.groupBy("state", "insurance_provider") \
        .agg(
            count("claim_id").alias("total_claims"),
            avg("claim_amount").alias("avg_claim_amount"),
            sum("claim_amount").alias("total_billed")
        ) \
        .withColumn("avg_claim_amount", round(col("avg_claim_amount"), 2))
        
    agg_path = f"{gold_path}/patient_demographics/"
    logger.info(f"Writing Patient Demographics to {agg_path}")
    
    agg_df.write.mode("overwrite").parquet(agg_path)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Silver to Gold Transformation")
    parser.add_argument("--silver_bucket", required=True, help="S3 URI of the Silver bucket")
    parser.add_argument("--gold_bucket", required=True, help="S3 URI of the Gold bucket")
    args = parser.parse_args()
    
    spark = create_spark_session()
    
    silver_base = args.silver_bucket
    gold_base = args.gold_bucket
    
    logger.info("Reading Silver Datasets...")
    patients_df = spark.read.parquet(f"{silver_base}/patients/")
    claims_df = spark.read.parquet(f"{silver_base}/claims/")
    payments_df = spark.read.parquet(f"{silver_base}/payments/")
    
    generate_provider_revenue(spark, claims_df, payments_df, gold_base)
    generate_patient_demographics(spark, patients_df, claims_df, gold_base)
    
    logger.info("Gold transformations completed successfully.")
    spark.stop()
