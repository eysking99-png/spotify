# src/__init__.py
# This file makes 'src' a Python package
# Import modules from this package like: from src.spotify_client import ...

from .spotify_client import SpotifyClient, Track, Artist, Album
from .neo4j_client import Neo4jClient
from .graph_builder import GraphBuilder
from .analyzer import Analyzer
from .recommender import Recommender

__all__ = [
    'SpotifyClient',
    'Track',
    'Artist', 
    'Album',
    'Neo4jClient',
    'GraphBuilder',
    'Analyzer',
    'Recommender',
]