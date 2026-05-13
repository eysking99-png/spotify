# Spotify Playlist Analysis & Recommendation App - Implementation Plan

## Overview
A Streamlit web app that analyzes Spotify playlists and provides recommendations by storing data in Neo4j as a graph database.

## File Structure
```
spotify-recommender/
├── README.md              # Project documentation
├── .env.example           # Template for environment variables
├── requirements.txt       # Python dependencies
├── config.yaml            # Configuration settings
├── app.py                 # Main Streamlit entry point
├── src/
│   ├── __init__.py
│   ├── spotify_client.py  # Spotify API wrapper
│   ├── neo4j_client.py    # Neo4j database operations
│   ├── graph_builder.py   # Build graph from track data
│   ├── analyzer.py        # Analysis functions
│   └── recommender.py     # Recommendation engine
└── tests/
    └── test_placeholder.py
```

## Step-by-Step Build Plan

### Step 1: Setup Files
- Create `requirements.txt` with all dependencies
- Create `.env.example` showing required environment variables
- Create config file for settings

### Step 2: Spotify API Client (`src/spotify_client.py`)
**Purpose**: Handle all Spotify Web API interactions

**Key Functions**:
- `extract_playlist_id(url: str) -> str` - Parse playlist URL to get ID
- `get_playlist_tracks(playlist_id: str) -> List[Track]` - Fetch tracks with pagination
- `get_artist_details(artist_ids: List[str]) -> List[Artist]` - Fetch artist info including genres
- `get_album_details(album_ids: List[str]) -> List[Album]` - Fetch album release years

**Data Models** (dataclasses):
```python
@dataclass
class Track:
    id: str
    name: str
    duration_ms: int
    popularity: int
    artist_ids: List[str]
    album_id: str

@dataclass
class Artist:
    id: str
    name: str
    genres: List[str]
    popularity: int

@dataclass
class Album:
    id: str
    name: str
    release_date: str
    release_year: int
```

### Step 3: Neo4j Client (`src/neo4j_client.py`)
**Purpose**: Database connection and CRUD operations

**Key Functions**:
- `connect()` - Establish connection using Aura credentials
- `close()` - Clean up connection
- `clear_database()` - Optional: clear existing data
- `create_playlist(playlist_data)` - Create Playlist node
- `create_track(track_data)` - Create Track node
- `create_artist(artist_data)` - Create Artist node
- `create_album(album_data)` - Create Album node
- `create_genre(name)` - Create Genre node
- `create_relationships()` - Create all edges (CONTAINS, BY, ON_ALBUM, HAS_GENRE)

**Graph Schema**:
```
(Playlist)-[:CONTAINS]->(Track)
(Track)-[:BY]->(Artist)
(Track)-[:ON_ALBUM]->(Album)
(Artist)-[:HAS_GENRE]->(Genre)
```

### Step 4: Graph Builder (`src/graph_builder.py`)
**Purpose**: Orchestrate building the complete graph from Spotify data

**Key Functions**:
- `build_graph_from_playlist(playlist_url)` - Main orchestration function
- Processes data in batches to handle rate limits
- Deduplicates artists, albums, genres before insertion
- Returns summary statistics

### Step 5: Analyzer (`src/analyzer.py`)
**Purpose**: Query the graph and generate analysis

**Key Functions**:
- `get_total_tracks(playlist_id) -> int` - Count tracks in playlist
- `get_top_artists(playlist_id, limit=10) -> List[Tuple[Artist, int]]` - Most frequent artists with track count
- `get_top_genres(playlist_id, limit=10) -> List[Tuple[str, int]]` - Most common genres
- `get_release_years_distribution(playlist_id) -> Dict[int, int]` - Year histogram
- `generate_summary(playlist_id) -> dict` - Complete analysis dictionary

### Step 6: Recommendation Engine (`src/recommender.py`)
**Purpose**: Generate music recommendations based on graph patterns

**Key Functions**:
- `find_similar_artists(artist_id, limit=5)` - Artists with shared genres
- `recommend_by_genre_preference(playlist_id, limit=10)` - Recommend tracks from similar genres
- `recommend_by_artist_network(playlist_id, limit=10)` - Recommend based on artist connections
- `explain_recommendation(recommendation)` - Generate human-readable explanation

**Recommendation Strategies**:
1. **Genre Similarity**: Find artists sharing genres with playlist artists
2. **Collaborative Pattern**: Artists frequently appearing together
3. **Era Matching**: Similar release year patterns

### Step 7: Streamlit App (`app.py`)
**Purpose**: Web interface

**Pages/Sections**:
1. **Home**: Input playlist URL
2. **Loading**: Show progress while fetching data
3. **Analysis**: Display metrics in cards/charts
   - Total tracks counter
   - Top artists bar chart
   - Top genres pie chart
   - Release years histogram
4. **Recommendations**: List recommendations with explanations

## Environment Variables Required (`.env`)
```
SPOTIFY_CLIENT_ID=your_spotify_client_id
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret
NEO4J_URI=neo4j+s://xxxx.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password
```

## Dependencies (`requirements.txt`)
```
streamlit>=1.28.0
spotipy>=2.23.0
neo4j>=5.14.0
python-dotenv>=1.0.0
pandas>=2.0.0
plotly>=5.18.0
```

## How to Run Commands (for each step)
After each file creation, user should:
1. Step 1: `pip install -r requirements.txt`
2. Step 2+: `streamlit run app.py`

## Notes for MVP
- Keep error handling simple with clear messages
- Use Streamlit's built-in caching for API calls
- Show loading spinners during data fetching
- Store minimal track data (id, name, artist, album, genres)
- Recommendations will be based on genre similarity primarily
