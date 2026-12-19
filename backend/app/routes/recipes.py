import logging
import tempfile
import shutil
import uuid

from pathlib import Path
from datetime import datetime, timezone

from app.pipelines.cooking_verification import (
    verify_cooking_step,
    MAX_IMAGE_SIZE
)

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException
)

from boto3.dynamodb.conditions import Attr

from app.config import MAX_VIDEO_SIZE

from app.services.aws_service import recipe_table

from app.services.s3_service import (
    upload_file,
    upload_json,
    read_json,
    generate_presigned_url
)

from app.services.transcribe_service import (
    start_transcription,
    get_transcription_status,
    extract_timestamped_words
)

from app.pipelines.multimodal_pipeline import (
    run_multimodal_pipeline
)

from app.pipelines.recipe_generation import (
    generate_recipe
)

from app.schemas.clarification import (
    ClarificationRequest
)


router = APIRouter(
    prefix="/api/recipes",
    tags=["Recipes"]
)

logger = logging.getLogger(__name__)


# =====================================================
# HELPER: FETCH RECIPE FROM DYNAMODB
# =====================================================

def get_recipe_record(recipe_id):

    response = recipe_table.get_item(
        Key={"recipe_id": str(recipe_id)}
    )

    recipe = response.get("Item")

    if not recipe:
        raise HTTPException(
            status_code=404,
            detail="Recipe not found"
        )

    return recipe


# =====================================================
# 1. UPLOAD RECIPE VIDEO
# =====================================================

