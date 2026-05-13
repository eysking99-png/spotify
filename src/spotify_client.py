"""
Spotify API Client Module

This module handles all interactions with the Spotify Web API.
It fetches playlist tracks, artist details, and album information.

Dependencies:
    - spotipy: Official Spotify API wrapper
    - pandas: For data organization

Usage:
    client = SpotifyClient()
    tracks = client.get_playlist_tracks(playlist_id)
"""

import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth

# Load environment variables from .env file
load_dotenv()


# Required OAuth scopes for accessing user's private and collaborative playlists
SPOTIFY_SCOPES = "playlist-read-private playlist-read-collaborative"


@dataclass
class Track:
    """
    Represents a Spotify track.
    
    Attributes:
        id: Unique Spotify track ID
        name: Track title
        duration_ms: Track length in milliseconds
        popularity: Popularity score (0-100)
        artist_ids: List of artist Spotify IDs who performed the track
        album_id: Spotify album ID the track belongs to
        artists: List of artist dicts with id and name (for graph building)
        album: Dict with album info including id, name, release_date
    """
    id: str
    name: str
    duration_ms: int
    popularity: int
    artist_ids: List[str] = field(default_factory=list)
    album_id: str = ""
    artists: List[Dict[str, str]] = field(default_factory=list)
    album: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Artist:
    """
    Represents a Spotify artist.
    
    Attributes:
        id: Unique Spotify artist ID
        name: Artist display name
        genres: List of music genres (e.g., 'pop', 'rock', 'hip-hop')
        popularity: Popularity score (0-100)
    """
    id: str
    name: str
    genres: List[str] = field(default_factory=list)
    popularity: int = 0


@dataclass
class Album:
    """
    Represents a Spotify album.
    
    Attributes:
        id: Unique Spotify album ID
        name: Album title
        release_date: Full release date string (e.g., '2023-05-15')
        release_year: Year the album was released
    """
    id: str
    name: str
    release_date: str = ""
    release_year: int = 0


