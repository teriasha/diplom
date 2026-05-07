"""
Bluetooth Mesh Messenger — демонстрация протокола
=================================================
Топология:

  Вероника ─── Ретранслятор-1 ··· Ретранслятор-2 ─── Алиса
  Маша     ───/                                   \── Лиза

  ···  = разрыв сети (восстанавливается в Фазе 3)

Сценарий:
  1. Вероника и Маша отправляют зашифрованные сообщения
  2. Ретранслятор-1 ↔ Ретранслятор-2 — РАЗРЫВ, пакеты ждут
  3. Соединение восстанавливается — пакеты летят дальше
  4. Алиса и Лиза расшифровывают и получают сообщения
"""

from simulator.network import Network
from node.node import Node
from node.storage import MAX_STORAGE_SIZE

SEP = "─" * 62
ALL_NODES = []   # заполняется после создания узлов


def banner(title: str):
    print(f"\n  {'─'*62}")
    print(f"  {title}")
    print(f"  {'─'*62}")


def print_buffers(label: str):
    print(f"\n  Буферы узлов  [{label}]")
    for n in ALL_NODES:
        s = n.storage.size()
        bar = "█" * s + "░" * (MAX_STORAGE_SIZE - s)
        # показываем только первые 20 символов шкалы для читаемости
        bar_short = "█" * s + "░" * min(20 - s, 20)
        pct = int(s / MAX_STORAGE_SIZE * 100)
        print(f"  {n.name:20s}  {s:2d}/{MAX_STORAGE_SIZE}  [{bar_short}]  {pct}%")


# ─────────────────────────────────────────────
# 1. УЗЛЫ И СЕТЬ
# ─────────────────────────────────────────────

network = Network()

veronika = Node("Вероника")
relay1   = Node("Ретранслятор-1")
relay2   = Node("Ретранслятор-2")
alisa    = Node("Алиса")
masha    = Node("Маша")
liza     = Node("Лиза")

for n in [veronika, relay1, relay2, alisa, masha, liza]:
    network.add_node(n)

ALL_NODES.extend([veronika, relay1, relay2, alisa, masha, liza])

# Всё кроме критического звена Р1↔Р2
network.connect("Вероника",      "Ретранслятор-1")
network.connect("Маша",          "Ретранслятор-1")
network.connect("Ретранслятор-2","Алиса")
network.connect("Ретранслятор-2","Лиза")

# ─────────────────────────────────────────────
# 2. HANDSHAKE — обмен публичными ключами
#    (X25519 Diffie-Hellman + HKDF → сессионный ключ)
# ─────────────────────────────────────────────

banner("ФАЗА 1 / HANDSHAKE  (X25519 + HKDF)")
print()
print("  Вероника  ←→  Алиса   : обмен ключами...")
veronika.initiate_handshake(alisa)
print("  Готово. Сессионный ключ Вероника↔Алиса установлен.")
print()
print("  Маша  ←→  Лиза        : обмен ключами...")
masha.initiate_handshake(liza)
print("  Готово. Сессионный ключ Маша↔Лиза установлен.")

# ─────────────────────────────────────────────
# 3. ОТПРАВКА — сеть между Р1 и Р2 разорвана
#    Пакеты фрагментируются, шифруются (ChaCha20-Poly1305)
#    и застревают в хранилище Ретранслятора-1
# ─────────────────────────────────────────────

banner("ФАЗА 2 / ОТПРАВКА  (сеть РАЗОРВАНА: Р1 ··· Р2)")

msg_veronika = "Привет, Алиса! Это сообщение дошло через ретрансляторы после разрыва сети."
msg_masha    = "Лиза, привет! Параллельная доставка через mesh — всё работает."

print()
print(f"  Вероника  →  Алиса   : «{msg_veronika}»")
veronika.send("Алиса", msg_veronika)

print()
print(f"  Маша  →  Лиза        : «{msg_masha}»")
masha.send("Лиза", msg_masha)

print()
stored = len(relay1.storage.get_all())
print(f"  Пакеты в хранилище Ретранслятора-1: {stored} шт.")
print(f"  Алиса получила: {len(alisa.inbox)}  |  Лиза получила: {len(liza.inbox)}")
print("  → Сообщения ждут восстановления канала.")
print_buffers("до восстановления")

# ─────────────────────────────────────────────
# 4. ВОССТАНОВЛЕНИЕ — соединяем Р1↔Р2
#    flush_storage() автоматически досылает накопленные пакеты
# ─────────────────────────────────────────────

banner("ФАЗА 3 / ВОССТАНОВЛЕНИЕ СЕТИ  (Р1 ←─→ Р2)")
print()
print("  Соединение Ретранслятор-1 ↔ Ретранслятор-2 восстановлено.")
print("  Пакеты автоматически пересылаются к адресатам...")

network.connect("Ретранслятор-1", "Ретранслятор-2")

print_buffers("после доставки")
# Сообщения уже распечатаны баннерами в момент расшифровки.
# Финальная сводка:

banner("ИТОГ")
print()

if alisa.inbox:
    for m in alisa.inbox:
        print(f"  Алиса расшифровала  : «{m['text']}»")
else:
    print("  [!] Алиса не получила сообщение")

print()

if liza.inbox:
    for m in liza.inbox:
        print(f"  Лиза расшифровала   : «{m['text']}»")
else:
    print("  [!] Лиза не получила сообщение")

print()
if alisa.inbox and liza.inbox:
    print("  [OK] Оба сообщения доставлены и расшифрованы после восстановления сети.")
else:
    print("  [FAIL] Не все сообщения доставлены!")

print(f"\n  {'─'*62}\n")
