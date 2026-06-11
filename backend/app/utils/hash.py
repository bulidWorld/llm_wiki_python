import hashlib


def new_sha256() -> "hashlib._Hash":
    return hashlib.sha256()

