# Spotify Playlist Analyzer & Recommender

A Streamlit web application that analyzes Spotify playlists and provides personalized music recommendations using Neo4j graph database.

## Features

- **Playlist Analysis**: Extract detailed insights about any Spotify playlist
- **Artist Statistics**: Discover the most frequent artists in your playlist
- **Genre Distribution**: Understand what genres dominate your music taste
- **Era Analysis**: See what time periods your music comes from
- **Smart Recommendations**: Get personalized artist recommendations based on:
  - Genre similarity
  - Musical era matching
  - Artist network patterns

## Prerequisites

Before running the app, you'll need:

1. **Python 3.10+** installed
2. **Spotify Developer Account** - Get credentials at [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
3. **Neo4j Aura Database** - Create a free instance at [Neo4j Aura](https://neo4j.com/cloud/aura/)

## Setup Instructions

### 1. Clone and Install Dependencies

```bash
# Navigate to the project directory
cd spotify-recommender

# Install Python dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` with your actual credentials:

```env
# Spotify API (from Spotify Developer Dashboard)
SPOTIFY_CLIENT_ID=your_actual_client_id
SPOTIFY_CLIENT_SECRET=your_actual_client_secret

# Neo4j Aura (from your Aura dashboard)
NEO4J_URI=neo4j+ssc://xxxxx.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_actual_password
```

### 3. Run the App

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

## How to Use

1. **Enter a Playlist URL**: Paste any Spotify playlist URL (public or private)
2. **Click "Analyze Playlist"**: The app will fetch and analyze the playlist
3. **View Insights**: Explore the generated charts and statistics
4. **Get Recommendations**: Scroll down to see personalized artist recommendations

## Project Structure

```
spotify-recommender/
├── app.py                 # Main Streamlit application
├── requirements.txt       # Python dependencies
├── config.yaml           # Application configuration
├── .env.example          # Environment variable template
├── .gitignore           # Git ignore patterns
├── README.md            # This file
└── src/
    ├── __init__.py      # Package init
    ├── spotify_client.py # Spotify API wrapper
    ├── neo4j_client.py   # Neo4j database client
    ├── graph_builder.py  # Graph construction logic
    ├── analyzer.py       # Analysis queries
    └── recommender.py    # Recommendation engine
```

## Graph Schema

The app stores music data in Neo4j with the following schema:

```
(Playlist)-[:CONTAINS]->(Track)
(Track)-[:BY]->(Artist)
(Track)-[:ON_ALBUM]->(Album)
(Artist)-[:HAS_GENRE]->(Genre)
```

## Technologies Used

- **Streamlit** - Web framework
- **Spotipy** - Spotify Web API wrapper
- **Neo4j** - Graph database
- **Plotly** - Interactive visualizations
- **Pandas** - Data manipulation

## Troubleshooting

### "Spotify credentials not found"
- Make sure your `.env` file exists and contains valid `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET`

### "Failed to connect to Neo4j"
- Verify your Neo4j Aura credentials in `.env`
- Check that your Neo4j instance is running

### "Could not extract playlist ID"
- Ensure you're pasting a valid Spotify playlist URL
- The URL should look like: `https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M`

## License

MIT License - Feel free to use and modify!

## Contributing

Contributions welcome! Please feel free to submit a Pull Request.# spotify
