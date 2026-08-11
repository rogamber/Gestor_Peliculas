import sqlite3
import requests
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from dataclasses import dataclass
from typing import List, Optional
import json
import os
import traceback

# ============================================================
# CONFIGURACIÓN
# ============================================================

TMDB_API_KEY = "2cd2538742da5dcb2d3e0a381a537689"
TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"

# ============================================================
# CONFIGURACIÓN DEL SERVIDOR EN DIGITALOCEAN
# ============================================================

SERVIDOR_URL = "http://146.190.143.193:5001"
ENDPOINT_ACTUALIZAR = f"{SERVIDOR_URL}/actualizar_datos"

# ============================================================
# MODELO DE DATOS
# ============================================================

@dataclass
class MediaItem:
    titulo: str = ""
    url: str = ""
    icono: str = ""
    fanart: str = ""
    action: str = "movie"
    orden: int = 0
    year: int = 0
    genero: str = ""
    id_tmdb: int = 0
    sinopsis: str = ""
    
    def to_tuple(self) -> tuple:
        return (
            self.titulo,
            self.url,
            self.icono,
            self.fanart,
            self.action,
            self.orden,
            self.year,
            self.genero,
            self.id_tmdb,
            self.sinopsis
        )
    
    def to_dict(self) -> dict:
        return {
            "titulo": self.titulo,
            "url": self.url,
            "icono": self.icono,
            "fanart": self.fanart,
            "action": self.action,
            "orden": self.orden,
            "year": self.year,
            "genero": self.genero,
            "id_tmdb": self.id_tmdb,
            "sinopsis": self.sinopsis
        }


# ============================================================
# CLIENTE PARA DIGITALOCEAN
# ============================================================

class DigitalOceanClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json"
        })
    
    def probar_conexion(self) -> tuple:
        try:
            url = f"{SERVIDOR_URL}/"
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                return (True, "✅ Conexión exitosa al servidor")
            else:
                return (False, f"❌ Error {response.status_code}: {response.text}")
        except Exception as e:
            return (False, f"❌ Error: {str(e)}")
    
    def enviar_actualizacion(self, data: dict) -> tuple:
        try:
            response = self.session.post(ENDPOINT_ACTUALIZAR, json=data, timeout=30)
            
            if response.status_code in [200, 201]:
                try:
                    resultado = response.json()
                    mensaje = resultado.get('message', '✅ Datos enviados correctamente')
                except:
                    mensaje = '✅ Datos enviados correctamente'
                return (True, mensaje)
            else:
                try:
                    error = response.json().get('error', response.text)
                except:
                    error = response.text
                return (False, f"❌ Error {response.status_code}: {error}")
                
        except Exception as e:
            return (False, f"❌ Error al enviar: {str(e)}")


# ============================================================
# BASE DE DATOS LOCAL (CORREGIDA)
# ============================================================

