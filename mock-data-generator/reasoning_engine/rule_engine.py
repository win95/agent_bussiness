"""
Rule-Based Reasoning Engine for Hotel AI Systems
Forward chaining rule engine using RETE algorithm for efficient inference
"""

import logging
import time
import uuid
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from collections import defaultdict, deque
from enum import Enum
import asyncio
import re

from .reasoner_interface import (
    ReasoningInterface, ReasoningStrategy, InferenceType, ReasoningMode,
    Fact, Rule, Goal, InferenceResult, Explanation, ConflictResolution
)

logger = logging.getLogger(__name__)

class InferenceNetwork:
    """RETE network for efficient rule matching"""
    
    def __init__(self):
        self.alpha_memory: List[Dict[str, Any]] = []  # Working memory
        self.beta_memory: List[Dict[str, Any]] = []   # Pattern memory
        self.production_memory: List[Dict[str, Any]] = []  # Rule memory
        self.agenda: deque = deque()  # Conflict resolution agenda
        self.activation_network: Dict[str, List[str]] = defaultdict(list)  # Links between productions

class ReteNode:
    """Node in RETE network"""
    
    def __init__(self, node_type: str, pattern: Dict[str, Any]):
        self.node_type = node_type  # alpha, beta, or production
        self.pattern = pattern
        self.children: List['ReteNode'] = []
        self.parents: List['ReteNode'] = []
        self.memory: List[Dict[str, Any]] = []
        self.activation_count = 0
        self.last_activation = time.time()

class MatchingAlgorithm:
    """Pattern matching algorithms for rule conditions"""
    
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
        return bool(re.fullmatch(regex_pattern, fact_value, re.IGNORECASE))
    
    @staticmethod
    def range_match(fact_value: float, pattern_range: Dict[str, float]) -> bool:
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

