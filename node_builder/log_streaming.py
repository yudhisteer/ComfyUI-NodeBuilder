"""
Real-time log streaming system for ComfyUI nodes

Captures stdout and logging output from node execution and streams it to browser.
Adapted from ComfyUI-EasyNodes.
"""

import asyncio
import html
import io
import logging
import os
import re
import sys
import traceback
from collections import defaultdict
from contextlib import contextmanager
from typing import Optional

from aiohttp import web
from ansi2html import Ansi2HTMLConverter

# Import ComfyUI server
try:
    from server import PromptServer
    routes = PromptServer.instance.routes
except Exception as e:
    # Fallback if not running in ComfyUI or if import fails
    logging.warning(f"Could not import PromptServer - log streaming will not work: {e}")
    routes = None


# =============================================================================
# Global State
# =============================================================================

# Map: (prompt_id, node_id) -> CloseableBufferWrapper
_log_buffers: dict[tuple[str, str], 'CloseableBufferWrapper'] = {}

# Map: prompt_id -> set of node_ids that have logs
_nodes_with_logs: dict[str, set[str]] = defaultdict(set)

# Current prompt ID being executed
_current_prompt_id: Optional[str] = None

# Current node ID being executed
_current_node_id: Optional[str] = None

# ANSI to HTML converter
_ansi_converter = Ansi2HTMLConverter(inline=True, scheme='xterm')


# =============================================================================
# Buffer Wrapper for Capturing Logs
# =============================================================================

class CloseableBufferWrapper(io.StringIO):
    """
    Thread-safe string buffer that can be marked as closed.
    Used to capture stdout/logging during node execution.
    """

    def __init__(self):
        super().__init__()
        self.closed_flag = False

    def close(self):
        """Mark buffer as closed (but don't actually close to allow reading)"""
        self.closed_flag = True

    def is_closed(self):
        """Check if buffer is marked as closed"""
        return self.closed_flag


def _get_buffer(prompt_id: str, node_id: str) -> CloseableBufferWrapper:
    """
    Get or create a log buffer for a specific node execution

    Args:
        prompt_id: ComfyUI prompt ID
        node_id: Node unique ID

    Returns:
        Buffer for capturing logs
    """
    key = (prompt_id, node_id)
    if key not in _log_buffers or _log_buffers[key].is_closed():
        _log_buffers[key] = CloseableBufferWrapper()
        _nodes_with_logs[prompt_id].add(node_id)
    return _log_buffers[key]


def _close_buffer(prompt_id: str, node_id: str):
    """Mark a buffer as closed (node execution finished)"""
    key = (prompt_id, node_id)
    if key in _log_buffers:
        _log_buffers[key].close()


# =============================================================================
# Stdout/Logging Capture
# =============================================================================

class Tee:
    """
    Captures stdout/stderr while still writing to original stream
    Like Unix 'tee' command
    """

    def __init__(self, original_stream, buffer):
        self.original = original_stream
        self.buffer = buffer

    def write(self, data):
        # Write to both original stream and buffer
        self.original.write(data)
        if not self.buffer.is_closed():
            self.buffer.write(data)
        return len(data)

    def flush(self):
        self.original.flush()

    def fileno(self):
        return self.original.fileno()


class LogCapturingHandler(logging.Handler):
    """
    Logging handler that captures log records to a buffer
    """

    def __init__(self, buffer):
        super().__init__()
        self.buffer = buffer
        self.formatter = logging.Formatter(
            '%(levelname)s - %(name)s - %(message)s'
        )

    def emit(self, record):
        if not self.buffer.is_closed():
            msg = self.format(record)
            self.buffer.write(msg + '\n')


@contextmanager
def capture_logs(prompt_id: str, node_id: str):
    """
    Context manager to capture stdout and logging during node execution

    Usage:
        with capture_logs(prompt_id, node_id):
            # Your node code here
            print("This will be captured!")
            logging.info("This too!")
    """
    # Set global context
    global _current_prompt_id, _current_node_id
    _current_prompt_id = prompt_id
    _current_node_id = node_id

    # Get buffer for this execution
    buffer = _get_buffer(prompt_id, node_id)

    # Save original stdout/stderr
    original_stdout = sys.stdout
    original_stderr = sys.stderr

    # Create tee streams
    sys.stdout = Tee(original_stdout, buffer)
    sys.stderr = Tee(original_stderr, buffer)

    # Add logging handler
    log_handler = LogCapturingHandler(buffer)
    logging.root.addHandler(log_handler)

    try:
        yield buffer
    finally:
        # Restore original streams
        sys.stdout = original_stdout
        sys.stderr = original_stderr

        # Remove logging handler
        logging.root.removeHandler(log_handler)

        # Mark buffer as closed
        _close_buffer(prompt_id, node_id)

        # Broadcast to frontend that this node has logs
        _broadcast_logs_updated()


