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
        self.departed_transports_count = 0
        self.departed_products_count = 0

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

    def remove_material(self, material_id):
        self.materials = [m for m in self.materials if m.id != material_id]

    def remove_machine(self, machine_id):
        self.machines = [m for m in self.machines if m.id != machine_id]

    def remove_transport(self, transport_id):
        self.transports = [t for t in self.transports if t.id != transport_id]

    def depart_transport(self, transport: Transport):
        """Зарегистрировать уехавший транспорт и удалить его из модели.
        Теперь очищаем storage чтобы не было повторного учёта.
        """
        try:
            cnt = len(transport.storage)
        except Exception:
            cnt = 0
        self.departed_transports_count += 1
        self.departed_products_count += cnt
        try:
            transport.storage.clear()
        except Exception:
            pass
        self.transports = [t for t in self.transports if t.id != transport.id]

    def remove_product(self, product_id):
        self.products = [p for p in self.products if p.id != product_id]

    def run_step(self):
        """Один шаг симуляции"""
        for machine in self.machines:
            result = machine.process()
            if result:
                new_material, product = result
                self.products.append(product)
                self.materials.append(new_material)
        self.time += 1

    def get_state(self):
        """Возвращает текущее состояние"""
        return {
            "time": self.time,
            "materials": [m.name for m in self.materials],
            "machines": [m.name for m in self.machines],
            "products": [p.name for p in self.products],
            "departed_transports": self.departed_transports_count,
            "departed_products": self.departed_products_count
        }