class ForwardChainingEngine(ReasoningInterface):
    """Forward chaining rule engine using RETE algorithm"""
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__("ForwardChainingEngine", ReasoningStrategy.RULE_BASED)
        self.config = config or {}
        self.rete_network = InferenceNetwork()
        self.rules: Dict[str, Rule] = {}
        self.facts: Dict[str, Fact] = {}
        self.inference_history: List[InferenceResult] = []
        self.current_inference_id = None
        self.explanation_cache: Dict[str, Explanation] = {}
        
        # Engine state
        self.is_running = False
        self.max_inference_depth = self.config.get('max_inference_depth', 100)
        self.inference_timeout = self.config.get('inference_timeout', 30.0)
        
        # Performance tracking
        self.facts_matched = 0
        self.rules_fired = 0
        self.inference_time = 0.0
        
        # Conflict resolution
        self.conflict_resolver = ConflictResolution()
        
        logger.info("ForwardChainingEngine initialized")
    
    async def initialize(self) -> bool:
        """Initialize the rule engine"""
        try:
            self.rete_network = InferenceNetwork()
            self.is_running = True
            logger.info("ForwardChainingEngine initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize ForwardChainingEngine: {e}")
            return False
    
    async def add_fact(self, fact: Fact) -> bool:
        """Add a fact to the working memory"""
        try:
            self.facts[fact.id] = fact
            self.facts_matched += 1
            
            # Add to RETE alpha memory
            fact_dict = {
                'id': fact.id,
                'predicate': fact.predicate,
                'subject': fact.subject,
                'object': fact.object,
                'confidence': fact.confidence,
                'timestamp': fact.timestamp
            }
            self.rete_network.alpha_memory.append(fact_dict)
            
            logger.debug(f"Added fact: {fact.id} - {fact.predicate}({fact.subject}, {fact.object})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add fact {fact.id}: {e}")
            return False
    
    async def remove_fact(self, fact_id: str) -> bool:
        """Remove a fact from working memory"""
        try:
            if fact_id in self.facts:
                del self.facts[fact_id]
                
                # Remove from RETE alpha memory
                self.rete_network.alpha_memory = [
                    f for f in self.rete_network.alpha_memory 
                    if f.get('id') != fact_id
                ]
                
                logger.debug(f"Removed fact: {fact_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Failed to remove fact {fact_id}: {e}")
            return False
    
    async def add_rule(self, rule: Rule) -> bool:
        """Add a rule to the production memory"""
        try:
            self.rules[rule.id] = rule
            
            # Convert rule to RETE production
            production = {
                'id': rule.id,
                'name': rule.name,
                'conditions': rule.conditions,
                'conclusions': rule.conclusions,
                'priority': rule.priority,
                'confidence': rule.confidence,
                'active': rule.active
            }
            self.rete_network.production_memory.append(production)
            
            logger.debug(f"Added rule: {rule.id} - {rule.name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add rule {rule.id}: {e}")
            return False
    
    async def remove_rule(self, rule_id: str) -> bool:
        """Remove a rule from production memory"""
        try:
            if rule_id in self.rules:
                del self.rules[rule_id]
                
                # Remove from RETE production memory
                self.rete_network.production_memory = [
                    p for p in self.rete_network.production_memory 
                    if p.get('id') != rule_id
                ]
                
                logger.debug(f"Removed rule: {rule_id}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Failed to remove rule {rule_id}: {e}")
            return False
    
    async def infer(self, goal: Goal, facts: List[Fact] = None, 
                 rules: List[Rule] = None) -> InferenceResult:
        """Perform forward chaining inference to achieve goal"""
        start_time = time.time()
        self.current_inference_id = str(uuid.uuid4())
        
        try:
            # Use provided facts/rules or default to working memory
            working_facts = facts or list(self.facts.values())
            working_rules = rules or list(self.rules.values())
            
            if not working_facts or not working_rules:
                return InferenceResult(
                    success=False,
                    conclusions=[],
                    reasoning_path=[],
                    confidence=0.0,
                    explanation="No facts or rules available",
                    strategy_used=ReasoningStrategy.RULE_BASED,
                    inference_time_ms=int((time.time() - start_time) * 1000)
                )
            
            # Filter active rules by goal target
            relevant_rules = self._filter_rules_by_goal(working_rules, goal)
            
            if not relevant_rules:
                return InferenceResult(
                    success=False,
                    conclusions=[],
                    reasoning_path=[f"No relevant rules for goal: {goal.description}"],
                    confidence=0.0,
                    explanation=f"No rules target {goal.target_predicate}",
                    strategy_used=ReasoningStrategy.RULE_BASED,
                    inference_time_ms=int((time.time() - start_time) * 1000)
                )
            
            # Perform forward chaining
            reasoning_path = []
            conclusions = []
            max_confidence = 0.0
            
            # Iterative forward chaining with cycle detection
            visited_rules = set()
            current_facts = set(f.id for f in working_facts)
            
            for iteration in range(self.max_inference_depth):
                new_facts_found = False
                
                # Try each relevant rule
                for rule in sorted(relevant_rules, key=lambda r: r.priority, reverse=True):
                    if rule.id in visited_rules:
                        continue
                    
                    # Check if all conditions are satisfied
                    if self._evaluate_conditions(rule.conditions, working_facts, current_facts):
                        # Rule fires - generate conclusions
                        new_conclusions = self._generate_conclusions(rule, working_facts, goal)
                        conclusions.extend(new_conclusions)
                        
                        # Add new facts from conclusions
                        for conclusion in new_conclusions:
                            if conclusion.id not in current_facts:
                                working_facts.append(conclusion)
                                current_facts.add(conclusion.id)
                                new_facts_found = True
                        
                        reasoning_path.append(f"Fired rule: {rule.name} (Priority: {rule.priority})")
                        visited_rules.add(rule.id)
                        
                        # Update confidence
                        if rule.confidence > max_confidence:
                            max_confidence = rule.confidence
                        
                        rule.times_fired += 1
                        rule.last_fired = time.time()
                        
                        self.rules_fired += 1
                        
                        # Check if goal is achieved
                        if self._check_goal_achievement(goal, conclusions):
                            break
                
                if not new_facts_found:
                    # No new facts - can't continue inference
                    break
                
                # Check if goal is achieved
                if self._check_goal_achievement(goal, conclusions):
                    reasoning_path.append(f"Goal achieved: {goal.description}")
                    break
            
            inference_time = time.time() - start_time
            
            # Create explanation
            explanation = Explanation(
                inference_id=self.current_inference_id,
                steps=reasoning_path,
                rule_applications=[f"Rule: {r.name}" for r in visited_rules],
                fact_chain=[f"Fact: {f.id}" for f in working_facts],
                confidence_progression=[],
                total_time_ms=int(inference_time * 1000)
            )
            
            self.explanation_cache[self.current_inference_id] = explanation
            self.inference_time += inference_time
            
            result = InferenceResult(
                success=self._check_goal_achievement(goal, conclusions),
                conclusions=conclusions,
                reasoning_path=reasoning_path,
                confidence=max_confidence,
                explanation=str(explanation.total_time_ms),
                strategy_used=ReasoningStrategy.RULE_BASED,
                inference_time_ms=int(inference_time * 1000)
            )
            
            self.inference_history.append(result)
            self._update_performance_metrics(True, int(inference_time * 1000), max_confidence)
            
            logger.info(f"Inference completed in {inference_time:.3f}s with {len(conclusions)} conclusions")
            return result
            
        except Exception as e:
            logger.error(f"Error during inference: {e}")
            return InferenceResult(
                success=False,
                conclusions=[],
                reasoning_path=[f"Error: {str(e)}"],
                confidence=0.0,
                explanation=f"Inference failed: {str(e)}",
                strategy_used=ReasoningStrategy.RULE_BASED,
                inference_time_ms=int((time.time() - start_time) * 1000)
            )
    
    async def explain(self, inference_id: str) -> Explanation:
        """Explain how a conclusion was reached"""
        if inference_id in self.explanation_cache:
            return self.explanation_cache[inference_id]
        
        # Try to reconstruct explanation from history
        for result in self.inference_history:
            if hasattr(result, 'inference_id') and result.inference_id == inference_id:
                # Create explanation from result
                return Explanation(
                    inference_id=inference_id,
                    steps=result.reasoning_path,
                    rule_applications=[],
                    fact_chain=[],
                    confidence_progression=[result.confidence],
                    total_time_ms=result.inference_time_ms
                )
        
        return Explanation(
            inference_id=inference_id,
            steps=["No explanation available"],
            rule_applications=[],
            fact_chain=[],
            confidence_progression=[],
            total_time_ms=0
        )
    
    async def get_confidence(self, fact_id: str) -> float:
        """Get confidence level for a fact"""
        if fact_id in self.facts:
            return self.facts[fact_id].confidence
        return 0.0
    
    async def detect_conflicts(self, facts: List[Fact] = None) -> List[Tuple[Fact, Fact]]:
        """Detect conflicting facts in working memory"""
        facts_to_check = facts or list(self.facts.values())
        conflicts = []
        
        # Check for predicate conflicts
        predicate_groups = defaultdict(list)
        for fact in facts_to_check:
            predicate_groups[fact.predicate].append(fact)
        
        for predicate, fact_list in predicate_groups.items():
            if len(fact_list) > 1:
                # Check for contradictory values
                for i, fact1 in enumerate(fact_list):
                    for fact2 in fact_list[i+1:]:
                        if self._are_conflicting_facts(fact1, fact2):
                            conflicts.append((fact1, fact2))
        
        logger.debug(f"Detected {len(conflicts)} fact conflicts")
        return conflicts
    
    async def resolve_conflicts(self, conflicts: List[Tuple[Fact, Fact]]) -> List[Fact]:
        """Resolve conflicting facts using confidence-based resolution"""
        if not conflicts:
            return []
        
        resolved_facts = []
        
        for fact1, fact2 in conflicts:
            # Use conflict resolver based on strategy
            resolved_fact = self.conflict_resolver.confidence_conflict_resolution(fact1, fact2)
            resolved_facts.append(resolved_fact)
            
            # Remove conflicting facts from working memory
            if fact1.id in self.facts:
                await self.remove_fact(fact1.id)
            if fact2.id in self.facts:
                await self.remove_fact(fact2.id)
            
            # Add resolved fact
            await self.add_fact(resolved_fact)
        
        logger.info(f"Resolved {len(conflicts)} conflicts using confidence-based resolution")
        return resolved_facts
    
    def _filter_rules_by_goal(self, rules: List[Rule], goal: Goal) -> List[Rule]:
        """Filter rules that are relevant to achieving the goal"""
        relevant_rules = []
        
        for rule in rules:
            if not rule.active:
                continue
            
            # Check if rule conclusions can help achieve goal
            for conclusion in rule.conclusions:
                if conclusion.get('predicate') == goal.target_predicate:
                    # Check if conclusion matches goal conditions
                    if self._matches_goal_conditions(conclusion, goal.target_conditions):
                        relevant_rules.append(rule)
                        break
        
        logger.debug(f"Found {len(relevant_rules)} relevant rules for goal: {goal.target_predicate}")
        return relevant_rules
    
    def _evaluate_conditions(self, conditions: List[Dict[str, Any]], 
                          working_facts: List[Fact], current_facts: set) -> bool:
        """Evaluate if all rule conditions are satisfied by current facts"""
        matching = MatchingAlgorithm()
        
        for condition in conditions:
            condition_satisfied = False
            
            # Check each condition against available facts
            for fact in working_facts:
                if fact.id not in current_facts:
                    continue  # Fact has been retracted
                
                # Check if fact matches condition pattern
                if self._matches_condition(fact, condition, matching):
                    condition_satisfied = True
                    break
            
            if not condition_satisfied:
                return False  # One condition not met
        
        return True  # All conditions met
    
    def _matches_condition(self, fact: Fact, condition: Dict[str, Any], 
                         matching: MatchingAlgorithm) -> bool:
        """Check if a fact matches a condition pattern"""
        for key, pattern in condition.items():
            fact_value = getattr(fact, key, None)
            if fact_value is None:
                return False
            
            pattern_value = condition[key]
            
            # Different matching strategies based on value type
            if isinstance(pattern_value, dict):
                # Complex pattern with operator
                operator = pattern_value.get('operator', 'equals')
                value = pattern_value.get('value')
                
                if operator == 'equals':
                    if not matching.exact_match(fact_value, value):
                        return False
                elif operator == 'greater_than':
                    if not isinstance(fact_value, (int, float)) or not isinstance(value, (int, float)):
                        return False
                    if not (fact_value > value):
                        return False
                elif operator == 'less_than':
                    if not isinstance(fact_value, (int, float)) or not isinstance(value, (int, float)):
                        return False
                    if not (fact_value < value):
                        return False
                elif operator == 'in_range':
                    if not matching.range_match(fact_value, value):
                        return False
                elif operator == 'contains':
                    if not matching.list_contains_match(fact_value, value):
                        return False
                elif operator == 'pattern':
                    if not matching.pattern_match(str(fact_value), value):
                        return False
            else:
                # Direct value comparison
                if not matching.exact_match(fact_value, pattern_value):
                    return False
        
        return True
    
    def _matches_goal_conditions(self, conclusion: Dict[str, Any], 
                                goal_conditions: Dict[str, Any]) -> bool:
        """Check if rule conclusion matches goal target conditions"""
        if not goal_conditions:
            return True
        
        for key, required_value in goal_conditions.items():
            conclusion_value = conclusion.get(key)
            if conclusion_value != required_value:
                return False
        
        return True
    
    def _generate_conclusions(self, rule: Rule, working_facts: List[Fact], goal: Goal) -> List[Fact]:
        """Generate new facts from rule conclusions"""
        conclusions = []
        
        for conclusion in rule.conclusions:
            # Create conclusion fact
            conclusion_fact = Fact(
                id=str(uuid.uuid4()),
                predicate=conclusion.get('predicate', ''),
                subject=conclusion.get('subject', ''),
                object=conclusion.get('object', ''),
                confidence=rule.confidence,
                source=f"rule:{rule.id}",
                expiration_time=conclusion.get('expiration_time')
            )
            
            conclusions.append(conclusion_fact)
        
        return conclusions
    
    def _check_goal_achievement(self, goal: Goal, conclusions: List[Fact]) -> bool:
        """Check if the goal has been achieved"""
        for fact in conclusions:
            if (fact.predicate == goal.target_predicate and 
                self._matches_goal_conditions({'object': fact.object, 'subject': fact.subject}, 
                                        goal.target_conditions)):
                return True
        return False
    
    def _are_conflicting_facts(self, fact1: Fact, fact2: Fact) -> bool:
        """Check if two facts are conflicting"""
        # Same predicate with contradictory values
        if (fact1.predicate == fact2.predicate and 
            fact1.subject == fact2.subject and
            str(fact1.object).lower() != str(fact2.object).lower()):
            # Check for known contradictions
            contradictions = [
                ('true', 'false'),
                ('active', 'inactive'),
                ('available', 'unavailable'),
                ('yes', 'no')
            ]
            
            obj1_str = str(fact1.object).lower()
            obj2_str = str(fact2.object).lower()
            
            for pair in contradictions:
                if ((obj1_str == pair[0] and obj2_str == pair[1]) or
                    (obj1_str == pair[1] and obj2_str == pair[0])):
                    return True
        
        return False
    
    async def cleanup(self):
        """Cleanup rule engine resources"""
        self.is_running = False
        self.rete_network = None
        self.rules.clear()
        self.facts.clear()
        self.inference_history.clear()
        self.explanation_cache.clear()
        
        logger.info("ForwardChainingEngine cleanup completed")
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance metrics for this reasoning component"""
        metrics = super().get_performance_metrics().copy()
        metrics.update({
            'facts_in_working_memory': len(self.facts),
            'active_rules': len([r for r in self.rules.values() if r.active]),
            'total_rules': len(self.rules),
            'facts_matched': self.facts_matched,
            'rules_fired': self.rules_fired,
            'inference_history_count': len(self.inference_history),
            'average_inference_time': self.inference_time / max(len(self.inference_history), 1)
        })
        return metrics