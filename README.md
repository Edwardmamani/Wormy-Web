# Wormy Web - Juego Multijugador con WebSockets

Un juego de serpientes multijugador que usa WebSockets para comunicación en tiempo real con sistema de salas.

## Características

- **Multijugador en tiempo real**: Hasta 2 jugadores por sala
- **Sistema de salas**: Los jugadores pueden crear/uniirse a salas específicas
- **WebSockets**: Comunicación bidireccional instantánea
- **Canvas HTML5**: Renderizado del juego en el navegador
- **Controles**: Flechas del teclado o WASD

## Instalación

1. Instalar dependencias:
```bash
pip install -r requirements.txt
```

2. Ejecutar el servidor:
```bash
python main.py
```

3. Abrir navegador en: `http://localhost:8000`

## Uso

1. **Unirse a una sala**: Ingresa un ID de sala (ej: "sala1") y haz clic en "Join"
2. **Controles del juego**:
   - Flechas del teclado: ↑ ↓ ← →
   - WASD: W (arriba), A (izquierda), S (abajo), D (derecha)
3. **Múltiples salas**: Cada sala es independiente, los jugadores solo ven/interactúan con su sala

## Arquitectura

- **Backend**: Flask + Flask-SocketIO
- **Frontend**: HTML5 Canvas + Socket.IO client
- **Comunicación**: WebSockets con eventos personalizados
- **Estado**: Cada sala mantiene su propio estado de juego

## Eventos WebSocket

- `join_room`: Unirse a una sala
- `player_input`: Enviar dirección del jugador
- `game_state`: Estado actualizado del juego
- `player_assigned`: Confirmación de asignación de jugador
- `player_joined`: Notificación de nuevo jugador

## Estructura del Proyecto

```
├── main.py          # Servidor Flask con WebSockets
├── index.html       # Cliente web con Canvas
├── requirements.txt # Dependencias Python
└── README.md        # Este archivo
```
