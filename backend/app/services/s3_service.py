import json

from app.config import S3_BUCKET_NAME
from app.services.aws_service import s3_client


def upload_file(local_path, object_key, content_type):

    with open(local_path, "rb") as file:
        s3_client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=object_key,
            Body=file,
            ContentType=content_type
        )

    return f"s3://{S3_BUCKET_NAME}/{object_key}"


def read_json(object_key):

    response = s3_client.get_object(
        Bucket=S3_BUCKET_NAME,
        Key=object_key
    )

    return json.loads(response["Body"].read())


def generate_presigned_url(object_key, expiry=3600):

    return s3_client.generate_presigned_url(
        ClientMethod="get_object",
        Params={
            "Bucket": S3_BUCKET_NAME,
            "Key": object_key
        },
        ExpiresIn=expiry
    )
def upload_json(object_key, data):

    s3_client.put_object(
        Bucket=S3_BUCKET_NAME,
        Key=object_key,
        Body=json.dumps(
            data,
            ensure_ascii=False
        ).encode("utf-8"),
        ContentType="application/json"
    )

    return object_key