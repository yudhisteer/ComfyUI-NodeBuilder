from node_builder import node, InputConfig, WidgetType, DisplayMode

# Float Slider Example
@node(
    category="NodeBuilder/Basics",
    display_name="Float Slider Example",
    threshold=InputConfig(
        type=WidgetType.FLOAT,
        default=0.5,
        min=0.0,
        max=1.0,
        step=0.01,
        display=DisplayMode.SLIDER
    ),
    multiplier=InputConfig(
        type=WidgetType.FLOAT,
        default=2.5,
        min=0.0,
        max=10.0,
        step=0.1,
        display=DisplayMode.NUMBER
    )
)
def float_slider_example(threshold: float, multiplier: float) -> str:
    result = threshold * multiplier
    info = f"threshold={threshold:.2f} × multiplier={multiplier:.2f} = {result:.2f}"
    print(info)
    return info


# Threshold Tuner Example
@node(
    category="NodeBuilder/Basics",
    display_name="Threshold Tuner Example",
    threshold=InputConfig(
        type=WidgetType.FLOAT,
        default=0.5,
        min=0.0,
        max=1.0,
        step=0.01,
        display=DisplayMode.SLIDER
    ),
    fine_tune=InputConfig(
        type=WidgetType.FLOAT,
        default=0.0,
        min=-0.1,
        max=0.1,
        step=0.001,
        display=DisplayMode.NUMBER
    )
)
def threshold_tuner_example(threshold: float, fine_tune: float) -> str:
    final = max(0.0, min(1.0, threshold + fine_tune))
    result = f"Threshold: {threshold:.2f} + Fine Tune: {fine_tune:.3f} = Final: {final:.3f}"
    print(result)
    return result
