import functools
import time
import hashlib
import re
from typing import Dict, List, Optional, Any, Callable
import logging

logger = logging.getLogger(__name__)

def format_code(code: str, language: str = "python") -> str:
    """Format code with proper indentation and spacing"""
    lines = code.split('\n')
    formatted = []
    indent_level = 0
    
    for line in lines:
        stripped = line.strip()
        
        if not stripped:
            formatted.append('')
            continue
        
        # Decrease indent for closing statements
        if any(stripped.startswith(kw) for kw in ['}', ']', ')',
               'else:', 'elif', 'except:', 'finally:']):
            indent_level = max(0, indent_level - 1)
        
        # Add indentation
        formatted.append(' ' * (indent_level * 4) + stripped)
        
        # Increase indent for opening statements
        if any(stripped.endswith(kw) for kw in [':', '{', '[', '(']):
            indent_level += 1
    
    return '\n'.join(formatted)

def detect_language(code: str) -> str:
    """Detect programming language from code"""
    patterns = {
        'python': [r'def\s+\w+\s*\(', r'import\s+\w+', r'print\s*\(', r'elif\s+'],
        'javascript': [r'function\s+\w+', r'const\s+\w+', r'console\.log', r'=>' ],
        'java': [r'public\s+class', r'System\.out\.print', r'private\s+\w+'],
        'cpp': [r'#include', r'std::', r'cout\s*<<', r'int\s+main'],
        'ruby': [r'def\s+\w+', r'end\s*$', r'puts\s+', r'\.each\s+do'],
        'go': [r'func\s+\w+', r'package\s+\w+', r'fmt\.Println']
    }
    
    scores = {}
    for language, patterns_list in patterns.items():
        score = sum(len(re.findall(pattern, code)) for pattern in patterns_list)
        scores[language] = score
    
    if scores:
        best_match = max(scores, key=scores.get)
        if scores[best_match] > 0:
            return best_match
    
    return 'unknown'

def sanitize_input(text: str, max_length: int = 10000) -> str:
    """Sanitize user input"""
    if not text:
        return ""
    
    # Remove null bytes
    text = text.replace('\x00', '')
    
    # Normalize line endings
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    
    # Remove control characters (except newlines and tabs)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    
    # Limit length
    if len(text) > max_length:
        text = text[:max_length] + '\n# ... (truncated)'
    
    return text.strip()

def chunk_code(code: str, max_chunk_size: int = 500) -> List[str]:
    """Split code into manageable chunks"""
    if len(code) <= max_chunk_size:
        return [code]
    
    chunks = []
    lines = code.split('\n')
    current_chunk = []
    current_size = 0
    
    for line in lines:
        line_size = len(line) + 1  # +1 for newline
        
        if current_size + line_size > max_chunk_size and current_chunk:
            chunks.append('\n'.join(current_chunk))
            current_chunk = []
            current_size = 0
        
        current_chunk.append(line)
        current_size += line_size
    
    if current_chunk:
        chunks.append('\n'.join(current_chunk))
    
    return chunks

def timer(func: Callable) -> Callable:
    """Decorator to measure function execution time"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        execution_time = end_time - start_time
        logger.debug(f"{func.__name__} took {execution_time:.3f} seconds")
        
        # Store execution time in result if it's a dict
        if isinstance(result, dict):
            result['execution_time'] = execution_time
        
        return result
    return wrapper

def retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """Decorator to retry function on failure"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempts = 0
            current_delay = delay
            
            while attempts < max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempts += 1
                    if attempts == max_attempts:
                        raise e
                    
                    logger.warning(
                        f"Attempt {attempts} failed for {func.__name__}: {e}. "
                        f"Retrying in {current_delay:.1f}s..."
                    )
                    
                    time.sleep(current_delay)
                    current_delay *= backoff
            
            return None
        return wrapper
    return decorator

def generate_hash(data: str) -> str:
    """Generate SHA-256 hash of data"""
    return hashlib.sha256(data.encode()).hexdigest()

def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate string to max length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

def safe_json_loads(text: str, default: Any = None) -> Any:
    """Safely parse JSON string"""
    import json
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default

def merge_dicts(*dicts: Dict) -> Dict:
    """Merge multiple dictionaries, later values override earlier ones"""
    result = {}
    for d in dicts:
        if d:
            result.update(d)
    return result

def extract_code_blocks(text: str) -> List[Dict]:
    """Extract code blocks from markdown text"""
    blocks = []
    
    # Find fenced code blocks
    pattern = r'```(\w+)?\n(.*?)```'
    for match in re.finditer(pattern, text, re.DOTALL):
        blocks.append({
            "language": match.group(1) or "unknown",
            "code": match.group(2).strip(),
            "type": "fenced"
        })
    
    # Find inline code
    pattern = r'`([^`]+)`'
    for match in re.finditer(pattern, text):
        code = match.group(1).strip()
        if len(code) > 5:  # Only capture meaningful inline code
            blocks.append({
                "language": detect_language(code),
                "code": code,
                "type": "inline"
            })
    
    return blocks

def pluralize(word: str, count: int) -> str:
    """Simple pluralization"""
    if count == 1:
        return f"{count} {word}"
    
    if word.endswith('s'):
        return f"{count} {word}es"
    elif word.endswith('y'):
        return f"{count} {word[:-1]}ies"
    else:
        return f"{count} {word}s"

def calculate_percentage(part: int, total: int) -> float:
    """Calculate percentage safely"""
    if total == 0:
        return 0.0
    return round((part / total) * 100, 2)

def get_file_extension(filename: str) -> str:
    """Get file extension"""
    return filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''

def is_valid_url(url: str) -> bool:
    """Check if URL is valid"""
    pattern = r'^https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
    return bool(re.match(pattern, url))