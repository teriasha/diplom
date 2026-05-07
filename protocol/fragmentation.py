from protocol.packet import Packet
from config import DEBUG


class Fragmenter:
    def __init__(self, fragment_size: int):
        if fragment_size <= 0:
            raise ValueError("fragment_size must be > 0")
        self.fragment_size = fragment_size

    def fragment(self, packet_id: str, src: str, dst: str, data: bytes):
        if not data:
            raise ValueError("Cannot fragment empty data")

        fragments = Packet.create_fragments(
            packet_id=packet_id,
            src=src,
            dst=dst,
            data=data,
            fragment_size=self.fragment_size,
        )

        if DEBUG:
            total = len(fragments)
            print(f"[FRAGMENTATION] {total} фрагментов")
            for f in fragments:
                print(f"  frag {f.fragment_index+1}/{f.total_fragments}  ({len(f.payload)} байт)")

        return fragments
