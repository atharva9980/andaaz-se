import json
import tempfile

from pathlib import Path

from app.config import S3_BUCKET_NAME

from app.services.aws_service import s3_client

from app.services.transcribe_service import (
    extract_timestamped_words
)

from app.pipelines.frame_extraction import (
    extract_frames
)

from app.pipelines.temporal_alignment import (
    create_temporal_windows
)

from app.pipelines.visual_extraction import (
    analyze_window
)


def run_multimodal_pipeline(recipe):

    recipe_id = recipe["recipe_id"]

    with tempfile.TemporaryDirectory() as temp_dir:

        video_path = Path(temp_dir) / "video.mp4"

        s3_client.download_file(
            S3_BUCKET_NAME,
            recipe["video_key"],
            str(video_path)
        )

        transcript = extract_timestamped_words(
            recipe["transcript_key"]
        )

        frames, duration = extract_frames(
            video_path,
            recipe_id
        )

        if duration <= 180:
            window_size = 20

        elif duration <= 600:
            window_size = 40

        elif duration <= 1800:
            window_size = 60

        else:
            window_size = 90


        windows = create_temporal_windows(
            frames,
            transcript["words"],
            duration,
            window_size=window_size,
            context=5
        )

        all_events = []

        for index, window in enumerate(windows):

            print(
                f"Analyzing window "
                f"{index + 1}/{len(windows)}"
            )

            events = analyze_window(window)

            all_events.extend(events)

        all_events.sort(
            key=lambda event: event["start_time"]
        )

        for index, event in enumerate(all_events):

            event["event_id"] = f"E{index + 1:04d}"

        result = {
            "recipe_id": recipe_id,
            "title": recipe["title"],
            "duration": duration,
            "total_frames": len(frames),
            "total_windows": len(windows),
            "total_events": len(all_events),
            "events": all_events
        }

        analysis_key = (
            f"analysis/{recipe_id}.json"
        )

        s3_client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=analysis_key,
            Body=json.dumps(
                result,
                ensure_ascii=False
            ).encode("utf-8"),
            ContentType="application/json"
        )

        return result, analysis_key