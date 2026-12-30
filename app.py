#!/usr/bin/env python3
"""
OS³: Open Source Security Studio - Main Application Entry Point

Developed by James Williams (https://jameswil.com)

A comprehensive Flask-based cybersecurity education platform
"""

from app import create_app
import os

def main():
    """Main application entry point"""
    # Ensure upload directory exists
    os.makedirs('uploads', exist_ok=True)
    
    # Create Flask app using factory pattern
    app = create_app()
    
    # Run the application
    if __name__ == '__main__':
        # These labs are breakable on purpose, so only this computer can reach them.
        # Set OS3_HOST=0.0.0.0 to share them on a closed classroom network, and never on the open internet.
        app.run(host=os.environ.get('OS3_HOST', '127.0.0.1'), port=5000)

if __name__ == '__main__':
    main()
