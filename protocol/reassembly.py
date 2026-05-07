from config import DEBUG


class Reassembler:
    def __init__(self):
        self.buffers = {}

    def add_fragment(self, packet):
        msg_id = packet.packet_id
        idx = packet.fragment_index

        if msg_id not in self.buffers:
            self.buffers[msg_id] = {
                "total": packet.total_fragments,
                "fragments": {}
            }

        entry = self.buffers[msg_id]

        if entry["total"] != packet.total_fragments:
            if DEBUG:
                print(f"[REASSEMBLY ERROR] total mismatch for {msg_id}")
            return None

        if idx in entry["fragments"]:
            return None

        entry["fragments"][idx] = packet.payload

        if DEBUG:
            print(f"[REASSEMBLY] {msg_id}: фрагмент {idx+1}/{entry['total']} "
                  f"({len(entry['fragments'])}/{entry['total']})")

        if len(entry["fragments"]) == entry["total"]:
            try:
                data = b"".join(entry["fragments"][i] for i in range(entry["total"]))
            except KeyError:
                if DEBUG:
                    print(f"[REASSEMBLY ERROR] missing fragment in {msg_id}")
                return None

            if DEBUG:
                print(f"[REASSEMBLY] {msg_id} COMPLETE")

            del self.buffers[msg_id]
            return data

        return None
