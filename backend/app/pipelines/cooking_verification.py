import json
import urllib.request

import cv2
import numpy as np

from app.services.bedrock_service import invoke_nova
from app.services.s3_service import generate_presigned_url


MAX_IMAGE_SIZE = 8 * 1024 * 1024


def prepare_image(image_bytes):

    if not image_bytes or len(image_bytes) > MAX_IMAGE_SIZE:
        raise ValueError("Image must be under 8 MB")

    image = cv2.imdecode(
        np.frombuffer(image_bytes, dtype=np.uint8),
        cv2.IMREAD_COLOR
    )

    if image is None:
        raise ValueError("Invalid image")

    height, width = image.shape[:2]

    scale = min(1.0, 1024 / max(height, width))

    if scale < 1:

        image = cv2.resize(
            image,
            (
                max(1, int(width * scale)),
                max(1, int(height * scale))
            ),
            interpolation=cv2.INTER_AREA
        )

    success, encoded = cv2.imencode(
        ".jpg",
        image,
        [cv2.IMWRITE_JPEG_QUALITY, 85]
    )

    if not success:
        raise ValueError("Image encoding failed")

    return encoded.tobytes()


def fetch_reference_image(s3_key):

    url = generate_presigned_url(s3_key)

    with urllib.request.urlopen(url, timeout=30) as response:

        image_bytes = response.read(MAX_IMAGE_SIZE + 1)

    return prepare_image(image_bytes)


def parse_response(response):

    if isinstance(response, dict):

        if "status" in response:
            result = response

        else:
            response = response["output"]["message"]["content"][0]["text"]
            result = parse_response(response)

    else:

        text = response.strip()

        if text.startswith("```"):

            lines = text.splitlines()

            text = "\n".join(lines[1:-1])

        result = json.loads(text)

    if result.get("status") not in {
        "MATCH",
        "ADJUST",
        "UNCERTAIN"
    }:
        raise ValueError("Invalid verification status")

    return {
        "status": result["status"],
        "observation": str(result.get("observation", "")),
        "differences": result.get("differences", []),
        "recommendation": str(result.get("recommendation", ""))
    }


def verify_cooking_step(step, user_image):

    reference = step.get("reference_frame")

    if not reference or not reference.get("s3_key"):
        raise ValueError(
            "No reference image available for this step"
        )

    user_image = prepare_image(user_image)

    reference_image = fetch_reference_image(
        reference["s3_key"]
    )

    prompt = f"""
You are the visual cooking assistant for Andaaz Se.

Compare the consumer's cooking progress against the
original recipe reference image.

Cooking instruction:
{step.get("instruction", "")}

Expected visual state:
{step.get("target_state", "")}

Image 1 is the original recipe reference.
Image 2 is the consumer's current cooking state.

Compare visible evidence including:

- Colour
- Texture
- Consistency
- Visible ingredient appearance
- Surface moisture
- Relative cooking progress

Ignore irrelevant differences in utensils,
background, lighting and camera angle.

Rules:

1. Do not invent observations.
2. Do not assume exact ingredient quantities.
3. Do not invent precise temperatures or cooking times.
4. Return UNCERTAIN if the images are insufficient.
5. Return MATCH only for a visible resemblance.
6. Return ADJUST if meaningful differences are visible.
7. Give simple, actionable recommendations.
8. Never guarantee food safety or internal doneness
   from photographs.

Return only valid JSON in this format:

{{
    "status": "MATCH or ADJUST or UNCERTAIN",
    "observation": "What is visible",
    "differences": ["Visible difference"],
    "recommendation": "Helpful next action"
}}
"""

    content = [
        {
            "text": prompt
        },
        {
            "text": "Image 1: Original recipe reference"
        },
        {
            "image": {
                "format": "jpeg",
                "source": {
                    "bytes": reference_image
                }
            }
        },
        {
            "text": "Image 2: Consumer cooking progress"
        },
        {
            "image": {
                "format": "jpeg",
                "source": {
                    "bytes": user_image
                }
            }
        }
    ]

    response = invoke_nova(
        content,
        700
    )

    result = parse_response(response)

    return {
        "step_id": step.get("step_id"),
        "instruction": step.get("instruction"),
        "expected_state": step.get("target_state"),
        "verification": result,
        "reference_timestamp": reference.get("timestamp"),
        "reference_image_url": generate_presigned_url(
            reference["s3_key"]
        )
    }