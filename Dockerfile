# 1) Define build-time ARGs before FROM
ARG FIFTYONE_VERSION=latest

# 2) Use the ARG in your base image
FROM voxel51/fiftyone:${FIFTYONE_VERSION}

# 4)  Convert those ARGs to ENV if you want them set inside the container at runtime
ENV FIFTYONE_DEFAULT_DATASET_DIR=$FIFTYONE_DEFAULT_DATASET_DIR \
    FIFTYONE_DATASET_ZOO_DIR=$FIFTYONE_DATASET_ZOO_DIR

# 5) Install packages, big packages seperately for caching advantage
RUN pip install --upgrade pip && \
    pip install --no-cache-dir \
    numpy==2.1.1 \
    jupyter==1.1.1 \
    umap-learn==0.5.7 \
    opencv-python==4.11.0.86 \
    torch==2.6.0 \
    torchvision==0.21.0 \
    ultralytics==8.3.84 \
    scikit-learn==1.6.1 \
    mlflow-skinny==2.20.3 && \
    rm -rf /root/.cache/pip

# Install the required plugins (Optional: @jacobmarks/image-quality-issues/)
RUN PLUGINS="@voxel51/annotation @voxel51/brain @voxel51/io @voxel51/plugins @voxel51/utils" && \
    for PLUGIN in $PLUGINS; do \
        echo "Downloading plugin $PLUGIN..."; \
        fiftyone plugins download https://github.com/voxel51/fiftyone-plugins --plugin-names "$PLUGIN"; \
    done

# Install community plugins
RUN fiftyone plugins download https://github.com/danielgural/clustering_algorithms
RUN fiftyone plugins download https://github.com/jacobmarks/image-deduplication-plugin
RUN fiftyone plugins download https://github.com/ehofesmann/edit_label_attributes

# Create tmp for jupyter notebook python multiprocess artifacts
RUN mkdir -p /tmp && chmod 1777 /tmp
ENV TMPDIR=/tmp

# Expose ports for FiftyOne and Jupyter
EXPOSE 5151 8888

# 9) Start both processes in the same container
CMD ["sh", "-c", "jupyter notebook --no-browser --allow-root --ip=0.0.0.0 --port=8888 --NotebookApp.token='' --NotebookApp.password='' \
    --NotebookApp.default_url='/lab' /root & \
    python /opt/.fiftyone-venv/lib/python3.11/site-packages/fiftyone/server/main.py --port 5151"]



# docker run --gpus=all -v ./shared:/shared -p 5151:5151 -p 8888:8888 custom-fiftyone