from typing import Dict, List, Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor
import time
from .code_parser import CodeParser
from .explanation_generator import ExplanationGenerator
from .visualization_service import VisualizationService

class CodeAnalyzer:
    """Main service that orchestrates code analysis"""
    
    def __init__(self):
        self.parser = CodeParser()
        self.explainer = ExplanationGenerator()
        self.visualizer = VisualizationService()
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def analyze_code(self, 
                          code: str, 
                          language: str = "python",
                          features: List[str] = None) -> Dict:
        """
        Complete code analysis with all features
        """
        if features is None:
            features = ["parse", "explain", "visualize", "metrics"]
        
        start_time = time.time()
        
        # Run analysis tasks concurrently
        tasks = []
        
        if "parse" in features:
            tasks.append(self._parse_code(code, language))
        
        if "explain" in features:
            tasks.append(self._explain_code(code))
        
        if "metrics" in features:
            tasks.append(self._calculate_metrics(code))
        
        # Execute tasks
        results = await asyncio.gather(*tasks)
        
        # Combine results
        analysis_result = {}
        for result in results:
            analysis_result.update(result)
        
        # Generate visualizations if requested
        if "visualize" in features and "parse" in analysis_result:
            viz_data = self.visualizer.generate_all_visualizations(
                analysis_result["parse"]
            )
            analysis_result["visualizations"] = viz_data
        
        # Add analysis metadata
        analysis_result["metadata"] = {
            "analysis_time": time.time() - start_time,
            "language": language,
            "timestamp": time.time(),
            "features_analyzed": features
        }
        
        return analysis_result
    
    async def _parse_code(self, code: str, language: str) -> Dict:
        """Parse code asynchronously"""
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self.executor, 
            self.parser.parse_code, 
            code
        )
        return {"parse": result}
    
    async def _explain_code(self, code: str) -> Dict:
        """Generate explanations asynchronously"""
        loop = asyncio.get_event_loop()
        
        # First parse the code
        parsed = await loop.run_in_executor(
            self.executor,
            self.parser.parse_code,
            code
        )
        
        # Then generate explanations
        explanation = await loop.run_in_executor(
            self.executor,
            self.explainer.generate_explanation,
            code,
            parsed
        )
        
        return {"explanation": explanation}
    
    async def _calculate_metrics(self, code: str) -> Dict:
        """Calculate code metrics asynchronously"""
        loop = asyncio.get_event_loop()
        metrics = await loop.run_in_executor(
            self.executor,
            self._compute_metrics,
            code
        )
        return {"metrics": metrics}
    
    def _compute_metrics(self, code: str) -> Dict:
        """Compute various code quality metrics"""
        lines = code.split('\n')
        
        metrics = {
            "size": {
                "total_lines": len(lines),
                "code_lines": len([l for l in lines if l.strip()]),
                "comment_lines": len([l for l in lines if l.strip().startswith('#')]),
                "blank_lines": len([l for l in lines if not l.strip()]),
                "characters": len(code),
                "words": len(code.split())
            },
            "complexity": {
                "cyclomatic": self._cyclomatic_complexity(code),
                "cognitive": self._cognitive_complexity(code),
                "halstead": self._halstead_metrics(code)
            },
            "maintainability": {
                "maintainability_index": self._maintainability_index(code),
                "technical_debt_ratio": self._technical_debt_ratio(code)
            },
            "style": {
                "avg_line_length": sum(len(l) for l in lines) / max(len(lines), 1),
                "max_line_length": max(len(l) for l in lines),
                "naming_conventions": self._check_naming_conventions(code)
            }
        }
        
        return metrics
    
    def _cyclomatic_complexity(self, code: str) -> int:
        """Calculate cyclomatic complexity"""
        complexity = 1
        decision_points = [
            'if ', 'elif ', 'for ', 'while ',
            'and ', 'or ', 'except ',
            'finally:', 'else:', 'elif '
        ]
        
        for point in decision_points:
            complexity += code.count(point)
        
        return complexity
    
    def _cognitive_complexity(self, code: str) -> int:
        """Calculate cognitive complexity"""
        complexity = 0
        nesting_level = 0
        
        for line in code.split('\n'):
            stripped = line.strip()
            
            # Increase nesting
            if any(stripped.startswith(kw) for kw in ['if ', 'for ', 'while ', 'try:', 'with ']):
                nesting_level += 1
                complexity += nesting_level
            
            # Decrease nesting
            if stripped.startswith(('return', 'break', 'continue')):
                complexity += nesting_level
                if nesting_level > 0:
                    nesting_level -= 1
        
        return complexity
    
    def _halstead_metrics(self, code: str) -> Dict:
        """Calculate Halstead complexity metrics"""
        # Operators
        operators = ['+', '-', '*', '/', '=', '==', '!=', '<', '>', '<=', '>=',
                    '+=', '-=', '*=', '/=', '%=', '**', '//', 'and', 'or', 'not']
        
        # Operands
        operands_pattern = r'[a-zA-Z_]\w*|\d+'
        
        # Count unique operators
        found_operators = set()
        total_operators = 0
        for op in operators:
            count = code.count(op)
            if count > 0:
                found_operators.add(op)
                total_operators += count
        
        # Count unique operands
        import re
        found_operands = set(re.findall(operands_pattern, code))
        total_operands = len(re.findall(operands_pattern, code))
        
        n1 = len(found_operators)
        n2 = len(found_operands)
        N1 = total_operators
        N2 = total_operands
        
        # Calculate metrics
        vocabulary = n1 + n2
        length = N1 + N2
        volume = length * (vocabulary.bit_length() if vocabulary > 0 else 1)
        difficulty = (n1 * N2) / (2 * n2) if n2 > 0 else 0
        effort = difficulty * volume
        
        return {
            "vocabulary": vocabulary,
            "length": length,
            "volume": round(volume, 2),
            "difficulty": round(difficulty, 2),
            "effort": round(effort, 2)
        }
    
    def _maintainability_index(self, code: str) -> float:
        """Calculate maintainability index"""
        lines_of_code = len([l for l in code.split('\n') if l.strip()])
        cyclomatic = self._cyclomatic_complexity(code)
        halstead = self._halstead_metrics(code)
        
        if lines_of_code == 0:
            return 100.0
        
        # Maintainability Index formula
        mi = 171 - 5.2 * (halstead['volume'].bit_length() if halstead['volume'] > 0 else 1) \
             - 0.23 * cyclomatic \
             - 16.2 * (lines_of_code.bit_length() if lines_of_code > 0 else 1)
        
        return max(0, min(100, mi))
    
    def _technical_debt_ratio(self, code: str) -> float:
        """Calculate technical debt ratio"""
        cyclomatic = self._cyclomatic_complexity(code)
        lines_of_code = len([l for l in code.split('\n') if l.strip()])
        
        if lines_of_code == 0:
            return 0.0
        
        # Simple technical debt ratio
        debt_ratio = (cyclomatic / lines_of_code) * 100
        
        return min(100, debt_ratio)
    
    def _check_naming_conventions(self, code: str) -> Dict:
        """Check if naming conventions are followed"""
        import re
        
        issues = []
        
        # Check class names (should be PascalCase)
        class_pattern = r'class\s+([a-z]\w*)'
        for match in re.finditer(class_pattern, code):
            issues.append({
                "type": "naming",
                "name": match.group(1),
                "issue": "Class names should use PascalCase",
                "suggestion": match.group(1)[0].upper() + match.group(1)[1:]
            })
        
        # Check function names (should be snake_case)
        func_pattern = r'def\s+([A-Z]\w*)'
        for match in re.finditer(func_pattern, code):
            name = match.group(1)
            # Convert CamelCase to snake_case
            snake_case = re.sub('([a-z0-9])([A-Z])', r'\1_\2', name).lower()
            issues.append({
                "type": "naming",
                "name": name,
                "issue": "Function names should use snake_case",
                "suggestion": snake_case
            })
        
        # Check constant names (should be UPPER_CASE)
        const_pattern = r'^([A-Z][a-z]+\w*)\s*=\s*'
        for match in re.finditer(const_pattern, code, re.MULTILINE):
            name = match.group(1)
            if name.upper() != name:
                issues.append({
                    "type": "naming",
                    "name": name,
                    "issue": "Constants should use UPPER_CASE",
                    "suggestion": name.upper()
                })
        
        return {
            "has_issues": len(issues) > 0,
            "issues": issues
        }