from node_builder import node, InputConfig, WidgetType

# Multiline Text Example
@node(
    category="NodeBuilder/Basics",
    display_name="Multiline Text Example",
    return_types=("STRING", "INT"),
    return_names=("text", "line_count"),
    text=InputConfig(
        type=WidgetType.STRING,
        default="Line 1\nLine 2\nLine 3",
        multiline=True
    )
)
def multiline_text_example(text: str) -> tuple:
    line_count = len(text.split('\n'))
    print(f"Received {line_count} lines of text")
    return (text, line_count)

# Prompt Processor Example
@node(
    category="NodeBuilder/Basics",
    display_name="Prompt Processor Example",
    return_types=("STRING", "INT", "INT"),
    return_names=("processed_prompt", "line_count", "char_count"),
    prompt=InputConfig(
        type=WidgetType.STRING,
        default="Enter your prompt here...\nSupports multiple lines\nWith validation!",
        multiline=True
    )
)
def prompt_processor_example(prompt: str) -> tuple:
    lines = prompt.split('\n')
    line_count = len(lines)
    char_count = len(prompt)
    processed = prompt.strip().upper()

    print(f"Processed prompt: {line_count} lines, {char_count} characters")
    return (processed, line_count, char_count)

# Text Analyzer Example
@node(
    category="NodeBuilder/Basics",
    display_name="Text Analyzer Example",
    return_types=("STRING", "INT", "INT", "INT"),
    return_names=("original", "chars", "words", "lines"),
    text=InputConfig(
        type=WidgetType.STRING,
        default="Hello World\nThis is a test",
        multiline=True
    )
)
def text_analyzer_example(text: str) -> tuple:
    chars = len(text)
    words = len(text.split())
    lines = len(text.split('\n'))

    print(f"Analysis: {chars} chars, {words} words, {lines} lines")
    return (text, chars, words, lines)
