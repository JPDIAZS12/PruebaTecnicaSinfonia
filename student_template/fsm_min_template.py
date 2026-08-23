# fsm_min_template.py
"""
Plantilla mínima para la prueba (un solo archivo).
Objetivo: que el/la estudiante defina ESTADOS, TRANSICIONES y la lógica de orquestación.
NO resuelve la tarea; solo da el esqueleto.

Instrucciones:
1) Completa la lista STATES con los nombres de tus estados.
2) Implementa una función on_enter_<ESTADO> por cada estado.
3) Usa self.to("SIGUIENTE") al final de cada función de estado para encadenar la transición.
4) Usa assign_client() para simular la llegada/asignación de un cliente a una mesa.
5) Mantén la máquina CÍCLICA (debe volver a un estado base, p. ej., ESPERA).
"""

from typing import Optional, Tuple, List
from pepper import Pepper
import random

# -----------------------------
# 1) Define aquí tus ESTADOS
# -----------------------------
STATES: List[str] = [
    "INIT", "ESPERA", "TOMAR_PEDIDO", "IR_COCINERO", 
    "COMUNICAR_PEDIDO", "IR_PRODUCTO", "IR_MESA", 
    "COBRAR", "IR_CAJA", "ENTREGAR_CAMBIO"
]

class TaskFSM:
    def __init__(self):
        self.pep = Pepper()
        # Estado inicial (puedes cambiarlo si lo deseas)
        self.state: str = "INIT"
        # Contexto mínimo (añade lo que necesites)
        self.persona: Optional[str] = None
        self.mesa: Optional[int] = None
        
        #Lista de pedidos para el cliente actual
        self.pedido: List[str] = []
        
        #Total del pedido del cliente actual
        self.total: int = 0
        
        #Cambio a entregar al cliente actual
        self.cambio: int = 0
        
        #Contador de clientes atendidos
        self.clientes_atendidos: int = 0
        
        #Contador de vueltas en espera sin clientes
        self.vueltas_espera_vacia: int = 0
        
        #Contador de intentos fallidos de entrega en ir_mesa, para el producto actual
        self.intentos_entrega: int = 0

    # -----------------------------
    # 2) Asignación/Llegada de cliente
    # -----------------------------
    def assign_client(self) -> Tuple[str, int]:
        """Simula que llega un cliente y se sienta en una mesa numerada.
        - Elige una mesa válida de las existentes en el tablero.
        - Elige un nombre de una lista simple.
        - Sienta al cliente adyacente a la mesa con pep.add_person(...).
        Devuelve (nombre, mesa).
        Esta funcion la vas a llamar en el estado en el que llega el cliente
        """
        tables = list(self.pep.get_tables().keys())
        if not tables:
            raise RuntimeError("No hay mesas en el entorno.")
        names = ["ana", "carlos", "maria", "luis", "sofia"]
        self.mesa = random.choice(tables)
        self.persona = random.choice(names)
        self.pep.add_person(self.persona, self.mesa)
        return self.persona, self.mesa

    # -----------------------------
    # Estado INIT
    # -----------------------------
    def on_enter_INIT(self):
        """
        Estado inicial: se crea el tablero (al instanciar Pepper),
        se muestra en consola y luego se transita a ESPERA.
        """
        self.pep.talk("Inicializando tablero...")
        self.pep.draw_grid()
        # Salta automáticamente a ESPERA
        self.to("ESPERA")

    # -----------------------------
    # 3) Ejemplo de estado base (demostración de transición)
    # -----------------------------
    def on_enter_ESPERA(self):
        """
        Estado de espera: anuncia que espera un cliente,
        asigna un cliente nuevo y muestra el tablero.
        """
        # si ya se atendieron los cinco clientes predefinidos, se deja de asignar clientes nuevos
        if self.clientes_atendidos >= 5:
            # cuenta cuantas vueltas lleva esperando sin clientes nuevos
            self.vueltas_espera_vacia += 1
            self.pep.talk(f"Esperando cliente... vuelta {self.vueltas_espera_vacia}/3")
            # despues de tres vueltas de espera vacia se cierra el programa
            if self.vueltas_espera_vacia >= 3:
                self.pep.talk("Ya se atendieron los 5 clientes predefinidos. Finalizando programa.")
                return  # no llama self.to(), termina la ejecución aquí
            # sigue en espera, sin asignar cliente, hasta completar las tres vueltas
            self.to("ESPERA")
            return
        
        self.pep.talk("Esperando cliente...")
        persona, mesa = self.assign_client()
        self.clientes_atendidos += 1
        self.pep.talk(f"Llegó {persona} a la Mesa {mesa}. (Cliente {self.clientes_atendidos}/5)")
        self.pep.draw_grid()
        self.to("TOMAR_PEDIDO")
        # Aquí decides el siguiente estado
        # La idea es que atiendan los 5 clientes predefinidos y despues de eso, se quede esperando a otros clientes respetando el princio de maquina de estados

    # -----------------------------
    # 4) Infra mínima de transiciones
    # -----------------------------
    def to(self, next_state: str):
        if next_state not in STATES:
            raise ValueError(f"Estado '{next_state}' no está en STATES: {STATES}")
        self.state = next_state
        handler_name = f"on_enter_{next_state}"
        if not hasattr(self, handler_name):
            raise AttributeError(f"Falta implementar la función {handler_name}() para el estado '{next_state}'.")
        getattr(self, handler_name)()

    # -----------------------------
    # 5) Arranque del ciclo
    # -----------------------------
    def run(self):
        # Inicia desde el estado actual (por defecto 'ESPERA')
        # IMPORTANTE: asegúrate de que tu maquina de estados sea cíclica.
        self.to(self.state)
        
    #-----------------------------
    # Función de navegación para el robot
    #-----------------------------
    def nav_to_coord(self, target: tuple) -> bool:
        """
        Mueve a Nova paso a paso hasta quedar adyacente a target.
        Se apoya solo en move() y get_nova_current_position().
        """ 
        tr, tc = target
        max_intentos = 50  # evita loops infinitos 
        for _ in range(max_intentos):
            r, c = self.pep.get_nova_current_position()
            
            # si la distancia manhattan a target es uno, ya esta adyacente y no hay que moverse mas
            if abs(r - tr) + abs(c - tc) == 1:
                return True
            
            #Decidir dirección a moverse y pasarsela a move()
            # se prioriza acercar primero la fila y despues la columna
            if r < tr:
                direccion = "down"
            elif r > tr:
                direccion = "up"
            elif c < tc: 
                direccion = "right"
            else:
                direccion = "left"
            
            moved = self.pep.move(direccion)
            
            # si el movimiento elegido fallo porque la celda estaba ocupada, se intenta el eje contrario
            if not moved:
                if direccion in ("up", "down"):
                    if c < tc:
                        direccion = "right"
                    else:
                        direccion = "left"
                else:
                    if r < tr:
                        direccion = "down"
                    else:
                        direccion = "up"
                self.pep.move(direccion)
    
        # si se agotaron los intentos sin quedar adyacente, se reporta que no se logro llegar
        return False
    
    #-----------------------------
    #Función de dirección hacia target para pasarsela a grab_item() asumiendo que nova está adyacente a target
    #-----------------------------
    def direccion_hacia(self, target: tuple) -> str:
        """
        Devuelve la dirección ('up'/'down'/'left'/'right') hacia target,
        asumiendo que Nova ya está adyacente a esa posición.
        """
        # como se asume adyacencia, solo una de estas cuatro comparaciones va a ser cierta
        r, c = self.pep.get_nova_current_position()
        tr, tc = target
        if r < tr:
            return "down"
        elif r > tr:
            return "up"
        elif c < tc:
            return "right"
        else:
            return "left"
    
    #-----------------------------
    #Resto de estados y funciones de transición
    #-----------------------------
    
    def on_enter_TOMAR_PEDIDO(self):
        # nova se acerca al cliente sentado para tomar el pedido
        self.pep.nav_to_person(self.persona)
        self.pep.talk(f"Tomando pedido de {self.persona} en la Mesa {self.mesa}.")
        lista_productos = list(self.pep.get_items().keys())
        # Simula que el cliente pide entre 1 y 3 productos
        cantidad = random.randint(1, 3)
        # se eligen productos al azar sin repetir para armar el pedido
        self.pedido = random.sample(lista_productos, cantidad)
        # se reinicia el total en cada pedido nuevo, para que no se acumule entre clientes
        self.total = 0
        
        # se suma el precio de cada producto del pedido para obtener el total a cobrar
        for producto in self.pedido:
            precio = self.pep.get_item_price(producto)
            self.total += precio
        
        self.pep.talk(f"Pedido de {self.persona}: {', '.join(self.pedido)}.") 
        self.to("IR_COCINERO")
    
    def on_enter_IR_COCINERO(self):
        # nova navega hasta quedar adyacente al cocinero
        self.nav_to_coord(self.pep.get_cook_position())
        self.pep.talk("Llegué donde el cocinero")
        self.to("COMUNICAR_PEDIDO")
    
    def on_enter_COMUNICAR_PEDIDO(self):
        # nova le informa al cocinero los productos pedidos por el cliente
        self.pep.talk(f"Comunicando pedido al cocinero: {', '.join(self.pedido)}.")
        # se simula que el cocinero responde indicando donde estan los productos
        self.pep.talk("El cocinero ya me indicó donde están los productos, empiezo a dirigirme hacía allá.")
        self.to("IR_PRODUCTO")
        
    def on_enter_IR_PRODUCTO(self):
        # se reinicia el contador de intentos de entrega para el producto que se va a recoger ahora
        self.intentos_entrega = 0
        # Se toma el primer producto de la lista de pedidos
        # no se saca de la lista todavia, solo se saca cuando se confirma la entrega en ir_mesa
        producto = self.pedido[0] 
        self.pep.nav_to_item(producto)
        self.pep.talk(f"Llegué al producto {producto}.")
        # se calcula en que direccion quedo el producto respecto a nova, ya adyacente
        direccion = self.direccion_hacia(self.pep.get_item_position(producto))
        self.pep.grab_item(direccion)
        self.pep.talk(f"Recogí el producto {producto}.") 
        self.to("IR_MESA")
        
    def on_enter_IR_MESA(self):
        # nova regresa a la mesa del cliente a entregar el producto que recogio
        self.pep.nav_to_person(self.persona)
        direccion = self.direccion_hacia(self.pep.get_person_position(self.persona))
        entrega = self.pep.give_item(direccion)
        
        if entrega:
            self.pep.talk(f"Entregué el producto {self.pedido[0]} a {self.persona}.")
            # se saca el producto de pendientes solo despues de confirmar que se entrego
            self.pedido.pop(0)
            if self.pedido:
                self.pep.talk(f"Aún quedan productos por entregar.")
                # Regresa a buscar el siguiente producto
                self.to("IR_PRODUCTO")
            else:
                # ya no quedan productos pendientes, se pasa a cobrar el pedido completo
                self.pep.talk(f"Todos los productos entregados, vamos a cobrar.")
                self.to("COBRAR")
        else:
            # si la entrega falla, se reintenta volviendo a este mismo estado, pero con un limite de intentos
            # para no reintentar de forma indefinida y agotar la pila de llamadas
            self.intentos_entrega += 1
            if self.intentos_entrega >= 3:
                # se agotaron los intentos, se sigue adelante para no dejar la maquina bloqueada
                self.pep.talk(f"No logré entregar {self.pedido[0]} tras varios intentos, continuo de todas formas.")
                self.pedido.pop(0)
                if self.pedido:
                    self.to("IR_PRODUCTO")
                else:
                    self.to("COBRAR")
            else:
                self.pep.talk("No logré entregar el producto, reintentando.")
                self.to("IR_MESA")
            
    def on_enter_COBRAR(self):
        #Simula el pago aleatorio de un cliente
        # el pago siempre es mayor o igual al total, para que el cambio nunca sea negativo
        pago = random.randint(self.total, self.total + 20) 
        self.cambio = pago - self.total
        self.pep.talk(f"El cliente pagó {pago}. El total es: {self.total}. Su cambio es: {self.cambio}.")
        
        # si hay cambio que entregar, nova debe pasar por la caja antes de volver al cliente
        if self.cambio > 0:
            self.pep.talk(f"Debo entregar un cambio de {self.cambio}.")
            self.to("IR_CAJA")
        else:
            # si no hay cambio, el ciclo se cierra directo, sin pasar por caja
            self.pep.talk("No hay cambio que entregar.")
            self.to("ESPERA")
    
    def on_enter_IR_CAJA(self):
        # nova navega hasta quedar adyacente a la caja
        self.nav_to_coord(self.pep.get_cashier_position())
        self.pep.talk("Llegué a la caja.")
        self.to("ENTREGAR_CAMBIO")
    
    def on_enter_ENTREGAR_CAMBIO(self):
        # nova regresa a la mesa del cliente para entregarle el cambio
        self.pep.nav_to_person(self.persona)
        # no existe un objeto de dinero en pepper.py, por eso el cambio se simula solo con talk, sin usar give_item
        self.pep.talk(f"Entregando cambio de {self.cambio} a {self.persona}.")
        self.pep.talk("Cambio entregado. Gracias por su visita.")
        # se cierra el ciclo volviendo al estado de espera
        self.to("ESPERA")
        

if __name__ == "__main__":
    TaskFSM().run()