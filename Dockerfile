# Stage 1: Build the React Frontend
FROM node:20-slim AS frontend-builder

WORKDIR /app/frontend

# Copy frontend package files
COPY style-muse-ai/package.json style-muse-ai/package-lock.json* ./
RUN npm install

# Copy frontend source code
COPY style-muse-ai/ ./

# Build the app. We set VITE_API_BASE_URL to empty so it makes relative API calls.
ENV VITE_API_BASE_URL=""
RUN npm run build


# Stage 2: Build the FastAPI Backend and serve frontend
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    # Hugging Face Spaces requires non-root user
    USER=user \
    UID=1000 \
    HOME=/home/user

# Create user and group
RUN groupadd -g $UID $USER && \
    useradd -u $UID -g $USER -m -s /bin/bash $USER

# Install system dependencies needed for some Python packages (e.g., opencv, faiss)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory to user home
WORKDIR $HOME/app

# Change ownership of workdir
RUN chown -R $USER:$USER $HOME/app

# Switch to non-root user
USER $USER

# Add local bin to PATH
ENV PATH="$HOME/.local/bin:$PATH"

# Copy requirements and install them
COPY --chown=$USER:$USER requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY --chown=$USER:$USER API/ .

# Copy built frontend from Stage 1 into the "static" directory
COPY --from=frontend-builder --chown=$USER:$USER /app/frontend/dist ./static

# Copy startup script and make it executable
COPY --chown=$USER:$USER start.sh .
RUN chmod +x start.sh

# Expose HF Spaces default port
EXPOSE 7860

# Run the app
CMD ["./start.sh"]
