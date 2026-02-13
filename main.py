#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Convertidor de Playlist de Spotify a YouTube
Aplicación de terminal para convertir playlists públicas de Spotify a YouTube
"""

import os
import re
import time
from datetime import datetime
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich import box
from rich.text import Text

from spotify_service import SpotifyService
from youtube_service import YouTubeService
from cache_manager import CacheManager

# Cargar variables de entorno
load_dotenv()

console = Console()


def print_banner():
    """Mostrar banner de bienvenida"""
    banner = """
[bold magenta]╔═══════════════════════════════════════════════════════╗
║                                                       ║
║        🎵  Spotify → YouTube Converter  🎬            ║
║                                                       ║
║     Convierte playlists de Spotify a YouTube         ║
║                                                       ║
╚═══════════════════════════════════════════════════════╝[/bold magenta]
"""
    console.print(banner)


def extract_playlist_id(url):
    """Extraer el ID de la playlist desde una URL de Spotify"""
    patterns = [
        r'open\.spotify\.com/playlist/([a-zA-Z0-9]+)',
        r'spotify:playlist:([a-zA-Z0-9]+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None


def get_spotify_tracks():
    """Paso 1: Obtener canciones de Spotify"""
    console.print("\n[bold cyan]PASO 1: Obtener canciones de Spotify[/bold cyan]\n")
    
    # Solicitar URL de playlist
    playlist_url = Prompt.ask("[yellow]Ingresa la URL de la playlist de Spotify[/yellow]")
    
    # Extraer ID
    playlist_id = extract_playlist_id(playlist_url)
    
    if not playlist_id:
        console.print("[red]❌ URL inválida. Debe ser una URL de playlist de Spotify.[/red]")
        return None, None
    
    console.print(f"[green]✓[/green] ID de playlist: [cyan]{playlist_id}[/cyan]\n")
    
    # Verificar si existe caché
    cache = CacheManager()
    cached_data = cache.load_tracks(playlist_id)
    
    if cached_data:
        cached_time = datetime.fromisoformat(cached_data['timestamp'])
        console.print(f"[yellow]💾 Se encontró caché de esta playlist[/yellow]")
        console.print(f"[dim]   Guardado: {cached_time.strftime('%Y-%m-%d %H:%M:%S')}[/dim]")
        console.print(f"[dim]   Canciones: {cached_data['count']}[/dim]\n")
        
        use_cache = Confirm.ask("¿Usar datos guardados?", default=True)
        
        if use_cache:
            console.print(f"\n[bold green]✅ Se cargaron {len(cached_data['tracks'])} canciones desde caché[/bold green]\n")
            tracks = cached_data['tracks']
            
            # Mostrar tabla con las primeras 10 canciones
            table = Table(title="Primeras 10 canciones", box=box.ROUNDED)
            table.add_column("#", style="cyan", width=4)
            table.add_column("Canción", style="magenta", no_wrap=False)
            table.add_column("Artista", style="green", no_wrap=False)
            
            for i, track in enumerate(tracks[:10], 1):
                table.add_row(
                    str(i),
                    track['name'][:50] + "..." if len(track['name']) > 50 else track['name'],
                    track['artist'][:40] + "..." if len(track['artist']) > 40 else track['artist']
                )
            
            console.print(table)
            
            if len(tracks) > 10:
                console.print(f"\n[dim]... y {len(tracks) - 10} canciones más[/dim]\n")
            
            return tracks, playlist_id
    
    # Inicializar servicio de Spotify
    spotify = SpotifyService()
    
    try:
        with console.status("[bold green]Cargando playlist de Spotify...", spinner="dots"):
            tracks = spotify.get_playlist_tracks(playlist_id)
        
        if not tracks:
            console.print("[red]❌ No se encontraron canciones en la playlist.[/red]")
            return None, None
        
        # Guardar en caché
        cache.save_tracks(playlist_id, tracks)
        console.print(f"[dim]💾 Canciones guardadas en caché[/dim]")
        
        console.print(f"\n[bold green]✅ Se obtuvieron {len(tracks)} canciones[/bold green]\n")
        
        # Mostrar tabla con las primeras 10 canciones
        table = Table(title="Primeras 10 canciones", box=box.ROUNDED)
        table.add_column("#", style="cyan", width=4)
        table.add_column("Canción", style="magenta", no_wrap=False)
        table.add_column("Artista", style="green", no_wrap=False)
        
        for i, track in enumerate(tracks[:10], 1):
            table.add_row(
                str(i),
                track['name'][:50] + "..." if len(track['name']) > 50 else track['name'],
                track['artist'][:40] + "..." if len(track['artist']) > 40 else track['artist']
            )
        
        console.print(table)
        
        if len(tracks) > 10:
            console.print(f"\n[dim]... y {len(tracks) - 10} canciones más[/dim]\n")
        
        return tracks, playlist_id
        
    except Exception as e:
        console.print(f"[red]❌ Error al obtener playlist: {str(e)}[/red]")
        return None, None


def search_youtube_videos(tracks, playlist_id):
    """Paso 2: Buscar videos en YouTube"""
    console.print("\n[bold cyan]PASO 2: Buscar videos en YouTube[/bold cyan]\n")
    
    if not tracks:
        console.print("[red]❌ No hay canciones para buscar.[/red]")
        return None
    
    # Verificar si existe caché de videos
    cache = CacheManager()
    cached_videos = cache.load_videos(playlist_id)
    
    if cached_videos:
        cached_time = datetime.fromisoformat(cached_videos['timestamp'])
        console.print(f"[yellow]💾 Se encontró caché de videos para esta playlist[/yellow]")
        console.print(f"[dim]   Guardado: {cached_time.strftime('%Y-%m-%d %H:%M:%S')}[/dim]")
        console.print(f"[dim]   Videos: {cached_videos['count']}[/dim]\n")
        
        use_cache = Confirm.ask("¿Usar videos guardados?", default=True)
        
        if use_cache:
            console.print(f"\n[bold green]✅ Se cargaron {len(cached_videos['results'])} videos desde caché[/bold green]\n")
            results = cached_videos['results']
            
            # Mostrar tabla
            if results:
                table = Table(title="Videos encontrados (primeros 10)", box=box.ROUNDED)
                table.add_column("#", style="cyan", width=4)
                table.add_column("Canción Original", style="magenta", no_wrap=False)
                table.add_column("Video YouTube", style="green", no_wrap=False)
                
                for i, result in enumerate(results[:10], 1):
                    original = f"{result['track']['name']} - {result['track']['artist']}"
                    table.add_row(
                        str(i),
                        original[:50] + "..." if len(original) > 50 else original,
                        result['video_title'][:50] + "..." if len(result['video_title']) > 50 else result['video_title']
                    )
                
                console.print(table)
                
                if len(results) > 10:
                    console.print(f"\n[dim]... y {len(results) - 10} videos más[/dim]\n")
            
            return results if results else None
    
    # Preguntar si quiere buscar todos o solo algunos
    search_all = Confirm.ask(
        f"¿Buscar videos para todas las {len(tracks)} canciones?",
        default=True
    )
    
    if not search_all:
        max_tracks = int(Prompt.ask(
            "¿Cuántas canciones quieres buscar?",
            default=str(min(50, len(tracks)))
        ))
        tracks = tracks[:max_tracks]
    
    # Inicializar servicio de YouTube (sin api_key, ya que usaremos búsqueda simple)
    youtube = YouTubeService()
    
    results = []
    failed = 0
    
    # Buscar con barra de progreso
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        
        task = progress.add_task(
            "[cyan]Buscando videos...",
            total=len(tracks)
        )
        
        for i, track in enumerate(tracks, 1):
            query = f"{track['name']} {track['artist']}"
            
            try:
                video = youtube.search_video(query)
                
                if video:
                    results.append({
                        'track': track,
                        'video_id': video['video_id'],
                        'video_title': video['title'],
                        'video_url': f"https://www.youtube.com/watch?v={video['video_id']}"
                    })
                else:
                    failed += 1
                
            except Exception as e:
                failed += 1
            
            # Pequeño delay para no saturar a YouTube
            if i < len(tracks):
                time.sleep(0.2)
            
            # Actualizar barra de progreso
            progress.update(
                task,
                advance=1,
                description=f"[cyan]Buscando videos... ({i}/{len(tracks)}) - {len(results)} encontrados"
            )
    
    # Guardar en caché
    if results:
        cache.save_videos(playlist_id, results)
        console.print(f"[dim]💾 Videos guardados en caché[/dim]")
    
    console.print(f"\n[bold green]✅ Se encontraron {len(results)} videos de {len(tracks)} canciones[/bold green]")
    if failed > 0:
        console.print(f"[yellow]⚠️  {failed} canciones no encontraron video en YouTube[/yellow]")
    console.print()
    
    # Mostrar resultados
    if results:
        table = Table(title="Videos encontrados (primeros 10)", box=box.ROUNDED)
        table.add_column("#", style="cyan", width=4)
        table.add_column("Canción Original", style="magenta", no_wrap=False)
        table.add_column("Video YouTube", style="green", no_wrap=False)
        
        for i, result in enumerate(results[:10], 1):
            original = f"{result['track']['name']} - {result['track']['artist']}"
            table.add_row(
                str(i),
                original[:50] + "..." if len(original) > 50 else original,
                result['video_title'][:50] + "..." if len(result['video_title']) > 50 else result['video_title']
            )
        
        console.print(table)
        
        if len(results) > 10:
            console.print(f"\n[dim]... y {len(results) - 10} videos más[/dim]\n")
    
    return results if results else None


def create_youtube_playlist(results, youtube):
    """Paso 3: Crear playlist en YouTube"""
    console.print("\n[bold cyan]PASO 3: Crear playlist en YouTube[/bold cyan]\n")
    
    if not results:
        console.print("[red]❌ No hay videos para crear la playlist.[/red]")
        return False
    
    # Solicitar nombre y descripción de la playlist
    playlist_name = Prompt.ask(
        "[yellow]Nombre de la playlist de YouTube[/yellow]",
        default="Playlist desde Spotify"
    )
    
    playlist_description = Prompt.ask(
        "[yellow]Descripción (opcional)[/yellow]",
        default=f"Playlist convertida desde Spotify con {len(results)} videos"
    )
    
    # Preguntar si la playlist será privada
    is_private = Confirm.ask("¿Playlist privada?", default=False)
    privacy_status = "private" if is_private else "public"
    
    try:
        # Extraer solo los IDs de video
        video_ids = [result['video_id'] for result in results]
        
        console.print(f"\n[cyan]Creando playlist y agregando {len(video_ids)} videos...[/cyan]")
        
        # Crear playlist con barra de progreso
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("[green]Agregando videos a la playlist...", total=None)
            
            playlist_result = youtube.create_playlist(
                title=playlist_name,
                description=playlist_description,
                video_ids=video_ids,
                privacy_status=privacy_status
            )
        
        # Mostrar resultado detallado
        if playlist_result['existed']:
            panel_content = f"[bold yellow]🔄 ¡Playlist actualizada exitosamente![/bold yellow]\n\n"
            panel_content += f"[cyan]Nombre:[/cyan] {playlist_name}\n"
            panel_content += f"[dim]ℹ️  La playlist ya existía, se actualizó con videos nuevos[/dim]\n\n"
        else:
            panel_content = f"[bold green]✅ ¡Playlist creada exitosamente![/bold green]\n\n"
            panel_content += f"[cyan]Nombre:[/cyan] {playlist_name}\n"
        
        # Estadísticas
        panel_content += f"[cyan]Videos nuevos agregados:[/cyan] {playlist_result['added']}\n"
        
        if playlist_result['skipped'] > 0:
            panel_content += f"[yellow]Videos omitidos (ya existían):[/yellow] {playlist_result['skipped']}\n"
        
        if playlist_result['failed'] > 0:
            panel_content += f"[red]Videos fallidos:[/red] {playlist_result['failed']}\n"
        
        panel_content += f"\n[cyan]Total en la playlist:[/cyan] {playlist_result['added'] + playlist_result['skipped']}\n"
        panel_content += f"\n[cyan]URL:[/cyan] [link={playlist_result['url']}]{playlist_result['url']}[/link]"
        
        border_color = "yellow" if playlist_result['existed'] else "green"
        panel = Panel(
            panel_content,
            title="[bold magenta]Playlist de YouTube[/bold magenta]",
            border_style=border_color
        )
        console.print(panel)
        
        # Mostrar detalles de videos fallidos si hay
        if playlist_result['failed'] > 0 and len(playlist_result['failed_videos']) > 0:
            console.print("\n[yellow]⚠️  Algunos videos no se pudieron agregar:[/yellow]")
            for i, failed in enumerate(playlist_result['failed_videos'][:5], 1):
                console.print(f"   {i}. Video ID: {failed['video_id']}")
                console.print(f"      [dim]Error: {failed['error'][:80]}...[/dim]")
            
            if len(playlist_result['failed_videos']) > 5:
                console.print(f"   [dim]... y {len(playlist_result['failed_videos']) - 5} más[/dim]")
        
        return True
        
    except Exception as e:
        error_str = str(e)
        
        # Detectar error de cuota excedida
        if 'quota' in error_str.lower() or '403' in error_str:
            console.print("\n[bold red]❌ Error: Cuota de YouTube API excedida[/bold red]\n")
            
            panel_content = """[yellow]Has alcanzado el límite diario de la YouTube Data API.[/yellow]

