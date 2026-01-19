"""
Complete Reasoning Engine Integration for Hotel AI Systems
Integration layer that combines rule-based, probabilistic, and temporal reasoning
"""

import asyncio
import logging
import time
from typing import Dict, List, Any, Optional, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
import uuid
import json
from datetime import datetime, timedelta

from .reasoner_interface import (
    ReasoningInterface, ReasoningStrategy, InferenceType, ReasoningMode,
    Fact, Rule, Goal, InferenceResult, Explanation, ConflictResolution
)
from .rule_engine import ForwardChainingEngine
from .hotel_rules import HotelReasoningRules
from .probabilistic_engine import ProbabilisticEngine
from .temporal_engine import TemporalEngine
from .langsmith_integration import get_langsmith_integration

logger = logging.getLogger(__name__)

class StrategyConflictResolution(Enum):
    """Conflict resolution strategies for multiple reasoning strategies"""
    USE_FIRST = "use_first"
    USE_BEST_CONFIDENCE = "use_best_confidence"
    COMBINE_WEIGHTS = "combine_weights"
    CONFLICT_RESOLUTION_RULE = "conflict_resolution_rule"

@dataclass
class ReasoningResult:
    """Complete reasoning result from multi-strategy engine"""
    success: bool
    strategy_results: Dict[str, Any]
    final_conclusions: List[Fact]
    confidence: float
    explanation: Optional[str] = None
    processing_time_ms: int = 0
    strategy_used: str = ReasoningStrategy.RULE_BASED.value
    conflicts_detected: List[Tuple[Fact, Fact]] = field(default_factory=list)
    conflicts_resolved: List[Fact] = field(default_factory=list)

@dataclass
class ReasoningEngineConfig:
    """Configuration for the complete reasoning engine"""
    max_strategies: int = 3
    default_conflict_resolution: StrategyConflictResolution = StrategyConflictResolution.USE_BEST_CONFIDENCE
    strategy_weights: Dict[ReasoningStrategy, float] = field(default_factory=lambda: {
        ReasoningStrategy.RULE_BASED: 0.4,
        ReasoningStrategy.PROBABILISTIC: 0.3,
        ReasoningStrategy.TEMPORAL: 0.2,
        ReasoningStrategy.HYBRID: 0.1
    })
    enable_langsmith_tracing: bool = True
    enable_learning: bool = False
    learning_rate: float = 0.01
    performance_tracking: bool = True

