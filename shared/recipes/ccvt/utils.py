# FiftyOne workflows captured as functions - to be imported in jupyter notebooks.
import os
import fiftyone as fo
import fiftyone.brain as fob
import fiftyone.operators as foo
import fiftyone.utils.random as four
import fiftyone.utils.video as fouv
from fiftyone import ViewField as F
import magic
import shutil
import av
from PIL import Image

def convert_labels_field(dataset: fo.Dataset, labels_field:str='ground_truth'):
    ''' This function takes a Fiftyone dataset and a string specifying a target labels field name.
    It will check the dataset labels_field and convert rename it to the target string.

    Args:
        dataset (fo.Dataset): Fiftyone dataset object
        labels_field (str): string specifying the target label_field name to rename as, eg. "predictions", "ground_truth"

    Returns:
        None: The function modifies the dataset in place, renaming the labels_field name to the provided arg value.
    '''
    possible_names = ['detections', 'labels', 'label']
    if dataset.has_sample_field(labels_field):
        print("Target labels field exists in the dataset.")
        return
    
    for name in possible_names:
        if dataset.has_sample_field(name):
            dataset.rename_sample_field(name, labels_field)
            print(f"Renamed existing field '{name}' to '{labels_field}'.")
            return

    print("Could not identify the label field. Please do a manual check in the app.")
    return 

    if not isinstance(dataset.get_field_type(labels_field), fo.Labels):
        print(f"Converting {labels_field} to FiftyOne Labels object...")
        dataset.set_field(labels_field, fo.Labels)
        print(f"Converted {labels_field} to FiftyOne Labels object.")
    else:
        print(f"{labels_field} is already a FiftyOne Labels object.")


def get_bbox_size(dataset: fo.Dataset, labels_field:str='ground_truth'):
    ''' This function takes a Fiftyone dataset and a string specifying the labels field. 
    Then using fiftyone.ViewField it will calculate the relative and absolute size for each 
    bounding box for the specified labels and store them in a new field named "min_bbox_size_pct"
    and "min_bbox_size_px" which contains the relative / absolute size of the smallest bounding box
    for a given sample (image).

    Args:
        dataset (fo.Dataset): Fiftyone dataset object
        labels_field (str): string specifying the label_field populated in the dataset, eg. "predictions", "ground_truth"

    Returns:
        None: The function modifies the dataset in place, adding new fields for relative and absolute bbox.
    '''
    if dataset.has_sample_field(f"{labels_field}.detections.min_bbox_size_pct"):
        print(f"Relative and absolute bbox size fields already exist for {labels_field} labels.")
        return

    rel_bbox_size = F('bounding_box')[2]*F('bounding_box')[3]
    im_width, im_height = F('$metadata.width'), F('$metadata.height')
    abs_size = rel_bbox_size * im_width * im_height

    # Calculate bbox sizes (abs & rel) for individual detections
    dataset.set_field(f'{labels_field}.detections.rel_bbox_size', rel_bbox_size).save()
    dataset.set_field(f'{labels_field}.detections.abs_bbox_size', abs_size).save()

    # Calculate min bbox (abs & rel) size per image
    dataset.add_sample_field("min_bbox_size_pct", fo.FloatField)
    min_pct_field = (F(f"{labels_field}.detections").map(F("rel_bbox_size")).min())
    dataset.set_field("min_bbox_size_pct", min_pct_field).save()

    dataset.add_sample_field("min_bbox_size_px", fo.FloatField)
    min_px_field = (F(f"{labels_field}.detections").map(F("abs_bbox_size")).min())
    dataset.set_field("min_bbox_size_px", min_px_field).save()

    print(f"Added relative and absolute bbox size fields for {labels_field} labels.")


