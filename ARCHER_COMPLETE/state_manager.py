#!/usr/bin/env python3
"""
Central state management for ARCHER system
Coordinates between voice launcher, GUI, observer daemon, and Mem0
"""

import json
import time
import threading
from pathlib import Path
from enum import Enum
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
from mem0 import Memory

class SystemState(Enum):
    WAKE_LISTENING = "wake_listening"      # Voice launcher active, GUI closed
    GUI_ACTIVE = "gui_active"              # GUI active, conversation mode
    GUI_DORMANT = "gui_dormant"            # GUI open but inactive, observer takes over
    TRANSITION = "transition"              # Brief state during switches

@dataclass
class StateData:
    current_state: SystemState
    last_activity: float
    gui_session_id: Optional[str]
    conversation_active: bool
    observer_active: bool
    voice_launcher_active: bool
    dormant_timeout: float = 600.0  # 10 minutes
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StateData':
        data['current_state'] = SystemState(data['current_state'])
        return cls(**data)

class StateManager:
    def __init__(self, archer_root: Path):
        self.root = archer_root
        self.backend_data = archer_root / "backend_data"
        self.backend_data.mkdir(exist_ok=True)
        
        # State files
        self.state_file = self.backend_data / "archer_state.json"
        self.gui_lock = self.backend_data / "gui_active.lock"
        
        # Mem0 integration
        self.memory = Memory()
        self.conversation_buffer = []
        
        # Current state
        self.state = self._load_state()
        self.lock = threading.Lock()
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def _load_state(self) -> StateData:
        """Load state from file or create default"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
                return StateData.from_dict(data)
            except Exception:
                pass
        
        return StateData(
            current_state=SystemState.WAKE_LISTENING,
            last_activity=time.time(),
            gui_session_id=None,
            conversation_active=False,
            observer_active=False,
            voice_launcher_active=True
        )
    
    def _save_state(self):
        """Save current state to file"""
        with open(self.state_file, 'w') as f:
            json.dump(self.state.to_dict(), f, indent=2)
    
    def _monitor_loop(self):
        """Monitor for dormancy timeout and state transitions"""
        while True:
            with self.lock:
                current_time = time.time()
                
                # Check for dormancy timeout
                if (self.state.current_state == SystemState.GUI_ACTIVE and 
                    not self.state.conversation_active and
                    current_time - self.state.last_activity > self.state.dormant_timeout):
                    
                    self.transition_to_dormant()
                
                # Clean up stale locks
                if (self.state.current_state == SystemState.WAKE_LISTENING and 
                    self.gui_lock.exists()):
                    self.gui_lock.unlink()
            
            time.sleep(5.0)  # Check every 5 seconds
    
    def gui_started(self, session_id: str):
        """Called when GUI launches"""
        with self.lock:
            self.state.current_state = SystemState.GUI_ACTIVE
            self.state.gui_session_id = session_id
            self.state.last_activity = time.time()
            self.state.conversation_active = False
            self.state.observer_active = False
            
            # Create GUI lock
            self.gui_lock.touch()
            self._save_state()
            
            print(f"[StateManager] GUI started - session {session_id}")
    
    def gui_activity(self):
        """Called on any GUI interaction"""
        with self.lock:
            self.state.last_activity = time.time()
            if self.state.current_state == SystemState.GUI_DORMANT:
                # Wake from dormant
                self.state.current_state = SystemState.GUI_ACTIVE
                self.state.observer_active = False
                print("[StateManager] GUI awakened from dormant state")
            
            self._save_state()
    
    def conversation_started(self):
        """Called when user starts speaking to ARCHER"""
        with self.lock:
            self.state.conversation_active = True
            self.state.last_activity = time.time()
            self.conversation_buffer = []
            print("[StateManager] Conversation started")
    
    def conversation_ended(self):
        """Called when conversation ends"""
        with self.lock:
            self.state.conversation_active = False
            
            # Process conversation through Mem0
            if self.conversation_buffer:
                self._process_conversation_memory()
            
            print("[StateManager] Conversation ended")
    
    def add_conversation_turn(self, user_message: str, assistant_response: str):
        """Add conversation turn to buffer"""
        with self.lock:
            self.conversation_buffer.append({
                "role": "user",
                "content": user_message,
                "timestamp": time.time()
            })
            self.conversation_buffer.append({
                "role": "assistant", 
                "content": assistant_response,
                "timestamp": time.time()
            })
    
    def transition_to_dormant(self):
        """Transition GUI to dormant state"""
        self.state.current_state = SystemState.GUI_DORMANT
        self.state.observer_active = True
        self.state.conversation_active = False
        
        # Process any pending conversation memory
        if self.conversation_buffer:
            self._process_conversation_memory()
        
        self._save_state()
        print("[StateManager] GUI entered dormant state - observer activated")
    
    def gui_closed(self):
        """Called when GUI closes"""
        with self.lock:
            # Process final conversation memory
            if self.conversation_buffer:
                self._process_conversation_memory()
            
            # Reset state
            self.state.current_state = SystemState.WAKE_LISTENING
            self.state.gui_session_id = None
            self.state.conversation_active = False
            self.state.observer_active = False
            self.state.voice_launcher_active = True
            
            # Remove lock
            if self.gui_lock.exists():
                self.gui_lock.unlink()
            
            self._save_state()
            print("[StateManager] GUI closed - voice launcher activated")
    
    def _process_conversation_memory(self):
        """Process conversation through Mem0"""
        if not self.conversation_buffer:
            return
        
        try:
            # Add conversation to Mem0
            self.memory.add(
                messages=self.conversation_buffer,
                user_id=self.state.gui_session_id or "default_user"
            )
            
            print(f"[StateManager] Processed {len(self.conversation_buffer)} messages through Mem0")
            self.conversation_buffer = []
            
        except Exception as e:
            print(f"[StateManager] Error processing Mem0 memory: {e}")
    
    def add_ambient_observation(self, observation_type: str, data: Dict[str, Any]):
        """Add ambient observation from observer daemon"""
        try:
            # Convert ambient observations to memory format
            memory_content = f"Ambient {observation_type}: {data.get('summary', str(data))}"
            
            self.memory.add(
                messages=[{
                    "role": "system",
                    "content": memory_content,
                    "metadata": {
                        "type": "ambient_observation",
                        "observation_type": observation_type,
                        "timestamp": time.time()
                    }
                }],
                user_id="ambient_profile"
            )
            
        except Exception as e:
            print(f"[StateManager] Error adding ambient observation: {e}")
    
    def get_relevant_memories(self, query: str, limit: int = 5) -> list:
        """Get relevant memories for current context"""
        try:
            user_id = self.state.gui_session_id or "default_user"
            result = self.memory.search(
                query=query,
                user_id=user_id,
                limit=limit
            )
            return result.get("results", [])
        except Exception as e:
            print(f"[StateManager] Error retrieving memories: {e}")
            return []
    
    def should_observer_be_active(self) -> bool:
        """Check if observer daemon should be processing audio/video"""
        return self.state.current_state in [
            SystemState.WAKE_LISTENING,
            SystemState.GUI_DORMANT
        ]
    
    def should_voice_launcher_listen(self) -> bool:
        """Check if voice launcher should be listening for wake words"""
        return self.state.current_state == SystemState.WAKE_LISTENING
    
    def should_gui_process_audio(self) -> bool:
        """Check if GUI should be processing audio"""
        return self.state.current_state == SystemState.GUI_ACTIVE

# Global state manager instance
state_manager = None

def get_state_manager() -> StateManager:
    """Get global state manager instance"""
    global state_manager
    if state_manager is None:
        from pathlib import Path
        archer_root = Path(__file__).resolve().parent
        state_manager = StateManager(archer_root)
    return state_manager