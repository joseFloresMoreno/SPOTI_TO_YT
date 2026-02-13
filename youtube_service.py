from googleapiclient.discovery import build
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import os.path
import pickle


class YouTubeService:
    """Servicio para interactuar con la API de YouTube"""
    
    def __init__(self, api_key=None):
        """
        Inicializar el servicio de YouTube
        
        Args:
            api_key: API Key de YouTube (opcional, para búsquedas)
        """
        self.api_key = api_key
        self.credentials = None
        self.youtube = None
        
        # Cargar credenciales guardadas si existen
        self._load_credentials()
    
    def _load_credentials(self):
        """Cargar credenciales OAuth guardadas"""
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                self.credentials = pickle.load(token)
        
        # Si hay credenciales válidas, crear el cliente
        if self.credentials and self.credentials.valid:
            self.youtube = build('youtube', 'v3', credentials=self.credentials)
    
    def _authorize_oauth(self):
        """
        Solicitar autorización OAuth del usuario
        Abre el navegador para que el usuario autorice la aplicación
        Usa localhost como redirect_uri
        """
        if not os.path.exists('client_secret.json'):
            raise ValueError(
                "❌ No se encontró client_secret.json\n"
                "Descargalo desde Google Cloud Console y colócalo en la carpeta del proyecto"
            )
        
        try:
            import webbrowser
            import json
            import threading
            from http.server import HTTPServer, BaseHTTPRequestHandler
            from urllib.parse import urlparse, parse_qs
            from rich.console import Console
            
            console = Console()
            
            # Variables para capturar el código
            auth_code_holder = {'code': None, 'error': None}
            
            class OAuthCallbackHandler(BaseHTTPRequestHandler):
                def do_GET(self):
                    # Parsear la URL
                    parsed_url = urlparse(self.path)
                    query_params = parse_qs(parsed_url.query)
                    
                    # Capturar el código o error
                    if 'code' in query_params:
                        auth_code_holder['code'] = query_params['code'][0]
                        self.send_response(200)
                        self.send_header('Content-type', 'text/html; charset=utf-8')
                        self.end_headers()
                        self.wfile.write(
                            """
                            <html>
                            <head><title>Autorización completada</title></head>
                            <body style="font-family: Arial; text-align: center; padding: 50px;">
                                <h1>✅ Autorización exitosa</h1>
                                <p>Puedes cerrar esta ventana y volver a la terminal.</p>
                            </body>
                            </html>
                            """.encode()
                        )
                    else:
                        auth_code_holder['error'] = query_params.get('error', ['Unknown error'])[0]
                        self.send_response(400)
                        self.send_header('Content-type', 'text/html; charset=utf-8')
                        self.end_headers()
                        self.wfile.write(
                            f"""
                            <html>
                            <head><title>Error de autorización</title></head>
                            <body style="font-family: Arial; text-align: center; padding: 50px;">
                                <h1>❌ Error de autorización</h1>
                                <p>{auth_code_holder['error']}</p>
                            </body>
                            </html>
                            """.encode()
                        )
                
                def log_message(self, format, *args):
                    # Silenciar logs del servidor
                    pass
            
            # Cargar configuración del cliente
            with open('client_secret.json') as f:
                client_config = json.load(f)
            
            client_id = client_config['installed']['client_id']
            client_secret = client_config['installed']['client_secret']
            auth_uri = client_config['installed']['auth_uri']
            token_uri = client_config['installed']['token_uri']
            
            # Configurar servidor local
            port = 8080
            redirect_uri = f'http://localhost:{port}'
            
            # Construir URL de autorización
            scope = 'https://www.googleapis.com/auth/youtube.force-ssl'
            
            auth_url = (
                f"{auth_uri}?"
                f"client_id={client_id}&"
                f"redirect_uri={redirect_uri}&"
                f"response_type=code&"
                f"scope={scope}&"
                f"access_type=offline&"
                f"prompt=consent"
            )
            
            # Iniciar servidor en thread
            server = HTTPServer(('localhost', port), OAuthCallbackHandler)
            server_thread = threading.Thread(target=server.handle_request, daemon=True)
            server_thread.start()
            
            # Abrir navegador
            console.print("[cyan]🔐 Abriendo navegador para autorización...[/cyan]\n")
            webbrowser.open(auth_url)
            
            # Esperar a que el usuario complete la autorización (máximo 2 minutos)
            console.print("[yellow]Esperando autorización...[/yellow]\n")
            server_thread.join(timeout=120)
            
            if auth_code_holder['error']:
                raise ValueError(f"Error de autorización: {auth_code_holder['error']}")
            
            if not auth_code_holder['code']:
                raise ValueError("Timeout: No se recibió el código de autorización")
            
            auth_code = auth_code_holder['code']
            console.print("[green]✅ Código recibido[/green]\n")
            
            # Intercambiar código por token
            import requests
            
            token_response = requests.post(
                token_uri,
                data={
                    'code': auth_code,
                    'client_id': client_id,
                    'client_secret': client_secret,
                    'redirect_uri': redirect_uri,
                    'grant_type': 'authorization_code'
                },
                timeout=10
            )
            
            if token_response.status_code != 200:
                raise ValueError(f"Error obteniendo token: {token_response.text}")
            
            token_data = token_response.json()
            
            # Crear credenciales desde el token
            self.credentials = Credentials(
                token=token_data['access_token'],
                refresh_token=token_data.get('refresh_token'),
                token_uri=token_uri,
                client_id=client_id,
                client_secret=client_secret,
                scopes=[scope]
            )
            
            self._save_credentials()
            self.youtube = build('youtube', 'v3', credentials=self.credentials)
            console.print("[green]✅ Autorización completada exitosamente[/green]\n")
            
        except Exception as e:
            raise ValueError(f"Error durante autorización OAuth: {str(e)}")
    
    def _save_credentials(self):
        """Guardar credenciales OAuth"""
        with open('token.pickle', 'wb') as token:
            pickle.dump(self.credentials, token)
    
    def get_authorization_url(self):
        """
        Obtener URL para autorización OAuth
        Requiere client_secret.json en el directorio raíz
        """
        flow = Flow.from_client_secrets_file(
            'client_secret.json',
            scopes=['https://www.googleapis.com/auth/youtube.force-ssl'],
            redirect_uri='http://localhost:5000/oauth2callback'
        )
        
        auth_url, _ = flow.authorization_url(prompt='consent')
        return auth_url
    
    def handle_oauth_callback(self, authorization_code):
        """
        Manejar el callback de OAuth y guardar credenciales
        
        Args:
            authorization_code: Código de autorización de Google
        """
        flow = Flow.from_client_secrets_file(
            'client_secret.json',
            scopes=['https://www.googleapis.com/auth/youtube.force-ssl'],
            redirect_uri='http://localhost:5000/oauth2callback'
        )
        
        flow.fetch_token(code=authorization_code)
        self.credentials = flow.credentials
        self._save_credentials()
        self.youtube = build('youtube', 'v3', credentials=self.credentials)
    
    def search_video(self, query, max_results=1):
        """
        Buscar un video en YouTube
        Prioriza videoclips oficiales usando términos como "M/V", "official video", "music video", etc.
        Si no encuentra, busca sin esos términos.
        
        Args:
            query: Término de búsqueda
            max_results: Número máximo de resultados
            
        Returns:
            dict: Información del video o None si no se encuentra
        """
        # Términos para priorizar videoclips oficiales
        # M/V primero para canciones asiáticas (K-pop, J-pop, C-pop, etc.)
        official_terms = [
            'M/V',
            'MV',
            'official M/V',
            'official MV',
            'official video',
            'official music video',
            'music video'
        ]
        
        # Si tenemos API key, usar el método oficial
        if self.api_key:
            try:
                youtube_search = build('youtube', 'v3', developerKey=self.api_key)
                
                # Intentar primero con términos oficiales
                for term in official_terms:
                    search_response = youtube_search.search().list(
                        q=f"{query} {term}",
                        part='id,snippet',
                        maxResults=max_results,
                        type='video',
                        videoCategoryId='10'  # Música
                    ).execute()
                    
                    if search_response['items']:
                        video = search_response['items'][0]
                        # Verificar que el título contenga términos relacionados a video oficial
                        title_lower = video['snippet']['title'].lower()
                        # Buscar M/V con o sin barra
                        if (any(keyword in title_lower for keyword in ['official', 'music video', 'videoclip']) or
                            'm/v' in title_lower or 'mv' in title_lower.split()):
                            return {
                                'video_id': video['id']['videoId'],
                                'title': video['snippet']['title'],
                                'channel': video['snippet']['channelTitle'],
                                'thumbnail': video['snippet']['thumbnails']['high']['url'],
                                'url': f"https://www.youtube.com/watch?v={video['id']['videoId']}"
                            }
                
                # Si no encontró con términos oficiales, buscar normal
                search_response = youtube_search.search().list(
                    q=query,
                    part='id,snippet',
                    maxResults=max_results,
                    type='video',
                    videoCategoryId='10'
                ).execute()
                
                if search_response['items']:
                    video = search_response['items'][0]
                    return {
                        'video_id': video['id']['videoId'],
                        'title': video['snippet']['title'],
                        'channel': video['snippet']['channelTitle'],
                        'thumbnail': video['snippet']['thumbnails']['high']['url'],
                        'url': f"https://www.youtube.com/watch?v={video['id']['videoId']}"
                    }
            except Exception as e:
                pass  # Fallback a búsqueda alternativa
        
        # Búsqueda alternativa sin API key (usando web scraping)
        return self._search_video_fallback(query)
    
    def _search_video_fallback(self, query):
        """
        Búsqueda alternativa de videos sin usar API key
        Usa requests para obtener datos del navegador de YouTube
        Prioriza videoclips oficiales, especialmente M/V para canciones asiáticas
        """
        import re
        import requests
        import json
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        # Términos para priorizar videoclips oficiales
        # M/V primero para K-pop, J-pop, C-pop, etc.
        official_terms = [
            'M/V',
            'MV',
            'official M/V',
            'official MV',
            'official video',
            'official music video',
            'music video'
        ]
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            
            # Configurar reintentos y timeout
            session = requests.Session()
            retry = Retry(total=2, backoff_factor=0.5)
            adapter = HTTPAdapter(max_retries=retry)
            session.mount('http://', adapter)
            session.mount('https://', adapter)
            
            search_url = "https://www.youtube.com/results"
            
            # Intentar primero con términos oficiales
            for term in official_terms:
                try:
                    params = {'search_query': f"{query} {term}"}
                    response = session.get(
                        search_url,
                        params=params,
                        headers=headers,
                        timeout=5
                    )
                    
                    if response.status_code == 200:
                        # Buscar todos los videoIds y títulos
                        video_matches = re.finditer(
                            r'"videoId":"([a-zA-Z0-9_-]{11})".*?"title":\{"runs":\[\{"text":"([^"]+)"',
                            response.text
                        )
                        
                        for match in video_matches:
                            video_id = match.group(1)
                            title = match.group(2)
                            title_lower = title.lower()
                            
                            # Verificar que el título contenga términos de video oficial
                            # Priorizar M/V (con o sin barra) para canciones asiáticas
                            if (any(keyword in title_lower for keyword in ['official', 'music video', 'videoclip']) or
                                'm/v' in title_lower or 'mv' in title_lower.split()):
                                return {
                                    'video_id': video_id,
                                    'title': title,
                                    'channel': 'YouTube',
                                    'url': f"https://www.youtube.com/watch?v={video_id}"
                                }
                except:
                    continue
            
            # Si no encontró con términos oficiales, buscar normal
            params = {'search_query': query}
            response = session.get(
                search_url, 
                params=params, 
                headers=headers, 
                timeout=5
            )
            
            if response.status_code != 200:
                return None
            
            # Buscar videoId con regex
            match = re.search(r'"videoId":"([a-zA-Z0-9_-]{11})"', response.text)
            
            if match:
                video_id = match.group(1)
                
                # Intentar extraer el título también
                title_match = re.search(
                    rf'"videoId":"{video_id}".*?"title":\{{"runs":\[\{{"text":"([^"]+)"',
                    response.text
                )
                title = title_match.group(1) if title_match else query[:100]
                
                return {
                    'video_id': video_id,
                    'title': title,
                    'channel': 'YouTube',
                    'url': f"https://www.youtube.com/watch?v={video_id}"
                }
            
            return None
            
        except requests.exceptions.Timeout:
            # Timeout - pero no es error fatal
            return None
        except requests.exceptions.ConnectionError:
            # Error de conexión - pero no es error fatal
            return None
        except Exception as e:
            # Cualquier otro error
            return None
    
    def find_playlist_by_title(self, title):
        """
        Buscar una playlist por título exacto
        
        Args:
            title: Título de la playlist a buscar
            
        Returns:
            dict: Información de la playlist o None si no existe
        """
        if not self.youtube:
            return None
        
        try:
            # Obtener playlists del usuario (hasta 50)
            playlists_response = self.youtube.playlists().list(
                part='snippet,id',
                mine=True,
                maxResults=50
            ).execute()
            
            # Buscar por título exacto
            for playlist in playlists_response.get('items', []):
                if playlist['snippet']['title'] == title:
                    return {
                        'id': playlist['id'],
                        'title': playlist['snippet']['title'],
                        'description': playlist['snippet'].get('description', ''),
                        'url': f"https://www.youtube.com/playlist?list={playlist['id']}"
                    }
            
            return None
        except Exception as e:
            return None
    
    def get_playlist_video_ids(self, playlist_id):
        """
        Obtener todos los IDs de videos de una playlist
        
        Args:
            playlist_id: ID de la playlist
            
        Returns:
            set: Conjunto de video IDs en la playlist
        """
        if not self.youtube:
            return set()
        
        video_ids = set()
        next_page_token = None
        
        try:
            while True:
                # Obtener items de la playlist
                playlist_items = self.youtube.playlistItems().list(
                    part='contentDetails',
                    playlistId=playlist_id,
                    maxResults=50,
                    pageToken=next_page_token
                ).execute()
                
                # Extraer video IDs
                for item in playlist_items.get('items', []):
                    video_id = item['contentDetails']['videoId']
                    video_ids.add(video_id)
                
                # Verificar si hay más páginas
                next_page_token = playlist_items.get('nextPageToken')
                if not next_page_token:
                    break
            
            return video_ids
        except Exception as e:
            return video_ids
    
    def create_playlist(self, title, description='', video_ids=None, privacy_status='public'):
        """
        Crear o actualizar una playlist en YouTube
        Si la playlist ya existe, agrega solo los videos nuevos
        
        Args:
            title: Título de la playlist
            description: Descripción de la playlist
            video_ids: Lista de IDs de videos a agregar
            privacy_status: 'public' o 'private'
            
        Returns:
            dict: {'url': URL, 'playlist_id': ID, 'added': agregados, 'failed': fallados, 
                   'skipped': omitidos, 'existed': si ya existía, 'failed_videos': detalles}
        """
        if not self.youtube:
            raise ValueError("Se requiere autenticación OAuth para crear playlists")
        
        if video_ids is None:
            video_ids = []
        
        # Buscar si ya existe una playlist con ese título
        existing_playlist = self.find_playlist_by_title(title)
        
        if existing_playlist:
            # La playlist ya existe
            playlist_id = existing_playlist['id']
            playlist_existed = True
            
            # Obtener videos que ya tiene
            existing_video_ids = self.get_playlist_video_ids(playlist_id)
            
            # Filtrar para agregar solo los nuevos
            new_video_ids = [vid for vid in video_ids if vid not in existing_video_ids]
            skipped_count = len(video_ids) - len(new_video_ids)
            
            # Usar los nuevos para agregar
            videos_to_add = new_video_ids
        else:
            # Crear nueva playlist
            playlist_response = self.youtube.playlists().insert(
                part='snippet,status',
                body={
                    'snippet': {
                        'title': title,
                        'description': description
                    },
                    'status': {
                        'privacyStatus': privacy_status
                    }
                }
            ).execute()
            
            playlist_id = playlist_response['id']
            playlist_existed = False
            videos_to_add = video_ids
            skipped_count = 0
        
        # Agregar videos a la playlist con contador
        added_count = 0
        failed_count = 0
        failed_videos = []
        
        for i, video_id in enumerate(videos_to_add):
            try:
                self.youtube.playlistItems().insert(
                    part='snippet',
                    body={
                        'snippet': {
                            'playlistId': playlist_id,
                            'resourceId': {
                                'kind': 'youtube#video',
                                'videoId': video_id
                            }
                        }
                    }
                ).execute()
                added_count += 1
            except Exception as e:
                failed_count += 1
                failed_videos.append({'video_id': video_id, 'error': str(e)})
        
        return {
            'url': f"https://www.youtube.com/playlist?list={playlist_id}",
            'playlist_id': playlist_id,
            'added': added_count,
            'failed': failed_count,
            'skipped': skipped_count,
            'existed': playlist_existed,
            'failed_videos': failed_videos
        }
