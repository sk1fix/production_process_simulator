from typing import List, Optional
import random
import time


class RawMaterial:
    """Сырьё для производства."""
    def __init__(self, name: str, quantity: int = 0):
        self.name = name
        self.quantity = quantity

    def consume(self, amount: int) -> bool:
        """Потратить часть сырья."""
        if self.quantity >= amount:
            self.quantity -= amount
            return True
        return False

    def add(self, amount: int):
        """Добавить сырьё."""
        self.quantity += amount


class Product:
    """Готовая продукция."""
    def __init__(self, name: str, quantity: int = 0):
        self.name = name
        self.quantity = quantity

    def add(self, amount: int):
        self.quantity += amount


class Machine:
    """Станок, который превращает сырьё в продукт."""
    def __init__(self, name: str, input_name: str, output_name: str,
                 speed: float = 1.0, efficiency: float = 1.0):
        self.name = name
        self.input_name = input_name
        self.output_name = output_name
        self.speed = speed  
        self.efficiency = efficiency  
        self.active = True
        self.progress = 0.0

    def process(self, raw: RawMaterial, product: Product, dt: float = 1.0):
        """Обработать часть сырья за dt секунд."""
        if not self.active:
            return

        self.progress += self.speed * dt
        while self.progress >= 1.0:
            self.progress -= 1.0
            if raw.consume(1):
                if random.random() <= self.efficiency:
                    product.add(1)
            else:
                self.progress = 0
                break


class Transport:
    """Транспорт перемещает ресурсы между объектами."""
    def __init__(self, name: str, speed: float = 1.0, capacity: int = 10):
        self.name = name
        self.speed = speed
        self.capacity = capacity
        self.load = 0

    def move(self, source: RawMaterial, target: RawMaterial):
        """Переместить часть ресурсов."""
        amount = min(source.quantity, self.capacity)
        if amount > 0:
            source.consume(amount)
            time.sleep(1.0 / self.speed)  
            target.add(amount)


class Storage:
    """Склад для хранения ресурсов."""
    def __init__(self, name: str, capacity: int = 100):
        self.name = name
        self.capacity = capacity
        self.contents = {}

    def add(self, name: str, amount: int):
        if self.contents.get(name, 0) + amount <= self.capacity:
            self.contents[name] = self.contents.get(name, 0) + amount
            return True
        return False

    def get(self, name: str, amount: int) -> bool:
        if self.contents.get(name, 0) >= amount:
            self.contents[name] -= amount
            return True
        return False
