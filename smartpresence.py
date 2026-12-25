
import serial
import mysql.connector
from datetime import datetime
import time

# ==========================================
# 1. CONFIGURACOES
# ==========================================

PORTA_ARDUINO = "COM3"
VELOCIDADE = 9600

arduino = None
cursor = None
banco = None

# ==========================================
# 2. CONEXAO COM MYSQL
# ==========================================

try:

    banco = mysql.connector.connect(
        host="localhost",
        user="root",
        password="**********",
        database="smartpresence"
    )

    cursor = banco.cursor()

    print("[MYSQL] Conexao realizada com sucesso!")

except mysql.connector.Error as erro:

    print("[ERRO MYSQL]", erro)
    raise SystemExit

# ==========================================
# 3. CONEXAO COM ARDUINO
# ==========================================

try:

    arduino = serial.Serial(
        PORTA_ARDUINO,
        VELOCIDADE,
        timeout=1
    )

    time.sleep(2)
    arduino.reset_input_buffer()

    print("[ARDUINO] Conectado com sucesso!")

except serial.SerialException as erro:

    print("[ERRO ARDUINO]", erro)

    cursor.close()
    banco.close()

    raise SystemExit

# ==========================================
# 4. REGISTRAR PRESENCA
# ==========================================

def registrar_presenca(uid):

    try:

        # Normalizar UID

        uid = uid.replace(" ", "").upper()

        # Identificar aluno

        sql = """
        SELECT
            c.situacao,
            a.id,
            a.nome,
            a.matricula,
            t.nome
        FROM cartao_rfid c

        INNER JOIN aluno a
            ON c.aluno_id = a.id

        LEFT JOIN turma t
            ON a.turma_id = t.id

        WHERE REPLACE(UPPER(c.uid), ' ', '') = %s
        """

        cursor.execute(sql, (uid,))

        resultado = cursor.fetchone()

        if resultado is None:

            print("\n================================")
            print("[ERRO] CARTAO NAO CADASTRADO!")
            print("UID:", uid)
            print("================================\n")

            return False

        situacao = resultado[0]
        aluno_id = resultado[1]
        nome = resultado[2]
        matricula = resultado[3]
        turma = resultado[4]

        # Verificar se o cartao esta ativo

        if situacao.lower() != "ativo":

            print("\n================================")
            print("[ERRO] CARTAO INATIVO!")
            print("Aluno:", nome)
            print("UID:", uid)
            print("================================\n")

            return False

        # VERIFICAR SOMENTE NA TABELA PRESENCA

        sql = """
        SELECT id
        FROM presenca
        WHERE aluno_id = %s
        AND DATE(data_hora) = CURDATE()
        LIMIT 1
        """

        cursor.execute(sql, (aluno_id,))

        registro = cursor.fetchone()

        if registro:

            print("\n================================")
            print("       SMARTPRESENCE")
            print("================================")
            print("Aluno:", nome)
            print("Presenca ja registrada hoje!")
            print("================================\n")

            return False

        # Capturar um unico horario para as duas tabelas

        horario_atual = datetime.now()

        # Registrar nas duas tabelas

        sql_presenca = """
        INSERT INTO presenca (aluno_id, data_hora)
        VALUES (%s, %s)
        """

        sql_registros = """
        INSERT INTO registros (aluno_id, data_hora)
        VALUES (%s, %s)
        """

        cursor.execute(
            sql_presenca,
            (aluno_id, horario_atual)
        )

        cursor.execute(
            sql_registros,
            (aluno_id, horario_atual)
        )

        # Confirmar as duas insercoes juntas

        banco.commit()

        # Confirmacao

        print("\n================================")
        print("       SMARTPRESENCE")
        print("================================")
        print("O ALUNO ESTA PRESENTE!")
        print("--------------------------------")
        print("Nome:", nome)
        print("Matricula:", matricula)
        print("Turma:", turma)
        print("UID:", uid)
        print("Horario:", horario_atual.strftime("%H:%M:%S"))
        print("--------------------------------")
        print("[OK] Presenca registrada!")
        print("[OK] Historico atualizado!")
        print("================================\n")

        return True

    except mysql.connector.Error as erro:

        banco.rollback()

        print("[ERRO MYSQL]", erro)
        print("[MYSQL] Nenhuma das duas insercoes foi confirmada.")

        return False

# ==========================================
# 5. RECEBER UID DO ARDUINO
# ==========================================

print("\n================================")
print("       SMARTPRESENCE")
print("================================")
print("Sistema iniciado!")
print("Aguardando cartao RFID...")
print("--------------------------------")
print("Para reiniciar: CTRL + C")
print("================================\n")

try:

    while True:

        if arduino.in_waiting > 0:

            mensagem = arduino.readline().decode(
                "utf-8",
                errors="ignore"
            ).strip().upper()

            if mensagem.startswith("UID:"):

                uid = mensagem[4:].strip()

                if uid:

                    print("[RFID] Cartao identificado:", uid)

                    # Consultar banco e validar aluno

                    autorizado = registrar_presenca(uid)

                    # Enviar resposta ao Arduino

                    if autorizado:

                        arduino.write(b"ABRIR\n")

                        print("[CATRACA] Autorizacao enviada!")
                        print("[CATRACA] Abrindo catraca...")

                    else:

                        arduino.write(b"NEGADO\n")

                        print("[CATRACA] Acesso negado!")
                        print("[CATRACA] Catraca permanece fechada.")

except KeyboardInterrupt:

    print("\n[SMARTPRESENCE] Reinicializacao manual solicitada.")
    print("[SMARTPRESENCE] Encerrando sistema...")

except serial.SerialException as erro:

    print("[ERRO SERIAL]", erro)

finally:

    # Encerrar conexoes com seguranca

    if arduino is not None and arduino.is_open:
        arduino.close()

    if cursor is not None:
        cursor.close()

    if banco is not None and banco.is_connected():
        banco.close()

    print("[SMARTPRESENCE] Conexoes encerradas.")
    print("[SMARTPRESENCE] Dados do MySQL preservados.")
