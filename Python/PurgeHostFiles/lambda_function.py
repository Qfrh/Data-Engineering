import boto3
import botocore.exceptions
import os

s3 = boto3.client('s3')

						

# Folders inside your bucket


def lambda_handler(event, context):
    # Read from event input
    bucket = event['bucket']
    main_prefix = event['main_prefix']
    base_files = event['base_files']  # list
     
    # verify s3 bucket BUCKET_NAME
    try:
        s3.head_bucket(Bucket=bucket)
    except botocore.exceptions.ClientError as e:
        raise Exception(f"S3 bucket name error: {bucket}. Error: {e}")

    for base in base_files:
        print(f"Purging old files for prefix {base}...")

        response = s3.list_objects_v2(Bucket=bucket, Prefix=main_prefix + base)
        if 'Contents' not in response:
            print(f"No files found for prefix {base}")
            continue

        for obj in response['Contents']:
            key = obj['Key']
            filename = os.path.basename(key)

            if filename.lower() == f"{base}.csv".lower():
                print(f"Deleting: {key}")
                s3.delete_object(Bucket=bucket, Key=key)

    print("Purge completed.")