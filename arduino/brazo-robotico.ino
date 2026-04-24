/*
 * Brazo Robótico - Control por Serial
 * Recibe 5 ángulos separados por coma desde Python (app.py / main.py)
 * Formato esperado: "angulo0,angulo1,angulo2,angulo3,angulo4\n"
 *
 * Pines de servos:
 *   Pin 2 -> Pulgar
 *   Pin 3 -> Índice
 *   Pin 4 -> Medio
 *   Pin 5 -> Anular
 *   Pin 6 -> Meñique
 */

#include <Servo.h>

#define NUM_SERVOS 5
#define BAUD_RATE  9600

// Pines donde están conectados los servos
const int servoPins[NUM_SERVOS] = {2, 3, 4, 5, 6};

Servo servos[NUM_SERVOS];

// Buffer para leer la línea serial
String inputBuffer = "";

void setup() {
  Serial.begin(BAUD_RATE);

  for (int i = 0; i < NUM_SERVOS; i++) {
    servos[i].attach(servoPins[i]);
    servos[i].write(0); // Posición inicial: mano abierta
  }
}

void loop() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();

    if (c == '\n') {
      // Línea completa recibida, procesar
      processInput(inputBuffer);
      inputBuffer = "";
    } else if (c != '\r') {
      inputBuffer += c;
    }
  }
}

void processInput(String data) {
  // Espera formato: "ang0,ang1,ang2,ang3,ang4"
  int angles[NUM_SERVOS];
  int idx = 0;
  int startPos = 0;

  for (int i = 0; i < (int)data.length() && idx < NUM_SERVOS; i++) {
    if (data.charAt(i) == ',') {
      angles[idx] = constrain(data.substring(startPos, i).toInt(), 0, 180);
      idx++;
      startPos = i + 1;
    }
  }

  // Último valor (después de la última coma)
  if (idx < NUM_SERVOS) {
    angles[idx] = constrain(data.substring(startPos).toInt(), 0, 180);
    idx++;
  }

  // Solo aplicar si recibimos los 5 valores
  if (idx == NUM_SERVOS) {
    for (int i = 0; i < NUM_SERVOS; i++) {
      servos[i].write(angles[i]);
    }
  }
}
