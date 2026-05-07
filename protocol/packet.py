from typing import List


class Packet:
    def __init__(
        self,
        packet_id: str,          # ID сообщения
        fragment_index: int,     # индекс фрагмента
        total_fragments: int,
        src: str,
        dst: str,
        hop_count: int,
        payload: bytes
    ):
        self.packet_id = packet_id
        self.fragment_index = fragment_index
        self.total_fragments = total_fragments
        self.src = src
        self.dst = dst
        self.hop_count = hop_count
        self.payload = payload

    # ========================
    # 🔹 FRAGMENTATION
    # ========================
    @staticmethod
    def create_fragments(
        packet_id: str,
        src: str,
        dst: str,
        data: bytes,
        fragment_size: int
    ) -> List["Packet"]:

        if fragment_size <= 0:
            raise ValueError("fragment_size must be > 0")

        if not data:
            raise ValueError("Cannot fragment empty data")

        fragments = []

        total = (len(data) + fragment_size - 1) // fragment_size

        for i in range(total):
            chunk = data[i * fragment_size:(i + 1) * fragment_size]

            fragments.append(
                Packet(
                    packet_id=packet_id,
                    fragment_index=i,
                    total_fragments=total,
                    src=src,
                    dst=dst,
                    hop_count=0,
                    payload=chunk,
                )
            )

        return fragments

    # ========================
    # 🔹 HASH / EQUALITY (ВАЖНО)
    # ========================
    def __hash__(self):
        return hash((self.packet_id, self.fragment_index))

    def __eq__(self, other):
        return (
            isinstance(other, Packet)
            and self.packet_id == other.packet_id
            and self.fragment_index == other.fragment_index
        )

    # ========================
    # 🔹 DEBUG
    # ========================
    def __repr__(self):
        return (
            f"Packet(id={self.packet_id}, "
            f"frag={self.fragment_index}/{self.total_fragments}, "
            f"hop={self.hop_count})"
        )