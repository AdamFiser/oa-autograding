def cenaDopravy(hmotnost: float) -> int:
    if hmotnost <= 2:
        return 79
    if hmotnost <= 10:
        return 129
    return 199
