---
name: api-pagination
description: Handle REST API pagination (offset-based, cursor-based, link-based) safely
triggers:
  - pagination
  - fetching all items from API
  - spotify pagination
  - github pagination
  - paginated API
category: integration
state: active
version: 1
---
# REST API Pagination Patterns

## Offset-Based Pagination (Spotify, Many REST APIs)

Pattern: `limit` + `offset` parameters, check `next` URL or `has_more` flag

```python
def fetch_all_with_offset(client, fetch_method, **params):
    """
    Generic offset-based pagination.
    
    Args:
        client: API client object
        fetch_method: Method name to call (e.g., 'playlist_items')
        **params: Additional params to pass to each call
    """
    all_items = []
    offset = 0
    limit = params.pop("limit", 100)  # Default page size
    
    print(f"Starting pagination with limit={limit}")
    
    while True:
        # Fetch one page
        results = getattr(client, fetch_method)(
            limit=limit,
            offset=offset,
            **params
        )
        
        # Extract items safely
        items = results.get("items", [])
        total_reported = results.get("total", "unknown")
        
        print(f"  Page offset={offset}: fetched {len(items)} items (total reported: {total_reported})")
        
        all_items.extend(items)
        
        # Check if there are more pages
        if not results.get("next"):  # Spotify style
            break
        # Alternative: if not results.get("has_more"):  # Other APIs
        # Alternative: if len(items) < limit:  # Exhausted results
            
        offset += limit
    
    print(f"Pagination complete: {len(all_items)} total items fetched")
    return all_items
```

## Filtering During Pagination

When items need filtering (e.g., skip local tracks, null items):

```python
def fetch_and_filter_tracks(spotify_client, playlist_id):
    """Fetch tracks with filtering for valid Spotify tracks only."""
    all_tracks = []
    offset = 0
    limit = 100
    raw_item_count = 0
    skipped_local = 0
    skipped_null = 0
    
    while True:
        results = spotify_client.playlist_items(
            playlist_id,
            limit=limit,
            offset=offset
        )
        
        items = results.get("items", [])
        raw_item_count += len(items)
        
        for item in items:
            # Skip None items
            if not item:
                skipped_null += 1
                continue
                
            # Skip local tracks (Spotify-specific)
            if item.get("is_local"):
                skipped_local += 1
                continue
            
            track = item.get("track")
            if not track:
                skipped_null += 1
                continue
            
            # Skip local tracks at track level too
            if track.get("is_local"):
                skipped_local += 1
                continue
            
            # Skip if no track ID (invalid track)
            if not track.get("id"):
                skipped_null += 1
                continue
            
            all_tracks.append(track)
        
        if not results.get("next"):
            break
        offset += limit
    
    print(f"Raw items: {raw_item_count}")
    print(f"Skipped local: {skipped_local}, null: {skipped_null}")
    print(f"Valid tracks: {len(all_tracks)}")
    
    return all_tracks
```

## Safe Data Extraction

Always use `.get()` with defaults when extracting nested data:

```python
def extract_track_info(track):
    """Extract track info safely, handling missing optional fields."""
    if not track:
        return None
    
    # Required fields - skip if missing
    track_id = track.get("id")
    if not track_id:
        return None
    
    # Extract artists with safe ID extraction
    artists = []
    for artist in track.get("artists", []):
        artist_id = artist.get("id")
        if artist_id:  # Only include artists with IDs
            artists.append({
                "id": artist_id,
                "name": artist.get("name", "Unknown")
            })
    
    # Album with safe nesting
    album_data = track.get("album", {})
    
    return {
        "id": track_id,
        "name": track.get("name", "Unknown"),
        "duration_ms": track.get("duration_ms", 0),
        "popularity": track.get("popularity", 0),
        "artists": artists,
        "album": {
            "id": album_data.get("id"),
            "name": album_data.get("name", "Unknown")
        } if album_data else None
    }
```

## Common Pitfalls

1. **Don't use restrictive `fields` parameter** unless you're sure you need it
   - Bad: `fields="items(track(id,name))"` - may exclude data you later need
   - Good: Let the API return full objects, filter client-side

2. **Don't assume all items have tracks**
   - Some items may be `null` (deleted tracks)
   - Some may be local files without Spotify metadata

3. **Don't forget to update offset**
   - Common bug: `offset += 1` instead of `offset += limit`

4. **Don't use `while results.get("next")` without fetching first**
   - Need to fetch initial page before checking `next`
