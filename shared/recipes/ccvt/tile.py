import sys

if __name__ == "__main__":
    import fiftyone as fo
    import fiftyone.operators as foo
    from fiftyone import ViewField as F

    if len(sys.argv) < 2:
        print("Usage: python tile.py <dataset_name>")
        sys.exit(1)

    dset_name = sys.argv[1]

    if not fo.dataset_exists(dset_name):
        print(f"ERROR: Dataset '{dset_name}' does not exist.")
        sys.exit(1)
    elif fo.dataset_exists(f"{dset_name}-tiled-"):
        print(f"ERROR: Dataset '{dset_name}-tiled' already exists.")
        sys.exit(1)

    dataset = fo.load_dataset(dset_name)

    make_tiles = foo.get_operator("@rbhoo/tile/make_tiles")
    make_tiles(
       dataset,
       output_dir=f"/roots/data/tiled-dset/{dset_name}", # Required
       name=f"{dset_name}-tiled", # Optional identifier for this task's logs
       destination=f"{dset_name}-tiled", # defaults to current dataset name with '_tiled' suffix
       labels_field="ground_truth", # which labels to transfer to the tiles (Default: ground_truth)
       resize=None,
       tile_size=480, # (default: 960)
       threshold=0.15, # Omit labels at the edged if smaller than given percentage (default: 0.15)
       save_empty=False, # Keep tiles without labels (default: False),
       test=False, # Run Tiling only for 5 samples and make destination dataset non-persistent
       log_level=2 # 0 = no output, 1 = only total output, 2 = samples output, 3 = even more
    )

    dataset.compute_metadata()