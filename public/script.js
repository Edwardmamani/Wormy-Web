 // Variables globales
 let socket;
 let myPlayer = 0;
 let currentRoom = 'default';
 let gameState = { snake1: [], snake2: [], apple: [0, 0] };
 
 // Canvas setup
 const canvas = document.getElementById('gameCanvas');
 const ctx = canvas.getContext('2d');
 const CELL = 20;
 
 // Elementos del DOM
 const playerLabel = document.getElementById('playerLabel');
 const roomInput = document.getElementById('roomInput');
 const joinBtn = document.getElementById('joinBtn');
 
 // Inicializar WebSocket
 function initSocket() {
   socket = io();
   
   socket.on('connect', () => {
     console.log('Conectado al servidor');
   });
   
   socket.on('player_assigned', (data) => {
     myPlayer = data.player;
     currentRoom = data.room_id;
     if (myPlayer > 0) {
       playerLabel.innerText = 'Player: ' + myPlayer;
       localStorage.setItem('wormy_player', String(myPlayer));
       localStorage.setItem('wormy_room', currentRoom);
       alert('Te uniste como jugador ' + myPlayer + ' en sala ' + currentRoom);
     } else {
       alert('No hay slots disponibles (espectador)');
     }
   });
   
   socket.on('player_joined', (data) => {
     console.log('Jugador ' + data.player + ' se unió a la sala');
   });
   
   socket.on('game_state', (data) => {
     gameState = data;
     drawGame();
   });
   
   socket.on('input_error', (data) => {
     console.error('Error de input:', data.error);
   });
   
   socket.on('disconnect', () => {
     console.log('Desconectado del servidor');
   });
 }
 
 // Función para dibujar el juego
 function drawGame() {
   ctx.fillStyle = '#000';
   ctx.fillRect(0, 0, canvas.width, canvas.height);
   
   // Dibujar manzana
   ctx.fillStyle = '#ff0000';
   ctx.fillRect(gameState.apple[0] * CELL, gameState.apple[1] * CELL, CELL, CELL);
   
   // Dibujar gusano 1 (azul/verde)
   gameState.snake1.forEach((segment, i) => {
     if (i === 0) {
       ctx.fillStyle = '#0078ff'; // cabeza azul
     } else {
       ctx.fillStyle = '#009b00'; // cuerpo verde
     }
     ctx.fillRect(segment[0] * CELL, segment[1] * CELL, CELL, CELL);
     
     if (i > 0) {
       ctx.fillStyle = '#00ff00';
       ctx.fillRect(segment[0] * CELL + 4, segment[1] * CELL + 4, CELL - 8, CELL - 8);
     }
   });
   
   // Dibujar gusano 2 (amarillo/naranja)
   gameState.snake2.forEach((segment, i) => {
     if (i === 0) {
       ctx.fillStyle = '#ffdc00'; // cabeza amarilla
     } else {
       ctx.fillStyle = '#ff8c00'; // cuerpo naranja
     }
     ctx.fillRect(segment[0] * CELL, segment[1] * CELL, CELL, CELL);
     
     if (i > 0) {
       ctx.fillStyle = '#ffb400';
       ctx.fillRect(segment[0] * CELL + 4, segment[1] * CELL + 4, CELL - 8, CELL - 8);
     }
   });
 }
 
 // Función para unirse a una sala
 function joinRoom() {
   const roomId = roomInput.value.trim() || 'default';
   currentRoom = roomId;
   socket.emit('join_room', { room_id: roomId });
 }
 
 // Función para enviar dirección
 function sendDirection(direction) {
   if (myPlayer === 0) return; // Solo enviar si eres jugador
   socket.emit('player_input', {
     player: myPlayer,
     direction: direction,
     room_id: currentRoom
   });
 }
 
 // Mapear teclas a direcciones
 const mapKey = (key) => {
   switch(key) {
     case 'ArrowUp': case 'w': case 'W': return 'UP';
     case 'ArrowDown': case 's': case 'S': return 'DOWN';
     case 'ArrowLeft': case 'a': case 'A': return 'LEFT';
     case 'ArrowRight': case 'd': case 'D': return 'RIGHT';
     default: return null;
   }
 };
 
 // Event listeners
 window.addEventListener('keydown', (e) => {
   const keys = ['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','w','a','s','d','W','A','S','D'];
   if (keys.includes(e.key)) {
     e.preventDefault();
     const direction = mapKey(e.key);
     if (direction) sendDirection(direction);
   }
 }, { passive: false });
 
 joinBtn.onclick = joinRoom;
 
 // Cargar datos guardados
 const savedPlayer = localStorage.getItem('wormy_player');
 const savedRoom = localStorage.getItem('wormy_room');
 if (savedPlayer) myPlayer = Number(savedPlayer);
 if (savedRoom) {
   currentRoom = savedRoom;
   roomInput.value = savedRoom;
 }
 if (myPlayer > 0) {
   playerLabel.innerText = 'Player: ' + myPlayer;
 }
 
 // Inicializar cuando se carga la página
 window.addEventListener('load', () => {
   initSocket();
 });