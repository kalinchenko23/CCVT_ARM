import os
import cv2
import numpy as np
from PIL import Image
import tempfile
import fiftyone.operators.types as fot

import fiftyone as fo
import fiftyone.operators as foo
from fiftyone import ViewField as F
from fiftyone import Dataset



def create_cropped_dataset(source_dataset, crop_size=480, output_dir=None, 
                              handle_multiple_objects="include_all", min_overlap_ratio=0.3):
    """
    Create a new dataset with 480x480 pixel crops around bounding boxes
    Improved version that properly handles multiple objects in crops
    
    Args:
        source_dataset: FiftyOne dataset with bounding box annotations
        crop_size: Size of the crop (default 480x480)
        output_dir: Directory to save cropped images (if None, uses temp directory)
        handle_multiple_objects: How to handle multiple objects in crops
                               - "include_all": Include all objects that overlap with crop area
                               - "discard": Skip samples that would result in multiple objects in crop
                               - "single_only": Only process samples with exactly one object
        min_overlap_ratio: Minimum overlap ratio to include an object in the crop (0.0 to 1.0)
    
    Returns:
        New FiftyOne dataset with cropped images
    """
    import os
    if output_dir is None:
        output_dir = f"/root/export/{source_dataset.name}_cropped"
    output_dir = f"/root/export/{output_dir}"
    os.makedirs(output_dir, exist_ok=True)

    cropped_samples = []
    skipped_multi_object = 0
    
    print(f"Processing {len(source_dataset)} samples...")
    print(f"Multiple object handling: {handle_multiple_objects}")
    
    def calculate_overlap_ratio(bbox1, bbox2):
        """Calculate intersection over union (IoU) of two bounding boxes"""
        x1_min, y1_min = bbox1[0], bbox1[1]
        x1_max, y1_max = bbox1[0] + bbox1[2], bbox1[1] + bbox1[3]
        
        x2_min, y2_min = bbox2[0], bbox2[1]
        x2_max, y2_max = bbox2[0] + bbox2[2], bbox2[1] + bbox2[3]
        
        # Calculate intersection
        x_overlap = max(0, min(x1_max, x2_max) - max(x1_min, x2_min))
        y_overlap = max(0, min(y1_max, y2_max) - max(y1_min, y2_min))
        intersection = x_overlap * y_overlap
        
        # Calculate area of the second bbox
        bbox2_area = bbox2[2] * bbox2[3]
        
        if bbox2_area == 0:
            return 0
        
        return intersection / bbox2_area
    
    for idx, sample in enumerate(source_dataset.iter_samples(progress=True)):
        # Load the image
        image = cv2.imread(sample.filepath)
        if image is None:
            continue
            
        h, w = image.shape[:2]
        
        # Get ground truth detections
        if not hasattr(sample, 'ground_truth') or sample.ground_truth is None:
            continue
            
        detections = sample.ground_truth.detections
        if not detections:
            continue
        
        # Handle single_only mode
        if handle_multiple_objects == "single_only" and len(detections) > 1:
            skipped_multi_object += 1
            continue
        
        # Process each detection as a potential crop center
        for det_idx, primary_detection in enumerate(detections):
            bbox = primary_detection.bounding_box
            
            # Convert relative coordinates to absolute
            x_center = bbox[0] + bbox[2] / 2
            y_center = bbox[1] + bbox[3] / 2
            
            abs_x_center = int(x_center * w)
            abs_y_center = int(y_center * h)
            
            # Calculate crop boundaries (centered around primary bounding box)
            half_crop = crop_size // 2
            
            x1 = max(0, abs_x_center - half_crop)
            y1 = max(0, abs_y_center - half_crop)
            x2 = min(w, abs_x_center + half_crop)
            y2 = min(h, abs_y_center + half_crop)
            
            # Calculate crop area in relative coordinates for overlap checking
            crop_rel_x1 = x1 / w
            crop_rel_y1 = y1 / h
            crop_rel_x2 = x2 / w
            crop_rel_y2 = y2 / h
            crop_bbox = [crop_rel_x1, crop_rel_y1, crop_rel_x2 - crop_rel_x1, crop_rel_y2 - crop_rel_y1]
            
            # Find all detections that overlap with this crop area
            overlapping_detections = []
            for detection in detections:
                overlap_ratio = calculate_overlap_ratio(crop_bbox, detection.bounding_box)
                if overlap_ratio >= min_overlap_ratio:
                    overlapping_detections.append((detection, overlap_ratio))
            
            # Handle multiple objects based on mode
            if len(overlapping_detections) > 1 and handle_multiple_objects == "discard":
                skipped_multi_object += 1
                continue
            
            # If the crop would be smaller than desired, pad the image
            crop_w = x2 - x1
            crop_h = y2 - y1
            
            pad_left = pad_right = pad_top = pad_bottom = 0
            
            if crop_w < crop_size or crop_h < crop_size:
                # Calculate padding needed
                pad_left = max(0, half_crop - abs_x_center)
                pad_right = max(0, abs_x_center + half_crop - w)
                pad_top = max(0, half_crop - abs_y_center)
                pad_bottom = max(0, abs_y_center + half_crop - h)
                
                # Pad the image
                padded_image = cv2.copyMakeBorder(
                    image, pad_top, pad_bottom, pad_left, pad_right,
                    cv2.BORDER_CONSTANT, value=[0, 0, 0]
                )
                
                # Adjust coordinates for padded image
                new_x_center = abs_x_center + pad_left
                new_y_center = abs_y_center + pad_top
                
                x1 = new_x_center - half_crop
                y1 = new_y_center - half_crop
                x2 = new_x_center + half_crop
                y2 = new_y_center + half_crop
                
                cropped = padded_image[y1:y2, x1:x2]
            else:
                cropped = image[y1:y2, x1:x2]
            
            # Ensure the crop is exactly the desired size
            if cropped.shape[:2] != (crop_size, crop_size):
                cropped = cv2.resize(cropped, (crop_size, crop_size))
            
            # Save the cropped image
            crop_filename = f"sample_{idx:06d}_det_{det_idx:03d}_multi_{len(overlapping_detections)}.jpg"
            crop_path = os.path.join(output_dir, crop_filename)
            cv2.imwrite(crop_path, cropped)
            
            # Create new sample with all overlapping detections
            new_sample = fo.Sample(filepath=crop_path)
            new_detections = []
            
            for detection, overlap_ratio in overlapping_detections:
                # Original bounding box in absolute coordinates
                orig_bbox = detection.bounding_box
                orig_x1 = orig_bbox[0] * w
                orig_y1 = orig_bbox[1] * h
                orig_x2 = (orig_bbox[0] + orig_bbox[2]) * w
                orig_y2 = (orig_bbox[1] + orig_bbox[3]) * h
                
                # Adjust for crop offset and padding
                if crop_w < crop_size or crop_h < crop_size:
                    # Account for padding
                    new_x1 = orig_x1 + pad_left - (new_x_center - half_crop)
                    new_y1 = orig_y1 + pad_top - (new_y_center - half_crop)
                    new_x2 = orig_x2 + pad_left - (new_x_center - half_crop)
                    new_y2 = orig_y2 + pad_top - (new_y_center - half_crop)
                else:
                    new_x1 = orig_x1 - x1
                    new_y1 = orig_y1 - y1
                    new_x2 = orig_x2 - x1
                    new_y2 = orig_y2 - y1
                
                # Clip to crop boundaries
                new_x1 = max(0, new_x1)
                new_y1 = max(0, new_y1)
                new_x2 = min(crop_size, new_x2)
                new_y2 = min(crop_size, new_y2)
                
                # Skip if bounding box is too small after clipping
                if (new_x2 - new_x1) < 5 or (new_y2 - new_y1) < 5:
                    continue
                
                # Convert back to relative coordinates for the cropped image
                rel_x1 = new_x1 / crop_size
                rel_y1 = new_y1 / crop_size
                rel_x2 = new_x2 / crop_size
                rel_y2 = new_y2 / crop_size
                
                # Create detection with adjusted coordinates
                new_detection = fo.Detection(
                    label=detection.label,
                    bounding_box=[rel_x1, rel_y1, rel_x2 - rel_x1, rel_y2 - rel_y1],
                    confidence=detection.confidence if hasattr(detection, 'confidence') else None
                )
                new_detections.append(new_detection)
            
            # Only add sample if it has at least one valid detection
            if new_detections:
                new_sample["ground_truth"] = fo.Detections(detections=new_detections)
                new_sample["num_objects"] = len(new_detections)
                new_sample["primary_object"] = primary_detection.label
                cropped_samples.append(new_sample)
    
    # Create new dataset
    cropped_dataset_name = f"{source_dataset.name}_cropped_v2_{crop_size}x{crop_size}_{handle_multiple_objects}"
    
    # Delete existing dataset if it exists
    if cropped_dataset_name in fo.list_datasets():
        fo.delete_dataset(cropped_dataset_name)
    
    cropped_dataset = fo.Dataset(cropped_dataset_name)
    cropped_dataset.add_samples(cropped_samples)
    
    print(f"Created dataset '{cropped_dataset_name}' with {len(cropped_samples)} cropped samples")
    print(f"Skipped {skipped_multi_object} samples due to multiple objects (mode: {handle_multiple_objects})")
    print(f"Cropped images saved to: {output_dir}")
    
    # Print statistics about multi-object crops
    multi_object_counts = {}
    for sample in cropped_dataset:
        count = sample.num_objects
        multi_object_counts[count] = multi_object_counts.get(count, 0) + 1
    
    print("\nMulti-object distribution:")
    for count, freq in sorted(multi_object_counts.items()):
        print(f"  {count} objects: {freq} samples")
    
    return cropped_dataset


