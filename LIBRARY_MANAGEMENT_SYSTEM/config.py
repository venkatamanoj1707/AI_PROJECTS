"""Application configuration for the Library Management System."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "local-demo-key-change-before-deployment")
    DATABASE = os.environ.get("LIBRARY_DATABASE", str(BASE_DIR / "instance" / "library.db"))
    SEED_DEMO_DATA = True
    TESTING = False
