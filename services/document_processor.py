import os
import io
from typing import Optional, Dict, Any
from pathlib import Path
import PyPDF2
import docx
import markdown


class ProcesadorDocumentos:
    """
    Procesador de documentos para extraer contenido de diferentes tipos de archivos.
    Soporta PDF, DOCX, TXT, MD y otros formatos.
    """
    
    def __init__(self):
        """Inicializar el procesador de documentos."""
        self.extensiones_soportadas = {
            '.pdf': self._extraer_pdf,
            '.docx': self._extraer_docx,
            '.txt': self._extraer_txt,
            '.md': self._extraer_markdown
        }
    
    def procesar_archivo(self, ruta_archivo: str) -> Optional[Dict[str, Any]]:
        """
        Procesar un archivo y extraer su contenido.
        
        Args:
            ruta_archivo (str): Ruta al archivo a procesar
            
        Returns:
            Dict con contenido y metadatos, o None si no se puede procesar
        """
        if not os.path.exists(ruta_archivo):
            print(f"Archivo no encontrado: {ruta_archivo}")
            return None
        
        extension = Path(ruta_archivo).suffix.lower()
        
        if extension not in self.extensiones_soportadas:
            print(f"Tipo de archivo no soportado: {extension}")
            return None
        
        try:
            print(f"Procesando archivo: {ruta_archivo}")
            contenido = self.extensiones_soportadas[extension](ruta_archivo)
            
            if contenido:
                return {
                    'contenido': contenido,
                    'ruta_archivo': ruta_archivo,
                    'nombre_archivo': Path(ruta_archivo).name,
                    'extension': extension,
                    'tamaño': os.path.getsize(ruta_archivo)
                }
            else:
                print(f"No se pudo extraer contenido del archivo: {ruta_archivo}")
                return None
                
        except Exception as e:
            print(f"Error procesando archivo {ruta_archivo}: {str(e)}")
            return None
    
    def _extraer_pdf(self, ruta_archivo: str) -> Optional[str]:
        """Extraer texto de un archivo PDF."""
        try:
            with open(ruta_archivo, 'rb') as archivo:
                lector_pdf = PyPDF2.PdfReader(archivo)
                texto_completo = ""
                
                for pagina in lector_pdf.pages:
                    texto_pagina = pagina.extract_text()
                    if texto_pagina:
                        texto_completo += texto_pagina + "\n"
                
                print(f"PDF procesado: {len(texto_completo)} caracteres extraídos")
                return texto_completo.strip()
                
        except Exception as e:
            print(f"Error extrayendo PDF: {str(e)}")
            return None
    
    def _extraer_docx(self, ruta_archivo: str) -> Optional[str]:
        """Extraer texto de un archivo DOCX."""
        try:
            documento = docx.Document(ruta_archivo)
            texto_completo = ""
            
            for parrafo in documento.paragraphs:
                texto_completo += parrafo.text + "\n"
            
            print(f"DOCX procesado: {len(texto_completo)} caracteres extraídos")
            return texto_completo.strip()
            
        except Exception as e:
            print(f"Error extrayendo DOCX: {str(e)}")
            return None
    
    def _extraer_txt(self, ruta_archivo: str) -> Optional[str]:
        """Extraer texto de un archivo TXT."""
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
                contenido = archivo.read()
                print(f"TXT procesado: {len(contenido)} caracteres extraídos")
                return contenido.strip()
                
        except UnicodeDecodeError:
            # Intentar con diferentes encodings
            try:
                with open(ruta_archivo, 'r', encoding='latin-1') as archivo:
                    contenido = archivo.read()
                    print(f"TXT procesado (latin-1): {len(contenido)} caracteres extraídos")
                    return contenido.strip()
            except Exception as e:
                print(f"Error extrayendo TXT: {str(e)}")
                return None
        except Exception as e:
            print(f"Error extrayendo TXT: {str(e)}")
            return None
    
    def _extraer_markdown(self, ruta_archivo: str) -> Optional[str]:
        """Extraer texto de un archivo Markdown."""
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
                contenido_md = archivo.read()
                # Convertir markdown a HTML y luego extraer texto plano
                html = markdown.markdown(contenido_md)
                # Extraer solo el texto (sin HTML)
                import re
                texto_plano = re.sub(r'<[^>]+>', '', html)
                print(f"Markdown procesado: {len(texto_plano)} caracteres extraídos")
                return texto_plano.strip()
                
        except Exception as e:
            print(f"Error extrayendo Markdown: {str(e)}")
            return None
    
    def obtener_extensiones_soportadas(self) -> list:
        """Obtener lista de extensiones soportadas."""
        return list(self.extensiones_soportadas.keys())
