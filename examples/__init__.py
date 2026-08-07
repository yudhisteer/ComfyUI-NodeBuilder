"""
ComfyUI Custom Nodes - NodeBuilder Examples

Example nodes demonstrating NodeBuilder features.

Usage:
  - Developer: Symlink this directory to ComfyUI/custom_nodes/
  - User: Copy this directory to ComfyUI/custom_nodes/
"""

import os
import node_builder
from node_builder import get_node_mappings, log_streaming

# Import example modules to trigger node registration
from . import basics

# Get registered nodes
NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS = get_node_mappings()

# Startup message
print(f"\n\033[92m[NodeBuilder] Loaded {len(NODE_CLASS_MAPPINGS)} example nodes. 🚀\033[0m\n")

# Web directory for frontend extensions
WEB_DIRECTORY = os.path.join(os.path.dirname(node_builder.__file__), "web")

# ComfyUI exports
__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']