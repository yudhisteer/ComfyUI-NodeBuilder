"""
ComfyUI Node Decorator System

Provides the main decorator for converting Python functions into ComfyUI nodes
with automatic type detection, hot reloading, and preview support.
"""

from typing import Callable, Union, get_origin, get_args
import inspect
import os
import logging

# Import from local modules
from .config import NodeConfig, InputConfig, WidgetType, DisplayMode
from .hot_reload import (
    _compute_function_checksum,
    _register_function,
    _get_latest_version_of_func,
    _module_reload_times
)

# Import semantic type system
from .semantic_types import get_comfy_type

# Import preview system
from .preview_system import (
    _set_current_unique_id,
    _clear_preview_state,
    _get_and_clear_preview
)

# Import log streaming (will register web routes)
try:
    from . import log_streaming
    LOG_STREAMING_AVAILABLE = True
except ImportError:
    logging.warning("Log streaming not available - install required dependencies")
    LOG_STREAMING_AVAILABLE = False


class ComfyNode:
    """
    Pydantic-based decorator to convert a function into a ComfyUI node

    Example:
        @ComfyNode(NodeConfig(
            category="Image/Processing",
            display_name="Blur Image",
            inputs={
                "strength": InputConfig(type=WidgetType.FLOAT, default=0.5, min=0.0, max=1.0)
            }
        ))
        def blur_image(image: 'IMAGE', strength: float) -> 'IMAGE':
            # Process image
            return blurred_image
    """

    # Class-level registries
    NODE_CLASS_MAPPINGS = {}
    NODE_DISPLAY_NAME_MAPPINGS = {}

    def __init__(self, config: NodeConfig):
        """
        Initialize decorator with Pydantic configuration

        Args:
            config: NodeConfig instance with all node settings
        """
        # Validate config using Pydantic
        if not isinstance(config, NodeConfig):
            raise TypeError("config must be a NodeConfig instance")

        self.config = config

    def __call__(self, func: Callable) -> type:
        """Convert function to ComfyUI node class"""
        func_name = func.__name__
        display_name = self.config.display_name or func_name.replace('_', ' ').title()

        # Register function for hot reload
        try:
            module_file = inspect.getfile(func)
            if os.path.exists(module_file):
                mtime = os.path.getmtime(module_file)
                checksum = _compute_function_checksum(func)
                _register_function(func, checksum, mtime)
                _module_reload_times[func.__module__] = mtime
                logging.debug(f"Registered {func.__qualname__} for hot reload")
        except (TypeError, OSError) as e:
            logging.debug(f"Could not register {func.__qualname__} for hot reload: {e}")

        # Get function signature
        sig = inspect.signature(func)

        # Build INPUT_TYPES
        input_types = {"required": {}, "hidden": {}}

        # Always add unique_id for preview system support
        input_types["hidden"]["unique_id"] = "UNIQUE_ID"

        for param_name, param in sig.parameters.items():
            # Skip unique_id if it's in function signature (already handled above)
            if param_name == "unique_id":
                continue

            if param_name in self.config.inputs:
                # Use configured input
                comfy_type = self.config.inputs[param_name].to_comfy_type()
            else:
                # Auto-detect from type hints
                param_type = param.annotation
                default_value = param.default if param.default != inspect.Parameter.empty else None
                comfy_type = self._auto_detect_type(param_type, default_value)

            input_types["required"][param_name] = comfy_type

        # Determine return names
        return_names = self.config.return_names
        if return_names is None:
            if len(self.config.return_types) == 1:
                return_names = ("output",)
            else:
                return_names = tuple(f"output_{i}" for i in range(len(self.config.return_types)))

        # Store function docstring as description
        description = self.config.description or func.__doc__

        # Create the node class
        class DynamicNode:
            DESCRIPTION = description

            @classmethod
            def INPUT_TYPES(cls):
                return input_types

            RETURN_TYPES = self.config.return_types
            RETURN_NAMES = return_names
            FUNCTION = "execute"
            CATEGORY = self.config.category
            OUTPUT_NODE = self.config.output_node

            def execute(self, **kwargs):
                # Extract and set unique_id for preview system
                unique_id = kwargs.get("unique_id")
                if unique_id is not None:
                    _set_current_unique_id(str(unique_id))
                    _clear_preview_state()

                # Get prompt_id from PromptServer (not from kwargs)
                prompt_id = "unknown"
                if LOG_STREAMING_AVAILABLE:
                    try:
                        from server import PromptServer
                        prompt_id = str(PromptServer.instance.last_prompt_id)
                    except (ImportError, AttributeError):
                        prompt_id = "unknown"

                # Remove unique_id from kwargs if function doesn't expect it
                func_params = set(sig.parameters.keys())
                if "unique_id" not in func_params:
                    kwargs.pop("unique_id", None)

                # Get latest version of function (hot reload)
                latest_func = _get_latest_version_of_func(func)

                # Capture logs if log streaming is available
                if LOG_STREAMING_AVAILABLE and unique_id:
                    with log_streaming.capture_logs(prompt_id, str(unique_id)):
                        # Call latest function version
                        result = latest_func(**kwargs)
                else:
                    # Call without log capture
                    result = latest_func(**kwargs)

                # Ensure result is a tuple
                if not isinstance(result, tuple):
                    result = (result,)

                # Check for preview data
                preview_data = _get_and_clear_preview()
                if preview_data:
                    # Return in ComfyUI preview format: {"ui": {...}, "result": (...)}
                    return {"ui": preview_data, "result": result}

                return result

        # Register the node
        ComfyNode.NODE_CLASS_MAPPINGS[func_name] = DynamicNode
        ComfyNode.NODE_DISPLAY_NAME_MAPPINGS[func_name] = display_name

        return DynamicNode

    def _auto_detect_type(self, param_type, default_value) -> tuple:
        """Auto-detect ComfyUI type from Python type hints"""
        # First, check if it's a registered semantic type
        comfy_name = get_comfy_type(param_type)
        if comfy_name:
            # Semantic types don't need config (they're connection-only types)
            return (comfy_name,)

        # String types
        if param_type in (str, 'str'):
            return ("STRING", {"default": default_value or "", "multiline": False})

        # Integer types
        if param_type in (int, 'int'):
            return ("INT", {"default": default_value or 0, "min": 0, "max": 10000, "step": 1})

        # Float types
        if param_type in (float, 'float'):
            return ("FLOAT", {"default": default_value or 0.0, "min": 0.0, "max": 1.0, "step": 0.01})

        # Boolean types
        if param_type in (bool, 'bool'):
            return ("BOOLEAN", {"default": default_value or False})

        # ComfyUI special types as strings (backward compatibility)
        if param_type in ('IMAGE', 'MASK', 'LATENT', 'MODEL', 'CLIP', 'VAE', 'CONDITIONING'):
            return (param_type,)

        # Default to STRING
        return ("STRING", {"default": str(default_value) if default_value else ""})


