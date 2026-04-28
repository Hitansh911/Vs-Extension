import ast
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import tokenize
import io

class Language(Enum):
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    CPP = "cpp"
    RUBY = "ruby"
    GO = "go"
    RUST = "rust"

@dataclass
class CodeBlock:
    type: str
    name: str
    start_line: int
    end_line: int
    content: str
    children: List['CodeBlock']
    metadata: Dict[str, Any]

@dataclass
class Variable:
    name: str
    type: str
    scope: str
    line_defined: int
    line_used: List[int]
    value: Optional[str] = None

class CodeParser:
    """Parse and analyze code structure for multiple languages"""
    
    def __init__(self, language: str = "python"):
        self.language = Language(language)
        self.parsers = {
            Language.PYTHON: self._parse_python,
            Language.JAVASCRIPT: self._parse_javascript,
            Language.TYPESCRIPT: self._parse_javascript,
            Language.JAVA: self._parse_java,
        }
    
    def parse_code(self, code: str) -> Dict:
        """Main method to parse code and return structured data"""
        parser = self.parsers.get(self.language, self._parse_generic)
        
        try:
            result = {
                "language": self.language.value,
                "structure": parser(code),
                "tokens": self._tokenize_code(code),
                "metrics": self._calculate_metrics(code),
                "symbols": self._extract_symbols(code),
                "dependencies": self._find_dependencies(code),
            }
            return result
        except Exception as e:
            return {
                "error": str(e),
                "language": self.language.value,
                "raw_code": code
            }
    
    def _parse_python(self, code: str) -> Dict:
        """Parse Python code using AST"""
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return {"error": f"Syntax error: {e.msg}", "line": e.lineno}
        
        structure = {
            "imports": [],
            "functions": [],
            "classes": [],
            "global_variables": [],
            "main_body": []
        }
        
        for node in ast.walk(tree):
            # Extract imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    structure["imports"].append({
                        "type": "import",
                        "module": alias.name,
                        "alias": alias.asname,
                        "line": node.lineno
                    })
            elif isinstance(node, ast.ImportFrom):
                structure["imports"].append({
                    "type": "from_import",
                    "module": node.module,
                    "names": [{"name": alias.name, "alias": alias.asname} 
                             for alias in node.names],
                    "line": node.lineno
                })
            
            # Extract functions
            elif isinstance(node, ast.FunctionDef):
                function_info = self._extract_function_info(node)
                structure["functions"].append(function_info)
            
            # Extract classes
            elif isinstance(node, ast.ClassDef):
                class_info = self._extract_class_info(node)
                structure["classes"].append(class_info)
        
        # Extract global variables
        structure["global_variables"] = self._extract_global_variables(tree)
        
        return structure
    
    def _extract_function_info(self, node: ast.FunctionDef) -> Dict:
        """Extract detailed function information"""
        params = []
        for arg in node.args.args:
            param_info = {
                "name": arg.arg,
                "annotation": self._get_annotation(arg.annotation),
                "line": arg.lineno
            }
            params.append(param_info)
        
        # Extract default values
        defaults = node.args.defaults
        default_values = []
        for default in defaults:
            if isinstance(default, ast.Constant):
                default_values.append(default.value)
            else:
                default_values.append(ast.dump(default))
        
        # Match defaults to parameters
        for i, default in enumerate(default_values):
            param_index = len(params) - len(default_values) + i
            if param_index >= 0:
                params[param_index]["default"] = default
        
        # Extract function body statistics
        body_stats = self._analyze_function_body(node.body)
        
        return {
            "name": node.name,
            "line": node.lineno,
            "end_line": node.end_lineno,
            "parameters": params,
            "return_type": self._get_annotation(node.returns),
            "decorators": [self._get_decorator_name(d) for d in node.decorator_list],
            "docstring": ast.get_docstring(node),
            "body_stats": body_stats,
            "is_async": isinstance(node, ast.AsyncFunctionDef)
        }
    
    def _extract_class_info(self, node: ast.ClassDef) -> Dict:
        """Extract detailed class information"""
        methods = []
        attributes = []
        
        for item in node.body:
            if isinstance(item, ast.FunctionDef):
                method_info = self._extract_function_info(item)
                method_info["is_method"] = True
                if item.name == "__init__":
                    method_info["is_constructor"] = True
                methods.append(method_info)
            elif isinstance(item, ast.Assign):
                for target in item.targets:
                    if isinstance(target, ast.Name):
                        attributes.append({
                            "name": target.id,
                            "line": item.lineno,
                            "type": self._infer_type(item.value)
                        })
        
        return {
            "name": node.name,
            "line": node.lineno,
            "end_line": node.end_lineno,
            "bases": [self._get_base_name(base) for base in node.bases],
            "methods": methods,
            "attributes": attributes,
            "docstring": ast.get_docstring(node),
            "decorators": [self._get_decorator_name(d) for d in node.decorator_list]
        }
    
    def _extract_global_variables(self, tree: ast.AST) -> List[Dict]:
        """Extract global variables from module level"""
        variables = []
        
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        variables.append({
                            "name": target.id,
                            "line": node.lineno,
                            "type": self._infer_type(node.value),
                            "value": self._get_value(node.value)
                        })
        
        return variables
    
    def _tokenize_code(self, code: str) -> List[Dict]:
        """Tokenize code into meaningful tokens"""
        tokens = []
        
        try:
            if self.language == Language.PYTHON:
                # Use Python's tokenize module
                for tok in tokenize.generate_tokens(io.StringIO(code).readline):
                    token_info = {
                        "type": tokenize.tok_name[tok.type],
                        "string": tok.string,
                        "start": tok.start,
                        "end": tok.end,
                        "line": tok.line.strip() if tok.line else ""
                    }
                    tokens.append(token_info)
            else:
                # Simple tokenization for other languages
                token_pattern = r'([a-zA-Z_]\w*)|([0-9]+)|(\"[^\"]*\")|(\'[^\']*\')|([+\-*/=<>!]+)|([()[\]{};,.:])'
                for match in re.finditer(token_pattern, code):
                    tokens.append({
                        "type": self._classify_token(match.group()),
                        "string": match.group(),
                        "position": match.start()
                    })
        except Exception as e:
            tokens.append({"error": str(e)})
        
        return tokens
    
    def _calculate_metrics(self, code: str) -> Dict:
        """Calculate code quality metrics"""
        lines = code.split('\n')
        non_empty_lines = [line for line in lines if line.strip()]
        
        metrics = {
            "total_lines": len(lines),
            "code_lines": len(non_empty_lines),
            "comment_lines": len([l for l in lines if l.strip().startswith('#')]),
            "blank_lines": len(lines) - len(non_empty_lines),
            "avg_line_length": sum(len(line) for line in lines) / max(len(lines), 1),
            "max_line_length": max((len(line) for line in lines), default=0),
            "functions_count": len(re.findall(r'\bdef\s+\w+', code)),
            "classes_count": len(re.findall(r'\bclass\s+\w+', code)),
            "complexity": self._calculate_cyclomatic_complexity(code)
        }
        
        return metrics
    
    def _calculate_cyclomatic_complexity(self, code: str) -> int:
        """Calculate cyclomatic complexity"""
        complexity = 1  # Base complexity
        
        # Decision points
        decision_keywords = [
            'if ', 'elif ', 'for ', 'while ',
            'and ', 'or ', 'except ', 'with ',
            'assert ', 'else:', 'finally:'
        ]
        
        for keyword in decision_keywords:
            complexity += code.count(keyword)
        
        return complexity
    
    def _extract_symbols(self, code: str) -> Dict[str, List[Variable]]:
        """Extract all symbols (variables, functions, classes) and their scopes"""
        symbols = {
            "global": [],
            "local": []
        }
        
        try:
            if self.language == Language.PYTHON:
                tree = ast.parse(code)
                
                for node in ast.walk(tree):
                    if isinstance(node, ast.Name):
                        scope = "global"
                        for parent in ast.walk(tree):
                            if isinstance(parent, (ast.FunctionDef, ast.ClassDef)):
                                if hasattr(parent, 'body') and node in ast.walk(parent):
                                    scope = "local"
                                    break
                        
                        symbols[scope].append(Variable(
                            name=node.id,
                            type="variable",
                            scope=scope,
                            line_defined=node.lineno if hasattr(node, 'lineno') else 0,
                            line_used=[node.lineno] if hasattr(node, 'lineno') else []
                        ))
        except:
            pass
        
        return symbols
    
    def _find_dependencies(self, code: str) -> Dict[str, List[str]]:
        """Find external dependencies"""
        dependencies = {
            "imports": [],
            "function_calls": [],
            "class_uses": []
        }
        
        if self.language == Language.PYTHON:
            try:
                tree = ast.parse(code)
                
                for node in ast.walk(tree):
                    if isinstance(node, (ast.Import, ast.ImportFrom)):
                        if isinstance(node, ast.Import):
                            for alias in node.names:
                                dependencies["imports"].append(alias.name)
                        else:
                            if node.module:
                                dependencies["imports"].append(node.module)
                    
                    elif isinstance(node, ast.Call):
                        if isinstance(node.func, ast.Name):
                            dependencies["function_calls"].append(node.func.id)
                        elif isinstance(node.func, ast.Attribute):
                            dependencies["function_calls"].append(
                                f"{ast.dump(node.func.value)}.{node.func.attr}"
                            )
            except:
                pass
        
        return dependencies
    
    def _analyze_function_body(self, body: List[ast.stmt]) -> Dict:
        """Analyze function body for statistics"""
        stats = {
            "total_statements": len(body),
            "has_return": False,
            "has_loops": False,
            "has_conditionals": False,
            "has_exception_handling": False,
            "max_nesting_depth": 0
        }
        
        for node in ast.walk(ast.Module(body=body, type_ignores=[])):
            if isinstance(node, ast.Return):
                stats["has_return"] = True
            elif isinstance(node, (ast.For, ast.While)):
                stats["has_loops"] = True
            elif isinstance(node, ast.If):
                stats["has_conditionals"] = True
            elif isinstance(node, ast.Try):
                stats["has_exception_handling"] = True
        
        # Calculate nesting depth
        stats["max_nesting_depth"] = self._calculate_nesting_depth(body)
        
        return stats
    
    def _calculate_nesting_depth(self, body: List[ast.stmt]) -> int:
        """Calculate maximum nesting depth in code"""
        max_depth = 0
        
        def get_depth(node, current_depth=0):
            nonlocal max_depth
            max_depth = max(max_depth, current_depth)
            
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
                    get_depth(child, current_depth + 1)
                else:
                    get_depth(child, current_depth)
        
        for statement in body:
            get_depth(statement)
        
        return max_depth
    
    def _get_annotation(self, node) -> Optional[str]:
        """Get type annotation as string"""
        if node is None:
            return None
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Constant):
            return str(node.value)
        elif isinstance(node, ast.Subscript):
            return ast.dump(node)
        return ast.dump(node)
    
    def _get_decorator_name(self, node) -> str:
        """Get decorator name as string"""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                return node.func.id
        return ast.dump(node)
    
    def _get_base_name(self, node) -> str:
        """Get base class name"""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{node.value.id}.{node.attr}" if isinstance(node.value, ast.Name) else ast.dump(node)
        return ast.dump(node)
    
    def _infer_type(self, node) -> str:
        """Infer the type of an AST node"""
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                return "str"
            elif isinstance(node.value, int):
                return "int"
            elif isinstance(node.value, float):
                return "float"
            elif isinstance(node.value, bool):
                return "bool"
            elif node.value is None:
                return "None"
        elif isinstance(node, ast.List):
            return "list"
        elif isinstance(node, ast.Dict):
            return "dict"
        elif isinstance(node, ast.Tuple):
            return "tuple"
        elif isinstance(node, ast.Set):
            return "set"
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                return node.func.id
        return "unknown"
    
    def _get_value(self, node) -> Optional[str]:
        """Get the value of a node as string"""
        if isinstance(node, ast.Constant):
            return str(node.value)
        elif isinstance(node, (ast.List, ast.Dict, ast.Tuple)):
            return ast.dump(node)
        return None
    
    def _classify_token(self, token: str) -> str:
        """Classify a token type"""
        if re.match(r'^[a-zA-Z_]\w*$', token):
            keywords = ['def', 'class', 'if', 'else', 'elif', 'for', 'while', 
                       'return', 'import', 'from', 'try', 'except', 'with', 'as']
            return "keyword" if token in keywords else "identifier"
        elif token.isdigit():
            return "number"
        elif token in ['+', '-', '*', '/', '=', '==', '!=', '<', '>', '<=', '>=']:
            return "operator"
        elif token in ['(', ')', '[', ']', '{', '}', ',', ':', '.', ';']:
            return "punctuation"
        elif token.startswith('"') or token.startswith("'"):
            return "string"
        return "other"
    
    def _parse_javascript(self, code: str) -> Dict:
        """Parse JavaScript/TypeScript code (basic implementation)"""
        structure = {
            "imports": [],
            "functions": [],
            "classes": [],
            "variables": []
        }
        
        # Extract imports
        import_pattern = r'(?:import\s+.*?from\s+[\'"]([^\'"]+)[\'"]|require\([\'"]([^\'"]+)[\'"]\))'
        for match in re.finditer(import_pattern, code):
            module = match.group(1) or match.group(2)
            structure["imports"].append({
                "module": module,
                "line": code[:match.start()].count('\n') + 1
            })
        
        # Extract functions
        func_pattern = r'(?:function\s+(\w+)|(\w+)\s*=\s*(?:function|\(.*?\)\s*=>))'
        for match in re.finditer(func_pattern, code):
            name = match.group(1) or match.group(2)
            structure["functions"].append({
                "name": name,
                "line": code[:match.start()].count('\n') + 1
            })
        
        # Extract classes
        class_pattern = r'class\s+(\w+)'
        for match in re.finditer(class_pattern, code):
            structure["classes"].append({
                "name": match.group(1),
                "line": code[:match.start()].count('\n') + 1
            })
        
        return structure
    
    def _parse_java(self, code: str) -> Dict:
        """Parse Java code (basic implementation)"""
        structure = {
            "imports": [],
            "classes": [],
            "methods": []
        }
        
        # Extract imports
        for match in re.finditer(r'import\s+([\w.]+);', code):
            structure["imports"].append({
                "package": match.group(1),
                "line": code[:match.start()].count('\n') + 1
            })
        
        # Extract classes
        for match in re.finditer(r'(?:public\s+)?class\s+(\w+)', code):
            structure["classes"].append({
                "name": match.group(1),
                "line": code[:match.start()].count('\n') + 1
            })
        
        return structure
    
    def _parse_generic(self, code: str) -> Dict:
        """Generic parser for unsupported languages"""
        lines = code.split('\n')
        
        return {
            "total_lines": len(lines),
            "non_empty_lines": len([l for l in lines if l.strip()]),
            "functions_estimated": len(re.findall(r'\bfunction\b|\bdef\b|\bfn\b', code)),
            "raw_code": code
        }