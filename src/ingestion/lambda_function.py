import os
import json
import logging
import datetime
import boto3
import urllib.request
import psycopg2
from botocore.exceptions import ClientError

# Configure Logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables
BRONZE_BUCKET = os.environ.get('BRONZE_BUCKET')
DB_HOST = os.environ.get('DB_HOST')
DB_USER = os.environ.get('DB_USER')
DB_PASSWORD = os.environ.get('DB_PASSWORD')
DB_NAME = os.environ.get('DB_NAME')

s3_client = boto3.client('s3')

def upload_to_s3(data, source_system, entity_name, format="json"):
    """Uploads raw data to Bronze S3 bucket."""
    now = datetime.datetime.now()
    # Path: bronze/source_system/entity/YYYY/MM/DD/timestamp.ext
    s3_key = f"{source_system}/{entity_name}/{now.year}/{now.month:02d}/{now.day:02d}/{now.strftime('%H%M%S')}.{format}"
    
    try:
        if format == "json":
            body = json.dumps(data)
        else:
            body = data # Assuming string CSV
            
        s3_client.put_object(
            Bucket=BRONZE_BUCKET,
            Key=s3_key,
            Body=body
        )
        logger.info(f"Successfully uploaded {entity_name} to s3://{BRONZE_BUCKET}/{s3_key}")
        return f"s3://{BRONZE_BUCKET}/{s3_key}"
    except ClientError as e:
        logger.error(f"Failed to upload to S3: {e}")
        raise

def ingest_api(event):
    """Ingest data from an external mock API."""
    api_endpoint = event.get('api_endpoint', 'https://jsonplaceholder.typicode.com/users') # Placeholder API
    entity_name = event.get('entity_name', 'api_users')
    
    logger.info(f"Ingesting API data from {api_endpoint}")
    try:
        req = urllib.request.Request(api_endpoint, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
        return upload_to_s3(data, 'external_api', entity_name, 'json')
    except Exception as e:
        logger.error(f"API Ingestion error: {e}")
        raise

def ingest_csv(event):
    """Ingest CSV data passed in event (or pulled from SFTP)."""
    # For simplicity, assuming the CSV string is passed or fetched
    csv_data = event.get('csv_data')
    entity_name = event.get('entity_name', 'csv_upload')
    
    if not csv_data:
        raise ValueError("No CSV data provided in event")
        
    logger.info(f"Ingesting CSV data for {entity_name}")
    return upload_to_s3(csv_data, 'flat_file', entity_name, 'csv')

def ingest_db(event):
    """Ingest data from PostgreSQL using psycopg2."""
    entity_name = event.get('entity_name', 'patients')
    query = f"SELECT row_to_json(t) FROM (SELECT * FROM {entity_name}) t"
    
    logger.info(f"Ingesting DB data for table {entity_name}")
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        cur = conn.cursor()
        cur.execute(query)
        
        # Fetch all rows as JSON objects
        records = [row[0] for row in cur.fetchall()]
        cur.close()
        conn.close()
        
        return upload_to_s3(records, 'postgresql', entity_name, 'json')
    except Exception as e:
        logger.error(f"Database Ingestion error: {e}")
        raise

def lambda_handler(event, context):
    """
    Main router for ingestion.
    Expects event format:
    {
        "source_type": "API" | "CSV" | "DB",
        "entity_name": "claims",
        ...other_params
    }
    """
    logger.info(f"Received event: {json.dumps(event)}")
    
    source_type = event.get('source_type')
    
    try:
        if source_type == 'API':
            s3_path = ingest_api(event)
        elif source_type == 'CSV':
            s3_path = ingest_csv(event)
        elif source_type == 'DB':
            s3_path = ingest_db(event)
        else:
            raise ValueError(f"Unknown source_type: {source_type}")
            
        return {
            'statusCode': 200,
            'body': json.dumps({'message': f'Ingestion successful. Data stored at {s3_path}'})
        }
    except Exception as e:
        logger.error(f"Ingestion failed: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
