// Voice Assistant - Vanilla JavaScript Implementation
// Converted from React TypeScript with Backend Integration

class VoiceAssistant {
  constructor() {
    this.state = {
      isInCall: false,
      isListening: false,
      isSpeaking: false,
      micEnabled: false, // Start with mic disabled
      speechLevel: 0,
      animationFrameId: null,
      speechBars: new Array(20).fill(0),
      speechTimeout: null,
      speechInterval: null,
      connectionStatus: 'disconnected', // 'connecting', 'connected', 'disconnected'
      whoIsSpeaking: 'none', // 'user', 'akello', 'none'
      error: null
    };
    
    // Initialize managers
    this.webSocketManager = new WebSocketManager();
    this.audioManager = new AudioManager();
    
    this.initializeApp();
    this.bindEvents();
    this.setupBackendIntegration();
  }

  initializeApp() {
    this.renderLandingPage();
  }

  bindEvents() {
    // Global event listeners
    document.addEventListener('click', this.handleGlobalClick.bind(this));
  }

  setupBackendIntegration() {
    // WebSocket event handlers
    this.webSocketManager.on('connect', () => {
      console.log('Connected to Akello backend');
      this.state.connectionStatus = 'connected';
      this.state.error = null;
      this.updateChatInterface();
    });

    this.webSocketManager.on('disconnect', () => {
      console.log('Disconnected from Akello backend');
      this.state.connectionStatus = 'disconnected';
      this.updateChatInterface();
    });

    this.webSocketManager.on('error', (error) => {
      console.error('WebSocket error:', error);
      this.state.connectionStatus = 'disconnected';
      this.state.error = error;
      this.updateChatInterface();
    });

    // Handle messages from Akello backend
    this.webSocketManager.on('audio_start', () => {
      console.log('Akello started speaking - clearing audio queue');
      this.state.isSpeaking = true;
      this.state.isListening = false;
      this.state.whoIsSpeaking = 'akello';
      // Pause recording instead of stopping to keep mic access
      this.audioManager.pauseRecording();
      // Clear audio queue and reset playback for new response
      this.audioManager.clearAudioQueue();
      this.updateChatInterface();
    });

    this.webSocketManager.on('audio', (data) => {
      if (data.payload) {
        try {
          const audioData = this.webSocketManager.base64ToArrayBuffer(data.payload);
          // Queue audio instead of playing immediately
          this.audioManager.queueAudio(audioData);
          // Ensure speaking state is set when we receive audio
          if (!this.state.isSpeaking) {
            this.state.isSpeaking = true;
            this.state.whoIsSpeaking = 'akello';
            this.updateChatInterface();
          }
        } catch (err) {
          console.error('Error queuing Akello response:', err);
        }
      }
    });

    this.webSocketManager.on('audio_end', () => {
      console.log('Akello finished speaking');
      this.state.isSpeaking = false;
      this.state.whoIsSpeaking = 'none';
      this.audioManager.stopAudio();
      // Resume recording instead of restarting to keep mic access
      this.audioManager.resumeRecording();
      this.updateChatInterface();
    });

    // Audio Manager event handlers
    this.audioManager.on('audioChunk', (audioData) => {
      if (this.webSocketManager.isConnected) {
        this.webSocketManager.sendAudioData(audioData);
      }
    });

    this.audioManager.on('audioLevel', (level) => {
      this.state.speechLevel = level;
      this.updateSpeechVisualizer();
    });

    this.audioManager.on('recordingStarted', () => {
      this.state.isListening = true;
      this.state.whoIsSpeaking = 'user';
      this.updateChatInterface();
    });

    this.audioManager.on('recordingStopped', () => {
      this.state.isListening = false;
      if (!this.state.isSpeaking) {
        this.state.whoIsSpeaking = 'none';
      }
      this.updateChatInterface();
    });

    this.audioManager.on('recordingPaused', () => {
      this.state.isListening = false;
      this.updateChatInterface();
    });

    this.audioManager.on('recordingResumed', () => {
      this.state.isListening = true;
      this.state.whoIsSpeaking = 'user';
      this.updateChatInterface();
    });

    this.audioManager.on('playbackStarted', () => {
      this.state.isSpeaking = true;
      this.state.whoIsSpeaking = 'akello';
      this.updateChatInterface();
    });

    this.audioManager.on('playbackEnded', () => {
      this.state.isSpeaking = false;
      this.state.whoIsSpeaking = 'none';
      this.updateChatInterface();
    });

    this.audioManager.on('error', (error) => {
      console.error('Audio Manager error:', error);
      this.state.error = error;
      this.updateChatInterface();
    });
  }

