import boto3
import botocore.exceptions
from datetime import datetime, timedelta

s3 = boto3.client('s3')

bucket_name = 's3client'

# Folders inside your bucket
archive_prefix = 'DailyHostData/Archive/'  
main_prefix = 'DailyHostData/'  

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
                missing_files.append(dated_key)
            else:
                raise Exception(f"Unexpected error when checking {dated_key}: {e}")

    if missing_files:
            raise Exception(f"Missing required dated files: {missing_files}")


    for base in base_files:
        old_main_key = f"{main_prefix}{base}.csv"
        dated_incoming_key = f"{main_prefix}{base}_{datestr}.csv"
        new_main_key = f"{main_prefix}{base}.csv"
        dated_archive_key = f"{archive_prefix}{base}_{datestr}.csv"
        
       



        # Step 1: Delete old file from main folder if exists
        try:
            s3.delete_object(Bucket=bucket_name, Key=old_main_key)
            print(f"Deleted old file: {old_main_key}")
        except Exception as e:
            print(f"No existing file to delete or error: {old_main_key}, error: {e}")
        
        # Step 2: Copy dated file from main folder to archive folder
        try:
            s3.copy_object(
                Bucket=bucket_name,
                CopySource={'Bucket': bucket_name, 'Key': dated_incoming_key},
                Key=dated_archive_key
            )
            print(f"Copied {dated_incoming_key} to archive folder as {dated_archive_key}")
        except Exception as e:
            print(f"Error copying {dated_incoming_key} to archive: {e}")
            continue  # if copy to archive fails, skip next steps for safety
        
        # Step 3: Copy dated file to main folder (undated name)
        try:
            s3.copy_object(
                Bucket=bucket_name,
                CopySource={'Bucket': bucket_name, 'Key': dated_incoming_key},
                Key=new_main_key
            )
            print(f"Copied {dated_incoming_key} to {new_main_key}")
        except Exception as e:
            print(f"Error copying {dated_incoming_key} to main folder: {e}")
            continue  # if cannot copy, skip deleting
        
        # Step 4: Delete the dated file from main folder
        try:
            s3.delete_object(Bucket=bucket_name, Key=dated_incoming_key)
            print(f"Deleted original dated file: {dated_incoming_key}")
        except Exception as e:
            print(f"Error deleting {dated_incoming_key}: {e}")
