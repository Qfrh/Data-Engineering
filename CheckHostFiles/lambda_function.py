import boto3
import botocore.exceptions
from datetime import datetime, timedelta

s3 = boto3.client('s3')

bucket_name = 's3client'

# Folders inside your bucket
archive_prefix = 'DailyHostData/Archive/'  # fixed typo
main_prefix = 'DailyHostData/'  # root of the bucket

def lambda_handler(event, context):
    # Read from event input
    bucket_name = event['bucket']
    main_prefix = event['main_prefix']
    archive_prefix = event['archive_prefix']
    base_files = event['base_files']  # list

    # Malaysia time = UTC + 8
    now = datetime.utcnow() + timedelta(hours=8)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    datestr = today.strftime('%Y%m%d')
     
    # verify s3 bucket
    try:
        s3.head_bucket(Bucket=bucket_name)
    except botocore.exceptions.ClientError as e:
        raise Exception(f"S3 bucket name error: {bucket_name}. Error: {e}")

    # Check all dated files exist
    missing_files = []
    for base in base_files:
        dated_key = f"{main_prefix}{base}_{datestr}.csv"
        try:
            s3.head_object(Bucket=bucket_name, Key=dated_key)
        except botocore.exceptions.ClientError as e:
            if e.response['Error']['Code'] in ['404', 'NoSuchKey']:
                print(f"Missing: {dated_key}")
                missing_files.append(dated_key)
            else:
                raise Exception(f"Unexpected error when checking {dated_key}: {e}")

    if missing_files:
            raise Exception(f"Missing required dated files: {missing_files}")