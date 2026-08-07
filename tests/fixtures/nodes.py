"""
Pytest fixtures for node testing.
"""

import pytest
import sys
from pathlib import Path


@pytest.fixture(scope="session")
def project_root():
    """Get the project root directory"""
    tests_dir = Path(__file__).parent.parent
    return tests_dir.parent


@pytest.fixture(scope="session")
def node_builder_module(project_root):
    """Import and return the node_builder module"""
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    import node_builder
    return node_builder


@pytest.fixture(scope="session")
def examples_module(project_root):
    """Import and return the examples module with node mappings"""
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    from examples import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
    return NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS


@pytest.fixture(scope="session")
def node_mappings(examples_module):
    """Get the NODE_CLASS_MAPPINGS dictionary"""
    return examples_module[0]


@pytest.fixture(scope="session")
def display_mappings(examples_module):
    """Get the NODE_DISPLAY_NAME_MAPPINGS dictionary"""
    return examples_module[1]