class SpotifyClient:
    """
    A wrapper around the Spotify Web API.
    
    This class handles authentication and provides methods to fetch
    playlist tracks, artist details, and album information.
    
    Example:
        >>> client = SpotifyClient()
        >>> tracks = client.get_playlist_tracks("37i9dQZF1DXcBWIGoYBM5M")
        >>> print(f"Found {len(tracks)} tracks")
    """
    
    def __init__(self):
        """
        Initialize the Spotify client with credentials from environment variables.
        
        Required environment variables:
            SPOTIFY_CLIENT_ID: Your Spotify app client ID
            SPOTIFY_CLIENT_SECRET: Your Spotify app client secret
        
        Raises:
            ValueError: If Spotify credentials are not configured
        """
        client_id = os.getenv("SPOTIFY_CLIENT_ID")
        client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
        
        if not client_id or not client_secret:
            raise ValueError(
                "Spotify credentials not found! Please set SPOTIFY_CLIENT_ID "
                "and SPOTIFY_CLIENT_SECRET in your .env file."
            )
        
        redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")
        
        if not redirect_uri:
            raise ValueError(
                "Spotify redirect URI not found! Please set SPOTIFY_REDIRECT_URI "
                "in your .env file."
            )
        
        # Set up Spotify OAuth
        oauth = SpotifyOAuth(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            scope=SPOTIFY_SCOPES,
            cache_path=".cache",
            open_browser=False
        )
        
        # Create the Spotipy client
        self.client = spotipy.Spotify(auth_manager=oauth)
        self.oauth = oauth
        print("Spotify client initialized successfully!")
    
    def get_auth_url(self) -> str:
        """
        Generate the Spotify OAuth authorization URL.
        
        Returns:
            str: The authorization URL to redirect users to
        """
        return self.oauth.get_authorize_url()
    
    def is_authenticated(self) -> bool:
        """
        Check if the client has a valid authentication token.
        
        Returns:
            bool: True if authenticated, False otherwise
        """
        try:
            # Try to get the current user's profile to verify auth
            self.client.current_user()
            return True
        except Exception:
            return False
    
    def extract_playlist_id(self, url: str) -> str:
        """
        Extract the playlist ID from a Spotify playlist URL.
        
        Spotify playlist URLs come in two formats:
        - https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M
        - spotify:playlist:37i9dQZF1DXcBWIGoYBM5M
        
        Args:
            url: The full Spotify playlist URL or URI
            
        Returns:
            The playlist ID string
            
        Raises:
            ValueError: If the URL doesn't contain a valid playlist ID
        """
        # Try to match the URL format
        url_match = re.search(r'playlist/([a-zA-Z0-9]+)', url)
        if url_match:
            return url_match.group(1)
        
        # Try to match the URI format
        uri_match = re.search(r'playlist:([a-zA-Z0-9]+)', url)
        if uri_match:
            return uri_match.group(1)
        
        # If the input is already just the ID (22 characters typically)
        if len(url) == 22 and url.replace('_', '').replace('-', '').isalnum():
            return url
        
        raise ValueError(
            f"Could not extract playlist ID from: {url}. "
            "Please provide a valid Spotify playlist URL."
        )
    
    def get_playlist_tracks(self, playlist_id: str) -> List[Track]:
        """
        Fetch all tracks from a Spotify playlist.
        
        This method handles pagination automatically to get all tracks,
        even if the playlist has more than 100 tracks.
        
        Args:
            playlist_id: The Spotify playlist ID
            
        Returns:
            List of Track objects containing track information
            
        Raises:
            SpotifyException: If the playlist is not found or API error occurs
        """
        try:
            tracks = []
            offset = 0
            limit = 100
            total_raw_items = 0
            total_reported = None
            
            while True:
                results = self.client.playlist_items(
                    playlist_id,
                    limit=limit,
                    offset=offset,
                    additional_types=['track']
                )
                
                if total_reported is None:
                    total_reported = results.get('total', 0)
                    print(f"Spotify reported total tracks: {total_reported}")
                
                items = results.get('items', [])
                total_raw_items += len(items)
                
                # Debug logging for first item structure
                if items and offset == 0:
                    first_item = items[0]
                    print(f"First item keys: {list(first_item.keys())}")
                    first_track = first_item.get('track')
                    if first_track:
                        print(f"First track keys: {list(first_track.keys())}")
                        print(f"First track name: {first_track.get('name')}")
                        print(f"First track id: {first_track.get('id')}")
                        print(f"First track is_local: {first_track.get('is_local')}")
                        print(f"First track type: {first_track.get('type')}")
                
                for item in items:
                    # Skip None items
                    if item is None:
                        continue
                    
                    # Skip if playlist item is marked as local
                    if item.get('is_local'):
                        continue
                    
                    # Extract track data - Spotify API may use "track" or "item" key
                    track_data = item.get('track') or item.get('item')
                    
                    # Skip None tracks
                    if track_data is None:
                        continue
                    
                    # Skip local tracks (they have is_local: True and no valid Spotify ID)
                    if track_data.get('is_local'):
                        continue
                    
                    # Skip tracks without an ID (not valid Spotify tracks)
                    track_id = track_data.get('id')
                    if not track_id:
                        continue
                    
                    # Extract artist data safely
                    artist_ids = []
                    artists_list = []
                    artists_data = track_data.get('artists', [])
                    for artist in artists_data:
                        if artist and artist.get('id'):
                            artist_ids.append(artist['id'])
                            artists_list.append({
                                'id': artist['id'],
                                'name': artist.get('name', 'Unknown Artist')
                            })
                    
                    # Extract album data with full info
                    album_id = ''
                    album_dict = {}
                    album_data = track_data.get('album')
                    if album_data:
                        album_id = album_data.get('id', '')
                        album_dict = {
                            'id': album_id,
                            'name': album_data.get('name', 'Unknown Album'),
                            'release_date': album_data.get('release_date', ''),
                            'release_year': 0
                        }
                        # Extract year from release_date
                        release_date = album_data.get('release_date', '')
                        if release_date and len(release_date) >= 4:
                            try:
                                album_dict['release_year'] = int(release_date[:4])
                            except ValueError:
                                album_dict['release_year'] = 0
                    
                    # Build Track object with full artist and album data
                    track = Track(
                        id=track_id,
                        name=track_data.get('name') or 'Unknown',
                        duration_ms=track_data.get('duration_ms') or 0,
                        popularity=track_data.get('popularity') or 0,
                        artist_ids=artist_ids,
                        album_id=album_id,
                        artists=artists_list,
                        album=album_dict
                    )
                    tracks.append(track)
                
                # Check if there are more pages
                if not results.get('next'):
                    break
                
                offset += limit
            
            print(f"Number of raw items fetched: {total_raw_items}")
            print(f"Number of valid tracks kept: {len(tracks)}")
            
            # Debug: Print first normalized track
            if tracks:
                first_track = tracks[0]
                print("\n=== FIRST NORMALIZED TRACK ===")
                print(f"ID: {first_track.id}")
                print(f"Name: {first_track.name}")
                print(f"Duration: {first_track.duration_ms}ms")
                print(f"Popularity: {first_track.popularity}")
                print(f"Artists ({len(first_track.artists)}): {first_track.artists}")
                print(f"Album: {first_track.album}")
                print("===============================\n")
            
            return tracks
            
        except spotipy.exceptions.SpotifyException as e:
            raise ValueError(f"Spotify API error: {e.msg}")
    
    def get_artist_details(self, artist_ids: List[str]) -> List[Artist]:
        """
        Fetch details for multiple artists using single API calls.
        
        Note: Using individual Get Artist calls instead of batch endpoints
        as batch endpoints may be deprecated or return incomplete data.
        
        Args:
            artist_ids: List of Spotify artist IDs
            
        Returns:
            List of Artist objects with genre information
        """
        if not artist_ids:
            return []
        
        artists = []
        
        # Remove duplicates while preserving order
        seen = set()
        unique_ids = []
        for aid in artist_ids:
            if aid not in seen:
                seen.add(aid)
                unique_ids.append(aid)
        
        print(f"Fetching details for {len(unique_ids)} artists individually...")
        
        # Fetch each artist individually to avoid batch endpoint issues
        for i, artist_id in enumerate(unique_ids):
            try:
                artist_data = self.client.artist(artist_id)
                
                if artist_data:
                    # Handle missing fields gracefully
                    # Genre and popularity fields may be deprecated/missing
                    genres = artist_data.get('genres', [])
                    popularity = artist_data.get('popularity', 0)
                    
                    artist = Artist(
                        id=artist_data['id'],
                        name=artist_data['name'],
                        genres=genres if genres else [],
                        popularity=popularity if popularity else 0
                    )
                    artists.append(artist)
                    
                    # Progress indicator every 10 artists
                    if (i + 1) % 10 == 0:
                        print(f"  Fetched {i + 1}/{len(unique_ids)} artists...")
                        
            except spotipy.exceptions.SpotifyException as e:
                print(f"  Warning: Could not fetch artist {artist_id}: {e.msg}")
                # Create a minimal artist record if fetch fails
                artists.append(Artist(
                    id=artist_id,
                    name='Unknown Artist',
                    genres=[],
                    popularity=0
                ))
            except Exception as e:
                print(f"  Warning: Unexpected error fetching artist {artist_id}: {e}")
        
        print(f"Successfully fetched details for {len(artists)} artists")
        
        # Report genre availability
        artists_with_genres = sum(1 for a in artists if a.genres)
        if artists_with_genres == 0:
            print("Note: Spotify returned no genre metadata for any artists. Genre-based features will be limited.")
        else:
            print(f"Artists with genre data: {artists_with_genres}/{len(artists)}")
        
        return artists
    
    def get_album_details(self, album_ids: List[str]) -> List[Album]:
        """
        Fetch details for multiple albums at once.
        
        Args:
            album_ids: List of Spotify album IDs
            
        Returns:
            List of Album objects with release year information
        """
        if not album_ids:
            return []
        
        albums = []
        
        # Remove duplicates
        unique_ids = list(set(album_ids))
        
        # Spotify API allows max 20 albums per request
        batch_size = 20
        
        try:
            for i in range(0, len(unique_ids), batch_size):
                batch = unique_ids[i:i + batch_size]
                results = self.client.albums(batch)
                
                for album_data in results['albums']:
                    if album_data:  # Skip None results
                        release_date = album_data.get('release_date', '')
                        
                        # Extract year from release date
                        try:
                            release_year = int(release_date[:4])
                        except (ValueError, IndexError):
                            release_year = 0
                        
                        album = Album(
                            id=album_data['id'],
                            name=album_data['name'],
                            release_date=release_date,
                            release_year=release_year
                        )
                        albums.append(album)
            
            return albums
            
        except spotipy.exceptions.SpotifyException as e:
            print(f"Error fetching album details: {e.msg}")
            return []
    
    def get_playlist_info(self, playlist_id: str) -> dict:
        """
        Get basic information about a playlist.
        
        Args:
            playlist_id: The Spotify playlist ID
            
        Returns:
            Dictionary with playlist name, description, and owner info
        """
        try:
            playlist = self.client.playlist(playlist_id)
            return {
                'name': playlist.get('name', 'Unknown Playlist'),
                'description': playlist.get('description', ''),
                'owner': playlist.get('owner', {}).get('display_name', 'Unknown'),
                'total_tracks': playlist.get('tracks', {}).get('total', 0),
                'image_url': playlist.get('images', [{}])[0].get('url', '')
            }
        except spotipy.exceptions.SpotifyException as e:
            print(f"Error fetching playlist info: {e.msg}")
            return {}
