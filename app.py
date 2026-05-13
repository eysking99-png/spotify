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
def build_graph(playlist_url: str):
    """
    Build the music graph from a Spotify playlist.
    
    Args:
        playlist_url: Spotify playlist URL or ID
        
    Returns:
        dict: Build statistics
    """
    try:
        with st.spinner("Building music graph from playlist..."):
            # Initialize graph builder
            graph_builder = GraphBuilder()
            
            # Build the graph
            stats = graph_builder.build_graph_from_playlist(playlist_url)
            
            # Store in session state
            st.session_state.graph_builder = graph_builder
            st.session_state.playlist_id = stats['playlist_id']
            
            return stats
            
    except ValueError as e:
        st.error(f"Error: {e}")
        return None
    except Exception as e:
        st.error(f"An error occurred: {e}")
        return None


def analyze_playlist(playlist_id: str):
    """
    Analyze a playlist and store results in session state.
    
    Args:
        playlist_id: Spotify playlist ID
    """
    try:
        with st.spinner("Analyzing playlist..."):
            analyzer = Analyzer()
            analysis = analyzer.generate_summary(playlist_id)
            
            # Store in session state
            st.session_state.analyzer = analyzer
            st.session_state.analysis = analysis
            
            return analysis
            
    except Exception as e:
        st.error(f"Analysis error: {e}")
        return None


def get_recommendations(playlist_id: str):
    """
    Generate recommendations for a playlist.
    
    Args:
        playlist_id: Spotify playlist ID
    """
    try:
        with st.spinner("Finding recommendations..."):
            recommender = Recommender()
            recommendations = recommender.get_recommendations_summary(playlist_id)
            
            # Store in session state
            st.session_state.recommender = recommender
            st.session_state.recommendations = recommendations
            
            return recommendations
            
    except Exception as e:
        st.error(f"Recommendation error: {e}")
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
    
    Args:
        analysis: Analysis dictionary from analyzer
    """
    col1, col2, col3, col4 = st.columns(4)
    
    metrics = [
        (col1, analysis.get('total_tracks', 0), "Total Tracks"),
        (col2, analysis.get('total_artists', 0), "Unique Artists"),
        (col3, f"{analysis.get('avg_popularity', 0) or 0:.1f}", "Avg Popularity"),
        (col4, f"{analysis.get('duration_stats', {}).get('total_minutes', 0) or 0:.1f}m", "Total Duration"),
    ]
    
    for col, value, label in metrics:
        with col:
            st.metric(label=label, value=value)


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
    
    Args:
        top_genres: List of genre dictionaries with genre and count
    """
    if not top_genres:
        st.info("No genre data available")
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
    
    Args:
        release_years: Dictionary mapping years to track counts
    """
    if not release_years:
        st.info("No release year data available")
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


def render_recommendations(recommendations: dict):
    """
    Render the recommendations section.
    
    Args:
        recommendations: Dictionary with recommendation lists
    """
    st.subheader("🎧 Personalized Recommendations")
    
    # Create tabs for different recommendation types
    tab1, tab2, tab3 = st.tabs([
        "By Genre",
        "By Era",
        "By Artist Network"
    ])
    
    with tab1:
        st.markdown("**Artists that share genres with your playlist:**")
        genre_recs = recommendations.get('by_genre', [])
        
        if genre_recs:
            for rec in genre_recs:
                with st.container():
                    st.markdown(f"""
                    <div class="rec-card">
                        <h4>🎵 {rec.get('artist_name', 'Unknown Artist')}</h4>
                        <p style="color: #B3B3B3; font-size: 0.9rem;">
                            Matching genres: {', '.join(rec.get('matching_genres', [])[:3])}
                        </p>
                        <p style="color: #1DB954; font-style: italic;">
                            💡 {rec.get('reason', '')}
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No genre-based recommendations available yet.")
    
    with tab2:
        st.markdown("**Artists active in similar time periods:**")
        era_recs = recommendations.get('by_era', [])
        
        if era_recs:
            for rec in era_recs:
                with st.container():
                    st.markdown(f"""
                    <div class="rec-card">
                        <h4>🎵 {rec.get('artist_name', 'Unknown Artist')}</h4>
                        <p style="color: #B3B3B3; font-size: 0.9rem;">
                            Era: {rec.get('era', 'Unknown')}
                        </p>
                        <p style="color: #1DB954; font-style: italic;">
                            💡 {rec.get('reason', '')}
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No era-based recommendations available yet. Try a playlist with more tracks from the 2000s onwards.")
    
    with tab3:
        st.markdown("**Artists frequently appearing with similar playlists:**")
        network_recs = recommendations.get('by_network', [])
        
        if network_recs:
            for rec in network_recs:
                with st.container():
                    st.markdown(f"""
                    <div class="rec-card">
                        <h4>🎵 {rec.get('artist_name', 'Unknown Artist')}</h4>
                        <p style="color: #B3B3B3; font-size: 0.9rem;">
                            Co-appearances: {rec.get('co_occurrence', 0)}
                        </p>
                        <p style="color: #1DB954; font-style: italic;">
                            💡 {rec.get('reason', '')}
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No network-based recommendations available yet.")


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
        # Build graph and analyze
        with st.container():
            stats = build_graph(playlist_url)
            
            if stats:
                st.success(f"✅ Loaded playlist: **{stats['playlist_name']}**")
                st.info(f"📊 Added {stats['tracks_added']} tracks, {stats['artists_added']} artists, {stats['albums_added']} albums, {stats['genres_added']} genres")
                
                # Analyze playlist
                analysis = analyze_playlist(stats['playlist_id'])
                
                if analysis:
                    st.divider()
                    
                    # Metrics cards
                    st.subheader("📈 Playlist Overview")
                    render_metrics_cards(analysis)
                    
                    # Charts section
                    st.divider()
                    st.subheader("📊 Detailed Analysis")
                    
                    col_charts1, col_charts2 = st.columns(2)
                    
                    with col_charts1:
                        render_top_artists_chart(analysis.get('top_artists', []))
                        render_era_chart(analysis.get('era_distribution', {}))
                    
                    with col_charts2:
                        render_top_genres_chart(analysis.get('top_genres', []))
                        render_release_years_chart(analysis.get('release_years', {}))
                    
                    # Get recommendations
                    recommendations = get_recommendations(stats['playlist_id'])
                    
                    if recommendations:
                        st.divider()
                        render_recommendations(recommendations)
    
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