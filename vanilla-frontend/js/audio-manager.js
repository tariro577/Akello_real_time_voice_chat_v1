// Audio Manager for Akello Voice Assistant
// Handles audio recording and playback functionality

class AudioManager {
  constructor() {
    this.isRecording = false;
    this.isPaused = false; // New property for pausing without stopping stream
    this.isPlaying = false;
    this.audioLevel = 0;
    this.error = null;
    
    // Audio recording
    this.mediaRecorder = null;
    this.audioContext = null;
    this.analyser = null;
    this.microphone = null;
    this.processor = null;
    this.stream = null;
    this.streamingRecorder = null;
    
    // Audio playback
    this.playbackContext = null;
    this.currentSource = null;
    this.gainNode = null;
    this.volume = 1.0;
    
    // Audio queue system (like backend's HTML)
    this.audioPlaybackQueue = [];
    this.isPlayingQueue = false;
    this.nextPlayTime = 0;
    
    // Event handlers
    this.eventHandlers = new Map();
    
    this.initializePlaybackContext();
  }

  // Event handler registration
  on(event, handler) {
    this.eventHandlers.set(event, handler);
  }

  off(event) {
    this.eventHandlers.delete(event);
  }

  emit(event, data) {
    const handler = this.eventHandlers.get(event);
    if (handler) {
      handler(data);
    }
  }

  // Initialize audio playback context
  initializePlaybackContext() {
    try {
      this.playbackContext = new AudioContext();
      this.gainNode = this.playbackContext.createGain();
      this.gainNode.connect(this.playbackContext.destination);
      this.gainNode.gain.value = this.volume;
      console.log('Audio playback context initialized');
    } catch (err) {
      console.error('Error initializing audio playback context:', err);
      this.error = 'Failed to initialize audio playback';
    }
  }

