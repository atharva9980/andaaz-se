import subprocess

from app.config import MAX_VIDEO_DURATION


def get_video_duration(video_path):

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
        timeout=30
    )

    return float(result.stdout.strip())


def validate_video(video_path):

    duration = get_video_duration(video_path)

    if duration <= 0:
        raise ValueError("Invalid video duration")

    if duration > MAX_VIDEO_DURATION:
        raise ValueError("Video exceeds 10-minute limit")

    return duration


def extract_audio(video_path, audio_path):

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        str(audio_path)
    ]

    subprocess.run(
        command,
        capture_output=True,
        check=True,
        timeout=120
    )

    return audio_path