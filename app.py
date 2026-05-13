"""
Spotify Playlist Analyzer & Recommender

A Streamlit web app that analyzes Spotify playlists and provides
personalized music recommendations using Neo4j graph database.

Run with: streamlit run app.py

Requirements:
    - Spotify API credentials (set in .env)
    - Neo4j Aura database (set in .env)
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Import our custom modules
from src.spotify_client import SpotifyClient
from src.graph_builder import GraphBuilder
from src.analyzer import Analyzer
from src.recommender import Recommender

# Page configuration
st.set_page_config(
    page_title="Spotify Playlist Analyzer",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for styling
st.markdown("""
<style>
    /* Main header styling */
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1DB954;
        text-align: center;
        margin-bottom: 1rem;
    }
    
    /* Subheader styling */
    .sub-header {
        font-size: 1.2rem;
        color: #535353;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    /* Metric cards */
    .metric-card {
        background-color: #191414;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #282828;
        text-align: center;
        margin: 0.5rem;
    }
    
    .metric-value {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1DB954;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #B3B3B3;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    /* Recommendation cards */
    .rec-card {
        background-color: #282828;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border-left: 4px solid #1DB954;
    }
    
    /* Info box */
    .info-box {
        background-color: #1DB95420;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #1DB954;
    }
    
    /* Warning box */
    .warning-box {
        background-color: #FFA50020;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #FFA500;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """
    Initialize Streamlit session state variables.
    
    Session state persists values across reruns, allowing us to
    store the playlist data and analysis results.
    """
    if 'graph_builder' not in st.session_state:
        st.session_state.graph_builder = None
    if 'analyzer' not in st.session_state:
        st.session_state.analyzer = None
    if 'recommender' not in st.session_state:
        st.session_state.recommender = None
    if 'playlist_id' not in st.session_state:
        st.session_state.playlist_id = None
    if 'analysis' not in st.session_state:
        st.session_state.analysis = None
    if 'recommendations' not in st.session_state:
        st.session_state.recommendations = None
    if 'spotify_authenticated' not in st.session_state:
        st.session_state.spotify_authenticated = False
    if 'spotify_auth_url' not in st.session_state:
        st.session_state.spotify_auth_url = None


def check_credentials():
    """
    Check if required environment variables are set.
    
    Returns:
        bool: True if credentials are valid, False otherwise
    """
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    required_vars = [
        'SPOTIFY_CLIENT_ID',
        'SPOTIFY_CLIENT_SECRET',
        'SPOTIFY_REDIRECT_URI',
        'NEO4J_URI',
        'NEO4J_USERNAME',
        'NEO4J_PASSWORD'
    ]
    
    missing = [var for var in required_vars if not os.getenv(var)]
    
    if missing:
        st.error(f"Missing environment variables: {', '.join(missing)}")
        st.info("Please create a `.env` file based on `.env.example` with your credentials.")
        return False
    
    return True


def show_loading_screen():
    """
    Display a loading spinner with a message.
    """
    st_spinner = st.empty()
    return st_spinner
def build_graph(playlist_url: str, progress_bar=None, status_text=None):
    """
    Build the music graph from a Spotify playlist.
    
    Args:
        playlist_url: Spotify playlist URL or ID
        progress_bar: Optional Streamlit progress bar widget
        status_text: Optional Streamlit text placeholder for status messages
        
    Returns:
        dict: Build statistics
    """
    current_step = "Initializing"
    
    def progress_callback(step: str, progress: float, message: str):
        nonlocal current_step
        current_step = step
        if progress_bar is not None:
            progress_bar.progress(progress, text=message)
        if status_text is not None:
            status_text.text(message)
    
    try:
        # Initialize graph builder
        if status_text:
            status_text.text("Initializing graph builder...")
        graph_builder = GraphBuilder()
        
        # Build the graph with progress updates
        stats = graph_builder.build_graph_from_playlist(
            playlist_url,
            progress_callback=progress_callback
        )
        
        # Store in session state
        st.session_state.graph_builder = graph_builder
        st.session_state.playlist_id = stats['playlist_id']
        
        return stats
        
    except ValueError as e:
        error_msg = f"Error during {current_step}: {e}"
        st.error(error_msg)
        if progress_bar:
            progress_bar.empty()
        if status_text:
            status_text.empty()
        return None
    except Exception as e:
        error_msg = f"Error during {current_step}: {e}"
        st.error(error_msg)
        if progress_bar:
            progress_bar.empty()
        if status_text:
            status_text.empty()
        return None


def analyze_playlist(playlist_id: str, progress_bar=None, status_text=None):
    """
    Analyze a playlist and store results in session state.
    
    Args:
        playlist_id: Spotify playlist ID
        progress_bar: Optional Streamlit progress bar widget
        status_text: Optional Streamlit text placeholder for status messages
    """
    try:
        if progress_bar:
            progress_bar.progress(0.0, text="Running analysis...")
        if status_text:
            status_text.text("Running analysis...")
        
        analyzer = Analyzer()
        
        if progress_bar:
            progress_bar.progress(0.5, text="Computing playlist statistics...")
        
        analysis = analyzer.generate_summary(playlist_id)
        
        if progress_bar:
            progress_bar.progress(1.0, text="Analysis complete!")
        
        # Store in session state
        st.session_state.analyzer = analyzer
        st.session_state.analysis = analysis
        
        return analysis
        
    except Exception as e:
        error_msg = f"Error during analysis: {e}"
        st.error(error_msg)
        if progress_bar:
            progress_bar.empty()
        if status_text:
            status_text.empty()
        return None


def generate_graph_verificationReport(graph_builder, playlist_id: str) -> dict:
    """
    Generate a comprehensive verification report showing all graph nodes and relationships.
    
    Args:
        graph_builder: GraphBuilder instance with neo4j_client
        playlist_id: Spotify playlist ID
        
    Returns:
        Dictionary with counts of all node types and relationships
    """
    results = {
        'nodes': {},
        'relationships': {},
        'playlist_stats': {}
    }
    
    try:
        # Count all node types (genre removed from active use)
        node_queries = {
            'tracks': 'MATCH (t:Track) RETURN count(t) as count',
            'artists': 'MATCH (a:Artist) RETURN count(a) as count',
            'albums': 'MATCH (al:Album) RETURN count(al) as count',
            'playlists': 'MATCH (p:Playlist) RETURN count(p) as count'
        }
        
        for node_type, query in node_queries.items():
            result = graph_builder.neo4j_client.execute_query(query, {})
            results['nodes'][node_type] = result[0].get('count', 0) if result else 0
        
        # Count all relationship types (HAS_GENRE removed from active use)
        rel_queries = {
            'CONTAINS': 'MATCH ()-[r:CONTAINS]->() RETURN count(r) as count',
            'BY': 'MATCH ()-[r:BY]->() RETURN count(r) as count',
            'ON_ALBUM': 'MATCH ()-[r:ON_ALBUM]->() RETURN count(r) as count'
        }
        
        for rel_type, query in rel_queries.items():
            result = graph_builder.neo4j_client.execute_query(query, {})
            results['relationships'][rel_type] = result[0].get('count', 0) if result else 0
        
        # Count playlist-specific stats (genre counts removed)
        playlist_query = """
        MATCH (p:Playlist {id: $playlist_id})
        OPTIONAL MATCH (p)-[c:CONTAINS]->(t:Track)
        OPTIONAL MATCH (t)-[b:BY]->(a:Artist)
        OPTIONAL MATCH (t)-[o:ON_ALBUM]->(al:Album)
        RETURN 
            count(DISTINCT t) as track_count,
            count(DISTINCT a) as artist_count,
            count(DISTINCT al) as album_count,
            count(DISTINCT c) as contains_rels,
            count(DISTINCT b) as by_rels,
            count(DISTINCT o) as on_album_rels
        """
        
        pl_result = graph_builder.neo4j_client.execute_query(playlist_query, {'playlist_id': playlist_id})
        if pl_result:
            results['playlist_stats'] = pl_result[0]
        
        return results
    except Exception as e:
        results['error'] = str(e)
        return results


def render_verification_report(report: dict):
    """
    Render the verification report in the UI (collapsible).
    
    Args:
        report: Dictionary with node/relationship counts
    """
    with st.expander("Debug / Graph Stats"):
        st.markdown("### 📊 Graph Verification Report")
        st.markdown("<div style='font-size: 0.85rem; color: #B3B3B3; margin-bottom: 1rem;'>Verifying all nodes and relationships were created correctly...</div>", unsafe_allow_html=True)
        
        if 'error' in report:
            st.error(f"Error generating report: {report['error']}")
            return
        
        # Display nodes (genres removed - using track/artist/era patterns instead)
        st.markdown("**Nodes:**")
        node_cols = st.columns(4)
        node_labels = [
            ('tracks', '🎵 Tracks', '#1DB954'),
            ('artists', '🎤 Artists', '#1DB954'),
            ('albums', '💿 Albums', '#1DB954'),
            ('playlists', '📋 Playlists', '#1DB954')
        ]
        for col, (key, label, color) in zip(node_cols, node_labels):
            count = report['nodes'].get(key, 0)
            status = "✅" if count > 0 else "⚠️"
            col.markdown(f"""
            <div style='text-align: center; padding: 0.5rem; background-color: #191414; border-radius: 8px;'>
                <div style='font-size: 1.5rem;'>{status}</div>
                <div style='font-size: 1.2rem; font-weight: bold; color: {color};'>{count}</div>
                <div style='font-size: 0.8rem; color: #B3B3B3;'>{label}</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Display relationships
        st.markdown("**Relationships:**")
        rel_cols = st.columns(3)
        rel_labels = [
            ('CONTAINS', '📎 CONTAINS', '#1DB954'),
            ('BY', '👤 BY', '#1DB954'),
            ('ON_ALBUM', '💿 ON_ALBUM', '#1DB954')
        ]
        for col, (key, label, color) in zip(rel_cols, rel_labels):
            count = report['relationships'].get(key, 0)
            status = "✅" if count > 0 else "⚠️"
            col.markdown(f"""
            <div style='text-align: center; padding: 0.5rem; background-color: #191414; border-radius: 8px;'>
                <div style='font-size: 1.5rem;'>{status}</div>
                <div style='font-size: 1.2rem; font-weight: bold; color: {color};'>{count}</div>
                <div style='font-size: 0.8rem; color: #B3B3B3;'>{label}</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Summary
        nodes_ok = report['nodes'].get('tracks', 0) > 0 and report['nodes'].get('artists', 0) > 0
        rels_ok = report['relationships'].get('CONTAINS', 0) > 0 and report['relationships'].get('BY', 0) > 0
        albums_ok = report['nodes'].get('albums', 0) > 0
        
        st.markdown("<hr style='border-top: 1px solid #333; margin: 1rem 0;'>", unsafe_allow_html=True)
        
        if nodes_ok and rels_ok and albums_ok:
            st.success("✅ Graph import verification passed! Tracks, artists, and albums are properly connected.")
        elif nodes_ok and rels_ok:
            st.warning("⚠️ Core graph structure verified, but album data may be incomplete.")
        else:
            st.error("❌ Graph import verification failed. Some nodes or relationships are missing.")



def get_recommendations(playlist_id: str, progress_bar=None, status_text=None):
    """
    Generate recommendations for a playlist.
    
    Args:
        playlist_id: Spotify playlist ID
        progress_bar: Optional Streamlit progress bar widget
        status_text: Optional Streamlit text placeholder for status messages
    """
    try:
        if progress_bar:
            progress_bar.progress(0.0, text="Generating song recommendations...")
        if status_text:
            status_text.text("Generating song recommendations...")
        
        recommender = Recommender()
        
        if progress_bar:
            progress_bar.progress(0.5, text="Finding similar artists and hidden gems...")
        
        recommendations = recommender.get_recommendations_summary(playlist_id)
        
        if progress_bar:
            progress_bar.progress(1.0, text="Recommendations ready!")
        
        # Store in session state
        st.session_state.recommender = recommender
        st.session_state.recommendations = recommendations
        
        return recommendations
        
    except Exception as e:
        error_msg = f"Error during recommendations: {e}"
        st.error(error_msg)
        if progress_bar:
            progress_bar.empty()
        if status_text:
            status_text.empty()
        return None


# =============================================================================
# UI COMPONENTS
# =============================================================================

def render_header():
    """
    Render the main header of the app.
    """
    st.markdown('<p class="main-header">🎵 Spotify Playlist Analyzer</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Discover insights and get personalized recommendations</p>', unsafe_allow_html=True)


def render_playlist_input():
    """
    Render the playlist URL input form.
    
    Returns:
        str or None: The playlist URL if submitted
    """
    with st.container():
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            playlist_url = st.text_input(
                "Enter Spotify Playlist URL",
                placeholder="https://open.spotify.com/playlist/...",
                help="Paste a Spotify playlist URL to analyze",
                label_visibility="collapsed"
            )
            
            col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 1])
            with col_btn2:
                analyze_clicked = st.button("🔍 Analyze Playlist", type="primary", use_container_width=True)
    
    if analyze_clicked and playlist_url:
        return playlist_url
    
    return None


def render_metrics_cards(analysis: dict):
    """
    Render the main metrics as styled cards.
    Conditionally shows Avg Popularity based on data availability.
    
    Args:
        analysis: Analysis dictionary from analyzer
    """
    total_tracks = analysis.get('total_tracks', 0)
    total_artists = analysis.get('total_artists', 0)
    avg_popularity = analysis.get('avg_popularity', 0) or 0
    total_duration = analysis.get('duration_stats', {}).get('total_minutes', 0) or 0
    has_popularity = avg_popularity > 0
    
    if has_popularity:
        # Show all 4 cards when popularity is available
        cols = st.columns(4)
        metrics = [
            (cols[0], total_tracks, "Total Tracks"),
            (cols[1], total_artists, "Unique Artists"),
            (cols[2], f"{avg_popularity:.1f}", "Avg Popularity"),
            (cols[3], f"{total_duration:.1f}m", "Total Duration"),
        ]
    else:
        # Show only 3 cards when popularity is unavailable
        cols = st.columns(3)
        metrics = [
            (cols[0], total_tracks, "Total Tracks"),
            (cols[1], total_artists, "Unique Artists"),
            (cols[2], f"{total_duration:.1f}m", "Total Duration"),
        ]
    
    for col, value, label in metrics:
        with col:
            st.metric(label=label, value=value)
    
    return has_popularity


def render_top_artists_chart(top_artists: list):
    """
    Render a bar chart of top artists.
    
    Args:
        top_artists: List of artist dictionaries with name and track_count
    """
    if not top_artists:
        st.info("No artist data available")
        return
    
    # Create DataFrame for plotly
    import pandas as pd
    
    df = pd.DataFrame(top_artists)
    df = df.sort_values('track_count', ascending=True)  # Ascending for horizontal bar
    
    # Create horizontal bar chart
    fig = px.bar(
        df,
        y='name',
        x='track_count',
        orientation='h',
        title='Top Artists in Playlist',
        color='track_count',
        color_continuous_scale='Greens'
    )
    
    fig.update_layout(
        showlegend=False,
        height=400,
        xaxis_title="Number of Tracks",
        yaxis_title="",
        yaxis={'ticktext': [name[:20] + '...' if len(name) > 20 else name for name in df['name']]}
    )
    
    fig.update_traces(
        texttemplate='%{x}',
        textposition='outside'
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_top_genres_chart(top_genres: list):
    """
    Render a pie chart of top genres.
    Returns early if no genres available (no empty blue box).
    
    Args:
        top_genres: List of genre dictionaries with genre and count
    """
    if not top_genres:
        return
    
    import pandas as pd
    
    df = pd.DataFrame(top_genres)
    
    fig = px.pie(
        df,
        names='genre',
        values='count',
        title='Genre Distribution',
        hole=0.4,
        color='genre',
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    
    fig.update_layout(height=400)
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label'
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_release_years_chart(release_years: dict):
    """
    Render a histogram of release years.
    Returns early if no release years available (no empty blue box).
    
    Args:
        release_years: Dictionary mapping years to track counts
    """
    if not release_years:
        return
    
    import pandas as pd
    
    # Convert to sorted DataFrame
    df = pd.DataFrame(
        list(release_years.items()),
        columns=['year', 'count']
    ).sort_values('year')
    
    fig = px.bar(
        df,
        x='year',
        y='count',
        title='Tracks by Release Year',
        color='count',
        color_continuous_scale='Viridis'
    )
    
    fig.update_layout(
        showlegend=False,
        height=350,
        xaxis_title="Release Year",
        yaxis_title="Number of Tracks"
    )
    
    fig.update_traces(
        texttemplate='%{y}',
        textposition='outside'
    )
    
    st.plotly_chart(fig, use_container_width=True)


def render_era_chart(era_distribution: dict):
    """
    Render a bar chart of era distribution.
    
    Args:
        era_distribution: Dictionary mapping eras to track counts
    """
    if not era_distribution:
        st.info("No era data available")
        return
    
    import pandas as pd
    
    df = pd.DataFrame(
        list(era_distribution.items()),
        columns=['era', 'count']
    )
    
    # Order by chronological order
    era_order = ['70s', '80s', '90s', '2000s', '2010s', '2020s', 'Classics']
    df['era'] = pd.Categorical(df['era'], categories=era_order, ordered=True)
    df = df.sort_values('era')
    
    fig = px.bar(
        df,
        x='era',
        y='count',
        title='Tracks by Era',
        color='count',
        color_continuous_scale='Blues'
    )
    
    fig.update_layout(
        showlegend=False,
        height=350,
        xaxis_title="Music Era",
        yaxis_title="Number of Tracks"
    )
    
    st.plotly_chart(fig, use_container_width=True)


def check_data_availability(playlist_id: str, graph_builder) -> dict:
    """
    Check what data is available in the graph for conditional UI display.
    
    Args:
        playlist_id: Spotify playlist ID
        graph_builder: GraphBuilder instance with neo4j_client
        
    Returns:
        Dictionary with booleans for data availability
    """
    try:
        # Check for albums with release years
        album_query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(:Track)-[:ON_ALBUM]->(al:Album)
        WHERE al.release_year > 0
        RETURN count(DISTINCT al) as album_count
        """
        album_result = graph_builder.neo4j_client.execute_query(album_query, {'playlist_id': playlist_id})
        has_album_years = album_result and album_result[0].get('album_count', 0) > 0
        
        return {
            'has_album_years': has_album_years
        }
    except Exception:
        return {'has_album_years': False}


def render_recommendations(recommendations: dict, data_availability: dict = None):
    """
    Render the recommendations section with song-level recommendations.
    
    Args:
        recommendations: Dictionary with recommendation lists
        data_availability: Dictionary with booleans for data availability
    """
    st.subheader("🎧 Song Recommendations Based on Your Playlist")
    st.markdown("<p style='color: #B3B3B3; margin-bottom: 1rem;'>Songs from your collection that best represent your taste</p>", unsafe_allow_html=True)
    
    # Always show all three tabs with song-level recommendations
    tab_similar, tab_era, tab_gems = st.tabs([
        "By Similar Artists", 
        "By Era", 
        "Hidden Gems / Repeated Taste"
    ])
    
    # By Similar Artists Tab
    with tab_similar:
        st.markdown("**Tracks from artists who define your playlist:**")
        similar_recs = recommendations.get('by_similar_artists', [])
        
        if similar_recs:
            for rec in similar_recs:
                with st.container():
                    year_info = f" ({rec.get('release_year')})" if rec.get('release_year') else ""
                    st.markdown(f"""
                    <div class="rec-card">
                        <h4>🎵 {rec.get('track_name', 'Unknown Track')}</h4>
                        <p style="color: #FFFFFF; font-size: 0.95rem; margin: 0.3rem 0;">
                            <strong>{rec.get('artist_name', 'Unknown Artist')}</strong>
                        </p>
                        <p style="color: #B3B3B3; font-size: 0.85rem; margin: 0.2rem 0;">
                            💿 {rec.get('album_name', 'Unknown Album')}{year_info}
                        </p>
                        <p style="color: #1DB954; font-style: italic; margin-top: 0.5rem;">
                            💡 {rec.get('explanation', '')}
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("Loading song recommendations...")
    
    # By Era Tab
    with tab_era:
        st.markdown("**Tracks from the era that defines your playlist:**")
        era_recs = recommendations.get('by_era', [])
        
        if era_recs:
            for rec in era_recs:
                with st.container():
                    year = rec.get('release_year')
                    year_display = f" ({year})" if year else ""
                    st.markdown(f"""
                    <div class="rec-card">
                        <h4>🎵 {rec.get('track_name', 'Unknown Track')}</h4>
                        <p style="color: #FFFFFF; font-size: 0.95rem; margin: 0.3rem 0;">
                            <strong>{rec.get('artist_name', 'Unknown Artist')}</strong>
                        </p>
                        <p style="color: #B3B3B3; font-size: 0.85rem; margin: 0.2rem 0;">
                            💿 {rec.get('album_name', 'Unknown Album')}{year_display}
                        </p>
                        <p style="color: #1DB954; font-style: italic; margin-top: 0.5rem;">
                            💡 {rec.get('explanation', 'Featured track from your collection')}
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("Loading era-based recommendations...")
    
    # Hidden Gems Tab
    with tab_gems:
        st.markdown("**Less obvious tracks that fit your taste:**")
        gem_recs = recommendations.get('hidden_gems', [])
        
        if gem_recs:
            for rec in gem_recs:
                with st.container():
                    year_info = f" ({rec.get('release_year')})" if rec.get('release_year') else ""
                    st.markdown(f"""
                    <div class="rec-card">
                        <h4>🎵 {rec.get('track_name', 'Unknown Track')}</h4>
                        <p style="color: #FFFFFF; font-size: 0.95rem; margin: 0.3rem 0;">
                            <strong>{rec.get('artist_name', 'Unknown Artist')}</strong>
                        </p>
                        <p style="color: #B3B3B3; font-size: 0.85rem; margin: 0.2rem 0;">
                            💿 {rec.get('album_name', 'Unknown Album')}{year_info}
                        </p>
                        <p style="color: #1DB954; font-style: italic; margin-top: 0.5rem;">
                            💡 {rec.get('explanation', 'Hidden gem from your collection')}
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("Loading hidden gems...")


# =============================================================================
# MAIN APP
# =============================================================================

def handle_oauth_callback():
    """
    Handle the OAuth callback from Spotify.
    
    Checks for 'code' parameter in query params and completes authentication.
    """
    params = st.query_params
    
    if 'code' in params:
        code = params['code']
        
        try:
            # Create a new SpotifyClient which will use the code to get tokens
            client = SpotifyClient()
            # The SpotifyOAuth auth_manager will automatically exchange the code for tokens
            # and cache them in .cache file
            
            # Clear the code from query params
            params.pop('code', None)
            
            # Mark as authenticated
            st.session_state.spotify_authenticated = True
            st.session_state.spotify_client = client
            
            st.success("Successfully authenticated with Spotify!")
            return True
            
        except Exception as e:
            st.error(f"Authentication failed: {e}")
            return False
    
    return False


def render_login_button(auth_url: str):
    """
    Render the Spotify login button.
    
    Args:
        auth_url: The Spotify OAuth authorization URL
    """
    st.markdown(
        f"""
        <div style="text-align: center; padding: 2rem;">
            <h3>🔐 Login Required</h3>
            <p style="color: #535353; margin-bottom: 1.5rem;">
                This feature requires Spotify authentication to access your private playlists.
            </p>
            <a href="{auth_url}" target="_self">
                <button style="
                    background-color: #1DB954;
                    color: white;
                    padding: 12px 24px;
                    border: none;
                    border-radius: 30px;
                    font-size: 1rem;
                    font-weight: bold;
                    cursor: pointer;
                    display: inline-block;
                ">
                    Login with Spotify
                </button>
            </a>
        </div>
        """,
        unsafe_allow_html=True
    )


def main():
    """
    Main application entry point.
    """
    # Initialize session state
    init_session_state()
    
    # Render header
    render_header()
    
    # Check credentials
    if not check_credentials():
        st.stop()
    
    # Handle OAuth callback first (before checking other conditions)
    if not st.session_state.spotify_authenticated:
        if handle_oauth_callback():
            st.rerun()
    
    # If not authenticated, show login button
    if not st.session_state.spotify_authenticated:
        try:
            client = SpotifyClient()
            auth_url = client.get_auth_url()
            st.session_state.spotify_auth_url = auth_url
            
            # Check if we can verify authentication via cached token
            if client.is_authenticated():
                st.session_state.spotify_authenticated = True
                st.session_state.spotify_client = client
            else:
                render_login_button(auth_url)
                st.stop()
        except ValueError as e:
            st.error(str(e))
            st.stop()
    
    # Playlist URL input
    playlist_url = render_playlist_input()
    
    if playlist_url:
        # Build graph and analyze with progress bar
        with st.container():
            # Create progress bar and status placeholder
            progress_placeholder = st.empty()
            status_placeholder = st.empty()
            
            with progress_placeholder.container():
                progress_bar = st.progress(0.0, text="Starting analysis...")
            
            # Step 1-6: Build the graph
            stats = build_graph(playlist_url, progress_bar, status_placeholder)
            
            if stats:
                st.success(f"✅ Loaded playlist: **{stats['playlist_name']}**")
                
                # Generate and display comprehensive verification report
                progress_bar.progress(0.92, text="Generating verification report...")
                status_placeholder.text("Generating verification report...")
                report = generate_graph_verificationReport(
                    st.session_state.graph_builder,
                    stats['playlist_id']
                )
                render_verification_report(report)
                
                # Step 7: Analyze playlist
                progress_bar.progress(0.95, text="Running analysis...")
                status_placeholder.text("Running analysis...")
                analysis = analyze_playlist(stats['playlist_id'], progress_bar, status_placeholder)
                
                if analysis:
                    # Check data availability for conditional rendering
                    has_popularity = analysis.get('avg_popularity', 0) > 0
                    has_release_years = bool(analysis.get('release_years', {}))
                    
                    st.divider()
                    
                    # Metrics cards
                    st.subheader("📈 Playlist Overview")
                    has_popularity = render_metrics_cards(analysis)
                    
                    # Add metadata disclaimer when applicable
                    if not has_popularity:
                        st.markdown(
                            "<div style='margin-top: 0.5rem; padding: 0.5rem 0; font-size: 0.75rem; color: #888;'>"
                            "Some Spotify metadata such as popularity may not be available for this playlist."
                            "</div>",
                            unsafe_allow_html=True
                        )
                    
                    # Charts section
                    st.divider()
                    st.subheader("📊 Detailed Analysis")
                    
                    # Always show top artists and era chart
                    col_charts1, col_charts2 = st.columns(2)
                    
                    with col_charts1:
                        render_top_artists_chart(analysis.get('top_artists', []))
                        render_era_chart(analysis.get('era_distribution', {}))
                    
                    with col_charts2:
                        # Only render release years chart if data is available
                        if has_release_years:
                            render_release_years_chart(analysis.get('release_years', {}))
                    
                    # Step 8: Get recommendations
                    progress_bar.progress(0.98, text="Generating recommendations...")
                    status_placeholder.text("Generating song recommendations...")
                    recommendations = get_recommendations(stats['playlist_id'], progress_bar, status_placeholder)
                    
                    # Clear progress indicators when done
                    progress_placeholder.empty()
                    status_placeholder.empty()
                    
                    if recommendations:
                        st.divider()
                        # Check data availability for conditional tabs
                        data_availability = check_data_availability(
                            stats['playlist_id'],
                            st.session_state.graph_builder
                        )
                        render_recommendations(recommendations, data_availability)
    
    # Footer
    st.divider()
    st.markdown(
        """
        <div style="text-align: center; color: #535353; padding: 1rem;">
            <p>Built with ❤️ using Streamlit, Spotify API, and Neo4j</p>
            <p style="font-size: 0.8rem;">
                Make sure your <code>.env</code> file is configured with valid credentials
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()