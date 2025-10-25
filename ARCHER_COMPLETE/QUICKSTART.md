# ARCHER Complete Package - Quick Start

## 🎯 What You're Getting

This package contains **22 complete, production-ready files** for the ARCHER backend system:
- ✅ Full FastAPI backend with LangGraph MCP
- ✅ Database management (SQLite + ChromaDB)
- ✅ Tools (reminders, search, memory)
- ✅ Docker configuration
- ✅ Complete documentation

## 📥 Download & Extract

**Download**: `ARCHER_COMPLETE.tar.gz` (18 KB)

```bash
# Extract
tar -xzf ARCHER_COMPLETE.tar.gz
cd ARCHER_COMPLETE
```

## ⚡ 5-Minute Setup

### 1. Copy Your Existing Files (3 min)
```bash
# Copy these 8 GUI files from D:\AI\ARCHER\
cp /old/path/gui_main.py .
cp /old/path/main_window.py .
cp /old/path/orb_widget.py .
cp /old/path/console_widget.py .
cp /old/path/webcam_widget.py .
cp /old/path/canvas_widget.py .
cp /old/path/state_manager.py .
cp /old/path/memory_integration.py .

# Copy these 4 voice files
cp /old/path/stt_service.py .
cp /old/path/tts_service.py .
cp /old/path/voice_launcher.py .
cp /old/path/observer_daemon.py .
```

### 2. Install Dependencies (2 min)
```bash
python -m venv venv_archer
.\venv_archer\Scripts\Activate.ps1

pip install -r requirements.txt
pip install -r requirements_gui.txt
pip install -r backend/requirements.txt
```

### 3. Configure & Run (30 sec)
```bash
# Configure
cp .env.example .env

# Start backend
cd backend
uvicorn main:app --reload
```

**Done!** Backend running at `http://localhost:8000`

## 🐳 Docker Setup (Even Faster!)

```bash
# Start everything
docker-compose up -d

# Download model
docker exec -it archer-ollama ollama pull qwen3:32b

# Done! Backend at http://localhost:8000
```

## ✅ Verify Installation

```bash
# Test backend
curl http://localhost:8000/health

# Test imports
python -c "from backend.main import app; print('✓ Backend OK')"
python -c "from backend.tools import set_reminder; print('✓ Tools OK')"

# Launch GUI (after copying files)
python launcher.py gui
```

## 📂 What's in the Package

### Backend (Complete - 9 files)
```
backend/
├── main.py              ← FastAPI server
├── graph.py             ← LangGraph MCP
├── models.py            ← Data models
├── database_manager.py  ← Database
├── requirements.txt     ← Dependencies
└── tools/
    ├── __init__.py
    ├── reminders.py     ← Reminder tool
    ├── local_search.py  ← Search tool
    └── memory_ops.py    ← Memory tool
```

### Configuration (Complete - 5 files)
```
requirements.txt          ← Core dependencies
requirements_gui.txt      ← GUI dependencies
.env.example             ← Config template
.gitignore               ← Git ignore
docker-compose.yml       ← Docker setup
```

### Utilities (Complete - 4 files)
```
launcher.py              ← Universal launcher
generate_files.py        ← File generator
README.md                ← Documentation
SETUP_GUIDE.md          ← Detailed guide
```

### GUI (Copy from your project - 8 files)
```
gui_main.py             ⚠️ COPY THIS
main_window.py          ⚠️ COPY THIS
orb_widget.py           ⚠️ COPY THIS
console_widget.py       ⚠️ COPY THIS
webcam_widget.py        ⚠️ COPY THIS
canvas_widget.py        ⚠️ COPY THIS
state_manager.py        ⚠️ COPY THIS
memory_integration.py   ⚠️ COPY THIS
```

### Voice (Copy from your project - 4 files)
```
stt_service.py          ⚠️ COPY THIS
tts_service.py          ⚠️ COPY THIS
voice_launcher.py       ⚠️ COPY THIS
observer_daemon.py      ⚠️ COPY THIS
```

## 🎯 Testing Your Setup

### Backend Only Test
```bash
# Start backend
cd backend && uvicorn main:app --reload

# In browser
http://localhost:8000/docs

# Try POST /agent/invoke
{
  "messages": [
    {"role": "user", "content": "Hello ARCHER"}
  ]
}
```

### Full Stack Test (After Copying GUI Files)
```bash
# Activate environment
.\venv_archer\Scripts\Activate.ps1

# Launch
python launcher.py gui
```

## 🚨 Common Issues

### "ModuleNotFoundError: No module named 'backend'"
```bash
# Install backend requirements
pip install -r backend/requirements.txt
```

### "Cannot connect to Ollama"
```bash
# Start Ollama
ollama serve

# Download model
ollama pull qwen3:32b
```

### "GUI won't launch"
```bash
# Did you copy the GUI files?
ls gui_main.py main_window.py

# Install GUI requirements
pip install -r requirements_gui.txt
```

### "Port 8000 already in use"
```bash
# Kill existing process
taskkill /F /IM python.exe

# Or use different port
uvicorn main:app --port 8001
```

## 📖 Documentation Files

1. **SETUP_GUIDE.md** (500 lines)
   - Complete installation guide
   - Troubleshooting section
   - Docker deployment
   - Multiple environment setup

2. **FILE_LISTING.md** (600 lines)
   - Detailed file descriptions
   - Verification checklist
   - Code statistics
   - Quick verification commands

3. **README.md** (120 lines)
   - Project overview
   - Quick start guide
   - Architecture overview

## 💡 Pro Tips

1. **Start Simple**: Test backend-only first, then add GUI
2. **Use Docker**: Easiest way to get everything running
3. **One Environment**: Use single venv for testing
4. **Check Logs**: `backend_data/gui.log` for debugging
5. **Keep Backup**: Don't delete your old ARCHER folder yet!

## 🎉 You're Done When...

✅ Backend starts: `uvicorn main:app --reload`  
✅ Health check works: `http://localhost:8000/health`  
✅ Database exists: `backend_data/archer.db`  
✅ Ollama responds: `ollama list`  
✅ GUI launches: `python launcher.py gui`  

## 📞 Need Help?

1. Read `SETUP_GUIDE.md` for detailed instructions
2. Read `FILE_LISTING.md` for file details
3. Check our conversation history
4. Review backend logs

## 🚀 Next Steps

After basic setup:
1. ✅ Configure `.env` with your preferences
2. ✅ Test reminder functionality
3. ✅ Test file search
4. ✅ Add more Ollama models
5. ✅ Customize GUI (if needed)
6. ✅ Set up microservices (optional)

---

**Package Version**: 1.0.0  
**Total Files**: 22 complete + 12 to copy = 34 files  
**Total Code**: ~2,800 lines (backend) + your GUI/voice code  
**Setup Time**: 5 minutes (without Docker) or 2 minutes (with Docker)

**Ready to build JARVIS? Let's go!** 🤖
