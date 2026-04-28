from typing import Dict, List, Optional, Any
import traceback
import sys
import logging
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class ErrorCategory(Enum):
    SYNTAX = "syntax"
    RUNTIME = "runtime"
    LOGIC = "logic"
    TYPE = "type"
    IMPORT = "import"
    MEMORY = "memory"
    NETWORK = "network"
    UNKNOWN = "unknown"

@dataclass
class ProcessedError:
    category: ErrorCategory
    message: str
    line: Optional[int]
    suggestion: str
    severity: str
    original_error: Optional[Exception]

class ErrorHandler:
    """Handle and process various types of code errors"""
    
    def __init__(self):
        self.error_patterns = self._load_error_patterns()
    
    def analyze_error(self, 
                     error: Exception, 
                     code: str = "", 
                     language: str = "python") -> Dict:
        """Analyze an error and provide detailed feedback"""
        
        processed_error = self._process_error(error, code)
        
        return {
            "error_type": processed_error.category.value,
            "message": processed_error.message,
            "line": processed_error.line,
            "suggestion": processed_error.suggestion,
            "severity": processed_error.severity,
            "traceback": traceback.format_exc() if processed_error.severity == "error" else "",
            "context": self._get_error_context(code, processed_error.line) if code else "",
            "fix_example": self._generate_fix_example(processed_error)
        }
    
    def _process_error(self, error: Exception, code: str) -> ProcessedError:
        """Process and categorize an error"""
        
        error_type = type(error).__name__
        error_msg = str(error)
        
        # Python-specific errors
        if isinstance(error, SyntaxError):
            return ProcessedError(
                category=ErrorCategory.SYNTAX,
                message=f"Syntax Error: {error_msg}",
                line=error.lineno if hasattr(error, 'lineno') else None,
                suggestion=self._syntax_error_suggestion(error),
                severity="error",
                original_error=error
            )
        
        elif isinstance(error, IndentationError):
            return ProcessedError(
                category=ErrorCategory.SYNTAX,
                message=f"Indentation Error: {error_msg}",
                line=error.lineno if hasattr(error, 'lineno') else None,
                suggestion="Check your indentation. Python uses consistent indentation to define code blocks.",
                severity="error",
                original_error=error
            )
        
        elif isinstance(error, NameError):
            var_name = self._extract_variable_name(error_msg)
            return ProcessedError(
                category=ErrorCategory.RUNTIME,
                message=f"Name not defined: {var_name}",
                line=self._find_variable_line(code, var_name) if code else None,
                suggestion=f"The variable or function '{var_name}' is used before being defined. "
                          f"Make sure it's declared before use or check for typos.",
                severity="error",
                original_error=error
            )
        
        elif isinstance(error, TypeError):
            return ProcessedError(
                category=ErrorCategory.TYPE,
                message=f"Type Error: {error_msg}",
                line=None,
                suggestion="Check that you're using the correct data types. "
                          "You might be trying to perform an operation on incompatible types.",
                severity="error",
                original_error=error
            )
        
        elif isinstance(error, ValueError):
            return ProcessedError(
                category=ErrorCategory.TYPE,
                message=f"Value Error: {error_msg}",
                line=None,
                suggestion="The value you're using isn't appropriate for this operation. "
                          "Check the expected format or range of values.",
                severity="error",
                original_error=error
            )
        
        elif isinstance(error, IndexError):
            return ProcessedError(
                category=ErrorCategory.LOGIC,
                message=f"Index out of range: {error_msg}",
                line=None,
                suggestion="You're trying to access an index that doesn't exist. "
                          "Remember that list indices start at 0 and go to length-1.",
                severity="error",
                original_error=error
            )
        
        elif isinstance(error, KeyError):
            key = self._extract_key_name(error_msg)
            return ProcessedError(
                category=ErrorCategory.LOGIC,
                message=f"Key not found: {key}",
                line=None,
                suggestion=f"The key '{key}' doesn't exist in the dictionary. "
                          f"Check if the key is spelled correctly or use .get() for safe access.",
                severity="error",
                original_error=error
            )
        
        elif isinstance(error, ImportError) or isinstance(error, ModuleNotFoundError):
            module = self._extract_module_name(error_msg)
            return ProcessedError(
                category=ErrorCategory.IMPORT,
                message=f"Import Error: {module}",
                line=None,
                suggestion=f"The module '{module}' couldn't be imported. "
                          f"Make sure it's installed (pip install {module}) or check the spelling.",
                severity="error",
                original_error=error
            )
        
        elif isinstance(error, MemoryError):
            return ProcessedError(
                category=ErrorCategory.MEMORY,
                message="Out of memory",
                line=None,
                suggestion="Your program ran out of memory. "
                          "Try processing data in smaller chunks or optimizing memory usage.",
                severity="critical",
                original_error=error
            )
        
        else:
            return ProcessedError(
                category=ErrorCategory.UNKNOWN,
                message=f"{error_type}: {error_msg}",
                line=None,
                suggestion="An unexpected error occurred. Check the error message for details.",
                severity="error",
                original_error=error
            )
    
    def _syntax_error_suggestion(self, error: SyntaxError) -> str:
        """Generate suggestion for syntax errors"""
        msg = str(error.msg).lower()
        
        if 'invalid syntax' in msg:
            return ("Check for missing colons (:), parentheses, or brackets. "
                   "Also check for incorrect indentation or misplaced keywords.")
        elif 'eof' in msg or 'unexpected eof' in msg:
            return ("Your code ended unexpectedly. You might be missing a closing "
                   "parenthesis, bracket, or quote.")
        elif 'indentation' in msg:
            return ("Fix the indentation. Use consistent spaces (usually 4) and "
                   "don't mix tabs and spaces.")
        elif 'can\'t assign' in msg:
            return ("You can't assign a value here. Check if you're trying to "
                   "assign to a literal or function call.")
        else:
            return "Review the syntax at the indicated line. Ensure all brackets and parentheses are properly closed."
    
    def _get_error_context(self, code: str, line: Optional[int], context_lines: int = 3) -> str:
        """Get surrounding code context for an error"""
        if not code or line is None:
            return ""
        
        lines = code.split('\n')
        if line > len(lines):
            return ""
        
        start = max(0, line - context_lines - 1)
        end = min(len(lines), line + context_lines)
        
        context = []
        for i in range(start, end):
            prefix = ">>> " if i == line - 1 else "    "
            context.append(f"{prefix}Line {i+1}: {lines[i]}")
        
        return '\n'.join(context)
    
    def _generate_fix_example(self, error: ProcessedError) -> Optional[str]:
        """Generate example of how to fix the error"""
        
        examples = {
            ErrorCategory.SYNTAX: (
                "# Example of correct syntax:\n"
                "def greet(name):  # Note the colon\n"
                "    print(f'Hello, {name}')  # Proper indentation"
            ),
            ErrorCategory.TYPE: (
                "# Example of type checking:\n"
                "age = '25'\n"
                "age = int(age)  # Convert to correct type\n"
                "print(age + 5)  # Now this works"
            ),
            ErrorCategory.IMPORT: (
                "# Example of proper import:\n"
                "try:\n"
                "    import numpy as np\n"
                "except ImportError:\n"
                "    print('Please install numpy: pip install numpy')"
            )
        }
        
        return examples.get(error.category)
    
    def _extract_variable_name(self, error_msg: str) -> str:
        """Extract variable name from error message"""
        import re
        match = re.search(r"name '(\w+)' is not defined", error_msg)
        return match.group(1) if match else "unknown"
    
    def _extract_key_name(self, error_msg: str) -> str:
        """Extract key name from KeyError message"""
        import re
        match = re.search(r"KeyError: '?(\w+)'?", error_msg)
        return match.group(1) if match else "unknown"
    
    def _extract_module_name(self, error_msg: str) -> str:
        """Extract module name from import error"""
        import re
        match = re.search(r"No module named '(\w+)'", error_msg)
        return match.group(1) if match else "unknown"
    
    def _find_variable_line(self, code: str, var_name: str) -> Optional[int]:
        """Find the first usage line of a variable"""
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            if var_name in line:
                return i
        return None
    
    def _load_error_patterns(self) -> Dict:
        """Load common error patterns and their explanations"""
        return {
            "python": {
                "IndexError: list index out of range": {
                    "explanation": "You're trying to access a list element that doesn't exist.",
                    "common_cause": "Using an index that's too large or forgetting that indices start at 0.",
                    "example": "my_list = [1, 2, 3]\n# my_list[3]  # Error! Valid indices are 0, 1, 2"
                },
                "KeyError": {
                    "explanation": "You're trying to access a dictionary key that doesn't exist.",
                    "common_cause": "Misspelled key name or assuming a key exists.",
                    "example": "my_dict = {'name': 'Alice'}\n# my_dict['age']  # Error! Use .get('age') for safe access"
                },
                "AttributeError": {
                    "explanation": "You're trying to use an attribute or method that doesn't exist.",
                    "common_cause": "Typo in method name or using wrong object type.",
                    "example": "text = 'hello'\n# text.append('!')  # Error! Strings don't have append()"
                }
            }
        }