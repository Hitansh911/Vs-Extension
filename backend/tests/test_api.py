import pytest
from fastapi.testclient import TestClient
from app.main import app
import json

client = TestClient(app)

def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_analyze_code():
    """Test code analysis endpoint"""
    request_data = {
        "code": "def hello():\n    print('Hello World')\n\nhello()",
        "language": "python"
    }
    
    response = client.post("/api/v1/analyze", json=request_data)
    assert response.status_code == 200
    
    data = response.json()
    assert "errors" in data
    assert "explanation" in data
    assert "suggestions" in data

def test_explain_code():
    """Test code explanation endpoint"""
    request_data = {
        "code": "x = 5\ny = 10\nprint(x + y)",
        "language": "python"
    }
    
    response = client.post("/api/v1/explain", json=request_data)
    assert response.status_code == 200

def test_detect_errors_syntax_error():
    """Test error detection with syntax error"""
    request_data = {
        "code": "def hello()\n    print('Hello World')",  # Missing colon
        "language": "python"
    }
    
    response = client.post("/api/v1/detect-errors", json=request_data)
    assert response.status_code == 200
    # Should detect missing colon

def test_detect_errors_correct_code():
    """Test error detection with correct code"""
    request_data = {
        "code": "def hello():\n    print('Hello World')\n    return True",
        "language": "python"
    }
    
    response = client.post("/api/v1/detect-errors", json=request_data)
    assert response.status_code == 200

def test_empty_code():
    """Test with empty code"""
    request_data = {
        "code": "",
        "language": "python"
    }
    
    response = client.post("/api/v1/analyze", json=request_data)
    assert response.status_code in [200, 400, 422]  # Accept various valid responses

def test_invalid_language():
    """Test with unsupported language"""
    request_data = {
        "code": "some code",
        "language": "brainfuck"
    }
    
    response = client.post("/api/v1/analyze", json=request_data)
    assert response.status_code in [200, 400, 422]

def test_suggest_code():
    """Test code suggestion endpoint"""
    request_data = {
        "code": "def calculate_sum(numbers):\n    total = 0\n    for num in numbers:\n        total += num",
        "language": "python"
    }
    
    response = client.post("/api/v1/suggest", json=request_data)
    assert response.status_code == 200

def test_add_comments():
    """Test comment generation endpoint"""
    request_data = {
        "code": "def fibonacci(n):\n    if n <= 1:\n        return n\n    return fibonacci(n-1) + fibonacci(n-2)",
        "language": "python"
    }
    
    response = client.post("/api/v1/comment", json=request_data)
    assert response.status_code == 200

@pytest.mark.parametrize("code,language", [
    ("print('hello')", "python"),
    ("console.log('hello');", "javascript"),
    ("public class Main {}", "java"),
])
def test_multiple_languages(code, language):
    """Test with different programming languages"""
    request_data = {
        "code": code,
        "language": language
    }
    
    response = client.post("/api/v1/analyze", json=request_data)
    assert response.status_code == 200

def test_large_code_input():
    """Test with large code input"""
    large_code = "\n".join([f"print({i})" for i in range(1000)])
    
    request_data = {
        "code": large_code,
        "language": "python"
    }
    
    response = client.post("/api/v1/analyze", json=request_data)
    assert response.status_code == 200