  handleGlobalClick(event) {
    const target = event.target.closest('[data-action]');
    if (!target) return;

    const action = target.getAttribute('data-action');
    
    switch (action) {
      case 'start-call':
        this.startCall();
        break;
      case 'end-call':
        this.endCall();
        break;
      case 'toggle-mic':
        this.toggleMic();
        break;
    }
  }

  startCall() {
    console.log('Starting call - connecting to Akello backend');
    this.state.isInCall = true;
    this.state.connectionStatus = 'connecting';
    this.renderChatInterface();
    
    // Connect to Akello backend
    this.webSocketManager.connect();
  }

  endCall() {
    console.log('Ending call - cleaning up connections');
    
    // Stop all audio activities
    this.audioManager.stopRecording();
    this.audioManager.stopAudio();
    
    // Disconnect from backend
    this.webSocketManager.disconnect();
    
    // Reset states
    this.state.isInCall = false;
    this.state.isListening = false;
    this.state.isSpeaking = false;
    this.state.micEnabled = false;
    this.state.speechLevel = 0;
    this.state.connectionStatus = 'disconnected';
    this.state.whoIsSpeaking = 'none';
    this.state.error = null;
    
    // Clear any running intervals
    this.clearIntervals();
    
    this.renderLandingPage();
  }

  async toggleMic() {
    // Don't allow mic toggle when AI is speaking
    if (this.state.isSpeaking) {
      console.log('Cannot toggle mic while AI is speaking');
      return;
    }
    
    if (!this.state.micEnabled) {
      // Enable microphone and start listening
      this.state.micEnabled = true;
      if (this.state.connectionStatus === 'connected') {
        try {
          await this.audioManager.startRecording();
        } catch (err) {
          console.error('Failed to start recording:', err);
          this.state.micEnabled = false;
        }
      }
    } else {
      // Disable microphone and stop listening
      this.state.micEnabled = false;
      this.audioManager.stopRecording();
    }
    
    this.updateChatInterface();
  }

  updateSpeechVisualizer() {
    const isActive = this.state.isListening || this.state.isSpeaking;
    const type = this.state.isListening ? 'listening' : 'speaking';
    
    if (isActive) {
      this.state.speechBars = this.state.speechBars.map((_, i) => {
        if (type === 'listening') {
          // Use real audio level from microphone
          return Math.random() * (this.state.speechLevel / 100) * 100 + Math.random() * 20;
        } else {
          // Simulate AI speech pattern - more uniform waves
          return Math.sin((Date.now() / 100) + i) * 30 + 50 + Math.random() * 20;
        }
      });
    } else {
      // Fade out bars when not active
      this.state.speechBars = this.state.speechBars.map(bar => bar * 0.9);
    }
    
    // Update DOM if chat interface is active
    if (this.state.isInCall) {
      this.renderSpeechBars();
    }
  }

  clearIntervals() {
    if (this.state.speechTimeout) {
      clearTimeout(this.state.speechTimeout);
      this.state.speechTimeout = null;
    }
    
    if (this.state.speechInterval) {
      clearInterval(this.state.speechInterval);
      this.state.speechInterval = null;
    }
    
    if (this.state.animationFrameId) {
      cancelAnimationFrame(this.state.animationFrameId);
      this.state.animationFrameId = null;
    }
  }

  renderSpeechBars() {
    const container = document.querySelector('.visualizer-container');
    if (!container) return;
    
    const isActive = this.state.isListening || this.state.isSpeaking;
    const type = this.state.isListening ? 'listening' : 'speaking';
    
    container.innerHTML = '';
    
    this.state.speechBars.forEach((height, index) => {
      const bar = document.createElement('div');
      bar.className = `visualizer-bar ${isActive ? type : 'inactive'}`;
      bar.style.height = `${Math.max(height, 4)}%`;
      bar.style.width = `${100 / this.state.speechBars.length}%`;
      bar.style.maxWidth = '8px';
      container.appendChild(bar);
    });
  }

  renderLandingPage() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="voice-landing">
        <div class="bg-effect-1"></div>
        <div class="bg-effect-2"></div>
        
