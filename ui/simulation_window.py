import uuid

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QGraphicsScene, QGraphicsView, QMessageBox, QGraphicsItem, QGraphicsLineItem,
    QLabel, QGraphicsDropShadowEffect
)
from PyQt6.QtSvgWidgets import QGraphicsSvgItem
from PyQt6.QtGui import QBrush, QColor, QPen, QTransform, QPainter
from PyQt6.QtCore import Qt, QEvent, QRectF

from core.entities import Machine, RawMaterial, Transport, Product, Conveyor
from core.simulation import Simulation
from database.db_manager import DatabaseManager
from config import CONNECTOR

class SvgItem(QGraphicsSvgItem):
    def __init__(self, svg_path, logic_obj=None, scale_percent=100):
        super().__init__(svg_path)
        self.logic_obj = logic_obj
        self.setFlags(
            QGraphicsSvgItem.GraphicsItemFlag.ItemIsMovable |
            QGraphicsSvgItem.GraphicsItemFlag.ItemIsSelectable |
            QGraphicsSvgItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )

        self.connections_out = []
        self.connections_in = []

        self.out_lines = []
        self.in_lines = []

        scale_factor = scale_percent / 100.0
        self.setTransform(QTransform().scale(scale_factor, scale_factor))
        self.highlight_effect = None
        self.setCacheMode(QGraphicsItem.CacheMode.NoCache)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for line in self.out_lines + self.in_lines:
                if hasattr(line, "update_position"):
                    line.update_position()
        return super().itemChange(change, value)


class ConnectionLine(QGraphicsLineItem):
    def __init__(self, source: SvgItem, target: SvgItem, pen=None):
        super().__init__()
        self.source = source
        self.target = target
        self.setZValue(-1)
        if pen is None:
            pen = QPen(QColor("black"), 2)
        self.setPen(pen)
        self.update_position()

    def update_position(self):
        p1 = self.source.sceneBoundingRect().center()
        p2 = self.target.sceneBoundingRect().center()
        self.setLine(p1.x(), p1.y(), p2.x(), p2.y())


class MachineItem(SvgItem):
    def __init__(self, logic_obj=None):
        if logic_obj is None:
            logic_obj = Machine(name="Станок")
        super().__init__("assets/machine.svg", logic_obj, scale_percent=10)


class MaterialItem(SvgItem):
    def __init__(self, logic_obj=None):
        if logic_obj is None:
            logic_obj = RawMaterial(name="Сырьё", quantity=1)
        super().__init__("assets/raw_material.svg", logic_obj, scale_percent=60)


class ConveyorItem(SvgItem):
    def __init__(self, logic_obj=None):
        if logic_obj is None:
            logic_obj = {"type": "conveyor"}
        super().__init__("assets/conveyor.svg", logic_obj, scale_percent=10)


class TransportItem(SvgItem):
    def __init__(self, logic_obj=None):
        if logic_obj is None:
            logic_obj = Transport(name="Transport", capacity=5)
        super().__init__("assets/truck.svg", logic_obj, scale_percent=30)
        self.storage = []

    def storage_summary(self):
        logic = self.logic_obj
        if isinstance(logic, Transport):
            return f"{len(logic.storage)}/{logic.capacity}"
        return f"{len(self.storage)}/?"


class SimulationWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Симуляция производственного процесса")
        self.resize(1000, 700)

        layout = QVBoxLayout(self)
        button_layout = QHBoxLayout()

        self.btn_add_machine = QPushButton("Станок")
        self.btn_add_material = QPushButton("Сырьё")
        self.btn_add_conveyor = QPushButton("Конвейер")
        self.btn_add_transport = QPushButton("Транспорт")
        self.btn_connect = QPushButton("Соединить")
        self.btn_delete = QPushButton("Удалить")
        self.btn_run = QPushButton("▶ Запустить")

        for btn in [
            self.btn_add_machine, self.btn_add_material, self.btn_add_conveyor,
            self.btn_add_transport, self.btn_connect, self.btn_run, self.btn_delete
        ]:
            button_layout.addWidget(btn)

        layout.addLayout(button_layout)

        status_layout = QHBoxLayout()
        self.lbl_materials = QLabel("Сырьё: 0")
        self.lbl_products = QLabel("Продуктов: 0")
        self.lbl_transports = QLabel("Транспорты: 0")
        self.lbl_departed = QLabel("Уехало: 0 т/продуктов: 0")
        status_layout.addWidget(self.lbl_materials)
        status_layout.addWidget(self.lbl_products)
        status_layout.addWidget(self.lbl_transports)
        status_layout.addWidget(self.lbl_departed)
        layout.addLayout(status_layout)

        self.scene = QGraphicsScene()
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.view.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.view.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        layout.addWidget(self.view)

        self.simulation = Simulation()

        self.db = DatabaseManager()
        last_session = self.db.get_last_session()
        if last_session and last_session["config_data"]:
            print("[DB] Загружен последний конфиг из базы данных")
            self.restore_config(last_session["config_data"])
        else:
            print("[DB] Последний конфиг не найден, начинаем с пустого")
        self.current_session_id = None

        last = None
        try:
            last = self.db.get_last_session()
        except Exception as e:
            print("[DB] Ошибка при получении последней сессии:", e)

        if last and last.get("config_data"):
            try:
                self.simulation.load_state(last["config_data"])
                self._restore_scene_from_simulation()
                self.current_session_id = last["id"]
                print(f"[DB] Загружена сессия {self.current_session_id}")
            except Exception as e:
                print("[DB] Ошибка при восстановлении состояния:", e)
        self.connect_mode = False
        self.first_item = None
        self.delete_mode = False

        self.btn_add_machine.clicked.connect(self.add_machine)
        self.btn_add_material.clicked.connect(self.add_material)
        self.btn_add_conveyor.clicked.connect(self.add_conveyor)
        self.btn_add_transport.clicked.connect(self.add_transport)
        self.btn_connect.clicked.connect(self.toggle_connect_mode)
        self.btn_delete.clicked.connect(self.toggle_delete_mode)
        self.btn_run.clicked.connect(self.run_simulation)

        self.view.viewport().installEventFilter(self)

        self.scene.setItemIndexMethod(QGraphicsScene.ItemIndexMethod.NoIndex)
        self.view.setCacheMode(QGraphicsView.CacheModeFlag(0))

    def toggle_delete_mode(self):
        self.delete_mode = not self.delete_mode
        self.btn_delete.setText("Отмена" if self.delete_mode else "Удалить")

    def _place_new(self, item):
        view_rect = self.view.mapToScene(
            self.view.viewport().rect()).boundingRect()

        x = view_rect.left() + 20
        y = view_rect.top() + 20

        item.setPos(x, y)

        self.view.ensureVisible(item)

    def _restore_scene_from_simulation(self):
        # Очистим сцену
        for it in list(self.scene.items()):
            if isinstance(it, SvgItem):
                try:
                    self.scene.removeItem(it)
                except Exception:
                    pass

        # Добавляем материалы
        x_offset, y_offset = 20, 20
        for mat in self.simulation.materials:
            item = MaterialItem(mat)
            item.setPos(x_offset, y_offset)
            self.scene.addItem(item)
            y_offset += 60

        # Добавляем машины
        x_offset = 200
        y_offset = 20
        for m in self.simulation.machines:
            item = MachineItem(m)
            item.setPos(x_offset, y_offset)
            self.scene.addItem(item)
            y_offset += 120

        # Добавляем транспорты
        x_offset = 400
        y_offset = 20
        for t in self.simulation.transports:
            item = TransportItem(t)
            item.setPos(x_offset, y_offset)
            self.scene.addItem(item)
            y_offset += 120
        x_offset = 600
        y_offset = 20
        for c in self.simulation.conveyors:
            item = ConveyorItem(c)  
            item.setPos(x_offset, y_offset)
            self.scene.addItem(item)
            y_offset += 100

        self.update_status()

    def add_machine(self):
        logic = self.simulation.add_machine(name="Станок")
        item = MachineItem(logic)
        self._place_new(item)
        self.scene.addItem(item)
        self.update_status()

    def add_material(self):
        logic = self.simulation.add_material(name="Сырьё", quantity=1)
        item = MaterialItem(logic)
        self._place_new(item)
        self.scene.addItem(item)
        self.update_status()

    def add_conveyor(self):
        logic = {"type": "conveyor"}
        item = ConveyorItem(logic)
        self._place_new(item)
        self.scene.addItem(item)
        self.update_status()

    def add_transport(self):
        logic = self.simulation.add_transport(name="Транспорт")
        item = TransportItem(logic)
        self._place_new(item)
        self.scene.addItem(item)
        self.update_status()

    def restore_config(self, config_data):
        """Восстанавливает симуляцию и объекты на сцене из сохранённого конфига."""
        try:
            import json

            # Если конфиг сохранён как JSON-строка — парсим его
            if isinstance(config_data, str):
                config_data = json.loads(config_data)

            # 1. Восстанавливаем состояние логики (в симуляции)
            self.simulation.load_state(config_data)

            # 2. Очищаем сцену
            self.scene.clear()

            # 3. Восстанавливаем визуальные элементы
            for m in self.simulation.materials:
                item = MaterialItem(m)
                self._place_new(item)
                self.scene.addItem(item)

            for machine in self.simulation.machines:
                item = MachineItem(machine)
                self._place_new(item)
                self.scene.addItem(item)

            for t in self.simulation.transports:
                item = TransportItem(t)
                self._place_new(item)
                self.scene.addItem(item)

            for c in self.simulation.conveyors:
                item = ConveyorItem(c)
                self._place_new(item)
                self.scene.addItem(item)

            # 4. Обновляем сцену
            self.view.setScene(self.scene)
            self.view.fitInView(self.scene.sceneRect(), mode=1)
            self.update_status()

            print("[RESTORE] Конфигурация успешно восстановлена из базы данных")

        except Exception as e:
            print(f"[RESTORE] Ошибка при восстановлении конфигурации: {e}")


    def save_session_stats(self, finalize: bool = True):
        """
        Сохранить текущую сессию в БД: статистику и снимок конфигурации.
        Если сессия ещё не создана — создаем запись.
        """
        try:
            config = self.simulation.export_state()
        except Exception:
            config = {}

        # посчитаем статистику
        raw_used = len([m for m in self.simulation.materials])  # приближённо
        products_made = len(self.simulation.products)
        # транспорт: заполненность
        transports = [i for i in self.scene.items() if isinstance(i, TransportItem)]
        total_storage = 0
        total_capacity = 0
        seen_ids = set()
        for t in transports:
            logic = getattr(t, "logic_obj", None)
            if not isinstance(logic, Transport):
                continue
            if logic.id in seen_ids:
                continue
            seen_ids.add(logic.id)
            try:
                total_storage += len(logic.storage)
                total_capacity += logic.capacity
            except Exception:
                total_storage += len(getattr(t, "storage", []))
                total_capacity += getattr(logic, "capacity", 5)
        transport_capacity = (total_storage / total_capacity) if total_capacity else 0.0
        transports_sent = getattr(self.simulation, "departed_transports_count", 0)

        try:
            if not self.current_session_id:
                self.current_session_id = self.db.create_session_record(config)
            # обновим запись
            self.db.update_session_record(
                self.current_session_id,
                end_time=None if not finalize else None,
                raw_used=raw_used,
                products_made=products_made,
                transport_capacity=float(transport_capacity),
                transports_sent=transports_sent,
                config_data=config
            )
            # пометим как последнюю
            self.db.save_last_session(self.current_session_id)
            print(f"[DB] Сессия {self.current_session_id} сохранена.")
        except Exception as e:
            print("[DB] Ошибка при сохранении сессии:", e)

    def toggle_connect_mode(self):
        self.connect_mode = not self.connect_mode
        if self.first_item:
            self.first_item.setBrush(
                QBrush(QColor(self.first_item.color_name)))
            self.first_item = None
        self.btn_connect.setText(
            "Отмена" if self.connect_mode else "Соединить")

    def eventFilter(self, watched, event):
        if watched is self.view.viewport() and event.type() == QEvent.Type.MouseButtonPress:
            pos = self.view.mapToScene(event.position().toPoint())

            if self.delete_mode and event.button() == Qt.MouseButton.LeftButton:
                items = self.scene.items(pos)
                for it in items:
                    if isinstance(it, SvgItem):
                        for line in it.out_lines + it.in_lines:
                            self.scene.removeItem(line)
                        for other in it.connections_in:
                            other.connections_out = [
                                c for c in other.connections_out if c is not it]
                        for other in it.connections_out:
                            other.connections_in = [
                                c for c in other.connections_in if c is not it]
                        self.scene.removeItem(it)
                        self.update_status()
                        break
                self.delete_mode = False
                self.btn_delete.setText("Удалить")
                return True

            if self.connect_mode and event.button() == Qt.MouseButton.LeftButton:
                items = self.scene.items(pos)
                if not items:
                    return True
                item = next(
                    (it for it in items if isinstance(it, SvgItem)), None)
                if item is None:
                    return True

                if self.first_item is None:
                    highlight = QGraphicsDropShadowEffect()
                    highlight.setColor(QColor("yellow"))
                    highlight.setBlurRadius(30)
                    highlight.setOffset(0)
                    item.setGraphicsEffect(highlight)
                    self.first_item = item
                else:
                    if item is self.first_item:
                        self.first_item.setGraphicsEffect(None)
                        self.first_item = None
                        self.connect_mode = False
                        self.btn_connect.setText("Соединить")
                        return True

                    line = ConnectionLine(self.first_item, item)
                    self.scene.addItem(line)

                    self.first_item.connections_out.append(item)
                    item.connections_in.append(self.first_item)

                    self.first_item.out_lines.append(line)
                    item.in_lines.append(line)

                    self.first_item.setGraphicsEffect(None)
                    self.first_item = None
                    self.connect_mode = False
                    self.btn_connect.setText("Соединить")
                return True
        return super().eventFilter(watched, event)

    def run_simulation(self):
        materials_items = [i for i in list(
            self.scene.items()) if isinstance(i, MaterialItem)]
        if not materials_items:
            QMessageBox.warning(self, "Нет сырья",
                                "Добавьте хотя бы одно сырьё.")
            return

        visited = set()
        for mat_item in materials_items:
            raw = getattr(mat_item, "logic_obj", None)
            if raw is None:
                continue

            if not mat_item.connections_out:
                continue

            print(f"[RUN] старт обработки сырья {raw.id} {raw.name}")
            self.process_chain(mat_item, raw, visited)

            for line in mat_item.out_lines + mat_item.in_lines:
                self.scene.removeItem(line)
            mat_item.out_lines.clear()
            mat_item.in_lines.clear()
            mat_item.connections_out.clear()
            mat_item.connections_in.clear()

            try:
                if mat_item.scene() is not None:
                    self.scene.removeItem(mat_item)
                    del mat_item
            except Exception:
                pass

            self.scene.invalidate()
            self.scene.update()
            self.view.viewport().update()
            self.view.repaint()

        self.update_status()
        self.save_session_stats(finalize=False)

    def process_chain(self, item, material, visited=None):
        if visited is None:
            visited = set()
        if getattr(material, "id", None) in visited:
            return
        visited.add(getattr(material, "id", None))

        for target in item.connections_out:
            if isinstance(target, MachineItem):
                machine_logic = target.logic_obj
                if machine_logic is None:
                    continue

                machine_logic.input_materials.append(material)
                res = machine_logic.process()
                if not res:
                    continue

                new_material, product = res
                print(
                    f"[PROC] {machine_logic.name} -> продукт {product.name} ({new_material.id})")
                try:
                    self.simulation.products.append(product)
                except Exception:
                    pass
                trans = self.find_transport(target)
                if trans:
                    print(
                        f"[FIND] transport {trans.logic_obj.name} для {new_material.id}")
                    moved = False
                    try:
                        moved = trans.logic_obj.move(new_material, None, None)
                    except Exception:
                        if len(trans.storage) < (trans.logic_obj.capacity if isinstance(trans.logic_obj, Transport) else 5):
                            trans.storage.append(new_material)
                            moved = True
                        else:
                            moved = False

                    if not moved:
                        print(
                            f"[FULL] transport {trans.logic_obj.name} полон, вызываю handle_transport_full")
                        self.handle_transport_full(trans, new_material)

                    continue

                else:
                    try:
                        self.simulation.materials.append(new_material)
                    except Exception:
                        pass

                self.process_chain(target, new_material, visited)

            elif isinstance(target, ConveyorItem):
                self.process_chain(target, material, visited)

            elif isinstance(target, TransportItem):
                transport_logic = target.logic_obj
                moved = False
                if isinstance(transport_logic, Transport):
                    moved = transport_logic.move(material, None, None)
                else:
                    if len(target.storage) < 5:
                        target.storage.append(material)
                        moved = True
                    else:
                        moved = False

                if not moved:
                    self.handle_transport_full(target, material)
        self.update_status()

    def find_transport(self, start_item):
        visited = set()
        stack = [start_item]
        while stack:
            cur = stack.pop()
            if id(cur) in visited:
                continue
            visited.add(id(cur))
            if isinstance(cur, TransportItem):
                return cur
            for nxt in getattr(cur, "connections_out", []):
                stack.append(nxt)
        return None

    def update_status(self):
        mats = len(self.simulation.materials)
        prods = len(self.simulation.products)
        self.lbl_materials.setText(f"Сырьё: {mats}")
        self.lbl_products.setText(f"Продуктов: {prods}")

        transports = [i for i in self.scene.items(
        ) if isinstance(i, TransportItem)]
        total_storage = 0
        total_capacity = 0
        seen_ids = set()

        for t in transports:
            logic = getattr(t, "logic_obj", None)
            if not isinstance(logic, Transport):
                continue
            if logic.id in seen_ids:
                continue
            seen_ids.add(logic.id)

            try:
                total_storage += len(logic.storage)
                total_capacity += logic.capacity
            except Exception:
                total_storage += len(getattr(t, "storage", []))
                total_capacity += getattr(logic, "capacity", 5)

        self.lbl_transports.setText(
            f"Транспорт: {total_storage}/{total_capacity}")

        dt = getattr(self.simulation, "departed_transports_count", 0)
        dp = getattr(self.simulation, "departed_products_count", 0)
        self.lbl_departed.setText(f"Уехало: {dt} шт., продуктов: {dp}")

    def handle_transport_full(self, transport_item, material):
        if transport_item is None:
            return

        logic = getattr(transport_item, "logic_obj", None)

        try:
            if logic is not None:
                self.simulation.depart_transport(logic)
        except Exception:
            pass

        pos = transport_item.pos()
        incoming = list(getattr(transport_item, "connections_in", []))

        for src in incoming:
            try:
                src.connections_out = [x for x in getattr(
                    src, "connections_out", []) if x is not transport_item]
            except Exception:
                pass
            try:
                new_out_lines = []
                for line in list(getattr(src, "out_lines", [])):
                    if getattr(line, "target", None) is transport_item:
                        try:
                            if line in transport_item.in_lines:
                                transport_item.in_lines.remove(line)
                        except Exception:
                            pass
                        try:
                            self.scene.removeItem(line)
                        except Exception:
                            pass
                    else:
                        new_out_lines.append(line)
                src.out_lines = new_out_lines
            except Exception:
                pass

        try:
            for line in list(getattr(transport_item, "out_lines", [])):
                tgt = getattr(line, "target", None)
                if isinstance(tgt, SvgItem) and line in getattr(tgt, "in_lines", []):
                    try:
                        tgt.in_lines.remove(line)
                    except Exception:
                        pass
                try:
                    self.scene.removeItem(line)
                except Exception:
                    pass
        except Exception:
            pass

        try:
            transport_item.in_lines.clear()
            transport_item.out_lines.clear()
            transport_item.connections_in.clear()
            transport_item.connections_out.clear()
        except Exception:
            pass

        try:
            self.scene.removeItem(transport_item)
        except Exception:
            pass

        try:
            new_logic = self.simulation.add_transport(name="Транспорт")
        except Exception:
            new_logic = Transport(name="Транспорт", capacity=5)
            try:
                self.simulation.transports.append(new_logic)
            except Exception:
                pass

        new_item = TransportItem(new_logic)
        new_item.setPos(pos)
        self.scene.addItem(new_item)

        for src in incoming:
            if all(x is not new_item for x in getattr(src, "connections_out", [])):
                src.connections_out.append(new_item)
            if all(x is not src for x in getattr(new_item, "connections_in", [])):
                new_item.connections_in.append(src)

            line = ConnectionLine(src, new_item)
            self.scene.addItem(line)
            try:
                src.out_lines.append(line)
            except Exception:
                pass
            try:
                new_item.in_lines.append(line)
            except Exception:
                pass

        try:
            ok = False
            if isinstance(new_logic, Transport):
                ok = new_logic.move(material, None, None)
            else:
                if len(new_item.storage) < getattr(new_logic, "capacity", 5):
                    new_item.storage.append(material)
                    ok = True
            if not ok:
                new_item.storage.append(material)
        except Exception:
            try:
                new_item.storage.append(material)
            except Exception:
                pass
        self.update_status()
    def save_to_db(self):
        stats = self.simulation.get_state()
        config = {
            "materials": [m.name for m in self.simulation.materials],
            "machines": [m.name for m in self.simulation.machines],
            "transports": [t.name for t in self.simulation.transports],
        }
        if self.db:
            self.db.save_session(stats, config)
            print("[DB] Состояние сохранено")

    def load_state(self, state_dict):
        """Восстанавливает состояние симуляции из сохранённого словаря (JSON)."""

        self.materials.clear()
        self.machines.clear()
        self.transports.clear()
        self.products.clear()

        try:
            # Материалы
            for m in state_dict.get("materials", []):
                material = RawMaterial(
                    name=m.get("name", "Сырьё"),
                    quantity=m.get("quantity", 1)
                )
                # восстанавливаем id
                if "id" in m:
                    material.id = m["id"]
                self.materials.append(material)

            # Машины
            for machine in state_dict.get("machines", []):
                obj = Machine(
                    name=machine.get("name", "Станок"),
                    efficiency=machine.get("efficiency", 1.0),
                    required_materials=machine.get("required_materials", 1)
                )
                if "id" in machine:
                    obj.id = machine["id"]
                self.machines.append(obj)

            # Транспорт
            for t in state_dict.get("transports", []):
                transport = Transport(
                    name=t.get("name", "Транспорт"),
                    speed=t.get("speed", 1.0),
                    capacity=t.get("capacity", 5)
                )
                if "id" in t:
                    transport.id = t["id"]

                # восстанавливаем загруженность
                stored = t.get("storage", [])
                for m in stored:
                    rm = RawMaterial(
                        name=m.get("name", "Материал"),
                        quantity=m.get("quantity", 1)
                    )
                    transport.storage.append(rm)

                self.transports.append(transport)

            # Продукты
            for p in state_dict.get("products", []):
                product = Product(
                    name=p.get("name", "Продукт")
                )
                if "id" in p:
                    product.id = p["id"]
                self.products.append(product)
            
            for c in state_dict.get("conveyors", []):
                conveyor = Conveyor(
                    name=c.get("name", "Конвейер")
                )
                if "id" in c:
                    conveyor.id = uuid.UUID(c["id"])
                self.conveyors.append(conveyor)

            # Остальные параметры
            self.time = state_dict.get("time", 0.0)
            self.departed_transports_count = state_dict.get("departed_transports_count", 0)
            self.departed_products_count = state_dict.get("departed_products_count", 0)

            print("[LOAD_STATE] Симуляция успешно восстановлена из JSON")

        except Exception as e:
            print(f"[LOAD_STATE] Ошибка при восстановлении: {e}")

    def closeEvent(self, event):
        try:
            self.save_session_stats(finalize=True)
        except Exception:
            pass
        super().closeEvent(event)