@router.post("/upload", status_code=202)
def upload_recipe(
    video: UploadFile = File(...),
    title: str = Form("Untitled Recipe")
):

    if not (video.filename or "").lower().endswith(".mp4"):
        raise HTTPException(
            status_code=400,
            detail="Only MP4 videos are supported"
        )

    video.file.seek(0, 2)
    size = video.file.tell()
    video.file.seek(0)

    if size == 0 or size > MAX_VIDEO_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Video must be between 1 byte and 100 MB"
        )

    recipe_id = str(uuid.uuid4())

    video_key = f"videos/{recipe_id}.mp4"

    try:

        with tempfile.TemporaryDirectory() as temp_dir:

            video_path = Path(temp_dir) / "video.mp4"

            with open(video_path, "wb") as output:
                shutil.copyfileobj(video.file, output)

            upload_file(
                video_path,
                video_key,
                "video/mp4"
            )

        transcription = start_transcription(
            recipe_id,
            video_key
        )

        recipe_table.put_item(
            Item={
                "recipe_id": recipe_id,
                "title": title,
                "video_key": video_key,
                "status": "TRANSCRIBING",
                "job_name": transcription["job_name"],
                "transcript_key": transcription["transcript_key"],
                "created_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }
        )

        return {
            "recipe_id": recipe_id,
            "title": title,
            "status": "TRANSCRIBING"
        }

    except Exception as e:

        logger.exception("Recipe upload failed")

        raise HTTPException(
            status_code=500,
            detail=str(e)
        ) from e


# =====================================================
# 2. CHECK TRANSCRIPTION STATUS
# =====================================================

@router.get("/{recipe_id}/status")
def recipe_status(recipe_id: uuid.UUID):

    recipe_id = str(recipe_id)

    recipe = get_recipe_record(recipe_id)

    if recipe["status"] == "TRANSCRIBING":

        job = get_transcription_status(
            recipe["job_name"]
        )

        status = job["TranscriptionJobStatus"]

        if status == "COMPLETED":

            recipe["status"] = "TRANSCRIBED"

        elif status == "FAILED":

            recipe["status"] = "FAILED"

            recipe["error"] = job.get(
                "FailureReason",
                "Transcription failed"
            )

        if recipe["status"] != "TRANSCRIBING":

            recipe_table.put_item(
                Item=recipe
            )

    return {
        "recipe_id": recipe_id,
        "title": recipe["title"],
        "status": recipe["status"],
        "error": recipe.get("error")
    }


# =====================================================
# 3. FETCH TRANSCRIPT WITH TIMESTAMPS
# =====================================================

@router.get("/{recipe_id}/transcript")
def get_transcript(recipe_id: uuid.UUID):

    recipe_id = str(recipe_id)

    recipe = get_recipe_record(recipe_id)

    if recipe["status"] != "TRANSCRIBED":

        raise HTTPException(
            status_code=409,
            detail="Transcription is not ready"
        )

    transcript = extract_timestamped_words(
        recipe["transcript_key"]
    )

    return {
        "recipe_id": recipe_id,
        "title": recipe["title"],
        "video_url": generate_presigned_url(
            recipe["video_key"]
        ),
        "transcript": transcript
    }


# =====================================================
# 4. MULTIMODAL VIDEO ANALYSIS
# =====================================================

@router.post("/{recipe_id}/analyze")
def analyze_recipe(recipe_id: uuid.UUID):

    recipe_id = str(recipe_id)

    recipe = get_recipe_record(recipe_id)

    # Return existing analysis to avoid repeat AI requests.
    if recipe.get("analysis_key"):

        return read_json(
            recipe["analysis_key"]
        )

    if recipe["status"] != "TRANSCRIBED":

        raise HTTPException(
            status_code=409,
            detail="Transcription must complete first"
        )

    try:

        result, analysis_key = (
            run_multimodal_pipeline(recipe)
        )

        recipe_table.update_item(
            Key={"recipe_id": recipe_id},
            UpdateExpression="SET analysis_key = :a",
            ExpressionAttributeValues={
                ":a": analysis_key
            }
        )

        return result

    except Exception as e:

        logger.exception(
            "Multimodal analysis failed"
        )

        raise HTTPException(
            status_code=500,
            detail=str(e)
        ) from e


# =====================================================
# 5. GENERATE STRUCTURED RECIPE DRAFT
# =====================================================

@router.post("/{recipe_id}/draft")
def create_draft(recipe_id: uuid.UUID):

    recipe_id = str(recipe_id)

    record = get_recipe_record(recipe_id)

    # Return an existing draft if available.
    if record.get("draft_key"):

        return read_json(
            record["draft_key"]
        )

    if not record.get("analysis_key"):

        raise HTTPException(
            status_code=409,
            detail="Complete multimodal analysis first"
        )

    try:

        analysis = read_json(
            record["analysis_key"]
        )

        draft = generate_recipe(analysis)

        draft["recipe_id"] = recipe_id

        draft["recipe_status"] = "DRAFT"

        draft_key = f"drafts/{recipe_id}.json"

        upload_json(
            draft_key,
            draft
        )

        recipe_table.update_item(
            Key={"recipe_id": recipe_id},
            UpdateExpression=(
                "SET draft_key = :d, recipe_stage = :s"
            ),
            ExpressionAttributeValues={
                ":d": draft_key,
                ":s": "DRAFT"
            }
        )

        return draft

    except Exception as e:

        logger.exception(
            "Recipe draft generation failed"
        )

        raise HTTPException(
            status_code=500,
            detail=str(e)
        ) from e


# =====================================================
# 6. FINALIZE RECIPE USING HUMAN CLARIFICATIONS
# =====================================================

@router.post("/{recipe_id}/finalize")
def finalize_recipe(
    recipe_id: uuid.UUID,
    request: ClarificationRequest
):

    recipe_id = str(recipe_id)

    record = get_recipe_record(recipe_id)

    if not record.get("draft_key"):

        raise HTTPException(
            status_code=409,
            detail="Generate a draft recipe first"
        )

    try:

        draft = read_json(
            record["draft_key"]
        )

        analysis = read_json(
            record["analysis_key"]
        )

        questions = draft.get(
            "questions",
            []
        )

        valid_question_ids = {
            question["question_id"]
            for question in questions
        }

        invalid_ids = (
            set(request.answers)
            - valid_question_ids
        )

        if invalid_ids:

            raise HTTPException(
                status_code=400,
                detail="Unknown clarification question ID"
            )

        answers = {
            key: value.strip()
            for key, value in request.answers.items()
            if value.strip()
        }

        final_recipe = generate_recipe(
            analysis,
            answers=answers,
            draft_questions=questions
        )

        final_recipe["recipe_id"] = recipe_id

        final_recipe["recipe_status"] = "CONFIRMED"

        final_recipe["clarifications"] = answers

        final_recipe["confirmed_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        recipe_key = f"recipes/{recipe_id}.json"

        upload_json(
            recipe_key,
            final_recipe
        )

        recipe_table.update_item(
            Key={"recipe_id": recipe_id},
            UpdateExpression=(
                "SET recipe_key = :r, recipe_stage = :s"
            ),
            ExpressionAttributeValues={
                ":r": recipe_key,
                ":s": "CONFIRMED"
            }
        )

        return final_recipe

    except HTTPException:

        raise

    except Exception as e:

        logger.exception(
            "Recipe finalization failed"
        )

        raise HTTPException(
            status_code=500,
            detail=str(e)
        ) from e


# =====================================================
# 7. LIST ALL PUBLISHED RECIPES
# =====================================================

@router.get("/")
def list_recipes():

    recipes = []

    params = {
        "FilterExpression": Attr("recipe_key").exists()
    }

    while True:

        response = recipe_table.scan(**params)

        for item in response.get("Items", []):

            recipes.append({
                "recipe_id": item["recipe_id"],
                "title": item["title"],
                "created_at": item["created_at"],
                "status": item.get("recipe_stage")
            })

        if "LastEvaluatedKey" not in response:

            break

        params["ExclusiveStartKey"] = (
            response["LastEvaluatedKey"]
        )

    recipes.sort(
        key=lambda item: item["created_at"],
        reverse=True
    )

    return {
        "total": len(recipes),
        "recipes": recipes
    }


# =====================================================
# 8. FETCH COMPLETE RECIPE FOR CONSUMER
# =====================================================

@router.get("/{recipe_id}/recipe")
def get_final_recipe(recipe_id: uuid.UUID):

    record = get_recipe_record(recipe_id)

    if not record.get("recipe_key"):

        raise HTTPException(
            status_code=404,
            detail="Confirmed recipe not available"
        )

    recipe = read_json(
        record["recipe_key"]
    )

    recipe["video_url"] = generate_presigned_url(
        record["video_key"]
    )

    for step in recipe.get("steps", []):

        reference = step.get("reference_frame")

        if reference and reference.get("s3_key"):

            reference["image_url"] = (
                generate_presigned_url(
                    reference["s3_key"]
                )
            )

    return recipe

# =====================================================
# 9. VISUAL COOKING VERIFICATION
# =====================================================

@router.post("/{recipe_id}/steps/{step_id}/verify")
def verify_step(
    recipe_id: uuid.UUID,
    step_id: int,
    image: UploadFile = File(...)
):

    record = get_recipe_record(recipe_id)

    if not record.get("recipe_key"):

        raise HTTPException(
            status_code=409,
            detail="Recipe must be finalized first"
        )

    recipe = read_json(
        record["recipe_key"]
    )

    step = next(
        (
            item
            for item in recipe.get("steps", [])
            if str(item.get("step_id")) == str(step_id)
        ),
        None
    )

    if step is None:

        raise HTTPException(
            status_code=404,
            detail="Cooking step not found"
        )

    reference = step.get("reference_frame")

    if not reference or not reference.get("s3_key"):

        raise HTTPException(
            status_code=409,
            detail="Visual verification unavailable for this step"
        )

    image_bytes = image.file.read(
        MAX_IMAGE_SIZE + 1
    )

    if not image_bytes:

        raise HTTPException(
            status_code=400,
            detail="Empty image"
        )

    if len(image_bytes) > MAX_IMAGE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Image must be under 8 MB"
        )

    try:

        result = verify_cooking_step(
            step,
            image_bytes
        )

        return {
            "recipe_id": str(recipe_id),
            **result
        }

    except ValueError as e:

        raise HTTPException(
            status_code=422,
            detail=str(e)
        ) from e

    except Exception as e:

        logger.exception(
            "Cooking verification failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Cooking verification failed. Check server logs."
        ) from e