# Stub module for backward compatibility
# Original websocket_manager.py has been removed

class WebSocketManagerStub:
    """Stub WebSocket manager for backward compatibility"""
    
    def __init__(self):
        self.active_connections = []
        self.channel_subscriptions = {}
    
    async def connect(self, websocket):
        self.active_connections.append(websocket)
    
    async def disconnect(self, websocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def add_to_channel(self, websocket, channel):
        if channel not in self.channel_subscriptions:
            self.channel_subscriptions[channel] = []
        if websocket not in self.channel_subscriptions[channel]:
            self.channel_subscriptions[channel].append(websocket)
    
    async def send_to_agent(self, agent_id, message):
        pass
    
    async def broadcast_to_group(self, group, message):
        pass
    
    async def broadcast_to_channel(self, channel, message):
        pass
    
    async def broadcast_to_external(self, message):
        pass

websocket_manager = WebSocketManagerStub()
