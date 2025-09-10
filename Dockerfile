

ARG FIFTYONE_VERSION=1.7.2
FROM voxel51/fiftyone:${FIFTYONE_VERSION}-python3.12

# Install system dependencies for python-magic
RUN apt-get update && \
    apt-get install -y --no-install-recommends libmagic1 && \ 
    rm -rf /var/lib/apt/lists/*

# Install uv (drop-in pip replacement) https://docs.astral.sh/uv/guides/integration/docker/#installing-uv
COPY --from=ghcr.io/astral-sh/uv:0.8.0 /uv /uvx /usr/local/bin/

# Install packages, remove cache for smaller final image size
COPY requirements.txt requirements.txt
RUN uv pip install -r requirements.txt --no-cache-dir && \
    rm -rf /root/.cache/

# Plugin installation is now a mount of the components/__plugins__ directory of the repo. (Optional: @jacobmarks/image-quality-issues/)

# Create tmp for jupyter notebook python multiprocess artifacts
RUN mkdir -p /tmp && chmod 1777 /tmp
ENV TMPDIR=/tmp

# manually set the ultralytics default directory settings
RUN yolo settings datasets_dir='/root/export' weights_dir='/root/artifacts/weights' runs_dir='/root/artifacts/runs'

# Expose ports for FiftyOne and Jupyter
EXPOSE 5151 8888

# 9) Start both processes in the same container
CMD ["sh", "-c", "jupyter notebook --no-browser --allow-root --ip=0.0.0.0 --port=8888 --NotebookApp.token='' --NotebookApp.password='' /root & \
     python -m fiftyone.server.main --port 5151"]
