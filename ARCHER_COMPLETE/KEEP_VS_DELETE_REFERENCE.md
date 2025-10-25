# 🗂️ ARCHER Keep vs. Delete Quick Reference

## 📁 FOLDERS

### KEEP ✅
```
✅ backend/                  - Core backend code
✅ backend_data/             - Runtime data & logs
✅ docker/                   - Docker configs
✅ voice_profiles/           - Voice enrollment data
✅ venv_archer/             - Main environment
✅ venv_tts/                - TTS microservice
✅ venv_memory/             - Memory microservice  
✅ venv_vision/             - Vision microservice
```

### DELETE ❌
```
❌ ARCHERv1/                - Old version code
❌ backup/                  - After reviewing contents
❌ venv_core/               - Duplicate of venv_archer
❌ venv_llm/                - Merge into venv_archer
❌ venv_mcp/                - Merge into venv_archer
❌ __pycache__/             - Python cache (auto-regen)
```

---

## 📄 CORE FILES

### KEEP ✅
```
✅ .env                      - Environment variables
✅ .gitignore               - Git ignore rules
✅ docker-compose.yml       - Docker orchestration
✅ launcher.py              - Universal launcher
✅ gui_main.py              - GUI entry point
✅ main_window.py           - Main window (choose ONE)
✅ state_manager.py         - State management
✅ memory_integration.py    - Memory interface
✅ README.md                - Main readme
✅ QUICKSTART.md            - Quick start guide
```

### DELETE ❌
```
❌ main_window_voice.py     - Duplicate (if keeping main_window.py)
```

---

## 🎨 WIDGET FILES

### KEEP ✅
```
✅ orb_widget.py            - Visual orb
✅ console_widget.py        - Console display
✅ webcam_widget.py         - Camera feed
✅ canvas_widget.py         - Canvas/drawing
```

---

## 🎤 VOICE/AUDIO FILES

### KEEP ✅
```
✅ voice_launcher.py        - Wake word detection
✅ observer_daemon.py       - Background observer
✅ stt_service.py           - Speech-to-text
✅ tts_service.py           - Text-to-speech (choose ONE)
```

### DELETE ❌
```
❌ tts_service_chatterbox.py - Duplicate (if keeping tts_service.py)
```

---

## 🔧 SERVICE FILES (Microservices)

### KEEP ✅
```
✅ service_mcp.py           - MCP service
✅ service_memory.py        - Memory service
✅ service_tts.py           - TTS service
✅ service_vision.py        - Vision service
✅ launch_services_with_mcp.py - Service launcher
```

---

## ⚙️ SETUP & CONFIG FILES

### KEEP ONE ✅
```
✅ setup_docker_quick.ps1   - Docker setup (KEEP THIS)
✅ organize_files.ps1       - File organizer
```

### DELETE ❌
```
❌ setup_archer.ps1         - Old setup
❌ setup_multi_env_mcp_fixed.ps1 - Duplicate/broken
❌ setup_multi_env_with_mcp.ps1 - Duplicate
```

---

## 📦 REQUIREMENTS FILES

### KEEP (AFTER CONSOLIDATION) ✅
```
✅ requirements.txt         - Main/backend dependencies
✅ requirements_gui.txt     - GUI-only dependencies
```

### DELETE (AFTER CONSOLIDATION) ❌
```
❌ requirements-gui.txt     - Old format (consolidate)
❌ requirements-voice.txt   - Old format (consolidate)
❌ requirements_gui_complete.txt - Duplicate
❌ requirements_updated.txt - Duplicate
```

---

## 🧪 TEST/DEV FILES

### DELETE ALL ❌
```
❌ check_gpu.py             - Testing GPU detection
❌ test_gui.py              - Old GUI test
❌ test_installation.py     - Install verification test
❌ download_models.py       - Model download helper
❌ quick_launcher.py        - Old launcher (if using launcher.py)
❌ gpu_monitor.py           - GPU monitoring test
❌ speaker_verification.py  - Old voice test
❌ wake_word_detector.py    - Old wake word test
❌ voice_enrollment.py      - Old enrollment test
❌ conversation_analyzer.py - Old analyzer
```

---

## 📚 DOCUMENTATION FILES

