import os
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://banking_test:banking_test_password@localhost:5433/banking_test",
)
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-at-least-32-characters")
os.environ.setdefault("SEED_DEMO_DATA", "false")
