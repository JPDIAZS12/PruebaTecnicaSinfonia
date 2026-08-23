
"""
pepper.py (versión simplificada para la prueba)
-----------------------------------------------
Librería mínima que simula un entorno de grilla para Nova.

Incluye:
- Construcción del tablero (matriz de enteros) sin animación.
- Colocación aleatoria de entidades: 3 mesas, cocinero, caja, 8 productos.
- Métodos de habla/escucha.
- Movimiento paso a paso y navegación a item/persona (BFS simple hasta quedar ADYACENTE).
- Tomar (grab) y entregar (give) objetos en una dirección.
- Consultas de quién/qué hay al frente (get_people_name, get_item_name).
- Dibujo del tablero en consola (con leyenda).

Convenciones de celdas (valores enteros en la grilla):
0 = vacío
1 = Nova
2 = Mesa
3 = Cocinero
4 = Caja
5 = Producto
6 = Persona (cliente)  [si se agregan con add_person]

Notas importantes para los estudiantes:
- Nova NO atraviesa entidades (mesas, cocinero, caja, productos, personas). Debe rodearlas.
- Para interactuar (give/grab), Nova debe estar ADYACENTE (arriba/abajo/izq/der) al objetivo.
- Los nombres de personas y productos se almacenan en estructuras aparte.
"""

from typing import List, Tuple, Dict, Optional
import random
from collections import deque

Coord = Tuple[int, int]

DIRECTIONS: Dict[str, Coord] = {
    "up":    (-1, 0),
    "down":  (1, 0),
    "left":  (0, -1),
    "right": (0, 1),
}

