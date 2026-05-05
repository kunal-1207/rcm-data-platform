import pytest
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType
import sys
import os

# Add src to path to import transform logic
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src/processing')))
from silver_transform import clean_and_validate

@pytest.fixture(scope="session")
def spark():
    """Fixture for creating a Spark session for testing."""
    spark_session = SparkSession.builder \
        .master("local[1]") \
        .appName("Test-RCM-Transform") \
        .getOrCreate()
    yield spark_session
    spark_session.stop()

def test_patient_deduplication_and_null_handling(spark):
    """Test deduplication and null value imputation for patients."""
    schema = StructType([
        StructField("patient_id", StringType(), False),
        StructField("insurance_provider", StringType(), True),
        StructField("gender", StringType(), True)
    ])
    
    # Input data with duplicates and nulls
    data = [
        ("p1", None, None),
        ("p1", "Medicare", "M"), # Duplicate ID
        ("p2", "Aetna", "F")
    ]
    
    df = spark.createDataFrame(data, schema)
    cleaned_df = clean_and_validate(spark, df, "patients")
    
    results = cleaned_df.collect()
    
    # Assert deduplication (only 2 distinct patients)
    assert len(results) == 2
    
    # Determine the row that stayed for p1 (Spark dropDuplicates keeps first by default but order isn't guaranteed without sort)
    # Let's just test that nulls were filled
    for row in results:
        assert row["insurance_provider"] is not None
        if row["patient_id"] == "p1" and row["insurance_provider"] == "UNKNOWN":
            assert row["gender"] == "U"
            
def test_claims_null_handling(spark):
    """Test null value imputation for claims."""
    schema = StructType([
        StructField("claim_id", StringType(), False),
        StructField("status", StringType(), True),
        StructField("claim_amount", StringType(), True) # Using string to force cast if needed, but logic uses double
    ])
    
    data = [
        ("c1", None, None),
        ("c2", "PAID", 100.0)
    ]
    
    df = spark.createDataFrame(data, schema)
    cleaned_df = clean_and_validate(spark, df, "claims")
    
    results = cleaned_df.collect()
    
    for row in results:
        if row["claim_id"] == "c1":
            assert row["status"] == "UNKNOWN"
            assert row["claim_amount"] == 0.0
