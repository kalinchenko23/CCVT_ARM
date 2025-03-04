# Use the official FiftyOne image as the base
FROM voxel51/fiftyone:1.3.0-python3.11

#fiftyone ENV variables
ENV FIFTYONE_DATABASE_DIR=/shared/db \
    FIFTYONE_DEFAULT_DATASET_DIR=/shared/datasets \
    FIFTYONE_PLUGINS_DIR=/fiftyone/plugins \
    FIFTYONE_DATASET_ZOO_DIR=/shared/fiftyone_zoo/datasets \
    FIFTYONE_MODEL_ZOO_DIR=/shared/fiftyone_zoo/models 



# Install general packages
RUN  pip install --upgrade pip && pip install jupyter umap-learn

# Install big packages seperate to benefit from caching
RUN  pip install torch 
RUN  pip install torchvision
RUN  pip install scikit-learn

# Install the required plugins
RUN PLUGINS="@voxel51/annotation @voxel51/brain @voxel51/io @voxel51/plugins @voxel51/utils" && \
    for PLUGIN in $PLUGINS; do \
        echo "Downloading plugin $PLUGIN..."; \
        fiftyone plugins download https://github.com/voxel51/fiftyone-plugins --plugin-names "$PLUGIN"; \
    done

# Install additional community plugins for data curation
RUN fiftyone plugins download https://github.com/jacobmarks/image-deduplication-plugin
RUN fiftyone plugins download https://github.com/jacobmarks/image-quality-issues/
RUN fiftyone plugins download https://github.com/jacobmarks/clustering-plugin

# Expose ports for FiftyOne and Jupyter
EXPOSE 5151 8888

# Start both processes in the same container
CMD ["sh", "-c", "jupyter notebook --no-browser --allow-root --ip=0.0.0.0 --port=8888 --NotebookApp.token='' --NotebookApp.password='' /shared & \
    python .fiftyone-venv/lib/python3.11/site-packages/fiftyone/server/main.py --port 5151"]


# docker run --gpus=all -v ./shared:/shared -p 5151:5151 -p 8888:8888 custom-fiftyone