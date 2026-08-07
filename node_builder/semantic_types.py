"""
Semantic type system for ComfyUI nodes
Provides type-safe tensor and object types with optional runtime verification
"""

import torch
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass


# =============================================================================
# Semantic Tensor Types
# =============================================================================

class ImageTensor(torch.Tensor):
    """4D tensor representing images: [batch, height, width, channels]"""
    pass


class MaskTensor(torch.Tensor):
    """3D tensor representing masks: [batch, height, width]"""
    pass


class LatentTensor(torch.Tensor):
    """Latent space tensor from VAE encoder"""
    pass


class ConditioningTensor(torch.Tensor):
    """CLIP conditioning tensor"""
    pass


class ModelTensor(torch.Tensor):
    """Model weights tensor"""
    pass


class SigmasTensor(torch.Tensor):
    """Noise schedule sigmas tensor"""
    pass


# =============================================================================
# Special Types
# =============================================================================

class AnyType(str):
    """Wildcard type that matches any other type"""
    def __ne__(self, __value: object) -> bool:
        return False


class NumberType:
    """Abstract number type (int or float)"""
    pass


class Color(str):
    """Color string (hex or named)"""
    def __new__(cls, value):
        return super().__new__(cls, value)


# Singleton instance
any_type = AnyType("*")


# =============================================================================
# Type Verifiers
# =============================================================================

class TypeVerifier:
    """Base class for runtime type verification"""

    def __call__(self, value: Any) -> None:
        """Verify the value. Raise exception if invalid."""
        raise NotImplementedError()


class TensorVerifier(TypeVerifier):
    """Verifies tensor shapes, channels, and value ranges"""

    def __init__(
        self,
        tensor_type_name: str,
        allowed_shapes: Optional[list[int]] = None,  # e.g., [3, 4] for 3D or 4D
        allowed_channels: Optional[list[int]] = None,  # e.g., [1, 3, 4] for B&W, RGB, RGBA
        allowed_range: Optional[tuple[float, float]] = None,  # e.g., (0, 1)
    ):
        self.tensor_type_name = tensor_type_name
        self.allowed_shapes = allowed_shapes
        self.allowed_channels = allowed_channels
        self.allowed_range = allowed_range

    def __call__(self, tensor: Any) -> None:
        if not isinstance(tensor, torch.Tensor):
            raise TypeError(
                f"Expected {self.tensor_type_name} to be a torch.Tensor, "
                f"got {type(tensor).__name__}"
            )

        # Check shape dimensions
        if self.allowed_shapes is not None:
            if len(tensor.shape) not in self.allowed_shapes:
                raise ValueError(
                    f"{self.tensor_type_name} must have {self.allowed_shapes}D shape, "
                    f"got {len(tensor.shape)}D: {tensor.shape}"
                )

        # Check channels (last dimension)
        if self.allowed_channels is not None:
            if tensor.shape[-1] not in self.allowed_channels:
                raise ValueError(
                    f"{self.tensor_type_name} must have channels in {self.allowed_channels}, "
                    f"got {tensor.shape[-1]}"
                )

        # Check value range
        if self.allowed_range is not None:
            min_val, max_val = self.allowed_range
            if tensor.min() < min_val or tensor.max() > max_val:
                raise ValueError(
                    f"{self.tensor_type_name} values must be in range [{min_val}, {max_val}], "
                    f"got [{tensor.min():.4f}, {tensor.max():.4f}]"
                )


class MultiTypeVerifier(TypeVerifier):
    """Verifies value is one of multiple allowed types"""

    def __init__(self, allowed_types: list[type]):
        self.allowed_types = allowed_types

    def __call__(self, value: Any) -> None:
        if not any(isinstance(value, t) for t in self.allowed_types):
            type_names = [t.__name__ for t in self.allowed_types]
            raise TypeError(
                f"Expected one of {type_names}, got {type(value).__name__}"
            )


class AnythingVerifier(TypeVerifier):
    """Always passes - for wildcard types"""

    def __call__(self, value: Any) -> None:
        pass


# =============================================================================
# Type Registry
# =============================================================================

@dataclass
class TypeInfo:
    """Metadata about a registered type"""
    python_type: type
    comfy_name: str
    verifier: Optional[TypeVerifier] = None


