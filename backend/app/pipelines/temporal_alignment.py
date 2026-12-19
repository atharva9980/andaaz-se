def create_temporal_windows(
    frames,
    words,
    duration,
    window_size=20,
    context=5
):

    indexed_words = []

    for index, word in enumerate(words):

        indexed_words.append({
            "word_id": f"W{index + 1:05d}",
            **word
        })

    windows = []

    start = 0

    while start < duration:

        end = min(start + window_size, duration)

        context_start = max(0, start - context)

        context_end = min(duration, end + context)

        relevant_frames = [
            frame
            for frame in frames
            if context_start <= frame["timestamp"] <= context_end
        ]

        relevant_words = [
            word
            for word in indexed_words
            if (
                word["end"] >= context_start
                and word["start"] <= context_end
            )
        ]

        windows.append({
            "start": start,
            "end": end,
            "context_start": context_start,
            "context_end": context_end,
            "frames": relevant_frames,
            "words": relevant_words
        })

        start += window_size

    return windows