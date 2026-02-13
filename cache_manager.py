#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestor de caché para evitar búsquedas repetidas
"""

import os
import json
from datetime import datetime


class CacheManager:
    """Gestiona el almacenamiento en caché de canciones y videos"""
    
    def __init__(self, cache_dir='cache'):
        """
        Inicializar gestor de caché
        
        Args:
            cache_dir: Directorio donde guardar los archivos de caché
        """
        self.cache_dir = cache_dir
        
        # Crear directorio de caché si no existe
        if not os.path.exists(cache_dir):
            os.makedirs(cache_dir)
    
    def _get_cache_path(self, playlist_id, cache_type):
        """
        Obtener ruta del archivo de caché
        
        Args:
            playlist_id: ID de la playlist de Spotify
            cache_type: 'tracks' o 'videos'
        """
        filename = f"{playlist_id}_{cache_type}.json"
        return os.path.join(self.cache_dir, filename)
    
    def save_tracks(self, playlist_id, tracks):
        """
        Guardar canciones de Spotify en caché
        
        Args:
            playlist_id: ID de la playlist
            tracks: Lista de canciones
        """
        cache_path = self._get_cache_path(playlist_id, 'tracks')
        
        cache_data = {
            'playlist_id': playlist_id,
            'timestamp': datetime.now().isoformat(),
            'count': len(tracks),
            'tracks': tracks
        }
        
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, indent=2, ensure_ascii=False)
    
    def load_tracks(self, playlist_id):
        """
        Cargar canciones de Spotify desde caché
        
        Args:
            playlist_id: ID de la playlist
            
        Returns:
            dict: Datos de caché con tracks, o None si no existe
        """
        cache_path = self._get_cache_path(playlist_id, 'tracks')
        
        if not os.path.exists(cache_path):
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return None
    
    def save_videos(self, playlist_id, results):
        """
        Guardar resultados de búsqueda de YouTube en caché
        
        Args:
            playlist_id: ID de la playlist de Spotify
            results: Lista de resultados de búsqueda
        """
        cache_path = self._get_cache_path(playlist_id, 'videos')
        
        cache_data = {
            'playlist_id': playlist_id,
            'timestamp': datetime.now().isoformat(),
            'count': len(results),
            'results': results
        }
        
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, indent=2, ensure_ascii=False)
    
    def load_videos(self, playlist_id):
        """
        Cargar resultados de YouTube desde caché
        
        Args:
            playlist_id: ID de la playlist
            
        Returns:
            dict: Datos de caché con results, o None si no existe
        """
        cache_path = self._get_cache_path(playlist_id, 'videos')
        
        if not os.path.exists(cache_path):
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return None
    
    def has_cache(self, playlist_id, cache_type):
        """
        Verificar si existe caché para una playlist
        
        Args:
            playlist_id: ID de la playlist
            cache_type: 'tracks' o 'videos'
            
        Returns:
            bool: True si existe el caché
        """
        cache_path = self._get_cache_path(playlist_id, cache_type)
        return os.path.exists(cache_path)
    
    def clear_cache(self, playlist_id=None):
        """
        Limpiar caché
        
        Args:
            playlist_id: ID específico a limpiar, o None para limpiar todo
        """
        if playlist_id:
            # Limpiar caché específico
            for cache_type in ['tracks', 'videos']:
                cache_path = self._get_cache_path(playlist_id, cache_type)
                if os.path.exists(cache_path):
                    os.remove(cache_path)
        else:
            # Limpiar todo el directorio de caché
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.json'):
                    os.remove(os.path.join(self.cache_dir, filename))
