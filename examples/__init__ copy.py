"""
ComfyUI Custom Nodes - NodeBuilder Examples

This package provides example custom nodes using the NodeBuilder system.

How it works:
1. node_builder/ (pip installed) provides the @node decorator and Pydantic models
2. Example nodes in this directory use the @node decorator to register themselves
3. When the decorator runs, nodes are registered in ComfyNode.NODE_CLASS_MAPPINGS
4. This __init__.py imports all examples (triggering registration) and exports the mappings

Registration flow:
- @node decorator → ComfyNode.NODE_CLASS_MAPPINGS (automatic)
- Import examples/ → All example nodes registered
- get_node_mappings() → Retrieve all registered nodes
- Export NODE_CLASS_MAPPINGS → ComfyUI discovers nodes

Usage:
- Developer: Symlink this directory to ComfyUI/custom_nodes/
- Users: Move/copy this directory to ComfyUI/custom_nodes/
"""

import os

# Import the node builder to get the node mappings function
from node_builder import get_node_mappings

# Import all example modules - this triggers node registration via decorators
# Each example file uses @node which automatically registers nodes in ComfyNode
from . import basics

# Import log streaming to register web routes
from node_builder import log_streaming

# Get all registered Pydantic-based node mappings
# This retrieves nodes that were registered by the @node decorator
NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS = get_node_mappings()

# Print startup message
print(f"\n\033[92m[NodeBuilder] Loaded {len(NODE_CLASS_MAPPINGS)} example nodes. 🚀\033[0m\n")

# Register web directory for frontend JavaScript extensions
# Construct absolute path to the web directory in the installed node_builder package
import node_builder
WEB_DIRECTORY = os.path.join(os.path.dirname(node_builder.__file__), "web")

# Export for ComfyUI to discover
__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']