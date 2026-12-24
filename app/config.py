"""Every number we might tune, in one place."""

KEY_POINT_MIN = 0.6    # probability needed to earn a key point
WRONG_CLAIM_MIN = 0.7  # probability needed to count a false claim
WRONG_CLAIM_COST = 2
OPTION_MARKS = 2
MIN_WORDS = 4          # shorter explanations get a free retry
MAX_AUDIO_BYTES = 1_000_000  # 28 seconds is far smaller; bigger uploads would spill to disk
