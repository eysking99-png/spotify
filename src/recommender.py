"""
Recommender Module

This module generates music recommendations based on the knowledge graph.
It uses genre similarity and artist connections to suggest new music.

Dependencies:
    - neo4j_client: For querying the graph database

Usage:
    recommender = Recommender()
    recommendations = recommender.recommend_by_genre_preference(playlist_id)
"""

from typing import List, Dict, Any, Optional
from .neo4j_client import Neo4jClient


class Recommender:
    """
    Generates music recommendations based on graph patterns.
    
    This class analyzes the music graph to find patterns and
    generate personalized recommendations with explanations.
    
    Recommendation Strategies:
    1. Genre Similarity: Find artists sharing genres with playlist artists
    2. Collaborative Pattern: Artists frequently appearing together
    3. Era Matching: Similar release year patterns
    
    Example:
        >>> recommender = Recommender()
        >>> recs = recommender.recommend_by_genre_preference("37i9dQZF1DXcBWIGoYBM5M")
        >>> for rec in recs:
        ...     print(rec['artist_name'], '-', rec['track_name'])
    """
    
    def __init__(self):
        """
        Initialize the Recommender with a Neo4j client.
        """
        self.neo4j_client = Neo4jClient()
    
    def find_similar_artists(
        self, 
        artist_id: str, 
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Find artists that share genres with the given artist.
        
        Args:
            artist_id: Spotify artist ID
            limit: Maximum number of similar artists to return
            
        Returns:
            List of similar artist dictionaries:
            [{'name': 'Similar Artist', 'shared_genres': ['pop', 'rock']}, ...]
        """
        query = """
        MATCH (a1:Artist {id: $artist_id})-[:HAS_GENRE]->(g:Genre)<-[:HAS_GENRE]-(a2:Artist)
        WHERE a1 <> a2
        WITH a2, collect(g.name) as shared_genres
        ORDER BY size(shared_genres) DESC, a2.popularity DESC
        LIMIT $limit
        RETURN a2.name as name, a2.id as id, shared_genres, a2.popularity as popularity
        """
        
        return self.neo4j_client.execute_query(query, {
            'artist_id': artist_id,
            'limit': limit
        })
    
    def recommend_by_genre_preference(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Recommend tracks based on the dominant genres in a playlist.
        
        This finds artists who share genres with artists already
        in the playlist and recommends their tracks.
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of recommendations
            
        Returns:
            List of recommendation dictionaries:
            [{'artist_name': str, 'track_name': str, 'reason': str}, ...]
        """
        # Get all artists in the playlist and their genres
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)-[:HAS_GENRE]->(g:Genre)
        WITH collect(DISTINCT g.name) as playlist_genres
        MATCH (new_a:Artist)-[:HAS_GENRE]->(g2:Genre)
        WHERE g2.name IN playlist_genres
        AND NOT exists((:Artist {id: new_a.id})-[:BY]->(:Track)<-[:CONTAINS]-(:Playlist {id: $playlist_id}))
        WITH new_a, collect(g2.name) as matching_genres, size(collect(g2.name)) as genre_match_count
        ORDER BY genre_match_count DESC, new_a.popularity DESC
        LIMIT $limit
        UNWIND range(0, min([1, 1])) as idx  // Simplified to get just artist info
        RETURN new_a.name as artist_name, new_a.id as artist_id, matching_genres
        """
        
        # Simplified query that returns unique artists with matching genres
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)-[:HAS_GENRE]->(g:Genre)
        WITH collect(DISTINCT g.name) as playlist_genres
        
        MATCH (new_a:Artist)-[:HAS_GENRE]->(g2:Genre)
        WHERE g2.name IN playlist_genres
        
        // Exclude artists already in the playlist
        AND NOT (new_a)-[:BY]->(:Track)<-[:CONTAINS]-(:Playlist {id: $playlist_id})
        
        WITH new_a, collect(DISTINCT g2.name) as matching_genres, 
             count(DISTINCT g2.name) as genre_match_count
        ORDER BY genre_match_count DESC, new_a.popularity DESC
        LIMIT $limit
        
        RETURN new_a.name as artist_name, 
               new_a.id as artist_id, 
               matching_genres,
               genre_match_count
        """
        
        artists = self.neo4j_client.execute_query(query, {
            'playlist_id': playlist_id,
            'limit': limit
        })
        
        recommendations = []
        for artist in artists:
            rec = {
                'artist_name': artist.get('artist_name', 'Unknown'),
                'artist_id': artist.get('artist_id', ''),
                'matching_genres': artist.get('matching_genres', []),
                'reason': self.explain_recommendation(
                    artist.get('artist_name', ''),
                    artist.get('matching_genres', [])
                )
            }
            recommendations.append(rec)
        
        return recommendations
    
    def recommend_by_artist_network(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Recommend tracks based on artist collaboration patterns.
        
        This finds artists who often appear together with playlist artists
        (frequently on the same playlists).
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of recommendations
            
        Returns:
            List of recommendation dictionaries
        """
        query = """
        // Get artists in the playlist
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)
        WITH collect(DISTINCT a) as playlist_artists
        
        // Find other playlists containing these artists
        MATCH (pa:Playlist)-[:CONTAINS]->(pt:Track)-[:BY]->(other_a:Artist)
        WHERE other_a IN playlist_artists
        
        // Find other artists on these playlists
        MATCH (pa)-[:CONTAINS]->(pt2:Track)-[:BY]->(suggested_a:Artist)
        WHERE NOT suggested_a IN playlist_artists
        
        // Count how often suggested artists appear with playlist artists
        WITH suggested_a, count(DISTINCT pa) as co_occurrence_count
        ORDER BY co_occurrence_count DESC
        LIMIT $limit
        
        RETURN suggested_a.name as artist_name,
               suggested_a.id as artist_id,
               suggested_a.popularity as popularity,
               co_occurrence_count
        """
        
        results = self.neo4j_client.execute_query(query, {
            'playlist_id': playlist_id,
            'limit': limit
        })
        
        recommendations = []
        for result in results:
            rec = {
                'artist_name': result.get('artist_name', 'Unknown'),
                'artist_id': result.get('artist_id', ''),
                'co_occurrence': result.get('co_occurrence_count', 0),
                'reason': f"Appears on {result.get('co_occurrence_count', 0)} playlist(s) with similar artists to yours"
            }
            recommendations.append(rec)
        
        return recommendations
    
    def recommend_by_era(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Recommend tracks from similar time periods as the playlist.
        
        This analyzes the dominant era in the playlist and finds
        tracks from artists active in similar periods.
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of recommendations
            
        Returns:
            List of recommendation dictionaries
        """
        # First, find the dominant era
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:ON_ALBUM]->(al:Album)
        WHERE al.release_year > 2000
        WITH al.release_year / 10 * 10 as decade, count(t) as track_count
        ORDER BY track_count DESC
        LIMIT 1
        RETURN decade, decade + 9 as decade_end
        """
        
        result = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        
        if not result:
            return []
        
        decade = result[0].get('decade', 2010)
        decade_end = result[0].get('decade_end', 2019)
        
        # Find tracks from similar era
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)-[:HAS_GENRE]->(g:Genre)
        WITH collect(DISTINCT g.name) as playlist_genres
        
        MATCH (suggested_a:Artist)-[:HAS_GENRE]->(sg:Genre)
        WHERE sg.name IN playlist_genres
        
        // Get albums from similar era
        MATCH (suggested_a)-[:BY]->(st:Track)-[:ON_ALBUM]->(sa:Album)
        WHERE sa.release_year >= $decade_start AND sa.release_year <= $decade_end
        
        AND NOT (st)<-[:CONTAINS]-(:Playlist {id: $playlist_id})
        
        WITH suggested_a, count(DISTINCT st) as track_count
        ORDER BY track_count DESC, suggested_a.popularity DESC
        LIMIT $limit
        
        RETURN suggested_a.name as artist_name,
               suggested_a.id as artist_id,
               $decade_start as era_start,
               $decade_end as era_end,
               track_count
        """
        
        results = self.neo4j_client.execute_query(query, {
            'playlist_id': playlist_id,
            'decade_start': decade,
            'decade_end': decade_end,
            'limit': limit
        })
        
        recommendations = []
        for result in results:
            era_desc = f"{decade}s" if decade >= 2000 else f"{decade}s"
            rec = {
                'artist_name': result.get('artist_name', 'Unknown'),
                'artist_id': result.get('artist_id', ''),
                'era': era_desc,
                'reason': f"Active in the {era_desc} era, matching your playlist's dominant period"
            }
            recommendations.append(rec)
        
        return recommendations
    
    def explain_recommendation(
        self, 
        artist_name: str, 
        shared_genres: List[str]
    ) -> str:
        """
        Generate a human-readable explanation for a recommendation.
        
        Args:
            artist_name: Name of the recommended artist
            shared_genres: List of genres shared with the playlist
            
        Returns:
            Plain English explanation string
        """
        if not shared_genres:
            return f"You might like {artist_name} based on your music taste."
        
        if len(shared_genres) == 1:
            return f"{artist_name} shares the '{shared_genres[0]}' genre with your playlist."
        
        if len(shared_genres) == 2:
            return f"{artist_name} shares '{shared_genres[0]}' and '{shared_genres[1]}' genres with your playlist."
        
        # More than 2 genres
        genres_str = ', '.join(shared_genres[:2])
        return f"{artist_name} shares {genres_str}, and {len(shared_genres)-2} other genre(s) with your playlist."
    
    def get_recommendations_summary(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get a comprehensive set of recommendations using all strategies.
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number per recommendation type
            
        Returns:
            Dictionary with recommendations from each strategy:
            {
                'by_genre': [...],
                'by_era': [...],
                'by_network': [...]
            }
        """
        return {
            'by_genre': self.recommend_by_genre_preference(playlist_id, limit),
            'by_era': self.recommend_by_era(playlist_id, limit),
            'by_network': self.recommend_by_artist_network(playlist_id, limit)
        }
    
    def close(self):
        """
        Close the Neo4j client connection.
        """
        self.neo4j_client.close()