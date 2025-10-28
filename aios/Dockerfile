# AIOS Dockerfile
# Multi-stage build for production-ready AIOS container

# Base image
FROM nvidia/cuda:12.3-devel-ubuntu22.04 as base

# Set environment variables
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV CUDA_HOME=/usr/local/cuda
ENV PATH=$CUDA_HOME/bin:$PATH
ENV LD_LIBRARY_PATH=$CUDA_HOME/lib64:$LD_LIBRARY_PATH

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    ninja-build \
    pkg-config \
    git \
    wget \
    curl \
    unzip \
    python3.14 \
    python3.14-dev \
    python3.14-venv \
    python3-pip \
    libssl-dev \
    libfmt-dev \
    libspdlog-dev \
    nlohmann-json3-dev \
    libboost-all-dev \
    libcurl4-openssl-dev \
    libprotobuf-dev \
    protobuf-compiler \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
RUN python3.14 -m pip install --upgrade pip setuptools wheel

# Create AIOS user
RUN useradd -m -u 1000 -s /bin/bash aios && \
    mkdir -p /home/aios && \
    chown -R aios:aios /home/aios

# Set working directory
WORKDIR /home/aios

# Copy requirements
COPY requirements.txt requirements-dev.txt python/requirements.txt ./

# Install Python dependencies
RUN python3.14 -m pip install -r requirements.txt

# Development stage
FROM base as development

# Install development dependencies
RUN apt-get update && apt-get install -y \
    clang-format-16 \
    clang-tidy-16 \
    cppcheck \
    valgrind \
    gdb \
    vim \
    htop \
    && rm -rf /var/lib/apt/lists/*

# Install development Python packages
RUN python3.14 -m pip install -r requirements-dev.txt

# Copy source code
COPY --chown=aios:aios . .

# Build AIOS
RUN mkdir -p build && \
    cd build && \
    cmake -DCMAKE_BUILD_TYPE=Debug -DBUILD_SHARED_LIBS=ON .. && \
    make -j$(nproc) && \
    make install

# Switch to aios user
USER aios

# Expose ports
EXPOSE 8080 9090

# Default command
CMD ["/bin/bash"]

# Production stage
FROM base as production

# Copy only necessary files for production
COPY --chown=aios:aios python/requirements.txt ./
COPY --chown=aios:aios python/pyproject.toml ./python/
COPY --chown=aios:aios include/ ./include/
COPY --chown=aios:aios src/ ./src/
COPY --chown=aios:aios CMakeLists.txt ./
COPY --chown=aios:aios Makefile ./

# Install production Python dependencies
RUN python3.14 -m pip install -r requirements.txt

# Build AIOS in release mode
RUN mkdir -p build && \
    cd build && \
    cmake -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON .. && \
    make -j$(nproc) && \
    make install && \
    make clean

# Install Python package
RUN cd python && \
    python3.14 -m pip install .

# Copy Python modules
COPY --chown=aios:aios python/aioscorepython/ ./python/aioscorepython/
COPY --chown=aios:aios python/aiosworkflow/ ./python/aiosworkflow/

# Install Python package in development mode
RUN cd python && \
    python3.14 -m pip install -e .

# Create directories for runtime
RUN mkdir -p /home/aios/logs /home/aios/data /home/aios/config

# Copy configuration files
COPY --chown=aios:aios config/ ./config/

# Copy entrypoint script
COPY --chown=aios:aios docker/entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/entrypoint.sh

# Switch to aios user
USER aios

# Expose ports
EXPOSE 8080 9090

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/health || exit 1

# Set entrypoint
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["server"]

# GPU worker stage
FROM production as gpu-worker

# Additional GPU-specific setup
RUN python3.14 -m pip install cupy-cuda12x numba

# Copy GPU worker script
COPY --chown=aios:aios docker/gpu-worker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/gpu-worker-entrypoint.sh

# Override entrypoint for GPU worker
ENTRYPOINT ["/usr/local/bin/gpu-worker-entrypoint.sh"]
CMD ["worker"]

# Minimal stage for testing
FROM base as test

# Install test dependencies
RUN apt-get update && apt-get install -y \
    python3.14-venv \
    && rm -rf /var/lib/apt/lists/*

# Copy test files
COPY --chown=aios:aios tests/ ./tests/
COPY --chown=aios:aios examples/ ./examples/

# Install test dependencies
RUN python3.14 -m pip install pytest pytest-asyncio pytest-cov pytest-mock

# Switch to aios user
USER aios

# Default test command
CMD ["python3.14", "-m", "pytest", "tests/", "-v"]

# Security-hardened stage
FROM production as secure

# Install security tools
RUN apt-get update && apt-get install -y \
    apparmor-utils \
    fail2ban \
    && rm -rf /var/lib/apt/lists/*

# Configure security
RUN echo "aios ALL=(ALL) NOPASSWD: /usr/local/bin/aios" >> /etc/sudoers && \
    chmod 440 /etc/sudoers

# Create apparmor profile
COPY docker/aios.apparmor /etc/apparmor.d/aios
RUN apparmor_parser -r /etc/apparmor.d/aios && \
    systemctl enable apparmor && \
    systemctl restart apparmor

# Set security labels
LABEL security="aios" \
      version="1.0.0" \
      description="AIOS - Artificial Intelligence Operating System"

# Final production image
FROM secure as latest

# Add labels for metadata
LABEL maintainer="AIOS Team <team@aios.io>" \
      org.opencontainers.image.title="AIOS" \
      org.opencontainers.image.description="Artificial Intelligence Operating System" \
      org.opencontainers.image.url="https://github.com/aios/aios" \
      org.opencontainers.image.documentation="https://aios.readthedocs.io" \
      org.opencontainers.image.source="https://github.com/aios/aios" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="1.0.0"

# Default command for latest
CMD ["server"]