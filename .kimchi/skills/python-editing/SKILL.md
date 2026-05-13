---
name: python-editing
description: Guidelines for editing Python files with proper validation and safety patterns
triggers:
  - editing Python files
  - python syntax check
  - validate python
  - after editing .py files
category: coding
state: active
version: 1
---
# Python Editing Guidelines

## Syntax Validation (Required After Every Edit)

After every Edit or Write on a `.py` file, validate the result parses correctly:

```bash
python3 -c "import ast, sys; ast.parse(open(sys.argv[1]).read())" <path>
```

**Why this method:**
- `ast.parse()` parses without executing the code (safe for untrusted/input files)
- `py_compile` writes `.pyc` artifacts (pollutes the workspace)
- `python3 file.py` actually runs the file (dangerous if it has side effects)
- This approach is silent on success, fails with SyntaxError on failure

**On SyntaxError:**
- Fix the root cause with another Edit
- Never paper over by commenting out, wrapping in try/except, or skipping
- Re-validate after each fix until it passes

## Safe Dictionary Access Patterns

When working with nested API responses or optional fields:

```python
# Good: Safe chaining with defaults
total = results.get("total", 0)
items = results.get("items", [])
next_url = results.get("next")  # None if missing

# Good: Safe nested access
track = item.get("track")
if track:
    track_id = track.get("id")
    artists = track.get("artists", [])
```

## Pagination Logic Template

```python
def fetch_all_pages(client, method, **kwargs):
    """Generic pagination handler for offset-based APIs."""
    all_items = []
    offset = 0
    limit = kwargs.get("limit", 100)
    
    while True:
        results = client.method(limit=limit, offset=offset, **kwargs)
        items = results.get("items", [])
        all_items.extend(items)
        
        if not results.get("next"):  # No more pages
            break
        offset += limit
    
    return all_items
```
