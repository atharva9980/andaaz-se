import cv2
import math

from app.config import S3_BUCKET_NAME
from app.services.aws_service import s3_client


def extract_frames(video_path, recipe_id, interval=2):

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError("Unable to open video")

    frames = []

    try:

        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)

        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("Invalid video FPS")

        if not math.isfinite(frame_count) or frame_count <= 0:
            raise ValueError("Invalid frame count")

        duration = frame_count / fps

        

        # Adaptive sampling according to video duration

        if duration <= 180:
            interval = 2

        elif duration <= 600:
            interval = 3

        elif duration <= 1800:
            interval = 5

        else:
            interval = 8

        frame_step = max(1, round(fps * interval))

        for frame_number in range(
            0, int(frame_count), frame_step
        ):

            cap.set(
                cv2.CAP_PROP_POS_FRAMES,
                frame_number
            )

            success, frame = cap.read()

            if not success:
                continue

            timestamp = round(frame_number / fps, 2)

            height, width = frame.shape[:2]

            if width > 640:

                new_height = int(height * 640 / width)

                frame = cv2.resize(
                    frame,
                    (640, new_height)
                )

            success, encoded = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 85]
            )

            if not success:
                continue

            image_bytes = encoded.tobytes()

            frame_id = f"F{len(frames) + 1:04d}"

            frame_key = (
                f"frames/{recipe_id}/{frame_id}.jpg"
            )

            s3_client.put_object(
                Bucket=S3_BUCKET_NAME,
                Key=frame_key,
                Body=image_bytes,
                ContentType="image/jpeg"
            )

            frames.append({
                "frame_id": frame_id,
                "timestamp": timestamp,
                "s3_key": frame_key,
                "image_bytes": image_bytes
            })

        if not frames:
            raise ValueError("No readable frames extracted")

        return frames, duration

    finally:
        cap.release()