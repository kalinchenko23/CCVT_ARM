# Define build-time ARGs before FROM
ARG FIFTYONE_VERSION=1.4.1

# Use the ARG in your base image
FROM voxel51/fiftyone:${FIFTYONE_VERSION}

# Install packages, big packages seperately for caching advantage
COPY requirements.txt requirements.txt

RUN pip install --upgrade pip && \
    pip install -r requirements.txt --no-cache-dir && \
    rm -rf /root/.cache/pip

# Install the required plugins (Optional: @jacobmarks/image-quality-issues/)
RUN PLUGINS="@voxel51/annotation @voxel51/brain @voxel51/io @voxel51/plugins @voxel51/utils" && \
    for PLUGIN in $PLUGINS; do \
        echo "Downloading plugin $PLUGIN..."; \
        fiftyone plugins download https://github.com/voxel51/fiftyone-plugins --plugin-names "$PLUGIN"; \
    done

# Install community plugins
RUN fiftyone plugins download https://github.com/danielgural/clustering_algorithms && \
    fiftyone plugins download https://github.com/jacobmarks/image-deduplication-plugin && \
    fiftyone plugins download https://github.com/ehofesmann/edit_label_attributes

# Create tmp for jupyter notebook python multiprocess artifacts
RUN mkdir -p /tmp && chmod 1777 /tmp
ENV TMPDIR=/tmp

# manually set the ultralytics default directory settings
RUN yolo settings datasets_dir='/root/export' weights_dir='/root/artifacts/weights' runs_dir='/root/artifacts/runs'

# Expose ports for FiftyOne and Jupyter
EXPOSE 5151 8888

# 9) Start both processes in the same container
CMD ["sh", "-c", "jupyter notebook --no-browser --allow-root --ip=0.0.0.0 --port=8888 --NotebookApp.token='' --NotebookApp.password='' /root & \
    python /opt/.fiftyone-venv/lib/python3.11/site-packages/fiftyone/server/main.py --port 5151"]



# docker run --gpus=all -v ./shared:/shared -p 5151:5151 -p 8888:8888 custom-fiftyone