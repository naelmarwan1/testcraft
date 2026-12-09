"""Order submission. Payment confirmation arrives asynchronously, as it would from a payment gateway."""
from __future__ import annotations

import itertools
import random
import threading
import time

from shop.cart import Cart


class OrderService:
    def __init__(self) -> None:
        self._status: dict[int, str] = {}
        self._lock = threading.Lock()
        self._ids = itertools.count(1)

    def submit(self, cart: Cart) -> int:
        if cart.is_empty():
            raise ValueError("cannot submit an empty cart")
        order_id = next(self._ids)
        with self._lock:
            self._status[order_id] = "pending"
        threading.Thread(target=self._confirm, args=(order_id,), daemon=True).start()
        return order_id

    def _confirm(self, order_id: int) -> None:
        time.sleep(random.uniform(0.02, 0.12))  # gateway latency
        with self._lock:
            self._status[order_id] = "confirmed"

    def status(self, order_id: int) -> str:
        with self._lock:
            return self._status[order_id]
