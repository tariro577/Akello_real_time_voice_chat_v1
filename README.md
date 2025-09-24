# Akello Real-Time Voice Chat System

A comprehensive real-time voice tutoring assistant powered by Google's Gemini AI, designed to help students in primary, secondary, and high school with their studies through natural voice conversations.

## 🎯 Project Overview

Akello is a modern, professional voice assistant system that combines the power of AI-driven tutoring with real-time audio communication. The system features a robust Python FastAPI backend with WebSocket support and a clean vanilla JavaScript frontend, creating an engaging educational experience for students.

## 🏗️ System Architecture

```
Akello_real_time_voice_chat_v1/
├── 🖥️ Backend (Python FastAPI)
│   ├── backend.py              # Main FastAPI application
│   ├── config.py              # Configuration and environment settings
│   ├── database.py            # MongoDB connection and operations
│   ├── logger.py              # Centralized logging system
│   ├── models.py              # Data models and schemas
│   ├── routes.py              # API endpoints and health checks
│   ├── utils.py               # Utility functions and helpers
│   ├── websocket_handler.py   # WebSocket communication handler
│   └── requirements.txt       # Python dependencies
├── 🌐 Frontend (Vanilla HTML/CSS/JS)
│   ├── index.html             # Main application interface
│   ├── css/
│   │   └── styles.css         # Complete styling system
│   └── js/
│       ├── app.js             # Main application logic
│       ├── audio-manager.js   # Audio processing and management
│       └── websocket-manager.js # WebSocket client handling
├── 📁 System Files
│   ├── logs/                  # Application logs
│   └── __pycache__/          # Python compiled bytecode
└── 📋 Documentation
    └── README.md              # This file
```

## ✨ Key Features

### 🎤 Voice Communication
- **Real-time Audio Streaming**: WebSocket-based bidirectional audio communication
- **High-Quality Audio**: 16-bit PCM input, 24kHz WAV output
- **Audio Processing**: Professional audio handling with proper encoding/decoding

### 🤖 AI-Powered Tutoring
- **Google Gemini Integration**: Advanced AI model for educational assistance
- **Adaptive Learning**: Adjusts to student level (primary, secondary, high school)
- **Interactive Teaching**: Encourages step-by-step learning rather than direct answers

### 💾 Data Management
- **MongoDB Integration**: Persistent conversation history storage
- **Health Monitoring**: Comprehensive system health checks
- **Logging System**: Detailed application logging with rotation

### 🌐 Modern Web Interface
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Real-time Visualization**: Speech indicators and audio wave animations
- **Accessibility**: Keyboard navigation and screen reader support

## � Quick Start

### Prerequisites

- **Python**: 3.8 or higher
- **MongoDB**: 4.4 or higher (local or cloud)
- **Web Browser**: Modern browser with WebSocket support
- **Google AI API Key**: Required for Gemini integration

### 1. Clone and Setup

```bash
# Clone the repository
git clone https://github.com/your-username/Akello_real_time_voice_chat_v1.git
cd Akello_real_time_voice_chat_v1

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration

Create a `.env` file in the root directory:

```env
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Google AI Configuration (Required)
GOOGLE_API_KEY=your_google_ai_api_key_here

# MongoDB Configuration
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_DB=akello_voice_chat

# Optional Logging Configuration
LOG_LEVEL=INFO
```

### 3. Start MongoDB

**Local MongoDB:**
```bash
# Windows (if installed as service)
net start MongoDB

# macOS with Homebrew
brew services start mongodb-community

# Linux systemd
sudo systemctl start mongod
```

**Docker MongoDB:**
```bash
docker run -d -p 27017:27017 --name akello-mongo mongo:latest
```

### 4. Run the Application

**Start Backend:**
```bash
python backend.py
```

**Access Frontend:**
- Open `vanilla-frontend/index.html` in your browser, or
- Serve via HTTP server for full functionality:

```bash
# Using Python
cd vanilla-frontend
python -m http.server 8080

