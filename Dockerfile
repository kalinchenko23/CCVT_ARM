ARG FIFTYONE_VERSION=1.7.2

# Use ARM64 platform for native M1 Mac performance
FROM --platform=linux/arm64 voxel51/fiftyone:${FIFTYONE_VERSION}-python3.12

# Install system dependencies for python-magic and ARM64 build tools
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        libmagic1 \
        build-essential \
        gcc \
        g++ \
        libc6-dev \
        libffi-dev \
        libssl-dev \
        curl && \
    rm -rf /var/lib/apt/lists/*

# Install uv (drop-in pip replacement) with ARM64 support
COPY --from=ghcr.io/astral-sh/uv:0.8.0 /uv /uvx /usr/local/bin/

# Set ARM64 optimization environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_PREFER_BINARY=1 \
    OPENBLAS_NUM_THREADS=4 \
    OMP_NUM_THREADS=4 \
    MKL_NUM_THREADS=4 \
    VECLIB_MAXIMUM_THREADS=4

# Install packages with ARM64 optimizations, remove cache for smaller final image size
COPY requirements.txt requirements.txt
RUN set -e && \
    # Update pip for better ARM64 support
    python3 -m pip install --upgrade pip setuptools wheel && \
    # Install packages with retries and prefer binary wheels
    uv pip install -r requirements.txt \
        --no-cache-dir \
        --prefer-binary \
        --compile-bytecode \
        --retries 3 && \
    # Clean up
    rm -rf /root/.cache/ requirements.txt

# Plugin installation is now a mount of the components/__plugins__ directory of the repo. (Optional: @jacobmarks/image-quality-issues/)

# Create tmp for jupyter notebook python multiprocess artifacts
RUN mkdir -p /tmp && chmod 1777 /tmp
ENV TMPDIR=/tmp

# Manually set the ultralytics default directory settings
RUN yolo settings datasets_dir='/root/export' weights_dir='/root/artifacts/weights' runs_dir='/root/artifacts/runs'

# Expose ports for FiftyOne and Jupyter
EXPOSE 5151 8888

# Health check for container readiness
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:5151/health && curl -f http://localhost:8888 || exit 1

# Start both processes in the same container with improved process management
CMD ["sh", "-c", "jupyter notebook --no-browser --allow-root --ip=0.0.0.0 --port=8888 --NotebookApp.token='' --NotebookApp.password='' /root & \
     python -m fiftyone.server.main --port 5151 --host 0.0.0.0"]