def get_unique_samples(dataset: fo.Dataset, model:str='clip-vit-base32-torch', thresh:float=0.2):
    """Get unique samples from the dataset based on a similarity threshold. Specifically:
    1. Computes a similarity index using the specified model if it does not already exist.
    2. Computes a UMAP visualization using the similarity index if it does not already exist.
    3. Computes near-duplicates based on the similarity index and threshold.
    4. Saves a view of unique samples and tags them accordingly.

    Args:
        dataset (fo.Dataset): The FiftyOne dataset to process.
        model (str): The model name to use for computing similarity. Default is 'clip-vit-base32-torch'.
        thresh (float): The threshold for determining uniqueness. Default is 0.2.

    Returns:
        None: The function modifies the dataset in place, creating a view of unique samples.     
    """
    #model = "dinov2-vitb14-reg-torch"

    # Check if similiarty index already exists, if not, compute it.
    try: 
        dataset.get_brain_info(f"sim_{model[:4]}")
        print(f"Similarity index for {model[:4]} already exists.")
    except: 
        print(f"Computing similarity index and saving at {model[:4]}...")
        sim_idx = fob.compute_similarity(dataset, embeddings=f"similarity_{model[:4]}", brain_key=f"sim_{model[:4]}", model=model)

    # Check if visualization already exists, if not, compute it.
    try: 
        dataset.get_brain_info(f"vis_{model[:4]}_umap")
        print(f"Visualization for {model[:4]} already exists.")
    except: 
        print(f"Computing visualization and saving at {model[:4]}...")
        fob.compute_visualization(dataset, embeddings=f"similarity_{model[:4]}", 
                                   brain_key=f"vis_{model[:4]}_umap", 
                                   create_index=True, num_dims=2, method="umap")

    if not dataset.has_saved_view(f"unique-view-{model[:4]}-{thresh}"):
        dups = fob.compute_near_duplicates(dataset, threshold=thresh, embeddings=f"similarity_{model[:4]}")
        dups.find_duplicates(thresh=thresh)
        dataset.save_view(f"unique-view-{model[:4]}-{thresh}", dups.unique_view(), description=f"Unique view of near-duplicate images based on threshold {thresh} using {model} embeddings")
        view = dataset.load_saved_view(f"unique-view-{model[:4]}-{thresh}")
        view.tag_samples(f"unique-{model[:4]}-{thresh}")
        print(f"Unique samples view created with {len(view)} samples. See the FiftyOne app for details.")
    else: 
        view = dataset.load_saved_view(f"unique-view-{model[:4]}-{thresh}")
        print(f"Unique view for {model[:4]} with threshold {thresh} already exists.")


    session = fo.launch_app(view)


def export_yolo_dataset(dataset: fo.Dataset, export_name: str, classes: list):
    """ Export the dataset in YOLO format for training. Specifically:
    1. Checks if the dataset has 'train' and 'val' tags, and optionally 'test'.
    2. Checks if classes are specified for export.
    3. Exports the dataset to a specified directory in YOLO format.

    Args:
        dataset (fo.Dataset): The FiftyOne dataset to export.
        classes (list): List of class names to include in the export.
        export_name (str, optional): Name to export the dataset as. The name will be the directory name.
    """
    tags = dataset.count_sample_tags()
    if not tags.get('train') or not tags.get('val'):
        print("Warning: Dataset does not have 'train' or 'val' tags. Please ensure the dataset is split into these tags AT A MININUM before exporting.")
        return
    elif tags.get('test'):
        print("Identified a 'test' tag in the dataset. Exporting 'train', 'val', and 'test' splits.")
        splits = ['train', 'val', 'test']
    else: splits = ['train', 'val']

    if not classes:
        print("Warning: No classes specified for export. Please specify the dataset classes.")
        return

    if not export_name: 
        print(f"No export name specified. Exporting as '{dataset.name}-yolo'.")
        export_dir = f'/root/export/{dataset.name}-yolo'
    else: export_dir = f'/root/export/{export_name}'

    for split in splits:
        split_view = dataset.match_tags(split)
        split_view.export(
            export_dir=export_dir,
            dataset_type=fo.types.YOLOv5Dataset,
            label_field='ground_truth',
            split = split,
            classes = classes,
            export_media = True
        )

    print(f"\nDataset export complete. Dataset yaml located at: {os.path.join(export_dir, 'dataset.yaml')}")


def get_dataset_classes(dataset: fo.Dataset, labels_field:str='ground_truth'):
    """ Get unique labels from the specified labels field in the dataset.
    
    Args:
        dataset (fo.Dataset): The FiftyOne dataset to analyze.
        labels_field (str): The name of the labels field to extract unique labels from.

    Returns:
        list: A list of unique labels found in the specified labels field.
    """
    if not dataset.has_sample_field(labels_field):
        print(f"Labels field '{labels_field}' does not exist in the dataset.")
        return set()

    unique_labels = set()
    for sample in dataset:
        if sample[labels_field] is not None:
            for detection in sample[labels_field].detections:
                unique_labels.add(detection.label)

    return list(unique_labels)


