from node_builder import node, InputConfig, WidgetType


@node(
    category="NodeBuilder/Basics",
    display_name="Boolean Toggle Example",
    enable_processing=InputConfig(
        type=WidgetType.BOOLEAN,
        default=True
    ),
    verbose_output=InputConfig(
        type=WidgetType.BOOLEAN,
        default=False
    ),
    use_cache=InputConfig(
        type=WidgetType.BOOLEAN,
        default=True
    )
)
def boolean_toggle_example(enable_processing: bool, verbose_output: bool, use_cache: bool) -> str:
    status = f"Processing: {enable_processing}, Verbose: {verbose_output}, Cache: {use_cache}"

    if verbose_output:
        print(f"[VERBOSE] {status}")

    if enable_processing:
        result = "✓ Processing enabled"
        if use_cache:
            result += " (with cache)"
    else:
        result = "⏸ Processing disabled"

    return result
