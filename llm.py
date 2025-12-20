"""
LLM Configuration
Ollama integration for Qwen 2.5 4B model
"""
from langchain_ollama import ChatOllama

def get_llm(model: str = "qwen3:4b", temperature: float = 0.7):
    """
    Initialize and return the Ollama LLM
    
    Args:
        model: Model name (default: qwen2.5:4b)
        temperature: Temperature for response generation
        
    Returns:
        ChatOllama instance
    """
    llm = ChatOllama(
        model=model,
        temperature=temperature,
    )
    return llm


# Create default LLM instance
llm = get_llm()