import os
import pymysql
import boto3
import csv
import io
from datetime import datetime

def lambda_handler(event, context):
    # Get DB connection info from environment variables
    server = os.environ.get("DB_HOST")
    username = os.environ.get("DB_USER")
    password = os.environ.get("DB_PASS")

    if not all([server, username, password]):
        raise Exception("Missing one or more DB environment variables: DB_HOST, DB_USER, DB_PASS")

    # Read event inputs
    database = event.get("database")
    s3_bucket = event.get("bucket")
    s3_prefix = event.get("main_prefix")
    stored_procedures = event.get("stored_procedures", [])

    if not database or not s3_bucket or not isinstance(stored_procedures, list):
        raise Exception("Missing 'database', 'bucket', or invalid 'stored_procedures' list")

    today = datetime.today().strftime('%Y%m%d')
    output_prefix = f"{s3_prefix}DATATRANSFORMATION_REPORTS_{today}"

    # Connect to MySQL RDS
    try:
        conn = pymysql.connect(
            host=server,
            user=username,
            password=password,
            database=database,
            connect_timeout=10,
            cursorclass=pymysql.cursors.DictCursor
        )
    except pymysql.MySQLError as e:
        raise Exception(f"Database connection failed: {str(e)}")

    s3 = boto3.client('s3')
    uploaded = []

    try:
        for item in stored_procedures:
            proc = item.get("proc_name")
            prefix = item.get("file_prefix")

            if not proc or not prefix:
                print("Skipping an item with missing proc_name or file_prefix.")
                continue

            try:
                print(f"Executing stored procedure: {proc}")
                with conn.cursor() as cursor:
                    cursor.callproc(proc, [today])
                    results = cursor.fetchall()

                if not results:
                    print(f"No data returned from {proc}, skipping upload.")
                    continue

                # Convert results to CSV using csv module
                output = io.StringIO()
                writer = csv.DictWriter(output, fieldnames=results[0].keys(), delimiter='|')
                writer.writeheader()
                writer.writerows(results)

                csv_data = output.getvalue()
                output.close()

                s3_key = f"{output_prefix}/{prefix}_{today}.csv"

                try:
                    s3.put_object(Bucket=s3_bucket, Key=s3_key, Body=csv_data.encode('utf-8'))
                    uploaded.append(s3_key)
                    print(f"Uploaded to s3://{s3_bucket}{s3_key}")
                except Exception as s3_error:
                    raise Exception(f"S3 upload failed for {s3_key}: {str(s3_error)}")

            except Exception as proc_error:
                raise Exception(f"Error executing stored procedure {proc}: {str(proc_error)}")

    finally:
        conn.close()

    return {
        "status": "success",
        "date": today,
        "uploaded_files": uploaded
    }
