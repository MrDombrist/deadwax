"""Argon2id via pwdlib. Parameters live in the hash, so old hashes upgrade on next login"""

from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()

# verified against when the email is unknown, so a miss costs the same time as a hit
_DUMMY_HASH = _hasher.hash("deadwax-timing-equalizer")

# the obvious ones that pass a 10 char minimum. A real list would be bigger,
# this one catches what people actually type on a demo site
COMMON = frozenset(
    {
        "1234567890",
        "0987654321",
        "1111111111",
        "0000000000",
        "123456789a",
        "1234567890a",
        "123123123123",
        "qwertyuiop",
        "qwerty1234",
        "qwerty123456",
        "qwertyuiop123",
        "1q2w3e4r5t",
        "q1w2e3r4t5",
        "1qaz2wsx3edc",
        "zaq12wsxcde",
        "qazwsxedc123",
        "asdfghjkl1",
        "1234qwerasdf",
        "abc1234567",
        "password12",
        "password123",
        "password1234",
        "passw0rd123",
        "iloveyou12",
        "iloveyou123",
        "welcome123",
        "letmein123",
        "admin12345",
        "administrator",
        "football123",
        "baseball123",
        "princess123",
        "sunshine123",
        "superman123",
        "monkey12345",
        "dragon12345",
        "master12345",
        "shadow12345",
        "michael1234",
        "trustno1234",
        "deadwax123",
        "deadwaxdeadwax",
        "vinylvinyl",
        "vinyl12345",
        "turntable1",
        "guitar12345",
    }
)


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> tuple[bool, str | None]:
    """(is valid, new hash if the stored one uses outdated parameters)"""
    return _hasher.verify_and_update(password, password_hash)


def burn_verify_time(password: str) -> None:
    _hasher.verify(password, _DUMMY_HASH)


def password_problem(password: str, email: str | None = None) -> str | None:
    """Why a new password is not accepted, or None"""
    low = password.lower()
    if len(password) < 10:
        return "Password must be at least 10 characters"
    if len(password) > 128:
        return "Password must be at most 128 characters"
    if low in COMMON or len(set(low)) < 4:
        return "This password is too common, pick something less guessable"
    if email:
        local = email.split("@", 1)[0].lower()
        if len(local) >= 4 and local in low:
            return "Password must not contain your email"
    return None
