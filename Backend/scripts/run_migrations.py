"""Run all database migrations manually (normally runs automatically on startup)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from db import init_metadata_schema

if __name__ == "__main__":
    print("Running migrations...")
    init_metadata_schema()
    print("Done.")
