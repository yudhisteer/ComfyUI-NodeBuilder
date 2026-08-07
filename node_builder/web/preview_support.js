/**
 * ComfyUI extension to support preview system for custom nodes
 */

import { app } from "../../scripts/app.js";
import { ComfyWidgets } from "../../scripts/widgets.js";

app.registerExtension({
	name: "CVS2AutoAnnotation.PreviewSupport",

	async beforeRegisterNodeDef(nodeType, nodeData, app) {
		// Only apply to CVS2 nodes (check category starts with CVS2)
		const category = nodeData?.category || "";
		if (!category.startsWith("CVS2")) {
			return;
		}

		// Hook into nodes that may have previews
		const onExecuted = nodeType.prototype.onExecuted;
		nodeType.prototype.onExecuted = function (message) {
			onExecuted?.apply(this, arguments);

			// Handle text previews
			if (message?.text) {
				console.log("[PreviewSupport] Text preview:", message.text);

				// Find or create text widget to display preview
				const textArray = Array.isArray(message.text) ? message.text : [message.text];
				const fullText = textArray.join("\n\n");

				// Look for existing text widget
				let textWidget = this.widgets?.find(w => w.name === "preview_text");

				if (!textWidget) {
					// Create new text widget for preview
					textWidget = ComfyWidgets.STRING(this, "preview_text", ["STRING", { multiline: true }], app).widget;
					textWidget.inputEl.readOnly = true;
					textWidget.inputEl.style.opacity = "0.7";
					textWidget.inputEl.style.fontFamily = "monospace";
					textWidget.inputEl.style.fontSize = "12px";

					// Enable scrolling and make it resize with node
					textWidget.inputEl.style.overflowY = "auto";
					textWidget.inputEl.style.overflowX = "auto";
					textWidget.inputEl.style.wordWrap = "break-word";
					textWidget.inputEl.style.whiteSpace = "pre-wrap";
					textWidget.inputEl.style.resize = "none"; // Prevent manual resize

					// Constrain width to node boundaries
					textWidget.inputEl.style.width = "100%";
					textWidget.inputEl.style.maxWidth = "100%";
					textWidget.inputEl.style.boxSizing = "border-box";
				}

				// Update widget value
				textWidget.value = fullText;

				// Calculate height based on content, but cap it
				const lines = fullText.split('\n').length;
				const contentHeight = Math.min(Math.max(lines * 20, 60), 400);

				// Make the widget height dynamic and constrained
				textWidget.inputEl.style.height = `${contentHeight}px`;
				textWidget.inputEl.style.maxHeight = "400px";
				textWidget.inputEl.style.minHeight = "60px";

				// Ensure width stays within node on every update
				textWidget.inputEl.style.width = "100%";
				textWidget.inputEl.style.maxWidth = "100%";
			}

			// Images should be handled automatically by ComfyUI
			// but let's log them for debugging
			if (message?.images) {
				console.log("[PreviewSupport] Image previews:", message.images);
			}
		};
	}
});
