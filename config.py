"""
Configuration settings for the HR App.
"""
import os
from typing import Optional
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


@dataclass
class AppConfig:
    """Application configuration settings"""
    
    # OpenAI Configuration
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"
    openai_temperature: float = 0.7
    
    # Application Settings
    min_content_length: int = 50
    success_score_threshold: int = 85
    failure_score_threshold: int = 45
    
    # File Processing
    max_file_size_mb: int = 10
    supported_file_types: tuple = (".pdf", ".txt", ".docx")
    
    def __post_init__(self):
        """Initialize configuration from environment variables"""
        # Load OpenAI settings from environment
        if not self.openai_api_key:
            self.openai_api_key = os.getenv('OPENAI_API_KEY')
        
        # Override with environment variables if present
        if os.getenv('OPENAI_MODEL'):
            self.openai_model = os.getenv('OPENAI_MODEL')
        
        if os.getenv('OPENAI_TEMPERATURE'):
            try:
                self.openai_temperature = float(os.getenv('OPENAI_TEMPERATURE'))
            except ValueError:
                pass  # Keep default if invalid value
    
    def validate(self) -> bool:
        """Validate configuration settings"""
        if not self.openai_api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable.")
        
        if not (0 <= self.openai_temperature <= 2):
            raise ValueError("OpenAI temperature must be between 0 and 2")
        
        if self.min_content_length < 10:
            raise ValueError("Minimum content length must be at least 10 characters")
        
        return True


# Global configuration instance
config = AppConfig()
