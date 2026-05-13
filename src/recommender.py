"""
Recommender Module

This module generates song-level music recommendations based on the knowledge graph.
It uses track, artist, album, and temporal patterns to suggest songs from the playlist.

Dependencies:
    - neo4j_client: For querying the graph database

Usage:
    recommender = Recommender()
    recommendations = recommender.recommend_by_similar_artists(playlist_id)
"""

from typing import List, Dict, Any, Optional
from .neo4j_client import Neo4jClient


class Recommender:
    """
    Generates song-level music recommendations based on graph patterns.
    
    This class analyzes the music graph to find patterns and
    generate personalized track recommendations with explanations.
    
    Recommendation Strategies:
    1. By Similar Artists: Tracks by artists who appear multiple times or share playlist patterns
    2. By Era: Tracks from the most common decades/years in the playlist
    3. Hidden Gems: Less obvious tracks that fit recurring patterns
    
    Example:
        >>> recommender = Recommender()
        >>> recs = recommender.recommend_by_similar_artists("37i9dQZF1DXcBWIGoYBM5M")
        >>> for rec in recs:
        ...     print(rec['track_name'], 'by', rec['artist_name'])
    """
    
    def __init__(self):
        """
        Initialize the Recommender with a Neo4j client.
        """
        self.neo4j_client = Neo4jClient()
    
    def _get_artist_track_counts(self, playlist_id: str) -> Dict[str, int]:
        """
        Get track counts per artist in the playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Dictionary mapping artist IDs to track counts
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)
        WITH a.id as artist_id, count(t) as track_count
        RETURN artist_id, track_count
        ORDER BY track_count DESC
        """
        
        results = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        return {r['artist_id']: r['track_count'] for r in results}
    
    def _get_dominant_era(self, playlist_id: str) -> Optional[Dict[str, Any]]:
        """
        Find the dominant decade/era in the playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Dictionary with decade info or None if no year data
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:ON_ALBUM]->(al:Album)
        WHERE al.release_year > 0
        WITH al.release_year / 10 * 10 as decade, count(t) as track_count
        ORDER BY track_count DESC
        LIMIT 1
        RETURN decade, decade + 9 as decade_end, track_count
        """
        
        results = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        if results:
            return {
                'decade': results[0]['decade'],
                'decade_end': results[0]['decade_end'],
                'track_count': results[0]['track_count']
            }
        return None
    
    def _get_playlist_duration_stats(self, playlist_id: str) -> Dict[str, float]:
        """
        Get average and range of track durations in the playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            
        Returns:
            Dictionary with duration statistics in ms
        """
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)
        RETURN 
            avg(t.duration_ms) as avg_duration,
            min(t.duration_ms) as min_duration,
            max(t.duration_ms) as max_duration
        """
        
        results = self.neo4j_client.execute_query(query, {'playlist_id': playlist_id})
        if results:
            return {
                'avg': results[0].get('avg_duration', 0) or 0,
                'min': results[0].get('min_duration', 0) or 0,
                'max': results[0].get('max_duration', 0) or 0
            }
        return {'avg': 0, 'min': 0, 'max': 0}
    
    def recommend_by_similar_artists(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Recommend tracks from the playlist by artists who appear multiple times
        or are connected through shared playlist patterns.
        
        Output is song-level with track name, artist name(s), album name, and explanation.
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of recommendations
            
        Returns:
            List of recommendation dictionaries:
            [{
                'track_name': str,
                'track_id': str,
                'artist_name': str,
                'artist_id': str,
                'album_name': str,
                'album_id': str,
                'explanation': str
            }, ...]
        """
        # First, find artists with multiple tracks in the playlist
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)
        WITH a, count(t) as track_count
        WHERE track_count >= 2
        WITH a, track_count
        ORDER BY track_count DESC
        LIMIT 5
        
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a)
        MATCH (t)-[:ON_ALBUM]->(al:Album)
        WITH a, t, al, track_count
        ORDER BY t.popularity DESC
        WITH a, 
             collect({
                 track_id: t.id,
                 track_name: t.name,
                 album_name: al.name,
                 album_id: al.id,
                 release_year: al.release_year
             })[0..3] as top_tracks,
             track_count
        RETURN 
            a.name as artist_name,
            a.id as artist_id,
            top_tracks,
            track_count
        ORDER BY track_count DESC
        LIMIT $limit
        """
        
        results = self.neo4j_client.execute_query(query, {
            'playlist_id': playlist_id,
            'limit': limit
        })
        
        recommendations = []
        for result in results:
            top_tracks = result.get('top_tracks', [])
            track_count = result.get('track_count', 1)
            artist_name = result.get('artist_name', 'Unknown')
            
            for track in top_tracks:
                rec = {
                    'track_name': track.get('track_name', 'Unknown'),
                    'track_id': track.get('track_id', ''),
                    'artist_name': artist_name,
                    'artist_id': result.get('artist_id', ''),
                    'album_name': track.get('album_name', 'Unknown Album'),
                    'album_id': track.get('album_id', ''),
                    'explanation': f"Artist appears {track_count} times in your playlist"
                }
                recommendations.append(rec)
        
        # If not enough multi-track artists, add single-track artists with diverse albums
        if len(recommendations) < limit:
            remaining = limit - len(recommendations)
            existing_track_ids = {r['track_id'] for r in recommendations}
            
            query = """
            MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(:Track)-[:BY]->(a:Artist)
            WITH a, count(*) as existing_count
            ORDER BY existing_count DESC
            LIMIT 10
            
            MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a)
            MATCH (t)-[:ON_ALBUM]->(al:Album)
            WHERE NOT t.id IN $exclude_ids
            WITH a, t, al
            ORDER BY rand()
            LIMIT $remaining
            
            RETURN 
                t.name as track_name,
                t.id as track_id,
                a.name as artist_name,
                a.id as artist_id,
                al.name as album_name,
                al.id as album_id
            """
            
            fallback_results = self.neo4j_client.execute_query(query, {
                'playlist_id': playlist_id,
                'exclude_ids': list(existing_track_ids),
                'remaining': remaining
            })
            
            for result in fallback_results:
                rec = {
                    'track_name': result.get('track_name', 'Unknown'),
                    'track_id': result.get('track_id', ''),
                    'artist_name': result.get('artist_name', 'Unknown'),
                    'artist_id': result.get('artist_id', ''),
                    'album_name': result.get('album_name', 'Unknown Album'),
                    'album_id': result.get('album_id', ''),
                    'explanation': "Featured artist in your playlist"
                }
                recommendations.append(rec)
        
        return recommendations[:limit]
    
    def recommend_by_era(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Recommend tracks from the playlist based on the most common release years/decades.
        
        Output is song-level with track name, artist name(s), release year, and explanation.
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of recommendations
            
        Returns:
            List of recommendation dictionaries:
            [{
                'track_name': str,
                'track_id': str,
                'artist_name': str,
                'artist_id': str,
                'release_year': int,
                'album_name': str,
                'explanation': str
            }, ...]
        """
        # First find the dominant era
        era = self._get_dominant_era(playlist_id)
        
        if era:
            decade = era['decade']
            decade_end = era['decade_end']
            era_count = era['track_count']
            
            query = """
            MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:ON_ALBUM]->(al:Album)
            WHERE al.release_year >= $decade_start AND al.release_year <= $decade_end
            MATCH (t)-[:BY]->(a:Artist)
            WITH t, al, a
            ORDER BY al.release_year DESC, rand()
            LIMIT $limit
            
            RETURN 
                t.name as track_name,
                t.id as track_id,
                a.name as artist_name,
                a.id as artist_id,
                al.release_year as release_year,
                al.name as album_name,
                al.id as album_id
            """
            
            results = self.neo4j_client.execute_query(query, {
                'playlist_id': playlist_id,
                'decade_start': decade,
                'decade_end': decade_end,
                'limit': limit
            })
            
            recommendations = []
            era_label = f"{decade}s"
            
            for result in results:
                release_year = result.get('release_year', decade)
                rec = {
                    'track_name': result.get('track_name', 'Unknown'),
                    'track_id': result.get('track_id', ''),
                    'artist_name': result.get('artist_name', 'Unknown'),
                    'artist_id': result.get('artist_id', ''),
                    'release_year': release_year,
                    'album_name': result.get('album_name', 'Unknown Album'),
                    'album_id': result.get('album_id', ''),
                    'explanation': f"Released in {release_year} - part of the {era_label} era that defines your playlist ({era_count} tracks)"
                }
                recommendations.append(rec)
            
            return recommendations
        
        # Fallback: if no era data, return diverse tracks from playlist
        return self._get_diverse_tracks(playlist_id, limit, "Featured track from your playlist")
    
    def recommend_hidden_gems(
        self, 
        playlist_id: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Recommend tracks that are less obvious but fit the playlist because of:
        - Same recurring artists
        - Same dominant era
        - Similar album/release-year patterns
        - Longer or shorter than playlist average
        
        Does NOT rely on Spotify popularity (often missing or 0).
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of recommendations
            
        Returns:
            List of recommendation dictionaries with track details and explanations
        """
        recommendations = []
        
        # Get artist frequency map for pattern matching
        artist_counts = self._get_artist_track_counts(playlist_id)
        
        # Get duration stats for outlier detection
        duration_stats = self._get_playlist_duration_stats(playlist_id)
        avg_duration = duration_stats['avg']
        
        # Query for tracks with interesting patterns
        # Prioritize: multi-track artists, specific eras, duration outliers
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)
        MATCH (t)-[:ON_ALBUM]->(al:Album)
        
        // Calculate artist frequency in this playlist
        WITH t, a, al, 
             size([(p:Playlist {id: $playlist_id})-[:CONTAINS]->(:Track)-[:BY]->(a) | 1]) as artist_freq
        
        // Score based on patterns (not popularity)
        WITH t, a, al, artist_freq,
             CASE 
                WHEN artist_freq >= 3 THEN 3
                WHEN artist_freq = 2 THEN 2
                ELSE 1
             END as artist_score,
             CASE
                WHEN al.release_year > 0 THEN 2
                ELSE 0
             END as has_year,
             CASE
                WHEN t.duration_ms > $avg_duration * 1.3 THEN 2  // Longer tracks
                WHEN t.duration_ms < $avg_duration * 0.7 THEN 2  // Shorter tracks
                ELSE 0
             END as duration_outlier
        
        // Total pattern score (higher = more interesting pattern)
        WITH t, a, al, artist_freq, 
             artist_score + has_year + duration_outlier as pattern_score
        WHERE pattern_score > 0
        
        ORDER BY pattern_score DESC, rand()
        LIMIT $limit
        
        RETURN 
            t.name as track_name,
            t.id as track_id,
            t.duration_ms as duration_ms,
            a.name as artist_name,
            a.id as artist_id,
            al.name as album_name,
            al.id as album_id,
            al.release_year as release_year,
            artist_freq,
            pattern_score
        """
        
        results = self.neo4j_client.execute_query(query, {
            'playlist_id': playlist_id,
            'avg_duration': avg_duration,
            'limit': limit
        })
        
        for result in results:
            artist_freq = result.get('artist_freq', 1)
            release_year = result.get('release_year', 0)
            duration_ms = result.get('duration_ms', 0)
            
            # Build explanation based on patterns found
            reasons = []
            if artist_freq >= 2:
                reasons.append(f"you enjoy this artist ({artist_freq} tracks)")
            if release_year > 0:
                reasons.append(f"from {release_year}")
            if duration_ms > 0 and avg_duration > 0:
                if duration_ms > avg_duration * 1.3:
                    reasons.append("longer than your average track")
                elif duration_ms < avg_duration * 0.7:
                    reasons.append("shorter than your average track")
            
            explanation = "Fits your taste because " + ", and ".join(reasons) if reasons else "Unique track matching your playlist patterns"
            
            rec = {
                'track_name': result.get('track_name', 'Unknown'),
                'track_id': result.get('track_id', ''),
                'artist_name': result.get('artist_name', 'Unknown'),
                'artist_id': result.get('artist_id', ''),
                'album_name': result.get('album_name', 'Unknown Album'),
                'album_id': result.get('album_id', ''),
                'release_year': release_year if release_year > 0 else None,
                'duration_ms': duration_ms,
                'explanation': explanation
            }
            recommendations.append(rec)
        
        # Fallback if not enough pattern matches
        if len(recommendations) < limit:
            existing_ids = {r['track_id'] for r in recommendations}
            remaining = limit - len(recommendations)
            
            fallback = self._get_diverse_tracks(
                playlist_id, 
                remaining, 
                "Hidden gem from your collection",
                exclude_ids=existing_ids
            )
            recommendations.extend(fallback)
        
        return recommendations[:limit]
    
    def _get_diverse_tracks(
        self, 
        playlist_id: str, 
        limit: int,
        explanation: str,
        exclude_ids: Optional[set] = None
    ) -> List[Dict[str, Any]]:
        """
        Get diverse tracks from the playlist as fallback.
        
        Args:
            playlist_id: Spotify playlist ID
            limit: Maximum number of tracks
            explanation: Explanation text to use for all tracks
            exclude_ids: Set of track IDs to exclude
            
        Returns:
            List of track recommendation dictionaries
        """
        exclude_ids = exclude_ids or set()
        
        query = """
        MATCH (p:Playlist {id: $playlist_id})-[:CONTAINS]->(t:Track)-[:BY]->(a:Artist)
        MATCH (t)-[:ON_ALBUM]->(al:Album)
        WHERE NOT t.id IN $exclude_ids
        WITH t, a, al
        ORDER BY rand()
        LIMIT $limit
        
        RETURN 
            t.name as track_name,
            t.id as track_id,
            a.name as artist_name,
            a.id as artist_id,
            al.name as album_name,
            al.id as album_id,
            al.release_year as release_year
        """
        
        results = self.neo4j_client.execute_query(query, {
            'playlist_id': playlist_id,
            'exclude_ids': list(exclude_ids),
            'limit': limit
        })
        
        recommendations = []
        for result in results:
            rec = {
                'track_name': result.get('track_name', 'Unknown'),
                'track_id': result.get('track_id', ''),
                'artist_name': result.get('artist_name', 'Unknown'),
                'artist_id': result.get('artist_id', ''),
                'album_name': result.get('album_name', 'Unknown Album'),
                'album_id': result.get('album_id', ''),
                'release_year': result.get('release_year') if result.get('release_year', 0) > 0 else None,
                'explanation': explanation
            }
            recommendations.append(rec)
        
        return recommendations
    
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
                'by_similar_artists': [...],
                'by_era': [...],
                'hidden_gems': [...]
            }
        """
        return {
            'by_similar_artists': self.recommend_by_similar_artists(playlist_id, limit),
            'by_era': self.recommend_by_era(playlist_id, limit),
            'hidden_gems': self.recommend_hidden_gems(playlist_id, limit)
        }
    
    def close(self):
        """
        Close the Neo4j client connection.
        """
        self.neo4j_client.close()