class Database:
    def __init__(self, db_path: str = "datos.db"):
        self.db_path = db_path
        self._create_table()
    
    def _create_table(self):
        """Crea la tabla si no existe"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS media (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        titulo TEXT NOT NULL,
                        url TEXT,
                        icono TEXT,
                        fanart TEXT,
                        action TEXT,
                        orden INTEGER DEFAULT 0,
                        year INTEGER,
                        genero TEXT,
                        id_tmdb INTEGER UNIQUE,
                        sinopsis TEXT
                    )
                """)
                conn.commit()
                print("✅ Tabla creada/verificada correctamente")
        except Exception as e:
            print(f"❌ Error al crear tabla: {e}")
    
    def insert(self, item: MediaItem, replace: bool = False) -> tuple:
        """Inserta un nuevo registro"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Verificar si ya existe
                cursor.execute("SELECT id, titulo FROM media WHERE id_tmdb = ?", (item.id_tmdb,))
                existing = cursor.fetchone()
                
                if existing:
                    if not replace:
                        return (False, f"⚠️ Ya existe: '{existing[1]}' (ID: {existing[0]})")
                    
                    # Actualizar
                    cursor.execute("""
                        UPDATE media SET 
                            titulo=?, url=?, icono=?, fanart=?, action=?, 
                            orden=?, year=?, genero=?, sinopsis=?
                        WHERE id_tmdb=?
                    """, (
                        item.titulo, item.url, item.icono, item.fanart,
                        item.action, item.orden, item.year, item.genero,
                        item.sinopsis, item.id_tmdb
                    ))
                    conn.commit()
                    return (True, f"🔄 Actualizado: '{item.titulo}'")
                
                # Insertar nuevo
                cursor.execute("""
                    INSERT INTO media (
                        titulo, url, icono, fanart, action, orden,
                        year, genero, id_tmdb, sinopsis
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, item.to_tuple())
                conn.commit()
                return (True, f"✅ Insertado: '{item.titulo}'")
                
        except sqlite3.Error as e:
            return (False, f"❌ Error en la base de datos: {str(e)}")
        except Exception as e:
            return (False, f"❌ Error: {str(e)}")
    
    def update(self, db_id: int, item: MediaItem) -> tuple:
        """Actualiza un registro por su ID de base de datos"""
        try:
            print(f"🔍 Actualizando registro ID: {db_id}")
            print(f"📝 Datos: {item}")
            
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Verificar si existe
                cursor.execute("SELECT id FROM media WHERE id = ?", (db_id,))
                if not cursor.fetchone():
                    return (False, f"❌ No existe registro con ID {db_id}")
                
                # Actualizar
                cursor.execute("""
                    UPDATE media SET 
                        titulo=?,
                        url=?,
                        icono=?,
                        fanart=?,
                        action=?,
                        orden=?,
                        year=?,
                        genero=?,
                        id_tmdb=?,
                        sinopsis=?
                    WHERE id=?
                """, (
                    item.titulo,
                    item.url,
                    item.icono,
                    item.fanart,
                    item.action,
                    item.orden,
                    item.year,
                    item.genero,
                    item.id_tmdb,
                    item.sinopsis,
                    db_id
                ))
                
                # Verificar cuántas filas se actualizaron
                rows_affected = cursor.rowcount
                conn.commit()
                
                print(f"✅ Filas actualizadas: {rows_affected}")
                
                if rows_affected > 0:
                    return (True, f"✅ Registro {db_id} actualizado: '{item.titulo}'")
                else:
                    return (False, f"⚠️ No se realizaron cambios en el registro {db_id}")
                
        except sqlite3.Error as e:
            print(f"❌ Error SQLite: {e}")
            return (False, f"❌ Error en la base de datos: {str(e)}")
        except Exception as e:
            print(f"❌ Error general: {e}")
            traceback.print_exc()
            return (False, f"❌ Error: {str(e)}")
    
    def exists(self, id_tmdb: int) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1 FROM media WHERE id_tmdb = ?", (id_tmdb,))
                return cursor.fetchone() is not None
        except Exception:
            return False
    
    def get_by_id(self, id_tmdb: int) -> Optional[dict]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM media WHERE id_tmdb = ?", (id_tmdb,))
                row = cursor.fetchone()
                return dict(row) if row else None
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    def get_by_db_id(self, db_id: int) -> Optional[dict]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM media WHERE id = ?", (db_id,))
                row = cursor.fetchone()
                return dict(row) if row else None
        except Exception as e:
            print(f"❌ Error: {e}")
            return None
    
    def get_all(self) -> List[dict]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM media ORDER BY year DESC")
                return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"❌ Error: {e}")
            return []
    
    def delete_by_db_id(self, db_id: int) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM media WHERE id = ?", (db_id,))
                conn.commit()
                return cursor.rowcount > 0
        except Exception:
            return False
    
    def count(self) -> int:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM media")
                return cursor.fetchone()[0]
        except Exception:
            return 0


# ============================================================
# CLIENTE TMDb
# ============================================================

class TMDBClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.session = requests.Session()
        self.session.params = {"api_key": api_key, "language": "es-ES"}
        self.genres_cache = {}
    
    def _fetch(self, endpoint: str, params: dict = None) -> dict:
        url = f"{TMDB_BASE_URL}/{endpoint}"
        response = self.session.get(url, params=params)
        response.raise_for_status()
        return response.json()
    
    def search_movie(self, query: str) -> List[dict]:
        data = self._fetch("search/movie", {"query": query})
        return data.get("results", [])
    
    def search_tv(self, query: str) -> List[dict]:
        data = self._fetch("search/tv", {"query": query})
        return data.get("results", [])
    
    def get_movie_by_id(self, tmdb_id: int) -> dict:
        return self._fetch(f"movie/{tmdb_id}")
    
    def get_tv_by_id(self, tmdb_id: int) -> dict:
        return self._fetch(f"tv/{tmdb_id}")
    
    def get_genres(self, media_type: str = "movie") -> dict:
        cache_key = f"{media_type}_genres"
        if cache_key in self.genres_cache:
            return self.genres_cache[cache_key]
        
        data = self._fetch(f"genre/{media_type}/list")
        result = {g["id"]: g["name"] for g in data.get("genres", [])}
        self.genres_cache[cache_key] = result
        return result


