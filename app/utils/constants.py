import os
from dotenv import load_dotenv


load_dotenv()
ADMIN_ID: int = int(os.getenv('ADMIN_ID'))
COMMISSION_PERCENT: int = 10

SQLITE_MAX_INT: int = 9_223_372_036_854_775_807
SQLITE_MIN_INT: int = -9_223_372_036_854_775_808

BANK_USER_ID: int = 0
BANK_INITIAL_DEBT: int = 100_000_000
AUTO_PAYMENT_CAP: int = 69_452


def clamp_int64(value: int) -> int:
    return max(SQLITE_MIN_INT, min(SQLITE_MAX_INT, value))