  // Start audio recording with real-time streaming
  async startRecording() {
    try {
      this.error = null;
      
      // Request microphone access
      this.stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: 16000,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true
        }
      });

      // Set up audio analysis for visual feedback
      this.audioContext = new AudioContext({ sampleRate: 16000 });
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 256;
      this.microphone = this.audioContext.createMediaStreamSource(this.stream);
      this.microphone.connect(this.analyser);

      // Set up real-time streaming recorder
      this.streamingRecorder = this.createStreamingRecorder(
        this.stream,
        (audioData) => {
          this.emit('audioChunk', audioData);
        },
        4096 // 4KB chunks for real-time streaming
      );
      
      this.streamingRecorder.start();
      this.isRecording = true;
      this.startAudioLevelMonitoring();

      console.log('Real-time audio streaming started for Akello');
      this.emit('recordingStarted');

    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to start recording';
      this.error = `Microphone access denied: ${errorMessage}`;
      console.error('Error starting audio recording:', err);
      this.emit('error', this.error);
    }
  }

  // Stop audio recording
  stopRecording() {
    if (this.isRecording) {
      this.isRecording = false;
      this.audioLevel = 0;

      // Stop streaming recorder
      if (this.streamingRecorder) {
        this.streamingRecorder.stop();
        this.streamingRecorder = null;
      }

      // Clean up audio context
      if (this.processor) {
        this.processor.disconnect();
        this.processor = null;
      }
      
      if (this.microphone) {
        this.microphone.disconnect();
        this.microphone = null;
      }

      if (this.audioContext) {
        this.audioContext.close();
        this.audioContext = null;
      }

      // Stop all tracks
      if (this.stream) {
        this.stream.getTracks().forEach(track => track.stop());
        this.stream = null;
      }

      console.log('Real-time audio streaming stopped');
      this.emit('recordingStopped');
    }
  }

  // Pause recording without stopping the stream (keeps mic access)
  pauseRecording() {
    if (this.isRecording && !this.isPaused) {
      this.isPaused = true;
      if (this.streamingRecorder) {
        this.streamingRecorder.pause();
      }
      console.log('Audio recording paused');
      this.emit('recordingPaused');
    }
  }

  // Resume recording from paused state
  resumeRecording() {
    if (this.isRecording && this.isPaused) {
      this.isPaused = false;
      if (this.streamingRecorder) {
        this.streamingRecorder.resume();
      }
      console.log('Audio recording resumed');
      this.emit('recordingResumed');
    }
  }

  // Create real-time streaming recorder
  createStreamingRecorder(stream, onAudioChunk, chunkSize = 4096) {
    let audioContext = null;
    let source = null;
    let processor = null;
    let isPaused = false;

    return {
      start: () => {
        try {
          audioContext = new AudioContext({ sampleRate: 16000 });
          source = audioContext.createMediaStreamSource(stream);
          processor = audioContext.createScriptProcessor(chunkSize, 1, 1);

          processor.onaudioprocess = (event) => {
            // Don't process audio if paused
            if (isPaused) return;
            
            const inputBuffer = event.inputBuffer;
            const inputData = inputBuffer.getChannelData(0);
            
            // Convert to 16-bit PCM
            const pcmData = new Int16Array(inputData.length);
            for (let i = 0; i < inputData.length; i++) {
              pcmData[i] = Math.max(-32768, Math.min(32767, inputData[i] * 32767));
            }
            
            onAudioChunk(pcmData.buffer);
          };

          source.connect(processor);
          processor.connect(audioContext.destination);
        } catch (error) {
          console.error('Error starting streaming recorder:', error);
        }
      },
      pause: () => {
        isPaused = true;
      },
      resume: () => {
        isPaused = false;
      },
      stop: () => {
        try {
          if (processor) {
            processor.disconnect();
            processor = null;
          }
          if (source) {
            source.disconnect();
            source = null;
          }
          if (audioContext && audioContext.state !== 'closed') {
            audioContext.close();
            audioContext = null;
          }
        } catch (error) {
          console.error('Error stopping streaming recorder:', error);
        }
      }
    };
  }

  // Start monitoring audio levels for visualization
  startAudioLevelMonitoring() {
    if (!this.analyser) return;
    
    const bufferLength = this.analyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);

    const updateAudioLevel = () => {
      if (this.analyser && this.isRecording) {
        this.analyser.getByteFrequencyData(dataArray);
        const average = dataArray.reduce((a, b) => a + b) / bufferLength;
        this.audioLevel = average;
        this.emit('audioLevel', this.audioLevel);
        requestAnimationFrame(updateAudioLevel);
      }
    };

    updateAudioLevel();
  }

  // Play audio response from Akello
  async playAudio(audioData) {
    try {
      this.error = null;
      
      if (!this.playbackContext || !this.gainNode) {
        throw new Error('Audio playback context not initialized');
      }

      // Stop any currently playing audio
      this.stopAudio();

      // Decode audio data
      const audioBuffer = await this.playbackContext.decodeAudioData(audioData.slice(0));
      
      // Create source node
      this.currentSource = this.playbackContext.createBufferSource();
      this.currentSource.buffer = audioBuffer;
      this.currentSource.connect(this.gainNode);

      // Set up event listeners
      this.currentSource.onended = () => {
        this.isPlaying = false;
        this.currentSource = null;
        this.emit('playbackEnded');
      };

      // Start playback
      this.currentSource.start();
      this.isPlaying = true;
      
      console.log('Playing audio response from Akello');
      this.emit('playbackStarted');

    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to play audio';
      this.error = `Audio playback error: ${errorMessage}`;
      console.error('Error playing audio:', err);
      this.emit('error', this.error);
      this.isPlaying = false;
    }
  }

  // Stop audio playback
  stopAudio() {
    // Stop current audio source
    if (this.currentSource) {
      try {
        this.currentSource.stop();
      } catch (err) {
        // Source might already be stopped
        console.warn('Audio source already stopped');
      }
      this.currentSource = null;
    }
    
    // Clear the queue and reset playback state
    this.audioPlaybackQueue = [];
    this.isPlayingQueue = false;
    this.isPlaying = false;
    this.emit('playbackStopped');
  }

  // Clear audio queue (like backend's audio_start handler)
  clearAudioQueue() {
    this.audioPlaybackQueue = [];
    this.nextPlayTime = this.playbackContext ? this.playbackContext.currentTime : 0;
    this.isPlayingQueue = false;
    console.log('Audio queue cleared');
  }

  // Queue audio for sequential playback (like backend's audio handler)
  async queueAudio(audioData) {
    try {
      if (!this.playbackContext || !this.gainNode) {
        throw new Error('Audio playback context not initialized');
      }

      // Decode audio data
      const audioBuffer = await this.playbackContext.decodeAudioData(audioData.slice(0));
      console.log(`Audio buffer duration: ${audioBuffer.duration}s`);
      
      // Add to queue
      this.audioPlaybackQueue.push(audioBuffer);
      
      // Start playing queue if not already playing
      if (!this.isPlayingQueue) {
        this.playQueue();
      }
    } catch (err) {
      console.error('Error queuing audio:', err);
      this.error = err.message;
    }
  }

  // Play audio queue (like backend's playQueue function)
  async playQueue() {
    if (this.audioPlaybackQueue.length === 0 || !this.playbackContext) {
      this.isPlayingQueue = false;
      console.log('Playback stopped - queue empty or context not ready');
      this.emit('playbackStopped');
      return;
    }
    
    // Resume audio context if suspended (Chrome requirement)
    if (this.playbackContext.state === 'suspended') {
      console.log('Resuming suspended audio context...');
      await this.playbackContext.resume();
    }
    
    if (this.playbackContext.state !== 'running') {
      console.warn('Audio context not running, state:', this.playbackContext.state);
      this.isPlayingQueue = false;
      this.emit('playbackStopped');
      return;
    }
    
    this.isPlayingQueue = true;

    const buffer = this.audioPlaybackQueue.shift();
    const source = this.playbackContext.createBufferSource();
    source.buffer = buffer;
    
    // Add debugging for audio connection
    console.log('Connecting audio buffer to gain node');
    console.log('Gain node volume:', this.gainNode.gain.value);
    console.log('Audio context destination:', this.playbackContext.destination);
    
    source.connect(this.gainNode);
    
    // TEMPORARY DEBUG: Also try direct connection to test
    // source.connect(this.playbackContext.destination);

    const currentTime = this.playbackContext.currentTime;
    this.nextPlayTime = this.nextPlayTime < currentTime ? currentTime : this.nextPlayTime;

    console.log(`Playing audio buffer: ${buffer.duration}s at time ${this.nextPlayTime}`);
    console.log('Audio buffer channels:', buffer.numberOfChannels);
    console.log('Audio buffer sample rate:', buffer.sampleRate);
    
    source.start(this.nextPlayTime);
    this.nextPlayTime += buffer.duration;
    
    source.onended = () => {
      console.log('Audio buffer finished playing');
      this.playQueue(); // Continue with next buffer
    };

    // Set current source for potential stopping
    this.currentSource = source;
    this.isPlaying = true;
    this.emit('playbackStarted');
  }

  // Set playback volume
  setVolume(volume) {
    this.volume = Math.max(0, Math.min(1, volume));
    if (this.gainNode) {
      this.gainNode.gain.value = this.volume;
    }
  }

  // Get current audio level (0-255)
  getAudioLevel() {
    return this.audioLevel;
  }

  // Cleanup all audio resources
  cleanup() {
    this.stopRecording();
    this.stopAudio();
    
    if (this.playbackContext) {
      this.playbackContext.close();
      this.playbackContext = null;
    }
  }
}

// Export for use in other modules
window.AudioManager = AudioManager;