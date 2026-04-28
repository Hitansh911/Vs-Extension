from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List
import re

router = APIRouter(prefix="/code", tags=["Code Explanation"])

class CodeRequest(BaseModel):
    code: str
    language: str = "python"

@router.post("/explain")
async def explain_code(request: CodeRequest):
    """
    Explain code in the simplest way possible - like teaching a complete beginner
    """
    try:
        code = request.code
        lines = code.split('\n')
        
        explanations = []
        
        for line_num, line in enumerate(lines, 1):
            explanation = explain_this_line(line, line_num)
            explanations.append(explanation)
        
        # Create a very simple summary
        total_lines = len([l for l in lines if l.strip() and not l.strip().startswith('#')])
        functions = [l for l in lines if l.strip().startswith('def ')]
        
        if functions:
            summary = f"This program has {total_lines} lines of code and contains {len(functions)} function(s)."
        else:
            summary = f"This is a simple program with {total_lines} lines of code."
        
        return {
            "success": True,
            "summary": summary,
            "explanations": explanations
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def explain_this_line(line: str, line_number: int) -> Dict:
    """
    Explain a single line in the SIMPLEST possible way
    """
    stripped = line.strip()
    
    # Empty line
    if not stripped:
        return {
            "line": line_number,
            "code": "(empty line)",
            "what_it_does": "This is just an empty space to make the code easier to read",
            "simple_example": "Like leaving a blank line between paragraphs in a book",
            "emoji": "📄"
        }
    
    # Comment line
    if stripped.startswith('#'):
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": f"This is a note that says: '{stripped[1:].strip()}'. The computer ignores this completely.",
            "simple_example": "Like writing a reminder note to yourself",
            "emoji": "📝"
        }
    
    # Function definition
    if stripped.startswith('def '):
        match = re.match(r'def\s+(\w+)\s*\((.*?)\)', stripped)
        if match:
            func_name = match.group(1)
            params = match.group(2)
            
            if params:
                return {
                    "line": line_number,
                    "code": stripped,
                    "what_it_does": f"CREATES a new tool called '{func_name}' that needs {params} to work",
                    "simple_example": f"Like creating a recipe for '{func_name}' - you write it once, use it many times",
                    "emoji": "🔧"
                }
            else:
                return {
                    "line": line_number,
                    "code": stripped,
                    "what_it_does": f"CREATES a new tool called '{func_name}' that needs nothing to work",
                    "simple_example": f"Like writing down instructions for how to do '{func_name}'",
                    "emoji": "🔧"
                }
    
    # Return statement
    if stripped.startswith('return '):
        value = stripped[7:]
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": f"GIVES BACK the answer: {value}",
            "simple_example": "Like when you ask someone a question and they give you an answer back",
            "emoji": "📤"
        }
    
    # Print statement
    if stripped.startswith('print('):
        content = stripped[6:-1] if stripped.endswith(')') else stripped[6:]
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": f"SHOWS this on the screen: {content}",
            "simple_example": "Like the computer is telling you something out loud",
            "emoji": "💬"
        }
    
    # If statement
    if stripped.startswith('if '):
        condition = stripped[3:].rstrip(':')
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": f"CHECKS if this is true: '{condition}'. If yes, runs the code below it",
            "simple_example": "Like asking: Is it raining? If YES, take an umbrella",
            "emoji": "🤔"
        }
    
    # Elif statement
    if stripped.startswith('elif '):
        condition = stripped[5:].rstrip(':')
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": f"If the previous check was false, CHECKS if THIS is true: '{condition}'",
            "simple_example": "Like saying: If it's not raining, is it snowing instead?",
            "emoji": "🤔"
        }
    
    # Else statement
    if stripped == 'else:':
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": "If nothing above was true, does THIS action instead",
            "simple_example": "Like saying: If nothing else works, just do this",
            "emoji": "👉"
        }
    
    # For loop
    if stripped.startswith('for '):
        match = re.match(r'for\s+(\w+)\s+in\s+(.+):', stripped)
        if match:
            var = match.group(1)
            collection = match.group(2)
            return {
                "line": line_number,
                "code": stripped,
                "what_it_does": f"Goes through EACH item in {collection} one by one and does something with it",
                "simple_example": f"Like checking each item on a shopping list one at a time",
                "emoji": "🔄"
            }
    
    # While loop
    if stripped.startswith('while '):
        condition = stripped[6:].rstrip(':')
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": f"KEEPS DOING something as long as '{condition}' is true. Stops when it becomes false",
            "simple_example": "Like stirring soup while it's cooking. Stop when it's done",
            "emoji": "🔄"
        }
    
    # Import statement
    if stripped.startswith('import ') or stripped.startswith('from '):
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": "BRINGS IN ready-made tools so you don't have to create everything yourself",
            "simple_example": "Like borrowing a calculator instead of doing math by hand",
            "emoji": "📥"
        }
    
    # Variable assignment
    if ' = ' in stripped:
        parts = stripped.split(' = ', 1)
        var_name = parts[0].strip()
        value = parts[1].strip()
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": f"STORES '{value}' in a container named '{var_name}' for later use",
            "simple_example": f"Like putting '{value}' in a box labeled '{var_name}'",
            "emoji": "📦"
        }
    
    # List operations
    if '.append(' in stripped:
        return {
            "line": line_number,
            "code": stripped,
            "what_it_does": "ADDS something to the end of a list",
            "simple_example": "Like adding one more item to your shopping list",
            "emoji": "➕"
        }
    
    # Function call (anything with parentheses that's not already caught)
    if '(' in stripped and ')' in stripped:
        func_name = stripped.split('(')[0].strip()
        if func_name and not func_name[0].isdigit():
            return {
                "line": line_number,
                "code": stripped,
                "what_it_does": f"RUNS a function named '{func_name}' to do a specific job",
                "simple_example": f"Like pressing a button to make something happen",
                "emoji": "▶️"
            }
    
    # Default - any other line
    return {
        "line": line_number,
        "code": stripped,
        "what_it_does": f"This line tells the computer to do: {stripped}",
        "simple_example": "A simple instruction for the computer",
        "emoji": "⚡"
    }