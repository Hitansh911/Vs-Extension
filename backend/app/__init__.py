"""
AI Code Explainer Application Package
A comprehensive AI-powered code explanation and visualization system
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__description__ = "AI-powered code explanation and visualization"

from app.config.settings import settings

# Application metadata
app_metadata = {
    "name": "AI Code Explainer",
    "version": __version__,
    "description": __description__,
    "api_prefix": "/api/v1",
    "debug": settings.DEBUG,
    "supported_languages": [
        "python", "javascript", "typescript", 
        "java", "cpp", "ruby", "go"
    ],
    "features": [
        "error_detection",
        "code_explanation", 
        "code_suggestions",
        "comment_generation",
        "visualization",
        "code_rewriting"
    ]
}

# Logging configuration
import logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)
logger.info(f"AI Code Explainer v{__version__} initialized")