# Convenience function to get all registered nodes
def get_node_mappings():
    """Get the node mappings to export in __init__.py"""
    return ComfyNode.NODE_CLASS_MAPPINGS, ComfyNode.NODE_DISPLAY_NAME_MAPPINGS


# Shorthand for creating configs
def node(
    category: str = "CVS2AutoAnnotation",
    display_name: str = None,
    return_types: tuple[str, ...] = ("STRING",),
    return_names: tuple[str, ...] = None,
    output_node: bool = False,
    **inputs
) -> ComfyNode:
    """
    Shorthand decorator for creating nodes

    Example:
        @node(
            category="Image/Processing",
            display_name="Blur",
            strength=InputConfig(type=WidgetType.FLOAT, min=0.0, max=1.0)
        )
        def blur(image: 'IMAGE', strength: float) -> 'IMAGE':
            return blurred
    """
    # Convert kwargs to InputConfig dict
    input_configs = {}
    for key, value in inputs.items():
        if isinstance(value, InputConfig):
            input_configs[key] = value
        else:
            # Try to convert to InputConfig
            input_configs[key] = InputConfig(**value) if isinstance(value, dict) else value

    config = NodeConfig(
        category=category,
        display_name=display_name,
        return_types=return_types,
        return_names=return_names,
        inputs=input_configs,
        output_node=output_node
    )
    return ComfyNode(config)