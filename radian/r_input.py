"""Keep submitted R expressions intact while displaying their results in order."""

from rchitect import rcall, rcopy
from rchitect.console import capture_console


def split_statements(text):
    # R's source references handle semicolons, comments, strings and nested
    # expressions without trying to reproduce R's grammar in Python.
    if "\n" not in text and ";" not in text:
        return [text]
    try:
        with capture_console(flushable=False):
            parsed = rcall(("base", "parse"), text=text, **{"keep.source": True})
            refs = rcopy(rcall(("base", "attr"), parsed, "srcref"))
    except RuntimeError:
        # Let the normal R evaluation loop report syntax errors.
        return [text]
    if not refs or len(refs) < 2:
        return [text]

    # Use character columns: some R releases overcount multibyte characters
    # in srcref's byte offsets. R expands tabs to eight-column boundaries.
    lines = text.split("\n")
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line) + 1)
    statements = []
    start = 0
    for ref in refs:
        line_index = ref[7] - 1
        column = 0
        end = offsets[line_index]
        for char in lines[line_index]:
            column = (column // 8 + 1) * 8 if char == "\t" else column + 1
            end += 1
            if column >= ref[5]:
                break
        statement = text[start:end].lstrip("; \t\r\n")
        statements.append(statement)
        start = end
    statements[-1] += text[start:]
    return statements