class CropAroundDetections(foo.Operator):
    @property
    def config(self):
        return foo.OperatorConfig(
            name="resize",          # must match fiftyone.yml
            label="Create cropped dataset",
            description="Crop NxN around detections and save as a new dataset",
        )

    def resolve_input(self, ctx):
        # Build the Operator form (what you see after pressing ` in the App)
        inputs = fot.Object()

        # Let the user choose DATASET or CURRENT_VIEW
        inputs.view_target(ctx)

        # Params for your function
        inputs.int(
            "crop_size",
            label="Crop size (px)",
            default=480,
            min=16, max=1080,
            description="Square size of each crop"
        )

        inputs.enum(
            "handle_multiple_objects",
            values=["include_all","discard","single_only"],
            default="include_all",
            label="When multiple objects appear in crop..."
        )

        inputs.float(
            "min_overlap_ratio",
            label="Min overlap ratio",
            default=0.30, min=0.0, max=1.0,
            description="Fraction of a detection that must lie in the crop"
        )

        inputs.str(
            "output_dir",
            label="Output directory",
            description="Path writable by the container in the export directory",
        )

        # Optional: reminder about labels field assumption
        #inputs.md(
        #    "note",
        #    "**Assumes detections in `ground_truth`**; edit your function if different."
        #)

        return fot.Property(inputs, view=fot.View(label="Crop around detections"))

    def execute(self, ctx):
        # Resolve the selected target (dataset or current view)
        view = ctx.target_view() or ctx.view or ctx.dataset.view()

        crop_size = ctx.params.get("crop_size", 480)
        handle_multiple_objects = ctx.params.get("handle_multiple_objects", "include_all")
        min_overlap_ratio = ctx.params.get("min_overlap_ratio", 0.30)
        output_dir = ctx.params.get("output_dir", None)

        # Call your function
        new_ds = create_cropped_dataset(
            view, 
            crop_size=crop_size,
            output_dir=output_dir,
            handle_multiple_objects=handle_multiple_objects,
            min_overlap_ratio=min_overlap_ratio,
        )

        # Return details to show in the operator output pane
        return {
            "new_dataset": new_ds.name,
            "num_samples": len(new_ds),
            "output_dir": output_dir,
            "crop_size": crop_size,
        }

    def resolve_output(self, ctx):
        outputs = fot.Object()
        outputs.str(
            "new_dataset",
            label="New Cropped Dataset Name",
        )
        outputs.str("num_samples", label="Number of Cropped Samples")
        outputs.str("output_dir", label="Output Directory")
        outputs.str("crop_size", label="Crop Size (px)")
        header = "Dataset Cropping Results"
        return fot.Property(outputs, view=fot.View(label=header))

def register(p):
    p.register(CropAroundDetections)