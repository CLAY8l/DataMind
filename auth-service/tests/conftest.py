import os

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault(
    "JWT_SECRET", "test-secret-that-is-long-enough-for-unit-tests-only"
)
