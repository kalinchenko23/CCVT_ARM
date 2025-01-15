#!/bin/bash
# Sample commands to deploy nuclio functions on GPU

set -eu

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
FUNCTIONS_DIR=${1:-$SCRIPT_DIR}

nuctl create project cvat --platform local

shopt -s globstar

for func_config in "$FUNCTIONS_DIR"/**/function-gpu.yaml
do
    func_root="$(dirname "$func_config")"
    func_rel_path="$(realpath --relative-to="$SCRIPT_DIR" "$func_root")"

    echo "Deploying $func_rel_path function..."

    # 1. Check if a .pt file exists in func_root
    pt_file="$(ls "$func_root"/*.pt 2>/dev/null || true)"
    if [ -n "$pt_file" ]; then
        # If there's more than one match, pick the first one
        pt_file_path=$(echo "$pt_file" | head -n 1)
        
        # Convert it to an absolute path
        pt_file_abs_path=$(realpath "$pt_file_path")
        
        # Extract just the filename
        pt_filename=$(basename "$pt_file_abs_path")

        echo "Found .pt file: $pt_file_abs_path"
        echo "Mounting it at /opt/nuclio/weights/$pt_filename in container..."

        # Prepare the --volume argument using the absolute host path
        volume_arg="--volume $pt_file_abs_path:/opt/nuclio/weights/$pt_filename"
    else
        # No .pt file found
        volume_arg=""
    fi

    # 2. Deploy with/without --volume
    nuctl deploy \
        --project-name cvat \
        --path "$func_root" \
        --file "$func_config" \
        --platform local \
        $volume_arg
done

nuctl get function --platform local
