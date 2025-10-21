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
        """Преобразует сырьё в продукт и создаёт новое 'сырьё' для следующего этапа"""
        if not self.input_materials:
            return None

        material = self.input_materials.pop(0)
        new_name = f"{self.name}_processed_{material.name}"
        new_material = RawMaterial(name=new_name, quantity=material.quantity)
        product = Product(name=f"Product from {new_name}", from_materials=[material])

        self.output_products.append(product)
        return new_material, product

    def __repr__(self):
        return f"<Machine {self.name} (eff={self.efficiency})>"


class Transport:
    """Транспортировка между станками, с ёмкостью"""
    def __init__(self, name: Optional[str] = None, speed: float = 1.0, capacity: int = 5):
        self.id = uuid.uuid4()
        self.name = name or f"Transport-{str(self.id)[:4]}"
        self.speed = speed
        self.capacity = capacity
        self.storage: List[RawMaterial] = []

    def move(self, material: RawMaterial, from_machine: Optional[Machine], to_machine: Optional[Machine]):
        """
        Перемещает материал:
        - если указан to_machine, кладёт прямо в его input_materials;
        - иначе помещает в свой storage.
        Возвращает True если материал принят, False если транспорт полон.
        """
        if len(self.storage) >= self.capacity:
            return False

        if to_machine is not None:
            to_machine.input_materials.append(material)
        else:
            self.storage.append(material)
        return True

    def __repr__(self):
        return f"<Transport {self.name} (speed={self.speed}, {len(self.storage)}/{self.capacity})>"
