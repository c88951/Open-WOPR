"""Fictional console instruments. No host counters, game RNG or background worker."""

from collections import deque
from random import Random

from .system_specs import CABINET


class SystemStatus:
    """A half-second instrument sample and a faster front-panel register clock."""

    def __init__(self, *, animate=True, seed=None):
        self.animate = animate
        self._rng = Random(seed)
        self._last_lamps = self._last_sample = None
        self.history = deque([58], maxlen=61)
        self.memory = 6100
        self.return_temp = 23.5
        self.cycle = 0
        self.register = self._rng.getrandbits(32)
        # Fill the first sweep so the display opens with a complete trace.
        for _ in range(60):
            self._sample()

    def _sample(self):
        rng = self._rng
        load = self.history[-1]
        load = round(load + (62 - load) * .12 + rng.uniform(-10, 10))
        self.cpu = max(14, min(98, load))
        self.history.append(self.cpu)
        self.memory = round(.92 * self.memory + .08 * (4000 + 30 * self.cpu)) + rng.randint(-64, 64)
        self.vector = round(1.6 * self.cpu * rng.uniform(.73, .98))
        self.channels = min(16, self.cpu // 8 + rng.randint(0, 4))
        self.jobs = max(1, self.cpu // 6 + rng.randint(-3, 3))
        # Return temperature lags the workload. The pumps track the warmer return.
        self.return_temp += (18 + .10 * self.cpu - self.return_temp) * .18
        self.supply = 15 + rng.uniform(-.3, .3)
        self.flow = round(240 + (self.return_temp - 18) * 8 + rng.uniform(-3, 3))
        self.power = round(63 + .65 * self.cpu + rng.uniform(-1, 1))

    def tick(self, now: float):
        if not self.animate:
            return
        if self._last_sample is None:
            self._last_lamps = self._last_sample = now
        if now - self._last_sample >= .5:
            self._sample()
            # Preserve the half-second cadence across ordinary frame jitter.
            self._last_sample = now - (now - self._last_sample) % .5
        if now - self._last_lamps >= .12:
            self.cycle += 1
            self.register = (self.register >> 4) | (self._rng.getrandbits(4) << 28)
            self._last_lamps = now

    @property
    def readings(self):
        return (
            ("VECTOR RATE", f"{self.vector:3} MFLOPS"),
            ("CENTRAL MEMORY", f"{self.memory:4} / 8192 KWORDS"),
            ("I/O CHANNELS", f"{self.channels:2} / 16"),
            ("BATCH QUEUE", f"{self.jobs:2} JOBS"),
            ("COOLANT IN", f"{self.supply:4.1f} °C"),
            ("COOLANT RETURN", f"{self.return_temp:4.1f} °C"),
            ("PUMP FLOW", f"{self.flow:3} L/MIN"),
            ("POWER DRAW", f"{self.power:3} kW"),
        )

    def terminal_cabinet(self):
        lamps = iter(f"{self.register:032b}")
        return "".join(("●" if next(lamps) == "1" else "·") if ch in ":." else ch for ch in CABINET)

    def terminal_readings(self):
        trace = "".join("▁▂▃▄▅▆▇█"[n * 8 // 100] for n in list(self.history)[-34:])
        rows = [f"CPU UTILIZATION          {self.cpu:3} %", trace]
        rows.extend(f"{name:<17}{value:>18}" for name, value in self.readings)
        return "\n".join(rows)
