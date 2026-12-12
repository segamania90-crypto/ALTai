import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "codes.db")

TRANSLATIONS = {
    "P0301": ("Обнаружены пропуски зажигания в цилиндре 1",
              "Fallo de encendido detectado en el cilindro 1"),
    "P0300": ("Обнаружены пропуски зажигания в случайных или нескольких цилиндрах",
              "Fallos de encendido aleatorios o en varios cilindros detectados"),
    "P0171": ("Система слишком бедная (банк 1)",
              "Sistema demasiado pobre (banco 1)"),
    "P0172": ("Система слишком богатая (банк 1)",
              "Sistema demasiado rico (banco 1)"),
    "P0420": ("Эффективность катализатора ниже порога (банк 1)",
              "Eficiencia del catalizador por debajo del umbral (banco 1)"),
    "P0117": ("Цепь датчика температуры охлаждающей жидкости: низкий уровень сигнала",
              "Circuito del sensor de temperatura del refrigerante: señal baja"),
    "P0118": ("Цепь датчика температуры охлаждающей жидкости: высокий уровень сигнала",
              "Circuito del sensor de temperatura del refrigerante: señal alta"),
    "P0442": ("Обнаружена утечка в системе улавливания паров топлива (малая утечка)",
              "Fuga detectada en el sistema de emisiones evaporativas (fuga pequeña)"),
    "P0217": ("Перегрев охлаждающей жидкости двигателя",
              "Temperatura excesiva del refrigerante del motor"),
    "P0562": ("Низкое напряжение в системе",
              "Tensión del sistema baja"),
}

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

for code, (ru, es) in TRANSLATIONS.items():
    cursor.execute(
        "UPDATE dtc_codes SET description_ru = ?, description_es = ? WHERE code = ?",
        (ru, es, code),
    )
    if cursor.rowcount == 0:
        print(code, "- НЕ НАЙДЕН в базе")
        continue
    cursor.execute("SELECT description FROM dtc_codes WHERE code = ?", (code,))
    print(f"{code}\n  EN: {cursor.fetchone()[0]}\n  RU: {ru}\n  ES: {es}")

conn.commit()
conn.close()