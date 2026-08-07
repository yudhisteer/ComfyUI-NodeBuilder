"""
Hot Module Reloading Infrastructure

Tracks module modification times and function checksums to enable
automatic reloading of node functions when source code changes.
"""

from typing import Callable
import hashlib
import importlib
import os
import logging
import inspect


# =============================================================================
# Hot Module Reloading Infrastructure
# =============================================================================

# Track module modification times for hot reload
_module_reload_times: dict[str, float] = {}

# Store function references by qualified name
_function_registry: dict[str, Callable] = {}

# Store function checksums to detect changes
_function_checksums: dict[str, str] = {}

# Store function update times
_function_update_times: dict[str, float] = {}

# Enable/disable hot reload (default: enabled)
HOT_RELOAD_ENABLED = True


def _compute_function_checksum(func: Callable) -> str:
    """
    Compute SHA256 checksum of function source code

    Args:
        func: Function to compute checksum for

    Returns:
        Hex string of checksum, or empty string if source unavailable
    """
    try:
        source_code = inspect.getsource(func)
        return hashlib.sha256(source_code.encode('utf-8')).hexdigest()
    except (OSError, TypeError) as e:
        logging.debug(f"Could not get source for {func.__qualname__}: {e}")
        return ""


def _register_function(func: Callable, checksum: str, timestamp: float) -> None:
    """
    Register a function with its checksum and timestamp

    Args:
        func: Function to register
        checksum: Source code checksum
        timestamp: File modification timestamp
    """
    qualname = func.__qualname__
    _function_registry[qualname] = func
    _function_checksums[qualname] = checksum
    _function_update_times[qualname] = timestamp


def _get_latest_version_of_func(func: Callable) -> Callable:
    """
    Get the latest version of a function, reloading module if necessary

    Args:
        func: Original function reference

    Returns:
        Latest version of the function (reloaded if changed)
    """
    if not HOT_RELOAD_ENABLED:
        return func

    # Get module and file info
    module_name = func.__module__
    if not module_name or module_name == '__main__':
        return func

    try:
        module = importlib.import_module(module_name)
        module_file = getattr(module, '__file__', None)

        if not module_file or not os.path.exists(module_file):
            return func

        # Check if module file was modified
        current_mtime = os.path.getmtime(module_file)
        last_reload_time = _module_reload_times.get(module_name, 0)

        if current_mtime > last_reload_time:
            # Module file changed - reload it
            logging.debug(f"Hot reload: {module_name} changed, reloading")
            importlib.reload(module)
            _module_reload_times[module_name] = current_mtime

            # Get updated function from reloaded module
            if hasattr(module, func.__name__):
                updated_func = getattr(module, func.__name__)

                # Check if function actually changed
                new_checksum = _compute_function_checksum(updated_func)
                old_checksum = _function_checksums.get(func.__qualname__, "")

                if new_checksum != old_checksum:
                    logging.debug(f"Hot reload: {func.__qualname__} updated")
                    _register_function(updated_func, new_checksum, current_mtime)
                    return updated_func

        # Return cached function (may be updated from previous reload)
        return _function_registry.get(func.__qualname__, func)

    except Exception as e:
        logging.error(f"Hot reload failed for {func.__qualname__}: {e}")
        return func