# =============================================================================
# ANSI to HTML Conversion
# =============================================================================

def _convert_ansi_to_html(text: str) -> str:
    """
    Convert ANSI color codes to HTML

    Args:
        text: Text with ANSI codes

    Returns:
        HTML with colors
    """
    try:
        html_text = _ansi_converter.convert(text, full=False)
        return html_text
    except Exception as e:
        logging.error(f"Failed to convert ANSI: {e}")
        return html.escape(text)


def _convert_source_links(text: str) -> str:
    """
    Convert file paths to clickable links

    Converts patterns like:
        /path/to/file.py:123
        File "/path/to/file.py", line 123

    To clickable links that open in editor (if configured)
    """
    # Pattern: /path/to/file.py:123
    pattern1 = r'(/[^\s:]+\.py):(\d+)'

    def replacer(match):
        filepath = match.group(1)
        lineno = match.group(2)
        # Simple file:// link for now
        link = f'<a href="file://{filepath}" style="color: #4da6ff;">{filepath}:{lineno}</a>'
        return link

    text = re.sub(pattern1, replacer, text)

    # Pattern: File "/path/to/file.py", line 123
    pattern2 = r'File "(/[^\s"]+\.py)", line (\d+)'

    def replacer2(match):
        filepath = match.group(1)
        lineno = match.group(2)
        link = f'File "<a href="file://{filepath}" style="color: #4da6ff;">{filepath}</a>", line {lineno}'
        return link

    text = re.sub(pattern2, replacer2, text)

    return text


# =============================================================================
# Broadcast Updates to Frontend
# =============================================================================

def _broadcast_logs_updated():
    """
    Broadcast to frontend which nodes have logs
    This triggers the frontend to show log icons
    """
    try:
        # Get all node IDs that have logs across all prompts
        # This ensures icons persist across multiple executions
        all_node_ids = set()
        for prompt_id, node_id in _log_buffers.keys():
            all_node_ids.add(node_id)

        nodes_with_logs = list(all_node_ids)

        # Send to all connected clients
        PromptServer.instance.send_sync(
            "logs_updated",
            {
                "nodes_with_logs": nodes_with_logs,
                "prompt_id": _current_prompt_id
            },
            None
        )
    except Exception as e:
        logging.error(f"Failed to broadcast logs_updated: {e}")


# =============================================================================
# Web Endpoints
# =============================================================================

