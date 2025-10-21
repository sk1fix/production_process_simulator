from typing import List, Optional
from .entities import RawMaterial, Machine, Transport, Product


class Simulation:
    """Управляет всеми объектами и процессами"""
    def __init__(self):
        self.materials: List[RawMaterial] = []
        self.machines: List[Machine] = []
        self.transports: List[Transport] = []
        self.products: List[Product] = []
        self.time = 0.0  

    def add_material(self, name: str, quantity: int = 0):
        material = RawMaterial(name, quantity)
        self.materials.append(material)
        return material

    def add_machine(self, name: Optional[str] = None, efficiency: float = 1.0):
        machine = Machine(name, efficiency)
        self.machines.append(machine)
        return machine

    def add_transport(self, name: Optional[str] = None, speed: float = 1.0):
        transport = Transport(name, speed)
        self.transports.append(transport)
        return transport

    def run_step(self):
        """Один шаг симуляции"""
        for machine in self.machines:
            product = machine.process()
            if product:
                self.products.append(product)
        self.time += 1

    def get_state(self):
        """Возвращает текущее состояние"""
        return {
            "time": self.time,
            "materials": [m.name for m in self.materials],
            "machines": [m.name for m in self.machines],
            "products": [p.name for p in self.products]
        }
