"""
Neo4j Database Client Module

This module handles all interactions with the Neo4j graph database.
It provides methods to create nodes and relationships for the music graph.

Graph Schema:
    (Playlist)-[:CONTAINS]->(Track)
    (Track)-[:BY]->(Artist)
    (Track)-[:ON_ALBUM]->(Album)
    (Artist)-[:HAS_GENRE]->(Genre)

Dependencies:
    - neo4j: Official Neo4j Python driver

Usage:
    client = Neo4jClient()
    client.create_playlist(playlist_data)
    client.close()
"""

import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load environment variables from .env file
load_dotenv()


class Neo4jClient:
    """
    A client for interacting with Neo4j database.
    
    This class manages the connection to Neo4j Aura and provides
    methods to create and query the music knowledge graph.
    
    Example:
        >>> client = Neo4jClient()
        >>> client.create_playlist({'id': '123', 'name': 'My Playlist'})
        >>> client.close()
    """
    
    def __init__(self):
        """
        Initialize the Neo4j client with credentials from environment variables.
        
        Required environment variables:
            NEO4J_URI: Neo4j connection URI (e.g., neo4j+ssc://xxxx.databases.neo4j.io)
            NEO4J_USERNAME: Database username (usually 'neo4j')
            NEO4J_PASSWORD: Database password
        
        Raises:
            ValueError: If Neo4j credentials are not configured
        """
        self.uri = os.getenv("NEO4J_URI")
        self.username = os.getenv("NEO4J_USERNAME")
        self.password = os.getenv("NEO4J_PASSWORD")
        
        if not all([self.uri, self.username, self.password]):
            raise ValueError(
                "Neo4j credentials not found! Please set NEO4J_URI, "
                "NEO4J_USERNAME, and NEO4J_PASSWORD in your .env file."
            )
        
        try:
            # Create the Neo4j driver instance
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.username, self.password)
            )
            # Verify connection
            self.driver.verify_connectivity()
            print("Neo4j connection established successfully!")
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Neo4j: {e}")
    
    def close(self):
        """
        Close the database connection.
        
        Always call this method when you're done using the client
        to properly release database resources.
        """
        if hasattr(self, 'driver'):
            self.driver.close()
            print("Neo4j connection closed.")
    
    def clear_database(self):
        """
        Delete all nodes and relationships from the database.
        
        WARNING: This will permanently delete all data in the database!
        Use with caution, typically only during testing.
        """
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            print("Database cleared successfully!")
    
    def create_playlist(self, playlist_data: Dict[str, Any]) -> str:
        """
        Create a Playlist node in the database.
        
        Args:
            playlist_data: Dictionary with playlist information
                - id: Spotify playlist ID
                - name: Playlist name
                - description: Playlist description (optional)
                - owner: Playlist owner name (optional)
        
        Returns:
            The playlist ID
        """
        query = """
        MERGE (p:Playlist {id: $id})
        SET p.name = $name,
            p.description = $description,
            p.owner = $owner,
            p.updated_at = datetime()
        RETURN p.id as id
        """
        
        with self.driver.session() as session:
            result = session.run(query, {
                'id': playlist_data.get('id', ''),
                'name': playlist_data.get('name', 'Unknown Playlist'),
                'description': playlist_data.get('description', ''),
                'owner': playlist_data.get('owner', 'Unknown')
            })
            record = result.single()
            return record['id'] if record else playlist_data.get('id', '')
    
    def create_track(self, track_data: Dict[str, Any]) -> str:
        """
        Create or update a Track node in the database.
        
        Args:
            track_data: Dictionary with track information
                - id: Spotify track ID
                - name: Track name
                - duration_ms: Track duration in milliseconds
                - popularity: Popularity score (0-100)
        
        Returns:
            The track ID
        """
        query = """
        MERGE (t:Track {id: $id})
        SET t.name = $name,
            t.duration_ms = $duration_ms,
            t.popularity = $popularity
        RETURN t.id as id
        """
        
        with self.driver.session() as session:
            result = session.run(query, {
                'id': track_data.get('id', ''),
                'name': track_data.get('name', ''),
                'duration_ms': track_data.get('duration_ms', 0),
                'popularity': track_data.get('popularity', 0)
            })
            record = result.single()
            return record['id'] if record else track_data.get('id', '')
    
    def create_artist(self, artist_data: Dict[str, Any]) -> str:
        """
        Create or update an Artist node in the database.
        
        Args:
            artist_data: Dictionary with artist information
                - id: Spotify artist ID
                - name: Artist name
                - popularity: Popularity score (0-100)
        
        Returns:
            The artist ID
        """
        query = """
        MERGE (a:Artist {id: $id})
        SET a.name = $name,
            a.popularity = $popularity
        RETURN a.id as id
        """
        
        with self.driver.session() as session:
            result = session.run(query, {
                'id': artist_data.get('id', ''),
                'name': artist_data.get('name', ''),
                'popularity': artist_data.get('popularity', 0)
            })
            record = result.single()
            return record['id'] if record else artist_data.get('id', '')
    
    def create_album(self, album_data: Dict[str, Any]) -> str:
        """
        Create or update an Album node in the database.
        
        Args:
            album_data: Dictionary with album information
                - id: Spotify album ID
                - name: Album name
                - release_year: Year of release
                - release_date: Full release date string
        
        Returns:
            The album ID
        """
        query = """
        MERGE (al:Album {id: $id})
        SET al.name = $name,
            al.release_year = $release_year,
            al.release_date = $release_date
        RETURN al.id as id
        """
        
        with self.driver.session() as session:
            result = session.run(query, {
                'id': album_data.get('id', ''),
                'name': album_data.get('name', ''),
                'release_year': album_data.get('release_year', 0),
                'release_date': album_data.get('release_date', '')
            })
            record = result.single()
            return record['id'] if record else album_data.get('id', '')
    
    def create_genre(self, name: str) -> str:
        """
        Create or get a Genre node in the database.
        
        Args:
            name: Genre name (e.g., 'pop', 'rock', 'hip-hop')
        
        Returns:
            The genre name
        """
        # Normalize genre name (lowercase, no spaces)
        normalized_name = name.lower().strip().replace(' ', '-')
        
        query = """
        MERGE (g:Genre {name: $name})
        RETURN g.name as name
        """
        
        with self.driver.session() as session:
            result = session.run(query, {'name': normalized_name})
            record = result.single()
            return record['name'] if record else normalized_name
    
    def create_contains_relationship(self, playlist_id: str, track_id: str):
        """
        Create a CONTAINS relationship: (Playlist)-[:CONTAINS]->(Track)
        
        Args:
            playlist_id: Spotify playlist ID
            track_id: Spotify track ID
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})
        MATCH (t:Track {id: $track_id})
        MERGE (p)-[r:CONTAINS]->(t)
        """
        
        with self.driver.session() as session:
            session.run(query, {'playlist_id': playlist_id, 'track_id': track_id})
    
    def create_by_relationship(self, track_id: str, artist_id: str):
        """
        Create a BY relationship: (Track)-[:BY]->(Artist)
        
        Args:
            track_id: Spotify track ID
            artist_id: Spotify artist ID
        """
        query = """
        MATCH (t:Track {id: $track_id})
        MATCH (a:Artist {id: $artist_id})
        MERGE (t)-[r:BY]->(a)
        """
        
        with self.driver.session() as session:
            session.run(query, {'track_id': track_id, 'artist_id': artist_id})
    
    def create_on_album_relationship(self, track_id: str, album_id: str):
        """
        Create an ON_ALBUM relationship: (Track)-[:ON_ALBUM]->(Album)
        
        Args:
            track_id: Spotify track ID
            album_id: Spotify album ID
        """
        query = """
        MATCH (t:Track {id: $track_id})
        MATCH (a:Album {id: $album_id})
        MERGE (t)-[r:ON_ALBUM]->(a)
        """
        
        with self.driver.session() as session:
            session.run(query, {'track_id': track_id, 'album_id': album_id})
    
    def create_has_genre_relationship(self, artist_id: str, genre_name: str):
        """
        Create a HAS_GENRE relationship: (Artist)-[:HAS_GENRE]->(Genre)
        
        Args:
            artist_id: Spotify artist ID
            genre_name: Genre name
        """
        normalized_name = genre_name.lower().strip().replace(' ', '-')
        
        query = """
        MATCH (a:Artist {id: $artist_id})
        MATCH (g:Genre {name: $genre_name})
        MERGE (a)-[r:HAS_GENRE]->(g)
        """
        
        with self.driver.session() as session:
            session.run(query, {'artist_id': artist_id, 'genre_name': normalized_name})
    
    def get_playlist_node_id(self, playlist_id: str) -> Optional[str]:
        """
        Check if a playlist exists in the database.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            The playlist ID if exists, None otherwise
        """
        query = """
        MATCH (p:Playlist {id: $id})
        RETURN p.id as id
        """
        
        with self.driver.session() as session:
            result = session.run(query, {'id': playlist_id})
            record = result.single()
            return record['id'] if record else None
    
    def execute_query(self, query: str, parameters: Dict[str, Any] = None) -> List[Dict]:
        """
        Execute a custom Cypher query.
        
        This is a helper method for running arbitrary queries,
        useful for analysis and recommendations.
        
        Args:
            query: Cypher query string
            parameters: Dictionary of query parameters
            
        Returns:
            List of result records as dictionaries
        """
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            return [dict(record) for record in result]