class Pepper:
    def __init__(self, grid_size: int = 10, seed: Optional[int] = None):
        self._grid_size = grid_size
        if seed is not None:
            random.seed(seed)

        # Grilla y posición de Nova
        self._grid: List[List[int]] = [[0 for _ in range(grid_size)] for _ in range(grid_size)]
        self._nova_pos: Coord = (0, 0)

        # Estructuras semánticas
        self._tables: Dict[int, Coord] = {}            # mesa_num -> coord
        self._cook_pos: Optional[Coord] = None         # posición del cocinero
        self._cashier_pos: Optional[Coord] = None      # posición de la caja
        self._items: Dict[str, Tuple[Coord, int]] = {}           # nombre_item -> coord
        self._people: Dict[str, Coord] = {}            # nombre_persona -> coord
        self._nova_item: Optional[Tuple[str, int]] = None          # item que lleva Nova (si alguno)

        # Construir mundo
        self._random_setup()

    def get_nova_current_position(self) -> Coord:
        return self._nova_pos

    def get_table_position(self, table_number: int) -> Optional[Coord]:
        return self._tables.get(table_number)

    def get_tables(self) -> Dict[int, Coord]:
        # Copia superficial suficiente (tuplas son inmutables)
        return dict(self._tables)

    def get_cook_position(self) -> Optional[Coord]:
        return self._cook_pos

    def get_cashier_position(self) -> Optional[Coord]:
        return self._cashier_pos

    def get_item_position(self, item_name: str) -> Optional[Coord]:
        entry = self._items.get(item_name)
        if entry:
            return entry[0]
        return None

    def get_items(self) -> Dict[str, Coord]:
        """Devuelve solo las posiciones de los items (no precios)."""
        return {name: pos for name, (pos, precio) in self._items.items()}
    
    def get_item_price(self, item_name: str) -> Optional[int]:
        """Devuelve el precio de un producto si existe."""
        entry = self._items.get(item_name)
        if entry:
            return entry[1]
        return None

    def get_person_position(self, name: str) -> Optional[Coord]:
        return self._people.get(name)

    def get_people(self) -> Dict[str, Coord]:
        return dict(self._people)

    # -------------- Construcción del tablero --------------
    def _random_free_cell(self) -> Coord:
        """Devuelve una celda libre aleatoria (0)."""
        while True:
            r = random.randint(0, self._grid_size - 1)
            c = random.randint(0, self._grid_size - 1)
            if self._grid[r][c] == 0:
                return (r, c)

    def _place(self, coord: Coord, code: int):
        """Coloca una entidad en la grilla si está libre."""
        r, c = coord
        if self._grid[r][c] != 0:
            raise ValueError("Celda ocupada al intentar colocar entidad.")
        self._grid[r][c] = code

    def _random_setup(self):
        # Posición inicial de Nova
        self._nova_pos = self._random_free_cell()
        self._place(self._nova_pos, 1)

        # 3 mesas numeradas
        for mesa in range(1, 4):
            pos = self._random_free_cell()
            self._place(pos, 2)
            self._tables[mesa] = pos

        # Cocinero
        self._cook_pos = self._random_free_cell()
        self._place(self._cook_pos, 3)

        # Caja
        self._cashier_pos = self._random_free_cell()
        self._place(self._cashier_pos, 4)

        # 8 productos
        product_names = ["Calentao", "Patacon con hogao", "Ajiaco", "Sancocho",
                         "Arepa rellena", "Pasta", "Bowl", "Pescado"]
        for name in product_names:
            pos = self._random_free_cell()
            self._place(pos, 5)
            precio = random.randint(10, 50)  # precio ficticio
            self._items[name] = (pos, precio)

    # -------------- Utilidades de consola --------------
    def draw_grid(self):
        """Imprime la grilla de enteros y una pequeña leyenda."""
        for r in range(self._grid_size):
            print(" ".join(f"{self._grid[r][c]:1d}" for c in range(self._grid_size)))
        print("\nLeyenda: 0=vacío  1=Nova  2=Mesa  3=Cocinero  4=Caja  5=Producto  6=Persona")

    # -------------- Comunicación --------------
    def talk(self, text: str, language: str = "Spanish"):
        print(f"[Nova-{language}]: {text}")

    def speech2text_srv(self, seconds: int = 0, lang: str = "spa") -> Optional[str]:
        # Simulación simple: devuelve una cadena fija o None
        return "ok"

    # -------------- Movimiento y navegación --------------
    def _in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self._grid_size and 0 <= c < self._grid_size

    def _is_passable(self, r: int, c: int) -> bool:
        """Nova solo puede caminar sobre celdas vacías (0)."""
        return self._in_bounds(r, c) and self._grid[r][c] == 0

    def move(self, direction: str) -> bool:
        """Mueve a Nova una celda en la dirección dada si la celda destino está libre."""
        if direction not in DIRECTIONS:
            return False
        dr, dc = DIRECTIONS[direction]
        r, c = self._nova_pos
        nr, nc = r + dr, c + dc
        if self._is_passable(nr, nc):
            self._grid[r][c] = 0
            self._grid[nr][nc] = 1
            self._nova_pos = (nr, nc)
            return True
        return False

    def _neighbors(self, r: int, c: int) -> List[Coord]:
        ns = []
        for dr, dc in DIRECTIONS.values():
            nr, nc = r + dr, c + dc
            if self._is_passable(nr, nc):
                ns.append((nr, nc))
        return ns

    def _bfs_to_adjacent(self, target: Coord) -> List[Coord]:
        """Encuentra un camino hasta quedar ADYACENTE al objetivo."""
        sr, sc = self._nova_pos
        tr, tc = target
        if abs(sr - tr) + abs(sc - tc) == 1:
            return []
        visited = set()
        prev: Dict[Coord, Optional[Coord]] = {}
        q = deque()
        q.append((sr, sc))
        visited.add((sr, sc))
        prev[(sr, sc)] = None

        def is_adjacent(r: int, c: int) -> bool:
            return abs(r - tr) + abs(c - tc) == 1

        found: Optional[Coord] = None
        while q:
            r, c = q.popleft()
            if is_adjacent(r, c):
                found = (r, c)
                break
            for nr, nc in self._neighbors(r, c):
                if (nr, nc) not in visited:
                    visited.add((nr, nc))
                    prev[(nr, nc)] = (r, c)
                    q.append((nr, nc))

        if found is None:
            return []

        path: List[Coord] = []
        cur = found
        while cur is not None:
            path.append(cur)
            cur = prev[cur]
        path.reverse()
        return path

    def _follow_path(self, path: List[Coord]):
        for (nr, nc) in path:
            r, c = self._nova_pos
            self._grid[r][c] = 0
            self._grid[nr][nc] = 1
            self._nova_pos = (nr, nc)

    def get_pepper_current_position(self) -> Coord:
        return self._nova_pos

    # -------------- Personas y productos --------------
    def add_person(self, name: str, table_number: int):
        """Coloca una persona en una celda libre ADYACENTE a la mesa indicada."""
        if table_number not in self._tables:
            raise ValueError("Número de mesa inválido.")
        r, c = self._tables[table_number]
        placed = False
        for dr, dc in DIRECTIONS.values():
            nr, nc = r + dr, c + dc
            if self._is_passable(nr, nc):
                self._grid[nr][nc] = 6
                self._people[name] = (nr, nc)
                placed = True
                break
        if not placed:
            # Último recurso: cualquier celda libre
            pr, pc = self._random_free_cell()
            self._grid[pr][pc] = 6
            self._people[name] = (pr, pc)

    def get_item_name(self, direction: str) -> Optional[str]:
        if direction not in DIRECTIONS:
            return None
        dr, dc = DIRECTIONS[direction]
        r, c = self._nova_pos
        nr, nc = r + dr, c + dc
        for name, (pos, precio) in self._items.items():
            if pos == (nr, nc):
                return name
        return None

    # -------------- Acciones compuestas: navegar/recoger/entregar --------------
    def nav_to_person(self, name: str) -> bool:
        if name not in self._people:
            return False
        target = self._people[name]
        path = self._bfs_to_adjacent(target)
        if not path and (abs(self._nova_pos[0] - target[0]) + abs(self._nova_pos[1] - target[1]) != 1):
            return False
        self._follow_path(path)
        return True

    def nav_to_item(self, item: str) -> bool:
        if item not in self._items:
            return False
        target, _precio = self._items[item]
        path = self._bfs_to_adjacent(target)
        if not path and (abs(self._nova_pos[0] - target[0]) + abs(self._nova_pos[1] - target[1]) != 1):
            return False
        self._follow_path(path)
        return True

    def grab_item(self, direction: str) -> bool:
        if self._nova_item is not None:
            return False
        if direction not in DIRECTIONS:
            return False

        dr, dc = DIRECTIONS[direction]
        r, c = self._nova_pos
        nr, nc = r + dr, c + dc

        # Buscar un item EXACTAMENTE en la celda adyacente (nr, nc)
        for name, (pos, price) in self._items.items():
            if pos == (nr, nc):
                # NO lo eliminamos del tablero ni del dict
                # Solo marcamos que Nova lo "lleva"
                self._nova_item = (name, price)
                return True
        return False


    def give_item(self, direction: str) -> bool:
        if self._nova_item is None:
            return False
        if direction not in DIRECTIONS:
            return False

        dr, dc = DIRECTIONS[direction]
        r, c = self._nova_pos
        nr, nc = r + dr, c + dc

        for _pname, (pr, pc) in self._people.items():
            if (pr, pc) == (nr, nc):
                self._nova_item = None
                return True
        return False
