"""
🛠️ Gemini AI Tools - Custom tools for AI-powered features
Integration with Google's Gemini API
"""

import google.generativeai as genai
import os
import logging
from typing import Dict, List
import json

logger = logging.getLogger("GeminiTools")

class AdvancedGeminiTools:
    """Advanced tools using Gemini AI for meal planning"""
    
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        self.model = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize Gemini model"""
        if self.api_key:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel('gemini-pro')
                logger.info("Gemini model initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini: {e}")
                self.model = None
        else:
            logger.warning("No Gemini API key found. Using fallback mode.")
    
    def generate_recipe_suggestions(self, ingredients: List[str], diet_type: str, 
                                  calorie_range: tuple) -> List[Dict]:
        """Generate recipe suggestions based on available ingredients"""
        if not self.model:
            return self._fallback_recipe_suggestions(ingredients, diet_type)
        
        try:
            prompt = f"""
            Suggest 3 creative recipes using these ingredients: {', '.join(ingredients)}
            Diet type: {diet_type}
            Calorie range: {calorie_range[0]}-{calorie_range[1]} calories per serving
            
            For each recipe provide:
            - Name
            - Ingredients with quantities
            - Preparation steps
            - Estimated calories, protein, carbs, fat
            - Preparation time
            
            Format as JSON list with those keys.
            """
            
            response = self.model.generate_content(prompt)
            return self._parse_recipe_suggestions(response.text)
            
        except Exception as e:
            logger.error(f"Recipe generation failed: {e}")
            return self._fallback_recipe_suggestions(ingredients, diet_type)
    
    def _parse_recipe_suggestions(self, response: str) -> List[Dict]:
        """Parse AI recipe suggestions"""
        try:
            start = response.find('[')
            end = response.rfind(']') + 1
            if start != -1 and end != 0:
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return self._fallback_recipe_suggestions([], "vegetarian")
    
    def _fallback_recipe_suggestions(self, ingredients: List[str], diet_type: str) -> List[Dict]:
        """Fallback recipe suggestions when AI is unavailable"""
        return [
            {
                "name": f"Quick {diet_type} Stir Fry",
                "ingredients": {ing: "100g" for ing in ingredients[:3]} if ingredients else {"vegetables": "200g", "tofu": "150g"},
                "steps": ["Chop ingredients", "Stir fry with oil", "Add spices and serve"],
                "calories": 350,
                "protein": 20,
                "carbs": 30,
                "fat": 12,
                "prep_time": 15
            }
        ]
    
    def analyze_food_image(self, image_path: str) -> Dict:
        """Analyze food image for nutrition estimation (placeholder)"""
        # Note: This would require Gemini Vision in production
        logger.info(f"Food image analysis requested for: {image_path}")
        return {
            "estimated_calories": 400,
            "estimated_protein": 25,
            "identified_foods": ["rice", "vegetables", "curry"],
            "confidence": 0.85
        }
    
    def generate_meal_optimization(self, current_plan: Dict, user_feedback: str) -> Dict:
        """Optimize meal plan based on user feedback using AI"""
        if not self.model:
            return current_plan
        
        try:
            prompt = f"""
            Optimize this meal plan based on user feedback: "{user_feedback}"
            
            Current plan: {json.dumps(current_plan, indent=2)}
            
            Provide optimized version with:
            - Improved variety
            - Better nutrition balance  
            - Consider user preferences
            - Keep similar preparation time
            
            Return only the optimized JSON plan.
            """
            
            response = self.model.generate_content(prompt)
            return self._parse_optimized_plan(response.text)
            
        except Exception as e:
            logger.error(f"Meal optimization failed: {e}")
            return current_plan
    
    def _parse_optimized_plan(self, response: str) -> Dict:
        """Parse optimized meal plan from AI response"""
        try:
            start = response.find('{')
            end = response.rfind('}') + 1
            if start != -1 and end != 0:
                json_str = response[start:end]
                return json.loads(json_str)
        except:
            pass
        
        return {}  # Return empty on failure