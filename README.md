
## ⚙️ Requisitos

- Python >= 3.11 (gestionado con `pyenv`)
- [Poetry](https://python-poetry.org/docs/)
- [gdown](https://github.com/wkentaro/gdown) para descargar archivos desde Google Drive

## 🚀 Instalación

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/tuusuario/tu-repo.git
   cd tu-repo

2. **Instalar poetry y correr el venv**
   ```bash
   python -m venv ~/.venvs/poetry-env
   source ~/.venvs/poetry-env/bin/activate
   ```
    o si usas Windows:
    ```bash
    python -m venv %USERPROFILE%\.venvs\poetry-env
    .\%USERPROFILE%\.venvs\poetry-env\Scripts\activate
    ```
      ```bash
   pip install poetry
   ```
   
3. **Instalar dependencias:**
   ```bash
    poetry install
    ```
  
4. **establecer variables de entorno**
 
5. **crear carpeta ./data fuera del src**
   
6. **Correr el proyecto:**
   ```bash
   poetry run python main.py
   ```