# 🧹 ARCHER Folder Cleanup Guide

## Current Issues

Your ARCHER folder has accumulated **duplicate files, conflicting virtual environments, and outdated code** that's likely causing errors. Here's how to fix it.

---

## ✅ **Recommended Final Structure**

```
D:\AI\ARCHER\
├── backend/                    # Backend services (Docker or native)
│   ├── main.py
│   ├── graph.py
│   ├── models.py
│   ├── database_manager.py
│   ├── requirements.txt        # Backend dependencies
│   └── tools/
│       ├── reminders.py
│       ├── local_search.py
│       └── memory_ops.py
│
├── backend_data/               # Runtime data (logs, state, DB)
│   ├── gui.log
│   ├── state.json
│   └── chroma_db/
│
├── docker/                     # Docker configuration
│   └── (docker-specific files)
│
├── voice_profiles/             # Voice enrollment data
│
├── venv_archer/               # Main ARCHER virtual environment
├── venv_gui/                  # GUI-specific environment (PyQt6, etc.)
├── venv_tts/                  # TTS microservice environment
├── venv_memory/               # Memory (mem0) microservice
│
├── .env                       # Environment variables
├── .gitignore
├── docker-compose.yml         # Docker orchestration
│
├── gui_main.py                # Main GUI launcher
├── main_window.py             # GUI main window
├── orb_widget.py              # Visual orb
├── console_widget.py          # Console display
├── webcam_widget.py           # Webcam feed
├── canvas_widget.py           # Canvas/drawing
│
├── state_manager.py           # Central state management
├── memory_integration.py      # Memory interface
│
├── stt_service.py             # Speech-to-text
├── tts_service.py             # Text-to-speech (choose ONE version)
│
├── voice_launcher.py          # Voice wake word launcher
├── observer_daemon.py         # Background observer
├── launcher.py                # Universal launcher
│
├── service_mcp.py             # MCP microservice (if using)
├── service_memory.py          # Memory microservice
├── service_tts.py             # TTS microservice
├── service_vision.py          # Vision microservice
├── launch_services_with_mcp.py
│
├── requirements.txt           # Core ARCHER dependencies
├── requirements_gui.txt       # GUI-only dependencies
│
├── setup_docker_quick.ps1     # Docker setup script
├── organize_files.ps1         # This cleanup script!
│
├── README.md
├── QUICKSTART.md
├── SETUP_GUIDE.md
└── (documentation files)
```

---

## 🗑️ **Files/Folders to DELETE**

### 1. **Old Version**
```powershell
Remove-Item -Recurse -Force "D:\AI\ARCHER\ARCHERv1"
```

### 2. **Duplicate Virtual Environments**
Choose which to keep, then delete the others:
```powershell
# If keeping venv_archer, delete venv_core
Remove-Item -Recurse -Force "D:\AI\ARCHER\venv_core"

# Merge venv_llm into venv_archer (it's not needed separately)
Remove-Item -Recurse -Force "D:\AI\ARCHER\venv_llm"

# Merge venv_mcp into venv_archer (MCP should be in main env)
Remove-Item -Recurse -Force "D:\AI\ARCHER\venv_mcp"
```

**KEEP THESE 4 environments:**
- `venv_archer` (or `venv_core`) - Main
- `venv_gui` - If you're using separate GUI env
- `venv_tts` - TTS microservice
- `venv_memory` - Memory microservice
- `venv_vision` - Vision microservice

### 3. **Duplicate Setup Scripts**
```powershell
# Keep setup_docker_quick.ps1, delete the others
Remove-Item "D:\AI\ARCHER\setup_archer.ps1"
Remove-Item "D:\AI\ARCHER\setup_multi_env_mcp_fixed.ps1"
Remove-Item "D:\AI\ARCHER\setup_multi_env_with_mcp.ps1"
```

### 4. **Duplicate Requirements Files**
```powershell
# Keep requirements.txt and requirements_gui.txt, delete others
Remove-Item "D:\AI\ARCHER\requirements-gui.txt"
Remove-Item "D:\AI\ARCHER\requirements-voice.txt"
Remove-Item "D:\AI\ARCHER\requirements_updated.txt"
```

