import os
import csv
import boto3
import pymysql
from io import StringIO

# Load configuration from environment variables
S3_BUCKET = os.getenv('S3_BUCKET')
S3_KEY = os.getenv('S3_KEY')
DB_HOST = os.getenv('DB_HOST')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')
DB_NAME = os.getenv('DB_NAME')
STORED_PROC_NAME = os.getenv('STORED_PROC_NAME', 'usp_defaultSPErrCode') # Default to usp_defaultSPErrCode if not set
EXPECTED_COL_COUNT = int(os.getenv('EXPECTED_COL_COUNT', 56))  # Default to 56 if not set

def main():
    # Get CSV from S3
    s3 = boto3.client('s3')
    print(f"Fetching file from S3: s3://{S3_BUCKET}/{S3_KEY}")
    csv_file = s3.get_object(Bucket=S3_BUCKET, Key=S3_KEY)
    content = csv_file['Body'].read().decode('utf-8')
    reader = csv.reader(StringIO(content), delimiter='|') # Adjust the delimiter based on your file (e.g., '|' or '\t')


    # Read and log the header
    header = next(reader, None)
    print(f"🔹 Header skipped: {header}")
    print(f"🔹 Number of columns in header: {len(header)}")

    # Connect to MySQL
    print(f"Connecting to RDS...")

    connection = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        db=DB_NAME,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor,
        ssl={"ssl" :'TRUE'}
    )

    # Call stored procedure for each row
    with connection:
        with connection.cursor() as cursor:
            for i, row in enumerate(reader):
                if len(row) != EXPECTED_COL_COUNT:
                    print(f"Row {i+2} skipped: expected {EXPECTED_COL_COUNT} values, got {len(row)}")
                    continue
                cursor.callproc(STORED_PROC_NAME, row)
        connection.commit()

    print("✅ Done: All valid rows processed via stored procedure.")

if __name__ == '__main__':
    main()
