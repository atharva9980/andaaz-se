import boto3

from app.config import (
    AWS_REGION,
    AWS_PROFILE,
    DYNAMODB_TABLE_NAME
)

session = boto3.Session(
    profile_name=AWS_PROFILE or None,
    region_name=AWS_REGION
)

s3_client = session.client("s3")

transcribe_client = session.client("transcribe")

bedrock_client = session.client("bedrock-runtime")

dynamodb = session.resource("dynamodb")

recipe_table = dynamodb.Table(DYNAMODB_TABLE_NAME)