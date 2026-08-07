import torch
from scipy.ndimage import gaussian_filter

from node_builder import ComfyNode, NodeConfig, InputConfig, WidgetType, DisplayMode
from node_builder.semantic_types import ImageTensor
from node_builder.preview_system import show_image, show_text


@ComfyNode(NodeConfig(
    category="NodeBuilder/Basics",
    display_name="Blur with Preview",
    return_types=("IMAGE",),
    return_names=("blurred",),
    output_node=True,  # Mark as output so it runs standalone
    inputs={
        "blur_strength": InputConfig(
            type=WidgetType.FLOAT,
            default=5.0,
            min=1.0,
            max=50.0,
            step=1.0,
            display=DisplayMode.SLIDER
        )
    }
))
def blur_with_preview(image: ImageTensor, blur_strength: float) -> ImageTensor:
    """
    Applies Gaussian blur to an image and shows a preview on the node.
    """
    

    # Process each image in the batch
    blurred_batch = []
    for img in image:
        # Convert to numpy for processing
        img_np = img.cpu().numpy()

        # Apply Gaussian blur to each channel
        blurred = gaussian_filter(img_np, sigma=blur_strength, axes=(0, 1))

        blurred_batch.append(torch.from_numpy(blurred))

    result = torch.stack(blurred_batch)

    # Show preview on the node
    show_image(result[0])  # Show first image in batch
    show_text(f"Applied Gaussian blur with σ={blur_strength:.1f}")

    return result