import random


class RadioChannel:
    def __init__(self, loss_probability: float = 0.0, seed: int = None):
        self.loss_probability = loss_probability

        if seed is not None:
            random.seed(seed)

    def transmit(self, send_func, *args, **kwargs):
        sender = kwargs.get("sender_name", "UNKNOWN")
        receiver = kwargs.get("receiver_name", "UNKNOWN")
        packet = kwargs.get("packet", None)

        if random.random() < self.loss_probability:
            print(f"[RADIO] ❌ LOST packet {packet} ({sender} → {receiver})")
            return

        print(f"[RADIO] 📡 {sender} → {receiver} | {packet}")

        # удаляем служебные поля перед вызовом
        kwargs.pop("sender_name", None)
        kwargs.pop("receiver_name", None)
        kwargs.pop("packet", None)

        send_func(*args, **kwargs)