"""
💾 Memory Tools - Long-term memory management
Session state and user preference management
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
import os

logger = logging.getLogger("MemoryTools")

class AdvancedMemoryTools:
    """Advanced memory management with session state"""
    
    def __init__(self):
        self.sessions_file = "memory/active_sessions.json"
        self.preferences_file = "memory/user_preferences.json"
        self.history_file = "memory/meal_history.json"
        self._ensure_files()
    
    def _ensure_files(self):
        """Ensure memory files exist"""
        os.makedirs("memory", exist_ok=True)
        
        for file_path in [self.sessions_file, self.preferences_file, self.history_file]:
            if not os.path.exists(file_path):
                with open(file_path, 'w') as f:
                    if 'session' in file_path:
                        json.dump({}, f)
                    else:
                        json.dump([], f)
    
    def create_session(self, user_id: str, initial_context: Dict = None) -> str:
        """Create new session with context"""
        session_id = f"sess_{user_id}_{int(datetime.now().timestamp())}"
        
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "created_at": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat(),
            "context": initial_context or {},
            "conversation_history": [],
            "agent_states": {}
        }
        
        # Load existing sessions
        try:
            with open(self.sessions_file, 'r') as f:
                sessions = json.load(f)
        except:
            sessions = {}
        
        # Add new session
        sessions[session_id] = session_data
        
        # Save updated sessions
        with open(self.sessions_file, 'w') as f:
            json.dump(sessions, f, indent=2)
        
        logger.info(f"Created new session: {session_id}")
        return session_id
    
    def update_session(self, session_id: str, updates: Dict):
        """Update session data"""
        try:
            with open(self.sessions_file, 'r') as f:
                sessions = json.load(f)
            
            if session_id in sessions:
                sessions[session_id].update(updates)
                sessions[session_id]['last_activity'] = datetime.now().isoformat()
                
                with open(self.sessions_file, 'w') as f:
                    json.dump(sessions, f, indent=2)
                
                logger.debug(f"Updated session: {session_id}")
            else:
                logger.warning(f"Session not found: {session_id}")
        except Exception as e:
            logger.error(f"Error updating session: {e}")
    
    def get_session(self, session_id: str) -> Dict:
        """Retrieve session data"""
        try:
            with open(self.sessions_file, 'r') as f:
                sessions = json.load(f)
            return sessions.get(session_id, {})
        except Exception as e:
            logger.error(f"Error reading session: {e}")
            return {}
    
    def add_conversation_turn(self, session_id: str, user_input: str, agent_response: str):
        """Add conversation turn to session history"""
        conversation_turn = {
            "timestamp": datetime.now().isoformat(),
            "user_input": user_input,
            "agent_response": agent_response
        }
        
        session = self.get_session(session_id)
        if session:
            conversation_history = session.get('conversation_history', [])
            conversation_history.append(conversation_turn)
            
            # Keep only last 50 messages for context management
            if len(conversation_history) > 50:
                conversation_history = conversation_history[-50:]
            
            self.update_session(session_id, {'conversation_history': conversation_history})
    
    def get_user_preferences(self, user_id: str) -> Dict:
        """Get user preferences from long-term memory"""
        try:
            with open(self.preferences_file, 'r') as f:
                preferences_data = json.load(f)
            return preferences_data.get(user_id, {})
        except Exception as e:
            logger.error(f"Error reading preferences: {e}")
            return {}
    
    def save_user_preferences(self, user_id: str, preferences: Dict):
        """Save user preferences to long-term memory"""
        try:
            with open(self.preferences_file, 'r') as f:
                preferences_data = json.load(f)
            
            preferences_data[user_id] = {
                **preferences,
                "last_updated": datetime.now().isoformat(),
                "preference_strength": self._calculate_preference_strength(preferences)
            }
            
            with open(self.preferences_file, 'w') as f:
                json.dump(preferences_data, f, indent=2)
            
            logger.info(f"Saved preferences for user: {user_id}")
        except Exception as e:
            logger.error(f"Error saving preferences: {e}")
    
    def _calculate_preference_strength(self, preferences: Dict) -> Dict:
        """Calculate strength of user preferences"""
        strength = {}
        
        for key, value in preferences.items():
            if isinstance(value, bool):
                strength[key] = "strong" if value else "weak"
            elif isinstance(value, list) and len(value) > 0:
                strength[key] = "strong"
            elif isinstance(value, str) and value not in ['any', 'flexible']:
                strength[key] = "medium"
            else:
                strength[key] = "weak"
        
        return strength
    
    def save_meal_feedback(self, user_id: str, meal_plan: Dict, feedback: Dict):
        """Save user feedback for meal plans"""
        try:
            with open(self.history_file, 'r') as f:
                history = json.load(f)
            
            feedback_entry = {
                "user_id": user_id,
                "timestamp": datetime.now().isoformat(),
                "meal_plan": meal_plan,
                "user_feedback": feedback,
                "rating": feedback.get('rating', 0),
                "comments": feedback.get('comments', '')
            }
            
            history.append(feedback_entry)
            
            # Keep only last 100 entries per user for context compaction
            user_entries = [h for h in history if h.get('user_id') == user_id]
            if len(user_entries) > 100:
                # Remove oldest entries
                user_entries = user_entries[-100:]
                history = [h for h in history if h.get('user_id') != user_id] + user_entries
            
            with open(self.history_file, 'w') as f:
                json.dump(history, f, indent=2)
            
            logger.info(f"Saved feedback for user: {user_id}")
        except Exception as e:
            logger.error(f"Error saving feedback: {e}")
    
    def get_meal_recommendations(self, user_id: str, limit: int = 5) -> List[Dict]:
        """Get personalized meal recommendations based on history"""
        try:
            with open(self.history_file, 'r') as f:
                history = json.load(f)
            
            user_history = [h for h in history if h.get('user_id') == user_id]
            
            # Sort by rating and recency
            user_history.sort(key=lambda x: (
                x.get('rating', 0), 
                x.get('timestamp', '')
            ), reverse=True)
            
            return user_history[:limit]
        except Exception as e:
            logger.error(f"Error getting recommendations: {e}")
            return []
    
    def cleanup_old_sessions(self, days_old: int = 7):
        """Clean up old sessions for memory management"""
        try:
            with open(self.sessions_file, 'r') as f:
                sessions = json.load(f)
            
            cutoff_time = datetime.now() - timedelta(days=days_old)
            active_sessions = {}
            
            for session_id, session_data in sessions.items():
                last_activity = datetime.fromisoformat(session_data.get('last_activity', ''))
                if last_activity > cutoff_time:
                    active_sessions[session_id] = session_data
                else:
                    logger.info(f"Cleaned up old session: {session_id}")
            
            with open(self.sessions_file, 'w') as f:
                json.dump(active_sessions, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error cleaning up sessions: {e}")