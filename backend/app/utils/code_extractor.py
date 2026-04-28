import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import re
import json
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class CodeSnippet:
    code: str
    language: str
    page: int
    context: str
    line_numbers: Tuple[int, int]
    metadata: Dict

class CodeExtractor:
    """Extract code snippets and explanations from various sources"""
    
    def __init__(self):
        self.language_patterns = self._load_language_patterns()
        self.code_indicators = [
            'def ', 'class ', 'import ', 'from ',
            'function', 'var ', 'let ', 'const ',
            'public', 'private', 'protected',
            '{', '}', ';', '=>'
        ]
    
    def extract_from_pdf(self, pdf_path: str) -> Dict:
        """Extract code and explanations from PDF books"""
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF not found: {pdf_path}")
        
        doc = fitz.open(pdf_path)
        extracted_data = {
            "code_snippets": [],
            "explanations": [],
            "error_examples": [],
            "exercises": [],
            "metadata": {
                "total_pages": len(doc),
                "title": doc.metadata.get('title', 'Unknown'),
                "author": doc.metadata.get('author', 'Unknown')
            }
        }
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            
            # Extract text blocks
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if "lines" in block:
                    text = " ".join([
                        span["text"] 
                        for line in block["lines"] 
                        for span in line["spans"]
                    ])
                    
                    # Check if block contains code
                    if self._is_code_block(text):
                        snippet = self._extract_code_snippet(text, page_num)
                        if snippet:
                            extracted_data["code_snippets"].append(snippet)
                    
                    # Check if block contains error examples
                    elif self._is_error_example(text):
                        error_example = self._extract_error_example(text, page_num)
                        if error_example:
                            extracted_data["error_examples"].append(error_example)
                    
                    # Check if block contains explanations
                    elif self._is_explanation(text):
                        explanation = self._extract_explanation(text, page_num)
                        if explanation:
                            extracted_data["explanations"].append(explanation)
        
        doc.close()
        return extracted_data
    
    def extract_from_text(self, text: str) -> List[CodeSnippet]:
        """Extract code snippets from plain text"""
        snippets = []
        
        # Find code blocks enclosed in triple backticks
        pattern = r'```(\w+)?\n(.*?)```'
        matches = re.finditer(pattern, text, re.DOTALL)
        
        for i, match in enumerate(matches):
            language = match.group(1) or self._detect_language(match.group(2))
            code = match.group(2).strip()
            
            snippets.append(CodeSnippet(
                code=code,
                language=language,
                page=0,
                context=text[max(0, match.start()-100):match.end()+100],
                line_numbers=(1, len(code.split('\n'))),
                metadata={"index": i, "source": "text"}
            ))
        
        # Find inline code
        inline_pattern = r'`([^`]+)`'
        for match in re.finditer(inline_pattern, text):
            code = match.group(1).strip()
            if self._looks_like_code(code):
                snippets.append(CodeSnippet(
                    code=code,
                    language=self._detect_language(code),
                    page=0,
                    context=text[max(0, match.start()-50):match.end()+50],
                    line_numbers=(1, 1),
                    metadata={"index": len(snippets), "source": "inline"}
                ))
        
        return snippets
    
    def extract_from_image(self, image_path: str) -> Optional[str]:
        """Extract code from images using OCR"""
        try:
            image = Image.open(image_path)
            
            # Preprocess image for better OCR
            image = self._preprocess_image(image)
            
            # Extract text using OCR
            text = pytesseract.image_to_string(image, config='--psm 6')
            
            # Clean and format extracted text
            formatted_text = self._format_extracted_text(text)
            
            return formatted_text
        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            return None
    
    def extract_from_github(self, repo_url: str) -> Dict:
        """Extract code from GitHub repository"""
        # This would require GitHub API integration
        # Placeholder for future implementation
        return {"message": "GitHub extraction not yet implemented"}
    
    def _is_code_block(self, text: str) -> bool:
        """Determine if text block contains code"""
        # Count code indicators
        indicator_count = sum(
            text.count(indicator) 
            for indicator in self.code_indicators
        )
        
        # Check for code-like patterns
        has_indentation = bool(re.search(r'^\s{2,}', text, re.MULTILINE))
        has_special_chars = bool(re.search(r'[{}();\[\]]', text))
        has_keywords = bool(re.search(
            r'\b(def|class|function|var|let|const|import|return|if|for|while)\b',
            text
        ))
        
        # Score the likelihood of being code
        score = (
            indicator_count * 2 +
            has_indentation * 3 +
            has_special_chars * 2 +
            has_keywords * 3
        )
        
        # Additional checks for false positives
        if text.startswith('Chapter') or text.startswith('Section'):
            return False
        
        return score >= 5
    
    def _is_explanation(self, text: str) -> bool:
        """Check if text is a code explanation"""
        explanation_indicators = [
            'means', 'explains', 'represents',
            'this code', 'the function', 'the variable',
            'for example', 'such as', 'in other words'
        ]
        
        has_indicators = any(ind in text.lower() for ind in explanation_indicators)
        is_not_code = not self._is_code_block(text)
        is_long_enough = len(text.split()) > 10
        
        return has_indicators and is_not_code and is_long_enough
    
    def _is_error_example(self, text: str) -> bool:
        """Check if text contains error examples"""
        error_indicators = [
            'Error:', 'Exception:', 'Traceback',
            'TypeError', 'ValueError', 'SyntaxError',
            'error occurs', 'raises an error',
            'causes an error', 'throws'
        ]
        
        return any(ind in text for ind in error_indicators)
    
    def _extract_code_snippet(self, text: str, page: int) -> Optional[Dict]:
        """Extract structured code snippet"""
        lines = text.split('\n')
        code_lines = []
        explanation_lines = []
        in_code = False
        
        for line in lines:
            if any(indicator in line for indicator in self.code_indicators):
                in_code = True
                code_lines.append(line)
            elif in_code and line.strip():
                code_lines.append(line)
            else:
                if in_code:
                    in_code = False
                if line.strip():
                    explanation_lines.append(line)
        
        if code_lines:
            code = '\n'.join(code_lines)
            return {
                "code": code,
                "language": self._detect_language(code),
                "page": page,
                "context": '\n'.join(explanation_lines[:3]),
                "line_count": len(code_lines)
            }
        
        return None
    
    def _extract_error_example(self, text: str, page: int) -> Optional[Dict]:
        """Extract error examples from text"""
        # Find error code
        error_match = re.search(
            r'(?:Error|Exception):\s*(.*?)(?:\n|$)',
            text,
            re.IGNORECASE
        )
        
        if error_match:
            error_message = error_match.group(1).strip()
            
            # Find the problematic code
            code_lines = []
            for line in text.split('\n'):
                if any(ind in line for ind in self.code_indicators):
                    code_lines.append(line.strip())
            
            return {
                "error_type": error_message.split(':')[0] if ':' in error_message else error_message,
                "error_message": error_message,
                "problematic_code": '\n'.join(code_lines),
                "explanation": text,
                "page": page
            }
        
        return None
    
    def _extract_explanation(self, text: str, page: int) -> Dict:
        """Extract explanation from text"""
        # Extract code references
        code_references = re.findall(r'`([^`]+)`', text)
        
        # Extract key concepts
        concepts = re.findall(
            r'\b(function|variable|class|method|module|package|library|framework)\b',
            text,
            re.IGNORECASE
        )
        
        return {
            "text": text.strip(),
            "page": page,
            "code_references": code_references,
            "concepts": list(set(concepts)),
            "length": len(text.split())
        }
    
    def _detect_language(self, code: str) -> str:
        """Detect programming language from code"""
        patterns = {
            'python': [
                r'def\s+\w+\s*\(', r'import\s+\w+', r'from\s+\w+\s+import',
                r'print\s*\(', r'elif\s+', r'None', r'True', r'False',
                r'self\.', r'__init__'
            ],
            'javascript': [
                r'function\s+\w+\s*\(', r'const\s+\w+\s*=', r'let\s+\w+\s*=',
                r'var\s+\w+\s*=', r'console\.log', r'=>', r'document\.',
                r'require\(', r'module\.exports'
            ],
            'java': [
                r'public\s+(static\s+)?void', r'System\.out\.print',
                r'class\s+\w+\s*{', r'private\s+\w+', r'protected\s+\w+',
                r'@Override', r'new\s+\w+\s*\('
            ],
            'cpp': [
                r'#include\s*<', r'std::', r'cout\s*<<', r'cin\s*>>',
                r'int\s+main\s*\(', r'vector\s*<', r'template\s*<'
            ]
        }
        
        scores = {}
        for language, patterns_list in patterns.items():
            score = sum(len(re.findall(pattern, code)) for pattern in patterns_list)
            scores[language] = score
        
        if scores:
            return max(scores, key=scores.get)
        
        return 'unknown'
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR"""
        # Convert to grayscale
        image = image.convert('L')
        
        # Increase contrast
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)
        
        # Threshold to binary
        image = image.point(lambda x: 0 if x < 128 else 255, '1')
        
        return image
    
    def _format_extracted_text(self, text: str) -> str:
        """Format text extracted via OCR"""
        # Remove common OCR artifacts
        text = re.sub(r'[|]', '', text)
        text = re.sub(r'\s+', ' ', text)
        
        # Fix common code patterns
        text = re.sub(r'(\w)\s*\.\s*(\w)', r'\1.\2', text)
        text = re.sub(r'(\w)\s*\(\s*', r'\1(', text)
        
        return text.strip()
    
    def _load_language_patterns(self) -> Dict:
        """Load language detection patterns"""
        return {
            'python': {
                'keywords': ['def', 'class', 'import', 'from', 'if', 'elif', 'else',
                           'for', 'while', 'try', 'except', 'with', 'as', 'return'],
                'operators': ['+', '-', '*', '/', '=', '==', '!=', '<', '>', 'in', 'is'],
                'builtins': ['print', 'len', 'range', 'list', 'dict', 'set', 'tuple']
            }
        }
    
    def _looks_like_code(self, text: str) -> bool:
        """Quick check if text looks like code"""
        # Has parentheses or brackets
        has_brackets = bool(re.search(r'[(){}\[\]]', text))
        
        # Has operators
        has_operators = bool(re.search(r'[+\-*/=<>!]', text))
        
        # Has common code patterns
        has_patterns = bool(re.search(
            r'\w+\.\w+|=>|::|->|#include|import |def |function',
            text
        ))
        
        return has_brackets or has_operators or has_patterns