        <div class="landing-content">
          <div style="margin-bottom: 32px;">
            <h1 class="landing-title">
              Akello Voice Assistant
            </h1>
            <p class="landing-description">
              Your intelligent tutoring companion for primary, 
              secondary, and high school studies. Start a voice conversation
               to get personalized help with your homework and learning..
            </p>
          </div>
          
          <button class="start-call-btn" data-action="start-call">
            ${this.getPhoneIcon()}
            Start Voice Call
          </button>
          
          <div class="feature-pills">
            <div class="feature-pill">Real-time Speech</div>
            <div class="feature-pill">Natural Conversation</div>
            <div class="feature-pill">Smart Responses</div>
          </div>
        </div>
      </div>
    `;
  }

  renderChatInterface() {
    const app = document.getElementById('app');
    app.innerHTML = `
      <div class="voice-chat">
        <div class="chat-header">
          <button class="btn btn-ghost btn-sm" data-action="end-call">
            ${this.getArrowLeftIcon()}
            Back
          </button>
        </div>
        
        <div class="status-indicator">
          <div class="status-dot ${this.getStatusClass()}"></div>
          <span class="status-text">${this.getStatusText()}</span>
        </div>

        <div class="chat-main">
          <div class="avatar-section">
            ${this.renderAvatar()}
            <h2 class="avatar-title">
              Akello Assistant
            </h2>
            <p class="avatar-description">
              ${this.getAvatarDescription()}
            </p>
          </div>

          <div class="speech-visualizer">
            <div class="visualizer-title">
              ${this.state.isListening ? "Your Voice" : "AI Response"}
            </div>
            <div class="visualizer-container">
              <!-- Speech bars will be rendered here -->
            </div>
            <div class="visualizer-status ${this.getVisualizerStatusClass()}">
              ${this.getVisualizerStatusText()}
            </div>
          </div>

          <div class="controls-section">
            <button class="mic-btn ${this.getMicButtonClass()}" data-action="toggle-mic">
              ${this.getMicIcon()}
            </button>

            <button class="end-call-btn" data-action="end-call">
              ${this.getPhoneIcon()}
              End Call
            </button>
          </div>

          <p class="mic-status">
            ${this.state.micEnabled ? "Microphone is active" : "Microphone is muted"}
          </p>
        </div>

        <div class="chat-background-decoration"></div>
      </div>
    `;
    
    // Start speech visualizer animation
    this.startSpeechVisualizerAnimation();
  }

  updateChatInterface() {
    // Update status indicator
    const statusDot = document.querySelector('.status-dot');
    const statusText = document.querySelector('.status-text');
    if (statusDot && statusText) {
      statusDot.className = `status-dot ${this.getStatusClass()}`;
      statusText.textContent = this.getStatusText();
    }

    // Update avatar
    const avatarContainer = document.querySelector('.avatar-section');
    if (avatarContainer) {
      avatarContainer.innerHTML = `
        ${this.renderAvatar()}
        <h2 class="avatar-title">
          Akello Assistant
        </h2>
        <p class="avatar-description">
          ${this.getAvatarDescription()}
        </p>
      `;
    }

    // Update microphone button
    const micBtn = document.querySelector('.mic-btn');
    if (micBtn) {
      micBtn.className = `mic-btn ${this.getMicButtonClass()}`;
      micBtn.innerHTML = this.getMicIcon();
    }

    // Update speech visualizer title and status
    const visualizerTitle = document.querySelector('.visualizer-title');
    const visualizerStatus = document.querySelector('.visualizer-status');
    if (visualizerTitle && visualizerStatus) {
      visualizerTitle.textContent = this.state.isListening ? "Your Voice" : "AI Response";
      visualizerStatus.className = `visualizer-status ${this.getVisualizerStatusClass()}`;
      visualizerStatus.textContent = this.getVisualizerStatusText();
    }

    // Update mic status
    const micStatus = document.querySelector('.mic-status');
    if (micStatus) {
      micStatus.textContent = this.state.micEnabled ? "Microphone is active" : "Microphone is muted";
    }
  }

  startSpeechVisualizerAnimation() {
    const animate = () => {
      this.updateSpeechVisualizer();
      this.state.animationFrameId = requestAnimationFrame(animate);
    };
    animate();
  }

  renderAvatar() {
    const isActive = this.state.isSpeaking;
    const isListening = this.state.isListening;
    const animationClass = (isActive || isListening) ? 'animate-voice-pulse' : '';
    
    return `
      <div class="avatar-container">
        <div class="avatar-outer-ring ${isActive ? 'active' : isListening ? 'listening' : 'inactive'} ${animationClass}"></div>
        <div class="avatar-middle-ring ${isActive ? 'active' : isListening ? 'listening' : 'inactive'}"></div>
        <div class="avatar-main ${isActive ? 'active' : isListening ? 'listening' : ''} ${animationClass}">
          ${this.getUserIcon()}
          
