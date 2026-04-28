"""
AI Models Package
Contains all AI/ML models for code analysis
"""

from .code_model import CodeModel
from .error_detector import ErrorDetector
from .code_explainer import CodeExplainer
from .suggestion_model import SuggestionModel

__all__ = [
    'CodeModel',
    'ErrorDetector',
    'CodeExplainer',
    'SuggestionModel'
]

# Model registry
MODEL_REGISTRY = {
    "code_model": CodeModel,
    "error_detector": ErrorDetector,
    "code_explainer": CodeExplainer,
    "suggestion_model": SuggestionModel
}

def get_model(model_name: str):
    """Get model class by name"""
    if model_name not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model: {model_name}")
    return MODEL_REGISTRY[model_name]()