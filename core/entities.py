import uuid
from typing import Optional, List


class RawMaterial:
    """Сырьё или полуфабрикат"""
    def __init__(self, name: str, quantity: int = 0):
        self.id = uuid.uuid4()
        self.name = name
        self.quantity = quantity

    def __repr__(self):
        return f"<RawMaterial {self.name} x{self.quantity}>"


class Product:
    """Готовый продукт"""
    def __init__(self, name: str, from_materials: Optional[List[RawMaterial]] = None):
        self.id = uuid.uuid4()
        self.name = name
        self.from_materials = from_materials or []

    def __repr__(self):
        return f"<Product {self.name}>"


class Machine:
    """Производственный инструмент (станок)"""
    def __init__(self, name: Optional[str] = None, efficiency: float = 1.0):
        self.id = uuid.uuid4()
        self.name = name or f"Machine-{str(self.id)[:4]}"
        self.efficiency = efficiency
        self.input_materials: List[RawMaterial] = []
        self.output_products: List[Product] = []

    def process(self):
        """Преобразует сырьё в продукт"""
        if not self.input_materials:
            return None
        material = self.input_materials.pop(0)
        product_name = f"Processed {material.name}"
        product = Product(name=product_name, from_materials=[material])
        self.output_products.append(product)
        return product

    def __repr__(self):
        return f"<Machine {self.name} (eff={self.efficiency})>"


class Transport:
    """Транспортировка между станками"""
    def __init__(self, name: Optional[str] = None, speed: float = 1.0):
        self.id = uuid.uuid4()
        self.name = name or f"Transport-{str(self.id)[:4]}"
        self.speed = speed

    def move(self, material: RawMaterial, from_machine: Machine, to_machine: Machine):
        """Перемещает материал между станками"""
        to_machine.input_materials.append(material)

    def __repr__(self):
        return f"<Transport {self.name} (speed={self.speed})>"
