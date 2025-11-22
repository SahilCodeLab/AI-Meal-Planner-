"""
🤖 Meal Planner Agent - Specialized Agent for meal generation
Part of Multi-Agent System
"""

import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, List
import random

logger = logging.getLogger("MealPlannerAgent")

class MealPlannerSpecialist:
    """Specialized agent for meal planning with memory"""
    
    def __init__(self, memory_bank):
        self.memory_bank = memory_bank
        self.recipe_db = self._load_recipes()
        logger.info("MealPlannerSpecialist initialized")
    
    def _load_recipes(self) -> Dict:
        """Load recipes with enhanced database"""
        try:
            with open('data/recipes.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error("Recipes database not found")
            return {"recipes": {}}
    
    async def generate_personalized_plan(self, user_preferences: Dict, user_id: str) -> Dict:
        """Generate meal plan considering user history and preferences"""
        logger.info(f"Generating personalized plan for user: {user_id}")
        
        # Get user history for variety
        user_history = self._get_user_meal_history(user_id)
        
        diet_type = user_preferences.get('diet_type', 'vegetarian')
        calorie_target = user_preferences.get('calorie_target', 2000)
        allergies = user_preferences.get('allergies', [])
        cuisine_pref = user_preferences.get('cuisine_preference', 'any')
        
        weekly_plan = {}
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        for i, day in enumerate(days):
            daily_plan = await self._generate_daily_plan(
                diet_type, calorie_target, allergies, cuisine_pref, 
                user_history, day_index=i
            )
            weekly_plan[day] = daily_plan
        
        # AI-powered optimization
        optimized_plan = await self._optimize_with_ai(weekly_plan, user_preferences)
        
        logger.info(f"Generated plan with {len(optimized_plan)} days")
        return optimized_plan
    
    async def _generate_daily_plan(self, diet_type: str, calorie_target: int, 
                                 allergies: List[str], cuisine_pref: str,
                                 user_history: List, day_index: int) -> Dict:
        """Generate plan for a single day with variety"""
        
        meals = {}
        total_calories = 0
        
        meal_types = ['breakfast', 'lunch', 'dinner']
        
        for meal_type in meal_types:
            # Filter recipes based on preferences
            available_recipes = self.recipe_db['recipes'].get(meal_type, [])
            
            # Apply filters
            filtered_recipes = [
                r for r in available_recipes 
                if (r['type'] == diet_type or diet_type == "mixed")
                and not any(allergy in str(r.get('ingredients', {})).lower() for allergy in allergies)
            ]
            
            if filtered_recipes:
                # Avoid recent meals for variety
                recent_meals = self._get_recent_meals(user_history, meal_type)
                candidate_recipes = [r for r in filtered_recipes if r['name'] not in recent_meals]
                
                if candidate_recipes:
                    selected_recipe = random.choice(candidate_recipes)
                else:
                    selected_recipe = random.choice(filtered_recipes)
                
                meals[meal_type] = selected_recipe
                total_calories += selected_recipe['calories']
            else:
                # Fallback recipe
                meals[meal_type] = self._create_fallback_meal(meal_type, diet_type)
                total_calories += 300
        
        return {
            'meals': meals,
            'total_calories': total_calories,
            'nutrition_score': self._calculate_nutrition_score(meals),
            'variety_score': self._calculate_variety_score(meals, user_history)
        }
    
    def _get_user_meal_history(self, user_id: str) -> List:
        """Get user's meal history from memory"""
        try:
            with open('memory/meal_history.json', 'r') as f:
                history = json.load(f)
            return [h for h in history if h.get('user_id') == user_id]
        except:
            return []
    
    def _get_recent_meals(self, user_history: List, meal_type: str) -> List[str]:
        """Get recent meal names to avoid repetition"""
        recent_meals = []
        for entry in user_history[-5:]:  # Last 5 entries
            meal_plan = entry.get('meal_plan', {})
            for day_meals in meal_plan.values():
                if meal_type in day_meals.get('meals', {}):
                    recent_meals.append(day_meals['meals'][meal_type]['name'])
        return recent_meals
    
    def _create_fallback_meal(self, meal_type: str, diet_type: str) -> Dict:
        """Create fallback meal when no recipes match"""
        return {
            "name": f"Custom {meal_type.title()}",
            "ingredients": {"basic_food": 100, "vegetables": 50},
            "calories": 300,
            "protein": 15,
            "carbs": 40,
            "fat": 8,
            "prep_time": 15,
            "type": diet_type
        }
    
    def _calculate_nutrition_score(self, meals: Dict) -> float:
        """Calculate nutrition balance score"""
        total_protein = sum(meal.get('protein', 0) for meal in meals.values())
        total_carbs = sum(meal.get('carbs', 0) for meal in meals.values())
        total_fat = sum(meal.get('fat', 0) for meal in meals.values())
        
        # Simple balance scoring
        protein_ratio = total_protein / (total_protein + total_carbs + total_fat) if (total_protein + total_carbs + total_fat) > 0 else 0.33
        return min(10.0, abs(protein_ratio - 0.3) * 100)  # Target 30% protein
    
    def _calculate_variety_score(self, meals: Dict, user_history: List) -> float:
        """Calculate meal variety score"""
        current_meals = [meal['name'] for meal in meals.values()]
        recent_meals = []
        
        for entry in user_history[-3:]:
            for day_meals in entry.get('meal_plan', {}).values():
                recent_meals.extend([m['name'] for m in day_meals.get('meals', {}).values()])
        
        # Score based on how many new meals
        new_meals = set(current_meals) - set(recent_meals)
        variety_score = len(new_meals) / len(current_meals) * 10 if current_meals else 5.0
        
        return min(10.0, variety_score)
    
    async def _optimize_with_ai(self, weekly_plan: Dict, user_preferences: Dict) -> Dict:
        """AI-powered optimization of meal plan"""
        # This would integrate with Gemini AI for optimization
        # For now, implement basic optimization
        
        total_weekly_calories = sum(day['total_calories'] for day in weekly_plan.values())
        target_weekly_calories = user_preferences.get('calorie_target', 2000) * 7
        
        # Simple calorie adjustment
        if total_weekly_calories > 0:
            adjustment_factor = target_weekly_calories / total_weekly_calories
            
            for day, day_plan in weekly_plan.items():
                for meal_type, recipe in day_plan['meals'].items():
                    recipe['calories'] = int(recipe['calories'] * adjustment_factor)
                    recipe['protein'] = int(recipe['protein'] * adjustment_factor)
                    recipe['carbs'] = int(recipe['carbs'] * adjustment_factor)
                    recipe['fat'] = int(recipe['fat'] * adjustment_factor)
                
                day_plan['total_calories'] = int(day_plan['total_calories'] * adjustment_factor)
        
        return weekly_plan