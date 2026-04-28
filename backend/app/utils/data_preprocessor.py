import re
import json
from typing import Dict, List, Optional, Any
from datasets import Dataset
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
import logging

logger = logging.getLogger(__name__)

class DataPreprocessor:
    """Preprocess extracted data for training"""
    
    def __init__(self):
        self.max_length = 2048
        self.languages = ['python', 'javascript', 'java', 'cpp']
    
    def prepare_training_data(self, extracted_data: Dict) -> Dict:
        """Prepare data for model training"""
        
        training_data = {
            "code_explanation": self._prepare_code_explanation_data(extracted_data),
            "error_detection": self._prepare_error_detection_data(extracted_data),
            "code_suggestion": self._prepare_code_suggestion_data(extracted_data),
            "comment_generation": self._prepare_comment_data(extracted_data),
            "visualization": self._prepare_visualization_data(extracted_data)
        }
        
        return training_data
    
    def create_datasets(self, training_data: Dict, test_size: float = 0.2) -> Dict:
        """Create train/test datasets"""
        datasets = {}
        
        for task, data in training_data.items():
            if not data:
                continue
            
            # Convert to pandas DataFrame
            df = pd.DataFrame(data)
            
            # Split into train and test
            train_df, test_df = train_test_split(
                df, 
                test_size=test_size, 
                random_state=42
            )
            
            # Convert to Hugging Face Dataset
            datasets[task] = {
                "train": Dataset.from_pandas(train_df),
                "test": Dataset.from_pandas(test_df)
            }
            
            logger.info(f"{task}: {len(train_df)} train, {len(test_df)} test examples")
        
        return datasets
    
    def clean_code(self, code: str) -> str:
        """Clean and normalize code"""
        # Remove leading/trailing whitespace
        code = code.strip()
        
        # Normalize line endings
        code = code.replace('\r\n', '\n').replace('\r', '\n')
        
        # Remove excessive blank lines
        code = re.sub(r'\n{3,}', '\n\n', code)
        
        # Remove trailing whitespace from lines
        code = '\n'.join(line.rstrip() for line in code.split('\n'))
        
        return code
    
    def normalize_comments(self, code: str) -> str:
        """Normalize code comments"""
        lines = code.split('\n')
        normalized = []
        
        for line in lines:
            stripped = line.strip()
            
            # Skip empty lines
            if not stripped:
                normalized.append('')
                continue
            
            # Normalize inline comments
            if '#' in stripped:
                code_part, comment_part = stripped.split('#', 1)
                if code_part.strip():
                    normalized.append(f"{code_part}  # {comment_part.strip()}")
                else:
                    normalized.append(f"# {comment_part.strip()}")
            else:
                normalized.append(line)
        
        return '\n'.join(normalized)
    
    def extract_features(self, code: str) -> Dict:
        """Extract features from code for analysis"""
        features = {
            "length": len(code),
            "lines": len(code.split('\n')),
            "comment_ratio": self._calculate_comment_ratio(code),
            "avg_line_length": self._calculate_avg_line_length(code),
            "indentation_depth": self._calculate_max_indentation(code),
            "keyword_density": self._calculate_keyword_density(code),
            "complexity_indicators": self._extract_complexity_indicators(code)
        }
        
        return features
    
    def augment_data(self, data: List[Dict]) -> List[Dict]:
        """Augment training data with variations"""
        augmented = []
        
        for item in data:
            code = item.get('code', '')
            
            # Original data
            augmented.append(item)
            
            # Augmentation 1: Variable name changes
            if 'variable_mapping' in item:
                new_code = self._rename_variables(code, item['variable_mapping'])
                new_item = item.copy()
                new_item['code'] = new_code
                augmented.append(new_item)
            
            # Augmentation 2: Code formatting changes
            if len(code) < 500:
                formatted = self._reformat_code(code)
                if formatted != code:
                    new_item = item.copy()
                    new_item['code'] = formatted
                    augmented.append(new_item)
            
            # Augmentation 3: Add/remove comments
            if '#' in code:
                uncommented = self._remove_comments(code)
                new_item = item.copy()
                new_item['code'] = uncommented
                augmented.append(new_item)
        
        return augmented
    
    def _prepare_code_explanation_data(self, data: Dict) -> List[Dict]:
        """Prepare code-explanation pairs"""
        pairs = []
        
        for snippet in data.get('code_snippets', []):
            code = self.clean_code(snippet.get('code', ''))
            explanation = snippet.get('context', '')
            
            if code and explanation:
                pairs.append({
                    "instruction": "Explain this code",
                    "input": code,
                    "output": explanation,
                    "language": snippet.get('language', 'python')
                })
        
        return pairs
    
    def _prepare_error_detection_data(self, data: Dict) -> List[Dict]:
        """Prepare error detection data"""
        error_data = []
        
        for error in data.get('error_examples', []):
            buggy_code = error.get('problematic_code', '')
            error_type = error.get('error_type', '')
            explanation = error.get('explanation', '')
            
            if buggy_code and error_type:
                error_data.append({
                    "code": buggy_code,
                    "has_error": True,
                    "error_type": error_type,
                    "explanation": explanation
                })
        
        # Add correct code examples
        for snippet in data.get('code_snippets', []):
            code = self.clean_code(snippet.get('code', ''))
            if code:
                error_data.append({
                    "code": code,
                    "has_error": False,
                    "error_type": "none",
                    "explanation": "Code is correct"
                })
        
        return error_data
    
    def _prepare_code_suggestion_data(self, data: Dict) -> List[Dict]:
        """Prepare code suggestion data"""
        suggestions = []
        
        for snippet in data.get('code_snippets', []):
            code = self.clean_code(snippet.get('code', ''))
            
            if len(code) > 50:
                # Use first half as input, second half as suggestion
                lines = code.split('\n')
                mid = len(lines) // 2
                
                input_code = '\n'.join(lines[:mid])
                suggested = '\n'.join(lines[mid:])
                
                suggestions.append({
                    "instruction": "Complete the code",
                    "input": input_code,
                    "output": suggested,
                    "language": snippet.get('language', 'python')
                })
        
        return suggestions
    
    def _prepare_comment_data(self, data: Dict) -> List[Dict]:
        """Prepare comment generation data"""
        comment_data = []
        
        for snippet in data.get('code_snippets', []):
            code = self.clean_code(snippet.get('code', ''))
            explanation = snippet.get('context', '')
            
            if code and explanation:
                # Generate commented version
                commented = self._generate_commented_code(code, explanation)
                
                comment_data.append({
                    "instruction": "Add comments to this code",
                    "input": code,
                    "output": commented,
                    "language": snippet.get('language', 'python')
                })
        
        return comment_data
    
    def _prepare_visualization_data(self, data: Dict) -> List[Dict]:
        """Prepare visualization data"""
        viz_data = []
        
        for snippet in data.get('code_snippets', []):
            code = self.clean_code(snippet.get('code', ''))
            
            if code:
                # Generate visualization data
                viz = self._generate_visualization_metadata(code)
                
                viz_data.append({
                    "code": code,
                    "visualization": viz,
                    "language": snippet.get('language', 'python')
                })
        
        return viz_data
    
    def _calculate_comment_ratio(self, code: str) -> float:
        """Calculate ratio of comment lines to total lines"""
        lines = code.split('\n')
        if not lines:
            return 0.0
        
        comment_lines = sum(
            1 for line in lines 
            if line.strip().startswith('#') or line.strip().startswith('//')
        )
        
        return comment_lines / len(lines)
    
    def _calculate_avg_line_length(self, code: str) -> float:
        """Calculate average line length"""
        lines = code.split('\n')
        if not lines:
            return 0.0
        
        return sum(len(line) for line in lines) / len(lines)
    
    def _calculate_max_indentation(self, code: str) -> int:
        """Calculate maximum indentation depth"""
        max_indent = 0
        
        for line in code.split('\n'):
            if line.strip():
                indent = len(line) - len(line.lstrip())
                max_indent = max(max_indent, indent)
        
        return max_indent // 4  # Convert to number of indentation levels
    
    def _calculate_keyword_density(self, code: str) -> float:
        """Calculate keyword density"""
        keywords = [
            'def', 'class', 'if', 'else', 'elif', 'for', 'while',
            'return', 'import', 'from', 'try', 'except', 'with',
            'function', 'var', 'let', 'const'
        ]
        
        words = code.split()
        if not words:
            return 0.0
        
        keyword_count = sum(1 for word in words if word in keywords)
        
        return keyword_count / len(words)
    
    def _extract_complexity_indicators(self, code: str) -> Dict:
        """Extract code complexity indicators"""
        return {
            "nested_if_count": len(re.findall(r'^\s{4,}if\s', code, re.MULTILINE)),
            "nested_loop_count": len(re.findall(r'^\s{4,}(for|while)\s', code, re.MULTILINE)),
            "function_count": len(re.findall(r'\bdef\s+\w+', code)),
            "class_count": len(re.findall(r'\bclass\s+\w+', code)),
            "lambda_count": len(re.findall(r'\blambda\b', code)),
            "comprehension_count": len(re.findall(r'for\s+\w+\s+in\s+[^:]+]', code))
        }
    
    def _rename_variables(self, code: str, mapping: Dict[str, str]) -> str:
        """Rename variables in code"""
        result = code
        for old_name, new_name in mapping.items():
            # Only replace whole words
            result = re.sub(r'\b' + old_name + r'\b', new_name, result)
        return result
    
    def _reformat_code(self, code: str) -> str:
        """Reformat code with different styling"""
        # Simple reformatting - add/remove spaces around operators
        formatted = re.sub(r'(\w)([+\-*/=])', r'\1 \2', code)
        formatted = re.sub(r'([+\-*/=])(\w)', r'\1 \2', formatted)
        return formatted
    
    def _remove_comments(self, code: str) -> str:
        """Remove comments from code"""
        lines = code.split('\n')
        uncommented = []
        
        for line in lines:
            # Remove inline comments (preserve strings)
            if '#' in line and not ('"' in line.split('#')[0] or "'" in line.split('#')[0]):
                line = line.split('#')[0].rstrip()
            if line.strip():
                uncommented.append(line)
        
        return '\n'.join(uncommented)
    
    def _generate_commented_code(self, code: str, explanation: str) -> str:
        """Generate commented version of code"""
        lines = code.split('\n')
        commented_lines = []
        
        # Add overall explanation at top
        commented_lines.append(f'# {explanation}')
        commented_lines.append('')
        
        for line in lines:
            stripped = line.strip()
            
            if not stripped:
                commented_lines.append('')
            elif stripped.startswith('def '):
                func_name = stripped.split('def ')[1].split('(')[0]
                commented_lines.append(f'# Function: {func_name}')
                commented_lines.append(line)
            elif stripped.startswith('class '):
                class_name = stripped.split('class ')[1].split(':')[0].split('(')[0]
                commented_lines.append(f'# Class: {class_name}')
                commented_lines.append(line)
            else:
                commented_lines.append(line)
        
        return '\n'.join(commented_lines)
    
    def _generate_visualization_metadata(self, code: str) -> Dict:
        """Generate metadata for visualization"""
        return {
            "nodes": self._extract_code_nodes(code),
            "edges": self._extract_code_edges(code),
            "layout": "hierarchical"
        }
    
    def _extract_code_nodes(self, code: str) -> List[Dict]:
        """Extract nodes for visualization"""
        nodes = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped:
                node_type = "statement"
                if stripped.startswith('def '):
                    node_type = "function"
                elif stripped.startswith('class '):
                    node_type = "class"
                elif stripped.startswith('if '):
                    node_type = "condition"
                elif stripped.startswith(('for ', 'while ')):
                    node_type = "loop"
                
                nodes.append({
                    "id": i,
                    "label": stripped[:30],
                    "type": node_type
                })
        
        return nodes
    
    def _extract_code_edges(self, code: str) -> List[Dict]:
        """Extract edges for visualization"""
        edges = []
        lines = code.split('\n')
        
        for i in range(len(lines) - 1):
            if lines[i].strip() and lines[i+1].strip():
                edges.append({
                    "from": i,
                    "to": i + 1,
                    "type": "sequential"
                })
        
        return edges