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
    
    def build_graph_from_playlist(
        self, 
        playlist_url: str,
        progress_callback=None
    ) -> Dict[str, Any]:
        """
        Main function to build the complete graph from a Spotify playlist.
        
        This method:
        1. Extracts the playlist ID from the URL
        2. Fetches all tracks from the playlist
        3. Extracts artist and album data from tracks
        4. Fetches additional artist details for genres
        5. Creates all nodes and relationships in Neo4j
        6. Returns statistics about what was added
        
        Args:
            playlist_url: A Spotify playlist URL or ID
            progress_callback: Optional callback function(step_name: str, progress: float, message: str)
                Called with progress updates (0.0 to 1.0) at each step
            
        Returns:
            Dictionary with statistics about the graph building:
            {
                'playlist_id': str,
                'playlist_name': str,
                'tracks_added': int,
                'artists_added': int,
                'albums_added': int,
                'relationships_created': int
            }
        """
        print("Starting graph build process...")
        
        # Helper to call progress callback safely
        def report_progress(step: str, progress: float, message: str):
            if progress_callback:
                try:
                    progress_callback(step, progress, message)
                except Exception:
                    pass  # Ignore callback errors
        
        # Statistics counters
        stats = {
            'tracks_added': 0,
            'artists_added': 0,
            'albums_added': 0,
            'relationships_created': 0
        }
        
        try:
            # Step 1: Extract playlist ID and get playlist info
            report_progress("connect", 0.0, "Connecting to Spotify...")
            playlist_id = self.spotify_client.extract_playlist_id(playlist_url)
            print(f"Playlist ID: {playlist_id}")
            
            playlist_info = self.spotify_client.get_playlist_info(playlist_id)
            playlist_name = playlist_info.get('name', 'Unknown Playlist')
            print(f"Playlist name: {playlist_name}")
            report_progress("fetch_playlist", 0.1, "Fetching playlist...")
            
            # Step 2: Create playlist node in Neo4j
            self.neo4j_client.create_playlist({
                'id': playlist_id,
                'name': playlist_name,
                'description': playlist_info.get('description', ''),
                'owner': playlist_info.get('owner', '')
            })
            
            # Step 3: Fetch all tracks from playlist
            report_progress("fetch_tracks", 0.2, "Fetching tracks...")
            print("Fetching tracks from playlist...")
            tracks = self.spotify_client.get_playlist_tracks(playlist_id)
            stats['tracks_added'] = len(tracks)
            
            # Step 4: Extract artists and albums from track data
            # Tracks now contain full artist and album info
            report_progress("process_artists", 0.4, "Processing artists and albums...")
            artists_from_tracks = []
            albums_from_tracks = []
            all_artist_ids = set()
            seen_album_ids = set()  # Track albums locally, not using _added_albums yet
            
            for track in tracks:
                # Extract artists from track
                for artist in track.artists:
                    if artist['id'] not in all_artist_ids:
                        all_artist_ids.add(artist['id'])
                        artists_from_tracks.append(Artist(
                            id=artist['id'],
                            name=artist['name'],
                            genres=[],
                            popularity=0
                        ))
                
                # Extract album from track - use release_year=0 as fallback if missing
                if track.album and track.album.get('id'):
                    album_id = track.album['id']
                    if album_id not in seen_album_ids:
                        seen_album_ids.add(album_id)
                        release_date = track.album.get('release_date', '')
                        release_year = track.album.get('release_year', 0)
                        
                        # Ensure release_year is extracted from release_date if not set
                        if not release_year and release_date and len(release_date) >= 4:
                            try:
                                release_year = int(release_date[:4])
                            except ValueError:
                                release_year = 0
                        
                        albums_from_tracks.append(Album(
                            id=album_id,
                            name=track.album.get('name', 'Unknown Album'),
                            release_date=release_date,
                            release_year=release_year
                        ))
            
            print(f"Extracted {len(artists_from_tracks)} unique artists and {len(albums_from_tracks)} unique albums from tracks")
            
            # Step 5: Fetch additional artist details (genres, popularity) in batches
            report_progress("fetch_artists", 0.5, "Fetching artist details...")
            print("Fetching artist details for genres and popularity...")
            artist_details = self.spotify_client.get_artist_details(list(all_artist_ids))
            
            # Merge artist details with basic info
            artist_details_map = {a.id: a for a in artist_details}
            final_artists = []
            for artist in artists_from_tracks:
                if artist.id in artist_details_map:
                    final_artists.append(artist_details_map[artist.id])
                else:
                    final_artists.append(artist)
            
            stats['artists_added'] = len(final_artists)
            stats['albums_added'] = len(albums_from_tracks)
            
            # Step 6: Create all nodes and relationships
            report_progress("build_graph", 0.7, "Building Neo4j graph...")
            print("Creating graph nodes and relationships...")
            relationships = self._create_graph_data(
                playlist_id, tracks, final_artists, albums_from_tracks
            )
            stats['relationships_created'] = relationships
            
            # Step 7: Verify counts
            report_progress("verify", 0.9, "Verifying graph data...")
            print("\n=== VERIFICATION ===")
            verification = self.verify_graph_counts(playlist_id)
            for key, value in verification.items():
                print(f"  {key}: {value}")
            print("===================\n")
            
            # Add playlist info to stats
            stats['playlist_id'] = playlist_id
            stats['playlist_name'] = playlist_name
            stats['verification'] = verification
            
            report_progress("complete", 1.0, "Done!")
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
                
                # Note: Genre creation removed - recommendations now based on track/artist/era patterns only
                pass
        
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
                print(f"  Created album: {album.name} ({album.release_year})")
        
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
        
        return self.build_graph_from_playlist(playlist_url)
    
    def verify_graph_counts(self, playlist_id: str) -> Dict[str, int]:
        """
        Verify the graph by counting all nodes and relationships.
        
        Args:
            playlist_id: The playlist ID to verify
            
        Returns:
            Dictionary with counts for all node types and relationships
        """
        verification = {
            'track_count': 0,
            'artist_count': 0,
            'album_count': 0,
            'contains_count': 0,
            'by_count': 0,
            'on_album_count': 0
        }
        
        try:
            # Count tracks in playlist
            result = self.neo4j_client.execute_query(
                "MATCH (p:Playlist {id: $id})-[:CONTAINS]->(t:Track) RETURN count(t) as cnt",
                {'id': playlist_id}
            )
            if result:
                verification['track_count'] = result[0].get('cnt', 0)
            
            # Count artists connected to playlist tracks
            result = self.neo4j_client.execute_query(
                "MATCH (p:Playlist {id: $id})-[:CONTAINS]->(:Track)-[:BY]->(a:Artist) RETURN count(DISTINCT a) as cnt",
                {'id': playlist_id}
            )
            if result:
                verification['artist_count'] = result[0].get('cnt', 0)
            
            # Count albums connected to playlist tracks
            result = self.neo4j_client.execute_query(
                "MATCH (p:Playlist {id: $id})-[:CONTAINS]->(:Track)-[:ON_ALBUM]->(al:Album) RETURN count(DISTINCT al) as cnt",
                {'id': playlist_id}
            )
            if result:
                verification['album_count'] = result[0].get('cnt', 0)
            
            pass  # Genre tracking removed - recommendations now use track-level patterns
            
            # Count CONTAINS relationships
            result = self.neo4j_client.execute_query(
                "MATCH (p:Playlist {id: $id})-[r:CONTAINS]->(:Track) RETURN count(r) as cnt",
                {'id': playlist_id}
            )
            if result:
                verification['contains_count'] = result[0].get('cnt', 0)
            
            # Count BY relationships
            result = self.neo4j_client.execute_query(
                "MATCH (p:Playlist {id: $id})-[:CONTAINS]->(:Track)-[r:BY]->(:Artist) RETURN count(r) as cnt",
                {'id': playlist_id}
            )
            if result:
                verification['by_count'] = result[0].get('cnt', 0)
            
            # Count ON_ALBUM relationships
            result = self.neo4j_client.execute_query(
                "MATCH (p:Playlist {id: $id})-[:CONTAINS]->(:Track)-[r:ON_ALBUM]->(:Album) RETURN count(r) as cnt",
                {'id': playlist_id}
            )
            if result:
                verification['on_album_count'] = result[0].get('cnt', 0)
            
        except Exception as e:
            print(f"Error during verification: {e}")
        
        return verification
    
    def close(self):
        """
        Close all client connections.
        """
        self.neo4j_client.close()
        print("GraphBuilder closed.")