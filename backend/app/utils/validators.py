import re
from typing import Dict, List, Optional, Any
import ast
import json

class CodeValidator:
    """Validate code and inputs"""
    
    @staticmethod
    def validate_code(code: str, language: str = "python") -> Dict:
        """Validate if code is syntactically correct"""
        result = {
            "is_valid": False,
            "errors": [],
            "warnings": [],
            "language": language
        }
        
        if not code or not code.strip():
            result["errors"].append("Code is empty")
            return result
        
        if language == "python":
            return CodeValidator._validate_python(code, result)
        elif language == "javascript":
            return CodeValidator._validate_javascript(code, result)
        else:
            result["warnings"].append(f"Validation for {language} is limited")
            result["is_valid"] = True
            return result
    
    @staticmethod
    def _validate_python(code: str, result: Dict) -> Dict:
        """Validate Python code"""
        try:
            ast.parse(code)
            result["is_valid"] = True
        except SyntaxError as e:
            result["is_valid"] = False
            result["errors"].append({
                "line": e.lineno,
                "column": e.offset,
                "message": str(e.msg),
                "text": e.text.strip() if e.text else ""
            })
        
        # Additional checks
        lines = code.split('\n')
        
        # Check for common issues
        for i, line in enumerate(lines, 1):
            # Check for mixed tabs and spaces
            if '\t' in line and '    ' in line:
                result["warnings"].append({
                    "line": i,
                    "message": "Mixed tabs and spaces"
                })
            
            # Check for trailing whitespace
            if line.rstrip() != line:
                result["warnings"].append({
                    "line": i,
                    "message": "Trailing whitespace"
                })
            
            # Check line length
            if len(line) > 100:
                result["warnings"].append({
                    "line": i,
                    "message": f"Line too long ({len(line)} characters)"
                })
        
        return result
    
    @staticmethod
    def _validate_javascript(code: str, result: Dict) -> Dict:
        """Validate JavaScript code (basic checks)"""
        # Check for balanced brackets
        brackets = {'(': ')', '[': ']', '{': '}'}
        stack = []
        
        for i, char in enumerate(code):
            if char in brackets:
                stack.append((char, i))
            elif char in brackets.values():
                if not stack:
                    result["errors"].append({
                        "line": code[:i].count('\n') + 1,
                        "message": f"Unmatched closing bracket: {char}"
                    })
                else:
                    opening, pos = stack.pop()
                    if brackets[opening] != char:
                        result["errors"].append({
                            "line": code[:i].count('\n') + 1,
                            "message": f"Mismatched brackets: {opening} and {char}"
                        })
        
        if not result["errors"]:
            result["is_valid"] = True
        
        return result
    
    @staticmethod
    def validate_input(user_input: str) -> Dict:
        """Validate user input for safety"""
        result = {
            "is_valid": True,
            "sanitized": user_input,
            "warnings": []
        }
        
        # Check for SQL injection patterns
        sql_patterns = [
            r'\bDROP\b', r'\bDELETE\b', r'\bINSERT\b',
            r'\bUPDATE\b', r'\bSELECT\b.*\bFROM\b',
            r'--', r'/\*', r'\*/'
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, user_input, re.IGNORECASE):
                result["warnings"].append("Potential SQL injection detected")
                break
        
        # Check for script injection
        if re.search(r'<script|javascript:', user_input, re.IGNORECASE):
            result["warnings"].append("Potential script injection detected")
        
        # Sanitize input
        sanitized = CodeValidator.sanitize_input(user_input)
        result["sanitized"] = sanitized
        
        return result
    
    @staticmethod
    def sanitize_input(text: str) -> str:
        """Sanitize user input"""
        # Remove dangerous characters
        text = re.sub(r'[<>&\"\']', '', text)
        
        # Limit length
        if len(text) > 5000:
            text = text[:5000]
        
        return text.strip()
    
    @staticmethod
    def validate_api_request(data: Dict, required_fields: List[str]) -> Dict:
        """Validate API request data"""
        result = {
            "is_valid": True,
            "errors": [],
            "missing_fields": [],
            "invalid_fields": []
        }
        
        # Check required fields
        for field in required_fields:
            if field not in data:
                result["missing_fields"].append(field)
                result["is_valid"] = False
        
        # Validate field types
        if "code" in data:
            if not isinstance(data["code"], str):
                result["invalid_fields"].append("code must be a string")
                result["is_valid"] = False
            elif len(data["code"]) > 10000:
                result["invalid_fields"].append("code exceeds maximum length")
                result["is_valid"] = False
        
        if "language" in data:
            valid_languages = ["python", "javascript", "java", "cpp", "ruby", "go"]
            if data["language"] not in valid_languages:
                result["invalid_fields"].append(f"unsupported language: {data['language']}")
                result["is_valid"] = False
        
        if "level" in data:
            valid_levels = ["beginner", "intermediate", "advanced"]
            if data["level"] not in valid_levels:
                result["invalid_fields"].append(f"invalid level: {data['level']}")
                result["is_valid"] = False
        
        return result