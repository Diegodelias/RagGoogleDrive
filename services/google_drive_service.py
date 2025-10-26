import os
import io
import json
from typing import List, Dict, Optional
# Importaciones específicas para Cuenta de Servicio
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
# Eliminamos: google.oauth2.credentials, google_auth_oauthlib.flow, pickle

class ServicioGoogleDriveCuentaServicio:
    """
    Clase de servicio para interactuar con la API de Google Drive utilizando
    Credenciales de Cuenta de Servicio (Service Account JSON).
    
    Esta clase no requiere un flujo de navegador ni archivos token.pickle.
    """
    
    # Alcances de la API de Google Drive
    # Usamos 'drive.readonly' ya que la credencial proporcionada parece ser de "lectura".
    ALCANCES = ['https://www.googleapis.com/auth/drive.readonly']
    
    def __init__(self, archivo_cuenta_servicio: str):
        """
        Inicializar el servicio de Google Drive.
        
        Args:
            archivo_cuenta_servicio (str): Ruta al archivo JSON de la Cuenta de Servicio.
        """
        self.archivo_cuenta_servicio = archivo_cuenta_servicio
        self.servicio = None
        self.credenciales = None

    def conectar(self) -> bool:
        """
        Conectar a la API de Google Drive usando el archivo JSON de la Cuenta de Servicio.
        
        Returns:
            bool: True si la conexión es exitosa, False en caso contrario
        """
        print(f"Intentando conectar usando Cuenta de Servicio desde: {self.archivo_cuenta_servicio}")
        try:
            if not os.path.exists(self.archivo_cuenta_servicio):
                raise FileNotFoundError(
                    f"Archivo de Cuenta de Servicio no encontrado: {self.archivo_cuenta_servicio}"
                )
            
            # --- CAMBIO CRUCIAL: Carga directa de la Cuenta de Servicio ---
            self.credenciales = service_account.Credentials.from_service_account_file(
                self.archivo_cuenta_servicio, scopes=self.ALCANCES
            )
            # -----------------------------------------------------------
            
            # Construir el servicio
            self.servicio = build('drive', 'v3', credentials=self.credenciales)
            print("Conexión a Google Drive exitosa.")
            return True
            
        except Exception as e:
            print(f"Error conectando a Google Drive (Cuenta de Servicio): {str(e)}")
            self.servicio = None
            return False
    
    def obtener_archivos(self, id_carpeta: Optional[str] = None, tipo_archivo: Optional[str] = None, 
                     max_resultados: int = 100) -> List[Dict]:
        """
        Obtener archivos de Google Drive.
        (El cuerpo del método permanece igual, solo llama a conectar si es necesario)
        """
        if not self.servicio:
            if not self.conectar():
                return []
        
        try:
            # Construir consulta
            partes_consulta = []
            
            # 'sharedWithMe=true' o 'owner=me' puede ser necesario dependiendo de cómo
            # se compartió el archivo con la cuenta de servicio. Asumimos que la cuenta
            # de servicio tiene acceso a los archivos relevantes.
            partes_consulta.append("trashed=false")
            
            if id_carpeta:
                # Verifica si la carpeta es la raíz (MyDrive)
                if id_carpeta.lower() == 'root':
                     partes_consulta.append("'root' in parents")
                else:
                    partes_consulta.append(f"'{id_carpeta}' in parents")
            
            if tipo_archivo:
                partes_consulta.append(f"mimeType='{tipo_archivo}'")
            
            consulta = " and ".join(partes_consulta) if partes_consulta else ""
            
            print(f"Ejecutando consulta Q: {consulta}")

            # Ejecutar consulta
            resultados = self.servicio.files().list(
                q=consulta,
                pageSize=max_resultados,
                fields="nextPageToken, files(id, name, mimeType, size, modifiedTime, parents)"
            ).execute()
            
            archivos = resultados.get('files', [])
            return archivos
            
        except Exception as e:
            print(f"Error obteniendo archivos: {str(e)}")
            return []
    
    def esta_conectado(self) -> bool:
        """
        Verificar si el servicio está conectado a Google Drive.
        """
        return self.servicio is not None
    
    def descargar_archivo(self, id_archivo: str, ruta_salida: Optional[str] = None) -> bool:
        """
        Descargar un archivo de Google Drive.
        
        Args:
            id_archivo (str): ID del archivo a descargar
            ruta_salida (str, optional): Ruta local para guardar el archivo. Si es None, usa el nombre del archivo de Drive.
            
        Returns:
            bool: True si la descarga es exitosa, False en caso contrario
        """
        if not self.servicio:
            if not self.conectar():
                return False
        
        try:
            # Obtener metadatos del archivo
            metadatos_archivo = self.servicio.files().get(fileId=id_archivo).execute()
            nombre_archivo = metadatos_archivo.get('name')
            
            if not ruta_salida:
                ruta_salida = nombre_archivo
            
            # Descargar archivo
            solicitud = self.servicio.files().get_media(fileId=id_archivo)
            buffer_archivo = io.BytesIO()
            descargador = MediaIoBaseDownload(buffer_archivo, solicitud)
            
            terminado = False
            while terminado is False:
                estado, terminado = descargador.next_chunk()
            
            # Guardar en archivo
            with open(ruta_salida, 'wb') as f:
                f.write(buffer_archivo.getvalue())
            
            print(f"Archivo descargado exitosamente: {ruta_salida}")
            return True
            
        except Exception as e:
            print(f"Error descargando archivo: {str(e)}")
            return False
