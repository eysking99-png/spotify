# Fix Plan for Spotify Recommender Pipeline

## Current Issues

1. **Album nodes showing 0**: Album data exists in tracks but graph shows 0 album nodes
2. **Genre nodes showing 0**: Artist genre metadata may be missing/deprecated from Spotify API
3. **Recommendations blank**: When genres are missing, recommendations fail
4. **Batch endpoints used**: Code uses deprecated batch artist/album endpoints

## Changes Required

### 1. spotify_client.py
- **Fix album extraction**: Ensure album.id, album.name, album.release_date, album.release_year are properly extracted
- **Switch to single artist calls**: Replace batch `artists()` with individual `artist()` calls in a loop
- **Handle missing popularity**: Don't rely on popularity if not returned
- **Handle missing genres**: Return empty list if genres not returned - don't fail

### 2. graph_builder.py  
- **Fix album tracking**: Albums are being tracked with `self._added_albums` BEFORE creating nodes, but should track during creation
- **Fix artist detail fetching**: Use single-call method instead of batch
- **Handle empty genres gracefully**: If no genres returned, skip genre node creation but continue

### 3. recommender.py
- **Add fallback recommendations**: When genres are empty, provide playlist-based recommendations:
  - Recommend artists by frequency in playlist (excluding already shown)
  - Recommend tracks by artists with multiple appearances
  - Show "playlist insights" if no external recommendations possible
- **Make genre query optional**: Check if genres exist before querying

### 4. app.py
- **Conditional tabs**: Only show "By Genre" tab if genres exist in graph
- **Conditional tabs**: Only show "By Era" tab if albums with release years exist
- **Always show "By Artist Network"**: This uses BY relationships which always exist
- **Show message when no genres**: Display informative message that Spotify returned no genre metadata

### 5. neo4j_client.py
- Already has proper methods for Album, Genre, ON_ALBUM, HAS_GENRE
- No changes needed

## Implementation Order

1. Fix spotify_client.py - album extraction and single artist calls
2. Fix graph_builder.py - proper album creation flow and genre handling
3. Update recommender.py - add fallback recommendations
4. Update app.py - conditional tabs and messages
5. Run verification

## Testing Checklist

- [ ] Album nodes created (not 0)
- [ ] ON_ALBUM relationships created
- [ ] If Spotify returns genres: Genre nodes and HAS_GENRE created
- [ ] If no genres: App doesn't fail, shows explanatory message
- [ ] Recommendations shown even without genres
- [ ] Tabs conditionally displayed based on data availability
- [ ] Verification shows all counts
- [ ] py_compile passes