          ${isActive ? `
            <div class="talking-indicator">
              <div class="speech-bar"></div>
              <div class="speech-bar"></div>
              <div class="speech-bar"></div>
            </div>
          ` : ''}
          
          ${isListening && !isActive ? `
            <div class="listening-indicator"></div>
          ` : ''}
        </div>
      </div>
    `;
  }

  getStatusClass() {
    if (this.state.connectionStatus === 'connected') {
      if (this.state.isListening) return 'listening';
      if (this.state.isSpeaking) return 'speaking';
      return 'connected';
    } else if (this.state.connectionStatus === 'connecting') {
      return 'connecting';
    } else {
      return 'disconnected';
    }
  }

  getStatusText() {
    if (this.state.connectionStatus === 'connected') {
      if (this.state.isListening) return 'Akello Listening...';
      if (this.state.isSpeaking) return 'Akello Speaking...';
      return 'Ready';
    } else if (this.state.connectionStatus === 'connecting') {
      return 'Connecting to Akello...';
    } else {
      return this.state.error || 'Disconnected';
    }
  }

  getAvatarDescription() {
    if (this.state.connectionStatus === 'connected') {
      if (this.state.isListening) return "Akello is listening to you...";
      if (this.state.isSpeaking) return "Akello is responding...";
      return "Ready to help you with Akello";
    } else if (this.state.connectionStatus === 'connecting') {
      return "Connecting to Akello...";
    } else {
      return "Connection failed - please try again";
    }
  }

  getMicButtonClass() {
    if (this.state.connectionStatus !== 'connected') return 'disabled';
    // Disable mic button when AI is speaking
    if (this.state.isSpeaking) return 'disabled';
    if (!this.state.micEnabled) return 'disabled';
    if (this.state.isListening) return 'enabled listening';
    return 'enabled';
  }

  getVisualizerStatusClass() {
    if (this.state.isListening) return 'listening';
    if (this.state.isSpeaking) return 'speaking';
    return 'inactive';
  }

  getVisualizerStatusText() {
    if (this.state.connectionStatus === 'connected') {
      const isActive = this.state.isListening || this.state.isSpeaking;
      const type = this.state.isListening ? 'listening' : 'speaking';
      
      if (isActive) {
        return type === 'listening' ? "Listening to your voice..." : "Akello is responding...";
      }
      return this.state.micEnabled ? "Microphone is active" : "Microphone is muted";
    } else if (this.state.connectionStatus === 'connecting') {
      return "Connecting to Akello...";
    } else {
      return "Connection failed";
    }
  }

  // Icon methods (simplified SVG icons)
  getPhoneIcon() {
    return `
      <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>
      </svg>
    `;
  }

  getArrowLeftIcon() {
    return `
      <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="m12 19-7-7 7-7"/>
        <path d="M19 12H5"/>
      </svg>
    `;
  }

  getMicIcon() {
    if (this.state.micEnabled) {
      return `
        <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/>
          <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
          <line x1="12" x2="12" y1="19" y2="22"/>
          <line x1="8" x2="16" y1="22" y2="22"/>
        </svg>
      `;
    } else {
      return `
        <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <line x1="2" x2="22" y1="2" y2="22"/>
          <path d="M18.89 13.23A7.12 7.12 0 0 0 19 12v-2"/>
          <path d="M5 10v2a7 7 0 0 0 12 5"/>
          <path d="M15 9.34V5a3 3 0 0 0-5.68-1.33"/>
          <path d="M9 9v3a3 3 0 0 0 5.12 2.12"/>
          <line x1="12" x2="12" y1="19" y2="22"/>
          <line x1="8" x2="16" y1="22" y2="22"/>
        </svg>
      `;
    }
  }

  getUserIcon() {
    return `
      <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
        <circle cx="12" cy="7" r="4"/>
      </svg>
    `;
  }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
  new VoiceAssistant();
});