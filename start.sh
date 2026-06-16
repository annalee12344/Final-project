#!/bin/bash
# start.sh
# Startup script for Hugging Face Spaces

# Run FastAPI backend with Uvicorn.
# HF Spaces exposes port 7860 by default.
exec uvicorn app:app --host 0.0.0.0 --port 7860 --workers 1
