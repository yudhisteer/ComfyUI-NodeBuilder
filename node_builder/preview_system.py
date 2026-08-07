"""
Preview system for ComfyUI nodes
Allows nodes to display images and text directly without separate preview nodes
"""

import hashlib
import torch
import numpy as np
from PIL import Image
from pathlib import Path
from typing import Optional, Dict, List, Any
from threading import local


# Thread-local storage for preview state
_thread_local = local()


def _get_preview_state() -> Dict[str, List]:
    """Get or initialize preview state for current thread"""
    if not hasattr(_thread_local, 'preview'):
        _thread_local.preview = {}
    return _thread_local.preview


def _get_current_unique_id() -> Optional[str]:
    """Get current node's unique ID"""
    if not hasattr(_thread_local, 'unique_id'):
        return None
    return _thread_local.unique_id


def _set_current_unique_id(unique_id: str):
    """Set current node's unique ID (called by node wrapper)"""
    _thread_local.unique_id = unique_id


def _clear_preview_state():
    """Clear preview state (called by node wrapper before execution)"""
    if hasattr(_thread_local, 'preview'):
        _thread_local.preview.clear()


def _get_and_clear_preview() -> Optional[Dict[str, Any]]:
    """
    Get accumulated preview data and clear state
    Returns None if no previews were added
    """
    preview = _get_preview_state()
    if not preview:
        return None

    result = preview.copy()
    preview.clear()
    return result


# =============================================================================
# Public API
# =============================================================================

def show_image(
    image: torch.Tensor,
    image_type: str = "temp",
    subfolder: str = "ComfyUI-Previews"
) -> None:
    """
    Display an image preview on the node

    Args:
        image: Image tensor (supports multiple formats):
               - [height, width, channels] - Single image
               - [batch, height, width, channels] - Batch of images
               - [height, width] - Single channel (will be converted to RGB)
        image_type: "temp" or "output" (temp gets deleted, output persists)
        subfolder: Subfolder in output directory for organization

    Example:
        def process_image(img: ImageTensor) -> ImageTensor:
            result = blur(img)
            show_image(result)  # Shows on node
            return result
    """
    # Import here to avoid circular dependencies
    try:
        import folder_paths # type: ignore
    except ImportError:
        print("Warning: folder_paths not available, cannot save preview images")
        return

    unique_id = _get_current_unique_id()
    if unique_id is None:
        print("Warning: show_image called outside node execution context")
        return

    # Handle batch dimension
    images = image if len(image.shape) == 4 else image.unsqueeze(0)

    preview = _get_preview_state()
    if "images" not in preview:
        preview["images"] = []

    for single_image in images:
        # Convert to [H, W, C] format
        if len(single_image.shape) == 2:
            # Grayscale [H, W] -> [H, W, 1]
            single_image = single_image.unsqueeze(-1)

        # Convert single channel to RGB
        if single_image.shape[-1] == 1:
            single_image = torch.cat([single_image] * 3, dim=-1)

        # Move to CPU and convert to numpy
        img_np = single_image.cpu().numpy()

        # Ensure values are in [0, 255] range
        img_np = np.clip(img_np * 255.0, 0, 255).astype(np.uint8)

        # Convert to PIL Image
        pil_image = Image.fromarray(img_np)

        # Generate unique filename
        img_hash = hashlib.md5(pil_image.tobytes()).hexdigest()[:8]
        filename = f"preview-{unique_id}_{img_hash}.png"

        # Get output directory
        output_dir = Path(folder_paths.get_directory_by_type(image_type))
        full_path = output_dir / subfolder / filename

        # Create directory if needed
        full_path.parent.mkdir(parents=True, exist_ok=True)

        # Save image
        pil_image.save(str(full_path), compress_level=4)

        # Add to preview list
        preview["images"].append({
            "filename": filename,
            "subfolder": subfolder,
            "type": image_type
        })


def show_text(text: str) -> None:
    """
    Display text preview on the node

    Args:
        text: Text to display

    Example:
        def analyze_image(img: ImageTensor) -> str:
            stats = compute_stats(img)
            show_text(f"Mean: {stats.mean:.3f}\\nStd: {stats.std:.3f}")
            return f"Stats computed"
    """
    unique_id = _get_current_unique_id()
    if unique_id is None:
        print("Warning: show_text called outside node execution context")
        return

    preview = _get_preview_state()
    if "text" not in preview:
        preview["text"] = []

    preview["text"].append(text)


# =============================================================================
# Helper Functions
# =============================================================================

def tensor_to_pil(tensor: torch.Tensor) -> Image.Image:
    """
    Convert a tensor to PIL Image (utility function)

    Args:
        tensor: Image tensor [H, W, C] or [H, W]

    Returns:
        PIL Image
    """
    # Handle grayscale
    if len(tensor.shape) == 2:
        tensor = tensor.unsqueeze(-1)

    # Convert single channel to RGB
    if tensor.shape[-1] == 1:
        tensor = torch.cat([tensor] * 3, dim=-1)

    # To numpy
    img_np = tensor.cpu().numpy()
    img_np = np.clip(img_np * 255.0, 0, 255).astype(np.uint8)

    return Image.fromarray(img_np)


def pil_to_tensor(image: Image.Image) -> torch.Tensor:
    """
    Convert PIL Image to tensor (utility function)

    Args:
        image: PIL Image

    Returns:
        Tensor in [H, W, C] format with values in [0, 1]
    """
    # Convert to RGB if needed
    if image.mode != 'RGB':
        image = image.convert('RGB')

    # To numpy and normalize
    img_np = np.array(image).astype(np.float32) / 255.0

    # To tensor
    return torch.from_numpy(img_np)