def make_tiles(dataset: fo.Dataset, output_name: str, label_field: str = 'ground_truth', 
               tile_size: int = 480, resize:int = None, threshold: float = 0.15, 
               save_empty: bool = False, test: bool = False, log_level: int = 2):
    """
    Create tiles from the specified FiftyOne dataset. This function uses the `@rbhoo/tile/make_tiles`
    operator to create tiles of a specified size from the dataset. It transfers labels from the 
    specified labels field to the tiles, and allows for resizing, thresholding, and saving empty tiles.

    Args:
        dataset (fo.Dataset or str): The source FiftyOne dataset to tile, or the name of the dataset as a string.
        output_name (str): The name of the output tiled dataset.
        label_field (str): The name of the labels field to transfer to the tiles. Defaults to 'ground_truth'.
        tile_size (int): The size of the tiles to create. Defaults to 480.
        resize (int, optional): If specified, the source dataset Samples will be resized to this size before getting tiled.
        threshold (float): The percentage threshold for omitting labels at the edges of the tiles. Defaults to 0.15.
        save_empty (bool): If True, tiles without labels will be saved. Defaults to False.
        test (bool): If True, the tiling will only run for 5 samples and the destination 
                     dataset will be non-persistent. Defaults to False.
        log_level (int): The level of logging output. 0 = no output, 1 = only total output, 
                         2 = samples output, 3 = even more. Defaults to 2.
    
    Returns:
        None: The function modifies the dataset in place, creating a new, separate tiled dataset.
    """
    if type(dataset) is str: dataset = fo.load_dataset(dataset)
    if type(dataset) is fo.core.view.DatasetView: 
        dataset = dataset
    elif type(dataset) is fo.Dataset: dataset = dataset
    else: raise ValueError(f"dataset not valid data type: {type(dataset)}" )
    name = dataset.name
    _make_tiles = foo.get_operator("@rbhoo/tile/make_tiles")
    _make_tiles(
       dataset,
       output_dir=f"/root/export/{name}-tiled", # Required
       name=f"{name}-tiled", # Optional identifier for this task's logs
       destination=f"{name}-tiled", # defaults to current dataset name with '_tiled' suffix
       labels_field=label_field, # which labels to transfer to the tiles (Default: ground_truth)
       resize=resize,
       tile_size=tile_size, # (default: 960)
       threshold=threshold, # Omit labels at the edged if smaller than given percentage (default: 0.15)
       save_empty=save_empty, # Keep tiles without labels (default: False),
       test=test, # Run Tiling only for 5 samples and make destination dataset non-persistent
       log_level=log_level # 0 = no output, 1 = only total output, 2 = samples output, 3 = even more
    )


def extract_key_frames(input_video_path: str, export_dir_path: str):
    """
    Extracts keyframes from a video file and saves them as PNG images.

    The function scans the input video, identifies keyframes, and saves each
    one as a `.png` file in the specified export directory. The saved filenames
    are prefixed with the input video's base name and suffixed with an
    incremental index, e.g. `<basename>_keyframe_0000.png`.

    The export directory must already exist. The function does not create
    or overwrite directories.

    Args:
        input_video_path (str): Path to the input video file.
        export_dir_path (str): Path to an existing directory where extracted
            keyframes will be saved.

    Returns:
        None
            Keyframes are written directly to disk in the specified directory.

    Raises:
        FileNotFoundError: If the input video file does not exist.
        ValueError: If no video stream is found in the input file.
        FileNotFoundError: If the export directory does not exist.
        OSError: If a frame cannot be written to disk.
    """
    input_video_container = av.open(input_video_path)

    # identify the primary video stream
    video_stream = next((s for s in input_video_container.streams if s.type == 'video'), None)
    if video_stream is None:
        raise ValueError("No video stream found!")
    video_stream.thread_type = 'AUTO'  # Enable multithreading for fast decoding
    
    keyframe_count = 0

    # process frames
    basename = os.path.splitext(os.path.basename(input_video_path))[0]
    
    for packet in input_video_container.demux(video_stream):
        for frame in packet.decode():
            if frame.key_frame:
                frame.to_image().save(
                    os.path.join(export_dir_path, f"{basename}_keyframe_{keyframe_count:04d}.png")
                )
                keyframe_count += 1

    print(f"Extracted {keyframe_count} keyframes and saved them to: {os.path.abspath(export_dir_path)}")


def sample_video(input_video_path:str, export_dir_path:str, frame_step:int=5):
    """
    Samples frames from a video file at a fixed interval and saves them as PNG images.

    This function computes the total number of frames in the input video and then
    extracts every N-th frame (where N is given by ``frame_step``). The extracted
    frames are saved as `.png` images in the specified export directory. If the
    export directory already exists, it will be deleted and recreated.

    Args:
        input_video_path (str): Path to the input video file.

        export_dir_path (str): Path to the directory where the sampled frames
            will be saved. The directory will be created if it does not exist,
            and overwritten if it does.

        frame_step (int, optional): Interval between sampled frames. For example,
            a value of 5 means every 5th frame will be saved. Defaults to 5.

    Returns:
        None
            The function saves the sampled frames as PNG images in the export
            directory.
    """

    # process frames
    basename = os.path.splitext(os.path.basename(input_video_path))[0]
    frame_count = fouv.exact_frame_count(input_video_path)
    
    fouv.sample_video(
        input_path=input_video_path,
        frames=range(1, frame_count, frame_step),
        output_patt=os.path.join(export_dir_path, f"{basename}_%06d.png"),
        out_opts={
            "-c:v": "png",
            "-pix_fmt": "rgb24",
        },
        verbose=True
    )
    
