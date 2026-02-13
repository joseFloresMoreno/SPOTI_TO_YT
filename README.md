# 🎵 Convertidor de Playlist: Spotify → YouTube 🎬

Aplicación de terminal en Python para convertir playlists públicas de Spotify a YouTube de forma sencilla y sin necesidad de credenciales de Spotify.

## ✨ Características

- 🎵 **API de Spotify**: Usa Client Credentials (sin autorización de usuario) para obtener todas las canciones de playlists públicas
- 🎬 **Búsqueda inteligente**: Prioriza videoclips oficiales buscando términos como "M/V" (K-pop, J-pop), "official video", "music video"
- 🌏 **Optimizado para música asiática**: Detecta automáticamente M/V con o sin barra diagonal
- 🔍 **Búsqueda automática**: Busca cada canción en YouTube automáticamente con fallback si no encuentra versión oficial
- 📋 **Creación de playlist**: Crea la playlist directamente en tu cuenta de YouTube
- 🔄 **Actualización inteligente**: Detecta playlists existentes y solo agrega videos nuevos (sin duplicar)
- 💾 **Sistema de caché**: Guarda canciones y videos para evitar búsquedas repetidas
- 🎨 **Interfaz bonita**: Terminal con colores, tablas y barras de progreso usando Rich
- ⚡ **Simple y directo**: Sin capas intermedias, ejecución directa desde terminal

## 📋 Requisitos Previos

### 1. Python 3.8 o superior

Verifica tu versión:
```bash
python --version
```

### 2. Credenciales de Spotify API

Para obtener las canciones de playlists públicas necesitas credenciales de Spotify (Client ID y Secret):

#### Paso A: Crear aplicación en Spotify Developer Dashboard

