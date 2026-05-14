import boto3
import csv
import pymysql
import os
from io import StringIO
from datetime import datetime, timedelta

# RDS credentials (use secrets manager or env variables for better practice)
DB_HOST = os.environ['DB_HOST']
DB_USER = os.environ['DB_USER']
DB_PASS = os.environ['DB_PASS']
DB_NAME = 'Transaction_Database'



s3 = boto3.client('s3')

def lambda_handler(event, context):
    S3_BUCKET = event['S3_BUCKET']
    S3_PREFIX = event['S3_PREFIX']  # example: 'input-folder/'
    # List objects in the S3 folder
    response = s3.list_objects_v2(Bucket=S3_BUCKET, Prefix=S3_PREFIX)
    files = response.get('Contents', [])

    # Connect to RDS
    conn = pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASS, database=DB_NAME)
    cursor = conn.cursor()

    for obj in files:
        key = obj['Key']
        if not key.endswith('.csv'):
            continue

        if '/' in key[len(S3_PREFIX):]:
            continue

        # Read CSV from S3
        file_obj = s3.get_object(Bucket=S3_BUCKET, Key=key)
        body = file_obj['Body'].read().decode('utf-8')
        csv_reader = csv.reader(StringIO(body))

        now = datetime.utcnow() + timedelta(hours=8)
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        datestr = today.strftime('%Y%m%d')

        # Count rows excluding header
        row_count = sum(1 for _ in csv_reader) - 1

        # Insert into RDS
        file_name = key.split('/')[-1]
        base_name = os.path.splitext(file_name)[0]
        full_file_name = f"{base_name}_{datestr}"
        cursor.execute(
            "INSERT INTO Data_Report (HostFile_Name, HostFile_Data_RowCount, Temp_TableDataRowCount, ProcessDatetime, HostFileType) VALUES (%s, %s, '', now(),  %s)",
            (full_file_name, row_count,S3_PREFIX)
        )

    conn.commit()
    cursor.close()
    conn.close()

    return {'status': 'done', 'file_processed': len(files)}