class CompleteReasoningEngine:
    """Complete reasoning engine with multi-strategy coordination"""
    
    def __init__(self, config: ReasoningEngineConfig = None):
        self.config = config or ReasoningEngineConfig()
        
        # Initialize individual reasoning engines
        self.rule_engine = ForwardChainingEngine()
        self.probabilistic_engine = ProbabilisticEngine()
        self.temporal_engine = TemporalEngine()
        
        # Hotel-specific rules
        self.hotel_rules = HotelReasoningRules(self.rule_engine)
        
        # Strategy coordination
        self.active_strategies = set()
        self.strategy_results = {}
        self.conflict_resolver = ConflictResolution()
        
        # Performance tracking
        self.performance_metrics = {
            "total_inferences": 0,
            "successful_inferences": 0,
            "average_confidence": 1.0,
            "average_time_ms": 0.0,
            "strategy_usage": {},
            "conflicts_detected": 0,
            "conflicts_resolved": 0
        }
        
        # Learning system
        self.learning_data = {}
        self.strategy_performance_history = {}
        
        # LangSmith integration
        self.langsmith_integration = get_langsmith_integration()
        
        # State
        self.is_initialized = False
        self.current_inference_id = None
        
        logger.info("CompleteReasoningEngine initialized")
    
    async def initialize(self, config: ReasoningEngineConfig = None) -> bool:
        """Initialize the complete reasoning engine"""
        try:
            if config:
                self.config = config
            
            # Initialize individual engines
            engines = [
                (self.rule_engine, ReasoningStrategy.RULE_BASED),
                (self.probabilistic_engine, ReasoningStrategy.PROBABILISTIC),
                (self.temporal_engine, ReasoningStrategy.TEMPORAL)
            ]
            
            for engine, strategy in engines:
                engine.config = self._get_strategy_config(strategy)
                success = await engine.initialize()
                if not success:
                    logger.error(f"Failed to initialize {strategy.value} engine")
                    return False
                self.active_strategies.add(strategy)
                logger.info(f"Initialized {strategy.value} reasoning engine")
            
            # Initialize hotel rules
            success = await self.hotel_rules.initialize_rules()
            if not success:
                logger.error("Failed to initialize hotel reasoning rules")
                return False
            
            # Initialize learning system if enabled
            if self.config.enable_learning:
                await self._initialize_learning_system()
            
            self.is_initialized = True
            logger.info("CompleteReasoningEngine initialized successfully")
            
            # Trace initialization
            if self.langsmith_integration:
                async with self.langsmith_integration.create_virtualization_trace(
                    "reasoning_engine_initialization",
                    {
                        "strategies": [s.value for s in self.active_strategies],
                        "config": {
                            "max_strategies": self.config.max_strategies,
                            "conflict_resolution": self.config.default_conflict_resolution.value,
                            "learning_enabled": self.config.enable_learning
                        }
                    }
                ) as trace:
                    if trace:
                        trace.add_outputs({"initialization_success": True})
                        trace.add_metadata({"engines_initialized": len(self.active_strategies)})
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize CompleteReasoningEngine: {e}")
            return False
    
    async def infer(self, goal: Goal, facts: List[Fact] = None, 
                 strategies: List[ReasoningStrategy] = None,
                 mode: ReasoningMode = ReasoningMode.CONTEXTUAL) -> ReasoningResult:
        """Perform comprehensive inference using multiple reasoning strategies"""
        if not self.is_initialized:
            raise RuntimeError("Reasoning engine not initialized")
        
        start_time = time.time()
        self.current_inference_id = str(uuid.uuid4())
        
        # Use provided strategies or default active strategies
        selected_strategies = strategies or list(self.active_strategies)
        working_facts = facts or []
        
        logger.info(f"Starting inference {self.current_inference_id}: {goal.description}")
        logger.debug(f"Using strategies: {[s.value for s in selected_strategies]}")
        
        # Trace inference start
        if self.langsmith_integration:
            async with self.langsmith_integration.create_virtualization_trace(
                "multi_strategy_inference",
                {
                    "inference_id": self.current_inference_id,
                    "goal": goal.description,
                    "strategies": [s.value for s in selected_strategies],
                    "mode": mode.value,
                    "facts_count": len(working_facts)
                }
            ) as trace:
                if trace:
                    trace.add_metadata({"start_time": time.time()})
        
        try:
            # Run inference with each strategy
            strategy_results = {}
            all_conclusions = []
            all_conflicts = []
            
            for strategy in selected_strategies:
                strategy_start = time.time()
                
                try:
                    result = await self._run_strategy_inference(strategy, goal, working_facts, mode)
                    strategy_results[strategy.value] = result
                    all_conclusions.extend(result.conclusions)
                    
                    strategy_time = time.time() - strategy_start
                    
                    if self.langsmith_integration:
                        await self.langsmith_integration.record_metric(
                            f"strategy_inference_time_{strategy.value}",
                            strategy_time * 1000,
                            {"strategy": strategy.value, "success": str(result.success)}
                        )
                    
                    logger.info(f"{strategy.value} strategy: {len(result.conclusions)} conclusions, confidence: {result.confidence}")
                    
                except Exception as e:
                    logger.error(f"Error in {strategy.value} strategy: {e}")
                    strategy_results[strategy.value] = InferenceResult(
                        success=False, conclusions=[], reasoning_path=[f"Error: {str(e)}"],
                        confidence=0.0, strategy_used=strategy
                    )
                
                all_conflicts.extend(result.conflicts_detected if hasattr(result, 'conflicts_detected') else [])
            
            # Detect and resolve conflicts
            resolved_facts = []
            if all_conflicts:
                conflicts = all_conflicts
                logger.warning(f"Detected {len(conflicts)} conflicts")
                
                if self.langsmith_integration:
                    await self.langsmith_integration.record_metric(
                        "conflicts_detected",
                        len(conflicts),
                        {"inference_id": self.current_inference_id}
                    )
                
                try:
                    resolved_facts = await self.conflict_resolver.resolve_conflicts(conflicts)
                    logger.info(f"Resolved {len(resolved_facts)} conflicts")
                    
                    if self.langsmith_integration:
                        await self.langsmith_integration.record_metric(
                            "conflicts_resolved",
                            len(resolved_facts),
                            {"resolution_method": "confidence_based"}
                        )
                        
                except Exception as e:
                    logger.error(f"Error resolving conflicts: {e}")
            
            # Combine results using conflict resolution strategy
            final_conclusions = await self._combine_strategy_results(
                strategy_results, selected_strategies, goal, working_facts
            )
            
            # Add resolved facts to conclusions
            final_conclusions.extend(resolved_facts)
            
            # Calculate overall confidence
            overall_confidence = self._calculate_overall_confidence(
                strategy_results, selected_strategies
            )
            
            processing_time = time.time() - start_time
            
            # Update performance metrics
            self._update_performance_metrics(
                True, processing_time, overall_confidence, selected_strategies
            )
            
            # Create comprehensive explanation
            explanation = await self._create_comprehensive_explanation(
                strategy_results, final_conclusions, conflicts, resolved_facts
            )
            
            # Learning update
            if self.config.enable_learning:
                await self._update_learning_data(
                    goal, strategy_results, overall_confidence, processing_time
                )
            
            result = ReasoningResult(
                success=True,
                strategy_results=strategy_results,
                final_conclusions=final_conclusions,
                confidence=overall_confidence,
                explanation=explanation,
                processing_time_ms=int(processing_time * 1000),
                strategy_used=selected_strategies[0].value if selected_strategies else "none",
                conflicts_detected=all_conflicts,
                conflicts_resolved=resolved_facts
            )
            
            # Trace completion
            if self.langsmith_integration:
                await self.langsmith_integration.record_metric(
                    "inference_completed",
                    overall_confidence,
                    {
                        "inference_id": self.current_inference_id,
                        "strategies_used": [s.value for s in selected_strategies],
                        "conclusions_count": len(final_conclusions),
                        "conflicts_count": len(all_conflicts),
                        "resolution_success": len(resolved_facts) > 0
                    }
                )
            
            logger.info(f"Inference {self.current_inference_id} completed in {processing_time:.2f}s")
            return result
            
        except Exception as e:
            logger.error(f"Error during inference {self.current_inference_id}: {e}")
            return ReasoningResult(
                success=False, conclusions=[], reasoning_path=[f"Error: {str(e)}"],
                confidence=0.0, processing_time_ms=0
            )
    
    async def _run_strategy_inference(self, strategy: ReasoningStrategy, goal: Goal, 
                                     facts: List[Fact], mode: ReasoningMode) -> InferenceResult:
        """Run inference with a specific strategy"""
        if strategy == ReasoningStrategy.RULE_BASED:
            return await self.rule_engine.infer(goal, facts)
        elif strategy == ReasoningStrategy.PROBABILISTIC:
            return await self.probabilistic_engine.infer(goal, facts)
        elif strategy == ReasoningStrategy.TEMPORAL:
            return await self.temporal_engine.infer(goal, facts)
        elif strategy == ReasoningStrategy.HYBRID:
            return await self._run_hybrid_inference(goal, facts, mode)
        else:
            raise ValueError(f"Unsupported strategy: {strategy}")
    
    async def _run_hybrid_inference(self, goal: Goal, facts: List[Fact], 
                                   mode: ReasoningMode) -> InferenceResult:
        """Run hybrid inference combining multiple strategies"""
        # Start with rule-based for structure
        rule_result = await self.rule_engine.infer(goal, facts)
        
        # Enhance with probabilistic reasoning
        if rule_result.success:
            for conclusion in rule_result.conclusions:
                # Use probabilistic engine to assess confidence
                prob_confidence = await self.probabilistic_engine.get_confidence(conclusion.id)
                conclusion.confidence = min(conclusion.confidence, prob_confidence)
        
        # Add temporal reasoning if relevant
        if mode == ReasoningMode.TEMPORAL:
            temporal_result = await self.temporal_engine.infer(goal, facts)
            if temporal_result.success:
                # Combine temporal insights with rule results
                for conclusion in rule_result.conclusions:
                    temporal_insights = await self.temporal_engine.get_temporal_constraints(conclusion)
                    if temporal_insights:
                        conclusion.context = conclusion.context or {}
                        conclusion.context.update(temporal_insights)
        
        return rule_result
    
    async def _combine_strategy_results(self, strategy_results: Dict[str, InferenceResult],
                                       selected_strategies: List[ReasoningStrategy],
                                       goal: Goal, facts: List[Fact]) -> List[Fact]:
        """Combine results from multiple reasoning strategies"""
        resolution_method = self.config.default_conflict_resolution
        
        if resolution_method == StrategyConflictResolution.USE_FIRST:
            # Return results from first successful strategy
            for strategy in selected_strategies:
                if strategy.value in strategy_results and strategy_results[strategy.value].success:
                    return strategy_results[strategy.value].conclusions
            return []
        
        elif resolution_method == StrategyConflictResolution.USE_BEST_CONFIDENCE:
            # Return conclusions from strategy with highest confidence
            best_confidence = 0.0
            best_conclusions = []
            
            for strategy in selected_strategies:
                if strategy.value in strategy_results:
                    result = strategy_results[strategy.value]
                    if result.success and result.confidence > best_confidence:
                        best_confidence = result.confidence
                        best_conclusions = result.conclusions
            
            return best_conclusions
        
        elif resolution_method == StrategyConflictResolution.COMBINE_WEIGHTS:
            # Weighted combination of all successful strategies
            combined_conclusions = []
            conclusion_weights = {}
            
            for strategy in selected_strategies:
                weight = self.config.strategy_weights.get(strategy, 0.0)
                if weight > 0 and strategy.value in strategy_results:
                    result = strategy_results[strategy.value]
                    if result.success:
                        for conclusion in result.conclusions:
                            conclusion_id = conclusion.id
                            if conclusion_id not in conclusion_weights:
                                conclusion_weights[conclusion_id] = 0
                            conclusion_weights[conclusion_id] += weight * result.confidence
            
            # Apply threshold for weighted combinations
            for conclusion_id, weight in conclusion_weights.items():
                if weight >= 0.3:  # Threshold for inclusion
                    for fact in facts:
                        if fact.id == conclusion_id:
                            combined_conclusions.append(fact)
                            break
            
            return combined_conclusions
        
        return combined_conclusions
    
    def _calculate_overall_confidence(self, strategy_results: Dict[str, InferenceResult],
                                   selected_strategies: List[ReasoningStrategy]) -> float:
        """Calculate overall confidence from multiple strategy results"""
        if not strategy_results:
            return 0.0
        
        confidences = []
        for strategy in selected_strategies:
            if strategy.value in strategy_results:
                result = strategy_results[strategy.value]
                if result.success:
                    confidences.append(result.confidence)
        
        if not confidences:
            return 0.0
        
        return sum(confidences) / len(confidences)
    
    async def _create_comprehensive_explanation(self, strategy_results: Dict[str, InferenceResult],
                                         final_conclusions: List[Fact],
                                         conflicts: List[Tuple[Fact, Fact]],
                                         resolved_facts: List[Fact]) -> str:
        """Create comprehensive explanation of the reasoning process"""
        explanation_parts = [
            f"Multi-Strategy Reasoning Results:",
            f"Conflicts Detected: {len(conflicts)}",
            f"Conflicts Resolved: {len(resolved_facts)}",
            "",
            "Strategy Performance:",
        ]
        
        for strategy, result in strategy_results.items():
            if hasattr(result, 'success') and result.success:
                explanation_parts.append(
                    f"  {strategy}: {len(result.conclusions)} conclusions, confidence: {result.confidence}"
                )
            else:
                explanation_parts.append(
                    f"  {strategy}: Failed - {result.reasoning_path[0] if result.reasoning_path else 'Unknown error'}"
                )
        
        explanation_parts.extend([
            "",
            f"Final Result: {len(final_conclusions)} conclusions",
            f"Processing Time: {time.time()}",
            f"Engine Confidence: Combined"
        ])
        
        return "\n".join(explanation_parts)
    
    def _get_strategy_config(self, strategy: ReasoningStrategy) -> Dict[str, Any]:
        """Get configuration for a specific strategy"""
        base_config = {
            "max_inference_depth": self.config.max_strategies * 10,
            "inference_timeout": 30.0,
            "performance_tracking": self.config.performance_tracking
        }
        
        if strategy == ReasoningStrategy.PROBABILISTIC:
            base_config.update({
                "learning_rate": self.config.learning_rate if self.config.enable_learning else 0.0,
                "confidence_threshold": 0.6,
                "evidence_integration": True
            })
        elif strategy == ReasoningStrategy.TEMPORAL:
            base_config.update({
                "temporal_reasoning": True,
                "time_constraints": True,
                "pattern_recognition": True
            })
        
        return base_config
    
    def _update_performance_metrics(self, success: bool, processing_time: float, 
                                 confidence: float, strategies: List[ReasoningStrategy]):
        """Update performance metrics"""
        self.performance_metrics["total_inferences"] += 1
        if success:
            self.performance_metrics["successful_inferences"] += 1
        
        # Update averages
        total = self.performance_metrics["total_inferences"]
        self.performance_metrics["average_confidence"] = (
            (self.performance_metrics["average_confidence"] * (total - 1) + confidence) / total
        )
        self.performance_metrics["average_time_ms"] = (
            (self.performance_metrics["average_time_ms"] * (total - 1) + processing_time * 1000) / total
        )
        
        # Track strategy usage
        for strategy in strategies:
            if strategy.value not in self.performance_metrics["strategy_usage"]:
                self.performance_metrics["strategy_usage"][strategy.value] = 0
            self.performance_metrics["strategy_usage"][strategy.value] += 1
    
    async def _initialize_learning_system(self):
        """Initialize the learning system"""
        self.learning_data = {
            "strategy_performance": {},
            "goal_patterns": {},
            "confidence_history": [],
            "conflict_patterns": {}
        }
        logger.info("Learning system initialized")
    
    async def _update_learning_data(self, goal: Goal, strategy_results: Dict[str, InferenceResult],
                               overall_confidence: float, processing_time: float):
        """Update learning data from inference results"""
        # Update strategy performance
        for strategy, result in strategy_results.items():
            if hasattr(result, 'success'):
                if strategy.value not in self.learning_data["strategy_performance"]:
                    self.learning_data["strategy_performance"][strategy.value] = []
                
                self.learning_data["strategy_performance"][strategy.value].append({
                    "timestamp": time.time(),
                    "success": result.success,
                    "confidence": result.confidence,
                    "processing_time": result.processing_time_ms
                })
        
        # Update confidence history
        self.learning_data["confidence_history"].append({
            "timestamp": time.time(),
            "confidence": overall_confidence,
            "processing_time": processing_time
        })
        
        # Update goal patterns
        if goal.id not in self.learning_data["goal_patterns"]:
            self.learning_data["goal_patterns"][goal.id] = []
        
        self.learning_data["goal_patterns"][goal.id].append({
            "timestamp": time.time(),
            "strategies_used": list(strategy_results.keys()),
            "success": any(hasattr(r, 'success') and r.success for r in strategy_results.values()),
            "confidence": overall_confidence
        })
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive performance metrics"""
        metrics = self.performance_metrics.copy()
        
        # Add strategy performance analysis
        if self.learning_data:
            metrics["learning_insights"] = {
                "strategy_success_rates": self._calculate_strategy_success_rates(),
                "confidence_trends": self._calculate_confidence_trends(),
                "goal_patterns": len(self.learning_data.get("goal_patterns", {}))
            }
        
        return metrics
    
    def _calculate_strategy_success_rates(self) -> Dict[str, float]:
        """Calculate success rates for each strategy"""
        success_rates = {}
        
        for strategy, performance_list in self.learning_data.get("strategy_performance", {}).items():
            if performance_list:
                successful = sum(1 for p in performance_list if p.get("success", False))
                success_rates[strategy] = successful / len(performance_list)
            else:
                success_rates[strategy] = 0.0
        
        return success_rates
    
    def _calculate_confidence_trends(self) -> List[Dict[str, Any]]:
        """Calculate confidence trends over time"""
        if len(self.learning_data.get("confidence_history", [])) < 2:
            return []
        
        confidence_history = self.learning_data["confidence_history"][-10:]  # Last 10 entries
        
        return [
            {
                "timestamp": entry["timestamp"],
                "confidence": entry["confidence"],
                "trend": "improving" if i > 0 and entry["confidence"] > confidence_history[i-1]["confidence"] else "stable"
            }
            for i, entry in enumerate(confidence_history)
        ]
    
    async def cleanup(self):
        """Cleanup reasoning engine resources"""
        logger.info("Cleaning up CompleteReasoningEngine")
        
        # Cleanup individual engines
        await self.rule_engine.cleanup()
        await self.probabilistic_engine.cleanup()
        await self.temporal_engine.cleanup()
        
        # Clear learning data
        self.learning_data.clear()
        self.strategy_performance_history.clear()
        
        # Reset state
        self.is_initialized = False
        self.current_inference_id = None
        
        logger.info("CompleteReasoningEngine cleanup completed")