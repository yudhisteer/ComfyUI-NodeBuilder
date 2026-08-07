"""
Pydantic Configuration Models for ComfyUI Nodes

Provides type-safe configuration classes for defining node inputs,
outputs, and overall node behavior.
"""

from typing import Optional, Union, Any
from pydantic import BaseModel, Field, field_validator, ConfigDict
from enum import Enum


# Enums for better type safety
class WidgetType(str, Enum):
    """ComfyUI widget types"""
    STRING = "STRING"
    INT = "INT"
    FLOAT = "FLOAT"
    BOOLEAN = "BOOLEAN"
    IMAGE = "IMAGE"
    MASK = "MASK"
    LATENT = "LATENT"
    CONDITIONING = "CONDITIONING"
    CLIP = "CLIP"
    VAE = "VAE"
    MODEL = "MODEL"


class DisplayMode(str, Enum):
    """Display modes for numeric inputs"""
    NUMBER = "number"
    SLIDER = "slider"


class InputConfig(BaseModel):
    """
    Pydantic model for input parameter configuration

    Examples:
        # Dropdown
        InputConfig(choices=["option1", "option2"], default="option1")

        # Integer with range
        InputConfig(type=WidgetType.INT, default=512, min=64, max=2048, step=64)

        # Float slider
        InputConfig(type=WidgetType.FLOAT, default=0.5, min=0.0, max=1.0, display=DisplayMode.SLIDER)

        # Multiline text
        InputConfig(type=WidgetType.STRING, default="Text here", multiline=True)
    """
    model_config = ConfigDict(use_enum_values=True, arbitrary_types_allowed=True)

    # Type configuration
    type: Optional[Union[WidgetType, str]] = Field(default=None, description="Widget type")
    choices: Optional[list[str]] = Field(default=None, description="Dropdown choices (creates combo box)")

    # Default value
    default: Any = Field(default=None, description="Default value")

    # Numeric constraints
    min: Optional[Union[int, float]] = Field(default=None, description="Minimum value (INT/FLOAT)")
    max: Optional[Union[int, float]] = Field(default=None, description="Maximum value (INT/FLOAT)")
    step: Optional[Union[int, float]] = Field(default=None, description="Step increment (INT/FLOAT)")

    # Display options
    display: Optional[DisplayMode] = Field(default=None, description="Display mode for numbers")
    multiline: bool = Field(default=False, description="Multiline text area (STRING only)")

    # Optional parameters
    tooltip: Optional[str] = Field(default=None, description="Tooltip text (if supported)")

    @field_validator('choices')
    @classmethod
    def validate_choices(cls, v):
        """Ensure choices is a non-empty list"""
        if v is not None and len(v) == 0:
            raise ValueError("choices must contain at least one option")
        return v

    @field_validator('type')
    @classmethod
    def validate_type_or_choices(cls, v, info):
        """Ensure either type or choices is specified"""
        choices = info.data.get('choices')
        if v is None and choices is None:
            raise ValueError("Either 'type' or 'choices' must be specified")
        return v

    def to_comfy_type(self) -> tuple:
        """Convert to ComfyUI input type format"""
        # Dropdown/Combo box
        if self.choices:
            if self.default is not None:
                return (self.choices, {"default": self.default})
            return (self.choices,)

        # Build config dictionary
        config = {}

        if self.default is not None:
            config["default"] = self.default
        if self.min is not None:
            config["min"] = self.min
        if self.max is not None:
            config["max"] = self.max
        if self.step is not None:
            config["step"] = self.step
        if self.multiline:
            config["multiline"] = self.multiline
        if self.display:
            config["display"] = self.display

        # Special types without config
        if self.type in [WidgetType.IMAGE, WidgetType.MASK, WidgetType.LATENT,
                        WidgetType.CONDITIONING, WidgetType.CLIP, WidgetType.VAE, WidgetType.MODEL]:
            return (self.type,)

        return (self.type, config) if config else (self.type,)


class NodeConfig(BaseModel):
    """
    Pydantic model for node configuration

    Example:
        NodeConfig(
            category="MyNodes/Image",
            display_name="My Image Processor",
            return_types=("IMAGE", "MASK"),
            return_names=("processed_image", "mask"),
            inputs={
                "mode": InputConfig(choices=["fast", "quality"]),
                "threshold": InputConfig(type=WidgetType.FLOAT, min=0.0, max=1.0)
            }
        )
    """
    model_config = ConfigDict(use_enum_values=True)

    category: str = Field(default="CVS2AutoAnnotation", description="Node category in menu")
    display_name: Optional[str] = Field(default=None, description="Display name in UI")
    return_types: tuple[str, ...] = Field(default=("STRING",), description="Output types")
    return_names: Optional[tuple[str, ...]] = Field(default=None, description="Output names")
    inputs: dict[str, InputConfig] = Field(default_factory=dict, description="Input configurations")
    description: Optional[str] = Field(default=None, description="Node description")
    output_node: bool = Field(default=False, description="Mark as output node (required for workflow execution)")