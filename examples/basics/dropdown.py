from node_builder import node, InputConfig

# Simple dropdown example
@node(
    category="NodeBuilder/Basics",
    display_name="Dropdown Example",
    operation=InputConfig(
        choices=["add", "subtract", "multiply", "divide"],
        default="add"
    )
)
def dropdown_example(operation: str, a: int = 10, b: int = 5) -> int:
    if operation == "add":
        result = a + b
    elif operation == "subtract":
        result = a - b
    elif operation == "multiply":
        result = a * b
    elif operation == "divide":
        result = a // b if b != 0 else 0
    else:
        result = 0

    print(f"Calculator: {a} {operation} {b} = {result}")
    return result


# Multiple dropdowns example
@node(
    category="NodeBuilder/Basics",
    display_name="Multi Dropdown Example",
    color=InputConfig(
        choices=["red", "green", "blue", "yellow", "cyan", "magenta"],
        default="blue"
    ),
    size=InputConfig(
        choices=["small", "medium", "large", "xlarge"],
        default="medium"
    ),
    mode=InputConfig(
        choices=["fast", "balanced", "quality"],
        default="balanced"
    )
)
def multi_dropdown_example(color: str, size: str, mode: str) -> str:
    description = f"Color: {color}, Size: {size}, Mode: {mode}"
    print(description)
    return description