### 5. **Backup Folder (After Review)**
```powershell
# First, check if there's anything important in backup/
# Then move to external location or delete
Move-Item "D:\AI\ARCHER\backup" "D:\AI\ARCHER_BACKUP_$(Get-Date -Format 'yyyyMMdd')"
# Or just delete:
# Remove-Item -Recurse -Force "D:\AI\ARCHER\backup"
```

### 6. **Duplicate Service Files**
Choose ONE of each and delete the other:
```powershell
# If using tts_service.py, delete tts_service_chatterbox.py
Remove-Item "D:\AI\ARCHER\tts_service_chatterbox.py"

# If using main_window.py, delete main_window_voice.py
Remove-Item "D:\AI\ARCHER\main_window_voice.py"
```

### 7. **Old Development Files**
```powershell
# These are likely outdated from testing
Remove-Item "D:\AI\ARCHER\check_gpu.py"
Remove-Item "D:\AI\ARCHER\test_gui.py"
Remove-Item "D:\AI\ARCHER\test_installation.py"
Remove-Item "D:\AI\ARCHER\download_models.py"
Remove-Item "D:\AI\ARCHER\quick_launcher.py"  # If using launcher.py instead
```

---

## 🔧 **Files to CONSOLIDATE**

### **Requirements Files**

Create ONE master `requirements.txt`:
```txt
# Core ARCHER dependencies
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
langchain>=0.3.0
langgraph>=0.2.38
langchain-community>=0.3.0
langchain-openai>=0.2.0
pydantic>=2.8.0
python-dotenv>=1.0.0
requests>=2.31.0
redis>=4.5.0
schedule>=1.2.0
psutil>=5.9.0

# Voice
faster-whisper>=0.9.0
sounddevice>=0.4.6
webrtcvad>=2.0.10

# Memory
mem0>=1.0.0  # or mem0ai - pick ONE
chromadb>=0.5.0

# Utilities
numpy>=1.24.0,<2.0.0
pytest>=7.4.0
```

Create ONE `requirements_gui.txt`:
```txt
# GUI-specific dependencies
PyQt6>=6.5.0
opencv-python>=4.8.0
pyttsx3>=2.90
protobuf>=3.20.3,<4.0.0
```

---

## 📝 **Step-by-Step Cleanup Process**

### **Phase 1: Backup Current State**
```powershell
# Create full backup first!
Copy-Item "D:\AI\ARCHER" "D:\AI\ARCHER_BACKUP_$(Get-Date -Format 'yyyyMMdd_HHmmss')" -Recurse
```

### **Phase 2: Delete Confirmed Obsolete Folders**
```powershell
cd D:\AI\ARCHER

# Old version
Remove-Item -Recurse -Force ".\ARCHERv1"

# Backup folder (after reviewing)
Remove-Item -Recurse -Force ".\backup"
```

### **Phase 3: Consolidate Virtual Environments**
```powershell
# Decide which to keep - I recommend:
# - venv_archer (main)
# - venv_tts (if using microservices)
# - venv_memory (if using microservices)
# - venv_vision (if using microservices)

# Delete extras:
Remove-Item -Recurse -Force ".\venv_core"      # Duplicate of venv_archer
Remove-Item -Recurse -Force ".\venv_llm"       # Merge into venv_archer
Remove-Item -Recurse -Force ".\venv_mcp"       # Merge into venv_archer
```

### **Phase 4: Clean Up Duplicate Scripts**
```powershell
# Keep ONE setup script
Remove-Item ".\setup_archer.ps1"
Remove-Item ".\setup_multi_env_mcp_fixed.ps1"
Remove-Item ".\setup_multi_env_with_mcp.ps1"

# Keep ONE of each service file
Remove-Item ".\tts_service_chatterbox.py"      # If keeping tts_service.py
Remove-Item ".\main_window_voice.py"            # If keeping main_window.py

# Remove old test files
Remove-Item ".\check_gpu.py"
Remove-Item ".\test_gui.py"
Remove-Item ".\test_installation.py"
Remove-Item ".\download_models.py"
```

