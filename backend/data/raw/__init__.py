"""
Data Package
Data storage and management
"""

import os

# Data directories
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_DATA_DIR = os.path.join(DATA_DIR, "raw")
PROCESSED_DATA_DIR = os.path.join(DATA_DIR, "processed")
MODELS_STORAGE_DIR = os.path.join(DATA_DIR, "models_storage")

# Ensure directories exist
for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, MODELS_STORAGE_DIR]:
    os.makedirs(directory, exist_ok=True)