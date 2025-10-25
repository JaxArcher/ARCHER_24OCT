#!/usr/bin/env python3
"""
Integration layer between ARCHER and Mem0
Handles different types of memories and retrieval patterns
Provides high-level interface for conversation and ambient memory management
"""

from mem0 import Memory
from typing import List, Dict, Any, Optional, Union
import time
import json
import logging
from datetime import datetime, timedelta

class ArcherMemoryManager:
    """
    High-level memory management for ARCHER system
    Integrates Mem0 with ARCHER's conversation and ambient monitoring
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize memory manager with optional configuration
        
        Args:
            config: Optional configuration dict for Mem0
        """
        try:
            self.memory = Memory(config) if config else Memory()
            self.logger = logging.getLogger(__name__)
            print("[MemoryMgr] Initialized with Mem0 backend")
        except Exception as e:
            print(f"[MemoryMgr] Error initializing Mem0: {e}")
            self.memory = None
            self.logger = None
    
    def add_conversation(self, messages: List[Dict], user_id: str = "default_user") -> bool:
        """
        Add conversation messages to memory
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            user_id: Unique identifier for the user/session
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.memory:
            return False
            
        try:
            # Ensure messages have proper format
            formatted_messages = []
            for msg in messages:
                formatted_msg = {
                    "role": msg.get("role", "user"),
                    "content": str(msg.get("content", "")),
                }
                
                # Add timestamp if available
                if "timestamp" in msg:
                    formatted_msg["timestamp"] = msg["timestamp"]
                
                formatted_messages.append(formatted_msg)
            
            result = self.memory.add(messages=formatted_messages, user_id=user_id)
            
            if self.logger:
                self.logger.info(f"Added {len(formatted_messages)} conversation messages for user {user_id}")
            
            return True
            
        except Exception as e:
            print(f"[MemoryMgr] Error adding conversation: {e}")
            return False
    
    def add_ambient_observation(self, observation: Dict[str, Any], user_id: str = "ambient_profile") -> bool:
        """
        Add ambient observation to memory
        
        Args:
            observation: Dict containing observation data
            user_id: User ID for ambient observations (default: "ambient_profile")
            
        Returns:
            bool: True if successful, False otherwise
        """
        if not self.memory:
            return False
            
        try:
            # Format observation as memory
            memory_content = self._format_observation(observation)
            
            memory_message = {
                "role": "system",
                "content": memory_content,
                "metadata": {
                    "type": "ambient",
                    "timestamp": time.time(),
                    "observation_type": observation.get("type", "unknown"),
                    **{k: v for k, v in observation.items() if k != "type"}
                }
            }
            
            result = self.memory.add(messages=[memory_message], user_id=user_id)
            
            if self.logger:
                self.logger.info(f"Added ambient observation: {observation.get('type', 'unknown')}")
            
            return True
            
        except Exception as e:
            print(f"[MemoryMgr] Error adding ambient observation: {e}")
            return False
    
    def get_conversation_context(self, query: str, user_id: str = "default_user", limit: int = 5) -> Dict[str, Any]:
        """
        Get relevant conversation memories for context
        
        Args:
            query: Search query
            user_id: User identifier
            limit: Maximum number of memories to return
            
        Returns:
            Dict containing search results
        """
        if not self.memory:
            return {"results": [], "error": "Memory system not available"}
            
        try:
            result = self.memory.search(query=query, user_id=user_id, limit=limit)
            
            if self.logger:
                self.logger.debug(f"Retrieved {len(result.get('results', []))} conversation memories for query: {query}")
            
            return result
            
        except Exception as e:
            print(f"[MemoryMgr] Error retrieving conversation context: {e}")
            return {"results": [], "error": str(e)}
    
    def get_ambient_insights(self, query: str, limit: int = 3) -> Dict[str, Any]:
        """
        Get relevant ambient observations
        
        Args:
            query: Search query for ambient data
            limit: Maximum number of observations to return
            
        Returns:
            Dict containing search results
        """
        if not self.memory:
            return {"results": [], "error": "Memory system not available"}
            
        try:
            result = self.memory.search(query=query, user_id="ambient_profile", limit=limit)
            
            if self.logger:
                self.logger.debug(f"Retrieved {len(result.get('results', []))} ambient insights for query: {query}")
            
            return result
            
        except Exception as e:
            print(f"[MemoryMgr] Error retrieving ambient insights: {e}")
            return {"results": [], "error": str(e)}
    
    def get_user_profile(self, user_id: str = "default_user") -> Dict[str, Any]:
        """
        Get comprehensive user profile from memories
        
        Args:
            user_id: User identifier
            
        Returns:
            Dict containing user profile data
        """
        if not self.memory:
            return {"error": "Memory system not available"}
            
        try:
            profile_queries = [
                "user preferences and habits",
                "daily routines and patterns", 
                "interests and topics discussed",
                "behavioral patterns and personality traits",
                "technical skills and knowledge areas"
            ]
            
            profile = {}
            for query in profile_queries:
                memories = self.memory.search(query=query, user_id=user_id, limit=3)
                key = query.replace(" ", "_").replace("and_", "")
                profile[key] = memories.get("results", [])
            
            # Add ambient profile data
            ambient_queries = [
                "daily activity patterns",
                "environmental preferences",
                "presence and movement patterns"
            ]
            
            profile["ambient_patterns"] = {}
            for query in ambient_queries:
                ambient_memories = self.memory.search(query=query, user_id="ambient_profile", limit=2)
                key = query.replace(" ", "_")
                profile["ambient_patterns"][key] = ambient_memories.get("results", [])
            
            if self.logger:
                self.logger.info(f"Generated user profile for {user_id}")
            
            return profile
            
        except Exception as e:
            print(f"[MemoryMgr] Error generating user profile: {e}")
            return {"error": str(e)}
    
    def search_memories(self, query: str, user_id: Optional[str] = None, 
                       memory_type: str = "all", limit: int = 5) -> Dict[str, Any]:
        """
        General memory search across different types
        
        Args:
            query: Search query
            user_id: User identifier (searches all users if None)
            memory_type: Type of memories ("conversation", "ambient", "all")
            limit: Maximum results per type
            
        Returns:
            Dict containing search results
        """
        if not self.memory:
            return {"results": [], "error": "Memory system not available"}
        
        try:
            results = {"conversation": [], "ambient": [], "combined": []}
            
            if memory_type in ["conversation", "all"]:
                search_user = user_id or "default_user"
                conv_results = self.memory.search(query=query, user_id=search_user, limit=limit)
                results["conversation"] = conv_results.get("results", [])
            
            if memory_type in ["ambient", "all"]:
                ambient_results = self.memory.search(query=query, user_id="ambient_profile", limit=limit)
                results["ambient"] = ambient_results.get("results", [])
            
            # Combine and rank results if searching all types
            if memory_type == "all":
                combined = results["conversation"] + results["ambient"]
                # Sort by relevance score if available
                combined.sort(key=lambda x: x.get("score", 0), reverse=True)
                results["combined"] = combined[:limit]
            
            return results
            
        except Exception as e:
            print(f"[MemoryMgr] Error in memory search: {e}")
            return {"results": [], "error": str(e)}
    
    def get_recent_memories(self, user_id: str = "default_user", hours: int = 24, limit: int = 10) -> List[Dict]:
        """
        Get recent memories within specified time window
        
        Args:
            user_id: User identifier
            hours: Number of hours to look back
            limit: Maximum number of memories
            
        Returns:
            List of recent memories
        """
        # This would require timestamp-based filtering
        # For now, return general recent memories
        try:
            recent_query = f"recent activities and conversations from the last {hours} hours"
            result = self.get_conversation_context(recent_query, user_id, limit)
            return result.get("results", [])
        except Exception as e:
            print(f"[MemoryMgr] Error getting recent memories: {e}")
            return []
    
    def delete_memories(self, user_id: str, memory_filter: Optional[Dict] = None) -> bool:
        """
        Delete memories for a user (if supported by Mem0)
        
        Args:
            user_id: User identifier
            memory_filter: Optional filter for specific memories
            
        Returns:
            bool: True if successful
        """
        try:
            # Note: This depends on Mem0's delete functionality
            # Implementation may vary based on Mem0 version
            if hasattr(self.memory, 'delete'):
                result = self.memory.delete(user_id=user_id, **memory_filter or {})
                return True
            else:
                print("[MemoryMgr] Delete functionality not available in current Mem0 version")
                return False
        except Exception as e:
            print(f"[MemoryMgr] Error deleting memories: {e}")
            return False
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """
        Get statistics about stored memories
        
        Returns:
            Dict containing memory statistics
        """
        try:
            # Basic stats - implementation depends on Mem0 capabilities
            stats = {
                "status": "available" if self.memory else "unavailable",
                "timestamp": time.time(),
                "error": None
            }
            
            if self.memory:
                # Try to get some basic information
                # This would need to be adapted based on Mem0's actual API
                stats.update({
                    "conversation_users": ["default_user"],  # Placeholder
                    "ambient_profile_active": True,
                    "last_activity": time.time()
                })
            
            return stats
            
        except Exception as e:
            print(f"[MemoryMgr] Error getting memory stats: {e}")
            return {"status": "error", "error": str(e), "timestamp": time.time()}
    
    def _format_observation(self, observation: Dict[str, Any]) -> str:
        """
        Format ambient observation for memory storage
        
        Args:
            observation: Observation data dict
            
        Returns:
            str: Formatted observation text
        """
        obs_type = observation.get("type", "unknown")
        timestamp = observation.get("timestamp", time.time())
        time_str = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
        
        if obs_type == "audio_activity":
            speech_ratio = observation.get("speech_ratio", 0)
            noise_level = observation.get("noise_level", 0)
            return f"[{time_str}] Audio monitoring: {speech_ratio:.2f} speech activity ratio, {noise_level:.2f} ambient noise level"
        
        elif obs_type == "visual_activity":
            faces = observation.get("faces_detected", 0)
            activity = observation.get("activity_level", 0)
            presence = observation.get("presence_detected", False)
            return f"[{time_str}] Visual monitoring: {faces} faces detected, {activity:.2f} activity level, presence: {presence}"
        
        elif obs_type == "ambient_summary":
            summary = observation.get("summary", "No summary available")
            duration = observation.get("period_end", 0) - observation.get("period_start", 0)
            return f"[{time_str}] Ambient summary ({duration/60:.1f}min): {summary}"
        
        else:
            # Generic formatting for unknown observation types
            content = ", ".join([f"{k}: {v}" for k, v in observation.items() 
                               if k not in ["type", "timestamp"]])
            return f"[{time_str}] {obs_type.replace('_', ' ').title()}: {content}"

# Convenience functions for easy integration
def get_memory_manager() -> ArcherMemoryManager:
    """Get global memory manager instance"""
    global _memory_manager
    if '_memory_manager' not in globals():
        _memory_manager = ArcherMemoryManager()
    return _memory_manager

# Example usage and testing
if __name__ == "__main__":
    # Test the memory manager
    mgr = ArcherMemoryManager()
    
    # Test conversation
    test_messages = [
        {"role": "user", "content": "Hello, I'm testing the memory system"},
        {"role": "assistant", "content": "Hello! I can help test the memory integration."}
    ]
    
    success = mgr.add_conversation(test_messages, "test_user")
    print(f"Conversation add success: {success}")
    
    # Test ambient observation
    test_observation = {
        "type": "audio_activity",
        "speech_ratio": 0.3,
        "noise_level": 0.2,
        "timestamp": time.time()
    }
    
    success = mgr.add_ambient_observation(test_observation)
    print(f"Ambient observation add success: {success}")
    
    # Test search
    results = mgr.get_conversation_context("testing memory", "test_user")
    print(f"Search results: {len(results.get('results', []))} memories found")
    
    # Test stats
    stats = mgr.get_memory_stats()
    print(f"Memory stats: {stats}")