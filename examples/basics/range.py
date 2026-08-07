import random

from node_builder import node, InputConfig, WidgetType

# Integer Range Example
@node(
    category="NodeBuilder/Basics",
    display_name="Integer Range Example",
    return_types=("STRING", "INT"),
    return_names=("info", "total_pixels"),
    width=InputConfig(
        type=WidgetType.INT,
        default=512,
        min=64,
        max=2048,
        step=64  # Increments by 64
    ),
    height=InputConfig(
        type=WidgetType.INT,
        default=512,
        min=64,
        max=2048,
        step=64
    ),
    batch_size=InputConfig(
        type=WidgetType.INT,
        default=1,
        min=1,
        max=32,
        step=1
    )
)
def integer_range_example(width: int, height: int, batch_size: int) -> tuple:
    total_pixels = width * height * batch_size
    info = f"{batch_size}x images of {width}×{height} = {total_pixels:,} total pixels"
    print(info)
    return (info, total_pixels)

# Seed Generator Example
@node(
    category="NodeBuilder/Basics",
    display_name="Seed Generator Example",
    seed=InputConfig(
        type=WidgetType.INT,
        default=-1,  # -1 means random
        min=-1,
        max=2147483647
    ),
    count=InputConfig(
        type=WidgetType.INT,
        default=5,
        min=1,
        max=100
    )
)
def seed_generator_example(seed: int, count: int) -> str:
    # Use seed or generate random one
    if seed == -1:
        seed = random.randint(0, 2147483647)
        seed_type = "random"
    else:
        seed_type = "fixed"

    # Set seed
    random.seed(seed)

    # Generate random numbers
    numbers = [random.randint(0, 100) for _ in range(count)]

    result = f"Seed: {seed} ({seed_type})\nNumbers: {numbers}"
    print(result)
    return result