if routes:
    @routes.post("/custom_nodes/trigger_log")
    async def trigger_log(request):
        """
        Called when a node starts executing
        Sets the current prompt_id and node_id
        """
        try:
            data = await request.json()
            global _current_prompt_id, _current_node_id
            _current_prompt_id = data.get("prompt_id")
            _current_node_id = data.get("node")

            return web.json_response({"status": "ok"})
        except Exception as e:
            logging.error(f"Error in trigger_log: {e}")
            return web.json_response({"error": str(e)}, status=500)


    @routes.get("/custom_nodes/restore_log_icons")
    async def restore_log_icons(request):
        """
        Called when execution starts to restore all log icons
        """
        try:
            # Broadcast all nodes with logs to restore icons
            _broadcast_logs_updated()
            return web.json_response({"status": "ok"})
        except Exception as e:
            logging.error(f"Error in restore_log_icons: {e}")
            return web.json_response({"error": str(e)}, status=500)


    @routes.get("/custom_nodes/show_log")
    async def show_log(request):
        """
        Show logs for a specific node or all nodes in a prompt

        Query params:
            prompt: prompt_id (required)
            node: node_id (optional, if not provided shows all)
            stream: "true" to enable async streaming (optional)
        """
        try:
            prompt_id = request.query.get("prompt")
            node_id = request.query.get("node")
            stream = request.query.get("stream", "").lower() == "true"

            if not prompt_id:
                return web.Response(text="Missing prompt parameter", status=400)

            # Generate HTML page
            if node_id:
                # Single node view
                html_content = _generate_node_log_html(prompt_id, node_id, stream)
            else:
                # All nodes view
                html_content = _generate_prompt_log_html(prompt_id)

            return web.Response(text=html_content, content_type="text/html")

        except Exception as e:
            logging.error(f"Error in show_log: {e}\n{traceback.format_exc()}")
            return web.Response(text=f"Error: {str(e)}", status=500)


    @routes.get("/custom_nodes/log_stream")
    async def log_stream(request):
        """
        Async streaming endpoint for real-time log updates
        """
        prompt_id = request.query.get("prompt")
        node_id = request.query.get("node")

        if not prompt_id or not node_id:
            return web.Response(text="Missing parameters", status=400)

        # Get buffer - try exact match first
        key = (prompt_id, node_id)
        if key not in _log_buffers:
            # Search for the MOST RECENT logs for this node_id
            found_key = None
            for (p_id, n_id) in reversed(list(_log_buffers.keys())):
                if n_id == node_id:
                    # Check if buffer has actual content (skip empty buffers)
                    if len(_log_buffers[(p_id, n_id)].getvalue()) > 0:
                        found_key = (p_id, n_id)
                        break

            if found_key is None:
                return web.Response(text="No logs found", status=404)

            key = found_key

        buffer = _log_buffers[key]

        # Stream logs
        response = web.StreamResponse()
        response.headers['Content-Type'] = 'text/event-stream'
        response.headers['Cache-Control'] = 'no-cache'
        response.headers['X-Accel-Buffering'] = 'no'
        await response.prepare(request)

        last_position = 0

        try:
            while not buffer.is_closed():
                # Get new content
                current_content = buffer.getvalue()
                if len(current_content) > last_position:
                    new_content = current_content[last_position:]
                    last_position = len(current_content)

                    # Convert ANSI and send
                    html_content = _convert_ansi_to_html(new_content)
                    html_content = _convert_source_links(html_content)

                    await response.write(f"data: {html_content}\n\n".encode('utf-8'))

                await asyncio.sleep(0.1)

            # Send final content
            final_content = buffer.getvalue()
            if len(final_content) > last_position:
                new_content = final_content[last_position:]
                html_content = _convert_ansi_to_html(new_content)
                html_content = _convert_source_links(html_content)
                await response.write(f"data: {html_content}\n\n".encode('utf-8'))

        except Exception as e:
            logging.error(f"Error in log_stream: {e}")
        finally:
            await response.write_eof()

        return response


    @routes.get("/custom_nodes/debug_logs")
    async def debug_logs(request):
        """
        Debug endpoint to see what logs are captured
        """
        html_parts = ["<html><head><title>Debug Logs</title></head>"]
        html_parts.append("<body style='background: #1e1e1e; color: #d4d4d4; font-family: monospace; padding: 20px;'>")
        html_parts.append("<h2>🔍 Debug: Captured Logs</h2>")

        html_parts.append(f"<p><strong>Total buffers:</strong> {len(_log_buffers)}</p>")
        html_parts.append(f"<p><strong>Nodes with logs:</strong> {dict(_nodes_with_logs)}</p>")

        html_parts.append("<h3>Buffer Contents:</h3>")
        if not _log_buffers:
            html_parts.append("<p>No logs captured yet!</p>")
        else:
            for (prompt_id, node_id), buffer in _log_buffers.items():
                content = buffer.getvalue()
                html_parts.append(f"<div style='margin: 20px 0; padding: 10px; background: #252526; border-radius: 5px;'>")
                html_parts.append(f"<p><strong>Prompt:</strong> {prompt_id}, <strong>Node:</strong> {node_id}</p>")
                html_parts.append(f"<p><strong>Closed:</strong> {buffer.is_closed()}</p>")
                html_parts.append(f"<p><strong>Length:</strong> {len(content)} chars</p>")
                html_parts.append(f"<pre style='background: #1e1e1e; padding: 10px;'>{html.escape(content[:500])}</pre>")
                if len(content) > 500:
                    html_parts.append(f"<p><em>... (truncated, {len(content)} total chars)</em></p>")
                html_parts.append(f"<p><a href='/custom_nodes/show_log?prompt={prompt_id}&node={node_id}' style='color: #4da6ff;'>View Full Logs</a></p>")
                html_parts.append("</div>")

        html_parts.append("</body></html>")
        return web.Response(text="".join(html_parts), content_type="text/html")


# =============================================================================
# HTML Generation
# =============================================================================