### ORGANIZE (Move to docs/) 📁
```
📁 docs/ARCHITECTURE.md
📁 docs/COMPLETE_PACKAGE_GUIDE.md
📁 docs/COMPLETE_SETUP_GUIDE_LM_STUDIO_DOCKER.md
📁 docs/DELIVERY_SUMMARY.md
📁 docs/DOCKER_CHECKLIST.md
📁 docs/DOCKER_SETUP_GUIDE.md
📁 docs/FILE_CHECKLIST_AND_SETUP.md
📁 docs/FILE_DOWNLOAD_CHECKLIST.md
📁 docs/JARVIS_FEATURES_ROADMAP.md
📁 docs/PC_CONTROL_AND_MCP_GUIDE.md
📁 docs/VOICE_INSTALLATION.md
📁 docs/VOICE_QUICKSTART.md
📁 docs/VOICE_RECOGNITION_GUIDE.md
📁 docs/ARCHER_SETUP_GUIDE.md
📁 docs/SETUP_GUIDE.md
```

---

## 🎯 DECISION MATRIX

### For Duplicate Service Files:

**TTS Service - Choose ONE:**
```
Option A: tts_service.py          ← Simpler, core functionality
Option B: tts_service_chatterbox.py ← More features?
```
👉 **Check last modified date and which one imports in your code**

**Main Window - Choose ONE:**
```
Option A: main_window.py          ← Standard GUI
Option B: main_window_voice.py    ← Voice-enabled GUI?
```
👉 **Check which one launcher.py/gui_main.py imports**

### For Virtual Environments:

**Main Environment - Choose ONE:**
```
Option A: venv_archer             ← Recommended name
Option B: venv_core               ← Alternative name
```
👉 **Check which one your launchers activate**

---

## 🚦 Color-Coded Priority

```
🔴 CRITICAL - Fix immediately (causes errors)
   └─ mem0/mem0ai conflict
   └─ Duplicate venvs

🟡 HIGH - Fix soon (causes confusion)
   └─ Duplicate service files
   └─ ARCHERv1 folder
   └─ Multiple setup scripts

🟢 MEDIUM - Clean up when possible
   └─ Scattered docs
   └─ Old test files
   └─ backup folder
```

---

## 📊 Size Estimates

Approximate disk space saved:

```
venv_core:    ~2 GB
venv_llm:     ~2 GB
venv_mcp:     ~1 GB
ARCHERv1:     ~500 MB
backup:       ~200 MB
__pycache__:  ~10 MB
test files:   ~5 MB
-----------------------
TOTAL SAVED:  ~5.7 GB
```

---

## ✅ Validation Checklist

After cleanup, verify these commands work:

```powershell
# 1. Activate main environment
.\venv_archer\Scripts\Activate.ps1
python -c "print('Main env OK')"

# 2. Test imports
python -c "import fastapi; print('FastAPI OK')"
python -c "from mem0 import Memory; print('Memory OK')"

# 3. Test launcher
python launcher.py --help

# 4. Test GUI (if installed)
.\venv_gui\Scripts\Activate.ps1
python gui_main.py
```

Expected: ✅ All commands succeed without errors

---

## 🔍 How to Decide

### "Should I delete this file?"

Ask yourself:
1. ❓ Is it referenced in any script I use?
2. ❓ Does it have a newer/better version?
3. ❓ Is it in my requirements.txt?
4. ❓ Is it a test/debug file I no longer need?

If NO to all → **Safe to delete**

### "Should I delete this venv?"

Ask yourself:
1. ❓ Is it listed in my project architecture?
2. ❓ Do I activate it in any launcher?
3. ❓ Is it referenced in requirements?

If NO to all → **Safe to delete**

---

## 💡 Quick Reference Commands

```powershell
# See all venvs
Get-ChildItem -Directory venv*

# See all requirements files
Get-ChildItem requirements*.txt

# See all setup scripts
Get-ChildItem setup*.ps1

# See all test files
Get-ChildItem test*.py, *_test.py, check*.py

# See all documentation
Get-ChildItem *.md
```

---

## 🎯 The "Keep Only What You Use" Rule

**Simple principle:** If you haven't used it in the last month, you probably don't need it.

**Exceptions:**
- Documentation (keep but organize)
- Virtual environments (keep only active ones)
- Configuration files (.env, docker-compose.yml)

---

## 📞 Still Unsure?

When in doubt:
1. **Check the backup** before deleting
2. **Check imports** in your main scripts
3. **Check last modified date**
4. **Ask in our chat** if you're unsure

**Remember:** You can always restore from backup!

---

## 🎉 After Cleanup

Your folder should look like:
```
D:\AI\ARCHER\
├── backend/
├── backend_data/
├── docker/
├── docs/               ← All .md files here
├── voice_profiles/
├── venv_archer/        ← Main environment
├── venv_tts/          ← Services only
├── venv_memory/
├── venv_vision/
├── Core .py files
├── requirements.txt
├── requirements_gui.txt
├── docker-compose.yml
└── .env
```

**Clean, organized, maintainable!** ✨
