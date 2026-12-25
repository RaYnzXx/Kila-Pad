from pathlib import Path

from PyQt6 import Qsci

BY_EXTENSION = {
    "Python": "py pyw", "CPP": "c h cpp hpp cc ino go rs", "CSharp": "cs",
    "Java": "java kt", "JavaScript": "js jsx ts tsx mjs", "HTML": "html htm php vue",
    "XML": "xml svg", "CSS": "css scss", "JSON": "json", "YAML": "yml yaml",
    "Bash": "sh bash", "Batch": "bat cmd", "SQL": "sql", "Lua": "lua",
    "Ruby": "rb", "Markdown": "md", "Properties": "properties ini cfg",
}
EXTENSIONS = {ext: name for name, exts in BY_EXTENSION.items() for ext in exts.split()}


def lexer_for(path, parent):
    p = Path(path)
    if p.name.lower() == "makefile":
        name = "Makefile"
    else:
        name = EXTENSIONS.get(p.suffix.lower().lstrip("."))
    cls = getattr(Qsci, f"QsciLexer{name}", None) if name else None
    return cls(parent) if cls else None
