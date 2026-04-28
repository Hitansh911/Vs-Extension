"""
Services Package
Business logic layer for the application
"""

from .code_parser import CodeParser
from .visualization_service import VisualizationService
from .explanation_generator import ExplanationGenerator
from .code_analyzer import CodeAnalyzer
from .error_handler import ErrorHandler
from .cache_service import CacheService

__all__ = [
    'CodeParser',
    'VisualizationService',
    'ExplanationGenerator',
    'CodeAnalyzer',
    'ErrorHandler',
    'CacheService'
]

# Service initialization helpers
def initialize_services():
    """Initialize all services"""
    services = {
        "parser": CodeParser(),
        "visualization": VisualizationService(),
        "explanation": ExplanationGenerator(),
        "analyzer": CodeAnalyzer(),
        "error_handler": ErrorHandler(),
        "cache": CacheService()
    }
    return services