def _generate_node_log_html(prompt_id: str, node_id: str, stream: bool = False) -> str:
    """Generate HTML page for a single node's logs"""

    key = (prompt_id, node_id)

    # If exact match not found, search for the MOST RECENT logs for this node_id
    if key not in _log_buffers:
        # Find the most recent prompt_id that has logs for this node
        # Since dict maintains insertion order, we reverse to get most recent first
        found_prompt_id = None
        for (p_id, n_id) in reversed(list(_log_buffers.keys())):
            if n_id == node_id:
                # Check if buffer has actual content (skip empty buffers)
                if len(_log_buffers[(p_id, n_id)].getvalue()) > 0:
                    found_prompt_id = p_id
                    key = (p_id, n_id)
                    break

        if found_prompt_id is None:
            return f"""
            <html>
            <head><title>No Logs</title></head>
            <body style="background: #1e1e1e; color: #d4d4d4; font-family: monospace; padding: 20px;">
                <h2>No logs found for node {node_id}</h2>
                <p>Requested Prompt ID: {prompt_id}</p>
                <p>No logs found for this node in any execution.</p>
            </body>
            </html>
            """

        # Update prompt_id to the one we found
        prompt_id = found_prompt_id

    buffer = _log_buffers[key]
    log_content = buffer.getvalue()

    # Convert ANSI to HTML
    html_logs = _convert_ansi_to_html(log_content)
    html_logs = _convert_source_links(html_logs)

    # Escape for display
    html_logs = html_logs.replace('\n', '<br>')

    if stream:
        # Streaming version with JavaScript
        return f"""
        <html>
        <head>
            <title>Node {node_id} - Live Logs</title>
            <style>
                body {{
                    background: #1e1e1e;
                    color: #d4d4d4;
                    font-family: 'Consolas', 'Monaco', monospace;
                    padding: 20px;
                    margin: 0;
                }}
                #log-container {{
                    background: #252526;
                    padding: 15px;
                    border-radius: 5px;
                    white-space: pre-wrap;
                    word-wrap: break-word;
                    max-height: 80vh;
                    overflow-y: auto;
                }}
                .header {{
                    margin-bottom: 20px;
                }}
                a {{ color: #4da6ff; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>🔴 Live Logs: Node {node_id}</h2>
                <p>Prompt: {prompt_id}</p>
            </div>
            <div id="log-container">{html_logs}</div>
            <script>
                const eventSource = new EventSource('/custom_nodes/log_stream?prompt={prompt_id}&node={node_id}');
                const container = document.getElementById('log-container');

                eventSource.onmessage = function(event) {{
                    container.innerHTML += event.data;
                    container.scrollTop = container.scrollHeight;
                }};

                eventSource.onerror = function() {{
                    eventSource.close();
                    console.log('Stream closed');
                }};
            </script>
        </body>
        </html>
        """
    else:
        # Static version
        return f"""
        <html>
        <head>
            <title>Node {node_id} - Logs</title>
            <style>
                body {{
                    background: #1e1e1e;
                    color: #d4d4d4;
                    font-family: 'Consolas', 'Monaco', monospace;
                    padding: 20px;
                    margin: 0;
                }}
                #log-container {{
                    background: #252526;
                    padding: 15px;
                    border-radius: 5px;
                    white-space: pre-wrap;
                    word-wrap: break-word;
                }}
                .header {{
                    margin-bottom: 20px;
                }}
                a {{ color: #4da6ff; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>📜 Logs: Node {node_id}</h2>
                <p>Prompt: {prompt_id}</p>
                <a href="/custom_nodes/show_log?prompt={prompt_id}&node={node_id}&stream=true">View Live Stream</a>
            </div>
            <div id="log-container">{html_logs}</div>
        </body>
        </html>
        """


def _generate_prompt_log_html(prompt_id: str) -> str:
    """Generate HTML page showing all nodes with logs for a prompt"""

    nodes = _nodes_with_logs.get(prompt_id, set())

    if not nodes:
        return f"""
        <html>
        <head><title>No Logs</title></head>
        <body style="background: #1e1e1e; color: #d4d4d4; font-family: monospace; padding: 20px;">
            <h2>No logs found for prompt {prompt_id}</h2>
        </body>
        </html>
        """

    node_links = []
    for node_id in sorted(nodes):
        node_links.append(
            f'<li><a href="/custom_nodes/show_log?prompt={prompt_id}&node={node_id}">Node {node_id}</a></li>'
        )

    return f"""
    <html>
    <head>
        <title>Prompt {prompt_id} - Logs</title>
        <style>
            body {{
                background: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', 'Monaco', monospace;
                padding: 20px;
            }}
            ul {{ list-style: none; padding: 0; }}
            li {{ margin: 10px 0; }}
            a {{ color: #4da6ff; text-decoration: none; }}
            a:hover {{ text-decoration: underline; }}
        </style>
    </head>
    <body>
        <h2>📜 Logs for Prompt {prompt_id}</h2>
        <p>Nodes with logs:</p>
        <ul>
            {"".join(node_links)}
        </ul>
    </body>
    </html>
    """


# =============================================================================
# Public API
# =============================================================================

def get_current_execution_context() -> tuple[Optional[str], Optional[str]]:
    """Get current prompt_id and node_id being executed"""
    return _current_prompt_id, _current_node_id


def set_execution_context(prompt_id: str, node_id: str):
    """Set current execution context"""
    global _current_prompt_id, _current_node_id
    _current_prompt_id = prompt_id
    _current_node_id = node_id


logging.debug("Log streaming module initialized")
