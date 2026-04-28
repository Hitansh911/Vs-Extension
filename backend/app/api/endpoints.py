from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Optional
import re

router = APIRouter()

class CodeRequest(BaseModel):
    code: str
    language: str = "python"

# ========== HEALTH CHECK ==========
@router.get("/health")
async def health():
    return {
        "status": "healthy",
        "message": "AI Code Explainer API is running!",
        "endpoints": [
            "POST /api/v1/code/analyze",
            "POST /api/v1/code/explain",
            "POST /api/v1/code/detect-errors",
            "POST /api/v1/code/visualize"
        ]
    }

# ========== ANALYZE CODE ==========
@router.post("/code/analyze")
async def analyze(request: CodeRequest):
    try:
        code = request.code
        lines = code.split('\n')
        
        functions = []
        classes = []
        imports = []
        variables = []
        
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            if stripped.startswith('def '):
                match = re.match(r'def\s+(\w+)\s*\(', stripped)
                if match:
                    functions.append({"name": match.group(1), "line": i})
            elif stripped.startswith('class '):
                match = re.match(r'class\s+(\w+)', stripped)
                if match:
                    classes.append({"name": match.group(1), "line": i})
            elif stripped.startswith('import ') or stripped.startswith('from '):
                imports.append({"statement": stripped, "line": i})
            elif ' = ' in stripped and not stripped.startswith('if '):
                var_name = stripped.split(' = ')[0].strip()
                variables.append({"name": var_name, "line": i})
        
        return {
            "success": True,
            "analysis": {
                "total_lines": len(lines),
                "code_lines": len([l for l in lines if l.strip() and not l.strip().startswith('#')]),
                "comment_lines": len([l for l in lines if l.strip().startswith('#')]),
                "empty_lines": len([l for l in lines if not l.strip()]),
                "functions": functions,
                "classes": classes,
                "imports": imports,
                "variables": variables
            },
            "errors": [],
            "suggestions": []
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ========== EXPLAIN CODE ==========
@router.post("/code/explain")
async def explain(request: CodeRequest):
    try:
        code = request.code
        lines = code.split('\n')
        explanations = []
        
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            if not stripped:
                explanations.append({
                    "line": i,
                    "code": "(empty line)",
                    "what_it_does": "Empty line for better readability",
                    "simple_example": "Like a space between paragraphs in a book",
                    "emoji": "📄"
                })
            elif stripped.startswith('#'):
                comment = stripped[1:].strip()
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": f"Note to self: {comment}",
                    "simple_example": "A sticky note — the computer ignores it, it's just for you",
                    "emoji": "📝"
                })
            elif stripped.startswith('def '):
                match = re.match(r'def\s+(\w+)\s*\((.*?)\)', stripped)
                if match:
                    name = match.group(1)
                    params = match.group(2).strip()
                    explanations.append({
                        "line": i,
                        "code": stripped,
                        "what_it_does": f"Creates a reusable recipe named '{name}'" + (f" that needs: {params}" if params else ""),
                        "simple_example": f"Like writing a recipe called '{name}' in a cookbook — you can follow it anytime",
                        "emoji": "🔧"
                    })
            elif stripped.startswith('class '):
                match = re.match(r'class\s+(\w+)', stripped)
                if match:
                    name = match.group(1)
                    explanations.append({
                        "line": i,
                        "code": stripped,
                        "what_it_does": f"Creates a blueprint called '{name}'",
                        "simple_example": f"Like a mold for making cookies — '{name}' describes what all cookies look like",
                        "emoji": "🏗️"
                    })
            elif stripped.startswith('return '):
                value = stripped[7:]
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": f"Sends back the answer: {value}",
                    "simple_example": "Like a calculator showing the answer after you press =",
                    "emoji": "📤"
                })
            elif stripped.startswith('print('):
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": "Shows a message on the screen",
                    "simple_example": "Like the computer raising its hand and saying something out loud",
                    "emoji": "💬"
                })
            elif stripped.startswith('if '):
                condition = stripped[3:].rstrip(':')
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": f"Checks if this is true: '{condition}'",
                    "simple_example": "Like asking: Is it raining? If yes, grab an umbrella",
                    "emoji": "🤔"
                })
            elif stripped == 'else:':
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": "Does this when NONE of the conditions above were true",
                    "simple_example": "Like saying: If it's NOT raining, then wear sunglasses instead",
                    "emoji": "👉"
                })
            elif stripped.startswith('elif '):
                condition = stripped[5:].rstrip(':')
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": f"Checks another option: '{condition}'",
                    "simple_example": "Like asking: If not raining, is it snowing?",
                    "emoji": "🤔"
                })
            elif stripped.startswith('for '):
                match = re.match(r'for\s+(\w+)\s+in\s+(.+):', stripped)
                if match:
                    var = match.group(1)
                    collection = match.group(2)
                    explanations.append({
                        "line": i,
                        "code": stripped,
                        "what_it_does": f"Goes through EVERY item in '{collection}', one at a time, calling each one '{var}'",
                        "simple_example": "Like checking every egg in a carton one by one",
                        "emoji": "🔄"
                    })
                else:
                    explanations.append({
                        "line": i,
                        "code": stripped,
                        "what_it_does": "Repeats a set of steps for each item in a group",
                        "simple_example": "Like doing the same thing over and over for a list of items",
                        "emoji": "🔄"
                    })
            elif stripped.startswith('while '):
                condition = stripped[6:].rstrip(':')
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": f"Keeps repeating as long as '{condition}' is true",
                    "simple_example": "Like stirring soup — you keep stirring while it's still cold",
                    "emoji": "🔄"
                })
            elif stripped.startswith('import ') or stripped.startswith('from '):
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": "Borrows ready-made tools from another file",
                    "simple_example": "Like borrowing a calculator instead of doing math by hand",
                    "emoji": "📥"
                })
            elif stripped.startswith('try:'):
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": "Tries to run the next lines — catches problems if something goes wrong",
                    "simple_example": "Like trying a new recipe — you're ready in case it doesn't go perfectly",
                    "emoji": "🛡️"
                })
            elif stripped.startswith('except'):
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": "Handles a problem if the 'try' block above failed",
                    "simple_example": "Like having a backup plan when things go wrong",
                    "emoji": "🚨"
                })
            elif stripped.startswith('raise '):
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": "Intentionally triggers an error to stop and signal a problem",
                    "simple_example": "Like raising your hand to say 'Wait, something is wrong here!'",
                    "emoji": "🚩"
                })
            elif stripped.startswith('lambda '):
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": "Creates a tiny, one-line function on the spot",
                    "simple_example": "Like a quick verbal instruction — 'just double whatever I give you'",
                    "emoji": "⚡"
                })
            elif ' = ' in stripped:
                parts = stripped.split(' = ', 1)
                var_name = parts[0].strip()
                value = parts[1].strip()
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": f"Saves '{value}' into a box labeled '{var_name}'",
                    "simple_example": f"Like writing '{value}' on a sticky note and labeling it '{var_name}'",
                    "emoji": "📦"
                })
            elif '(' in stripped and ')' in stripped:
                func = stripped.split('(')[0].strip()
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": f"Uses the tool called '{func}'",
                    "simple_example": "Like pressing a button to start a machine",
                    "emoji": "▶️"
                })
            else:
                explanations.append({
                    "line": i,
                    "code": stripped,
                    "what_it_does": f"Instruction: {stripped}",
                    "simple_example": "A simple instruction for the computer",
                    "emoji": "⚡"
                })
        
        code_lines = len([l for l in lines if l.strip() and not l.strip().startswith('#')])
        funcs = [l for l in lines if l.strip().startswith('def ')]
        classes = [l for l in lines if l.strip().startswith('class ')]
        
        if classes and funcs:
            summary = f"This code defines {len(classes)} class(es) and {len(funcs)} function(s) across {code_lines} lines."
        elif funcs:
            summary = f"This code has {code_lines} lines and contains {len(funcs)} function(s)."
        else:
            summary = f"This is a simple program with {code_lines} lines of code."
        
        return {
            "success": True,
            "summary": summary,
            "explanations": explanations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ========== DETECT ERRORS ==========
@router.post("/code/detect-errors")
async def detect(request: CodeRequest):
    try:
        code = request.code
        lines = code.split('\n')
        errors = []
        
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            
            if not stripped or stripped.startswith('#'):
                continue

            # ── FIX: Only flag lines that are MISSING the colon ──────────────
            # Match control-flow keywords whose line does NOT end with ':'
            # We also skip lines that end with a backslash (line continuation)
            # and lines that are just the keyword alone (e.g. `else`)
            missing_colon_match = re.match(
                r'^(def|if|elif|else|for|while|class|try|except|finally|with)\b',
                stripped
            )
            if missing_colon_match:
                # The line is valid only if it ends with ':' (ignoring trailing whitespace)
                if not re.search(r':\s*$', stripped):
                    keyword = missing_colon_match.group(1)
                    errors.append({
                        "line": i,
                        "code": stripped,
                        "message": f"Missing colon (:) at the end of '{keyword}' statement",
                        "severity": "error",
                        "fix": f"Add ':' at the end of line {i}  →  {stripped}:"
                    })
                continue  # Don't run other checks on keyword lines

            # ── = instead of == inside if/elif conditions ─────────────────────
            if re.match(r'^(if|elif|while)\b', stripped):
                # Look for a single = that is NOT ==, !=, <=, >=
                if re.search(r'(?<![=!<>])=(?!=)', stripped):
                    errors.append({
                        "line": i,
                        "code": stripped,
                        "message": "Using '=' (assignment) instead of '==' (comparison) in a condition",
                        "severity": "error",
                        "fix": "Change '=' to '==' to check if two things are equal"
                    })
                continue

            # ── print without parentheses (Python 2 style) ───────────────────
            if re.match(r'^print\s+[^\(]', stripped):
                errors.append({
                    "line": i,
                    "code": stripped,
                    "message": "print() needs parentheses in Python 3",
                    "severity": "error",
                    "fix": f"Change to: print({stripped[6:].strip()})"
                })
                continue

            # ── Mixing tabs and spaces ────────────────────────────────────────
            if '\t' in line and '    ' in line:
                errors.append({
                    "line": i,
                    "code": stripped,
                    "message": "Mixed tabs and spaces for indentation",
                    "severity": "warning",
                    "fix": "Use ONLY spaces (4 spaces per indent level) — no tabs"
                })
                continue

            # ── Comparison to True/False using == ────────────────────────────
            if re.search(r'==\s*(True|False)', stripped) or re.search(r'(True|False)\s*==', stripped):
                errors.append({
                    "line": i,
                    "code": stripped,
                    "message": "Avoid comparing with '== True' or '== False'",
                    "severity": "warning",
                    "fix": "Use 'if x:' instead of 'if x == True:', and 'if not x:' instead of 'if x == False:'"
                })
                continue

            # ── Comparison to None using == ───────────────────────────────────
            if re.search(r'==\s*None', stripped) or re.search(r'None\s*==', stripped):
                errors.append({
                    "line": i,
                    "code": stripped,
                    "message": "Use 'is None' instead of '== None'",
                    "severity": "warning",
                    "fix": "Change '== None' to 'is None'"
                })
                continue

            # ── Bare except (catches everything, hides bugs) ──────────────────
            if re.match(r'^except\s*:\s*$', stripped):
                errors.append({
                    "line": i,
                    "code": stripped,
                    "message": "Bare 'except:' catches ALL errors — this can hide bugs",
                    "severity": "warning",
                    "fix": "Use 'except Exception as e:' so you can see what went wrong"
                })
                continue

        return {
            "success": True,
            "has_errors": len(errors) > 0,
            "error_count": len(errors),
            "errors": errors
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))