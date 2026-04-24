# 🦾 Brazo Robótico Controlado por Gestos (MediaPipe)

Este proyecto permite controlar un brazo robótico de 5 dedos en tiempo real utilizando visión por computadora. Mediante la cámara de tu PC, el sistema detecta los movimientos de la mano y los traduce a ángulos para servos controlados por un Arduino.

---

## 🚀 Características

- **Detección de Mano en Tiempo Real:** Utiliza MediaPipe para un seguimiento preciso de 21 puntos de referencia de la mano.
- **Doble Interfaz:**
  - **Escritorio (`main.py`):** Interfaz optimizada con OpenCV para baja latencia.
  - **Web (`app.py`):** Panel de control basado en Flask con streaming de video y modos manual/asistente.
- **Comunicación Serial:** Protocolo eficiente para enviar datos a Arduino.
- **Indicadores Visuales:** Feedback en pantalla sobre el estado de cada dedo y la conexión.

---

## 🛠️ Requisitos

### Hardware

- Cámara Web (integrada o USB).
- Brazo Robótico de 5 servos.
- Arduino (Uno, Nano, Mega, etc.).

### Software

- Python 3.8 o superior.
- Arduino IDE (para cargar el código al microcontrolador).

---

## 📦 Instalación y Configuración

Sigue estos pasos para configurar el entorno profesionalmente:

1. **Clonar el repositorio:**

   ```bash
   git clone https://github.com/TU_USUARIO/Brazo-Robotic-MediaPipe.git
   cd Brazo-Robotic-MediaPipe
   ```

2. **Crear un entorno virtual:**

   ```bash
   python -m venv .venv
   ```

3. **Activar el entorno:**
   - **Windows:**
     ```bash
     .\.venv\Scripts\activate
     ```
   - **Linux/Mac:**
     ```bash
     source .venv/bin/activate
     ```
   - **RECOMENDADO:**
   ```
   source .venv/Scripts/activate
   ```
4. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```

---

## 🎮 Uso

1. **Conecta tu Arduino** al puerto USB.
2. **Verifica el puerto COM** en `main.py` o `app.py` (por defecto `COM4`).
3. **Ejecuta la versión de escritorio:**
   ```bash
   python main.py
   ```
4. **O ejecuta la versión Web:**
   ```bash
   python app.py
   ```
   Luego abre tu navegador en `http://localhost:5000`.

_Presiona `ESC` para salir de la aplicación de escritorio._

---

## 📂 Estructura del Proyecto

- `main.py`: Aplicación principal de visión por computadora.
- `app.py`: Servidor web Flask con interfaz interactiva.
- `requirements.txt`: Lista de dependencias del proyecto.
- `.gitignore`: Configuración para mantener el repositorio limpio.
- `templates/`: Archivos HTML para la interfaz web.

---

## 🤝 Contribuciones

¡Las contribuciones son bienvenidas! Si tienes ideas para mejorar la precisión del seguimiento o añadir nuevas funciones, no dudes en abrir un **Pull Request**.

---

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. ¡Siéntete libre de usarlo y mejorarlo!
