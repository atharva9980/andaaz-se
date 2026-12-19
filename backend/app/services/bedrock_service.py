import os
import json
import re

from dotenv import load_dotenv

import base64
import urllib.request
import urllib.error

from app.config import BEDROCK_MODEL_ID
from app.services.aws_service import bedrock_client

load_dotenv()

AI_PROVIDER = os.getenv("AI_PROVIDER", "bedrock")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL_ID = os.getenv(
    "GEMINI_MODEL_ID",
    "gemini-3.5-flash-lite"
)


def invoke_gemini(content, max_tokens=4000):

    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is missing")

    parts = []

    for block in content:

        if "text" in block:

            parts.append({
                "type": "text",
                "text": block["text"]
            })

        elif "image" in block:

            image = block["image"]

            encoded_image = base64.b64encode(
                image["source"]["bytes"]
            ).decode("utf-8")

            parts.append({
                "type": "image",
                "mime_type": f"image/{image['format']}",
                "data": encoded_image
            })

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/interactions"
    )

    payload = {
        "model": GEMINI_MODEL_ID,
        "input": parts,
        "generation_config": {
            "max_output_tokens": max_tokens
        }
    }

    request = urllib.request.Request(
        url,

        data=json.dumps(payload).encode("utf-8"),

        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY,
            "Api-Revision": "2026-05-20"
        },

        method="POST"
    )

    try:

        with urllib.request.urlopen(
            request,
            timeout=180
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as e:

        raise RuntimeError(
            f"Gemini API error: HTTP {e.code}"
        ) from e

    texts = []

    for step in result.get("steps", []):

        if step.get("type") == "model_output":

            for item in step.get("content", []):

                if item.get("type") == "text":

                    texts.append(item.get("text", ""))

    if not texts:

        raise ValueError(
            "Gemini returned no text response"
        )

    return "\n".join(texts)


def invoke_bedrock(content, max_tokens=4000):

    response = bedrock_client.converse(

        modelId=BEDROCK_MODEL_ID,

        messages=[
            {
                "role": "user",
                "content": content
            }
        ],

        inferenceConfig={
            "maxTokens": max_tokens,
            "temperature": 0.1
        }
    )

    return "\n".join(
        block["text"]
        for block in response["output"]["message"]["content"]
        if "text" in block
    )


def invoke_nova(content, max_tokens=4000):

    if AI_PROVIDER == "gemini":

        return invoke_gemini(
            content,
            max_tokens
        )

    elif AI_PROVIDER == "bedrock":

        return invoke_bedrock(
            content,
            max_tokens
        )

    raise ValueError(
        f"Unsupported AI provider: {AI_PROVIDER}"
    )


def parse_json_response(response):

    response = response.strip()

    response = re.sub(
        r"^```(?:json)?\s*",
        "",
        response,
        flags=re.IGNORECASE
    )

    response = re.sub(
        r"\s*```$",
        "",
        response
    )

    return json.loads(response)