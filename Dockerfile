# Use the official FiftyOne image as the base
FROM voxel51/fiftyone:latest

#fiftyone ENV variables
ENV FIFTYONE_MODEL_ZOO_DIR=/fiftyone/models \
    FIFTYONE_DATASET_ZOO_DIR=/fiftyone/zoo \
    FIFTYONE_PLUGINS_DIR=/fiftyone/plugins \
    FIFTYONE_DATABASE_DIR=/shared/db \
    FIFTYONE_DEFAULT_DATASET_DIR=/shared/datasets

# Install Jupyter Notebook
RUN  pip install --upgrade pip && pip install jupyter

# Install the required plugins
RUN PLUGINS="@voxel51/annotation @voxel51/brain @voxel51/io @voxel51/plugins @voxel51/utils" && \
    for PLUGIN in $PLUGINS; do \
        echo "Downloading plugin $PLUGIN..."; \
        fiftyone plugins download https://github.com/voxel51/fiftyone-plugins --plugin-names "$PLUGIN"; \
    done

# Expose ports for FiftyOne and Jupyter
# EXPOSE 5151 8888
EXPOSE 5151 8888

# Start both processes in the same container
# CMD  & jupyter notebook --ip=0.0.0.0 --port=8888 --no-browser --allow-root --NotebookApp.token='' --NotebookApp.password=''  --notebook-dir=/shared"]
# CMD ["sh", "-c", "python .fiftyone-venv/lib/python3.11/site-packages/fiftyone/server/main.py --port 5151"]
CMD ["sh", "-c", "jupyter notebook --no-browser --allow-root --ip=0.0.0.0 --port=8888 --NotebookApp.token='' --NotebookApp.password='' /shared/model_training.ipynb & \
    python .fiftyone-venv/lib/python3.11/site-packages/fiftyone/server/main.py --port 5151"]
