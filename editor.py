#laba4
import sys
import math
from abc import ABC, abstractmethod
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QToolBar, QAction,
    QColorDialog, QSizePolicy
)
from PyQt5.QtCore import Qt, QObject, pyqtSignal, QRect, QPoint
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QPolygon


DEFAULT_SIZE  = 40
DEFAULT_LINE  = 60
RESIZE_STEP   = 1.1
MOVE_SMALL    = 1
MOVE_LARGE    = 10


class Shape(ABC):

    def __init__(self, x: int, y: int, color: QColor = None):
        self.x = x
        self.y = y
        self.color = color or QColor(255, 210, 100)
        self.selected = False


    @abstractmethod
    def draw(self, painter: QPainter) -> None: ...

    @abstractmethod
    def contains(self, x: int, y: int) -> bool: ...

    @abstractmethod
    def bounding_rect(self) -> QRect:
        ...

    @abstractmethod
    def _scale_geometry(self, factor: float) -> None:
        ...


    def move(self, dx: int, dy: int, canvas_w: int, canvas_h: int) -> None:
        self.x += dx
        self.y += dy
        self.clamp_to_bounds(canvas_w, canvas_h)

    def resize(self, factor: float, canvas_w: int, canvas_h: int) -> None:
        self._scale_geometry(factor)
        self.clamp_to_bounds(canvas_w, canvas_h)

    def clamp_to_bounds(self, canvas_w: int, canvas_h: int) -> None:
        r = self.bounding_rect()
        if r.left() < 0:
            self.x -= r.left()
        if r.top() < 0:
            self.y -= r.top()
        r = self.bounding_rect()
        if r.right() > canvas_w:
            self.x -= (r.right() - canvas_w)
        if r.bottom() > canvas_h:
            self.y -= (r.bottom() - canvas_h)

    def draw_selection_overlay(self, painter: QPainter) -> None:
        pen = QPen(QColor(220, 30, 30), 1, Qt.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(self.bounding_rect().adjusted(-3, -3, 3, 3))

    def set_color(self, color: QColor) -> None:
        self.color = color


class Circle(Shape):
    def __init__(self, x, y, color=None, radius=DEFAULT_SIZE):
        super().__init__(x, y, color)
        self.radius = radius

    def bounding_rect(self) -> QRect:
        return QRect(self.x - self.radius, self.y - self.radius,
                     self.radius * 2, self.radius * 2)

    def contains(self, x, y) -> bool:
        return (x - self.x) ** 2 + (y - self.y) ** 2 <= self.radius ** 2

    def _scale_geometry(self, factor):
        self.radius = max(5, int(self.radius * factor))

    def draw(self, painter: QPainter):
        painter.setBrush(QBrush(self.color))
        painter.setPen(QPen(self.color.darker(140), 2))
        painter.drawEllipse(self.bounding_rect())
        if self.selected:
            self.draw_selection_overlay(painter)


class Ellipse(Shape):
    def __init__(self, x, y, color=None, rx=DEFAULT_SIZE, ry=DEFAULT_SIZE // 2):
        super().__init__(x, y, color)
        self.rx = rx
        self.ry = ry

    def bounding_rect(self) -> QRect:
        return QRect(self.x - self.rx, self.y - self.ry,
                     self.rx * 2, self.ry * 2)

    def contains(self, x, y) -> bool:
        return ((x - self.x) / self.rx) ** 2 + ((y - self.y) / self.ry) ** 2 <= 1.0

    def _scale_geometry(self, factor):
        self.rx = max(5, int(self.rx * factor))
        self.ry = max(4, int(self.ry * factor))

    def draw(self, painter: QPainter):
        painter.setBrush(QBrush(self.color))
        painter.setPen(QPen(self.color.darker(140), 2))
        painter.drawEllipse(self.bounding_rect())
        if self.selected:
            self.draw_selection_overlay(painter)


class Rectangle(Shape):
    def __init__(self, x, y, color=None, w=DEFAULT_SIZE * 2, h=DEFAULT_SIZE):
        super().__init__(x, y, color)
        self.w = w
        self.h = h

    def bounding_rect(self) -> QRect:
        return QRect(self.x - self.w // 2, self.y - self.h // 2, self.w, self.h)

    def contains(self, x, y) -> bool:
        return self.bounding_rect().contains(x, y)

    def _scale_geometry(self, factor):
        self.w = max(10, int(self.w * factor))
        self.h = max(8, int(self.h * factor))

    def draw(self, painter: QPainter):
        painter.setBrush(QBrush(self.color))
        painter.setPen(QPen(self.color.darker(140), 2))
        painter.drawRect(self.bounding_rect())
        if self.selected:
            self.draw_selection_overlay(painter)


class Square(Rectangle):

    def __init__(self, x, y, color=None, side=DEFAULT_SIZE):
        super().__init__(x, y, color, w=side, h=side)

    def _scale_geometry(self, factor):
        new_side = max(10, int(self.w * factor))
        self.w = new_side
        self.h = new_side


class Triangle(Shape):

    def __init__(self, x, y, color=None, side=DEFAULT_SIZE * 2):
        super().__init__(x, y, color)
        self.side = side

    def _vertices(self):
        h = self.side * math.sqrt(3) / 2
        top_offset = int(2 * h / 3)
        bot_offset = int(h / 3)
        return [
            QPoint(self.x,                  self.y - top_offset),
            QPoint(self.x - self.side // 2, self.y + bot_offset),
            QPoint(self.x + self.side // 2, self.y + bot_offset),
        ]

    def bounding_rect(self) -> QRect:
        pts = self._vertices()
        xs = [p.x() for p in pts]
        ys = [p.y() for p in pts]
        return QRect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

    def contains(self, px, py) -> bool:
        v = self._vertices()

        def sign(p1, p2, p3):
            return (p1.x() - p3.x()) * (p2.y() - p3.y()) - \
                   (p2.x() - p3.x()) * (p1.y() - p3.y())

        p = QPoint(px, py)
        d1 = sign(p, v[0], v[1])
        d2 = sign(p, v[1], v[2])
        d3 = sign(p, v[2], v[0])
        has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
        has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
        return not (has_neg and has_pos)

    def _scale_geometry(self, factor):
        self.side = max(10, int(self.side * factor))

    def draw(self, painter: QPainter):
        poly = QPolygon(self._vertices())
        painter.setBrush(QBrush(self.color))
        painter.setPen(QPen(self.color.darker(140), 2))
        painter.drawPolygon(poly)
        if self.selected:
            self.draw_selection_overlay(painter)


class Line(Shape):

    def __init__(self, x, y, color=None, dx=DEFAULT_LINE, dy=0):
        super().__init__(x, y, color)
        self.dx = dx
        self.dy = dy

    def _endpoints(self):
        return (self.x - self.dx, self.y - self.dy,
                self.x + self.dx, self.y + self.dy)

    def bounding_rect(self) -> QRect:
        x1, y1, x2, y2 = self._endpoints()
        left = min(x1, x2)
        top = min(y1, y2)
        w = max(abs(self.dx * 2), 1)
        h = max(abs(self.dy * 2), 1)
        return QRect(left, top, w, h)

    def contains(self, px, py, tol=6) -> bool:
        x1, y1, x2, y2 = self._endpoints()
        lx, ly = x2 - x1, y2 - y1
        seg_len_sq = lx * lx + ly * ly
        if seg_len_sq == 0:
            return math.hypot(px - x1, py - y1) <= tol
        t = max(0.0, min(1.0, ((px - x1) * lx + (py - y1) * ly) / seg_len_sq))
        nx = x1 + t * lx
        ny = y1 + t * ly
        return math.hypot(px - nx, py - ny) <= tol

    def _scale_geometry(self, factor):
        self.dx = max(5, int(self.dx * factor))
        self.dy = int(self.dy * factor)

    def draw(self, painter: QPainter):
        x1, y1, x2, y2 = self._endpoints()
        pen = QPen(self.color, 3)
        if self.selected:
            pen.setColor(self.color.darker(140))
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawLine(x1, y1, x2, y2)
        if self.selected:
            self.draw_selection_overlay(painter)


class ShapeContainer:

    def __init__(self):
        self.__items = []
        self.__index = 0


    def add(self, shape: Shape) -> None:
        self.__items.append(shape)

    def first(self) -> None:
        self.__index = 0

    def next(self) -> None:
        self.__index += 1

    def eol(self) -> bool:
        return self.__index >= len(self.__items)

    def getObject(self) -> Shape:
        return self.__items[self.__index]


    def count(self) -> int:
        return len(self.__items)

    def selected_count(self) -> int:
        return sum(1 for s in self.__items if s.selected)

    def deselect_all(self) -> None:
        for s in self.__items:
            s.selected = False

    def select_all(self) -> None:
        for s in self.__items:
            s.selected = True

    def remove_selected(self) -> None:
        self.__items = [s for s in self.__items if not s.selected]

    def find_at(self, x: int, y: int):
        for s in reversed(self.__items):
            if s.contains(x, y):
                return s
        return None

    def all_shapes(self):
        return list(self.__items)


class ShapeModel(QObject):
    changed = pyqtSignal()

    TOOLS = ("circle", "ellipse", "rectangle", "square", "triangle", "line")
    TOOL_LABELS = {
        "circle":    "Круг",
        "ellipse":   "Эллипс",
        "rectangle": "Прямоугольник",
        "square":    "Квадрат",
        "triangle":  "Треугольник",
        "line":      "Отрезок",
    }

    def __init__(self):
        super().__init__()
        self.container = ShapeContainer()
        self.current_tool = "circle"

    def set_tool(self, tool_name: str) -> None:
        if tool_name in self.TOOLS:
            self.current_tool = tool_name
            self.changed.emit()

    def _create_shape(self, tool: str, x: int, y: int) -> Shape:
        mapping = {
            "circle":    lambda: Circle(x, y),
            "ellipse":   lambda: Ellipse(x, y),
            "rectangle": lambda: Rectangle(x, y),
            "square":    lambda: Square(x, y),
            "triangle":  lambda: Triangle(x, y),
            "line":      lambda: Line(x, y),
        }
        factory = mapping.get(tool)
        return factory() if factory else None

    def add_shape_at(self, x: int, y: int) -> None:
        shape = self._create_shape(self.current_tool, x, y)
        if shape:
            self.container.add(shape)
            self.changed.emit()

    def click_at(self, x: int, y: int, ctrl: bool) -> None:
        hit = self.container.find_at(x, y)
        if hit:
            if ctrl:
                hit.selected = not hit.selected
            else:
                if not hit.selected:
                    self.container.deselect_all()
                hit.selected = True
        else:
            self.container.deselect_all()
            self.add_shape_at(x, y)
        self.changed.emit()

    def deselect_all(self) -> None:
        self.container.deselect_all()
        self.changed.emit()

    def select_all(self) -> None:
        self.container.select_all()
        self.changed.emit()

    def delete_selected(self) -> None:
        self.container.remove_selected()
        self.changed.emit()

    def move_selected(self, dx: int, dy: int, canvas_w: int, canvas_h: int) -> None:
        for s in self.container.all_shapes():
            if s.selected:
                s.move(dx, dy, canvas_w, canvas_h)
        self.changed.emit()

    def resize_selected(self, factor: float, canvas_w: int, canvas_h: int) -> None:
        for s in self.container.all_shapes():
            if s.selected:
                s.resize(factor, canvas_w, canvas_h)
        self.changed.emit()

    def set_color_selected(self, color: QColor) -> None:
        for s in self.container.all_shapes():
            if s.selected:
                s.set_color(color)
        self.changed.emit()

    def status_text(self) -> str:
        c = self.container
        label = self.TOOL_LABELS.get(self.current_tool, self.current_tool)
        return (f"Фигур: {c.count()}  |  "
                f"Выделено: {c.selected_count()}  |  "
                f"Инструмент: {label}  |  "
                f"ЛКМ — добавить/выделить  |  Ctrl+ЛКМ — мульти  |  "
                f"Стрелки — двигать  |  +/- — размер  |  Del — удалить")


class Canvas(QWidget):
    def __init__(self, model: ShapeModel):
        super().__init__()
        self.model = model
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(600, 400)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.model.changed.connect(self.update)


    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(245, 245, 245))

        self.model.container.first()
        while not self.model.container.eol():
            self.model.container.getObject().draw(p)
            self.model.container.next()


    def mousePressEvent(self, event):
        if event.button() != Qt.LeftButton:
            return
        ctrl = bool(event.modifiers() & Qt.ControlModifier)
        self.model.click_at(event.x(), event.y(), ctrl)


    def keyPressEvent(self, event):
        key = event.key()
        mods = event.modifiers()
        shift = bool(mods & Qt.ShiftModifier)
        ctrl = bool(mods & Qt.ControlModifier)
        w, h = self.width(), self.height()
        step = MOVE_LARGE if shift else MOVE_SMALL

        if key == Qt.Key_Delete:
            self.model.delete_selected()
        elif key == Qt.Key_Escape:
            self.model.deselect_all()
        elif ctrl and key == Qt.Key_A:
            self.model.select_all()
        elif key == Qt.Key_Left:
            self.model.move_selected(-step, 0, w, h)
        elif key == Qt.Key_Right:
            self.model.move_selected(step, 0, w, h)
        elif key == Qt.Key_Up:
            self.model.move_selected(0, -step, w, h)
        elif key == Qt.Key_Down:
            self.model.move_selected(0, step, w, h)
        elif key in (Qt.Key_Plus, Qt.Key_Equal):
            self.model.resize_selected(RESIZE_STEP, w, h)
        elif key == Qt.Key_Minus:
            self.model.resize_selected(1.0 / RESIZE_STEP, w, h)
        else:
            super().keyPressEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Лаб. 4 — Визуальный редактор")
        self.resize(900, 650)

        self.model = ShapeModel()
        self.canvas = Canvas(self.model)
        self.setCentralWidget(self.canvas)

        self._build_menu()
        self._build_toolbar()
        self.statusBar()

        self.model.changed.connect(self._update_status)
        self._update_status()
        self.canvas.setFocus()


    def _build_menu(self):
        mb = self.menuBar()

        shapes_menu = mb.addMenu("Фигуры")
        for tool in ShapeModel.TOOLS:
            label = ShapeModel.TOOL_LABELS[tool]
            act = QAction(label, self)
            act.triggered.connect(lambda checked, t=tool: self._select_tool(t))
            shapes_menu.addAction(act)

        edit_menu = mb.addMenu("Правка")
        act_all = QAction("Выделить все\tCtrl+A", self)
        act_del = QAction("Удалить выделенные\tDel", self)
        act_col = QAction("Цвет...", self)
        act_all.triggered.connect(self.model.select_all)
        act_del.triggered.connect(self.model.delete_selected)
        act_col.triggered.connect(self._change_color)
        edit_menu.addAction(act_all)
        edit_menu.addAction(act_del)
        edit_menu.addSeparator()
        edit_menu.addAction(act_col)


    def _build_toolbar(self):
        tb = QToolBar("Инструменты", self)
        tb.setMovable(False)
        self.addToolBar(Qt.TopToolBarArea, tb)

        self._tool_actions = {}
        for tool in ShapeModel.TOOLS:
            label = ShapeModel.TOOL_LABELS[tool]
            act = QAction(label, self)
            act.setCheckable(True)
            act.triggered.connect(lambda checked, t=tool: self._select_tool(t))
            tb.addAction(act)
            self._tool_actions[tool] = act

        self._tool_actions[self.model.current_tool].setChecked(True)

        tb.addSeparator()

        del_act = QAction("Удалить", self)
        del_act.triggered.connect(self.model.delete_selected)
        tb.addAction(del_act)

        col_act = QAction("Цвет...", self)
        col_act.triggered.connect(self._change_color)
        tb.addAction(col_act)

    def _select_tool(self, tool: str):
        self.model.set_tool(tool)
        for t, act in self._tool_actions.items():
            act.setChecked(t == tool)
        self.canvas.setFocus()


    def _change_color(self):
        color = QColorDialog.getColor(parent=self)
        if color.isValid():
            self.model.set_color_selected(color)
        self.canvas.setFocus()


    def _update_status(self):
        self.statusBar().showMessage(self.model.status_text())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())
