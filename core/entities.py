import uuid
from typing import Optional, List


class RawMaterial:
    def __init__(self, name: str, quantity: int = 0):
        self.id = uuid.uuid4()
        self.name = name
        self.quantity = quantity

    def __repr__(self):
        return f"<RawMaterial {self.name} x{self.quantity}>"


class Product:
    def __init__(self, name: str, from_materials: Optional[List[RawMaterial]] = None):
        self.id = uuid.uuid4()
        self.name = name
        self.from_materials = from_materials or []

    def __repr__(self):
        return f"<Product {self.name}>"


class Machine:
    def __init__(self, name: Optional[str] = None, efficiency: float = 1.0, required_materials: int = 1):
        self.id = uuid.uuid4()
        self.name = name or f"Machine-{str(self.id)[:4]}"
        self.efficiency = efficiency
        self.required_materials = required_materials
        self.input_materials: List[RawMaterial] = []
        self.output_products: List[Product] = []

    def process(self):
        if len(self.input_materials) < self.required_materials:
            return None

        used = [self.input_materials.pop(0)
                for _ in range(self.required_materials)]
        new_name = f"{self.name}_processed_{'_'.join(m.name for m in used)}"
        new_material = RawMaterial(
            name=new_name, quantity=sum(m.quantity for m in used))
        product = Product(name=f"Product from {new_name}", from_materials=used)

        self.output_products.append(product)
        return new_material, product

    def __repr__(self):
        return f"<Machine {self.name} (eff={self.efficiency})>"


class Transport:
    def __init__(self, name: Optional[str] = None, speed: float = 1.0, capacity: int = 5):
        self.id = uuid.uuid4()
        self.name = name or f"Transport-{str(self.id)[:4]}"
        self.speed = speed
        self.capacity = capacity
        self.storage: List[RawMaterial] = []

    def move(self, material: RawMaterial, from_machine: Optional[Machine], to_machine: Optional[Machine]):
        if len(self.storage) >= self.capacity:
            return False

        if to_machine is not None:
            to_machine.input_materials.append(material)
        else:
            self.storage.append(material)
        return True

    def __repr__(self):
        return f"<Transport {self.name} (speed={self.speed}, {len(self.storage)}/{self.capacity})>"