1. Ve a [Spotify Developer Dashboard](https://developer.spotify.com/dashboard/)
2. Inicia sesión con tu cuenta de Spotify
3. Click en "Create app"
4. Completa el formulario:
   - **App name**: "Spotify to YouTube Converter" (o el nombre que quieras)
   - **App description**: "Convertir playlists de Spotify a YouTube"
   - **Redirect URI**: `http://localhost` (no se usa pero es requerido)
   - Acepta los términos de servicio
5. Click en "Save"
6. En la página de tu app, click en "Settings"
7. Copia tu **Client ID** y **Client Secret**

#### Paso B: Configurar variables de entorno

Crea un archivo `.env` en la raíz del proyecto con:

```env
SPOTIFY_CLIENT_ID=tu_client_id_aqui
SPOTIFY_CLIENT_SECRET=tu_client_secret_aqui
```

**Nota**: Estas credenciales usan "Client Credentials Flow" que NO requiere autorización del usuario, solo permiten acceder a datos públicos.

### 3. Credenciales de YouTube API

Para crear playlists en YouTube necesitas:

#### Paso A: Crear proyecto en Google Cloud Console

1. Ve a [Google Cloud Console](https://console.cloud.google.com/)
2. Crea un nuevo proyecto o selecciona uno existente
3. Ve a "APIs y servicios" → "Biblioteca"
4. Busca y habilita **YouTube Data API v3**

#### Paso B: Crear credenciales OAuth 2.0

1. Ve a "APIs y servicios" → "Credenciales"
2. Click en "+ CREAR CREDENCIALES" → "ID de cliente de OAuth"
3. Tipo de aplicación: **Aplicación de escritorio**
4. Dale un nombre (ej: "Spotify to YouTube Converter")
5. Descarga el archivo JSON y guárdalo como `client_secret.json` en la carpeta del proyecto

#### Paso C: Configurar pantalla de consentimiento

1. Ve a "Pantalla de consentimiento de OAuth"
2. Tipo de usuario: **Externo**
3. Completa la información básica (nombre de app, email de soporte)
4. En Alcances, agrega: `https://www.googleapis.com/auth/youtube`
5. Añade tu email como usuario de prueba

## 🚀 Instalación

### 1. Clonar o descargar el proyecto

```bash
cd SPOTI_TO_YT
```

### 2. Crear entorno virtual

```bash
python -m venv venv
```

### 3. Activar entorno virtual

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
venv\Scripts\activate.bat
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 4. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 5. Configurar credenciales

Coloca tu archivo `client_secret.json` (descargado de Google Cloud Console) en la raíz del proyecto.

## 📱 Uso

### Ejecutar la aplicación

```bash
python main.py
```

### Flujo de trabajo

La aplicación te guiará paso a paso:

#### **Paso 1: Obtener canciones de Spotify**
1. Ingresa la URL de la playlist pública de Spotify
   - Ejemplo: `https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M`
2. La aplicación extraerá todas las canciones (puede tardar si la playlist es grande)
3. Verás una tabla con las primeras canciones

#### **Paso 2: Buscar videos en YouTube**
1. Elige si quieres buscar todas las canciones o solo algunas
2. La aplicación buscará cada canción en YouTube
3. Verás una barra de progreso y los resultados

#### **Paso 3: Crear playlist en YouTube**
1. Ingresa el nombre de la playlist
2. Opcionalmente añade una descripción
3. Elige si quieres que sea privada o pública
4. Autoriza el acceso a tu cuenta de YouTube (se abrirá el navegador)
5. ¡Listo! La playlist se creará automáticamente
### 💾 Sistema de Caché

La aplicación guarda automáticamente los resultados para evitar búsquedas repetidas:

#### **Caché de Canciones de Spotify**
- Cuando obtienes canciones de una playlist, se guardan en `cache/{playlist_id}_tracks.json`
- Si ejecutas el programa de nuevo con la misma playlist, te preguntará si quieres usar los datos guardados
- Esto evita hacer llamadas innecesarias a la API de Spotify

#### **Caché de Videos de YouTube**
- Los resultados de búsqueda de YouTube también se guardan en `cache/{playlist_id}_videos.json`
- Si ya buscaste los videos, podrás reutilizarlos sin volver a buscar
- Útil si quieres crear múltiples playlists con las mismas canciones

#### **Ventajas del Caché**
- ⚡ **Más rápido**: No necesitas esperar las búsquedas de nuevo
- 💰 **Ahorra cuota de API**: Reduce el uso de las APIs de Spotify y YouTube
- 🔄 **Reutilizable**: Puedes crear varias playlists de YouTube con los mismos resultados

#### **Limpiar Caché**
- Si quieres hacer búsquedas frescas, simplemente elige "No" cuando te pregunte si usar el caché
- O elimina manualmente la carpeta `cache/` para limpiar todo

### 🎬 Búsqueda Inteligente de Videoclips

La aplicación utiliza un sistema de búsqueda en dos niveles para encontrar los mejores videos:

#### **Nivel 1: Búsqueda de Videoclips Oficiales**

Primero intenta encontrar el videoclip oficial usando estos términos **en orden de prioridad**:
1. `M/V` (prioritario para canciones asiáticas: K-pop, J-pop, C-pop)
2. `MV`
3. `official M/V`
4. `official MV`
5. `official video`
6. `official music video`
7. `music video`

Y verifica que el título contenga palabras clave como:
- "M/V" o "MV" (detecta con o sin barra)
- "official"
- "music video"
- "videoclip"

#### **Nivel 2: Búsqueda General**

Si no encuentra un videoclip oficial, realiza una búsqueda normal sin términos específicos y devuelve el primer resultado relevante.

#### **Ventajas**

- 🎯 **Mayor precisión**: Prioriza versiones oficiales sobre covers o versiones en vivo
- 🌏 **Optimizado para música asiática**: Prioriza el término "M/V" usado en K-pop, J-pop, C-pop
- ✅ **Mejor calidad**: Los videoclips oficiales suelen tener mejor audio y video
- 📺 **Experiencia completa**: Obtienes los videos musicales tal como los artistas los concibieron
- 🔄 **Fallback inteligente**: Si no existe videoclip oficial, encuentra la mejor alternativa

### Ejemplo de ejecución

```
╔═══════════════════════════════════════════════════════╗
║                                                       ║
║        🎵  Spotify → YouTube Converter  🎬            ║
║                                                       ║
║     Convierte playlists de Spotify a YouTube         ║
║                                                       ║
╚═══════════════════════════════════════════════════════╝

PASO 1: Obtener canciones de Spotify

Ingresa la URL de la playlist de Spotify: https://open.spotify.com/playlist/...
✓ ID de playlist: 37i9dQZF1DXcBWIGoYBM5M

🚀 Iniciando navegador para cargar playlist...
📡 Cargando: https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M
✓ Cargadas 100 canciones...
✓ Cargadas 200 canciones...
...
✅ Se obtuvieron 250 canciones

┌─────────────────────────────────────────┐
│        Primeras 10 canciones           │
├───┬──────────────┬─────────────────────┤
│ # │ Canción      │ Artista             │
├───┼──────────────┼─────────────────────┤
│ 1 │ Song Name    │ Artist Name         │
...
└───┴──────────────┴─────────────────────┘

¿Continuar con la búsqueda en YouTube? [Y/n]: y

PASO 2: Buscar videos en YouTube

Buscando videos... ━━━━━━━━━━━━━━━━━ 100% 250/250

✅ Se encontraron 245 videos de 250 canciones
```

## 🛠️ Estructura del Proyecto

```
SPOTI_TO_YT/
├── main.py                 # Aplicación principal de terminal
├── spotify_service.py      # Servicio para extraer datos de Spotify
├── youtube_service.py      # Servicio para YouTube API
├── cache_manager.py        # Gestor de caché para evitar búsquedas repetidas
├── requirements.txt        # Dependencias del proyecto
├── .env                    # Variables de entorno (opcional)
├── client_secret.json      # Credenciales de YouTube (NO INCLUIR EN GIT)
├── cache/                  # Directorio de caché (generado automáticamente)
│   ├── {playlist_id}_tracks.json   # Canciones guardadas
│   └── {playlist_id}_videos.json   # Videos guardados
└── README.md              # Este archivo
```

## 🔧 Dependencias Principales

- **requests**: Llamadas HTTP a las APIs de Spotify y YouTube
- **beautifulsoup4**: Parsing de HTML (para datos OEmbed de Spotify)
- **google-api-python-client**: Interacción con YouTube API
- **google-auth-oauthlib**: Autenticación OAuth 2.0
- **rich**: Interfaz de terminal bonita con colores y tablas
- **python-dotenv**: Manejo de variables de entorno

## ⚠️ Consideraciones

### Límites de APIs

**Spotify API:**
- Client Credentials Flow tiene límite de rate (máximo de solicitudes por segundo)
- No hay cuota diaria, pero puede haber throttling temporal
- Solo accede a datos públicos de playlists

**YouTube API:**
- YouTube API tiene cuotas diarias (10,000 unidades por día por defecto)
- Crear una playlist consume unidades según el número de videos
- Si excedes la cuota, deberás esperar al siguiente día

### Búsqueda de canciones
- No todas las canciones de Spotify tienen videoclip oficial en YouTube
- La aplicación prioriza videoclips oficiales, pero si no existen busca alternativas (versiones en vivo, covers, lyric videos)
- La búsqueda inteligente verifica términos como "official video", "music video", "M/V" en los títulos
- Gracias al sistema de caché, puedes revisar los resultados y ajustar manualmente si es necesario

## 🐛 Solución de Problemas

### Error: "No se pudo obtener token de acceso"
- Verifica que hayas configurado `SPOTIFY_CLIENT_ID` y `SPOTIFY_CLIENT_SECRET` en el archivo `.env`
- Verifica que las credenciales sean correctas copiándolas de nuevo desde Spotify Developer Dashboard
- Asegúrate de que el archivo `.env` esté en la raíz del proyecto

### Error: "Error al obtener playlist: 404"
- Verifica que la URL de Spotify sea correcta
- Asegúrate de que la playlist sea pública (las privadas no son accesibles sin OAuth del usuario)

### Error: "YouTube API quota exceeded"
- Has excedido la cuota diaria de YouTube API
- Espera 24 horas o solicita aumento de cuota en Google Cloud Console

### Error de autorización de YouTube
- Verifica que `client_secret.json` esté en la carpeta correcta
- Asegúrate de haber habilitado YouTube Data API v3
- Verifica que tu email esté en la lista de usuarios de prueba

## 📝 Notas

- La primera vez que ejecutes la aplicación, se abrirá el navegador para autorizar YouTube
- Las credenciales se guardan en `token.pickle` para futuros usos
- No compartas tu `client_secret.json` ni `token.pickle`

## 🎯 Casos de Uso

- Migrar tus playlists de Spotify a YouTube
- Crear playlists de videos musicales en YouTube basadas en tus gustos de Spotify
- Compartir playlists con personas que prefieren YouTube

## 📄 Licencia

Proyecto de código abierto para uso personal y educativo.

---

**Desarrollado con ❤️ usando Python y Rich**
