# ai-pms-app/workflows/dynamic/rules/core/pattern_matching.py
"""
Simplified pattern matching algorithms for workflow rules
Extracted and streamlined from reasoning engine matching algorithms
"""

import re
import logging
from typing import Any, Dict, List, Union

logger = logging.getLogger(__name__)


class SimplePatternMatcher:
    """Simplified pattern matching for workflow rule conditions"""
    
    @staticmethod
    def exact_match(fact_value: Any, pattern_value: Any) -> bool:
        """Exact value matching"""
        return fact_value == pattern_value
    
    @staticmethod
    def pattern_match(fact_value: str, pattern: str) -> bool:
        """Pattern matching with wildcards"""
        if not isinstance(fact_value, str) or not isinstance(pattern, str):
            return False
        
        # Convert pattern to regex
        regex_pattern = pattern.replace('*', '.*').replace('?', '.')
        try:
            return bool(re.fullmatch(regex_pattern, fact_value, re.IGNORECASE))
        except re.error:
            logger.warning(f"Invalid regex pattern: {regex_pattern}")
            return False
    
    @staticmethod
    def range_match(fact_value: Union[int, float], pattern_range: Dict[str, Union[int, float]]) -> bool:
        """Range matching for numeric values"""
        if not isinstance(fact_value, (int, float)):
            return False
        
        min_val = pattern_range.get('min', float('-inf'))
        max_val = pattern_range.get('max', float('inf'))
        
        return min_val <= fact_value <= max_val
    
    @staticmethod
    def list_contains_match(fact_value: Any, pattern_list: List[Any]) -> bool:
        """Check if fact value is in pattern list"""
        return fact_value in pattern_list
    
    @staticmethod
    def exists_match(fact_value: Any, pattern_value: Any = None) -> bool:
        """Check if fact value exists (non-null/non-empty)"""
        if fact_value is None:
            return False
        if isinstance(fact_value, (str, list, dict)) and len(fact_value) == 0:
            return False
        return True
    
    @staticmethod
    def greater_than_match(fact_value: Union[int, float], pattern_value: Union[int, float]) -> bool:
        """Greater than comparison"""
        if not isinstance(fact_value, (int, float)) or not isinstance(pattern_value, (int, float)):
            return False
        return fact_value > pattern_value
    
    @staticmethod
    def less_than_match(fact_value: Union[int, float], pattern_value: Union[int, float]) -> bool:
        """Less than comparison"""
        if not isinstance(fact_value, (int, float)) or not isinstance(pattern_value, (int, float)):
            return False
        return fact_value < pattern_value
    
    @staticmethod
    def in_range_match(fact_value: Union[int, float], pattern_range: Dict[str, Union[int, float]]) -> bool:
        """Alias for range_match"""
        return SimplePatternMatcher.range_match(fact_value, pattern_range)
    
    @staticmethod
    def boolean_match(fact_value: Any, pattern_value: bool) -> bool:
        """Boolean matching"""
        return bool(fact_value) == pattern_value
    
    @staticmethod
    def evaluate_condition(fact_value: Any, condition: Dict[str, Any]) -> bool:
        """
        Evaluate a single condition against a fact value
        
        Args:
            fact_value: The value from the fact
            condition: Condition dictionary with operator and value
            
        Returns:
            True if condition is satisfied, False otherwise
        """
        if not isinstance(condition, dict):
            return SimplePatternMatcher.exact_match(fact_value, condition)
        
        operator = condition.get('operator', 'equals')
        pattern_value = condition.get('value')
        
        try:
            if operator == 'equals':
                return SimplePatternMatcher.exact_match(fact_value, pattern_value)
            elif operator == 'pattern':
                return SimplePatternMatcher.pattern_match(str(fact_value), str(pattern_value))
            elif operator == 'greater_than':
                return SimplePatternMatcher.greater_than_match(fact_value, pattern_value)
            elif operator == 'less_than':
                return SimplePatternMatcher.less_than_match(fact_value, pattern_value)
            elif operator == 'in_range':
                return SimplePatternMatcher.range_match(fact_value, pattern_value)
            elif operator == 'in_list':
                return SimplePatternMatcher.list_contains_match(fact_value, pattern_value)
            elif operator == 'exists':
                return SimplePatternMatcher.exists_match(fact_value, pattern_value)
            elif operator == 'boolean':
                return SimplePatternMatcher.boolean_match(fact_value, pattern_value)
            else:
                logger.warning(f"Unknown operator: {operator}")
                return False
                
        except Exception as e:
            logger.error(f"Error evaluating condition {operator}: {e}")
            return False
    
    @staticmethod
    def match_fact_to_condition(fact, condition: Dict[str, Any]) -> bool:
        """
        Match a workflow fact to a condition
        
        Args:
            fact: WorkflowFact instance
            condition: Condition dictionary
            
        Returns:
            True if fact matches condition, False otherwise
        """
        # Check predicate match
        if 'predicate' in condition:
            if not SimplePatternMatcher.evaluate_condition(fact.predicate, condition['predicate']):
                return False
        
        # Check subject match
        if 'subject' in condition:
            if not SimplePatternMatcher.evaluate_condition(fact.subject, condition['subject']):
                return False
        
        # Check object match
        if 'object' in condition:
            if not SimplePatternMatcher.evaluate_condition(fact.object, condition['object']):
                return False
        
        # Check confidence threshold
        if 'confidence' in condition:
            confidence_condition = condition['confidence']
            if isinstance(confidence_condition, dict):
                min_confidence = confidence_condition.get('min', 0.0)
                if fact.confidence < min_confidence:
                    return False
            elif isinstance(confidence_condition, (int, float)):
                if fact.confidence < confidence_condition:
                    return False
        
        return True
    
    @staticmethod
    def find_matching_facts(facts: List, condition: Dict[str, Any]) -> List:
        """
        Find all facts that match a condition
        
        Args:
            facts: List of WorkflowFact instances
            condition: Condition to match against
            
        Returns:
            List of matching facts
        """
        matching_facts = []
        
        for fact in facts:
            if SimplePatternMatcher.match_fact_to_condition(fact, condition):
                matching_facts.append(fact)
        
        return matching_facts
    
    @staticmethod
    def evaluate_all_conditions(facts: List, conditions: List[Dict[str, Any]], 
                               require_all: bool = True) -> bool:
        """
        Evaluate multiple conditions against available facts
        
        Args:
            facts: List of available WorkflowFact instances
            conditions: List of condition dictionaries
            require_all: If True, all conditions must be met; if False, at least one must be met
            
        Returns:
            True if conditions are satisfied according to require_all parameter
        """
        if not conditions:
            return True
        
        condition_results = []
        
        for condition in conditions:
            matching_facts = SimplePatternMatcher.find_matching_facts(facts, condition)
            condition_met = len(matching_facts) > 0
            condition_results.append(condition_met)
        
        if require_all:
            return all(condition_results)
        else:
            return any(condition_results)


