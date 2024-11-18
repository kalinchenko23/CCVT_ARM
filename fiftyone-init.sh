#!/bin/bash

# List of required plugins
PLUGINS="@voxel51/annotation @voxel51/brain @voxel51/io @voxel51/plugins @voxel51/utils"

# Function to check if a plugin is installed
is_plugin_installed() {
    local plugin_name=$1
    fiftyone plugins list | grep -q "$plugin_name"
}

# Iterate over each plugin and install if not present
for PLUGIN in $PLUGINS; do
    if is_plugin_installed "$PLUGIN"; then
        echo "Plugin $PLUGIN is already installed, skipping..."
    else
        echo "Downloading plugin $PLUGIN..."
        fiftyone plugins download https://github.com/voxel51/fiftyone-plugins --plugin-names "$PLUGIN"
    fi
done

#install additional packages needed for the fiftyone plugins. these should cache in the fiftyone_cache volume after the first time
pip install torch torchvision umap-learn

# Load datasets into app, type must be a one defined in https://docs.voxel51.com/user_guide/dataset_creation/datasets.html
# fiftyone datasets create --name Data --dataset-dir datasets/img_dir --type "fiftyone.types.ImageDirectory

# Launch FiftyOne app
fiftyone app launch
