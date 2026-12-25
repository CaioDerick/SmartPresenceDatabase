#include <SPI.h>
#include <MFRC522.h>
#include <Servo.h>

// Pinos do leitor RFID
#define SDA_PIN 10
#define RST_PIN 9

// Pinos dos componentes
#define LED_PIN 7
#define BUZZER_PIN 8
#define SERVO_PIN 6

// Criar leitor RFID
MFRC522 leitor(SDA_PIN, RST_PIN);

// Criar servo da catraca
Servo catraca;

// Controle de funcionamento
bool cartaoPresente = false;

unsigned long ultimaVerificacao = 0;
const unsigned long intervalo = 200;

// =================================
// CONTROLE DA CATRACA
// =================================

const int anguloFechado = 90;
const int anguloAberto = 0;

const unsigned long tempoAberto = 3000;

bool catracaAberta = false;
unsigned long momentoAbertura = 0;

// Atualizar LED
void atualizarLED() {
  if (cartaoPresente) {
    digitalWrite(LED_PIN, HIGH);
  } else {
    digitalWrite(LED_PIN, LOW);
  }
}

// Emitir sinal sonoro
void emitirSom() {
  tone(BUZZER_PIN, 2000);
  delay(150);
  noTone(BUZZER_PIN);
}

// =================================
// RECEBER AUTORIZACAO DO PYTHON
// =================================


void verificarCatraca() {

  // Receber comandos do Python
  while (Serial.available() > 0) {

    String comando = Serial.readStringUntil('\n');
    comando.trim();

    if (comando == "ABRIR") {

      catraca.write(anguloAberto);

      catracaAberta = true;
      momentoAbertura = millis();

      Serial.println("[CATRACA] ABERTA");
    }

    else if (comando == "NEGADO") {

      Serial.println("[CATRACA] ACESSO NEGADO");
    }
  }

  // Fechamento automatico independente da leitura serial
  if (catracaAberta) {

    if (millis() - momentoAbertura >= tempoAberto) {

      catraca.write(anguloFechado);

      catracaAberta = false;

      Serial.println("[CATRACA] FECHADA");
    }
  }
}


void setup() {
  Serial.begin(9600);

  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  digitalWrite(LED_PIN, LOW);
  noTone(BUZZER_PIN);

  SPI.begin();
  leitor.PCD_Init();

  // Inicializar catraca fechada
  catraca.attach(SERVO_PIN);
  catraca.write(anguloFechado);

  Serial.println("==============================");
  Serial.println("       SMARTPRESENCE");
  Serial.println("==============================");
  Serial.println("Sistema iniciado!");
  Serial.println("Aproxime um cartao.");
}

void loop() {

  // =================================
  // 1. ACIONAMENTO PELO RFID
  // =================================

  if (!cartaoPresente) {

    if (leitor.PICC_IsNewCardPresent() &&
        leitor.PICC_ReadCardSerial()) {

      Serial.println();
      Serial.println("[RFID] CARTAO APROXIMADO");

      Serial.print("UID: ");

      for (byte i = 0; i < leitor.uid.size; i++) {
        if (leitor.uid.uidByte[i] < 0x10) {
          Serial.print("0");
        }

        Serial.print(leitor.uid.uidByte[i], HEX);
        Serial.print(" ");
      }

      Serial.println();

      cartaoPresente = true;

      atualizarLED();
      emitirSom();

      leitor.PICC_HaltA();
      leitor.PCD_StopCrypto1();

      ultimaVerificacao = millis();
    }
  }

  // =================================
  // 2. VERIFICAR AFASTAMENTO DO RFID
  // =================================

  else {

    if (millis() - ultimaVerificacao >= intervalo) {

      ultimaVerificacao = millis();

      byte bufferATQA[2];
      byte tamanho = sizeof(bufferATQA);

      MFRC522::StatusCode status =
        leitor.PICC_WakeupA(bufferATQA, &tamanho);

      if (status == MFRC522::STATUS_OK) {

        if (leitor.PICC_ReadCardSerial()) {
          leitor.PICC_HaltA();
        }

      } else {

        Serial.println("[RFID] CARTAO AFASTADO");

        cartaoPresente = false;

        atualizarLED();
      }
    }
  }

  // =================================
  // 3. CONTROLE DA CATRACA
  // =================================

  verificarCatraca();
}