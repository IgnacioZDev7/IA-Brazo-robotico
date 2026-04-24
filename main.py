import cv2
import mediapipe as mp
import serial
import time

# --- CONFIGURACIÓN ---
# CAMBIA ESTO POR TU PUERTO ARDUINO (En Windows suele ser COM3, COM4, etc.)
PUERTO = 'COM4' 
BAUD_RATE = 9600

# Inicializar comunicación Serial
try:
    ser = serial.Serial(PUERTO, BAUD_RATE, timeout=1)
    time.sleep(2) # Esperar a que Arduino se reinicie
    print(f"Conectado a {PUERTO}")
except:
    print(f"Error: No se pudo conectar al puerto {PUERTO}. Verifica la conexión.")
    exit()

# Inicializar MediaPipe
mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

# Lógica de tus servos (Basada en tu código Arduino)
# Formato: [Abierto, Cerrado]
limites_servos = [
    [0, 180],   # Pulgar (Pin 2)
    [180, 0],   # Indice (Pin 3) - Invertido
    [180, 0],   # Medio (Pin 4) - Invertido
    [0, 180],   # Anular (Pin 5)
    [180, 0]    # Meñique (Pin 6) - Invertido
]

# Configurar cámara
cap = cv2.VideoCapture(0)

with mp_hands.Hands(
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5,
    max_num_hands=1) as hands:

    while cap.isOpened():
        success, image = cap.read()
        if not success:
            continue

        # Convertir color BGR a RGB para MediaPipe
        image = cv2.cvtColor(cv2.flip(image, 1), cv2.COLOR_BGR2RGB)
        image.flags.writeable = False
        results = hands.process(image)

        # Dibujar anotaciones
        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        
        # Obtener dimensiones de la imagen
        height, width, _ = image.shape

        angulos_a_enviar = [0, 0, 0, 0, 0] # Lista temporal

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Dibujar landmarks con estilo personalizado
                mp_drawing.draw_landmarks(
                    image, 
                    hand_landmarks, 
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=3),
                    mp_drawing.DrawingSpec(color=(0, 200, 255), thickness=2, circle_radius=2)
                )
                
                # --- LÓGICA DE DETECCIÓN DE DEDOS ---
                
                # Puntos de referencia (Landmarks):
                # Pulgar: 4, Indice: 8, Medio: 12, Anular: 16, Meñique: 20
                
                dedos_estado = [] 
                
                # 1. Pulgar (Comparamos coordenada X del punto 4 con el 3)
                # Nota: Esto varía si es mano izquierda o derecha. Asumimos mano derecha frente a cámara.
                if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
                    dedos_estado.append(True) # Abierto
                else:
                    dedos_estado.append(False) # Cerrado

                # 2. Otros 4 dedos (Comparamos coordenada Y: Punta vs Nudillo)
                # Si la punta está más arriba (valor Y menor) que el nudillo, está abierto.
                puntas = [8, 12, 16, 20]
                nudillos = [6, 10, 14, 18]
                
                for i in range(4):
                    if hand_landmarks.landmark[puntas[i]].y < hand_landmarks.landmark[nudillos[i]].y:
                        dedos_estado.append(True) # Abierto
                    else:
                        dedos_estado.append(False) # Cerrado

                # --- MAPEO A SERVOS ---
                mensaje = ""
                for i in range(5):
                    if dedos_estado[i]: # Si está abierto
                        angulo = limites_servos[i][0]
                    else: # Si está cerrado
                        angulo = limites_servos[i][1]
                    
                    mensaje += str(angulo)
                    if i < 4:
                        mensaje += ","
                
                # Enviar datos a Arduino (Ejemplo: "0,180,180,0,180\n")
                mensaje += "\n"
                ser.write(mensaje.encode('utf-8'))
                
                # --- INTERFAZ MEJORADA ---
                
                # Panel lateral izquierdo con información
                panel_width = 250
                overlay = image.copy()
                cv2.rectangle(overlay, (0, 0), (panel_width, height), (40, 40, 40), -1)
                cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)
                
                # Título principal
                cv2.putText(image, "CONTROL BRAZO", (15, 35), 
                            cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)
                cv2.putText(image, "ROBOTICO", (15, 65), 
                            cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)
                
                # Línea separadora
                cv2.line(image, (15, 80), (panel_width - 15, 80), (0, 255, 255), 2)
                
                # Estado de conexión
                cv2.putText(image, "Estado:", (15, 110), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA)
                cv2.circle(image, (130, 105), 6, (0, 255, 0), -1)
                cv2.putText(image, "CONECTADO", (145, 112), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 0), 1, cv2.LINE_AA)
                
                # Puerto
                cv2.putText(image, f"Puerto: {PUERTO}", (15, 135), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1, cv2.LINE_AA)
                
                # Línea separadora
                cv2.line(image, (15, 150), (panel_width - 15, 150), (100, 100, 100), 1)
                
                # Estados de los dedos con iconos
                nombres_dedos = ["Pulgar", "Indice", "Medio", "Anular", "Meñique"]
                angulos = mensaje.strip().split(',')
                
                y_pos = 180
                for i, (nombre, estado) in enumerate(zip(nombres_dedos, dedos_estado)):
                    # Nombre del dedo
                    cv2.putText(image, nombre, (15, y_pos), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
                    
                    # Indicador visual (círculo)
                    color = (0, 255, 0) if estado else (0, 100, 255)
                    cv2.circle(image, (120, y_pos - 5), 5, color, -1)
                    
                    # Ángulo
                    cv2.putText(image, f"{angulos[i]}°", (135, y_pos), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 200, 200), 1, cv2.LINE_AA)
                    
                    y_pos += 30
                
                # Línea separadora inferior
                cv2.line(image, (15, y_pos + 10), (panel_width - 15, y_pos + 10), (100, 100, 100), 1)
                
                # Instrucciones
                cv2.putText(image, "Presiona ESC", (15, y_pos + 40), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1, cv2.LINE_AA)
                cv2.putText(image, "para salir", (15, y_pos + 60), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1, cv2.LINE_AA)
                
                # Indicador de datos enviados (esquina inferior derecha)
                datos_texto = f"TX: {mensaje.strip()}"
                (text_width, text_height), _ = cv2.getTextSize(datos_texto, cv2.FONT_HERSHEY_SIMPLEX, 0.4, 1)
                cv2.rectangle(image, 
                              (width - text_width - 20, height - text_height - 20), 
                              (width - 5, height - 5), 
                              (40, 40, 40), -1)
                cv2.putText(image, datos_texto, (width - text_width - 15, height - 12), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1, cv2.LINE_AA)
        
        else:
            # Si no se detecta mano
            panel_width = 250
            overlay = image.copy()
            cv2.rectangle(overlay, (0, 0), (panel_width, height), (40, 40, 40), -1)
            cv2.addWeighted(overlay, 0.7, image, 0.3, 0, image)
            
            cv2.putText(image, "CONTROL BRAZO", (15, 35), 
                        cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(image, "ROBOTICO", (15, 65), 
                        cv2.FONT_HERSHEY_DUPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)
            
            # Mensaje de espera
            cv2.putText(image, "Esperando", (width//2 - 80, height//2 - 10), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2, cv2.LINE_AA)
            cv2.putText(image, "deteccion de mano...", (width//2 - 140, height//2 + 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1, cv2.LINE_AA)

        cv2.imshow('Control Brazo Robotico - Sistema de Vision', image)
        
        if cv2.waitKey(5) & 0xFF == 27: # Presiona ESC para salir
            break

cap.release()
cv2.destroyAllWindows()
ser.close()