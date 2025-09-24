// WebSocket Manager for Akello Voice Assistant
// Handles real-time communication with the backend

class WebSocketManager {
  constructor() {
    this.ws = null;
    this.isConnected = false;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.lastMessage = null;
    this.error = null;
    this.messageHandlers = new Map();
    this.connectionHandlers = new Map();
    
    // Backend WebSocket URL
    this.BACKEND_WS_URL = 'ws://localhost:8000/ws';
  }

  // Event handler registration
  on(event, handler) {
    if (event === 'connect' || event === 'disconnect' || event === 'error') {
      this.connectionHandlers.set(event, handler);
    } else {
      this.messageHandlers.set(event, handler);
    }
  }

  off(event) {
    this.messageHandlers.delete(event);
    this.connectionHandlers.delete(event);
  }

  // Connection management
  connect() {
    try {
      if (this.ws?.readyState === WebSocket.CONNECTING || 
          this.ws?.readyState === WebSocket.OPEN) {
        return;
      }

      console.log('Attempting to connect to Akello backend...');
      this.ws = new WebSocket(this.BACKEND_WS_URL);

      this.ws.onopen = () => {
        this.isConnected = true;
        this.error = null;
        this.reconnectAttempts = 0;
        console.log('WebSocket connected to Akello backend successfully');
        
        const handler = this.connectionHandlers.get('connect');
        if (handler) handler();
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.lastMessage = data;
          console.log('WebSocket message received:', data.type);
          
          // Call specific message handler
          const handler = this.messageHandlers.get(data.type);
          if (handler) {
            handler(data);
          }
          
          // Call general message handler
          const generalHandler = this.messageHandlers.get('message');
          if (generalHandler) {
            generalHandler(data);
          }
        } catch (err) {
          console.error('Failed to parse WebSocket message:', err);
        }
      };

      this.ws.onclose = (event) => {
        this.isConnected = false;
        console.log('WebSocket connection closed:', event.code, event.reason);
        
        const handler = this.connectionHandlers.get('disconnect');
        if (handler) handler();
        
        // Don't auto-reconnect if closed intentionally (code 1000)
        if (event.code !== 1000 && this.reconnectAttempts < this.maxReconnectAttempts) {
          const timeout = Math.pow(2, this.reconnectAttempts) * 1000; // Exponential backoff
          this.reconnectAttempts++;
          console.log(`Attempting to reconnect in ${timeout}ms (attempt ${this.reconnectAttempts})`);
          setTimeout(() => this.connect(), timeout);
        } else if (event.code === 1000) {
          console.log('WebSocket closed normally by user');
        } else {
          this.error = 'Failed to reconnect after maximum attempts';
          const errorHandler = this.connectionHandlers.get('error');
          if (errorHandler) errorHandler(this.error);
        }
      };

      this.ws.onerror = (event) => {
        this.error = 'WebSocket connection error - please check if backend is running';
        console.error('WebSocket error:', event);
        
        const handler = this.connectionHandlers.get('error');
        if (handler) handler(this.error);
      };

    } catch (err) {
      this.error = 'Failed to create WebSocket connection';
      console.error('WebSocket connection error:', err);
      
      const handler = this.connectionHandlers.get('error');
      if (handler) handler(this.error);
    }
  }

  disconnect() {
    if (this.ws) {
      console.log('Disconnecting from Akello backend');
      this.ws.close(1000, 'User disconnected');
      this.ws = null;
    }
    this.isConnected = false;
  }

  // Message sending
  sendMessage(message) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      try {
        this.ws.send(JSON.stringify(message));
        console.log('WebSocket message sent:', message.type);
        return true;
      } catch (err) {
        console.error('Error sending WebSocket message:', err);
        this.error = 'Failed to send message';
        return false;
      }
    } else {
      console.warn('WebSocket is not connected, cannot send message');
      this.error = 'WebSocket not connected';
      return false;
    }
  }

  // Send audio data to backend
  sendAudioData(audioData) {
    const base64Audio = this.arrayBufferToBase64(audioData);
    return this.sendMessage({
      type: 'audio',
      payload: base64Audio
    });
  }

  // Utility function to convert ArrayBuffer to base64
  arrayBufferToBase64(buffer) {
    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let i = 0; i < bytes.byteLength; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
  }

  // Utility function to convert base64 to ArrayBuffer
  base64ToArrayBuffer(base64) {
    const binaryString = atob(base64);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }
    return bytes.buffer;
  }

  // Get connection status
  getConnectionStatus() {
    if (this.isConnected) {
      return 'connected';
    } else if (this.error) {
      return 'disconnected';
    } else {
      return 'connecting';
    }
  }
}

// Export for use in other modules
window.WebSocketManager = WebSocketManager;