class TypeRegistry:
    """Central registry for ComfyUI type mappings"""

    def __init__(self):
        # Map: fully qualified Python type name -> TypeInfo
        self._type_map: Dict[str, TypeInfo] = {}
        # Map: ComfyUI type name -> Python type
        self._comfy_to_python: Dict[str, type] = {}

        # Register default types
        self._register_defaults()

    def _register_defaults(self):
        """Register built-in types"""
        # Primitives
        self.register(int, "INT")
        self.register(float, "FLOAT", verifier=MultiTypeVerifier([float, int]))
        self.register(str, "STRING")
        self.register(bool, "BOOLEAN")
        self.register(NumberType, "NUMBER", verifier=MultiTypeVerifier([float, int]))

        # Special types
        self.register(Color, "COLOR")
        self.register(AnyType, any_type, verifier=AnythingVerifier())

        # Tensor types with verification
        self.register(
            ImageTensor,
            "IMAGE",
            verifier=TensorVerifier("IMAGE", allowed_shapes=[4], allowed_channels=[1, 3, 4])
        )
        self.register(
            MaskTensor,
            "MASK",
            verifier=TensorVerifier("MASK", allowed_shapes=[3], allowed_range=(0, 1))
        )
        self.register(
            LatentTensor,
            "LATENT",
            verifier=TensorVerifier("LATENT")
        )
        self.register(
            ConditioningTensor,
            "CONDITIONING",
            verifier=TensorVerifier("CONDITIONING")
        )
        self.register(
            ModelTensor,
            "MODEL",
            verifier=TensorVerifier("MODEL")
        )
        self.register(
            SigmasTensor,
            "SIGMAS",
            verifier=TensorVerifier("SIGMAS")
        )

    def register(
        self,
        python_type: type,
        comfy_name: str,
        verifier: Optional[TypeVerifier] = None
    ):
        """Register a Python type to ComfyUI type mapping"""
        qualified_name = self._get_qualified_name(python_type)

        # Don't override existing registrations
        if qualified_name in self._type_map:
            return

        self._type_map[qualified_name] = TypeInfo(
            python_type=python_type,
            comfy_name=comfy_name,
            verifier=verifier
        )

        # First registration for this ComfyUI name wins
        if comfy_name not in self._comfy_to_python:
            self._comfy_to_python[comfy_name] = python_type

    def get_comfy_name(self, python_type: type) -> Optional[str]:
        """Get ComfyUI type name for a Python type"""
        qualified_name = self._get_qualified_name(python_type)
        info = self._type_map.get(qualified_name)
        return info.comfy_name if info else None

    def get_python_type(self, comfy_name: str) -> Optional[type]:
        """Get Python type for a ComfyUI type name"""
        return self._comfy_to_python.get(comfy_name)

    def get_verifier(self, comfy_name: str) -> Optional[TypeVerifier]:
        """Get verifier for a ComfyUI type"""
        python_type = self._comfy_to_python.get(comfy_name)
        if not python_type:
            return None
        qualified_name = self._get_qualified_name(python_type)
        info = self._type_map.get(qualified_name)
        return info.verifier if info else None

    @staticmethod
    def _get_qualified_name(cls: type) -> str:
        """Get fully qualified name for a type"""
        return f"{cls.__module__}.{cls.__qualname__}"


# Global registry instance
_type_registry = TypeRegistry()


# =============================================================================
# Public API
# =============================================================================

def register_type(
    python_type: type,
    comfy_name: str,
    verifier: Optional[TypeVerifier] = None
):
    """
    Register a custom Python type for use in ComfyUI nodes

    Args:
        python_type: The Python type/class
        comfy_name: The ComfyUI type name (e.g., "IMAGE", "MASK")
        verifier: Optional verifier for runtime validation

    Example:
        class MyCustomTensor(torch.Tensor):
            pass

        register_type(
            MyCustomTensor,
            "MY_CUSTOM",
            verifier=TensorVerifier("MY_CUSTOM", allowed_shapes=[3, 4])
        )
    """
    _type_registry.register(python_type, comfy_name, verifier)


def get_comfy_type(python_type: type) -> Optional[str]:
    """Get the ComfyUI type name for a Python type"""
    return _type_registry.get_comfy_name(python_type)


def get_python_type(comfy_name: str) -> Optional[type]:
    """Get the Python type for a ComfyUI type name"""
    return _type_registry.get_python_type(comfy_name)


def get_verifier(comfy_name: str) -> Optional[TypeVerifier]:
    """Get the verifier for a ComfyUI type"""
    return _type_registry.get_verifier(comfy_name)