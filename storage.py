"""
Storage utilities for handling uploaded files
"""
import os
from pathlib import Path
import shutil

# Create data directory
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def save_uploaded_file(file, filename: str) -> str:
    """
    Save uploaded file to data directory
    
    Args:
        file: File object
        filename: Name of the file
        
    Returns:
        str: Path to saved file
    """
    file_path = DATA_DIR / filename
    
    # Save the file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file, buffer)
    
    return str(file_path)


def get_file_path(filename: str) -> str:
    """
    Get full path for a filename
    
    Args:
        filename: Name of the file
        
    Returns:
        str: Full path to file
    """
    return str(DATA_DIR / filename)


def file_exists(filename: str) -> bool:
    """
    Check if file exists in storage
    
    Args:
        filename: Name of the file
        
    Returns:
        bool: True if file exists
    """
    return (DATA_DIR / filename).exists()


def list_files() -> list:
    """
    List all stored files
    
    Returns:
        list: List of filenames
    """
    if not DATA_DIR.exists():
        return []
    return [f.name for f in DATA_DIR.iterdir() if f.is_file()]


def delete_file(filename: str) -> bool:
    """
    Delete a file from storage
    
    Args:
        filename: Name of the file
        
    Returns:
        bool: True if deleted successfully
    """
    file_path = DATA_DIR / filename
    if file_path.exists():
        file_path.unlink()
        return True
    return False