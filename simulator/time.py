class SimulatedClock:
    def __init__(self):
        self.time = 0

    def tick(self, step: int = 1):
        self.time += step
        print(f"[TIME] t = {self.time}")

    def now(self):
        return self.time

    def reset(self):
        self.time = 0
        print("[TIME] reset to 0")