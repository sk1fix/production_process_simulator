import uuid
from typing import Optional, List, Dict, Any


class RawMaterial:
    def __init__(self, name: str, quantity: int = 0, id: Optional[str] = None):
        self.id = uuid.UUID(id) if id else uuid.uuid4()
        self.name = name
        self.quantity = quantity

    def to_dict(self) -> Dict[str, Any]:
        return {"id": str(self.id), "type": "raw", "name": self.name, "quantity": self.quantity}

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "RawMaterial":
        return RawMaterial(name=d.get("name", "Сырьё"), quantity=int(d.get("quantity", 0)), id=d.get("id"))

    def __repr__(self):
        return f"<RawMaterial {self.name} x{self.quantity}>"


class Product:
    def __init__(self, name: str, from_materials: Optional[List[RawMaterial]] = None, id: Optional[str] = None):
        self.id = uuid.UUID(id) if id else uuid.uuid4()
        self.name = name
        self.from_materials = from_materials or []

    def to_dict(self) -> Dict[str, Any]:
        return {"id": str(self.id), "type": "product", "name": self.name,
                "from_materials": [m.to_dict() for m in self.from_materials]}

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Product":
        materials = [RawMaterial.from_dict(m)
                     for m in d.get("from_materials", [])]
        return Product(name=d.get("name", "Product"), from_materials=materials, id=d.get("id"))

    def __repr__(self):
        return f"<Product {self.name}>"


class Machine:
    def __init__(self, name: Optional[str] = None, efficiency: float = 1.0, required_materials: int = 1, id: Optional[str] = None):
        self.id = uuid.UUID(id) if id else uuid.uuid4()
        self.name = name or f"Machine-{str(self.id)[:4]}"
        self.efficiency = efficiency
        self.required_materials = required_materials
        self.input_materials: List[RawMaterial] = []
        self.output_products: List[Product] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "type": "machine",
            "name": self.name,
            "efficiency": self.efficiency,
            "required_materials": self.required_materials,
            "input_materials": [m.to_dict() for m in self.input_materials],
            "output_products": [p.to_dict() for p in self.output_products]
        }

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Machine":
        m = Machine(name=d.get("name"), efficiency=float(d.get("efficiency", 1.0)),
                    required_materials=int(d.get("required_materials", 1)), id=d.get("id"))
        m.input_materials = [RawMaterial.from_dict(
            x) for x in d.get("input_materials", [])]
        m.output_products = [Product.from_dict(
            x) for x in d.get("output_products", [])]
        return m

    def process(self):
        if len(self.input_materials) < self.required_materials:
            print(
                f"[MACHINE] Недостаточно материалов: {len(self.input_materials)}/{self.required_materials}")
            return None

        used = [self.input_materials.pop(0)
                for _ in range(self.required_materials)]
        new_name = f"{self.name}_processed_{'_'.join(m.name for m in used)}"
        new_material = RawMaterial(
            name=new_name, quantity=sum(m.quantity for m in used))
        product = Product(name=f"Product from {new_name}", from_materials=used)

        self.output_products.append(product)

        print(
            f"[MACHINE] Обработано: {new_name}, создан продукт: {product.name}")

        return new_material, product

    def __repr__(self):
        return f"<Machine {self.name} (eff={self.efficiency})>"


class Transport:
    def __init__(self, name: Optional[str] = None, speed: float = 1.0, capacity: int = 5, id: Optional[str] = None):
        self.id = uuid.UUID(id) if id else uuid.uuid4()
        self.name = name or f"Transport-{str(self.id)[:4]}"
        self.speed = speed
        self.capacity = capacity
        self.storage: List[RawMaterial] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "type": "transport",
            "name": self.name,
            "speed": self.speed,
            "capacity": self.capacity,
            "storage": [m.to_dict() for m in self.storage]
        }

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Transport":
        t = Transport(name=d.get("name"), speed=float(d.get("speed", 1.0)),
                      capacity=int(d.get("capacity", 5)), id=d.get("id"))
        t.storage = [RawMaterial.from_dict(x) for x in d.get("storage", [])]
        return t


class Conveyor:
    def __init__(self, name: str = "Конвейер", id: Optional[str] = None):
        self.id = uuid.UUID(id) if id else uuid.uuid4()
        self.name = name

    def to_dict(self) -> Dict[str, Any]:
        return {"id": str(self.id), "type": "conveyor", "name": self.name}

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Conveyor":
        return Conveyor(name=d.get("name", "Конвейер"), id=d.get("id"))
