# ======================================================================
# File: ARCHER/gui_main.py
# Standalone GUI launcher - no gui/ directory needed
# ======================================================================

from __future__ import annotations

import sys, traceback, threading, faulthandler, atexit, logging, uuid, time
from pathlib import Path

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import qInstallMessageHandler, QtMsgType, Qt, QTimer, QObject, pyqtSignal

# Direct imports - no gui/ directory needed
from main_window import MainWindow
from state_manager import get_state_manager
from memory_integration import ArcherMemoryManager

# --- logging to disk ---
ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "logs"
LOGS.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOGS / "gui.log"
logging.basicConfig(
    filename=str(LOG_FILE),
    filemode="a",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

# dump low-level crashes too
try:
    with open(LOG_FILE, "a", buffering=1) as fh:
        faulthandler.enable(fh)
except Exception:
    pass

def _log_exc(prefix: str, exc: BaseException, tb=None):
    try:
        logging.error("%s: %s\n%s", prefix, repr(exc), "".join(traceback.format_tb(tb or exc.__traceback__)))
    except Exception:
        pass

def _sys_excepthook(exctype, value, tb):
    _log_exc("UNCAUGHT (sys)", value, tb)
    print(f"[GUI] Uncaught exception logged to {LOG_FILE}")

def _threading_excepthook(args: threading.ExceptHookArgs):
    _log_exc("UNCAUGHT (thread)", args.exc_value, args.exc_traceback)
    print(f"[GUI] Thread exception logged to {LOG_FILE}")

def _qt_msg_handler(mode, context, message):
    lvl = {QtMsgType.QtDebugMsg:"DEBUG", QtMsgType.QtInfoMsg:"INFO",
           QtMsgType.QtWarningMsg:"WARN", QtMsgType.QtCriticalMsg:"CRIT",
           QtMsgType.QtFatalMsg:"FATAL"}.get(mode, "QT")
    logging.error("QT[%s] %s (%s:%s)", lvl, message, context.file, context.line)

class ArcherGUIWrapper(QObject):
    """Wrapper that integrates MainWindow with state management and memory"""
    conversation_started = pyqtSignal()
    conversation_ended = pyqtSignal()
    user_activity = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        
        self.session_id = str(uuid.uuid4())
        
        # Initialize state manager and memory
        self.state_mgr = get_state_manager()
        self.memory_mgr = ArcherMemoryManager()
        
        # Create main window
        self.main_window = MainWindow()
        
        # Set up monitoring
        self.setup_activity_monitoring()
        self.setup_dormancy_timer()
        
        # Register with state manager
        self.state_mgr.gui_started(self.session_id)
        
        # Connect memory integration
        self.setup_memory_integration()
        
        print(f"[GUI] Session {self.session_id} started")
    
    def setup_activity_monitoring(self):
        """Set up activity monitoring for dormancy detection"""
        self.main_window.installEventFilter(self)
        
        try:
            if hasattr(self.main_window, 'user_interaction'):
                self.main_window.user_interaction.connect(self.on_user_activity)
            if hasattr(self.main_window, 'message_sent'):
                self.main_window.message_sent.connect(self.on_conversation_activity)
            if hasattr(self.main_window, 'message_received'):
                self.main_window.message_received.connect(self.on_conversation_activity)
        except AttributeError:
            print("[GUI] MainWindow signals not available - using basic event filtering")
    
    def setup_dormancy_timer(self):
        """Set up timer to check for dormancy"""
        self.dormancy_timer = QTimer()
        self.dormancy_timer.timeout.connect(self.check_dormancy)
        self.dormancy_timer.start(30000)  # Check every 30 seconds
    
    def setup_memory_integration(self):
        """Set up memory integration for conversations"""
        self.conversation_buffer = []
        self.last_user_message = None
        self.last_assistant_message = None
        
        self.conversation_started.connect(self.on_conversation_start)
        self.conversation_ended.connect(self.on_conversation_end)
    
    def eventFilter(self, obj, event):
        """Filter events to detect user activity"""
        if obj == self.main_window:
            if event.type() in [
                Qt.Event.Type.MouseButtonPress,
                Qt.Event.Type.MouseButtonRelease, 
                Qt.Event.Type.KeyPress,
                Qt.Event.Type.FocusIn,
                Qt.Event.Type.Wheel
            ]:
                self.on_user_activity()
        
        return super().eventFilter(obj, event)
    
    def on_user_activity(self):
        """Handle user activity"""
        self.state_mgr.gui_activity()
        self.user_activity.emit()
    
    def on_conversation_activity(self):
        """Handle conversation-related activity"""
        self.state_mgr.conversation_started()
        self.conversation_started.emit()
    
    def on_conversation_start(self):
        """Handle conversation start"""
        self.conversation_buffer = []
        print("[GUI] Conversation started")
    
    def on_conversation_end(self):
        """Handle conversation end"""
        if self.conversation_buffer:
            self.process_conversation_memory()
        print("[GUI] Conversation ended")
    
    def add_message_to_conversation(self, role: str, content: str):
        """Add message to conversation buffer"""
        message = {
            "role": role,
            "content": content,
            "timestamp": time.time()
        }
        self.conversation_buffer.append(message)
        
        if role == "user":
            self.last_user_message = content
        elif role == "assistant":
            self.last_assistant_message = content
            
        if self.last_user_message and self.last_assistant_message:
            self.state_mgr.add_conversation_turn(
                self.last_user_message, 
                self.last_assistant_message
            )
            self.last_user_message = None
            self.last_assistant_message = None
    
    def process_conversation_memory(self):
        """Process conversation through memory system"""
        if not self.conversation_buffer:
            return
            
        try:
            self.memory_mgr.add_conversation(
                messages=self.conversation_buffer,
                user_id=self.session_id
            )
            
            print(f"[GUI] Processed {len(self.conversation_buffer)} messages through memory")
            self.conversation_buffer = []
            
        except Exception as e:
            print(f"[GUI] Error processing conversation memory: {e}")
    
    def check_dormancy(self):
        """Check if GUI should enter dormant state"""
        current_state = self.state_mgr.state.current_state
        
        if current_state.value == "gui_active":
            time_since_activity = time.time() - self.state_mgr.state.last_activity
            
            if (not self.state_mgr.state.conversation_active and 
                time_since_activity > self.state_mgr.state.dormant_timeout):
                
                print("[GUI] Entering dormant state due to inactivity")
                self.state_mgr.transition_to_dormant()
    
    def show(self):
        """Show the main window"""
        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()
        self.main_window.showMaximized()
        
        print(f"[GUI] Window visible: {self.main_window.isVisible()}")
    
    def closeEvent(self, event):
        """Handle window closing"""
        if self.conversation_buffer:
            self.process_conversation_memory()
        
        self.state_mgr.gui_closed()
        print(f"[GUI] Session {self.session_id} closed")

def main():
    sys.excepthook = _sys_excepthook
    try:
        threading.excepthook = _threading_excepthook
    except Exception:
        pass
    try:
        qInstallMessageHandler(_qt_msg_handler)
    except Exception:
        pass

    app = QApplication(sys.argv)

    try:
        app.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    except Exception:
        pass

    app.setQuitOnLastWindowClosed(False)

    archer_gui = ArcherGUIWrapper()
    archer_gui.show()
    
    global _ARCHER_GUI_REF
    _ARCHER_GUI_REF = archer_gui

    code = 0
    try:
        code = app.exec()
    except Exception as e:
        _log_exc("APP LOOP", e)
        code = 0
    finally:
        logging.info("App event loop exited with code=%s", code)
        try:
            archer_gui.closeEvent(None)
        except:
            pass
            
    sys.exit(code)

@atexit.register
def _bye():
    logging.info("Process exiting")

if __name__ == '__main__':
    print("=" * 60)
    print("ARCHER GUI - Starting...")
    print("=" * 60)
    main()
