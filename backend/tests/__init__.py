"""
Tests Package
Unit and integration tests
"""

import os
import sys

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Test configuration
TEST_CONFIG = {
    "test_code": """
def hello_world():
    print("Hello, World!")
    return True
""",
    "test_error_code": """
def broken_function()
    print("Missing colon")
""",
    "test_languages": ["python", "javascript", "java"]
}