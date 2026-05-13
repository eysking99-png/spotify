"""
Graph Builder Module

This module orchestrates the process of building the music knowledge graph
from Spotify data. It coordinates between the Spotify client and Neo4j client.

Dependencies:
    - spotify_client: For fetching data from Spotify
    - neo4j_client: For storing data in Neo4j

Usage:
    builder = GraphBuilder()
    result = builder.build_graph_from_playlist(playlist_url)
"""

from typing import List, Dict, Any, Set
from .spotify_client import SpotifyClient, Track, Artist, Album
from .neo4j_client import Neo4jClient


class GraphBuilder:
    """
    Orchestrates building the music knowledge graph from Spotify data.
    
    This class handles the complete pipeline:
    1. Fetch playlist tracks from Spotify
    2. Fetch artist and album details
    3. Create all nodes and relationships in Neo4j
    
    Example:
        >>> builder = GraphBuilder()
        >>> result = builder.build_graph_from_playlist("https://open.spotify.com/playlist/...")
        >>> print(result)
        {'tracks_added': 50, 'artists_added': 30, ...}
    """
    
    def __init__(self):
        """
        Initialize the GraphBuilder with Spotify and Neo4j clients.
        """
        self.spotify_client = SpotifyClient()
        self.neo4j_client = Neo4jClient()
        
        # Track what we've added to avoid duplicates
        self._added_artists: Set[str] = set()
        self._added_albums: Set[str] = set()
        self._added_genres: Set[str] = set()
    
    def build_graph_from_playlist(self, playlist_url: str) -> Dict[str, Any]:
        """
        Main function to build the complete graph from a Spotify playlist.
        
        This method:
        1. Extracts the playlist ID from the URL
        2. Fetches all tracks from the playlist
        3. Fetches artist and album details
        4. Creates all nodes and relationships in Neo4j
        5. Returns statistics about what was added
        
        Args:
            playlist_url: A Spotify playlist URL or ID
            
        Returns:
            Dictionary with statistics about the graph building:
            {
                'playlist_id': str,
                'playlist_name': str,
                'tracks_added': int,
                'artists_added': int,
                'albums_added': int,
                'genres_added': int,
                'relationships_created': int
            }
        """
        print("Starting graph build process...")
        
        # Statistics counters
        stats = {
            'tracks_added': 0,
            'artists_added': 0,
            'albums_added': 0,
            'genres_added': 0,
            'relationships_created': 0
        }
        
        try:
            # Step 1: Extract playlist ID and get playlist info
            playlist_id = self.spotify_client.extract_playlist_id(playlist_url)
            print(f"Playlist ID: {playlist_id}")
            
            playlist_info = self.spotify_client.get_playlist_info(playlist_id)
            playlist_name = playlist_info.get('name', 'Unknown Playlist')
            print(f"Playlist name: {playlist_name}")
            
            # Step 2: Create playlist node in Neo4j
            self.neo4j_client.create_playlist({
                'id': playlist_id,
                'name': playlist_name,
                'description': playlist_info.get('description', ''),
                'owner': playlist_info.get('owner', '')
            })
            
            # Step 3: Fetch all tracks from playlist
            print("Fetching tracks from playlist...")
            tracks = self.spotify_client.get_playlist_tracks(playlist_id)
            stats['tracks_added'] = len(tracks)
            
            # Collect all unique artist and album IDs
            all_artist_ids = set()
            all_album_ids = set()
            
            for track in tracks:
                all_artist_ids.update(track.artist_ids)
                if track.album_id:
                    all_album_ids.add(track.album_id)
            
            print(f"Found {len(all_artist_ids)} unique artists and {len(all_album_ids)} unique albums")
            
            # Step 4: Fetch artist and album details
            print("Fetching artist details...")
            artists = self.spotify_client.get_artist_details(list(all_artist_ids))
            stats['artists_added'] = len(artists)
            
            print("Fetching album details...")
            albums = self.spotify_client.get_album_details(list(all_album_ids))
            stats['albums_added'] = len(albums)
            
            # Step 5: Create all nodes and relationships
            print("Creating graph nodes and relationships...")
            relationships = self._create_graph_data(
                playlist_id, tracks, artists, albums
            )
            stats['relationships_created'] = relationships
            stats['genres_added'] = len(self._added_genres)
            
            # Add playlist info to stats
            stats['playlist_id'] = playlist_id
            stats['playlist_name'] = playlist_name
            
            print(f"Graph build complete! Added {relationships} relationships.")
            return stats
            
        except Exception as e:
            print(f"Error building graph: {e}")
            raise
    
    def _create_graph_data(
        self,
        playlist_id: str,
        tracks: List[Track],
        artists: List[Artist],
        albums: List[Album]
    ) -> int:
        """
        Create all nodes and relationships in the database.
        
        Args:
            playlist_id: The playlist ID
            tracks: List of Track objects
            artists: List of Artist objects
            albums: List of Album objects
            
        Returns:
            Total number of relationships created
        """
        relationships_count = 0
        
        # Create all artist nodes first
        for artist in artists:
            if artist.id not in self._added_artists:
                self.neo4j_client.create_artist({
                    'id': artist.id,
                    'name': artist.name,
                    'popularity': artist.popularity
                })
                self._added_artists.add(artist.id)
                
                # Create genre nodes and relationships
                for genre in artist.genres:
                    normalized_genre = genre.lower().strip().replace(' ', '-')
                    if normalized_genre not in self._added_genres:
                        self.neo4j_client.create_genre(normalized_genre)
                        self._added_genres.add(normalized_genre)
                    
                    self.neo4j_client.create_has_genre_relationship(
                        artist.id, normalized_genre
                    )
                    relationships_count += 1
        
        # Create all album nodes
        for album in albums:
            if album.id not in self._added_albums:
                self.neo4j_client.create_album({
                    'id': album.id,
                    'name': album.name,
                    'release_year': album.release_year,
                    'release_date': album.release_date
                })
                self._added_albums.add(album.id)
        
        # Create track nodes and all relationships
        for track in tracks:
            # Create track node
            self.neo4j_client.create_track({
                'id': track.id,
                'name': track.name,
                'duration_ms': track.duration_ms,
                'popularity': track.popularity
            })
            
            # Create CONTAINS relationship: Playlist -> Track
            self.neo4j_client.create_contains_relationship(playlist_id, track.id)
            relationships_count += 1
            
            # Create BY relationships: Track -> Artist(s)
            for artist_id in track.artist_ids:
                self.neo4j_client.create_by_relationship(track.id, artist_id)
                relationships_count += 1
            
            # Create ON_ALBUM relationship: Track -> Album
            if track.album_id:
                self.neo4j_client.create_on_album_relationship(track.id, track.album_id)
                relationships_count += 1
        
        return relationships_count
    
    def clear_and_rebuild(self, playlist_url: str) -> Dict[str, Any]:
        """
        Clear the existing graph and rebuild from scratch.
        
        Use this if you want to update an existing playlist's data.
        
        Args:
            playlist_url: A Spotify playlist URL or ID
            
        Returns:
            Dictionary with build statistics
        """
        print("Clearing existing data...")
        self.neo4j_client.clear_database()
        
        # Reset tracking sets
        self._added_artists.clear()
        self._added_albums.clear()
        self._added_genres.clear()
        
        return self.build_graph_from_playlist(playlist_url)
    
    def close(self):
        """
        Close all client connections.
        """
        self.neo4j_client.close()
        print("GraphBuilder closed.")