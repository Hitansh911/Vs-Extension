import ast
import sys
import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

class ErrorSeverity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    HINT = "hint"

@dataclass
class CodeError:
    line: int
    column: int
    message: str
    severity: ErrorSeverity
    error_type: str
    fix_suggestion: str
    code_snippet: str
    is_correct: bool = False

class ErrorDetector:
    """Detect and analyze errors in code"""
    
    def __init__(self):
        self.error_patterns = self._load_error_patterns()
        self.common_mistakes = self._load_common_mistakes()
    
    def detect_errors(self, code: str, language: str = "python") -> List[Dict]:
        """Main method to detect all types of errors"""
        errors = []
        
        if language == "python":
            # Syntax errors
            syntax_errors = self._check_syntax(code)
            errors.extend(syntax_errors)
            
            # Runtime error patterns
            runtime_errors = self._check_runtime_patterns(code)
            errors.extend(runtime_errors)
            
            # Logic errors
            logic_errors = self._check_logic_errors(code)
            errors.extend(logic_errors)
            
            # Common mistakes
            common_errors = self._check_common_mistakes(code)
            errors.extend(common_errors)
        
        # Mark correct lines
        errors = self._mark_correct_lines(code, errors)
        
        return [self._error_to_dict(error) for error in errors]
    
    def _check_syntax(self, code: str) -> List[CodeError]:
        """Check for Python syntax errors"""
        errors = []
        
        try:
            ast.parse(code)
        except SyntaxError as e:
            error = CodeError(
                line=e.lineno or 1,
                column=e.offset or 1,
                message=f"Syntax Error: {e.msg}",
                severity=ErrorSeverity.ERROR,
                error_type="syntax_error",
                fix_suggestion=self._suggest_syntax_fix(code, e),
                code_snippet=self._get_code_snippet(code, e.lineno or 1)
            )
            errors.append(error)
        
        return errors
    
    def _check_runtime_patterns(self, code: str) -> List[CodeError]:
        """Check for potential runtime errors"""
        errors = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check for division by zero
            if '/ 0' in line or '/0' in line:
                errors.append(CodeError(
                    line=i,
                    column=line.index('/'),
                    message="Potential division by zero",
                    severity=ErrorSeverity.WARNING,
                    error_type="runtime_error",
                    fix_suggestion="Add a check for zero before division",
                    code_snippet=line
                ))
            
            # Check for undefined variables
            if ' = ' in line:
                var_name = line.split(' = ')[0].strip()
                if var_name not in code:
                    errors.append(CodeError(
                        line=i,
                        column=0,
                        message=f"Variable '{var_name}' might be undefined",
                        severity=ErrorSeverity.WARNING,
                        error_type="runtime_error",
                        fix_suggestion=f"Ensure '{var_name}' is defined before use",
                        code_snippet=line
                    ))
            
            # Check for infinite loop patterns
            if 'while True:' in line and 'break' not in code:
                errors.append(CodeError(
                    line=i,
                    column=0,
                    message="Potential infinite loop",
                    severity=ErrorSeverity.WARNING,
                    error_type="logic_error",
                    fix_suggestion="Add a break condition or use a count limit",
                    code_snippet=line
                ))
        
        return errors
    
    def _check_logic_errors(self, code: str) -> List[CodeError]:
        """Check for common logic errors"""
        errors = []
        lines = code.split('\n')
        indent_levels = self._get_indent_levels(lines)
        
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            # Check for empty except blocks
            if stripped == 'except:' or stripped == 'except Exception:':
                next_lines = lines[i:i+2]
                if any('pass' in nl.strip() for nl in next_lines):
                    errors.append(CodeError(
                        line=i,
                        column=0,
                        message="Empty except block with 'pass'",
                        severity=ErrorSeverity.WARNING,
                        error_type="logic_error",
                        fix_suggestion="Add proper error handling or logging",
                        code_snippet=line
                    ))
            
            # Check for unused variables
            if ' = ' in stripped and not stripped.startswith('#'):
                var_name = stripped.split(' = ')[0].strip()
                if var_name not in ' '.join(lines[i:]):
                    errors.append(CodeError(
                        line=i,
                        column=0,
                        message=f"Variable '{var_name}' might be unused",
                        severity=ErrorSeverity.HINT,
                        error_type="logic_error",
                        fix_suggestion=f"Remove unused variable or use it in code",
                        code_snippet=line
                    ))
        
        return errors
    
    def _check_common_mistakes(self, code: str) -> List[CodeError]:
        """Check for common programming mistakes"""
        errors = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check for missing colons
            if re.match(r'^\s*(if|elif|else|for|while|def|class)\s+.*[^:]$', line):
                errors.append(CodeError(
                    line=i,
                    column=len(line),
                    message="Missing colon at end of statement",
                    severity=ErrorSeverity.ERROR,
                    error_type="syntax_error",
                    fix_suggestion=f"Add ':' at the end of line {i}",
                    code_snippet=line
                ))
            
            # Check for assignment in if statement
            if 'if ' in line and ' = ' in line and ' == ' not in line:
                if not line.strip().startswith('#'):
                    errors.append(CodeError(
                        line=i,
                        column=line.index('='),
                        message="Possible assignment in condition (use == for comparison)",
                        severity=ErrorSeverity.WARNING,
                        error_type="logic_error",
                        fix_suggestion="Use '==' for comparison instead of '='",
                        code_snippet=line
                    ))
            
            # Check for incorrect string concatenation
            if '+' in line and ('str(' in line or 'int(' in line):
                errors.append(CodeError(
                    line=i,
                    column=0,
                    message="Possible type error in concatenation",
                    severity=ErrorSeverity.WARNING,
                    error_type="type_error",
                    fix_suggestion="Use f-strings or explicit type conversion",
                    code_snippet=line
                ))
        
        return errors
    
    def _mark_correct_lines(self, code: str, errors: List[CodeError]) -> List[CodeError]:
        """Mark lines that are correct"""
        lines = code.split('\n')
        error_lines = {error.line for error in errors}
        
        correct_errors = []
        for i, line in enumerate(lines, 1):
            if i not in error_lines and line.strip():
                correct_errors.append(CodeError(
                    line=i,
                    column=0,
                    message="This line appears correct",
                    severity=ErrorSeverity.INFO,
                    error_type="no_error",
                    fix_suggestion="",
                    code_snippet=line,
                    is_correct=True
                ))
        
        return errors + correct_errors
    
    def _get_code_snippet(self, code: str, line_num: int, context: int = 2) -> str:
        """Get code snippet around error line for context"""
        lines = code.split('\n')
        start = max(0, line_num - context - 1)
        end = min(len(lines), line_num + context)
        
        snippet_lines = []
        for i in range(start, end):
            prefix = ">>> " if i == line_num - 1 else "    "
            snippet_lines.append(f"{prefix}Line {i+1}: {lines[i]}")
        
        return '\n'.join(snippet_lines)
    
    def _suggest_syntax_fix(self, code: str, error: SyntaxError) -> str:
        """Suggest fixes for syntax errors"""
        suggestions = {
            'invalid syntax': "Check for missing colons, parentheses, or brackets",
            'unexpected EOF': "Add missing closing parenthesis or bracket",
            'invalid character': "Remove special characters or check encoding",
            'expected an indented block': "Add proper indentation after the statement",
        }
        
        for pattern, suggestion in suggestions.items():
            if pattern in str(error.msg).lower():
                return suggestion
        
        return "Review the syntax at the indicated line"
    
    def _get_indent_levels(self, lines: List[str]) -> Dict[int, int]:
        """Get indentation levels for each line"""
        indent_levels = {}
        for i, line in enumerate(lines, 1):
            if line.strip():
                indent_levels[i] = len(line) - len(line.lstrip())
        return indent_levels
    
    def _error_to_dict(self, error: CodeError) -> Dict:
        """Convert CodeError to dictionary"""
        return {
            "line": error.line,
            "column": error.column,
            "message": error.message,
            "severity": error.severity.value,
            "error_type": error.error_type,
            "fix_suggestion": error.fix_suggestion,
            "code_snippet": error.code_snippet,
            "is_correct": error.is_correct
        }
    
    def _load_error_patterns(self) -> Dict:
        """Load common error patterns"""
        return {
            "syntax": [
                r"SyntaxError:",
                r"IndentationError:",
                r"TabError:",
            ],
            "runtime": [
                r"NameError:",
                r"TypeError:",
                r"ValueError:",
                r"ZeroDivisionError:",
                r"IndexError:",
                r"KeyError:",
            ],
            "logic": [
                r"infinite loop",
                r"unreachable code",
                r"dead code",
            ]
        }
    
    def _load_common_mistakes(self) -> Dict:
        """Load common programming mistakes"""
        return {
            "python": {
                "missing_colon": {
                    "pattern": r'^\s*(if|elif|else|for|while|def|class)\s+.*[^:]$',
                    "fix": "Add ':' at the end of the line"
                },
                "assignment_in_condition": {
                    "pattern": r'if\s+\w+\s*=\s*[^=]',
                    "fix": "Use '==' for comparison instead of '='"
                },
                "mutable_default_args": {
                    "pattern": r'def\s+\w+\(.*=\[\]',
                    "fix": "Use None as default and initialize inside function"
                }
            }
        }