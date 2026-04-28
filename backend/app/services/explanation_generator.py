import code
from typing import Dict, List, Optional
import re
from dataclasses import dataclass

@dataclass
class ExplanationLevel:
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"

class ExplanationGenerator:
    """Generate human-readable explanations for code"""
    
    def __init__(self, level: str = ExplanationLevel.BEGINNER):
        self.level = level
        self.explanations_cache = {}
        self.code_patterns = self._load_code_patterns()
    
    def generate_explanation(self, code: str, analysis: Dict) -> Dict:
        """Generate comprehensive code explanation"""
        explanation = {
            "summary": self._generate_summary(code, analysis),
            "line_by_line": self._explain_line_by_line(code),
            "concepts": self._identify_concepts(code),
            "algorithms": self._explain_algorithms(code, analysis),
            "metaphors": self._create_metaphors(code),
            "learning_path": self._create_learning_path(code),
            "common_mistakes": self._identify_common_mistakes(code),
            "visual_descriptions": self._generate_visual_descriptions(analysis)
        }
        
        return explanation
    
    def _generate_summary(self, code: str, analysis: Dict) -> str:
        """Generate high-level summary of what code does"""
        structure = analysis.get('structure', {})
        
        # Determine overall purpose
        purpose = self._determine_purpose(code)
        
        # Build summary components
        components = []
        
        # Add purpose
        components.append(f"This code {purpose}.")
        
        # Add structure overview
        functions = structure.get('functions', [])
        classes = structure.get('classes', [])
        
        if classes:
            class_list = ', '.join(c['name'] for c in classes)
            components.append(f"It defines {len(classes)} class(es): {class_list}.")
        
        if functions:
            func_list = ', '.join(f['name'] for f in functions)
            components.append(f"It contains {len(functions)} function(s): {func_list}.")
        
        # Add complexity
        metrics = analysis.get('metrics', {})
        complexity = metrics.get('complexity', 0)
        
        if complexity > 10:
            components.append("This is a relatively complex piece of code.")
        elif complexity > 5:
            components.append("This code has moderate complexity.")
        else:
            components.append("This is relatively simple code.")
        
        return ' '.join(components)
    
    def _explain_line_by_line(self, code: str) -> List[Dict]:
        """Generate detailed line-by-line explanation"""
        explanations = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            # Skip empty lines
            if not stripped:
                explanations.append({
                    "line": i,
                    "code": "",
                    "explanation": "Empty line for readability",
                    "importance": "low"
                })
                continue
            
            explanation = self._explain_line(stripped, i)
            explanations.append({
                "line": i,
                "code": stripped,
                "explanation": explanation,
                "importance": self._assess_line_importance(stripped)
            })
        
        return explanations
    
    def _explain_line(self, line: str, line_num: int) -> str:
        """Explain a single line of code"""
        
        # Function definition
        if line.startswith('def '):
            func_name = line.split('def ')[1].split('(')[0]
            params = self._extract_params(line)
            
            if self.level == ExplanationLevel.BEGINNER:
                return (f"Line {line_num}: This creates a reusable block of code called "
                       f"'{func_name}'. Think of it like a recipe - you define it once "
                       f"and can use it many times. It takes {len(params)} ingredient(s): "
                       f"{', '.join(params) if params else 'none'}.")
            else:
                return (f"Defines function '{func_name}' with parameters "
                       f"{', '.join(params) if params else 'none'}")
        
        # Class definition
        elif line.startswith('class '):
            class_name = line.split('class ')[1].split(':')[0].split('(')[0]
            
            if self.level == ExplanationLevel.BEGINNER:
                return (f"Line {line_num}: This creates a blueprint called '{class_name}'. "
                       f"Like a blueprint for a house, you can use it to create many "
                       f"similar objects with the same properties and behaviors.")
            else:
                return f"Defines class '{class_name}'"
        
        # Import statement
        elif line.startswith('import ') or line.startswith('from '):
            module = line.replace('import ', '').replace('from ', '')
            
            if self.level == ExplanationLevel.BEGINNER:
                return (f"Line {line_num}: This brings in pre-written code (called a library) "
                       f"so you don't have to write everything from scratch. It's like using "
                       f"a calculator instead of doing math by hand.")
            else:
                return f"Imports {module}"
        
        # Variable assignment
        elif ' = ' in line:
            var_name = line.split(' = ')[0].strip()
            value = line.split(' = ')[1].strip()
            
            if self.level == ExplanationLevel.BEGINNER:
                return (f"Line {line_num}: This stores the value '{value}' in a container "
                       f"labeled '{var_name}'. You can think of it as putting an item in "
                       f"a labeled box for later use.")
            else:
                return f"Assigns '{value}' to variable '{var_name}'"
        
        # Print statement
        elif line.startswith('print('):
            content = line[6:].rstrip(')')
            
            if self.level == ExplanationLevel.BEGINNER:
                return (f"Line {line_num}: This displays '{content}' on the screen. "
                       f"It's how the program communicates results to you.")
            else:
                return f"Outputs {content}"
        
        # If statement
        elif line.startswith('if '):
            condition = line[3:].rstrip(':')
            
            if self.level == ExplanationLevel.BEGINNER:
                return (f"Line {line_num}: This checks if '{condition}' is true. "
                       f"If it is, the program will execute the next indented lines. "
                       f"It's like a fork in the road - the program chooses which path to take.")
            else:
                return f"Conditional check: {condition}"
        
        # Loop
        elif line.startswith('for '):
            parts = line[4:].split(' in ')
            
            if self.level == ExplanationLevel.BEGINNER:
                return (f"Line {line_num}: This creates a loop that goes through each item. "
                       f"It's like checking each item on a shopping list, one by one.")
            else:
                return f"Iterates with {parts[0]} over {parts[1]}"
        
        # Return statement
        elif line.startswith('return '):
            value = line[7:].strip()
            
            if self.level == ExplanationLevel.BEGINNER:
                return (f"Line {line_num}: This sends back '{value}' as the result. "
                       f"It's like asking a question and getting an answer back.")
            else:
                return f"Returns {value}"
        
        return f"Executes {line}"
    
    def _identify_concepts(self, code: str) -> List[Dict]:
        """Identify programming concepts used in code"""
        concepts = []
        
        # Dictionary of concepts and their indicators
        concept_patterns = {
            "variables": {
                "indicators": [r'\w+\s*=\s*'],
                "description": "Storing and manipulating data using variables",
                "difficulty": "beginner"
            },
            "functions": {
                "indicators": [r'def\s+\w+'],
                "description": "Creating reusable blocks of code",
                "difficulty": "beginner"
            },
            "conditionals": {
                "indicators": [r'if\s+', r'elif\s+', r'else:'],
                "description": "Making decisions in code",
                "difficulty": "beginner"
            },
            "loops": {
                "indicators": [r'for\s+', r'while\s+'],
                "description": "Repeating actions multiple times",
                "difficulty": "beginner"
            },
            "lists": {
                "indicators": [r'\[\s*', r'\.append\(', r'\.extend\('],
                "description": "Working with collections of items",
                "difficulty": "beginner"
            },
            "dictionaries": {
                "indicators": [r'\{\s*[\'"]\w+[\'"]\s*:', r'\.items\(\)'],
                "description": "Storing key-value pairs",
                "difficulty": "intermediate"
            },
            "classes": {
                "indicators": [r'class\s+\w+', r'__init__'],
                "description": "Object-oriented programming",
                "difficulty": "intermediate"
            },
            "exception_handling": {
                "indicators": [r'try:', r'except', r'raise\s+'],
                "description": "Handling errors gracefully",
                "difficulty": "intermediate"
            },
            "comprehensions": {
                "indicators": [r'\[\s*\w+\s+for\s+'],
                "description": "Concise way to create lists",
                "difficulty": "intermediate"
            },
            "generators": {
                "indicators": [r'yield\s+'],
                "description": "Creating memory-efficient iterators",
                "difficulty": "advanced"
            },
            "decorators": {
                "indicators": [r'@\w+'],
                "description": "Modifying functions without changing their code",
                "difficulty": "advanced"
            }
        }
        
        for concept, data in concept_patterns.items():
            for pattern in data['indicators']:
                if re.search(pattern, code):
                    concepts.append({
                        "name": concept,
                        "description": data['description'],
                        "difficulty": data['difficulty']
                    })
                    break
        
        return concepts
    
    def _explain_algorithms(self, code: str, analysis: Dict) -> List[Dict]:
        """Explain algorithms found in code"""
        algorithms = []
        
        # Detect common algorithms
        algorithm_patterns = {
            "sorting": {
                "patterns": [r'\.sort\(', r'sorted\(', r'bubble', r'quick', r'merge'],
                "explanation": "Sorting arranges items in a specific order (ascending or descending).",
                "analogy": "Like organizing books on a shelf by height or alphabetically."
            },
            "searching": {
                "patterns": [r'\.find\(', r'\.index\(', r'\bin\s+'],
                "explanation": "Searching finds specific items in a collection.",
                "analogy": "Like finding a specific word in a dictionary."
            },
            "iteration": {
                "patterns": [r'for\s+\w+\s+in\s+'],
                "explanation": "Iteration processes each item in a collection one by one.",
                "analogy": "Like checking each egg in a carton for cracks."
            },
            "recursion": {
                "patterns": [r'def\s+(\w+).*:\s*\n\s*.*\b\1\b'],
                "explanation": "Recursion is when a function calls itself to solve smaller versions of the same problem.",
                "analogy": "Like Russian nesting dolls - each doll contains a smaller version of itself."
            }
        }
        
        for algo_name, algo_data in algorithm_patterns.items():
            for pattern in algo_data['patterns']:
                try:
                    if re.search(pattern, code):
                        algorithms.append({
                            "name": algo_name,
                            "explanation": algo_data['explanation'],
                            "analogy": algo_data['analogy']
                        })
                        break
                except re.error as e:
                    print(f"Warning: Invalid regex pattern for {algo_name}: {e}")
                    continue
        
        return algorithms
    
    def _create_metaphors(self, code: str) -> List[Dict]:
        """Create real-world metaphors for code components"""
        metaphors = []
        
        # Function metaphor
        if 'def ' in code:
            metaphors.append({
                "concept": "Functions",
                "metaphor": "A Recipe",
                "explanation": "Just like a recipe tells you how to make a dish step by step, "
                             "a function contains instructions that can be followed whenever needed."
            })
        
        # Variable metaphor
        if ' = ' in code:
            metaphors.append({
                "concept": "Variables",
                "metaphor": "Labeled Boxes",
                "explanation": "Variables are like labeled boxes where you can store things. "
                             "The label helps you find what you stored when you need it later."
            })
        
        # List metaphor
        if '[' in code:
            metaphors.append({
                "concept": "Lists",
                "metaphor": "Shopping List",
                "explanation": "A list is like a shopping list - it keeps items in order "
                             "and you can add, remove, or check items."
            })
        
        # Loop metaphor
        if 'for ' in code or 'while ' in code:
            metaphors.append({
                "concept": "Loops",
                "metaphor": "Repeating Tasks",
                "explanation": "Loops are like doing the same task repeatedly, like "
                             "brushing your teeth every day - same steps, different days."
            })
        
        # If-else metaphor
        if 'if ' in code:
            metaphors.append({
                "concept": "Conditions",
                "metaphor": "Decision Making",
                "explanation": "If-else statements are like making decisions: If it's raining, "
                             "take an umbrella. Otherwise, you don't need one."
            })
        
        return metaphors
    
    def _create_learning_path(self, code: str) -> Dict:
        """Create a learning path for understanding the code"""
        concepts = self._identify_concepts(code)
        
        # Sort concepts by difficulty
        difficulty_order = {"beginner": 1, "intermediate": 2, "advanced": 3}
        concepts.sort(key=lambda x: difficulty_order.get(x['difficulty'], 4))
        
        return {
            "prerequisites": [c for c in concepts if c['difficulty'] == 'beginner'],
            "core_concepts": [c for c in concepts if c['difficulty'] == 'intermediate'],
            "advanced_concepts": [c for c in concepts if c['difficulty'] == 'advanced'],
            "suggested_order": concepts
        }
    
    def _identify_common_mistakes(self, code: str) -> List[Dict]:
        """Identify common mistakes in code"""
        mistakes = []
        
        # Check for common mistakes
        checks = [
            {
                "pattern": r'if\s+\w+\s*=\s*[^=]',
                "mistake": "Using '=' instead of '==' in condition",
                "fix": "Use '==' for comparison, '=' is for assignment"
            },
            {
                "pattern": r'def\s+\w+\(.*=\[\]',
                "mistake": "Mutable default argument",
                "fix": "Use None as default and check inside function"
            },
            {
                "pattern": r'except:',
                "mistake": "Bare except clause",
                "fix": "Catch specific exceptions"
            },
            {
                "pattern": r'while True:.*(?!break)',
                "mistake": "Potential infinite loop",
                "fix": "Ensure there's a break condition"
            }
        ]
        
        for check in checks:
            if re.search(check['pattern'], code, re.DOTALL):
                mistakes.append({
                    "mistake": check['mistake'],
                    "fix": check['fix']
                })
        
        return mistakes
    
    def _generate_visual_descriptions(self, analysis: Dict) -> Dict:
        """Generate descriptions for visual elements"""
        descriptions = {
            "flowchart": "This flowchart shows the execution path of your code. "
                        "Each box represents an action, and arrows show the flow.",
            "memory": "This diagram shows how your code uses memory. "
                     "Variables are stored in boxes, organized by their addresses.",
            "structure": "This tree view shows the hierarchical structure of your code. "
                        "It helps you understand how different parts are organized."
        }
        
        return descriptions
    
    def _determine_purpose(self, code: str) -> str:
        """Determine the purpose of the code"""
        # Check for common purposes
        purposes = [
            (r'print\(', "outputs information to the screen"),
            (r'input\(', "gets input from the user"),
            (r'open\(|read\(|write\(', "works with files"),
            (r'requests\.|http\.|urllib', "makes web requests"),
            (r'def\s+main', "serves as the main program entry point"),
            (r'class\s+\w+.*:.*def\s+__init__', "defines object-oriented structure"),
            (r'matplotlib|plt\.|plot\(', "creates data visualizations"),
            (r'sklearn|tensorflow|torch', "implements machine learning"),
            (r'test|assert', "contains test cases"),
        ]
        
        for pattern, purpose in purposes:
            if re.search(pattern, code):
                return purpose
        
        return "performs general computation"
    
    def _extract_params(self, line: str) -> List[str]:
        """Extract parameters from function definition"""
        params = []
        if '(' in line and ')' in line:
            param_str = line.split('(')[1].split(')')[0]
            if param_str.strip():
                params = [p.strip().split('=')[0].strip() 
                         for p in param_str.split(',')]
        return params
    
    def _assess_line_importance(self, line: str) -> str:
        """Assess the importance of a line"""
        if not line.strip():
            return "low"
        
        important_patterns = [
            r'^def ', r'^class ', r'^import ', r'^from ',
            r'^return ', r'^if __name__', r'^try:', r'^except'
        ]
        
        for pattern in important_patterns:
            if re.match(pattern, line):
                return "high"
        
        if ' = ' in line or line.startswith('if ') or line.startswith('for '):
            return "medium"
        
        return "low"
    
    def _load_code_patterns(self) -> Dict:
        """Load common code patterns for explanation"""
        return {
            "hello_world": {
                "pattern": r'print\([\'"]Hello.*[\'"]',
                "explanation": "This is the classic 'Hello World' program - "
                             "often the first program people write when learning a new language."
            },
            "fizzbuzz": {
                "pattern": r'fizz|buzz',
                "explanation": "This appears to be a FizzBuzz-style problem - "
                             "a common coding exercise used in interviews."
            },
            "fibonacci": {
                "pattern": r'fibonacci|fib\s*\(',
                "explanation": "This calculates Fibonacci numbers - "
                             "a sequence where each number is the sum of the previous two."
            }
        }