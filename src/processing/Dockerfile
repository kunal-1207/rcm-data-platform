# Use the official Spark image as the base
FROM apache/spark:3.5.0-python3

USER root

# Install dependencies if necessary
# RUN pip install pandas boto3

# Set the working directory
WORKDIR /app

# Copy the processing scripts
COPY silver_transform.py /app/
COPY gold_transform.py /app/ 
# gold_transform.py will be added in Step 6

# Default command (will be overridden by EKS / spark-submit)
CMD ["/opt/spark/bin/spark-submit", "/app/silver_transform.py"]
