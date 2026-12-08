import hashlib
from pathlib import Path


def calculate_checksum(file_path):
    return hashlib.sha256(
        Path(file_path).read_bytes()
    ).hexdigest()
