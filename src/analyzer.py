"""
Analyzer Module

This module provides analysis functions to query the music graph
and generate insights about a playlist.

Dependencies:
    - neo4j_client: For querying the graph database

Usage:
    analyzer = Analyzer()
    summary = analyzer.generate_summary(playlist_id)
    top_artists = analyzer.get_top_artists(playlist_id)
"""

from typing import List, Dict, Any, Tuple, Optional, Union
from .neo4j_client import Neo4jClient


def safe_round(value: Optional[Union[int, float]], digits: int = 2, default: float = 0.0) -> float:
    """
    Safely round a value, returning a default if the value is None.
    
    Args:
        value: The value to round (can be None)
        digits: Number of decimal places (default: 2)
        default: Default value if value is None (default: 0.0)
        
    Returns:
        The rounded value, or default if value was None
    """
    if value is None:
        return default
    return round(value, digits)


class Analyzer:
    """
    Analyzes the music knowledge graph to generate insights.
    
    This class provides methods to query the Neo4j database
    and compute various statistics about a playlist.
    
    Example:
        >>> analyzer = Analyzer()
        >>> summary = analyzer.generate_summary("37i9dQZF1DXcBWIGoYBM5M")
        >>> print(f"Total tracks: {summary['total_tracks']}")
    """
    
    def __init__(self):
        """
        Initialize the Analyzer with a Neo4j client.
        """
        self.neo4j_client = Neo4jClient()
    
    def get_total_tracks(self, playlist_id: str) -> int:
        """
        Count the total number of tracks in a playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Number of tracks in the playlist
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)
        RETURN count(t) as track_count
        """
        
        result = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        if result:
            return result[0].get('track_count', 0)
        return 0
    
    def get_total_artists(self, playlist_id: str) -> int:
        """
        Count the total number of unique artists in a playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Number of unique artists
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)
        RETURN count(DISTINCT a) as artist_count
        """
        
        result = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        if result:
            return result[0].get('artist_count', 0)
        return 0
    
    def get_top_artists(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get the most frequently appearing artists in a playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of artists to return
            
        Returns:
            List of dictionaries with artist info and track count:
            [{'name': 'Artist Name', 'track_count': 5, 'popularity': 85}, ...]
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)
        WITH a, count(t) as track_count
        ORDER BY track_count DESC, a.popularity DESC
        LIMIT $limit
        RETURN a.name as name, track_count, a.popularity as popularity, a.id as id
        """
        
        return self.neo4j_client.execute_query(query, {
            'playlist_id': playlist_id,
            'limit': limit
        })
    
    def get_top_genres(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get the most common genres in a playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of genres to return
            
        Returns:
            List of dictionaries with genre info and count:
            [{'genre': 'pop', 'count': 15}, ...]
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)-[:HAS_GENRE]->(g:Genre)
        WITH g.name as genre, count(*) as count
        ORDER BY count DESC
        LIMIT $limit
        RETURN genre, count
        """
        
        return self.neo4j_client.execute_query(query, {
            'playlist_id': playlist_id,
            'limit': limit
        })
    
    def get_release_years_distribution(
        self, 
        playlist_id: str
    ) -> Dict[int, int]:
        """
        Get the distribution of tracks by release year.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Dictionary mapping release years to track counts:
            {2020: 15, 2019: 12, 2018: 8, ...}
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:ON_ALBUM]->(al:Album)
        WHERE al.release_year > 0
        WITH al.release_year as year, count(t) as count
        ORDER BY year DESC
        RETURN year, count
        """
        
        results = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        
        # Convert to dictionary
        distribution = {}
        for row in results:
            year = row.get('year')
            count = row.get('count')
            if year and count:
                distribution[int(year)] = int(count)
        
        return distribution
    
    def get_average_track_popularity(self, playlist_id: str) -> float:
        """
        Calculate the average popularity score of tracks in a playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Average popularity score (0-100), or 0 if no tracks
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)
        RETURN coalesce(avg(t.popularity), 0) as avg_popularity
        """
        
        result = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        if result:
            return safe_round(result[0].get('avg_popularity'), 1)
        return 0.0
    
    def get_era_distribution(
        self, 
        playlist_id: str
    ) -> Dict[str, int]:
        """
        Categorize tracks by musical era based on release year.
        
        Eras are defined as:
        - 2020s: 2020-2029
        - 2010s: 2010-2019
        - 2000s: 2000-2009
        - 90s: 1990-1999
        - 80s: 1980-1989
        - 70s: 1970-1979
        - Classics: Before 1970
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Dictionary mapping eras to track counts
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:ON_ALBUM]->(al:Album)
        WHERE al.release_year > 0
        RETURN al.release_year as year
        """
        
        results = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        
        # Categorize into eras
        era_counts = {
            '2020s': 0,
            '2010s': 0,
            '2000s': 0,
            '90s': 0,
            '80s': 0,
            '70s': 0,
            'Classics': 0
        }
        
        for row in results:
            year = row.get('year', 0)
            if year >= 2020:
                era_counts['2020s'] += 1
            elif year >= 2010:
                era_counts['2010s'] += 1
            elif year >= 2000:
                era_counts['2000s'] += 1
            elif year >= 1990:
                era_counts['90s'] += 1
            elif year >= 1980:
                era_counts['80s'] += 1
            elif year >= 1970:
                era_counts['70s'] += 1
            else:
                era_counts['Classics'] += 1
        
        return era_counts
    
    def get_track_duration_stats(self, playlist_id: str) -> Dict[str, float]:
        """
        Calculate track duration statistics for a playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Dictionary with duration stats in minutes:
            {'total': 180.5, 'average': 3.5, 'shortest': 1.5, 'longest': 7.2}
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)
        RETURN 
            coalesce(sum(t.duration_ms), 0) as total_ms,
            coalesce(avg(t.duration_ms), 0) as avg_ms,
            coalesce(min(t.duration_ms), 0) as min_ms,
            coalesce(max(t.duration_ms), 0) as max_ms
        """
        
        result = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        
        if result and result[0].get('total_ms') is not None:
            r = result[0]
            return {
                'total_minutes': safe_round(r['total_ms'] / 60000, 1),
                'average_minutes': safe_round(r['avg_ms'] / 60000, 1),
                'shortest_minutes': safe_round(r['min_ms'] / 60000, 1),
                'longest_minutes': safe_round(r['max_ms'] / 60000, 1)
            }
        
        return {
            'total_minutes': 0,
            'average_minutes': 0,
            'shortest_minutes': 0,
            'longest_minutes': 0
        }
    
    def generate_summary(self, playlist_id: str) -> Dict[str, Any]:
        """
        Generate a complete analysis summary for a playlist.
        
        This is the main analysis function that computes all metrics
        and returns them in a single dictionary.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Dictionary containing all analysis results:
            {
                'total_tracks': int,
                'total_artists': int,
                'top_artists': list,
                'top_genres': list,
                'release_years': dict,
                'era_distribution': dict,
                'avg_popularity': float,
                'duration_stats': dict
            }
        """
        return {
            'playlist_id': playlist_id,
            'total_tracks': self.get_total_tracks(playlist_id),
            'total_artists': self.get_total_artists(playlist_id),
            'top_artists': self.get_top_artists(playlist_id, limit=10),
            'top_genres': self.get_top_genres(playlist_id, limit=10),
            'release_years': self.get_release_years_distribution(playlist_id),
            'era_distribution': self.get_era_distribution(playlist_id),
            'avg_popularity': self.get_average_track_popularity(playlist_id),
            'duration_stats': self.get_track_duration_stats(playlist_id)
        }
    
    def close(self):
        """
        Close the Neo4j client connection.
        """
        self.neo4j_client.close()