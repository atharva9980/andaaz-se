import os
from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_PROFILE = os.getenv("AWS_PROFILE")

S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
DYNAMODB_TABLE_NAME = os.getenv("DYNAMODB_TABLE_NAME")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID")

MAX_VIDEO_SIZE = 100 * 1024 * 1024
MAX_VIDEO_DURATION = 600