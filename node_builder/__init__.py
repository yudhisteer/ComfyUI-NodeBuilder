"""
Node Builder - A type-safe, Pydantic-based system for creating ComfyUI custom nodes

This package provides a modern decorator-based approach to building ComfyUI nodes
with hot module reloading, semantic types, and built-in preview support.

Example:
    from node_builder import node, InputConfig, WidgetType

    @node(
        category="Image/Processing",
        display_name="Blur Image",
        strength=InputConfig(type=WidgetType.FLOAT, default=0.5, min=0.0, max=1.0)
    )
    def blur_image(image: 'IMAGE', strength: float) -> 'IMAGE':
        # Process image
        return blurred_image
"""

# Core decorator and configuration
from .config import (
    InputConfig,
    NodeConfig,
    WidgetType,
    DisplayMode,
)

from .node_builder import (
    ComfyNode,
    node,
    get_node_mappings,
)

# Hot reload control
from .hot_reload import (
    HOT_RELOAD_ENABLED,
)

# Semantic type system
from .semantic_types import (
    # Tensor types
    ImageTensor,
    MaskTensor,
    LatentTensor,
    ConditioningTensor,
    ModelTensor,
    SigmasTensor,

    # Special types
    AnyType,
    NumberType,
    Color,
    any_type,

    # Type registry functions
    register_type,
    get_comfy_type,
    get_python_type,
    get_verifier,

    # Verifiers
    TypeVerifier,
    TensorVerifier,
    MultiTypeVerifier,
    AnythingVerifier,
)

# Preview system
from .preview_system import (
    show_image,
    show_text,
    tensor_to_pil,
    pil_to_tensor,
)


__all__ = [
    # Core decorator and configuration
    "ComfyNode",
    "node",
    "get_node_mappings",
    "InputConfig",
    "NodeConfig",
    "WidgetType",
    "DisplayMode",

    # Hot reload
    "HOT_RELOAD_ENABLED",

    # Semantic types - Tensor types
    "ImageTensor",
    "MaskTensor",
    "LatentTensor",
    "ConditioningTensor",
    "ModelTensor",
    "SigmasTensor",

    # Semantic types - Special types
    "AnyType",
    "NumberType",
    "Color",
    "any_type",

    # Semantic types - Registry
    "register_type",
    "get_comfy_type",
    "get_python_type",
    "get_verifier",

    # Semantic types - Verifiers
    "TypeVerifier",
    "TensorVerifier",
    "MultiTypeVerifier",
    "AnythingVerifier",

    # Preview system
    "show_image",
    "show_text",
    "tensor_to_pil",
    "pil_to_tensor",
]