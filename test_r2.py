import boto3
import sys

endpoint = 'https://8ab1708c6bfa9139823b89381234ed1f.r2.cloudflarestorage.com'
access_key = '29b2b8a45f83aabc60ae77c339a0145e'
secret_key = 'b949422986d94a483c5f61a828c42fe36c417e0fe026d68f53e69bc6046ba32e'
bucket = 'nhoapp'

try:
    client = boto3.client(
        's3',
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name='auto'
    )
    
    response = client.list_objects_v2(Bucket=bucket, MaxKeys=5)
    print('✅ Kết nối R2 thành công!')
    print(f'Bucket: {bucket}')
    print(f'Files: {response.get("KeyCount", 0)} file(s)')
    sys.exit(0)
except Exception as e:
    print(f'❌ Lỗi: {e}')
    sys.exit(1)
