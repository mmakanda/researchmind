"""
Configuration file for ResearchMind AI Agent
Centralizes all settings and API configurations
"""
import os
from dotenv import load_dotenv

load_dotenv()

# API Keys (Get free at respective websites)
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Model Configuration
# Why Llama 3.1 70B: Best open-source model, great reasoning, fast on Groq
LLM_MODEL = "llama-3.3-70b-versatile"
LLM_TEMPERATURE = 0.1  # Low for factual research
LLM_MAX_TOKENS = 8000  # Groq allows up to 8k

# Embedding Model (local, no API costs)
# Why all-MiniLM-L6-v2: Fast, good quality, 384 dimensions (efficient)
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Vector Database
QDRANT_PATH = "./qdrant_storage"  # Local storage
QDRANT_COLLECTION = "research_memory"
VECTOR_SIZE = 384  # Matches embedding model

# Search Configuration
MAX_SEARCH_RESULTS = 5  # Balance between coverage and cost
SEARCH_DEPTH = "advanced"  # Tavily search depth

# Agent Configuration
MAX_ITERATIONS = 10  # Prevent infinite loops
RECURSION_LIMIT = 25  # LangGraph recursion limit

# Document Processing
MAX_DOC_SIZE_MB = 10  # Maximum document size to process
CHUNK_SIZE = 1000  # Token chunks for processing
CHUNK_OVERLAP = 200  # Overlap for context preservation

# Session Management
SESSION_TIMEOUT_HOURS = 24

# Validate required environment variables
def validate_config():
    """Ensure all required API keys are present"""
    required = {
        "GROQ_API_KEY": GROQ_API_KEY,
        "TAVILY_API_KEY": TAVILY_API_KEY
    }
    
    missing = [k for k, v in required.items() if not v]
    
    if missing:
        raise ValueError(
            f"Missing required environment variables: {', '.join(missing)}\n"
            f"Please set them in your .env file or environment"
        )
    
    return True
class Config:
    GROQ_API_KEY: str
    TAVILY_API_KEY: str
    LLM_MODEL: str
    LLM_TEMPERATURE: float

def get_config() -> Config:
    validate_config()
    return Config(
        GROQ_API_KEY=GROQ_API_KEY,
        TAVILY_API_KEY=TAVILY_API_KEY,
        LLM_MODEL=LLM_MODEL,
        LLM_TEMPERATURE=LLM_TEMPERATURE,
    )
# Why this configuration approach:
# - Environment variables: Secure, don't commit secrets
# - Centralized config: Easy to modify, clear documentation
# - Validation: Fail fast with clear error messages
# - Comments: Future you (and recruiters) will thank you
