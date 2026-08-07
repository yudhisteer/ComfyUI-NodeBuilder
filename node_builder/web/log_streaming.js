/**
 * Log Streaming Frontend for ComfyUI Custom Nodes
 * Adapted from ComfyUI-EasyNodes
 */

import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

/**
 * Render log icon on node title bar
 */
function renderLogIcon(node, ctx, titleHeight) {
    if (!node?.has_log) {
        node.logWidth = 0;
        return;
    }

    const logText = "📜";
    const textWidth = ctx.measureText(logText).width;
    node.logWidth = textWidth;

    // Position in top-right corner
    const x = node.size[0] - textWidth - 5;

    ctx.fillText(logText, x, LiteGraph.NODE_TITLE_TEXT_Y - titleHeight);
}

/**
 * Check if a point is inside a rectangle
 */
function isInsideRectangle(x, y, rectX, rectY, rectWidth, rectHeight) {
    return x >= rectX && x <= rectX + rectWidth && y >= rectY && y <= rectY + rectHeight;
}

/**
 * Setup event listeners
 */
api.addEventListener('logs_updated', ({ detail }) => {
    const nodesWithLogs = detail.nodes_with_logs;

    // Only set has_log to true for nodes in the list
    // Don't clear flags for nodes not in the list (they may have logs from previous runs)
    app.graph._nodes.forEach((node) => {
        const strNodeId = "" + node.id;
        if (nodesWithLogs.includes(strNodeId)) {
            node.has_log = true;
        }
    });

    // Force redraw
    app.canvas.setDirty(true);
});

/**
 * Register extension
 */
app.registerExtension({
    name: "CVS2AutoAnnotation.LogStreaming",

    async setup() {
        // Clear has_log when workflow is cleared
        api.addEventListener("status", ({ detail }) => {
            if (!detail) {
                app.graph._nodes.forEach((node) => {
                    node.has_log = false;
                });
                app.canvas.setDirty(true);
            }
        });
    },

    async nodeCreated(node) {
        // Initialize has_log flag
        node.has_log = false;

        // Override onDrawForeground to show log icon
        const originalDrawForeground = node.onDrawForeground;
        node.onDrawForeground = function(ctx) {
            // Call original if it exists
            originalDrawForeground?.apply(this, arguments);

            // Draw log icon
            renderLogIcon(this, ctx, LiteGraph.NODE_TITLE_HEIGHT);
        };

        // Override onMouseDown to handle clicks on log icon
        const originalMouseDown = node.onMouseDown;
        node.onMouseDown = function(_e, localPos) {
            // Check if click is on log icon
            if (this?.has_log && !this.flags.collapsed) {
                const iconX = this.size[0] - this.logWidth - 5;
                const iconY = -LiteGraph.NODE_TITLE_HEIGHT;

                if (isInsideRectangle(
                    localPos[0], localPos[1],
                    iconX, iconY,
                    this.logWidth, LiteGraph.NODE_TITLE_HEIGHT
                )) {
                    const promptId = app.lastPromptId || 'unknown';
                    const url = `/custom_nodes/show_log?prompt=${promptId}&node=${this.id}&stream=true`;
                    window.open(url, `logs_${this.id}`, 'width=900,height=700');
                    return true;
                }
            }

            return originalMouseDown?.apply(this, arguments);
        };

        // Add "View Log" to context menu
        const originalGetExtraMenuOptions = node.getExtraMenuOptions;
        node.getExtraMenuOptions = function(_, options) {
            originalGetExtraMenuOptions?.apply(this, arguments);

            if (this.has_log) {
                options.push({
                    content: "View Log 📜",
                    callback: () => {
                        const promptId = app.lastPromptId || 'unknown';
                        window.open(
                            `/custom_nodes/show_log?prompt=${promptId}&node=${this.id}&stream=true`,
                            `logs_${this.id}`,
                            'width=900,height=700'
                        );
                    }
                });
            }

            return options;
        };
    },

    async afterConfigureGraph() {
        // Clear all has_log flags when loading a new graph
        app.graph._nodes.forEach((node) => {
            node.has_log = false;
        });
    }
});

// Track prompt_id for log access
api.addEventListener("execution_start", ({ detail }) => {
    app.lastPromptId = detail.prompt_id;

    // Don't clear has_log flags here - let logs_updated events manage them
    // This allows icons to persist across executions

    // Request backend to broadcast all existing log icons
    fetch("/custom_nodes/restore_log_icons")
        .then(response => response.json())
        .catch(err => console.error("Failed to restore log icons:", err));
});