def create_fiftyone_dataset(input_directory_path: str, frame_step:int=5, dataset:fo.Dataset=None):
    '''
    Creates a FiftyOne dataset from images and/or videos in a specified directory.

    The function checks the provided directory path, extracts supported image 
    and video files, and builds a new FiftyOne dataset named after the directory. 
    If a dataset with that name already exists, the user will be alerted and no data processing will occur.
    For video files, frames are sampled and added to the dataset. 
    Unsupported file types are skipped and reported to the user. Once created, 
    the dataset is loaded into the FiftyOne App for exploration.

    Args:
        input_directory_path (str): Path to the input directory containing image and/or video files. The directory name will be used as 
                                    the dataset name.

        frame_step (int, optional): Interval for sampling video frames. For example, a value of 1 includes every frame, a value of 5 
                                    includes every 5th frame, etc. Defaults to 5. Existing frame export directories are cleared before 
                                    extracting new frames.

        dataset (fo.Dataset, optional): Fiftyone dataset object
        
    Returns:
        fo.Dataset: This function modifies application state and returns a newly created/modified fiftyOne datset.
    '''
    
    # ensure the user has provided a string for the input dir path argument
    if not isinstance(input_directory_path, str):
        print(f"input_directory_path not valid data type: {type(input_directory_path)}")
        return
    
    # ensure the user has provided an integer for the frame_step argument
    if not isinstance(frame_step, int):
        print(f"frame_step not valid data type: {type(frame_step)}")
        return

    # ensure that the user has passed the path to a directory
    if not os.path.isdir(input_directory_path):
        print('The input path does not point to a directory.')
        return

    # else:

    # if the user did not pass a dataset object, try to create a new one
    if dataset is None:
        # define the name of the new dataset based on the name of the input directory
        dataset_name = os.path.basename(input_directory_path.rstrip("/"))

        # ensure the dataset name is available before processing files
        if fo.dataset_exists(dataset_name):
            print(f'❌ A dataset with the name "{dataset_name}" already exists in fiftyOne. Either delete it or rename your input directory.')
            return
        else:
            dataset = fo.Dataset(name=dataset_name)

    # if the user passed a fiftyOne dataset object, add the input data to the existing dataset
    elif isinstance(dataset, fo.Dataset):
        dataset_name = dataset.name

    else:
        print(f"dataset not valid data type: {type(dataset)}" )
        return

    # define the export directory based on the dataset name
    export_dir = f'../export/{dataset_name}'

    # if the export_directory already exists, prompt the user and don't process the frames
    if os.path.exists(export_dir):
        print(f'❌ A directory with the name "{export_dir}" already exists.')
        return
    else:
        # if the target export_dir doesn't exist, create it
        os.makedirs(export_dir, exist_ok=False) 

    # list used to store the samples that will be added to the dataset
    samples = []

    # list used to store the name of any files that are skipped based on MIME type
    skipped_files = []

    i = 1
    files = os.listdir(input_directory_path)
    file_count = len(files)
    for filename in files:
        full_path = os.path.join(input_directory_path, filename)
        print(f"Processing file {i}/{file_count}: {full_path}".ljust(120), end='\r')

        # Create a magic object that will be used to determine the mime type(s) of input file(s)
        m = magic.Magic(mime=True)

        # this gets the mime type of the input file, currently errors if passed a dir
        try:
            mime_type = m.from_file(full_path)
        except IsADirectoryError as e:
            print('We currently do not support uploading nested directories.')
            mime_type = ''
            
        # add image files to dataset
        if 'image' in mime_type:
            # destination path inside export_dir
            dest_path = os.path.join(export_dir, filename)

            # copy the image into the export directory (preserves format + metadata)
            shutil.copy2(full_path, dest_path)

        # sample video files and add the frames to the dataset
        elif 'video' in mime_type or 'application/octet-stream' in mime_type:
            # functions for getting frames out of a video file
            sample_video(full_path, export_dir, frame_step)
            # extract_key_frames(full_path, export_dir)

        else:
            skipped_files.append(full_path)

        i+=1

    # add the frames to the dataset
    for frame in os.listdir(export_dir):
        sample = fo.Sample(filepath=os.path.join(export_dir, frame))
        samples.append(sample)
        
    # if any files were skipped (due to MIME type mismatch), they are listed for the user
    if skipped_files:
        print('the following files were skipped:'.ljust(120))
        print(skipped_files)

        
    # add all the samples to the dataset
    dataset.add_samples(samples)

    return dataset
