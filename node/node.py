import hashlib
import uuid

from config import DEBUG
from protocol.routing import Router, MAX_HOPS
from protocol.fragmentation import Fragmenter
from protocol.reassembly import Reassembler
from node.storage import Storage

from crypto.keys import KeyPair
from crypto.handshake import Handshake
from crypto.encryption import AEAD


def get_fingerprint(public_key_bytes: bytes) -> str:
    digest = hashlib.sha256(public_key_bytes).hexdigest()
    short = digest[:32]
    return ":".join(short[i:i + 2] for i in range(0, len(short), 2))


def _node_name(network, node_id: str) -> str:
    if network:
        node = network.nodes_by_id.get(node_id)
        if node:
            return node.name
    return node_id[:8]


class Node:
    def __init__(self, name: str, fragment_size: int = 128):
        self.name = name
        self.node_id = str(uuid.uuid4())
        self.message_counter = 0

        self.network = None
        self.router = Router()
        self.fragmenter = Fragmenter(fragment_size)
        self.reassembler = Reassembler()
        self.storage = Storage()

        self.neighbors = set()

        self.keys = KeyPair()
        self.sessions = {}
        self.trusted_keys = {}
        self.inbox = []  # принятые и расшифрованные сообщения

    # ========================
    # HANDSHAKE
    # ========================

    def initiate_handshake(self, peer: "Node"):
        if DEBUG:
            print(f"[HANDSHAKE] {self.name} → {peer.name}")

        peer_pub_bytes = peer.reciprocal_handshake(
            self.node_id,
            self.keys.public_bytes()
        )

        fingerprint = get_fingerprint(peer_pub_bytes)

        if peer.node_id not in self.trusted_keys:
            if DEBUG:
                print(f"[SECURITY] Первый контакт с {peer.name}  fingerprint: {fingerprint}")
            self.trusted_keys[peer.node_id] = peer_pub_bytes
        elif self.trusted_keys[peer.node_id] != peer_pub_bytes:
            raise Exception("[SECURITY ALERT] Public key mismatch")

        context = f"{self.node_id}:{peer.node_id}".encode()

        session_key = Handshake.derive_shared_secret(
            self.keys.private_key,
            peer_pub_bytes,
            context
        )

        self.sessions[peer.node_id] = session_key

    def reciprocal_handshake(self, peer_id: str, peer_pub_bytes: bytes):
        fingerprint = get_fingerprint(peer_pub_bytes)

        if peer_id not in self.trusted_keys:
            if DEBUG:
                print(f"[SECURITY] Первый контакт с {peer_id}  fingerprint: {fingerprint}")
            self.trusted_keys[peer_id] = peer_pub_bytes
        elif self.trusted_keys[peer_id] != peer_pub_bytes:
            raise Exception("[SECURITY ALERT] Public key mismatch")

        context = f"{peer_id}:{self.node_id}".encode()

        session_key = Handshake.derive_shared_secret(
            self.keys.private_key,
            peer_pub_bytes,
            context
        )

        self.sessions[peer_id] = session_key

        return self.keys.public_bytes()

    # ========================
    # SEND
    # ========================

    def send(self, dst: str, message: str):
        if self.network and dst in self.network.nodes_by_name:
            dst_id = self.network.nodes_by_name[dst].node_id
        else:
            dst_id = dst

        key = self.sessions.get(dst_id)
        if key is None:
            raise Exception(f"No session key for {dst}")

        self.message_counter += 1
        message_id = f"{self.node_id}:{self.message_counter}"

        encrypted = AEAD.encrypt(key, message.encode())

        packets = self.fragmenter.fragment(
            packet_id=message_id,
            src=self.node_id,
            dst=dst_id,
            data=encrypted
        )

        if DEBUG:
            print(f"[{self.name}] SEND → {dst} ({len(packets)} фрагментов)")

        for p in packets:
            if DEBUG:
                print(f"[{self.name}] → фрагмент {p.fragment_index+1}/{p.total_fragments}")
            self._forward_packet(p)

    # ========================
    # FORWARD (эпидемная маршрутизация)
    # Пакет хранится до доставки. forwarded_to исключает повторную
    # отправку тому же соседу; новый сосед получает пакет при flush.
    # ========================

    def _forward_packet(self, packet, from_node: str = None):
        new_neighbors = []
        for neighbor_id in self.neighbors:
            if neighbor_id == from_node:
                continue
            if neighbor_id not in self.network.links.get(self.node_id, set()):
                continue
            if self.storage.has(packet) and self.storage.already_forwarded_to(packet, neighbor_id):
                continue
            neighbor = self.network.nodes_by_id.get(neighbor_id)
            if neighbor:
                new_neighbors.append((neighbor_id, neighbor))

        if new_neighbors:
            packet.hop_count += 1
            for neighbor_id, neighbor in new_neighbors:
                if DEBUG:
                    print(f"  [{self.name}] → {neighbor.name}  frag {packet.fragment_index+1}/{packet.total_fragments}")
                neighbor.receive(packet, from_node=self.node_id)
                if self.storage.has(packet):
                    self.storage.mark_forwarded(packet, neighbor_id)
        else:
            if not self.storage.has(packet):
                if DEBUG:
                    print(f"  [{self.name}] STORE frag {packet.fragment_index+1}/{packet.total_fragments} (нет пути)")
                self.storage.add(packet, from_node=from_node)

    # ========================
    # RECEIVE
    # ========================

    def receive(self, packet, from_node: str):
        if DEBUG:
            print(f"[{self.name}] ← {_node_name(self.network, from_node)}  frag {packet.fragment_index+1}/{packet.total_fragments}")

        if not self.router.should_accept(packet):
            return

        self.router.mark_seen(packet)

        if packet.dst == self.node_id:
            data = self.reassembler.add_fragment(packet)

            if data is not None:
                key = self.sessions.get(packet.src)
                if key is None:
                    print("[ERROR] Нет сессионного ключа")
                    return

                plaintext = AEAD.decrypt(key, data)

                if plaintext is None:
                    return

                text = plaintext.decode()
                self.inbox.append({"from": packet.src, "text": text})

                # ── крупный баннер сразу при получении ──────────────────
                line = "=" * 62
                print(f"\n  {line}")
                print(f"  СООБЩЕНИЕ ДОСТАВЛЕНО  →  {self.name}")
                print(f"  {line}")
                print(f"  {text}")
                print(f"  {line}\n")
                # ────────────────────────────────────────────────────────
        else:
            if not self.storage.has(packet):
                self.storage.add(packet, from_node=from_node)

            for pkt in list(self.storage.get_all()):
                if self.router.should_forward(pkt, self.node_id):
                    fn = self.storage.get_from_node(pkt)
                    self._forward_packet(pkt, from_node=fn)

    # ========================
    # FLUSH STORAGE
    # ========================

    def flush_storage(self):
        # сначала удаляем пакеты, превысившие TTL (hop_count >= MAX_HOPS)
        expired = self.storage.cleanup_expired(MAX_HOPS)
        if DEBUG and expired:
            print(f"[{self.name}] TTL-очистка: удалено {expired} пакетов")

        if DEBUG:
            print(f"[{self.name}] flush ({self.storage.size()} pkt)")

        for pkt in list(self.storage.get_all()):
            if self.router.should_forward(pkt, self.node_id):
                fn = self.storage.get_from_node(pkt)
                self._forward_packet(pkt, from_node=fn)

    # ========================
    # TOPOLOGY UPDATE
    # ========================

    def update_neighbors(self, neighbors: set):
        self.neighbors = neighbors
        if DEBUG:
            names = [self.network.nodes_by_id[n].name for n in neighbors if self.network]
            print(f"[{self.name}] соседи: {names}")
        self.flush_storage()