# Then open http://localhost:8080
```

## 🔧 Configuration Options

### Backend Configuration (`config.py`)

| Setting | Environment Variable | Default | Description |
|---------|---------------------|---------|-------------|
| API Host | `API_HOST` | `0.0.0.0` | Server bind address |
| API Port | `API_PORT` | `8000` | Server port |
| Google AI Key | `GOOGLE_API_KEY` | **Required** | Gemini API authentication |
| MongoDB Host | `MONGO_HOST` | `localhost` | Database host |
| MongoDB Port | `MONGO_PORT` | `27017` | Database port |
| Database Name | `MONGO_DB` | `akello_voice_chat` | Database name |
| Log Level | `LOG_LEVEL` | `INFO` | Logging verbosity |

### Audio Configuration

- **Input Format**: 16-bit PCM, mono, any sample rate
- **Output Format**: 16-bit WAV, mono, 24kHz
- **WebSocket Protocol**: Base64 encoded audio data

## 📡 API Reference

### WebSocket Endpoint: `/ws`

**Client to Server Messages:**
```json
{
  "type": "audio",
  "payload": "<base64-encoded-pcm-data>"
}
```

**Server to Client Messages:**

Audio Response:
```json
{
  "type": "audio",
  "payload": "<base64-encoded-wav-data>"
}
```

Text Response:
```json
{
  "type": "text",
  "payload": "<text-content>"
}
```

Control Signals:
```json
{"type": "audio_start"}
{"type": "audio_end"}
```

### HTTP Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | API information and status |
| `GET` | `/health` | Comprehensive system health |
| `GET` | `/health/model` | AI model health check |
| `GET` | `/health/database` | Database connectivity check |
| `GET` | `/info/config` | Configuration details |
| `GET` | `/info/endpoints` | Available endpoints list |

## �️ Development

### Project Structure Details

**Backend Modules:**
- `backend.py`: FastAPI application with lifespan management
- `config.py`: Centralized configuration with validation
- `database.py`: MongoDB connection and operations
- `logger.py`: Professional logging with file rotation
- `models.py`: Pydantic models for data validation
- `routes.py`: HTTP endpoint definitions
- `utils.py`: Shared utility functions
- `websocket_handler.py`: Real-time communication logic

**Frontend Components:**
- `app.js`: Main application state management
- `audio-manager.js`: Audio processing and WebRTC handling
- `websocket-manager.js`: WebSocket client with reconnection
- `styles.css`: Complete design system with animations

### Running in Development Mode

```bash
# Backend with auto-reload
uvicorn backend:app --reload --host 0.0.0.0 --port 8000

# Frontend with live server (VS Code extension or similar)
# Or use any local HTTP server
```

### Testing

```bash
# Test API endpoints
curl http://localhost:8000/health

# Test WebSocket (requires WebSocket client)
# Or use the frontend interface for full testing
```

## 🚀 Production Deployment

### Backend Deployment

**Using Docker:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "backend:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Using systemd (Linux):**
```ini
[Unit]
Description=Akello Voice Assistant
After=network.target

[Service]
Type=simple
User=akello
WorkingDirectory=/path/to/akello
Environment=PATH=/path/to/akello/venv/bin
ExecStart=/path/to/akello/venv/bin/uvicorn backend:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

### Frontend Deployment

**Static Hosting:**
- Upload `vanilla-frontend/` contents to any web server
- Ensure HTTPS for microphone access
- Configure CORS for cross-origin requests if needed

**CDN Distribution:**
- Use services like Netlify, Vercel, or AWS CloudFront
- Configure proper caching headers
- Enable gzip compression

## 🔒 Security Considerations

### Environment Variables
- Never commit `.env` files to version control
- Use strong, unique API keys
- Rotate keys regularly

### Network Security
- Use HTTPS in production
- Configure CORS appropriately
- Implement rate limiting

### Database Security
- Enable MongoDB authentication
- Use connection encryption
- Regular security updates

## 🐛 Troubleshooting

### Common Issues

**1. Google AI API Key Error**
```
ValueError: GOOGLE_API_KEY environment variable not set
```
Solution: Ensure `.env` file contains valid `GOOGLE_API_KEY`

**2. MongoDB Connection Failed**
```
ConnectionError: Could not connect to MongoDB
```
Solution: Verify MongoDB is running and accessible at configured host/port

**3. Audio Not Working**
- Ensure HTTPS for microphone access
- Check browser permissions
- Verify WebSocket connection in browser dev tools

**4. WebSocket Connection Issues**
- Check firewall settings
- Verify backend is running on correct port
- Test with browser developer tools

### Logging

Check logs in the `logs/` directory:
```bash
tail -f logs/akello_YYYYMMDD.log
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes with proper testing
4. Commit with descriptive messages
5. Push to your fork and create a pull request

### Code Style
- Python: Follow PEP 8 guidelines
- JavaScript: Use modern ES6+ features
- CSS: Use consistent naming conventions
- Comments: Document complex logic and APIs

## � License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Google AI**: For the powerful Gemini model
- **FastAPI**: For the excellent Python web framework
- **MongoDB**: For robust document storage
- **WebSocket Protocol**: For real-time communication standards

## 📞 Support

For questions, issues, or contributions:

- **Email**: support@akello.ai
- **Issues**: GitHub Issues tab
- **Documentation**: This README and inline code comments

---

**Built with ❤️ for education and learning**