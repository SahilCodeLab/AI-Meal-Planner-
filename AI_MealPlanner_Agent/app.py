"""
🚀 FastAPI Application for AI Meal Planner Agent
Cloud-ready with REST API endpoints
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Dict, List, Optional
import uvicorn
import logging
import asyncio
from datetime import datetime
import json
import os

# Import your custom modules
try:
    from main_agent import MealPlannerAgent, AgentEvaluator
    from tools.memory_tools import AdvancedMemoryTools
    from tools.gemini_tools import AdvancedGeminiTools
except ImportError:
    # Fallback if modules not found
    print("Warning: Some modules not found, using fallback")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MealPlannerAPI")

# ✅ FIRST DEFINE THE APP - This is IMPORTANT!
app = FastAPI(
    title="AI Meal Planner Agent API",
    description="Multi-Agent System for Personalized Meal Planning - Kaggle Capstone Project",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ ADD THIS FOR UI - Static files setup
app.mount("/static", StaticFiles(directory="templates"), name="static")

# Global instances
meal_agent = None
memory_tools = None
gemini_tools = None
evaluator = None

# Pydantic models
class UserPreferences(BaseModel):
    diet_type: str = "vegetarian"
    calorie_target: int = 2000
    allergies: List[str] = []
    cuisine_preference: str = "any"
    goals: List[str] = ["maintenance"]
    restrictions: List[str] = []

class MealPlanRequest(BaseModel):
    user_id: str
    preferences: UserPreferences
    session_id: Optional[str] = None
    use_ai_analysis: bool = True

class FeedbackRequest(BaseModel):
    user_id: str
    session_id: str
    meal_plan: Dict
    rating: int
    comments: Optional[str] = None
    liked_meals: List[str] = []
    disliked_meals: List[str] = []

class OptimizationRequest(BaseModel):
    session_id: str
    current_plan: Dict
    feedback: str
    optimization_goals: List[str] = []

@app.on_event("startup")
async def startup_event():
    """Initialize agents and tools on startup"""
    global meal_agent, memory_tools, gemini_tools, evaluator
    
    logger.info("Initializing AI Meal Planner Agent...")
    
    try:
        memory_tools = AdvancedMemoryTools()
        gemini_tools = AdvancedGeminiTools()
        meal_agent = MealPlannerAgent()
        evaluator = AgentEvaluator()
        
        logger.info("AI Meal Planner Agent initialized successfully")
    except Exception as e:
        logger.error(f"Error during startup: {e}")

# ✅ UPDATED ROOT ENDPOINT - Now serves UI
@app.get("/")
async def root():
    """Serve the UI interface"""
    return FileResponse("templates/index.html")

@app.get("/ui")
async def serve_ui():
    """Serve UI interface"""
    return FileResponse("templates/index.html")

@app.get("/home")
async def serve_home():
    """Serve home page"""
    return FileResponse("templates/index.html")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "agents_ready": meal_agent is not None,
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/meal-plan/generate")
async def generate_meal_plan(request: MealPlanRequest, background_tasks: BackgroundTasks):
    """Generate personalized meal plan"""
    try:
        logger.info(f"Generating meal plan for user: {request.user_id}")
        
        # Start performance tracking
        start_time = datetime.now()
        
        # Convert to dict for agent
        user_input = {
            "user_id": request.user_id,
            "preferences": request.preferences.dict(),
            "session_id": request.session_id,
            "use_ai_analysis": request.use_ai_analysis
        }
        
        # Generate meal plan using sequential workflow
        result = await meal_agent.sequential_workflow(user_input)
        
        # Log performance
        execution_time = (datetime.now() - start_time).total_seconds()
        evaluator.log_performance("API_GeneratePlan", execution_time, True)
        
        # Background task: Save to analytics
        background_tasks.add_task(
            save_analytics_data,
            request.user_id,
            "plan_generated",
            {"execution_time": execution_time, "plan_size": len(result.get('meal_plan', {}))}
        )
        
        return {
            "success": True,
            "session_id": result.get('session_id'),
            "meal_plan": result.get('meal_plan', {}),
            "analysis": result.get('nutrition_analysis', {}),
            "shopping_list": result.get('shopping_list', {}),
            "execution_time": execution_time,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating meal plan: {e}")
        if evaluator:
            evaluator.log_performance("API_GeneratePlan", 0, False)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/meal-plan/optimize")
async def optimize_meal_plan(request: OptimizationRequest):
    """Optimize existing meal plan based on feedback"""
    try:
        logger.info(f"Optimizing meal plan for session: {request.session_id}")
        
        # Use Gemini AI for optimization
        optimized_plan = gemini_tools.generate_meal_optimization(
            request.current_plan,
            request.feedback
        )
        
        # Update session with optimized plan
        memory_tools.update_session(
            request.session_id,
            {"optimized_plan": optimized_plan, "optimization_feedback": request.feedback}
        )
        
        return {
            "success": True,
            "optimized_plan": optimized_plan,
            "optimization_goals": request.optimization_goals,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error optimizing meal plan: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/feedback/submit")
async def submit_feedback(request: FeedbackRequest):
    """Submit user feedback for meal plans"""
    try:
        logger.info(f"Receiving feedback from user: {request.user_id}")
        
        feedback_data = {
            "rating": request.rating,
            "comments": request.comments,
            "liked_meals": request.liked_meals,
            "disliked_meals": request.disliked_meals,
            "timestamp": datetime.now().isoformat()
        }
        
        # Save feedback to memory
        memory_tools.save_meal_feedback(
            request.user_id,
            request.meal_plan,
            feedback_data
        )
        
        # Update user preferences based on feedback
        if request.liked_meals or request.disliked_meals:
            update_preferences_from_feedback(request.user_id, feedback_data)
        
        return {
            "success": True,
            "message": "Feedback saved successfully",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error saving feedback: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/user/{user_id}/preferences")
async def get_user_preferences(user_id: str):
    """Get user preferences from memory"""
    try:
        preferences = memory_tools.get_user_preferences(user_id)
        
        return {
            "success": True,
            "user_id": user_id,
            "preferences": preferences,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting preferences: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/user/{user_id}/recommendations")
async def get_recommendations(user_id: str, limit: int = 5):
    """Get personalized meal recommendations"""
    try:
        recommendations = memory_tools.get_meal_recommendations(user_id, limit)
        
        return {
            "success": True,
            "user_id": user_id,
            "recommendations": recommendations,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/session/{session_id}")
async def get_session_info(session_id: str):
    """Get session information and state"""
    try:
        session_data = memory_tools.get_session(session_id)
        
        if not session_data:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "success": True,
            "session_id": session_id,
            "session_data": session_data,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/metrics/performance")
async def get_performance_metrics():
    """Get agent performance metrics"""
    try:
        metrics_file = "logs/performance_metrics.json"
        if os.path.exists(metrics_file):
            with open(metrics_file, 'r') as f:
                metrics = json.load(f)
        else:
            metrics = []
        
        # Calculate summary statistics
        successful_runs = [m for m in metrics if m.get('success')]
        failed_runs = [m for m in metrics if not m.get('success')]
        
        avg_execution_time = sum(m.get('execution_time', 0) for m in successful_runs) / len(successful_runs) if successful_runs else 0
        
        return {
            "success": True,
            "total_runs": len(metrics),
            "successful_runs": len(successful_runs),
            "failed_runs": len(failed_runs),
            "success_rate": len(successful_runs) / len(metrics) if metrics else 0,
            "average_execution_time": avg_execution_time,
            "recent_metrics": metrics[-10:],  # Last 10 runs
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error getting metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Helper functions
async def save_analytics_data(user_id: str, event_type: str, data: Dict):
    """Save analytics data in background"""
    try:
        analytics_file = "logs/analytics.json"
        
        if os.path.exists(analytics_file):
            with open(analytics_file, 'r') as f:
                analytics = json.load(f)
        else:
            analytics = []
        
        analytics.append({
            "user_id": user_id,
            "event_type": event_type,
            "data": data,
            "timestamp": datetime.now().isoformat()
        })
        
        with open(analytics_file, 'w') as f:
            json.dump(analytics, f, indent=2)
            
    except Exception as e:
        logger.error(f"Error saving analytics: {e}")

def update_preferences_from_feedback(user_id: str, feedback: Dict):
    """Update user preferences based on feedback"""
    try:
        current_preferences = memory_tools.get_user_preferences(user_id)
        
        # Simple preference learning
        liked_meals = feedback.get('liked_meals', [])
        disliked_meals = feedback.get('disliked_meals', [])
        
        # Update cuisine preferences based on liked meals
        if liked_meals:
            if 'preferred_meals' not in current_preferences:
                current_preferences['preferred_meals'] = []
            
            current_preferences['preferred_meals'].extend(liked_meals)
            # Remove duplicates
            current_preferences['preferred_meals'] = list(set(current_preferences['preferred_meals']))
        
        # Save updated preferences
        memory_tools.save_user_preferences(user_id, current_preferences)
        
    except Exception as e:
        logger.error(f"Error updating preferences from feedback: {e}")

# Run the application
if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8000)),
        reload=True
    )
