# SmartPresence 🎓📡

Sistema automatizado de controle de presença e acesso escolar desenvolvido para a Feira de Robótica (nota **8,5**), integrando **Arduino Uno (RFID + Servo + LED + Buzzer)**, **Python** e **MySQL 8.0**.

## Como funciona
1. O aluno aproxima o cartão RFID do leitor conectado ao **Arduino Uno**.
2. O Arduino envia o `UID` via comunicação serial para o script **Python**.
3. O Python valida no **MySQL** se o cartão existe, está `ativo` e se o aluno ainda não registrou presença hoje.
4. Se autorizado, grava simultaneamente em `presenca` e `registros` (usando transação com `commit`/`rollback`) e envia `ABRIR` para o Arduino acionar o servo da catraca por 3 segundos. Caso contrário, envia `NEGADO`.

## Estrutura do Banco de Dados (`smartpresence`)
- `turma`: turmas e ano letivo.
- `aluno`: cadastro dos alunos vinculado à turma (`matricula` única).
- `cartao_rfid`: vínculo do `UID` único do cartão com o aluno e status (`ativo`/`desativo`).
- `presenca`: registro de presença diária (evita duplicação no mesmo dia).
- `registros`: histórico completo de acessos.
- `vw_registros`: *View* consolidada com `INNER JOIN` entre `registros`, `aluno` e `turma`.

## Tecnologias utilizadas
- **Hardware:** Arduino Uno, módulo RFID-RC522 (`MFRC522`), Servo motor, LED e Buzzer.
- **Backend / Integração:** Python (`pyserial`, `mysql-connector-python`).
- **Banco de Dados:** MySQL 8.0.

## Como executar
1. Importe o arquivo `smartpresence_schema.sql` no MySQL 8.0.
2. Carregue o código `.ino` no Arduino Uno com as bibliotecas `MFRC522` e `Servo`.
3. Configure a porta serial (`COM3`) e a senha do MySQL no `smartpresence.py`.
4. Execute `python smartpresence.py`.