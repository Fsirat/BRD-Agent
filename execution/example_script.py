#!/usr/bin/env python3
"""
Example Execution Script for DOE System

This script demonstrates the standard pattern for deterministic execution scripts.
Key principles:
- Load configuration from environment variables
- Implement clear error handling
- Log all important actions
- Be idempotent where possible
- Return clear success/failure status
"""

import os
import sys
import logging
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('.tmp/execution.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def validate_environment():
    """
    Validate that all required environment variables are set.
    Fail fast if configuration is incomplete.
    """
    required_vars = [
        # 'API_KEY',  # Uncomment and add your required variables
        # 'DATABASE_URL',
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        return False
    
    return True


def main():
    """
    Main execution function.
    
    Returns:
        int: Exit code (0 for success, 1 for failure)
    """
    logger.info("Starting example script execution")
    
    # Validate environment
    if not validate_environment():
        logger.error("Environment validation failed")
        return 1
    
    try:
        # Example: Process some data
        logger.info("Processing data...")
        
        # Your deterministic logic here
        # Example operations:
        # - Call APIs
        # - Process files
        # - Transform data
        # - Write outputs
        
        result = {
            'status': 'success',
            'timestamp': datetime.now().isoformat(),
            'message': 'Example script completed successfully'
        }
        
        logger.info(f"Execution completed: {result}")
        
        # Write results to temporary file if needed
        output_path = Path('.tmp') / 'example_output.txt'
        output_path.write_text(f"Execution completed at {result['timestamp']}\n")
        
        return 0
        
    except Exception as e:
        logger.error(f"Execution failed: {str(e)}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
