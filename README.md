# ComfyUI-NodeBuilder

Write ComfyUI custom nodes as plain Python functions. One decorator handles the
widgets, type mapping, previews, and hot reload.

```python
from node_builder import node, InputConfig, WidgetType, DisplayMode, ImageTensor

@node(
    category="MyNodes",
    display_name="Blur",
    return_types=("IMAGE",),
    strength=InputConfig(type=WidgetType.FLOAT, default=0.5, min=0.0, max=1.0,
                         display=DisplayMode.SLIDER),
)
def blur(image: ImageTensor, strength: float) -> ImageTensor:
    return do_blur(image, strength)
```

No `INPUT_TYPES` dict, no class boilerplate. Inputs come from the annotations;
outputs are the one thing you still declare by hand (see [Outputs](#outputs)).

## Install

Requires Python 3.11+ and an existing ComfyUI install.

```bash
git clone https://github.com/yudhisteer/ComfyUI-NodeBuilder.git
cd ComfyUI-NodeBuilder
pip install -e .
```

Then expose your nodes to ComfyUI by symlinking your node package into
`custom_nodes/` — the bundled examples work as-is:

```bash
ln -s "$PWD/examples" ~/ComfyUI/custom_nodes/nodebuilder_examples
```

Restart ComfyUI. The new nodes appear under their `category` in the node menu.

## Inputs

Parameters become widgets. Plain type hints are auto-detected:

```python
@node(category="MyNodes")
def add(a: int = 10, b: int = 5) -> int:
    return a + b
```

Pass an `InputConfig` as a keyword matching the parameter name for full control:

```python
@node(
    category="MyNodes",
    mode=InputConfig(choices=["fast", "quality"], default="fast"),   # dropdown
    steps=InputConfig(type=WidgetType.INT, default=20, min=1, max=100, step=1),
    prompt=InputConfig(type=WidgetType.STRING, default="", multiline=True),
)
def generate(mode: str, steps: int, prompt: str) -> str:
    ...
```

`InputConfig` fields: `type`, `choices`, `default`, `min`, `max`, `step`,
`display`, `multiline`, `tooltip`.

`WidgetType` values: `STRING`, `INT`, `FLOAT`, `BOOLEAN`, `IMAGE`, `MASK`,
`LATENT`, `CONDITIONING`, `CLIP`, `VAE`, `MODEL`.

`DisplayMode` is `SLIDER` or `NUMBER` (numeric inputs only).

### Tensor types

For tensor inputs, annotate with a semantic type instead of configuring a
widget. These are empty `torch.Tensor` subclasses that exist only as annotation
markers — a registry maps each to its ComfyUI type string:

| Annotation | ComfyUI type | Shape |
| --- | --- | --- |
| `ImageTensor` | `IMAGE` | `[batch, height, width, channels]` |
| `MaskTensor` | `MASK` | `[batch, height, width]` |
| `LatentTensor` | `LATENT` | VAE latent |
| `ConditioningTensor` | `CONDITIONING` | CLIP conditioning |
| `ModelTensor` | `MODEL` | model weights |
| `SigmasTensor` | `SIGMAS` | noise schedule |

At runtime ComfyUI passes a **plain `torch.Tensor`** — `isinstance(x, ImageTensor)`
is `False`. Write ordinary `torch` code against it; the subclass never
materializes. Use `AnyType` to accept anything.

## Outputs

Outputs default to a single `STRING` named `output`. The return annotation is
**not** inspected — declare anything else explicitly:

```python
@node(
    category="MyNodes",
    return_types=("IMAGE", "MASK"),
    return_names=("processed", "mask"),
)
def split(image: ImageTensor):
    return processed, mask
```

Set `output_node=True` for nodes that terminate a workflow, so they run without
anything consuming their output.

## Previews

Call `show_image` / `show_text` inside the function to render on the node itself:

```python
from node_builder import show_image, show_text

def blur(image: ImageTensor, strength: float) -> ImageTensor:
    result = do_blur(image, strength)
    show_image(result[0])
    show_text(f"blurred at σ={strength:.1f}")
    return result
```

`print()` and `logging` output from a node is streamed to its panel in the UI.

## Hot reload

Enabled by default. Edit a node function and re-run the workflow — ComfyUI picks
up the change without a restart. Adding or removing nodes still needs a restart.

To disable it, set the flag on the submodule that reads it — assigning to
`node_builder.HOT_RELOAD_ENABLED` rebinds only the re-exported name and has no
effect:

```python
import node_builder.hot_reload
node_builder.hot_reload.HOT_RELOAD_ENABLED = False
```

## Your own node pack

Create a directory in `custom_nodes/` whose `__init__.py` imports your modules
and exports the mappings:

```python
import os
import node_builder
from node_builder import get_node_mappings

from . import my_nodes  # import triggers registration

NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS = get_node_mappings()
WEB_DIRECTORY = os.path.join(os.path.dirname(node_builder.__file__), "web")

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
```

`WEB_DIRECTORY` is what wires up the preview and log-streaming frontend — omit
it and those features go quiet.

## Development

```bash
make test      # pytest
make comfyui   # launch ComfyUI
make clean     # remove caches and build artifacts
```

Note that `run.sh` hardcodes local conda and ComfyUI paths; adjust them for your
machine.

## License

MIT — see [LICENSE](LICENSE).
