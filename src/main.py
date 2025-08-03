import os
import sys
from datetime import datetime

# IMPORTANTE: adicione isso logo aqui
import eventlet
eventlet.monkey_patch()

# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory, request
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_cors import CORS
from src.models.user import db
from src.routes.user import user_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))

# Configuração usando variáveis de ambiente
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'asdf#FGSgvasgf$5$WGT')
app.config['DEBUG'] = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'

# Configurar CORS
cors_origins = os.getenv('CORS_ORIGINS', '*')
CORS(app, origins=cors_origins)

# Configurar Socket.IO
socketio = SocketIO(app, cors_allowed_origins=cors_origins, async_mode='eventlet')
app.register_blueprint(user_bp, url_prefix='/api')

# uncomment if you need to use database
database_url = os.getenv('DATABASE_URL', f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}")
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)
with app.app_context():
    db.create_all()

# Armazenar usuários online e mensagens
online_users = {}
global_messages = []
private_rooms = {}
unread_notifications = {}  # Armazenar notificações não lidas

@socketio.on('connect')
def handle_connect():
    print(f'Cliente conectado: {request.sid}')

@socketio.on('disconnect')
def handle_disconnect():
    print(f'Cliente desconectado: {request.sid}')
    # Remover usuário da lista de online
    user_to_remove = None
    for user_id, user_data in online_users.items():
        if user_data['socket_id'] == request.sid:
            user_to_remove = user_id
            break
    
    if user_to_remove:
        del online_users[user_to_remove]
        emit('user_left', {'user_id': user_to_remove}, broadcast=True)
        emit('online_users_update', list(online_users.values()), broadcast=True)

@socketio.on('user_join')
def handle_user_join(data):
    user_id = data['user_id']
    username = data['username']
    avatar = data['avatar']
    
    # Adicionar usuário à lista de online
    online_users[user_id] = {
        'user_id': user_id,
        'username': username,
        'avatar': avatar,
        'socket_id': request.sid
    }
    
    # Inicializar notificações para o novo usuário
    if user_id not in unread_notifications:
        unread_notifications[user_id] = {}
    
    # Notificar todos os usuários sobre o novo usuário
    emit('user_joined', {
        'user_id': user_id,
        'username': username,
        'avatar': avatar
    }, broadcast=True)
    
    # Enviar lista atualizada de usuários online para TODOS os usuários
    emit('online_users_update', list(online_users.values()), broadcast=True)
    
    # Enviar mensagens globais existentes para o novo usuário
    emit('global_messages_history', global_messages)
    
    # Enviar notificações não lidas para o usuário
    emit('unread_notifications', unread_notifications.get(user_id, {}))

@socketio.on('global_message')
def handle_global_message(data):
    message = {
        "id": len(global_messages) + 1,
        "user_id": data["user_id"],
        "username": data["username"],
        "avatar": data["avatar"],
        "message": data["message"],
        "timestamp": datetime.now().isoformat(),
        "type": data.get("type", "text"),
        "audio_data": data.get("audio_data")
    }
    
    global_messages.append(message)
    
    # Manter apenas as últimas 100 mensagens
    if len(global_messages) > 100:
        global_messages.pop(0)
    
    emit('global_message', message, broadcast=True)

@socketio.on("private_message")
def handle_private_message(data):
    sender_id = data["sender_id"]
    receiver_id = data["receiver_id"]
    
    # Criar ID da sala privada (ordenado para consistência)
    room_id = f"private_{min(sender_id, receiver_id)}_{max(sender_id, receiver_id)}"
    
    message = {
        "id": f"{room_id}_{datetime.now().timestamp()}",
        "sender_id": sender_id,
        "receiver_id": receiver_id,
        "sender_username": data["sender_username"],
        "sender_avatar": data["sender_avatar"],
        "message": data["message"],
        "timestamp": datetime.now().isoformat(),
        "type": data.get("type", "text"),
        "audio_data": data.get("audio_data") # Adicionar campo para dados de áudio
    }
    
    # Armazenar mensagem privada
    if room_id not in private_rooms:
        private_rooms[room_id] = []
    
    private_rooms[room_id].append(message)
    
    # Manter apenas as últimas 50 mensagens por sala
    if len(private_rooms[room_id]) > 50:
        private_rooms[room_id].pop(0)
    
    # Enviar mensagem para ambos os usuários
    sender_socket = online_users.get(sender_id, {}).get("socket_id")
    receiver_socket = online_users.get(receiver_id, {}).get("socket_id")
    
    if sender_socket:
        socketio.emit("private_message", message, room=sender_socket)
    if receiver_socket:
        socketio.emit("private_message", message, room=receiver_socket)
        
        # Adicionar notificação para o destinatário
        if receiver_id in unread_notifications:
            unread_notifications[receiver_id][sender_id] = unread_notifications[receiver_id].get(sender_id, 0) + 1
            emit("private_notification", {"sender_id": sender_id, "count": unread_notifications[receiver_id][sender_id]}, room=receiver_socket)

@socketio.on("mark_private_messages_read")
def handle_mark_private_messages_read(data):
    user_id = data["user_id"]
    sender_id = data["sender_id"]
    if user_id in unread_notifications and sender_id in unread_notifications[user_id]:
        del unread_notifications[user_id][sender_id]
        emit("private_notification_cleared", {"sender_id": sender_id}, room=request.sid)
@socketio.on('get_private_messages')
def handle_get_private_messages(data):
    user1_id = data['user1_id']
    user2_id = data['user2_id']
    
    room_id = f"private_{min(user1_id, user2_id)}_{max(user1_id, user2_id)}"
    messages = private_rooms.get(room_id, [])
    
    emit('private_messages_history', {
        'room_id': room_id,
        'messages': messages
    })

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404


if __name__ == '__main__':
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    socketio.run(app, host=host, port=port)
