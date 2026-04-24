from flask import Flask, render_template, Response, jsonify
from flask import request
import cv2
import mediapipe as mp
import serial
import time
import threading

PUERTO = 'COM4'
BAUD_RATE = 9600

app = Flask(__name__)

# EstadoDE LOS SERVOS 
state = {
    'connected': False,
    'last_tx': '0,0,0,0,0',
    'angles': [0,0,0,0,0],
    'assistant_mode': False,
    'assistant_running': False,
    'exercise_type': 'paso',
    'manual_mode': True
}

# Inicializar Serial
ser = None
try:
    ser = serial.Serial(PUERTO, BAUD_RATE, timeout=1)
    time.sleep(2)
    state['connected'] = True
except Exception:
    ser = None
    state['connected'] = False

# MediaPipe
mp_drawing = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands

cap = cv2.VideoCapture(0)

hands = mp_hands.Hands(min_detection_confidence=0.7,
                       min_tracking_confidence=0.5,
                       max_num_hands=1)

limites_servos = [
    [0, 180],
    [180, 0],
    [180, 0],
    [0, 180],
    [180, 0]
]

def process_frame(frame):
    image = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
    image.flags.writeable = False
    results = hands.process(image)
    image.flags.writeable = True
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    height, width, _ = image.shape

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_drawing.draw_landmarks(
                image,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=3),
                mp_drawing.DrawingSpec(color=(0, 200, 255), thickness=2, circle_radius=2)
            )
            dedos_estado = []
            if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x:
                dedos_estado.append(True)
            else:
                dedos_estado.append(False)
            puntas = [8, 12, 16, 20]
            nudillos = [6, 10, 14, 18]
            for i in range(4):
                if hand_landmarks.landmark[puntas[i]].y < hand_landmarks.landmark[nudillos[i]].y:
                    dedos_estado.append(True)
                else:
                    dedos_estado.append(False)

            mensaje = ""
            angles = []
            for i in range(5):
                angulo = limites_servos[i][0] if dedos_estado[i] else limites_servos[i][1]
                angles.append(angulo)
                mensaje += str(angulo)
                if i < 4:
                    mensaje += ","

            # Enviar a Arduino solo si NO está activo el modo asistente ni el modo manual
            if not state.get('assistant_mode', False) and not state.get('manual_mode', False):
                state['angles'] = angles
                state['last_tx'] = mensaje
                if ser:
                    try:
                        ser.write((mensaje + "\n").encode('utf-8'))
                    except Exception:
                        state['connected'] = False

            # Dibujar panel mínimo en el frame
            datos_texto = f"TX: {mensaje}"
            (text_width, text_height), _ = cv2.getTextSize(datos_texto, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(image,
                          (width - text_width - 20, height - text_height - 20),
                          (width - 5, height - 5),
                          (40, 40, 40), -1)
            cv2.putText(image, datos_texto, (width - text_width - 15, height - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1, cv2.LINE_AA)

    return image


def gen_frames():
    while True:
        success, frame = cap.read()
        if not success:
            continue
        frame = process_frame(frame)
        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            continue
        jpg_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpg_bytes + b'\r\n')

# -------------------- MODO ASISTENTE --------------------
assistant_thread = None

def send_angles(angles):
    msg = ",".join(str(a) for a in angles)
    state['angles'] = angles
    state['last_tx'] = msg
    if ser:
        try:
            ser.write((msg + "\n").encode('utf-8'))
        except Exception:
            state['connected'] = False

def assistant_routine():
    state['assistant_running'] = True
    try:
        open_pos = [0,0,0,0,0]
        # Limites máximos seguros por dedo (puedes ajustar)
        max_pos = [150,150,150,150,150]
        # Orden iniciando por índice
        finger_order = [1,2,3,4,0]

        def ramp_to_finger(finger_idx, target, step=10, delay=0.06):
            """Mover suavemente SOLO un dedo desde su valor actual hasta target.
            step: tamaño de paso en grados, delay: pausa entre pasos en segundos.
            """
            # Partimos de la mano abierta como base
            current_angles = open_pos.copy()
            # Tomar el último estado si existiera
            last = state.get('angles') or current_angles
            if isinstance(last, list) and len(last) == 5:
                current_angles = last.copy()
            # Asegurar que los otros dedos queden abiertos
            for i in range(5):
                if i != finger_idx:
                    current_angles[i] = open_pos[i]
            send_angles(current_angles)
            time.sleep(0.2)

            # Clamp objetivo por seguridad
            tgt = max(0, min(max_pos[finger_idx], target))
            cur = current_angles[finger_idx]
            direction = 1 if tgt > cur else -1
            while state['assistant_mode'] and cur != tgt:
                cur_next = cur + direction * step
                # evitar pasar el objetivo
                if (direction == 1 and cur_next > tgt) or (direction == -1 and cur_next < tgt):
                    cur_next = tgt
                current_angles[finger_idx] = cur_next
                send_angles(current_angles)
                cur = cur_next
                time.sleep(delay)

        while state['assistant_mode']:
            # Paso estricto y suave: mover SOLO un dedo por turno con rampas
            for f in finger_order:
                if not state['assistant_mode']:
                    break

                # 1) Asegurar mano abierta estable
                send_angles(open_pos)
                time.sleep(0.5)

                # 2) Cerrar únicamente el dedo f en rampa
                ramp_to_finger(f, max_pos[f], step=10, delay=0.06)
                if not state['assistant_mode']:
                    break
                time.sleep(0.3)

                # 3) Volver a abrir ese dedo en rampa
                ramp_to_finger(f, 0, step=10, delay=0.06)
                time.sleep(0.4)

            # Pausa entre ciclos para evitar solapamientos
            time.sleep(0.7)
    finally:
        state['assistant_running'] = False

@app.route('/assistant/start', methods=['POST'])
def assistant_start():
    state['assistant_mode'] = True
    global assistant_thread
    if assistant_thread is None or not assistant_thread.is_alive():
        assistant_thread = threading.Thread(target=assistant_routine, daemon=True)
        assistant_thread.start()
    return jsonify({'ok': True, 'assistant_mode': state['assistant_mode']})

@app.route('/assistant/stop', methods=['POST'])
def assistant_stop():
    state['assistant_mode'] = False
    # Stop limpio: mano abierta
    send_angles([0,0,0,0,0])
    return jsonify({'ok': True, 'assistant_mode': state['assistant_mode']})

@app.route('/assistant/status')
def assistant_status():
    return jsonify({
        'assistant_mode': state['assistant_mode'],
        'assistant_running': state['assistant_running'],
        'exercise_type': state['exercise_type']
    })

# Tipos de ejercicio eliminados: se mantiene solo 'paso'

# -------------------- MODO MANUAL --------------------
@app.route('/manual/start', methods=['POST'])
def manual_start():
    state['manual_mode'] = True
    state['assistant_mode'] = False  # Desactivar asistente si está activo
    return jsonify({'ok': True, 'manual_mode': state['manual_mode']})

@app.route('/manual/stop', methods=['POST'])
def manual_stop():
    state['manual_mode'] = False
    # Mano abierta al salir del modo manual
    send_angles([0,0,0,0,0])
    return jsonify({'ok': True, 'manual_mode': state['manual_mode']})

@app.route('/manual/set_finger', methods=['POST'])
def manual_set_finger():
    """Establecer el ángulo de un dedo específico"""
    if not state['manual_mode']:
        return jsonify({'ok': False, 'error': 'Modo manual no activo'})
    
    data = request.get_json()
    finger_idx = data.get('finger', 0)
    angle = data.get('angle', 0)
    
    # Validar índice y ángulo
    if finger_idx < 0 or finger_idx > 4:
        return jsonify({'ok': False, 'error': 'Índice de dedo inválido'})
    
    angle = max(0, min(180, int(angle)))
    
    # Actualizar solo el dedo especificado
    current_angles = state['angles'].copy()
    current_angles[finger_idx] = angle
    send_angles(current_angles)
    
    return jsonify({'ok': True, 'angles': state['angles']})

@app.route('/manual/set_all', methods=['POST'])
def manual_set_all():
    """Establecer todos los ángulos a la vez"""
    if not state['manual_mode']:
        return jsonify({'ok': False, 'error': 'Modo manual no activo'})
    
    data = request.get_json()
    angles = data.get('angles', [0,0,0,0,0])
    
    # Validar y clampear ángulos
    if len(angles) != 5:
        return jsonify({'ok': False, 'error': 'Se requieren 5 ángulos'})
    
    angles = [max(0, min(180, int(a))) for a in angles]
    send_angles(angles)
    
    return jsonify({'ok': True, 'angles': state['angles']})

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/status')
def status():
    return jsonify({
        'connected': state['connected'],
        'port': PUERTO,
        'angles': state['angles'],
        'last_tx': state['last_tx'],
        'assistant_mode': state['assistant_mode'],
        'manual_mode': state['manual_mode']
    })

@app.route('/close')
def close():
    try:
        cap.release()
        hands.close()
        if ser:
            ser.close()
        return 'Closed', 200
    except Exception as e:
        return str(e), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)