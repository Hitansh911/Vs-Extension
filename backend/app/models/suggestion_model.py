from typing import List, Dict, Optional
import re

class SuggestionModel:
    """Generate code improvements and suggestions"""
    
    def __init__(self):
        self.best_practices = self._load_best_practices()
        self.patterns = self._load_patterns()
    
    def suggest_improvements(self, code: str) -> List[Dict]:
        """Generate comprehensive code improvement suggestions"""
        suggestions = []
        
        # Performance improvements
        suggestions.extend(self._suggest_performance_improvements(code))
        
        # Readability improvements
        suggestions.extend(self._suggest_readability_improvements(code))
        
        # Best practices
        suggestions.extend(self._suggest_best_practices(code))
        
        # Security improvements
        suggestions.extend(self._suggest_security_improvements(code))
        
        # Code optimization
        suggestions.extend(self._suggest_optimizations(code))
        
        return suggestions
    
    def suggest_fix(self, error: Dict, code: str) -> Dict:
        """Suggest fix for a specific error"""
        fix = {
            "original": code,
            "fixed": code,
            "explanation": "",
            "changes": []
        }
        
        error_type = error.get("error_type", "")
        
        if "missing_colon" in error_type:
            fix = self._fix_missing_colon(code, error)
        elif "indentation" in error_type:
            fix = self._fix_indentation(code, error)
        elif "undefined_variable" in error_type:
            fix = self._fix_undefined_variable(code, error)
        
        return fix
    
    def add_comments(self, code: str) -> str:
        """Add explanatory comments to code"""
        lines = code.split('\n')
        commented_lines = []
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            
            if not stripped:
                commented_lines.append(line)
                continue
            
            # Add comment for function definitions
            if stripped.startswith('def '):
                func_name = stripped.split('def ')[1].split('(')[0]
                params = self._extract_params(stripped)
                
                comment = f"# Function: {func_name}"
                if params:
                    comment += f"\n# Parameters: {', '.join(params)}"
                comment += f"\n# Returns: {self._infer_return_type(func_name, lines[i:])}"
                
                commented_lines.append(comment)
            
            # Add comment for classes
            elif stripped.startswith('class '):
                class_name = stripped.split('class ')[1].split(':')[0].split('(')[0]
                commented_lines.append(f"# Class: {class_name}")
                commented_lines.append(f"# Purpose: {self._infer_class_purpose(class_name, lines[i:])}")
            
            # Add comment for complex operations
            elif len(stripped) > 80 or stripped.count('(') > 2:
                commented_lines.append(f"# Complex operation: {self._explain_operation(stripped)}")
            
            commented_lines.append(line)
        
        return '\n'.join(commented_lines)
    
    def _suggest_performance_improvements(self, code: str) -> List[Dict]:
        """Suggest performance improvements"""
        suggestions = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check for inefficient string concatenation
            if re.search(r'\w+\s*=\s*\w+\s*\+\s*\w+', line):
                if 'for ' in ' '.join(lines[max(0,i-3):i]):
                    suggestions.append({
                        "line": i,
                        "type": "performance",
                        "severity": "medium",
                        "issue": "String concatenation in loop",
                        "suggestion": "Use ''.join() or StringIO for better performance",
                        "code_change": self._optimize_string_concat(line)
                    })
            
            # Check for repeated function calls
            if line.count('len(') > 1:
                suggestions.append({
                    "line": i,
                    "type": "performance",
                    "severity": "low", 
                    "issue": "Multiple len() calls",
                    "suggestion": "Store len() result in a variable",
                    "code_change": self._optimize_len_calls(line)
                })
        
        return suggestions
    
    def _suggest_readability_improvements(self, code: str) -> List[Dict]:
        """Suggest readability improvements"""
        suggestions = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check for long lines
            if len(line) > 79:
                suggestions.append({
                    "line": i,
                    "type": "readability",
                    "severity": "low",
                    "issue": f"Line too long ({len(line)} characters)",
                    "suggestion": "Break into multiple lines for better readability",
                    "code_change": self._break_long_line(line)
                })
            
            # Check for unclear variable names
            if ' = ' in line:
                var_name = line.split(' = ')[0].strip()
                if len(var_name) <= 2 and var_name not in ['i', 'j', 'k', 'x', 'y', 'z']:
                    suggestions.append({
                        "line": i,
                        "type": "readability",
                        "severity": "low",
                        "issue": f"Unclear variable name '{var_name}'",
                        "suggestion": "Use more descriptive variable names",
                        "code_change": None
                    })
        
        return suggestions
    
    def _suggest_best_practices(self, code: str) -> List[Dict]:
        """Suggest best practices"""
        suggestions = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check for missing docstring
            if i == 1 and line.strip().startswith('def ') or line.strip().startswith('class '):
                next_lines = lines[i:i+3]
                if not any('"""' in nl or "'''" in nl for nl in next_lines):
                    suggestions.append({
                        "line": i,
                        "type": "best_practice",
                        "severity": "medium",
                        "issue": "Missing docstring",
                        "suggestion": "Add a docstring to document function/class purpose",
                        "code_change": self._generate_docstring(line, lines[i:])
                    })
            
            # Check for bare except
            if line.strip() == 'except:' or line.strip() == 'except Exception:':
                suggestions.append({
                    "line": i,
                    "type": "best_practice",
                    "severity": "high",
                    "issue": "Bare except clause",
                    "suggestion": "Catch specific exceptions instead of general Exception",
                    "code_change": "# except SpecificException as e:"
                })
            
            # Check for mutable default arguments
            if 'def ' in line and ('=[]' in line or '={}' in line):
                suggestions.append({
                    "line": i,
                    "type": "best_practice",
                    "severity": "high",
                    "issue": "Mutable default argument",
                    "suggestion": "Use None as default and initialize inside function",
                    "code_change": self._fix_mutable_default(line)
                })
        
        return suggestions
    
    def _suggest_security_improvements(self, code: str) -> List[Dict]:
        """Suggest security improvements"""
        suggestions = []
        
        # Check for hardcoded secrets
        if re.search(r'(password|secret|key|token)\s*=\s*[\'"]', code, re.IGNORECASE):
            suggestions.append({
                "line": 1,
                "type": "security",
                "severity": "critical",
                "issue": "Hardcoded secret detected",
                "suggestion": "Use environment variables or secure vault for secrets",
                "code_change": "import os\nPASSWORD = os.getenv('PASSWORD')"
            })
        
        # Check for SQL injection vulnerability
        if 'execute(' in code and ('f"' in code or "f'" in code or '.format(' in code):
            suggestions.append({
                "line": 1,
                "type": "security",
                "severity": "critical",
                "issue": "Potential SQL injection vulnerability",
                "suggestion": "Use parameterized queries instead of string formatting",
                "code_change": "cursor.execute(query, (param1, param2))"
            })
        
        return suggestions
    
    def _suggest_optimizations(self, code: str) -> List[Dict]:
        """Suggest code optimizations"""
        suggestions = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Check for inefficient list operations
            if '.append(' in line and 'for ' in ' '.join(lines[max(0,i-3):i]):
                suggestions.append({
                    "line": i,
                    "type": "optimization",
                    "severity": "medium",
                    "issue": "Append in loop",
                    "suggestion": "Use list comprehension for better performance",
                    "code_change": self._convert_to_list_comprehension(lines[max(0,i-3):i+1])
                })
            
            # Check for redundant else
            if line.strip() == 'else:' and i > 0:
                prev_line = lines[i-2] if i > 1 else ""
                if 'return' in prev_line or 'break' in prev_line or 'continue' in prev_line:
                    suggestions.append({
                        "line": i,
                        "type": "optimization",
                        "severity": "low",
                        "issue": "Redundant else after return/break/continue",
                        "suggestion": "Remove unnecessary else clause",
                        "code_change": None
                    })
        
        return suggestions
    
    def _fix_missing_colon(self, code: str, error: Dict) -> Dict:
        """Fix missing colon error"""
        line_num = error.get("line", 1) - 1
        lines = code.split('\n')
        lines[line_num] = lines[line_num].rstrip() + ':'
        fixed_code = '\n'.join(lines)
        
        return {
            "original": code,
            "fixed": fixed_code,
            "explanation": "Added missing colon at end of statement",
            "changes": [{"line": line_num + 1, "change": "Added ':' at end of line"}]
        }
    
    def _fix_indentation(self, code: str, error: Dict) -> Dict:
        """Fix indentation error"""
        # Implementation for indentation fix
        return {
            "original": code,
            "fixed": code,
            "explanation": "Fixed indentation",
            "changes": []
        }
    
    def _fix_undefined_variable(self, code: str, error: Dict) -> Dict:
        """Fix undefined variable error"""
        var_name = error.get("message", "").split("'")[1]
        suggestion = f"# Define {var_name} before use\n{var_name} = None  # Add appropriate initial value"
        
        return {
            "original": code,
            "fixed": suggestion + '\n' + code,
            "explanation": f"Added definition for undefined variable '{var_name}'",
            "changes": [{"line": 1, "change": f"Added definition for {var_name}"}]
        }
    
    def _extract_params(self, line: str) -> List[str]:
        """Extract parameters from function definition"""
        params = []
        if '(' in line and ')' in line:
            param_str = line.split('(')[1].split(')')[0]
            if param_str.strip():
                params = [p.strip() for p in param_str.split(',')]
        return params
    
    def _infer_return_type(self, func_name: str, lines: List[str]) -> str:
        """Infer return type from function body"""
        for line in lines:
            if 'return ' in line:
                value = line.split('return ')[1].strip()
                if value.isdigit():
                    return "int"
                elif value.startswith('"') or value.startswith("'"):
                    return "str"
                elif value.startswith('['):
                    return "list"
                elif value == 'True' or value == 'False':
                    return "bool"
        return "None or unknown"
    
    def _infer_class_purpose(self, class_name: str, lines: List[str]) -> str:
        """Infer the purpose of a class"""
        methods = [line.strip() for line in lines if 'def ' in line]
        if '__init__' in str(methods):
            return f"Data structure or object representing {class_name.lower()}"
        return f"Collection of related functions for {class_name.lower()}"
    
    def _explain_operation(self, line: str) -> str:
        """Explain a complex operation"""
        if ' = ' in line:
            var = line.split(' = ')[0].strip()
            operation = line.split(' = ')[1].strip()
            return f"Computes {operation[:50]} and stores in {var}"
        return "Performs complex operation"
    
    def _optimize_string_concat(self, line: str) -> str:
        """Optimize string concatenation"""
        if '+=' in line:
            var = line.split('+=')[0].strip()
            return f"# Consider using: {var}_parts.append(str_value)\n# Then: {var} = ''.join({var}_parts)"
        return line
    
    def _optimize_len_calls(self, line: str) -> str:
        """Optimize multiple len() calls"""
        var_match = re.search(r'len\((\w+)\)', line)
        if var_match:
            var_name = var_match.group(1)
            return f"# Optimization:\nlength = len({var_name})\n{line.replace(f'len({var_name})', 'length')}"
        return line
    
    def _break_long_line(self, line: str) -> str:
        """Break a long line into multiple lines"""
        if len(line) > 79:
            # Simple break at operators
            for op in [' + ', ' - ', ' * ', ' / ']:
                if op in line:
                    parts = line.split(op)
                    return op.join([parts[0]] + [f'\n    {p}' for p in parts[1:]])
        return line
    
    def _generate_docstring(self, line: str, following_lines: List[str]) -> str:
        """Generate a docstring for a function"""
        indent = len(line) - len(line.lstrip())
        spaces = ' ' * (indent + 4)
        
        docstring = f'{spaces}"""\n'
        docstring += f'{spaces}Function to {self._explain_single_line(line).lower()}\n'
        docstring += f'{spaces}\n'
        docstring += f'{spaces}Returns:\n'
        docstring += f'{spaces}    {self._infer_return_type("", following_lines)}\n'
        docstring += f'{spaces}"""'
        
        return docstring
    
    def _fix_mutable_default(self, line: str) -> str:
        """Fix mutable default argument"""
        param_match = re.search(r'(\w+)\s*=\s*(\[\]|\{\})', line)
        if param_match:
            param_name = param_match.group(1)
            default_value = param_match.group(2)
            indent = ' ' * (len(line) - len(line.lstrip()))
            
            fixed = line.replace(f'{param_name}={default_value}', f'{param_name}=None')
            fixed += f'\n{indent}    if {param_name} is None:\n'
            fixed += f'{indent}        {param_name} = {default_value}'
            
            return fixed
        return line
    
    def _convert_to_list_comprehension(self, loop_lines: List[str]) -> str:
        """Convert for loop with append to list comprehension"""
        if len(loop_lines) >= 2:
            for line in loop_lines:
                if '.append(' in line:
                    value = line.split('.append(')[1].rstrip(')')
                    loop_var = loop_lines[0].split('for ')[1].split(' in ')[0]
                    iterable = loop_lines[0].split(' in ')[1].rstrip(':')
                    result_var = loop_lines[0].split(' = ')[0].strip()
                    
                    return f"{result_var} = [{value} for {loop_var} in {iterable}]"
        return '\n'.join(loop_lines)
    
    def _load_best_practices(self) -> Dict:
        """Load best practices database"""
        return {
            "naming": ["snake_case for variables", "PascalCase for classes"],
            "functions": ["Single responsibility", "Max 50 lines"],
            "error_handling": ["Be specific", "Log errors"],
            "documentation": ["Docstrings", "Comments for complex logic"]
        }
    
    def _load_patterns(self) -> Dict:
        """Load code patterns for suggestions"""
        return {
            "performance": {
                "string_concat": r'\w+\s*\+=\s*\w+',
                "repeated_calls": r'(\w+)\([^)]*\).*\1\([^)]*\)'
            }
        }