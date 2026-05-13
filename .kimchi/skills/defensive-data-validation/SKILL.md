---
name: defensive-data-validation
description: Validate and filter external API data without discarding valid records due to missing optional fields
triggers:
  - filtering data from external APIs
  - validation logic discarding valid records
  - "Number of valid X kept: 0"
  - data shape inspection needed
  - safe defaults for missing fields
category: coding-pattern
state: active
version: 1
---
# Defensive Data Validation

Use this skill when writing validation/filtering logic for external API data (REST APIs, webhooks, CSV imports, etc.). The goal is to **keep valid records** while safely handling missing optional fields.

## The Anti-Pattern: Overly Strict Validation

```python
# BAD: Discards records with missing optional fields
def validate_track(track):
    return (
        track.get("id") and
        track.get("name") and
        track.get("popularity") is not None and  # Optional! Don't require this
        track.get("album", {}).get("id") and     # Optional! Don't require this
        track.get("artists", [{}])[0].get("id")  # Optional! Don't require this
    )
```

**Symptom:** "Spotify reported total tracks: 102, Number of valid tracks kept: 0"

## The Pattern: Minimal Validation + Safe Defaults

```python
import logging

def filter_and_normalize(items, source_name="items"):
    """
    Filter items with minimal validation.
    Only reject if critical fields are missing.
    Use safe defaults for optional fields.
    """
    valid = []
    
    for i, item in enumerate(items):
        # Debug: Log shape of first item to understand data structure
        if i == 0 and item:
            logging.debug(f"First {source_name} keys: {list(item.keys())}")
            if isinstance(item.get("track"), dict):
                track = item["track"]
                logging.debug(f"First track keys: {list(track.keys())}")
                logging.debug(f"First track: id={track.get('id')}, "
                             f"name={track.get('name')}, "
                             f"is_local={track.get('is_local')}, "
                             f"type={track.get('type')}")
        
        # Minimal validation: only check critical fields
        if item is None:
            continue
        
        track = item.get("track")
        if track is None:
            continue
            
        track_id = track.get("id")
        if not track_id:
            continue
            
        # Skip local files if business rule requires it
        if track.get("is_local") is True:
            continue
        
        # Normalize with safe defaults for optional fields
        normalized = {
            "id": track_id,
            "name": track.get("name", "Unknown"),
            "duration_ms": track.get("duration_ms", 0),
            "popularity": track.get("popularity", 0),
            "artists": _extract_artists_safe(track.get("artists", [])),
            "album": _extract_album_safe(track.get("album", {})),
        }
        
        valid.append(normalized)
    
    logging.info(f"Total {source_name}: {len(items)}, valid kept: {len(valid)}")
    return valid


def _extract_artists_safe(artists):
    """Extract artist info with safe fallbacks."""
    if not artists:
        return []
    return [
        {
            "id": a.get("id", f"unknown-{i}"),
            "name": a.get("name", "Unknown Artist")
        }
        for i, a in enumerate(artists)
        if isinstance(a, dict)
    ]


def _extract_album_safe(album):
    """Extract album info with safe fallbacks."""
    if not isinstance(album, dict):
        return {"id": "unknown", "name": "Unknown Album"}
    return {
        "id": album.get("id", "unknown"),
        "name": album.get("name", "Unknown Album")
    }
```

## Guidelines

### 1. Debug First
Always log the shape of incoming data before writing validation logic:
```python
if items:
    logging.debug(f"First item keys: {list(items[0].keys())}")
```

### 2. Define Critical vs Optional Fields

| Critical (reject if missing) | Optional (use default if missing) |
|------------------------------|-----------------------------------|
| Primary key (`id`) | `popularity`, `duration_ms` |
| Record existence (`item`, `track`) | `external_urls`, `preview_url` |
| Business rules (`is_local`) | Nested IDs (artist id, album id) |
| | `available_markets` |

### 3. Safe Default Patterns

| Field Type | Safe Default |
|------------|--------------|
| Numeric counters | `0` |
| Strings | `""` or `"Unknown"` |
| Lists | `[]` |
| Dictionaries | `{}` or `{"id": "unknown"}` |
| Foreign IDs | Generate fallback: `"unknown-{index}"` |

### 4. Common Pitfalls

| Pitfall | Solution |
|---------|----------|
| Requiring `popularity` | It's optional in many APIs. Default to `0`. |
| Requiring nested IDs | Artists/albums may lack IDs. Use fallback values. |
| Requiring `external_urls` | Not all tracks have URLs. Skip or default to `None`. |
| Requiring `preview_url` | Many tracks lack previews. It's optional. |
| Checking falsy vs `None` | `popularity=0` is valid. Check `is None` not falsy. |

## Decision Checklist

When filtering external data, ask:
1. Is this field **required for the system to function**? (e.g., primary key)
2. Is this field **required for business rules**? (e.g., filter out local files)
3. Can the downstream code **handle a sensible default** for this field?

If #3 is yes → use a default, don't reject the record.

## Verification

After fixing, run with debug logging and verify:
```
Spotify reported total tracks: 102
Number of raw items fetched: 102
Number of valid tracks kept: 102  # Should be > 0, ideally close to total
```
