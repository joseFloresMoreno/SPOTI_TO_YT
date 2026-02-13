import os
import requests
import re
import json
import time
import base64
from bs4 import BeautifulSoup
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

console = Console()


class SpotifyService:
    """Servicio para extraer información de playlists públicas de Spotify mediante scraping del HTML"""
    
    def __init__(self, client_id=None, client_secret=None):
        """
        Inicializar el servicio de Spotify
        Usa scraping directo del HTML - no requiere autenticación
        
        Args:
            client_id: No usado (mantener compatibilidad)
            client_secret: No usado (mantener compatibilidad)
        """
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
        })
    
    def extract_playlist_id(self, playlist_url):
        """
        Extraer el ID de la playlist desde una URL de Spotify
        
        Args:
            playlist_url: URL de la playlist de Spotify
            
        Returns:
            str: ID de la playlist
        """
        # Soportar diferentes formatos de URL
        patterns = [
            r'playlist/([a-zA-Z0-9]+)',  # https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M
            r'spotify:playlist:([a-zA-Z0-9]+)'  # spotify:playlist:37i9dQZF1DXcBWIGoYBM5M
        ]
        
        for pattern in patterns:
            match = re.search(pattern, playlist_url)
            if match:
                return match.group(1)
        
        # Si no es una URL, asumir que ya es un ID
        if len(playlist_url) == 22 and playlist_url.isalnum():
            return playlist_url
        
        raise ValueError("URL de playlist inválida")
    
    def get_playlist_info(self, playlist_id):
        """
        Obtener información básica de la playlist mediante scraping
        
        Args:
            playlist_id: ID de la playlist
            
        Returns:
            dict: Información de la playlist
        """
        try:
            # Usar OEmbed de Spotify (API pública sin auth)
            oembed_url = f"https://open.spotify.com/oembed?url=https://open.spotify.com/playlist/{playlist_id}"
            
            try:
                response = self.session.get(oembed_url, timeout=10)
                if response.status_code == 200:
                    oembed_data = response.json()
                    title = oembed_data.get('title', 'Playlist')
                    
                    return {
                        'id': playlist_id,
                        'name': title,
                        'description': '',
                        'owner': oembed_data.get('provider_name', 'Spotify'),
                        'total_tracks': 0,
                        'image': oembed_data.get('thumbnail_url'),
                        'url': f"https://open.spotify.com/playlist/{playlist_id}"
                    }
            except:
                pass
            
            # Fallback: scraping de meta tags
            url = f"https://open.spotify.com/playlist/{playlist_id}"
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            title_tag = soup.find('meta', {'property': 'og:title'})
            description_tag = soup.find('meta', {'property': 'og:description'})
            image_tag = soup.find('meta', {'property': 'og:image'})
            
            return {
                'id': playlist_id,
                'name': title_tag['content'] if title_tag else 'Playlist',
                'description': description_tag['content'] if description_tag else '',
                'owner': 'Spotify User',
                'total_tracks': 0,
                'image': image_tag['content'] if image_tag else None,
                'url': url
            }
                
        except Exception as e:
            raise ValueError(f"Error al obtener la playlist: {str(e)}")
    
    def get_playlist_tracks(self, playlist_id):
        """
        Obtener todas las canciones de una playlist usando la API Web de Spotify (sin autenticación)
        
        Args:
            playlist_id: ID de la playlist
            
        Returns:
            list: Lista de canciones con su información
        """
        try:
            print("🚀 Obteniendo playlist de Spotify...")
            
            # Usar el endpoint público de la Web API
            url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
            
            # Obtener un token de acceso sin autenticación del usuario (Client Credentials)
            access_token = self._get_access_token()
            
            if not access_token:
                raise ValueError("No se pudo obtener token de acceso. Consulta el README para configurar SPOTIFY_CLIENT_ID y SPOTIFY_CLIENT_SECRET")
            
            headers = {
                'Authorization': f'Bearer {access_token}'
            }
            
            all_tracks = []
            offset = 0
            limit = 100
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=console
            ) as progress:
                
                # Primera petición para saber el total
                params = {'limit': limit, 'offset': offset}
                response = requests.get(url, headers=headers, params=params)
                
                if response.status_code != 200:
                    raise ValueError(f"Error al obtener playlist: {response.status_code} - {response.text}")
                
                data = response.json()
                total = data.get('total', 0)
                
                task = progress.add_task(
                    f"[cyan]Obteniendo {total} canciones de Spotify...",
                    total=total
                )
                
                # Procesar primera página
                for item in data.get('items', []):
                    if item and item.get('track'):
                        track = self._parse_track(item['track'])
                        if track:
                            all_tracks.append(track)
                
                progress.advance(task, len(data.get('items', [])))
                offset += limit
                
                # Obtener el resto de páginas
                while offset < total:
                    params = {'limit': limit, 'offset': offset}
                    response = requests.get(url, headers=headers, params=params)
                    
                    if response.status_code != 200:
                        print(f"⚠️  Error en página {offset}: {response.status_code}")
                        break
                    
                    data = response.json()
                    items = data.get('items', [])
                    
                    for item in items:
                        if item and item.get('track'):
                            track = self._parse_track(item['track'])
                            if track:
                                all_tracks.append(track)
                    
                    progress.advance(task, len(items))
                    offset += limit
                    
                    # Pequeña pausa para no saturar la API
                    time.sleep(0.1)
            
            print(f"\n🎵 Total de canciones obtenidas: {len(all_tracks)}")
            
            # Mostrar muestra de las primeras canciones
            if all_tracks:
                print("\n📝 Primeras 5 canciones:")
                for i, track in enumerate(all_tracks[:5], 1):
                    print(f"   {i}. {track['name']} - {track['artist']}")
                
                if len(all_tracks) > 5:
                    print(f"   ... y {len(all_tracks) - 5} más\n")
            
            return all_tracks
            
        except Exception as e:
            raise ValueError(f"Error al obtener las canciones: {str(e)}")
    
    def _get_access_token(self):
        """
        Obtener token de acceso usando Client Credentials Flow (no requiere autorización del usuario)
        """
        # Verificar si hay credenciales en variables de entorno
        client_id = os.environ.get('SPOTIFY_CLIENT_ID')
        client_secret = os.environ.get('SPOTIFY_CLIENT_SECRET')
        
        if not client_id or not client_secret:
            return None
        
        try:
            auth_url = 'https://accounts.spotify.com/api/token'
            auth_data = {
                'grant_type': 'client_credentials'
            }
            auth_base64 = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
            headers = {
                'Authorization': f'Basic {auth_base64}',
                'Content-Type': 'application/x-www-form-urlencoded'
            }
            
            response = requests.post(auth_url, data=auth_data, headers=headers)
            
            if response.status_code == 200:
                return response.json().get('access_token')
            else:
                print(f"⚠️  Error obteniendo token: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"⚠️  Error en autenticación: {e}")
            return None
    
    def _parse_track(self, track_data):
        """
        Parsear datos de una canción desde la respuesta de la API
        """
        if not track_data or track_data.get('is_local'):
            return None
        
        try:
            artists = track_data.get('artists', [])
            artist_names = [a.get('name', '') for a in artists if a.get('name')]
            
            return {
                'name': track_data.get('name', 'Desconocido'),
                'artist': ', '.join(artist_names) if artist_names else 'Desconocido',
                'album': track_data.get('album', {}).get('name', 'Desconocido'),
                'duration_ms': track_data.get('duration_ms', 0),
                'spotify_url': track_data.get('external_urls', {}).get('spotify', ''),
                'spotify_id': track_data.get('id', ''),
                'preview_url': track_data.get('preview_url')
            }
        except Exception as e:
            return None
    
    def _parse_next_data(self, data):
        """
        Parsear el formato __NEXT_DATA__ de Spotify
        """
        tracks = []
        
        # Rutas posibles donde están los tracks
        possible_paths = [
            ['props', 'pageProps', 'state', 'data', 'entity', 'tracks', 'items'],
            ['props', 'pageProps', 'state', 'data', 'playlist', 'tracks', 'items'],
            ['props', 'pageProps', 'data', 'entity', 'tracks', 'items'],
            ['props', 'pageProps', 'data', 'playlist', 'tracks', 'items'],
            ['props', 'pageProps', 'playlist', 'tracks', 'items'],
        ]
        
        items = None
        for path in possible_paths:
            temp = data
            try:
                for key in path:
                    if isinstance(temp, dict):
                        temp = temp.get(key, {})
                    else:
                        break
                        
                if temp and isinstance(temp, list) and len(temp) > 0:
                    items = temp
                    print(f"Datos encontrados en ruta: {' -> '.join(path)}")
                    break
            except:
                continue
        
        if not items:
            # Intentar búsqueda recursiva
            print("No se encontró en rutas conocidas, buscando recursivamente...")
            return self._extract_tracks_from_json(data)
        
        for item in items:
            track_data = item.get('track') or item
            
            if not track_data or not isinstance(track_data, dict):
                continue
            
            # Extraer artistas
            artists_data = track_data.get('artists', [])
            if not isinstance(artists_data, list):
                artists_data = []
            
            artists = ', '.join([a.get('name', '') for a in artists_data if isinstance(a, dict)])
            
            track_name = track_data.get('name', 'Desconocido')
            track_uri = track_data.get('uri', '')
            track_id = track_uri.split(':')[-1] if track_uri else None
            
            if track_name and track_name != 'Desconocido' and artists:
                tracks.append({
                    'name': track_name,
                    'artist': artists,
                    'album': track_data.get('album', {}).get('name', 'Desconocido'),
                    'duration_ms': track_data.get('duration_ms') or track_data.get('duration', {}).get('totalMilliseconds', 0),
                    'spotify_url': f"https://open.spotify.com/track/{track_id}" if track_id else '',
                    'spotify_id': track_id,
                    'preview_url': None
                })
        
        return tracks
    
    def _extract_tracks_from_json(self, data, tracks=None, depth=0):
        """
        Buscar recursivamente tracks en una estructura JSON
        """
        if tracks is None:
            tracks = []
        
        # Límites de seguridad
        if depth > 20 or len(tracks) >= 500:
            return tracks
        
        if isinstance(data, dict):
            # Buscar claves que indiquen tracks
            if 'track' in data and isinstance(data['track'], dict):
                track_data = data['track']
                artists_data = track_data.get('artists', [])
                
                if not isinstance(artists_data, list):
                    artists_data = []
                    
                artists = ', '.join([a.get('name', '') for a in artists_data if isinstance(a, dict) and a.get('name')])
                
                track_name = track_data.get('name')
                if track_name and artists:
                    track_uri = track_data.get('uri', '')
                    track_id = track_uri.split(':')[-1] if track_uri else None
                    
                    # Evitar duplicados
                    if not any(t.get('spotify_id') == track_id for t in tracks):
                        tracks.append({
                            'name': track_name,
                            'artist': artists,
                            'album': track_data.get('album', {}).get('name', 'Desconocido'),
                            'duration_ms': track_data.get('duration_ms', 0),
                            'spotify_url': f"https://open.spotify.com/track/{track_id}" if track_id else '',
                            'spotify_id': track_id,
                            'preview_url': None
                        })
            
            # Continuar buscando en valores
            for key, value in data.items():
                if len(tracks) < 500:
                    self._extract_tracks_from_json(value, tracks, depth + 1)
        
        elif isinstance(data, list):
            for item in data:
                if len(tracks) < 500:
                    self._extract_tracks_from_json(item, tracks, depth + 1)
        
        return tracks
    
    def _extract_from_dom(self, soup):
        """
        Intentar extraer canciones directamente del DOM renderizado
        """
        tracks = []
        seen_ids = set()
        
        print("   🔍 Buscando links de tracks en el HTML...")
        
        # Buscar TODOS los links que apuntan a tracks
        all_links = soup.find_all('a', href=True)
        track_links = [link for link in all_links if '/track/' in link.get('href', '')]
        
        print(f"   📊 Encontrados {len(track_links)} links de tracks")
        
        for idx, link in enumerate(track_links, 1):
            try:
                href = link.get('href', '')
                match = re.search(r'/track/([a-zA-Z0-9]+)', href)
                
                if not match:
                    continue
                    
                track_id = match.group(1)
                
                # Evitar duplicados
                if track_id in seen_ids:
                    continue
                seen_ids.add(track_id)
                
                # Extraer nombre del track
                track_name = (
                    link.get('title', '') or 
                    link.get('aria-label', '') or 
                    link.get_text(strip=True) or
                    'Desconocido'
                )
                
                # Limpiar el nombre
                track_name = track_name.strip()
                
                # Buscar artista - puede estar en el mismo contenedor padre
                artist = 'Desconocido'
                parent = link.find_parent(['div', 'tr'])
                if parent:
                    artist_links = parent.find_all('a', href=re.compile(r'/artist/'))
                    if artist_links:
                        artists_list = []
                        for a in artist_links:
                            artist_text = a.get_text(strip=True)
                            if artist_text and artist_text not in artists_list:
                                artists_list.append(artist_text)
                        if artists_list:
                            artist = ', '.join(artists_list)
                
                if track_name and track_name != 'Desconocido':
                    tracks.append({
                        'name': track_name,
                        'artist': artist,
                        'album': 'Desconocido',
                        'duration_ms': 0,
                        'spotify_url': f"https://open.spotify.com/track/{track_id}",
                        'spotify_id': track_id,
                        'preview_url': None
                    })
                    
                    # Mostrar progreso cada 100 canciones
                    if len(tracks) % 100 == 0:
                        print(f"   ✓ Extraídas {len(tracks)} canciones...")
                
            except Exception as e:
                continue
        
        print(f"   ✅ Total extraídas del DOM: {len(tracks)} canciones únicas")
        return tracks