# Utility functions for common pattern matching scenarios
def match_staff_capability(facts: List, required_skill: str, min_proficiency: float = 0.7) -> List:
    """Find staff with required skill and proficiency"""
    condition = {
        'predicate': {'operator': 'equals', 'value': 'has_capability'},
        'object': {
            'operator': 'and',
            'conditions': [
                {'skill_type': {'operator': 'equals', 'value': required_skill}},
                {'proficiency': {'operator': 'greater_than', 'value': min_proficiency}}
            ]
        }
    }
    return SimplePatternMatcher.find_matching_facts(facts, condition)


def match_guest_loyalty(facts: List, required_tiers: List[str]) -> List:
    """Find guests with loyalty tier in required list"""
    condition = {
        'predicate': {'operator': 'equals', 'value': 'has_loyalty_tier'},
        'object': {'operator': 'in_list', 'value': required_tiers}
    }
    return SimplePatternMatcher.find_matching_facts(facts, condition)


def match_service_priority(facts: List, min_priority: int) -> List:
    """Find service requests with priority at or above minimum"""
    condition = {
        'predicate': {'operator': 'equals', 'value': 'has_priority'},
        'object': {'operator': 'greater_than', 'value': min_priority}
    }
    return SimplePatternMatcher.find_matching_facts(facts, condition)


def match_room_availability(facts: List, room_type: str = None) -> List:
    """Find available rooms, optionally filtered by type"""
    condition = {
        'predicate': {'operator': 'equals', 'value': 'is_available'},
        'subject': {'operator': 'pattern', 'value': 'room_*'}
    }
    
    if room_type:
        condition['object'] = {'operator': 'equals', 'value': room_type}
    
    return SimplePatternMatcher.find_matching_facts(facts, condition)