import boto3
import io
import zipfile
from datetime import datetime

s3 = boto3.client('s3')

def lambda_handler(event, context):
    bucket = event['bucket']
    base_path = event['main_prefix']
    today = datetime.today().strftime('%Y%m%d')

    folders = [
        ('DataTransformationReports', f'DataTransformation_REPORTS_{today}'),
        ('DataCleansingReports', f'DataCleansing_REPORTS_{today}')
    ]

    for report_type, folder_name in folders:
        prefix = f'{base_path}/{report_type}/{folder_name}/'
        archive_path = f'{base_path}/ArchivedReports/{folder_name}.zip'

        # Create in-memory ZIP
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
            response = s3.list_objects_v2(Bucket=bucket, Prefix=prefix)
            for obj in response.get('Contents', []):
                key = obj['Key']
                filename = key.replace(prefix, '')  # just the file name
                file_stream = s3.get_object(Bucket=bucket, Key=key)['Body'].read()
                zipf.writestr(filename, file_stream)

        # Upload ZIP to S3
        zip_buffer.seek(0)
        s3.upload_fileobj(zip_buffer, bucket, archive_path)

        # Delete original files
        if 'Contents' in response:
            delete_keys = [{'Key': obj['Key']} for obj in response['Contents']]
            s3.delete_objects(Bucket=bucket, Delete={'Objects': delete_keys})

    return {
        'status': 'Success',
        'archived': [f[1] + '.zip' for f in folders]
    }
