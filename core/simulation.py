import uuid
from typing import List, Optional, Dict, Any
from .entities import RawMaterial, Machine, Transport, Product, Conveyor


class Simulation:
    def __init__(self):
        self.materials: List[RawMaterial] = []
        self.machines: List[Machine] = []
        self.transports: List[Transport] = []
        self.conveyors: List[dict] = []
        self.products: List[Product] = []
        self.time = 0.0
        self.departed_transports_count = 0
        self.departed_products_count = 0

    def export_state(self) -> Dict[str, Any]:
        """Возвращает сериализуемый словарь состояния симуляции."""
        return {
            "time": self.time,
            "departed_transports_count": self.departed_transports_count,
            "departed_products_count": self.departed_products_count,
            "materials": [m.to_dict() for m in self.materials],
            "conveyors": [c.to_dict() for c in self.conveyors],
            "machines": [m.to_dict() for m in self.machines],
            "transports": [t.to_dict() for t in self.transports],
            "products": [p.to_dict() for p in self.products]
        }

    def load_state(self, state: Dict[str, Any]):
        """Восстанавливает в памяти состояние симуляции из словаря."""
        try:
            self.time = float(state.get("time", 0.0))
        except Exception:
            self.time = 0.0
        self.departed_transports_count = int(state.get("departed_transports_count", 0))
        self.departed_products_count = int(state.get("departed_products_count", 0))

        self.materials = [RawMaterial.from_dict(d) for d in state.get("materials", [])]
        self.machines = [Machine.from_dict(d) for d in state.get("machines", [])]
        self.transports = [Transport.from_dict(d) for d in state.get("transports", [])]
        self.products = [Product.from_dict(d) for d in state.get("products", [])]

    def add_material(self, name: str, quantity: int = 0):
        material = RawMaterial(name, quantity)
        self.materials.append(material)
        return material

    def add_machine(self, name: Optional[str] = None, efficiency: float = 1.0):
        machine = Machine(name, efficiency)
        self.machines.append(machine)
        return machine

    def add_conveyor(self):
        logic = {"type": "conveyor"}
        item = Conveyor(logic)
        self._place_new(item)
        self.scene.addItem(item)
        self.simulation.conveyors.append({"id": str(logic.get("id", uuid.uuid4())), "type": "conveyor"})
        self.update_status()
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
        for machine in self.machines:
            result = machine.process()
            if result:
                new_material, product = result
                self.products.append(product)
                self.materials.append(new_material)
        self.time += 1

    def get_state(self):
        return {
            "time": self.time,
            "departed_transports_count": self.departed_transports_count,
            "departed_products_count": self.departed_products_count,
            "materials": [m.to_dict() for m in self.materials],
            "machines": [m.to_dict() for m in self.machines],
            "transports": [t.to_dict() for t in self.transports],
            "products": [p.to_dict() for p in self.products],
            "conveyors": self.conveyors 
        }