### **Phase 5: Consolidate Requirements**
```powershell
# Create new consolidated requirements.txt
# (See content above)

# Delete old requirements files
Remove-Item ".\requirements-gui.txt"
Remove-Item ".\requirements-voice.txt"
Remove-Item ".\requirements_updated.txt"
```

### **Phase 6: Reorganize Documentation**
```powershell
# Create docs folder and move guides there
New-Item -ItemType Directory -Path ".\docs" -Force

Move-Item ".\ARCHITECTURE.md" ".\docs\"
Move-Item ".\COMPLETE_PACKAGE_GUIDE.md" ".\docs\"
Move-Item ".\COMPLETE_SETUP_GUIDE_LM_STUDIO_DOCKER.md" ".\docs\"
Move-Item ".\DELIVERY_SUMMARY.md" ".\docs\"
Move-Item ".\DOCKER_CHECKLIST.md" ".\docs\"
Move-Item ".\DOCKER_SETUP_GUIDE.md" ".\docs\"
Move-Item ".\FILE_CHECKLIST_AND_SETUP.md" ".\docs\"
Move-Item ".\FILE_DOWNLOAD_CHECKLIST.md" ".\docs\"
Move-Item ".\JARVIS_FEATURES_ROADMAP.md" ".\docs\"
Move-Item ".\PC_CONTROL_AND_MCP_GUIDE.md" ".\docs\"
Move-Item ".\VOICE_INSTALLATION.md" ".\docs\"
Move-Item ".\VOICE_QUICKSTART.md" ".\docs\"
Move-Item ".\VOICE_RECOGNITION_GUIDE.md" ".\docs\"
Move-Item ".\ARCHER_SETUP_GUIDE.md" ".\docs\"
Move-Item ".\SETUP_GUIDE.md" ".\docs\"
```

---

## 🎯 **After Cleanup Validation**

### **1. Verify Structure**
```powershell
# Should see clean structure
Get-ChildItem -Directory | Select-Object Name
```

### **2. Test Virtual Environments**
```powershell
# Test main environment
.\venv_archer\Scripts\Activate.ps1
python -c "import fastapi; print('Main env OK')"
deactivate

# Test GUI environment (if separate)
.\venv_gui\Scripts\Activate.ps1
python -c "import PyQt6; print('GUI env OK')"
deactivate
```

### **3. Test Key Scripts**
```powershell
# Test launcher
python launcher.py --help

# Test GUI
python gui_main.py
```

---

## 🚨 **Common Issues After Cleanup**

### **Import Errors**
If you get import errors after cleanup:
```powershell
# Reinstall dependencies in correct environment
.\venv_archer\Scripts\Activate.ps1
pip install -r requirements.txt
```

### **Missing Files**
If you deleted something important:
```powershell
# Restore from backup
Copy-Item "D:\AI\ARCHER_BACKUP_*\filename" "D:\AI\ARCHER\"
```

### **Path Issues**
Update any hardcoded paths in scripts:
- Change `D:\AI\ARCHER\...` to relative paths
- Use `Path(__file__).parent` in Python scripts

---

## 📊 **Expected Results**

After cleanup, you should have:
- ✅ **4 virtual environments max** (archer, gui, tts, memory/vision if needed)
- ✅ **ONE requirements.txt** + ONE requirements_gui.txt
- ✅ **ONE setup script**
- ✅ **Clean backend folder** with no duplicates
- ✅ **docs folder** for all guides
- ✅ **NO ARCHERv1 folder**
- ✅ **NO duplicate service files**
- ✅ **NO conflicting setup scripts**

**Disk Space Saved:** Likely 2-5 GB from removing duplicate venvs!

---

## 🆘 **Need Help?**

If you encounter issues:
1. Check the backup folder first
2. Review error messages carefully
3. Verify virtual environment activation
4. Check PATH and PYTHONPATH settings
5. Ensure .env file has correct values

---

## 🎉 **Final Note**

This cleanup will make ARCHER **much easier to maintain** and will likely **fix many mysterious errors** caused by conflicting environments and outdated code.

**Take your time, backup first, and test after each phase!**
