# App Cleanup Specification: Hide Unavailable Metadata

## Overview
Clean up the Spotify recommender app so unavailable metadata (genres, popularity) is hidden instead of displayed. The app currently shows "No genre data available" and empty blue boxes when Spotify doesn't return metadata.

## Current Data State
- Tracks: 98, Artists: 59, Albums: 85 (all present)
- CONTAINS: 98, BY: 103, ON_ALBUM: 98 (all present)
- Genres: 0, HAS_GENRE: 0 (empty - Spotify not returning genre metadata)
- Popularity: often 0/missing

## Required Changes

### 1. `app.py` - Main Streamlit App

#### A. `render_verification_report()` - Make collapsible
- Wrap the entire verification report rendering in `st.expander("Debug / Graph Stats")`
- Keep all internal logic the same
- Only shown when expanded

#### B. `render_metrics_cards()` - Conditionally hide Avg Popularity
- Input: Add `analysis` dict parameter to check if popularity is meaningful
- Check if avg_popularity is 0, null, or falsy
- If popularity is invalid/hidden, only show 3 cards: Total Tracks, Unique Artists, Total Duration
- Otherwise show all 4 cards including Avg Popularity

#### C. `render_top_genres_chart()` - Hide when empty
- Already handles empty case with `st.info("No genre data available")` 
- Change to: return early (render nothing) if `not top_genres`
- Remove the blue info box entirely

#### D. `render_release_years_chart()` - Hide when empty
- If `not release_years`, return early and render nothing
- Remove the blue info box entirely

#### E. `render_era_chart()` - Keep as-is for now
- Called conditionally in main flow based on `has_album_years`

#### F. `render_recommendations()` - Final cleanup
- Remove redundant info messages at bottom about missing genres/eras
- Keep the tab logic as modified

#### G. Main flow modifications
After loading analysis, check which visualizations have data:
- `has_genres = bool(analysis.get('top_genres', []))`
- `has_popularity = analysis.get('avg_popularity', 0) > 0`
- `has_release_years = bool(analysis.get('release_years', {}))`

Pass these flags to appropriate render functions.

#### H. Add metadata disclaimer
After the playlist metrics cards, add a subtle note:
```python
if not has_genres or not has_popularity:
    st.markdown(
        "<div style='margin-top: 0.5rem; padding: 0.5rem 0; font-size: 0.75rem; color: #888;'>"
        "Some Spotify metadata such as genres or popularity may not be available for this playlist."
        "</div>",
        unsafe_allow_html=True
    )
```

### 2. `src/analyzer.py` - Analysis Module

No changes needed - already returns empty lists/dicts for missing data.

### 3. `src/recommender.py` - Recommender Module

No changes needed - already handles empty genres gracefully with fallbacks.

## Implementation Order

1. Modify `render_metrics_cards()` in `app.py` to accept and check popularity
2. Modify `render_top_genres_chart()` in `app.py` to return early if empty
3. Modify `render_release_years_chart()` in `app.py` to return early if empty
4. Wrap verification report in collapsible expander in `app.py`
5. Add data availability checks in main flow
6. Add metadata disclaimer
7. Run syntax check: `python3 -m py_compile app.py src/*.py`

## Testing Criteria

1. No "No genre data available" blue boxes displayed
2. No "No release year data available" blue boxes displayed
3. When genre_count == 0:
   - No genre chart shown
   - No "By Genre" tab in recommendations
   - No genre-related warnings
4. When popularity is 0:
   - Avg Popularity card hidden from overview
5. Release years exist → Tracks by Era chart still shown
6. Graph statistics section is collapsible under "Debug / Graph Stats"
7. Metadata disclaimer shown when applicable
8. All existing functionality still works when data IS available
9. Python syntax valid: `python3 -m py_compile app.py src/*.py` passes
