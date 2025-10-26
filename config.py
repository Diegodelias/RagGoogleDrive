import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()


class Config:
    """Configuración de la aplicación"""
    
    # Configuraciones de Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'tu-clave-secreta-aqui')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    
    # Configuraciones de Google Drive
    GOOGLE_DRIVE_FOLDER_ID = os.getenv('GOOGLE_DRIVE_FOLDER_ID')
    GOOGLE_CREDENTIALS_FILE = os.getenv('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
    
    # Configuraciones del modelo de IA
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    AI_MODEL = os.getenv('AI_MODEL', 'gpt-3.5-turbo')
    TEMPERATURE = float(os.getenv('TEMPERATURE', '0.7'))
    
    # Configuraciones de la base de datos vectorial
    VECTOR_DB_PATH = os.getenv('VECTOR_DB_PATH', 'vector_db')
    CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', '1000'))
    CHUNK_OVERLAP = int(os.getenv('CHUNK_OVERLAP', '200'))
    
    # Configuraciones de procesamiento de documentos
    SUPPORTED_EXTENSIONS = ['.pdf', '.txt', '.docx', '.md']
    MAX_FILE_SIZE = int(os.getenv('MAX_FILE_SIZE', '10485760'))  # 10MB
    
    # Configuraciones de la interfaz web
    MAX_RESULTS = int(os.getenv('MAX_RESULTS', '5'))