"""
Common utility functions for execution scripts.
Provides file operations, logging, and error handling.
"""

import os
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, Optional


# Configure logging
def setup_logging(name: str, level: int = logging.INFO) -> logging.Logger:
    """
    Set up logging with consistent format.
    
    Args:
        name: Logger name (typically __name__)
        level: Logging level (default: INFO)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger


# File operations
def ensure_dir(path: str) -> Path:
    """
    Ensure directory exists, create if it doesn't.
    
    Args:
        path: Directory path
    
    Returns:
        Path object
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def read_json(filepath: str) -> Dict[str, Any]:
    """
    Read JSON file.
    
    Args:
        filepath: Path to JSON file
    
    Returns:
        Parsed JSON data
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_json(filepath: str, data: Dict[str, Any], indent: int = 2) -> None:
    """
    Write data to JSON file.
    
    Args:
        filepath: Path to JSON file
        data: Data to write
        indent: JSON indentation (default: 2)
    """
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)


def get_tmp_path(filename: str) -> Path:
    """
    Get path in .tmp directory.
    
    Args:
        filename: Name of file
    
    Returns:
        Path object in .tmp directory
    """
    tmp_dir = ensure_dir('.tmp')
    return tmp_dir / filename


# Environment variables
def load_env_var(key: str, required: bool = True) -> Optional[str]:
    """
    Load environment variable.
    
    Args:
        key: Environment variable name
        required: Whether variable is required
    
    Returns:
        Environment variable value or None
    
    Raises:
        ValueError: If required variable is not set
    """
    value = os.getenv(key)
    if required and not value:
        raise ValueError(f"Required environment variable '{key}' is not set")
    return value


# Error handling
class ExecutionError(Exception):
    """Base exception for execution errors."""
    pass


def safe_execute(func, *args, logger: Optional[logging.Logger] = None, **kwargs) -> Any:
    """
    Execute function with error handling and logging.
    
    Args:
        func: Function to execute
        *args: Positional arguments
        logger: Logger instance (optional)
        **kwargs: Keyword arguments
    
    Returns:
        Function result
    
    Raises:
        ExecutionError: If function execution fails
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        error_msg = f"Error executing {func.__name__}: {str(e)}"
        if logger:
            logger.error(error_msg, exc_info=True)
        raise ExecutionError(error_msg) from e


# Timestamp utilities
def get_timestamp(format: str = "%Y%m%d_%H%M%S") -> str:
    """
    Get current timestamp as formatted string.
    
    Args:
        format: strftime format string
    
    Returns:
        Formatted timestamp
    """
    return datetime.now().strftime(format)