# ============================================================
# CONVERSOR
# ============================================================

class MediaConverter:
    def __init__(self, genres_movie: dict, genres_tv: dict):
        self.genres_movie = genres_movie
        self.genres_tv = genres_tv
    
    def movie_to_media(self, movie_data: dict) -> MediaItem:
        genre_ids = movie_data.get("genres", [])
        if not genre_ids:
            genre_ids = movie_data.get("genre_ids", [])
        
        if genre_ids and isinstance(genre_ids[0], dict):
            genre_ids = [g["id"] for g in genre_ids]
        
        genres = [self.genres_movie.get(gid, "Desconocido") for gid in genre_ids]
        
        return MediaItem(
            titulo=movie_data.get("title", "Sin título"),
            url=f"https://www.themoviedb.org/movie/{movie_data.get('id')}",
            icono=f"{TMDB_IMAGE_BASE}{movie_data.get('poster_path', '')}" if movie_data.get('poster_path') else "",
            fanart=f"{TMDB_IMAGE_BASE}{movie_data.get('backdrop_path', '')}" if movie_data.get('backdrop_path') else "",
            action="movie",
            year=int(movie_data.get("release_date", "0000")[:4]) if movie_data.get("release_date") else 0,
            genero=", ".join(genres),
            id_tmdb=movie_data.get("id", 0),
            sinopsis=movie_data.get("overview", "")
        )
    
    def tv_to_media(self, tv_data: dict) -> MediaItem:
        genre_ids = tv_data.get("genres", [])
        if not genre_ids:
            genre_ids = tv_data.get("genre_ids", [])
        
        if genre_ids and isinstance(genre_ids[0], dict):
            genre_ids = [g["id"] for g in genre_ids]
        
        genres = [self.genres_tv.get(gid, "Desconocido") for gid in genre_ids]
        
        return MediaItem(
            titulo=tv_data.get("name", "Sin título"),
            url=f"https://www.themoviedb.org/tv/{tv_data.get('id')}",
            icono=f"{TMDB_IMAGE_BASE}{tv_data.get('poster_path', '')}" if tv_data.get('poster_path') else "",
            fanart=f"{TMDB_IMAGE_BASE}{tv_data.get('backdrop_path', '')}" if tv_data.get('backdrop_path') else "",
            action="tv",
            year=int(tv_data.get("first_air_date", "0000")[:4]) if tv_data.get("first_air_date") else 0,
            genero=", ".join(genres),
            id_tmdb=tv_data.get("id", 0),
            sinopsis=tv_data.get("overview", "")
        )


# ============================================================
# VENTANA DE SELECCIÓN DE RESULTADOS
# ============================================================

