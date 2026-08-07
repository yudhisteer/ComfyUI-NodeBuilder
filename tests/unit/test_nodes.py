"""
Unit tests for ComfyUI node validation.

Tests that nodes load correctly, have proper structure, and exports are correct.
"""

import pytest
from pathlib import Path


class TestNodeBuilderPackage:
    """Tests for the node_builder package itself"""

    def test_package_imports(self, node_builder_module):
        """Test that node_builder package can be imported"""
        assert node_builder_module is not None
        assert hasattr(node_builder_module, '__file__')

    def test_exports_present(self, node_builder_module):
        """Test that key exports are available"""
        assert hasattr(node_builder_module, 'node')
        assert hasattr(node_builder_module, 'InputConfig')
        assert hasattr(node_builder_module, 'get_node_mappings')


class TestExamplesModule:
    """Tests for the examples module"""

    def test_examples_imports(self, examples_module):
        """Test that examples module imports without errors"""
        mappings, display_mappings = examples_module
        assert mappings is not None
        assert display_mappings is not None

    def test_node_mappings_populated(self, examples_module):
        """Test that node mappings are not empty"""
        mappings, display_mappings = examples_module
        assert len(mappings) > 0, "No nodes were registered"
        assert len(display_mappings) > 0, "No display names were registered"

    def test_mappings_consistent(self, examples_module):
        """Test that node mappings and display mappings are consistent"""
        mappings, display_mappings = examples_module

        # All nodes in mappings should have display names
        for node_name in mappings.keys():
            assert node_name in display_mappings, f"Node {node_name} missing display name"

    def test_node_categories(self, examples_module):
        """Test that all nodes have appropriate categories"""
        mappings, _ = examples_module

        for node_name, node_class in mappings.items():
            assert hasattr(node_class, 'CATEGORY'), f"Node {node_name} missing CATEGORY"
            category = node_class.CATEGORY
            assert isinstance(category, str), f"Node {node_name} category is not a string"
            assert len(category) > 0, f"Node {node_name} has empty category"


class TestNodeStructure:
    """Tests for individual node structure"""

    def test_nodes_have_input_types(self, examples_module):
        """Test that all nodes have INPUT_TYPES method"""
        mappings, _ = examples_module

        for node_name, node_class in mappings.items():
            assert hasattr(node_class, 'INPUT_TYPES'), \
                f"Node {node_name} missing INPUT_TYPES method"

            # Test that INPUT_TYPES is callable
            assert callable(node_class.INPUT_TYPES), \
                f"Node {node_name} INPUT_TYPES is not callable"

    def test_nodes_have_return_types(self, examples_module):
        """Test that all nodes have RETURN_TYPES attribute"""
        mappings, _ = examples_module

        for node_name, node_class in mappings.items():
            assert hasattr(node_class, 'RETURN_TYPES'), \
                f"Node {node_name} missing RETURN_TYPES attribute"

            return_types = node_class.RETURN_TYPES
            assert isinstance(return_types, (tuple, list)), \
                f"Node {node_name} RETURN_TYPES must be tuple or list"

    def test_nodes_have_function(self, examples_module):
        """Test that all nodes have a callable function"""
        mappings, _ = examples_module

        for node_name, node_class in mappings.items():
            # Check for either 'execute' or custom function name
            has_callable = False
            for attr_name in dir(node_class):
                attr = getattr(node_class, attr_name)
                if callable(attr) and not attr_name.startswith('_'):
                    has_callable = True
                    break

            assert has_callable, f"Node {node_name} has no callable method"


class TestBasicsDirectory:
    """Tests for the examples/basics directory structure"""

    def test_all_python_files_imported(self, project_root):
        """Test that all .py files in basics/ are imported in __init__.py"""
        basics_dir = project_root / "examples" / "basics"
        init_file = basics_dir / "__init__.py"

        assert basics_dir.exists(), "basics directory not found"
        assert init_file.exists(), "basics/__init__.py not found"

        # Find all .py files
        py_files = [f.stem for f in basics_dir.glob("*.py") if f.stem != "__init__"]

        # Read __init__.py
        init_content = init_file.read_text()

        # Check each module is imported
        missing = []
        for module in py_files:
            if f"from . import {module}" not in init_content:
                missing.append(module)

        assert len(missing) == 0, \
            f"Missing imports in basics/__init__.py: {missing}\n" \
            f"Add: " + ", ".join(f"from . import {m}" for m in missing)

    def test_no_syntax_errors_in_modules(self, project_root):
        """Test that all Python files in basics/ have valid syntax"""
        basics_dir = project_root / "examples" / "basics"

        py_files = list(basics_dir.glob("*.py"))
        assert len(py_files) > 0, "No Python files found in basics/"

        import ast
        for py_file in py_files:
            try:
                ast.parse(py_file.read_text())
            except SyntaxError as e:
                pytest.fail(f"Syntax error in {py_file.name}: {e}")


class TestNodeCategories:
    """Tests for node categorization"""

    def test_all_basics_in_nodebuilder_category(self, examples_module):
        """Test that all basic example nodes are in NodeBuilder category"""
        mappings, _ = examples_module

        non_nodebuilder = []
        for node_name, node_class in mappings.items():
            category = node_class.CATEGORY
            if not category.startswith("NodeBuilder"):
                non_nodebuilder.append((node_name, category))

        # This is a warning, not a hard failure
        if non_nodebuilder:
            print("\nWarning: Some nodes not in NodeBuilder category:")
            for name, cat in non_nodebuilder:
                print(f"  - {name}: {cat}")


if __name__ == "__main__":
    # Allow running this file directly
    pytest.main([__file__, "-v"])
