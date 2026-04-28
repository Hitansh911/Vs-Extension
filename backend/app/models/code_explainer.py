from typing import Dict, List, Optional
import re

class CodeExplainer:
    """Generate natural language explanations for code"""
    
    def __init__(self):
        self.explanation_templates = self._load_templates()
        self.visualization_data = {}
    
    def explain_code(self, code: str, detail_level: str = "medium") -> Dict:
        """
        Generate comprehensive explanation of code
        detail_level: 'simple', 'medium', 'detailed'
        """
        explanation = {
            "summary": self._generate_summary(code),
            "line_by_line": self._explain_line_by_line(code),
            "structure": self._analyze_structure(code),
            "algorithms": self._identify_algorithms(code),
            "complexity": self._analyze_complexity(code),
            "visualizations": self._generate_visualization_data(code)
        }
        
        return explanation
    
    def _generate_summary(self, code: str) -> str:
        """Generate a summary of what the code does"""
        lines = code.split('\n')
        
        # Check for main components
        has_functions = any('def ' in line for line in lines)
        has_classes = any('class ' in line for line in lines)
        has_loops = any(('for ' in line or 'while ' in line) for line in lines)
        has_conditionals = any('if ' in line for line in lines)
        
        summary_parts = []
        
        if has_functions:
            functions = [line.strip() for line in lines if line.strip().startswith('def ')]
            summary_parts.append(f"Contains {len(functions)} function(s): {', '.join(functions)}")
        
        if has_classes:
            classes = [line.strip() for line in lines if line.strip().startswith('class ')]
            summary_parts.append(f"Defines {len(classes)} class(es): {', '.join(classes)}")
        
        if has_loops:
            summary_parts.append("Uses loops for iteration")
        
        if has_conditionals:
            summary_parts.append("Contains conditional logic")
        
        if not summary_parts:
            summary_parts.append("Simple sequential code execution")
        
        return "This code " + '. '.join(summary_parts) + "."
    
    def _explain_line_by_line(self, code: str) -> List[Dict]:
        """Explain each line of code"""
        explanations = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            explanation = {
                "line_number": i,
                "code": line,
                "explanation": self._explain_single_line(line),
                "purpose": self._identify_line_purpose(line),
                "complexity": self._line_complexity(line)
            }
            explanations.append(explanation)
        
        return explanations
    
    def _explain_single_line(self, line: str) -> str:
        """Generate explanation for a single line of code"""
        line = line.strip()
        
        if not line:
            return "Empty line (for readability)"
        
        if line.startswith('#'):
            return f"Comment: {line[1:].strip()}"
        
        # Function definition
        if line.startswith('def '):
            func_name = line.split('def ')[1].split('(')[0]
            params = line.split('(')[1].split(')')[0] if '(' in line else ""
            return f"Defines a function named '{func_name}' that takes parameters: {params}"
        
        # Class definition
        if line.startswith('class '):
            class_name = line.split('class ')[1].split(':')[0].split('(')[0]
            return f"Defines a class named '{class_name}'"
        
        # Import statement
        if line.startswith('import '):
            module = line.split('import ')[1]
            return f"Imports the '{module}' module"
        
        if line.startswith('from '):
            parts = line.split(' import ')
            return f"Imports specific items from {parts[0].replace('from ', '')}"
        
        # Variable assignment
        if ' = ' in line and not line.startswith('if'):
            var_name = line.split(' = ')[0].strip()
            value = line.split(' = ')[1].strip()
            return f"Assigns {value} to variable '{var_name}'"
        
        # Print statement
        if line.startswith('print('):
            content = line[6:-1] if line.endswith(')') else line[6:]
            return f"Outputs {content} to the console"
        
        # Return statement
        if line.startswith('return '):
            value = line.replace('return ', '').strip()
            return f"Returns {value} from the function"
        
        # If statement
        if line.startswith('if '):
            condition = line[3:].rstrip(':')
            return f"Checks if condition is true: {condition}"
        
        # Loop
        if line.startswith('for '):
            parts = line[4:].split(' in ')
            return f"Iterates over {parts[1].rstrip(':')} using variable {parts[0]}"
        
        if line.startswith('while '):
            condition = line[6:].rstrip(':')
            return f"Continues loop while {condition} is true"
        
        return f"Executes: {line}"
    
    def _identify_line_purpose(self, line: str) -> str:
        """Identify the purpose/role of a line"""
        line = line.strip()
        
        purpose_map = {
            'def ': 'Function Definition',
            'class ': 'Class Definition',
            'import ': 'Module Import',
            'from ': 'Module Import',
            'print(': 'Output',
            'return ': 'Return Value',
            'if ': 'Condition Check',
            'elif ': 'Alternative Condition',
            'else:': 'Default Case',
            'for ': 'Iteration',
            'while ': 'Loop',
            'try:': 'Error Handling',
            'except': 'Error Catching',
            'raise ': 'Error Raising',
            'with ': 'Context Management',
            'yield ': 'Generator',
            'lambda ': 'Anonymous Function',
            '#': 'Documentation',
        }
        
        for keyword, purpose in purpose_map.items():
            if line.startswith(keyword):
                return purpose
        
        if ' = ' in line:
            return 'Variable Assignment'
        
        return 'Expression'
    
    def _line_complexity(self, line: str) -> str:
        """Assess complexity of a single line"""
        line = line.strip()
        
        if len(line) > 100:
            return "Complex (long line)"
        
        nesting_level = line.count('(') + line.count('[') + line.count('{')
        if nesting_level > 3:
            return "Complex (deeply nested)"
        
        operators = ['and', 'or', 'not', 'in', 'is', '+', '-', '*', '/']
        operator_count = sum(line.count(op) for op in operators)
        if operator_count > 5:
            return "Complex (many operations)"
        
        return "Simple"
    
    def _analyze_structure(self, code: str) -> Dict:
        """Analyze the structural elements of code"""
        lines = code.split('\n')
        
        structure = {
            "imports": [],
            "global_variables": [],
            "functions": [],
            "classes": [],
            "main_block": []
        }
        
        current_block = None
        block_content = []
        
        for line in lines:
            stripped = line.strip()
            
            if stripped.startswith('import ') or stripped.startswith('from '):
                structure["imports"].append(stripped)
            elif stripped.startswith('def '):
                if current_block:
                    structure[current_block].append('\n'.join(block_content))
                current_block = "functions"
                block_content = [line]
            elif stripped.startswith('class '):
                if current_block:
                    structure[current_block].append('\n'.join(block_content))
                current_block = "classes"
                block_content = [line]
            elif current_block:
                block_content.append(line)
            elif stripped and not stripped.startswith('#'):
                structure["main_block"].append(line)
        
        if current_block and block_content:
            structure[current_block].append('\n'.join(block_content))
        
        return structure
    
    def _identify_algorithms(self, code: str) -> List[str]:
        """Identify common algorithms in code"""
        algorithms = []
        
        algorithm_patterns = {
            "sorting": ['.sort(', 'sorted(', 'bubble', 'quick', 'merge'],
            "searching": ['binary_search', 'linear_search', '.find(', '.index('],
            "recursion": [r'\b\w+\(.*\)\s*{[^}]*\1', 'def.*\n.*\1'],
            "iteration": ['for ', 'while ', '.map(', '.filter(', '.forEach('],
            "dynamic_programming": ['memo', 'cache', 'dp[', 'fibonacci'],
        }
        
        for algo_type, patterns in algorithm_patterns.items():
            for pattern in patterns:
                if pattern in code.lower():
                    algorithms.append(algo_type)
                    break
        
        return algorithms
    
    def _analyze_complexity(self, code: str) -> Dict:
        """Analyze time and space complexity"""
        loops = code.count('for ') + code.count('while ')
        nested_loops = 0
        
        lines = code.split('\n')
        in_loop = False
        loop_depth = 0
        
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('for ') or stripped.startswith('while '):
                loop_depth += 1
                if loop_depth > 1:
                    nested_loops += 1
            elif stripped.startswith(('return', 'break', 'continue')):
                if loop_depth > 0:
                    loop_depth -= 1
        
        complexity = {
            "time_complexity": self._estimate_time_complexity(loops, nested_loops),
            "space_complexity": self._estimate_space_complexity(code),
            "loop_count": loops,
            "nested_loop_count": nested_loops
        }
        
        return complexity
    
    def _estimate_time_complexity(self, loops: int, nested_loops: int) -> str:
        """Estimate time complexity"""
        if nested_loops > 1:
            return "O(n³) or higher - Cubic/exponential complexity"
        elif nested_loops == 1:
            return "O(n²) - Quadratic complexity"
        elif loops > 1:
            return "O(n) - Linear complexity (multiple loops)"
        elif loops == 1:
            return "O(n) - Linear complexity"
        else:
            return "O(1) - Constant complexity"
    
    def _estimate_space_complexity(self, code: str) -> str:
        """Estimate space complexity"""
        if '[' in code and ']' in code:
            list_count = code.count('[')
            if list_count > 3:
                return "O(n) or higher - Multiple data structures"
            return "O(n) - Linear space"
        return "O(1) - Constant space"
    
    def _generate_visualization_data(self, code: str) -> Dict:
        """Generate data for code visualization"""
        viz_data = {
            "flowchart": self._create_flowchart_data(code),
            "execution_steps": self._create_execution_steps(code),
            "memory_model": self._create_memory_model(code),
            "call_graph": self._create_call_graph(code)
        }
        return viz_data
    
    def _create_flowchart_data(self, code: str) -> Dict:
        """Create flowchart visualization data"""
        nodes = []
        edges = []
        lines = code.split('\n')
        
        node_id = 0
        for i, line in enumerate(lines):
            if line.strip():
                node_id += 1
                nodes.append({
                    "id": node_id,
                    "label": line.strip()[:30],
                    "type": self._identify_line_purpose(line)
                })
                
                if i > 0:
                    edges.append({
                        "from": node_id - 1,
                        "to": node_id
                    })
        
        return {"nodes": nodes, "edges": edges}
    
    def _create_execution_steps(self, code: str) -> List[Dict]:
        """Create step-by-step execution data"""
        steps = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            if line.strip():
                step = {
                    "step": i,
                    "action": self._explain_single_line(line),
                    "state_change": self._predict_state_change(line)
                }
                steps.append(step)
        
        return steps
    
    def _create_memory_model(self, code: str) -> List[Dict]:
        """Create memory model visualization data"""
        variables = []
        lines = code.split('\n')
        
        for line in lines:
            if ' = ' in line and not line.strip().startswith('if'):
                var_name = line.split(' = ')[0].strip()
                value = line.split(' = ')[1].strip()
                variables.append({
                    "name": var_name,
                    "value": value[:20],
                    "type": self._infer_type(value)
                })
        
        return variables
    
    def _create_call_graph(self, code: str) -> Dict:
        """Create function call graph data"""
        functions = []
        calls = []
        
        lines = code.split('\n')
        for line in lines:
            if line.strip().startswith('def '):
                func_name = line.split('def ')[1].split('(')[0]
                functions.append(func_name)
                
                # Find function calls
                for other_func in functions:
                    if other_func != func_name and other_func + '(' in code:
                        calls.append({
                            "caller": func_name,
                            "callee": other_func
                        })
        
        return {"functions": functions, "calls": calls}
    
    def _predict_state_change(self, line: str) -> str:
        """Predict how this line changes program state"""
        line = line.strip()
        
        if ' = ' in line:
            var_name = line.split(' = ')[0].strip()
            return f"Updates variable '{var_name}'"
        elif line.startswith('print('):
            return "Output to console"
        elif line.startswith('return '):
            return "Exits function with value"
        elif line.startswith('if ') or line.startswith('while '):
            return "Controls program flow"
        elif line.startswith('for '):
            return "Starts iteration"
        
        return "Executes operation"
    
    def _infer_type(self, value: str) -> str:
        """Infer the type of a value"""
        value = value.strip()
        
        if value.isdigit():
            return "integer"
        elif value.replace('.', '').isdigit():
            return "float"
        elif value.startswith('"') or value.startswith("'"):
            return "string"
        elif value.startswith('[') and value.endswith(']'):
            return "list"
        elif value.startswith('{') and value.endswith('}'):
            return "dictionary"
        elif value.startswith('(') and value.endswith(')'):
            return "tuple"
        elif value in ['True', 'False']:
            return "boolean"
        elif value == 'None':
            return "NoneType"
        
        return "unknown"
    
    def _load_templates(self) -> Dict:
        """Load explanation templates"""
        return {
            "function": "This function {name} takes {params} and returns {return_type}",
            "class": "This class {name} represents {purpose}",
            "loop": "This loop iterates {count} times to {purpose}",
            "condition": "This condition checks if {condition} to decide {outcome}"
        }