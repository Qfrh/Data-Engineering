import pymysql
import boto3
import csv
from io import StringIO
from datetime import datetime
import os

# Environment variables
DB_HOST = os.environ['DB_HOST']
DB_USER = os.environ['DB_USER']
DB_PASS = os.environ['DB_PASS']

s3 = boto3.client('s3')

def lambda_handler(event, context):
    DB_NAME = event['database']
    S3_BUCKET = event['bucket']
    S3_PREFIX = event['main_prefix']
    stored_procedures = event.get("stored_procedures", [])

    # Connect to RDS MySQL
    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        connect_timeout=10,
        read_timeout=900,
        write_timeout=900,
        cursorclass=pymysql.cursors.Cursor
    )

    results = []

    with connection:
        with connection.cursor() as cursor:
            for proc in stored_procedures:
                proc_name = proc['proc_name']
                file_prefix = proc['file_prefix']

                # Execute stored procedure
                cursor.execute(f"CALL {proc_name}()")
                rows = cursor.fetchall()
                columns = [desc[0] for desc in cursor.description]

                # Create pipe-delimited content
                output = StringIO()
                writer = csv.writer(output, delimiter='|')
                writer.writerow(columns)
                for row in rows:
                    writer.writerow(row)

                # Generate dynamic filename
                timestamp = datetime.now().strftime('%Y%m%d')
                filename = f"{file_prefix}_{timestamp}.txt"
                s3_key = f"{S3_PREFIX.rstrip('/')}/{filename}"

                # Upload to S3
                s3.put_object(
                    Bucket=S3_BUCKET,
                    Key=s3_key,
                    Body=output.getvalue()
                )

                results.append({'procedure': proc_name, 'file': s3_key})

    return {
        'status': 'Success',
        'files_uploaded': results
    }
