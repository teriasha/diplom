from config import DEBUG

# Максимум пакетов на одном узле.
# При заполнении самый старый вытесняется (FIFO).
MAX_STORAGE_SIZE = 50


class Storage:
    def __init__(self):
        # Порядок вставки важен: dict в Python 3.7+ сохраняет порядок,
        # поэтому first-inserted = oldest для FIFO-вытеснения.
        self.buffer = {}  # (packet_id, frag_idx) → entry dict

    def _make_key(self, packet):
        return (packet.packet_id, packet.fragment_index)

    def add(self, packet, from_node=None):
        key = self._make_key(packet)
        if key in self.buffer:
            return

        # FIFO-вытеснение: если полно — удаляем самый старый пакет
        if len(self.buffer) >= MAX_STORAGE_SIZE:
            oldest_key = next(iter(self.buffer))
            old = self.buffer.pop(oldest_key)
            if DEBUG:
                p = old['packet']
                print(f"[STORAGE] EVICT (full) pkt={p.packet_id} frag={p.fragment_index}")

        self.buffer[key] = {
            'packet': packet,
            'from_node': from_node,
            'forwarded_to': set()
        }
        if DEBUG:
            print(f"[STORAGE] + pkt={packet.packet_id} frag={packet.fragment_index}  "
                  f"({len(self.buffer)}/{MAX_STORAGE_SIZE})")

    def cleanup_expired(self, max_hops: int):
        """Удаляет пакеты, которые больше не могут быть пересланы (hop >= max_hops)."""
        expired = [k for k, e in self.buffer.items()
                   if e['packet'].hop_count >= max_hops]
        for k in expired:
            if DEBUG:
                p = self.buffer[k]['packet']
                print(f"[STORAGE] EXPIRE pkt={p.packet_id} frag={p.fragment_index} hop={p.hop_count}")
            del self.buffer[k]
        return len(expired)

    def mark_forwarded(self, packet, neighbor_id: str):
        key = self._make_key(packet)
        if key in self.buffer:
            self.buffer[key]['forwarded_to'].add(neighbor_id)

    def already_forwarded_to(self, packet, neighbor_id: str) -> bool:
        key = self._make_key(packet)
        if key in self.buffer:
            return neighbor_id in self.buffer[key]['forwarded_to']
        return False

    def get_from_node(self, packet):
        key = self._make_key(packet)
        if key in self.buffer:
            return self.buffer[key]['from_node']
        return None

    def remove(self, packet):
        key = self._make_key(packet)
        if key in self.buffer:
            del self.buffer[key]
            if DEBUG:
                print(f"[STORAGE] - pkt={packet.packet_id} frag={packet.fragment_index}")

    def get_all(self):
        return [entry['packet'] for entry in self.buffer.values()]

    def has(self, packet):
        return self._make_key(packet) in self.buffer

    def size(self):
        return len(self.buffer)

    def clear(self):
        self.buffer.clear()
        if DEBUG:
            print("[STORAGE] cleared")