class SelectResultWindow:
    def __init__(self, parent, results: List[dict], media_type: str, callback):
        self.parent = parent
        self.results = results
        self.media_type = media_type
        self.callback = callback
        self.selected = None
        
        self.window = tb.Toplevel(parent)
        self.window.title("🎯 Seleccionar resultado")
        self.window.geometry("700x500")
        self.window.transient(parent)
        self.window.grab_set()
        
        self._create_widgets()
    
    def _create_widgets(self):
        main_frame = tb.Frame(self.window, padding=10)
        main_frame.pack(fill="both", expand=True)
        
        info_label = tb.Label(
            main_frame,
            text=f"🔍 Se encontraron {len(self.results)} resultados. Selecciona uno:",
            font=("Segoe UI", 11)
        )
        info_label.pack(pady=5)
        
        list_frame = tb.Frame(main_frame)
        list_frame.pack(fill="both", expand=True, pady=5)
        
        columns = ("Título", "Año", "Género", "ID TMDb")
        self.tree = tb.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            height=10,
            bootstyle="primary"
        )
        
        self.tree.heading("Título", text="Título")
        self.tree.heading("Año", text="Año")
        self.tree.heading("Género", text="Género")
        self.tree.heading("ID TMDb", text="ID TMDb")
        
        self.tree.column("Título", width=250)
        self.tree.column("Año", width=80)
        self.tree.column("Género", width=200)
        self.tree.column("ID TMDb", width=100)
        
        vsb = tb.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        for result in self.results:
            if self.media_type == "movie":
                titulo = result.get("title", "Sin título")
                year = result.get("release_date", "")[:4]
                generos = result.get("genre_ids", [])
            else:
                titulo = result.get("name", "Sin título")
                year = result.get("first_air_date", "")[:4]
                generos = result.get("genre_ids", [])
            
            self.tree.insert("", "end", values=(
                titulo,
                year,
                f"{len(generos)} géneros" if generos else "N/A",
                result.get("id", 0)
            ))
        
        btn_frame = tb.Frame(main_frame)
        btn_frame.pack(fill="x", pady=10)
        
        tb.Button(btn_frame, text="✅ Seleccionar", command=self.select, bootstyle="success").pack(side="right", padx=5)
        tb.Button(btn_frame, text="❌ Cancelar", command=self.window.destroy, bootstyle="secondary").pack(side="right", padx=5)
        
        self.tree.bind("<Double-1>", lambda e: self.select())
    
    def select(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Advertencia", "Selecciona un resultado")
            return
        
        index = self.tree.index(selection[0])
        self.selected = self.results[index]
        self.window.destroy()
        
        if self.callback:
            self.callback(self.selected)


# ============================================================
# VENTANA DE EDICIÓN
# ============================================================

class EditWindow:
    def __init__(self, parent, db: Database, item: dict, callback):
        self.parent = parent
        self.db = db
        self.item = item
        self.callback = callback
        
        self.do_client = DigitalOceanClient()
        
        self.window = tb.Toplevel(parent)
        self.window.title(f"✏️ Editar: {item['titulo']}")
        self.window.geometry("700x720")
        self.window.transient(parent)
        self.window.grab_set()
        
        self._create_widgets()
    
    def _create_widgets(self):
        main_frame = tb.Frame(self.window, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        # Campos
        fields = [
            ("Título:", "titulo", 0),
            ("URL:", "url", 1),
            ("Año:", "year", 2),
            ("Género:", "genero", 3),
            ("Tipo (movie/tv):", "action", 4),
            ("Orden:", "orden", 5),
            ("ID TMDb:", "id_tmdb", 6),
        ]
        
        self.entries = {}
        
        for label, key, row in fields:
            frame = tb.Frame(main_frame)
            frame.pack(fill="x", pady=3)
            
            tb.Label(frame, text=label, width=12, anchor="e").pack(side="left", padx=5)
            
            entry = tb.Entry(frame)
            entry.pack(side="left", fill="x", expand=True, padx=5)
            entry.insert(0, str(self.item.get(key, "")))
            self.entries[key] = entry
        
        # Sinopsis
        frame = tb.Frame(main_frame)
        frame.pack(fill="both", expand=True, pady=5)
        
        tb.Label(frame, text="Sinopsis:", anchor="ne").pack(side="left", padx=5)
        
        self.sinopsis_text = scrolledtext.ScrolledText(frame, height=8, wrap="word", font=("Segoe UI", 10))
        self.sinopsis_text.pack(side="left", fill="both", expand=True, padx=5)
        self.sinopsis_text.insert("1.0", self.item.get("sinopsis", ""))
        
        # Icono
        frame = tb.Frame(main_frame)
        frame.pack(fill="x", pady=3)
        
        tb.Label(frame, text="Icono (póster):", width=12, anchor="e").pack(side="left", padx=5)
        
        self.icono_entry = tb.Entry(frame)
        self.icono_entry.pack(side="left", fill="x", expand=True, padx=5)
        self.icono_entry.insert(0, self.item.get("icono", ""))
        
        # Fanart
        frame = tb.Frame(main_frame)
        frame.pack(fill="x", pady=3)
        
        tb.Label(frame, text="Fanart (fondo):", width=12, anchor="e").pack(side="left", padx=5)
        
        self.fanart_entry = tb.Entry(frame)
        self.fanart_entry.pack(side="left", fill="x", expand=True, padx=5)
        self.fanart_entry.insert(0, self.item.get("fanart", ""))
        
        # Info del servidor
        frame_servidor = tb.LabelFrame(main_frame, text="🌐 Servidor remoto", padding=10)
        frame_servidor.pack(fill="x", pady=10)
        
        tb.Label(frame_servidor, text=f"Servidor: {SERVIDOR_URL}", font=("Segoe UI", 9)).pack(anchor="w")
        tb.Label(frame_servidor, text=f"Endpoint: {ENDPOINT_ACTUALIZAR}", font=("Segoe UI", 9)).pack(anchor="w")
        
        # Botones
        btn_frame = tb.Frame(main_frame)
        btn_frame.pack(fill="x", pady=15)
        
        tb.Button(btn_frame, text="🔌 Probar conexión", command=self.probar_conexion, bootstyle="info").pack(side="left", padx=5)
        tb.Button(btn_frame, text="💾 Guardar", command=self.save, bootstyle="success").pack(side="right", padx=5)
        tb.Button(btn_frame, text="❌ Cancelar", command=self.window.destroy, bootstyle="secondary").pack(side="right", padx=5)
        
        self.estado_servidor = tb.Label(
            btn_frame,
            text="⚠️ No probado",
            font=("Segoe UI", 9),
            bootstyle="warning"
        )
        self.estado_servidor.pack(side="left", padx=10)
    
    def probar_conexion(self):
        success, msg = self.do_client.probar_conexion()
        
        if success:
            self.estado_servidor.config(text="✅ Conectado", bootstyle="success")
            messagebox.showinfo("Éxito", f"✅ Conexión exitosa al servidor:\n{SERVIDOR_URL}")
        else:
            self.estado_servidor.config(text="❌ Error", bootstyle="danger")
            messagebox.showerror("Error", msg)
    
    def save(self):
        try:
            titulo = self.entries["titulo"].get().strip()
            if not titulo:
                messagebox.showwarning("Advertencia", "El título es obligatorio")
                return
            
            # Crear objeto MediaItem
            item = MediaItem(
                titulo=titulo,
                url=self.entries["url"].get().strip(),
                icono=self.icono_entry.get().strip(),
                fanart=self.fanart_entry.get().strip(),
                action=self.entries["action"].get().strip(),
                orden=int(self.entries["orden"].get().strip() or 0),
                year=int(self.entries["year"].get().strip() or 0),
                genero=self.entries["genero"].get().strip(),
                id_tmdb=int(self.entries["id_tmdb"].get().strip() or 0),
                sinopsis=self.sinopsis_text.get("1.0", "end-1c").strip()
            )
            
            print(f"📝 Datos a guardar: {item}")
            print(f"📝 ID de base de datos: {self.item['id']}")
            
            # ============================================================
            # ENVIAR AL SERVIDOR (opcional)
            # ============================================================
            
            enviar = messagebox.askyesno(
                "Enviar a DigitalOcean",
                f"¿Deseas enviar los datos actualizados al servidor?\n\n{SERVIDOR_URL}"
            )
            
            if enviar:
                success, msg = self.do_client.enviar_actualizacion(item.to_dict())
                if not success:
                    continuar = messagebox.askyesno(
                        "Error en envío",
                        f"{msg}\n\n¿Deseas guardar solo en la base de datos local?"
                    )
                    if not continuar:
                        return
                else:
                    messagebox.showinfo("Éxito", msg)
            
            # ============================================================
            # GUARDAR LOCALMENTE (CORREGIDO)
            # ============================================================
            
            print(f"🔍 Actualizando registro ID: {self.item['id']}")
            
            success, msg = self.db.update(self.item["id"], item)
            
            print(f"📊 Resultado: {success} - {msg}")
            
            if success:
                messagebox.showinfo("Éxito", msg)
                self.window.destroy()
                if self.callback:
                    self.callback()
            else:
                messagebox.showerror("Error", msg)
                
        except ValueError as e:
            messagebox.showerror("Error", f"❌ Error en los datos numéricos:\n{str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"❌ Error al guardar:\n{str(e)}")
            traceback.print_exc()


# ============================================================
# INTERFAZ PRINCIPAL
# ============================================================

class MediaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🎬 Gestor de Películas")
        self.root.geometry("1100x750")
        
        self.style = tb.Style(theme="darkly")
        self.db = Database()
        self.client = TMDBClient(TMDB_API_KEY)
        
        self.genres_movie = self.client.get_genres("movie")
        self.genres_tv = self.client.get_genres("tv")
        self.converter = MediaConverter(self.genres_movie, self.genres_tv)
        
        self.current_item = None
        self.search_results = []
        
        self._create_widgets()
        self.refresh_table()
    
    def _create_widgets(self):
        notebook = tb.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        search_tab = tb.Frame(notebook)
        notebook.add(search_tab, text="🔍 Buscar")
        
        # Buscar por título
        search_frame = tb.LabelFrame(search_tab, text="Buscar por título", padding=10)
        search_frame.pack(fill="x", pady=5, padx=5)
        
        tb.Label(search_frame, text="🔍 Título:", font=("Segoe UI", 11)).pack(side="left", padx=5)
        
        self.search_entry = tb.Entry(search_frame, width=40, font=("Segoe UI", 11))
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.bind("<Return>", lambda e: self.search_by_title())
        
        self.search_type = tb.Combobox(
            search_frame, 
            values=["Películas"],
            state="readonly",
            width=12
        )
        self.search_type.set("Peliculas")
        self.search_type.pack(side="left", padx=5)
        
        tb.Button(search_frame, text="Buscar", command=self.search_by_title, bootstyle="primary").pack(side="left", padx=5)
        
        # Buscar por ID
        id_frame = tb.LabelFrame(search_tab, text="Buscar por ID de TMDb", padding=10)
        id_frame.pack(fill="x", pady=5, padx=5)
        
        tb.Label(id_frame, text="🎯 ID de TMDb:", font=("Segoe UI", 11)).pack(side="left", padx=5)
        
        self.id_entry = tb.Entry(id_frame, width=20, font=("Segoe UI", 11))
        self.id_entry.pack(side="left", padx=5)
        self.id_entry.bind("<Return>", lambda e: self.search_by_id())
        
        self.id_type = tb.Combobox(
            id_frame, 
            values=["Película"],
            state="readonly",
            width=12
        )
        self.id_type.set("Película")
        self.id_type.pack(side="left", padx=5)
        
        tb.Button(id_frame, text="Buscar por ID", command=self.search_by_id, bootstyle="success").pack(side="left", padx=5)
        
        # Tabla
        table_frame = tb.Frame(search_tab, padding=10)
        table_frame.pack(fill="both", expand=True)
        
        columns = ("ID", "Título", "Año", "Género", "Accion", "TMDb ID")
        self.tree = tb.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=15,
            bootstyle="primary"
        )
        
        self.tree.heading("ID", text="ID")
        self.tree.heading("Título", text="Título")
        self.tree.heading("Año", text="Año")
        self.tree.heading("Género", text="Género")
        self.tree.heading("Accion", text="Accion")
        self.tree.heading("TMDb ID", text="TMDb ID")
        
        self.tree.column("ID", width=50)
        self.tree.column("Título", width=300)
        self.tree.column("Año", width=80)
        self.tree.column("Género", width=200)
        self.tree.column("Accion", width=80)
        self.tree.column("TMDb ID", width=100)
        
        vsb = tb.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = tb.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        
        # Botones
        btn_frame = tb.Frame(search_tab, padding=10)
        btn_frame.pack(fill="x")
        
        tb.Button(btn_frame, text="✏️ Editar", command=self.edit_selected, bootstyle="warning").pack(side="left", padx=5)
        tb.Button(btn_frame, text="🗑️ Eliminar", command=self.delete_selected, bootstyle="danger").pack(side="left", padx=5)
        tb.Button(btn_frame, text="📋 Ver Detalle", command=self.show_details, bootstyle="info").pack(side="left", padx=5)
        tb.Button(btn_frame, text="📊 Recargar", command=self.refresh_table, bootstyle="secondary").pack(side="left", padx=5)
        tb.Button(btn_frame, text="📊 Total", command=self.show_stats, bootstyle="secondary").pack(side="left", padx=5)
        
        # Panel de detalles
        self.detail_frame = tb.Frame(search_tab, padding=10)
        self.detail_frame.pack(fill="x", pady=5)
        
        self.detail_label = tb.Label(
            self.detail_frame,
            text="Selecciona un elemento para ver los detalles",
            font=("Segoe UI", 10),
            wraplength=900,
            justify="left"
        )
        self.detail_label.pack(fill="x")
    
    def search_by_title(self):
        query = self.search_entry.get().strip()
        if not query:
            messagebox.showwarning("Advertencia", "Ingresa un título para buscar")
            return
        
        try:
            search_type = self.search_type.get()
            all_results = []
            media_type = ""
            
            if search_type in ["Ambos", "Películas"]:
                movies = self.client.search_movie(query)
                if movies:
                    all_results.extend(movies)
                    media_type = "movie"
            
            if search_type in ["Ambos", "Series"]:
                tvs = self.client.search_tv(query)
                if tvs:
                    if not all_results:
                        media_type = "tv"
                    all_results.extend(tvs)
            
            if not all_results:
                messagebox.showinfo("Sin resultados", f"❌ No se encontró: '{query}'")
                return
            
            if len(all_results) == 1:
                self._save_result(all_results[0], media_type if media_type else "movie")
                return
            
            SelectResultWindow(
                self.root,
                all_results,
                media_type if media_type else "movie",
                self._on_result_selected
            )
            
        except Exception as e:
            messagebox.showerror("Error", f"❌ Error al buscar:\n{str(e)}")
    
    def _on_result_selected(self, result):
        media_type = "movie" if "title" in result else "tv"
        self._save_result(result, media_type)
    
    def _save_result(self, result, media_type):
        try:
            if media_type == "movie":
                item = self.converter.movie_to_media(result)
            else:
                item = self.converter.tv_to_media(result)
            
            if self.db.exists(item.id_tmdb):
                existing = self.db.get_by_id(item.id_tmdb)
                messagebox.showinfo(
                    "Registro existente",
                    f"⚠️ El título '{item.titulo}' ya está registrado:\n\n"
                    f"🎬 Título: {existing['titulo']}\n"
                    f"📅 Año: {existing['year']}\n"
                    f"🏷️ Género: {existing['genero']}\n"
                    f"📺 Tipo: {existing['action']}\n"
                    f"📊 TMDb ID: {existing['id_tmdb']}\n\n"
                    f"✅ No se necesita ninguna acción."
                )
                self.refresh_table()
                return
            
            success, msg = self.db.insert(item, replace=False)
            self.refresh_table()
            
            info = f"""
📌 RESULTADO SELECCIONADO Y GUARDADO:

🎬 Título: {item.titulo}
📅 Año: {item.year}
🏷️ Género: {item.genero}
📺 Tipo: {item.action}
📊 TMDb ID: {item.id_tmdb}
🔗 URL: {item.url}

📝 Sinopsis:
{item.sinopsis[:300]}{'...' if len(item.sinopsis) > 300 else ''}

✅ Registro guardado correctamente.
"""
            messagebox.showinfo("Resultado guardado", info)
            
        except Exception as e:
            messagebox.showerror("Error", f"❌ Error al guardar:\n{str(e)}")
    
    def search_by_id(self):
        id_str = self.id_entry.get().strip()
        if not id_str:
            messagebox.showwarning("Advertencia", "Ingresa un ID de TMDb")
            return
        
        try:
            tmdb_id = int(id_str)
            media_type = self.id_type.get().lower()
            
            if self.db.exists(tmdb_id):
                existing = self.db.get_by_id(tmdb_id)
                messagebox.showinfo(
                    "Registro existente",
                    f"⚠️ El ID {tmdb_id} ya está registrado:\n\n"
                    f"🎬 Título: {existing['titulo']}\n"
                    f"📅 Año: {existing['year']}\n"
                    f"🏷️ Género: {existing['genero']}\n"
                    f"📺 Tipo: {existing['action']}\n\n"
                    f"✅ No se necesita ninguna acción."
                )
                return
            
            if media_type == "película":
                data = self.client.get_movie_by_id(tmdb_id)
                item = self.converter.movie_to_media(data)
            else:
                data = self.client.get_tv_by_id(tmdb_id)
                item = self.converter.tv_to_media(data)
            
            success, msg = self.db.insert(item, replace=False)
            self.refresh_table()
            messagebox.showinfo("Resultado", msg)
            
        except ValueError:
            messagebox.showerror("Error", "❌ El ID debe ser un número entero")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                messagebox.showerror("Error", f"❌ No se encontró el ID {tmdb_id} en TMDb")
            else:
                messagebox.showerror("Error", f"❌ Error al buscar: {str(e)}")
        except Exception as e:
            messagebox.showerror("Error", f"❌ Error: {str(e)}")
    
    def refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        
        items = self.db.get_all()
        for item in items:
            self.tree.insert("", "end", values=(
                item.get("id", ""),
                item.get("titulo", "")[:50],
                item.get("year", ""),
                item.get("genero", "")[:40],
                item.get("action", ""),
                item.get("id_tmdb", "")
            ))
        
        count = self.db.count()
        self.detail_label.config(text=f"📊 Total: {count} registros en la base de datos")
    
    def on_select(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        
        item_id = self.tree.item(selection[0])["values"][0]
        item = self.db.get_by_db_id(item_id)
        
        if item:
            detalle = f"""
🎬 Título: {item.get('titulo', 'N/A')}
📅 Año: {item.get('year', 'N/A')}
🏷️ Género: {item.get('genero', 'N/A')}
📺 Tipo: {item.get('action', 'N/A')}
🔗 URL: {item.get('url', 'N/A')}
📊 TMDb ID: {item.get('id_tmdb', 'N/A')}
📝 Sinopsis: {item.get('sinopsis', 'Sin sinopsis')[:400]}...
"""
            self.detail_label.config(text=detalle)
            self.current_item = item
    
    def edit_selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Advertencia", "Selecciona un elemento para editar")
            return
        
        item_id = self.tree.item(selection[0])["values"][0]
        item = self.db.get_by_db_id(item_id)
        
        if not item:
            messagebox.showerror("Error", "No se encontró el elemento")
            return
        
        print(f"✏️ Editando registro ID: {item_id}")
        print(f"📝 Datos: {item}")
        
        EditWindow(self.root, self.db, item, self.refresh_table)
    
    def delete_selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Advertencia", "Selecciona un elemento para eliminar")
            return
        
        item_id = self.tree.item(selection[0])["values"][0]
        item = self.db.get_by_db_id(item_id)
        
        if not item:
            return
        
        if messagebox.askyesno(
            "Confirmar", 
            f"¿Eliminar '{item['titulo']}' ({item['year']})?\n\n"
            f"ID de TMDb: {item['id_tmdb']}"
        ):
            self.db.delete_by_db_id(item_id)
            self.refresh_table()
            self.detail_label.config(text="🗑️ Elemento eliminado")
            messagebox.showinfo("Éxito", "✅ Elemento eliminado")
    
    def show_details(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Advertencia", "Selecciona un elemento para ver detalles")
            return
        
        item_id = self.tree.item(selection[0])["values"][0]
        item = self.db.get_by_db_id(item_id)
        
        if not item:
            return
        
        detail_win = tb.Toplevel(self.root)
        detail_win.title("📋 Detalles")
        detail_win.geometry("700x600")
        
        text = scrolledtext.ScrolledText(detail_win, wrap="word", font=("Segoe UI", 10))
        text.pack(fill="both", expand=True, padx=10, pady=10)
        
        info = f"""
{'='*60}
🎬 TÍTULO: {item.get('titulo', 'N/A')}
{'='*60}

📅 AÑO: {item.get('year', 'N/A')}
🏷️ GÉNERO: {item.get('genero', 'N/A')}
📺 TIPO: {item.get('action', 'N/A')}
📊 TMDb ID: {item.get('id_tmdb', 'N/A')}
🔢 ID en BD: {item.get('id', 'N/A')}

🔗 URL:
{item.get('url', 'N/A')}

🖼️ ICONO (Póster):
{item.get('icono', 'N/A')}

🖼️ FANART (Fondo):
{item.get('fanart', 'N/A')}

📝 SINOPSIS:
{item.get('sinopsis', 'Sin sinopsis disponible')}

🔢 ORDEN: {item.get('orden', '0')}
"""
        text.insert("1.0", info)
        text.config(state="disabled")
    
    def show_stats(self):
        count = self.db.count()
        items = self.db.get_all()
        
        movies = len([i for i in items if i.get('action') == 'movie'])
        tvs = len([i for i in items if i.get('action') == 'tv'])
        
        years = [i.get('year', 0) for i in items if i.get('year', 0) > 0]
        year_min = min(years) if years else 0
        year_max = max(years) if years else 0
        
        mensaje = f"""
📊 ESTADÍSTICAS DE LA BASE DE DATOS

📦 Total de registros: {count}
🎬 Películas: {movies}
📺 Series: {tvs}

📅 Años:
   • Más antiguo: {year_min if year_min > 0 else 'N/A'}
   • Más reciente: {year_max if year_max > 0 else 'N/A'}

📂 Base de datos: datos.db
        """
        
        messagebox.showinfo("Estadísticas", mensaje)


# ============================================================
# EJECUCIÓN
# ============================================================

if __name__ == "__main__":
    if TMDB_API_KEY == "TU_API_KEY_AQUI":
        print("""
⚠️  ERROR: Debes configurar tu API Key de TMDb.

    1. Ve a: https://www.themoviedb.org/settings/api
    2. Crea una API Key (es gratuita)
    3. Reemplaza 'TU_API_KEY_AQUI' en la línea 22 del script
""")
        input("Presiona Enter para salir...")
    else:
        print(f"""
🔗 Conectando al servidor: {SERVIDOR_URL}
📡 Endpoint: {ENDPOINT_ACTUALIZAR}
""")
        root = tb.Window(themename="darkly")
        app = MediaApp(root)
        root.mainloop()