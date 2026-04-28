import torch
import torch.nn as nn
from transformers import AutoModelForCausalLM, AutoTokenizer
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)

class CodeModel:
    """Main AI model for code understanding and analysis"""
    
    def __init__(self, model_name: str = "codellama/CodeLlama-7b-Instruct-hf"):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logger.info(f"Using device: {self.device}")
        
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map="auto" if torch.cuda.is_available() else None
            )
            logger.info(f"Model {model_name} loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise
    
    def generate_response(
        self, 
        prompt: str, 
        max_length: int = 512,
        temperature: float = 0.7
    ) -> str:
        """Generate response from the model"""
        try:
            inputs = self.tokenizer(
                prompt, 
                return_tensors="pt",
                truncation=True,
                max_length=max_length
            ).to(self.device)
            
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_length=max_length,
                    temperature=temperature,
                    do_sample=True,
                    top_p=0.95,
                    pad_token_id=self.tokenizer.eos_token_id
                )
            
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return response[len(prompt):]  # Remove the prompt from response
            
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            raise
    
    def analyze_code_structure(self, code: str) -> Dict:
        """Analyze the structure and complexity of code"""
        lines = code.split('\n')
        
        analysis = {
            "total_lines": len(lines),
            "functions": [],
            "classes": [],
            "imports": [],
            "variables": [],
            "complexity_score": 0
        }
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            
            # Detect functions
            if line.startswith('def '):
                func_name = line.split('def ')[1].split('(')[0]
                analysis["functions"].append({
                    "name": func_name,
                    "line": i
                })
            
            # Detect classes
            elif line.startswith('class '):
                class_name = line.split('class ')[1].split(':')[0].split('(')[0]
                analysis["classes"].append({
                    "name": class_name,
                    "line": i
                })
            
            # Detect imports
            elif line.startswith('import ') or line.startswith('from '):
                analysis["imports"].append({
                    "statement": line,
                    "line": i
                })
        
        # Calculate complexity score
        analysis["complexity_score"] = self._calculate_complexity(code)
        
        return analysis
    
    def _calculate_complexity(self, code: str) -> int:
        """Calculate code complexity score"""
        complexity = 0
        complexity_keywords = [
            'if ', 'elif ', 'else:',
            'for ', 'while ',
            'try:', 'except',
            'and ', 'or ',
            'lambda'
        ]
        
        for keyword in complexity_keywords:
            complexity += code.count(keyword)
        
        return complexity