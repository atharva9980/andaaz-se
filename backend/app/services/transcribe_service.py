from app.config import S3_BUCKET_NAME

from app.services.aws_service import transcribe_client

from app.services.s3_service import read_json


def start_transcription(recipe_id, video_key):

    job_name = f"andaaz-se-{recipe_id}"
    output_key = f"transcripts/{recipe_id}.json"

    transcribe_client.start_transcription_job(
        TranscriptionJobName=job_name,

        Media={
            "MediaFileUri": f"s3://{S3_BUCKET_NAME}/{video_key}"
        },

        MediaFormat="mp4",

        IdentifyMultipleLanguages=True,

        LanguageOptions=[
            "hi-IN",
            "en-US"
        ],

        OutputBucketName=S3_BUCKET_NAME,
        OutputKey=output_key
    )

    return {
        "job_name": job_name,
        "transcript_key": output_key
    }


def get_transcription_status(job_name):

    response = transcribe_client.get_transcription_job(
        TranscriptionJobName=job_name
    )

    return response["TranscriptionJob"]


def extract_timestamped_words(transcript_key):

    transcript = read_json(transcript_key)

    results = transcript["results"]

    words = []

    for item in results.get("items", []):

        if item["type"] == "pronunciation":

            alternative = item["alternatives"][0]

            words.append({
                "text": alternative["content"],
                "start": float(item["start_time"]),
                "end": float(item["end_time"])
            })

    full_text = " ".join(
        item["transcript"]
        for item in results.get("transcripts", [])
    )

    return {
        "full_text": full_text,
        "words": words
    }