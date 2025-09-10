#!/usr/bin/env python3
"""
Procesador de datos para archivos TXT de ENACOM
Lee archivos de texto y extrae frecuencias y potencias
"""

import os
import glob
from pathlib import Path
import numpy as np

class DataProcessor:
    """Procesa archivos TXT y extrae datos de frecuencia y potencia"""
    
    def __init__(self, base_path: str = "data_classes/frecs"):
        """
        Inicializa el procesador
        
        Args:
            base_path: Ruta base donde están los archivos TXT
        """
        self.base_path = Path(base_path)
    
    def read_txt_file(self, file_path: str) -> tuple[list, list]:
        """
        Lee un archivo TXT y extrae frecuencias y potencias
        
        Args:
            file_path: Ruta al archivo TXT
            
        Returns:
            tuple: (freqs, powers) - listas de frecuencias y potencias
        """
        freqs = []
        powers = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                lines = file.readlines()
                
            print(f"📖 Archivo leído: {len(lines)} líneas totales")
            
            for i, line in enumerate(lines):
                line = line.strip()
                
                # Saltar líneas vacías y encabezados
                if not line or line.startswith('Frecuencia') or line.startswith('#'):
                    continue
                
                # Intentar parsear la línea
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        # Convertir frecuencia (primer valor)
                        freq = float(parts[0])
                        
                        # Convertir potencia (segundo valor) - manejar comas decimales
                        power_str = parts[1].replace(',', '.')
                        power = float(power_str)
                        
                        freqs.append(freq)
                        powers.append(power)
                        
                    except ValueError as e:
                        print(f"⚠️  Error en línea {i+1}: '{line}' - {e}")
                        continue
                else:
                    print(f"⚠️  Línea {i+1} con formato incorrecto: '{line}'")
            
            print(f"✅ Puntos procesados: {len(freqs)} frecuencias, {len(powers)} potencias")
            
        except Exception as e:
            print(f"❌ Error leyendo archivo {file_path}: {e}")
            return [], []
        
        return freqs, powers
    
    def find_txt_files(self, pattern: str = "*.txt") -> list:
        """
        Encuentra archivos TXT en el directorio base
        
        Args:
            pattern: Patrón de búsqueda (ej: "*.txt", "FM*.txt")
            
        Returns:
            list: Lista de rutas de archivos encontrados
        """
        search_pattern = str(self.base_path / "**" / pattern)
        return glob.glob(search_pattern, recursive=True)
    
    def process_directory(self, subdirectory: str = None) -> dict:
        """
        Procesa todos los archivos TXT en un directorio
        
        Args:
            subdirectory: Subdirectorio específico (ej: "FM", "SMA")
            
        Returns:
            dict: Diccionario con archivo -> (freqs, powers)
        """
        results = {}
        
        if subdirectory:
            search_path = self.base_path / subdirectory
        else:
            search_path = self.base_path
        
        if not search_path.exists():
            print(f"Directorio no encontrado: {search_path}")
            return results
        
        # Buscar archivos TXT
        txt_files = glob.glob(str(search_path / "**" / "*.txt"), recursive=True)
        
        for txt_file in txt_files:
            print(f"\n🔄 Procesando: {txt_file}")
            freqs, powers = self.read_txt_file(txt_file)
            if freqs and powers:
                results[txt_file] = (freqs, powers)
                print(f"✅ Procesado: {txt_file} - {len(freqs)} puntos")
            else:
                print(f"❌ Error procesando: {txt_file}")
        
        return results
    
    def get_fm_data(self) -> dict:
        """Obtiene datos de archivos FM"""
        return self.process_directory("FM")
    
    def get_sma_data(self) -> dict:
        """Obtiene datos de archivos SMA"""
        return self.process_directory("SMA")
    
    def get_all_data(self) -> dict:
        """Obtiene datos de todos los archivos"""
        return self.process_directory()
    
    def find_html_files(self, output_dir: str = "anomaly_plots") -> list:
        """
        Encuentra archivos HTML generados
        
        Args:
            output_dir: Directorio donde están los gráficos HTML
            
        Returns:
            list: Lista de rutas de archivos HTML
        """
        html_path = Path(output_dir)
        if not html_path.exists():
            return []
        
        return glob.glob(str(html_path / "*.html"))
    
    def get_latest_html(self, output_dir: str = "anomaly_plots") -> str:
        """
        Obtiene el archivo HTML más reciente
        
        Args:
            output_dir: Directorio donde están los gráficos HTML
            
        Returns:
            str: Ruta del archivo HTML más reciente o None
        """
        html_files = self.find_html_files(output_dir)
        if not html_files:
            return None
        
        # Ordenar por fecha de modificación (más reciente primero)
        html_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        return html_files[0]
    
    def get_html_info(self, output_dir: str = "anomaly_plots") -> dict:
        """
        Obtiene información de todos los archivos HTML
        
        Args:
            output_dir: Directorio donde están los gráficos HTML
            
        Returns:
            dict: Información de los archivos HTML
        """
        html_files = self.find_html_files(output_dir)
        info = {}
        
        for html_file in html_files:
            file_path = Path(html_file)
            stat = file_path.stat()
            info[html_file] = {
                'name': file_path.name,
                'size': stat.st_size,
                'modified': stat.st_mtime,
                'path': str(file_path.absolute())
            }
        
        return info
