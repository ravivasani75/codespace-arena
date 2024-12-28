import json
import asyncio
from typing import Dict, Optional, Set
from fastapi import WebSocket
import redis.asyncio as redis
from application.interfaces.messaging import MessageBroadcaster
import logging

logger = logging.getLogger(__name__)

class RedisPubSubBroadcaster(MessageBroadcaster):
    """Redis Pub/Sub based message broadcaster for multi-instance support"""
    
    def __init__(self, redis_client: redis.Redis, instance_id: str):
        self.redis = redis_client
        self.instance_id = instance_id
        self.pubsub = None  # Will be created in start()
        
        # Local connections on this instance only
        # session_id -> {user_id -> WebSocket}
        self.local_connections: Dict[str, Dict[str, WebSocket]] = {}
        
        # Active subscriptions
        self.subscribed_sessions: Set[str] = set()
        self.subscribed_channels: Set[str] = set()
        
        # Subscription handler task
        self._subscription_task: Optional[asyncio.Task] = None
        self._running = False
    
    async def start(self):
        """Start the pub/sub listener"""
        self._running = True
        # Create pubsub instance
        self.pubsub = self.redis.pubsub()
        
        # Subscribe to a dummy channel to initialize the connection
        await self.pubsub.subscribe("__dummy__")
        
        # Start listener
        self._subscription_task = asyncio.create_task(self._listen_for_messages())
        logger.info(f"Started Redis Pub/Sub for instance {self.instance_id}")
    
    async def stop(self):
        """Stop the pub/sub listener"""
        self._running = False
        if self._subscription_task:
            self._subscription_task.cancel()
            try:
                await self._subscription_task
            except asyncio.CancelledError:
                pass
        
        if self.pubsub:
            await self.pubsub.unsubscribe()
            await self.pubsub.close()
    
    async def broadcast_to_session(self, session_id: str, message: Dict, 
                                 exclude_user_id: Optional[str] = None) -> None:
        """Broadcast message to all users in session across all instances"""
        # Add metadata for routing
        message_wrapper = {
            "instance_id": self.instance_id,
            "session_id": session_id,
            "exclude_user_id": exclude_user_id,
            "message": message
        }
        
        # Publish to Redis channel for this session
        channel = f"session:{session_id}"
        try:
            await self.redis.publish(channel, json.dumps(message_wrapper))
            logger.debug(f"Published to channel {channel}")
        except Exception as e:
            logger.error(f"Error publishing to Redis channel {channel}: {e}")
    
    async def send_to_user(self, session_id: str, user_id: str, message: Dict) -> None:
        """Send message to specific user (direct send if on this instance)"""
        # Check if user is connected to this instance
        if (session_id in self.local_connections and 
            user_id in self.local_connections[session_id]):
            await self._send_to_local_user(session_id, user_id, message)
        else:
            # User might be on another instance, use targeted channel
            message_wrapper = {
                "instance_id": self.instance_id,
                "session_id": session_id,
                "target_user_id": user_id,
                "message": message
            }
            channel = f"user:{session_id}:{user_id}"
            try:
                await self.redis.publish(channel, json.dumps(message_wrapper))
                logger.debug(f"Published user message to channel {channel}")
            except Exception as e:
                logger.error(f"Error publishing user message to Redis: {e}")
    
    async def add_connection(self, session_id: str, user_id: str, 
                           connection: WebSocket) -> None:
        """Add WebSocket connection and subscribe to session channel"""
        # Store local connection
        if session_id not in self.local_connections:
            self.local_connections[session_id] = {}
        self.local_connections[session_id][user_id] = connection
        
        # Subscribe to session channel if not already
        if session_id not in self.subscribed_sessions:
            await self._subscribe_to_session(session_id)
        
        # Subscribe to user-specific channel
        user_channel = f"user:{session_id}:{user_id}"
        if user_channel not in self.subscribed_channels:
            await self.pubsub.subscribe(user_channel)
            self.subscribed_channels.add(user_channel)
        
        # Track active connection in Redis (for monitoring/debugging)
        connection_key = f"connections:{session_id}"
        connection_data = f"{self.instance_id}:{user_id}"
        await self.redis.sadd(connection_key, connection_data)
        await self.redis.expire(connection_key, 86400)  # 24 hours
        
        logger.info(f"Added connection for user {user_id} in session {session_id}")
    
    async def remove_connection(self, session_id: str, user_id: str) -> None:
        """Remove WebSocket connection and cleanup subscriptions"""
        # Remove local connection
        if session_id in self.local_connections:
            self.local_connections[session_id].pop(user_id, None)
            
            # If no more connections for this session, unsubscribe
            if not self.local_connections[session_id]:
                del self.local_connections[session_id]
                await self._unsubscribe_from_session(session_id)
        
        # Unsubscribe from user channel
        user_channel = f"user:{session_id}:{user_id}"
        if user_channel in self.subscribed_channels:
            await self.pubsub.unsubscribe(user_channel)
            self.subscribed_channels.discard(user_channel)
        
        # Remove from Redis tracking
        connection_key = f"connections:{session_id}"
        connection_data = f"{self.instance_id}:{user_id}"
        await self.redis.srem(connection_key, connection_data)
        
        logger.info(f"Removed connection for user {user_id} in session {session_id}")
    
    async def _subscribe_to_session(self, session_id: str):
        """Subscribe to session broadcast channel"""
        channel = f"session:{session_id}"
        await self.pubsub.subscribe(channel)
        self.subscribed_sessions.add(session_id)
        self.subscribed_channels.add(channel)
        logger.info(f"Subscribed to channel {channel}")
    
    async def _unsubscribe_from_session(self, session_id: str):
        """Unsubscribe from session broadcast channel"""
        channel = f"session:{session_id}"
        if channel in self.subscribed_channels:
            await self.pubsub.unsubscribe(channel)
            self.subscribed_sessions.discard(session_id)
            self.subscribed_channels.discard(channel)
            logger.info(f"Unsubscribed from channel {channel}")
    
    async def _listen_for_messages(self):
        """Listen for messages from Redis pub/sub"""
        try:
            logger.info("Starting pub/sub message listener")
            
            async for message in self.pubsub.listen():
                if not self._running:
                    break
                    
                # Skip non-message types
                if message['type'] not in ('message', 'pmessage'):
                    continue
                
                # Skip dummy channel
                if message['channel'] == b'__dummy__':
                    continue
                
                try:
                    await self._handle_pubsub_message(message)
                except Exception as e:
                    logger.error(f"Error handling pub/sub message: {e}", exc_info=True)
                    
        except asyncio.CancelledError:
            logger.info("Pub/sub listener cancelled")
        except Exception as e:
            logger.error(f"Error in pub/sub listener: {e}", exc_info=True)
    
    async def _handle_pubsub_message(self, message):
        """Handle incoming pub/sub message"""
        try:
            data = json.loads(message['data'])
            channel = message['channel']
            
            # Handle bytes
            if isinstance(channel, bytes):
                channel = channel.decode('utf-8')
            
            # Session broadcast
            if channel.startswith('session:'):
                await self._handle_session_broadcast(data)
            # User-specific message
            elif channel.startswith('user:'):
                await self._handle_user_message(data)
                
        except Exception as e:
            logger.error(f"Error processing pub/sub message: {e}", exc_info=True)
    
    async def _handle_session_broadcast(self, data: Dict):
        """Handle session broadcast message"""
        session_id = data['session_id']
        exclude_user_id = data.get('exclude_user_id')
        message = data['message']
        
        # Send to all local connections except excluded user
        if session_id in self.local_connections:
            disconnected = []
            for user_id, ws in self.local_connections[session_id].items():
                if user_id != exclude_user_id:
                    try:
                        await ws.send_json(message)
                    except Exception as e:
                        logger.error(f"Error sending to user {user_id}: {e}")
                        disconnected.append(user_id)
            
            # Cleanup disconnected
            for user_id in disconnected:
                await self.remove_connection(session_id, user_id)
    
    async def _handle_user_message(self, data: Dict):
        """Handle user-specific message"""
        session_id = data['session_id']
        target_user_id = data['target_user_id']
        message = data['message']
        
        # Send to user if connected to this instance
        await self._send_to_local_user(session_id, target_user_id, message)
    
    async def _send_to_local_user(self, session_id: str, user_id: str, 
                                 message: Dict) -> None: 
        """Send message to locally connected user"""
        if (session_id in self.local_connections and 
            user_id in self.local_connections[session_id]):
            try:
                await self.local_connections[session_id][user_id].send_json(message)
            except Exception as e:
                logger.error(f"Error sending to local user {user_id}: {e}")
                await self.remove_connection(session_id, user_id)
