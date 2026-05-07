from collections import OrderedDict
from config import DEBUG

MAX_HOPS = 20

# Максимум запомненных ID пакетов на узел.
# При переполнении вытесняется самая старая запись (LRU-FIFO).
MAX_SEEN_SIZE = 500


class Router:
    def __init__(self):
        # OrderedDict: порядок вставки = порядок вытеснения (FIFO)
        self._seen: OrderedDict = OrderedDict()

    @property
    def seen_fragments(self):
        """Совместимость: возвращает множество ключей."""
        return set(self._seen.keys())

    def _key(self, packet):
        return (packet.packet_id, packet.fragment_index)

    def should_accept(self, packet) -> bool:
        key = self._key(packet)
        if key in self._seen:
            if DEBUG:
                print(f"[ROUTER] DROP дубликат {packet}")
            return False
        if packet.hop_count >= MAX_HOPS:
            if DEBUG:
                print(f"[ROUTER] DROP max hops {packet}")
            return False
        return True

    def mark_seen(self, packet):
        key = self._key(packet)
        if key in self._seen:
            return
        # вытесняем старейший если достигли лимита
        if len(self._seen) >= MAX_SEEN_SIZE:
            self._seen.popitem(last=False)
        self._seen[key] = True

    def should_forward(self, packet, node_id: str) -> bool:
        if packet.dst == node_id:
            return False
        if packet.hop_count >= MAX_HOPS:
            return False
        return True