[cyan]📊 Información:[/cyan]
  • Límite: 10,000 unidades/día
  • Crear playlist: ~50 unidades
  • Agregar video: ~50 unidades cada uno
  • Buscar video: ~100 unidades cada uno

[green]🛠️ Soluciones:[/green]

[bold]1. Esperar 24 horas[/bold]
   La cuota se renueva automáticamente a medianoche (hora del Pacífico)

[bold]2. Solicitar aumento de cuota[/bold]
   • Ve a [link=https://console.cloud.google.com/]Google Cloud Console[/link]
   • Selecciona tu proyecto
   • Ve a "APIs y servicios" → "Cuotas"
   • Busca "YouTube Data API v3"
   • Solicita aumento (generalmente aprueban hasta 1,000,000)

[bold]3. Usar otra cuenta de Google[/bold]
   • Crea otro proyecto en Google Cloud con otra cuenta
   • Descarga nuevo client_secret.json
   • Elimina token.pickle para re-autenticarte

[bold cyan]💾 Tus datos están guardados:[/bold cyan]
   • Canciones de Spotify: En caché
   • Videos encontrados: En caché
   • Puedes crear la playlist mañana sin buscar de nuevo
"""
            
            panel = Panel(
                panel_content,
                title="[bold yellow]⚠️  Cuota de YouTube Excedida[/bold yellow]",
                border_style="yellow",
                padding=(1, 2)
            )
            console.print(panel)
            
            console.print(f"\n[dim]Detalles técnicos: {error_str[:150]}...[/dim]\n")
        else:
            console.print(f"\n[red]❌ Error al crear playlist: {str(e)}[/red]")
        return False


def main():
    """Función principal"""
    try:
        print_banner()
        
        # Paso 1: Obtener canciones de Spotify
        tracks, playlist_id = get_spotify_tracks()
        if not tracks:
            return
        
        # Preguntar si quiere continuar
        if not Confirm.ask("\n¿Continuar con la búsqueda en YouTube?", default=True):
            console.print("[yellow]Proceso cancelado.[/yellow]")
            return
        
        # Paso 2: Buscar videos en YouTube
        results = search_youtube_videos(tracks, playlist_id)
        if not results:
            console.print("[yellow]No se encontraron videos. Proceso terminado.[/yellow]")
            return
        
        # Paso 3: Preguntar si quiere crear playlist en YouTube
        console.print("\n[bold cyan]CREAR PLAYLIST EN YOUTUBE[/bold cyan]\n")
        
        should_create = Confirm.ask(
            "¿Deseas crear una playlist en YouTube con estos videos?",
            default=True
        )
        
        if not should_create:
            console.print("\n[bold yellow]📌 Resumen:[/bold yellow]")
            console.print(f"   🎵 Canciones obtenidas de Spotify: [cyan]{len(tracks)}[/cyan]")
            console.print(f"   🎬 Videos encontrados en YouTube: [green]{len(results)}[/green]")
            console.print(f"   ℹ️  No se creó playlist\n")
            console.print("[dim]Puedes ejecutar de nuevo y elegir crear la playlist[/dim]\n")
            return
        
        # Verificar si existe client_secret.json
        import os
        if not os.path.exists('client_secret.json'):
            console.print("\n[red]❌ No se encontró client_secret.json[/red]")
            console.print("[dim]Esto es necesario para crear playlists en YouTube.[/dim]\n")
            
            show_instructions = Confirm.ask(
                "¿Deseas ver las instrucciones para obtenerlo?",
                default=True
            )
            
            if show_instructions:
                console.print("""
[bold cyan]📋 Pasos para obtener client_secret.json:[/bold cyan]

1. Ve a [link=https://console.cloud.google.com/]Google Cloud Console[/link]
2. Crea un nuevo proyecto o selecciona uno existente
3. Ve a "APIs y servicios" → "Biblioteca"
4. Busca y habilita "YouTube Data API v3"
5. Ve a "Credenciales"
6. Click en "+ CREAR CREDENCIALES" → "ID de cliente de OAuth"
7. Tipo: "Aplicación de escritorio"
8. Descarga el archivo JSON
9. Renómbralo a "client_secret.json"
10. Colócalo en la carpeta del proyecto: SPOTI_TO_YT/

[bold yellow]Luego:[/bold yellow] Ejecuta el programa de nuevo y selecciona crear playlist.
""")
            
            return
        
        # Inicializar servicio de YouTube y autorizar
        console.print("\n[yellow]🔐 Se requiere autorización de YouTube...[/yellow]\n")
        
        youtube = YouTubeService()
        
        if not youtube.youtube:
            console.print("[yellow]Se abrirá tu navegador para autorizar el acceso...[/yellow]\n")
            
            try:
                youtube._authorize_oauth()
                console.print("[green]✅ Autorización completada[/green]\n")
            except Exception as e:
                console.print(f"[red]❌ Error en autorización: {str(e)}[/red]\n")
                return
        
        # Crear la playlist
        success = create_youtube_playlist(results, youtube)
        
        if success:
            console.print("\n[bold green]🎉 ¡Proceso completado exitosamente![/bold green]\n")
            console.print("[bold cyan]📊 Resumen final:[/bold cyan]")
            console.print(f"   🎵 Canciones obtenidas de Spotify: [cyan]{len(tracks)}[/cyan]")
            console.print(f"   🎬 Videos encontrados en YouTube: [green]{len(results)}[/green]")
            console.print(f"   ✅ Videos agregados a la playlist: [bold green]Ver arriba[/bold green]\n")
        else:
            console.print("\n[yellow]⚠️  El proceso terminó con errores.[/yellow]\n")
    
    except KeyboardInterrupt:
        console.print("\n\n[yellow]⚠️  Proceso interrumpido por el usuario.[/yellow]")
    except Exception as e:
        console.print(f"\n[red]❌ Error inesperado: {str(e)}[/red]")


if __name__ == "__main__":
    main()
