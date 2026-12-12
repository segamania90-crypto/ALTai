import obd
from serial.tools import list_ports

EMULATOR = "socket://127.0.0.1:35000"


def list_serial_ports():
    """Список COM-портов компьютера, например ['COM3', 'COM5']."""
    return [p.device for p in list_ports.comports()]


def connect_to_car(port=EMULATOR):
    """Возвращает (connection, reason).
    port: EMULATOR или имя COM-порта (например "COM3").
    reason: "ok" - подключено;
            "no_adapter" - адаптер или порт не найден;
            "no_car" - адаптер найден, но машина не отвечает
                       (например, выключено зажигание)."""
    try:
        if port == EMULATOR:
            connection = obd.OBD(port, baudrate=38400)
        else:
            connection = obd.OBD(port)  # скорость определяется автоматически
    except Exception:
        return None, "no_adapter"
    if connection.is_connected():
        return connection, "ok"
    status = connection.status()
    connection.close()
    if status == obd.OBDStatus.ELM_CONNECTED:
        return None, "no_car"
    return None, "no_adapter"