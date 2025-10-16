# web_wormy_controls.py
import io
import threading
import time
import random
from flask import Flask, Response, render_template_string, stream_with_context, request, jsonify
from flask_socketio import SocketIO, emit, join_room, leave_room
import pygame
from PIL import Image

# --- Configuración ---
WIDTH, HEIGHT = 640, 480
FPS = 12
CELL = 20
COLS, ROWS = WIDTH // CELL, HEIGHT // CELL

# --- Estado de juego por salas ---
rooms = {}  # {room_id: {snake1: [...], snake2: [...], apple: (...), players: {...}}}
running = True
lock = threading.Lock()  # sincronizar acceso a estado

def init_room(room_id):
    """Inicializa una nueva sala con estado de juego"""
    rooms[room_id] = {
        "snake1": [(5, 5), (4, 5), (3, 5)],
        "snake2": [(10, 10), (9, 10), (8, 10)],
        "dir1": "RIGHT",
        "dir2": "RIGHT", 
        "pending1": "RIGHT",
        "pending2": "RIGHT",
        "apple": (15, 7),
        "players": {1: {"assigned": False, "socket_id": None}, 2: {"assigned": False, "socket_id": None}}
    }

# --- Pygame "fuera de pantalla" ---
pygame.init()
surface = pygame.Surface((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# --- Flask con SocketIO ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'wormy_secret_key'
socketio = SocketIO(app, cors_allowed_origins="*")

from flask import send_from_directory
import os

PUBLIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")

@app.route('/public/<path:filename>')
def public_files(filename):
    """Serve files from the public/ directory"""
    return send_from_directory(PUBLIC_DIR, filename)

# HTML con botones Join y envío de player id en /
with open(os.path.join(PUBLIC_DIR, "index.html"), "r", encoding="utf-8") as f:
    HTML = f.read()


@app.after_request
def add_no_cache(resp):
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    return resp

@app.route("/")
def index():
    return render_template_string(HTML)

@socketio.on('join_room')
def handle_join_room(data):
    """Unirse a una sala y asignar jugador"""
    room_id = data.get('room_id', 'default')
    socket_id = request.sid
    
    with lock:
        # Inicializar sala si no existe
        if room_id not in rooms:
            init_room(room_id)
        
        # Buscar slot libre
        room = rooms[room_id]
        player_assigned = 0
        
        if not room["players"][1]["assigned"]:
            room["players"][1]["assigned"] = True
            room["players"][1]["socket_id"] = socket_id
            player_assigned = 1
        elif not room["players"][2]["assigned"]:
            room["players"][2]["assigned"] = True
            room["players"][2]["socket_id"] = socket_id
            player_assigned = 2
        
        # Unirse a la sala
        join_room(room_id)
        
        # Enviar confirmación al cliente
        emit('player_assigned', {'player': player_assigned, 'room_id': room_id})
        
        # Notificar a otros jugadores en la sala
        if player_assigned > 0:
            emit('player_joined', {'player': player_assigned}, room=room_id, include_self=False)

@app.route("/stream.mjpg")
def stream():
    @stream_with_context
    def generate():
        boundary = b"--frame"
        while running:
            frame = get_frame_bytes()
            yield boundary + b"\r\n" \
                  + b"Content-Type: image/jpeg\r\n" \
                  + b"Cache-Control: no-store\r\n" \
                  + b"Content-Length: " + str(len(frame)).encode() + b"\r\n\r\n" \
                  + frame + b"\r\n"
            time.sleep(1.0 / FPS)
    return Response(generate(), mimetype="multipart/x-mixed-replace; boundary=frame")

@socketio.on('player_input')
def handle_player_input(data):
    """Recibe dirección desde el cliente para un jugador en su sala"""
    player = int(data.get("player", 0))
    direction = str(data.get("direction", "")).upper()
    room_id = data.get("room_id", "default")
    
    if player not in (1, 2) or direction not in ("UP", "DOWN", "LEFT", "RIGHT"):
        emit('input_error', {'error': 'invalid input'})
        return
    
    if room_id not in rooms:
        emit('input_error', {'error': 'room not found'})
        return
    
    opposite = {"UP":"DOWN","DOWN":"UP","LEFT":"RIGHT","RIGHT":"LEFT"}
    with lock:
        room = rooms[room_id]
        
        if player == 1:
            # evitar reversa inmediata
            if direction != opposite.get(room["dir1"], ""):
                room["pending1"] = direction
        else:
            if direction != opposite.get(room["dir2"], ""):
                room["pending2"] = direction

# --- Lógica del juego ---
def new_apple():
    return (random.randint(0, COLS-1), random.randint(0, ROWS-1))

def update_game():
    """Actualiza el juego para todas las salas activas"""
    with lock:
        for room_id, room in rooms.items():
            # aplicar pendientes (evitar reversa)
            opp = {"UP":"DOWN","DOWN":"UP","LEFT":"RIGHT","RIGHT":"LEFT"}
            if room["pending1"] != opp.get(room["dir1"], ""):
                room["dir1"] = room["pending1"]
            if room["pending2"] != opp.get(room["dir2"], ""):
                room["dir2"] = room["pending2"]

            # mover gusano 1
            hx1, hy1 = room["snake1"][0]
            if room["dir1"] == "UP": hy1 -= 1
            elif room["dir1"] == "DOWN": hy1 += 1
            elif room["dir1"] == "LEFT": hx1 -= 1
            elif room["dir1"] == "RIGHT": hx1 += 1
            new_head1 = (hx1, hy1)

            # mover gusano 2
            hx2, hy2 = room["snake2"][0]
            if room["dir2"] == "UP": hy2 -= 1
            elif room["dir2"] == "DOWN": hy2 += 1
            elif room["dir2"] == "LEFT": hx2 -= 1
            elif room["dir2"] == "RIGHT": hx2 += 1
            new_head2 = (hx2, hy2)

            # colisiones y reglas:
            def collided(head, snake, other_snake):
                return not (0 <= head[0] < COLS and 0 <= head[1] < ROWS) or (head in snake[1:]) or (head in other_snake)

            # comprobar colisiones antes de insertar
            if collided(new_head1, room["snake1"], room["snake2"]):
                room["snake1"] = [(5,5), (4,5), (3,5)]
                room["dir1"] = "RIGHT"
                room["pending1"] = "RIGHT"
            else:
                if new_head1 == room["apple"]:
                    room["snake1"].insert(0, new_head1)
                    room["apple"] = new_apple()
                else:
                    room["snake1"].pop()
                    room["snake1"].insert(0, new_head1)

            if collided(new_head2, room["snake2"], room["snake1"]):
                room["snake2"] = [(10,10), (9,10), (8,10)]
                room["dir2"] = "RIGHT"
                room["pending2"] = "RIGHT"
            else:
                if new_head2 == room["apple"]:
                    room["snake2"].insert(0, new_head2)
                    room["apple"] = new_apple()
                else:
                    room["snake2"].pop()
                    room["snake2"].insert(0, new_head2)
            
            # Enviar estado actualizado a la sala
            socketio.emit('game_state', {
                'snake1': room["snake1"],
                'snake2': room["snake2"], 
                'apple': room["apple"]
            }, room=room_id)

def draw_frame(room_id="default"):
    """Dibuja el frame en la surface para una sala específica (usa lock)."""
    with lock:
        if room_id not in rooms:
            return
        
        room = rooms[room_id]
        surface.fill((0,0,0))
        # opción: grid
        # for x in range(0, WIDTH, CELL): pygame.draw.line(surface, (40,40,40), (x,0), (x,HEIGHT))
        # for y in range(0, HEIGHT, CELL): pygame.draw.line(surface, (40,40,40), (0,y), (WIDTH,y))

        # dibujar manzana
        pygame.draw.rect(surface, (255,0,0), (room["apple"][0]*CELL, room["apple"][1]*CELL, CELL, CELL))

        # dibujar gusano1 (azul/verde)
        for i, (x,y) in enumerate(room["snake1"]):
            color = (0,120,255) if i==0 else (0,155,0)
            pygame.draw.rect(surface, color, (x*CELL, y*CELL, CELL, CELL))
            if i>0:
                pygame.draw.rect(surface, (0,255,0), (x*CELL+4, y*CELL+4, CELL-8, CELL-8))

        # dibujar gusano2 (amarillo/naranja)
        for i, (x,y) in enumerate(room["snake2"]):
            color = (255,220,0) if i==0 else (255,140,0)
            pygame.draw.rect(surface, color, (x*CELL, y*CELL, CELL, CELL))
            if i>0:
                pygame.draw.rect(surface, (255,180,0), (x*CELL+4, y*CELL+4, CELL-8, CELL-8))

def get_frame_bytes(room_id="default"):
    """Devuelve JPEG bytes del surface actual para una sala específica."""
    draw_frame(room_id)
    rgb = pygame.image.tostring(surface, "RGB")
    img = Image.frombytes("RGB", (WIDTH, HEIGHT), rgb)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return buf.getvalue()

def game_loop():
    """Loop principal del juego que actualiza todas las salas"""
    while running:
        update_game()
        clock.tick(FPS)

# --- Arranque ---
if __name__ == "__main__":
    # iniciar hilo del juego
    t = threading.Thread(target=game_loop, daemon=True)
    t.start()
    # arrancar flask con socketio
    socketio.run(app, host="0.0.0.0", port=8000, debug=False)