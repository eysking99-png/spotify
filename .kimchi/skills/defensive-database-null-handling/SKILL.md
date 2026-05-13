---
name: defensive-database-null-handling
description: Defensive coding patterns for handling NULL values from database queries (Neo4j, SQL) in Python
triggers:
  - "NoneType doesn't define"
  - "AttributeError: 'NoneType'"
  - "round() on None"
  - "database returns null"
  - "avg() returns None"
  - "handling null from neo4j"
  - "coalesce database query"
category: python
state: active
version: 1
---
# Defensive Database NULL Handling

Use this skill when fixing crashes caused by database queries returning NULL/None values, especially with aggregation functions (AVG, SUM, MIN, MAX).

## Common Error Signatures

```
Analysis error: type NoneType doesn't define round method
AttributeError: 'NoneType' object has no attribute 'round'
TypeError: unsupported operand type(s) for +: 'NoneType' and 'int'
```

## Root Cause

Database aggregation functions return NULL when:
- Query matches no rows
- All values in the set are NULL
- Join conditions exclude all rows

## Three-Layer Defense Strategy

### Layer 1: Database-Level (COALESCE)

Use COALESCE in queries to provide defaults:

**Neo4j Cypher:**
```cypher
// Instead of: avg(t.popularity)
coalesce(avg(t.popularity), 0) as avg_popularity

// Instead of: sum(t.duration_ms)  
coalesce(sum(t.duration_ms), 0) as total_duration

// Instead of: min(t.duration_ms)
coalesce(min(t.duration_ms), 0) as min_duration
```

**SQL:**
```sql
-- Instead of: AVG(score)
COALESCE(AVG(score), 0) as avg_score
```

### Layer 2: Safe Wrapper Functions

Create defensive wrappers for operations that fail on None:

```python
def safe_round(value, digits=2, default=0):
    """Round a value safely, returning default if None."""
    if value is None:
        return default
    return round(value, digits)

def safe_divide(numerator, denominator, default=0):
    """Divide safely, handling None and zero division."""
    if numerator is None or denominator is None or denominator == 0:
        return default
    return numerator / denominator

def safe_get(data, key, default=0):
    """Safely get from dict, handling None values."""
    value = data.get(key)
    return default if value is None else value
```

**Critical:** Use `is None` check, not truthy check (`if not value`), because `0` and `False` are valid values.

### Layer 3: Format Guards

Use `or` operator in f-strings and format calls:

```python
# Instead of: f"{analysis['avg_popularity']:.1f}"  # Crashes on None
f"{(analysis.get('avg_popularity') or 0):.1f}"

# Display "N/A" for truly missing data
f"{(value or 'N/A')}"
```

## Implementation Checklist

1. **Find all aggregation queries**
   - Search: `avg(`, `sum(`, `min(`, `max(`, `count(`
   - Wrap with `coalesce()` or `COALESCE()`

2. **Find all rounding**
   - Search: `round(`, `.round(`
   - Replace with `safe_round()` or add null checks

3. **Find all formatting**
   - Search: `f"{`, `.format(`, `%` formatting
   - Add `or 0` / `or 'N/A'` guards for nullable values

4. **Verify syntax**
   ```bash
   python3 -m py_compile app.py src/*.py
   ```

## Example: Before and After

**Before (crashes on empty database):**
```python
# analyzer.py
query = """
    MATCH (t:Track)
    RETURN avg(t.popularity) as avg_popularity,
           sum(t.duration_ms) as total_duration
"""
result = session.run(query).single()
avg_pop = round(result["avg_popularity"], 2)  # Crash!

# app.py  
st.write(f"Avg: {analysis['avg_popularity']:.1f}")  # Crash!
```

**After (handles NULL gracefully):**
```python
# analyzer.py
def safe_round(value, digits=2, default=0):
    if value is None:
        return default
    return round(value, digits)

query = """
    MATCH (t:Track)
    RETURN coalesce(avg(t.popularity), 0) as avg_popularity,
           coalesce(sum(t.duration_ms), 0) as total_duration
"""
result = session.run(query).single()
avg_pop = safe_round(result["avg_popularity"], 2)

# app.py
st.write(f"Avg: {(analysis.get('avg_popularity') or 0):.1f}")
```

## Database-Specific Notes

| Database | NULL Function | Example |
|----------|--------------|---------|
| Neo4j | `coalesce()` | `coalesce(avg(x), 0)` |
| PostgreSQL | `COALESCE()` | `COALESCE(AVG(x), 0)` |
| MySQL | `COALESCE()` or `IFNULL()` | `IFNULL(AVG(x), 0)` |
| SQLite | `COALESCE()` or `IFNULL()` | `COALESCE(AVG(x), 0)` |
| SQL Server | `COALESCE()` or `ISNULL()` | `ISNULL(AVG(x), 0)` |

## When NOT to Use COALESCE

- When NULL has semantic meaning (distinguishes "no data" from "zero")
- When downstream code needs to detect missing data
- In these cases, keep NULL but add defensive checks in Python layer only
