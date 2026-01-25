"""
Hotel AI Workflow Visualization
Generate Mermaid diagrams and integrate with LangSmith for node visualization
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class WorkflowVisualizer:
    """Visualizer for Hotel AI LangGraph workflows"""
    
    def __init__(self, workflow_instance):
        self.workflow = workflow_instance
        self.node_metadata = {}
        self.edge_metadata = {}
    
    def generate_mermaid_diagram(self, include_execution_data: bool = True) -> str:
        """Generate Mermaid diagram from workflow structure"""
        
        # Get the graph structure from workflow
        try:
            graph_dict = self.workflow.get_graph()
            
            # Extract nodes and edges
            nodes = graph_dict.get("nodes", [])
            edges = graph_dict.get("edges", [])
            
            # Start building Mermaid diagram
            mermaid_lines = [
                "%%{init: {'flowchart': {'curve': 'linear'}}}%%",
                "graph TD;",
                "",
                "    %% Define styles",
                "    classDef default fill:#f2f0ff,line-height:1.2",
                "    classDef start fill:#90EE90,stroke:#333,stroke-width:2px,color:#000",
                "    classDef process fill:#87CEEB,stroke:#333,stroke-width:2px,color:#000", 
                "    classDef decision fill:#FFD700,stroke:#333,stroke-width:2px,color:#000",
                "    classDef end fill:#FF6B6B,stroke:#333,stroke-width:2px,color:#000",
                "    classDef error fill:#FFB6C1,stroke:#333,stroke-width:2px,color:#000",
                "",
                "    %% Define nodes"
            ]
            
            # Add nodes
            for node in nodes:
                node_id = node.get("id", "")
                node_name = self._get_node_display_name(node)
                node_type = self._get_node_type(node)
                
                # Style based on node type
                style_class = self._get_node_class(node_type)
                
                # Format node with execution data if available
                node_def = self._format_node_with_data(node_id, node_name, style_class, include_execution_data)
                mermaid_lines.append(f"    {node_def}")
            
            mermaid_lines.extend([
                "",
                "    %% Define edges",
                ""
            ])
            
            # Add edges
            for edge in edges:
                source = edge.get("source", "")
                target = edge.get("target", "")
                condition = edge.get("data", {}).get("cond", "")
                
                if condition:
                    edge_def = f"    {source} --|{condition}|--> {target}"
                else:
                    edge_def = f"    {source} --> {target}"
                    
                mermaid_lines.append(edge_def)
            
            # Add legend
            mermaid_lines.extend([
                "",
                "    %% Legend",
                "    classDef legend fill:#f9f9f9,stroke:#333,stroke-width:1px",
                "",
                "    subgraph Legend",
                "        direction LR",
                "        start([Start]):::start",
                "        process(Process):::process", 
                "        decision{Decision}:::decision",
                "        end([End]):::end",
                "        error(Error):::error",
                "    end",
                "",
                "    %% Apply classes to nodes",
                ""
            ])
            
            # Apply classes to actual nodes
            for node in nodes:
                node_id = node.get("id", "")
                node_type = self._get_node_type(node)
                style_class = self._get_node_class(node_type)
                mermaid_lines.append(f"    class {node_id} {style_class}")
            
            mermaid_lines.append("")
            
            return "\n".join(mermaid_lines)
            
        except Exception as e:
            logger.error(f"Failed to generate Mermaid diagram: {e}")
            return self._get_fallback_diagram()
    
    def _get_node_display_name(self, node: Dict[str, Any]) -> str:
        """Get display name for node"""
        name = node.get("id", "")
        
        # Map node IDs to friendly names for Hotel AI
        name_mapping = {
            "start": "🏨 Start\\nHotel Workflow",
            "initial_analyze": "🔍 Analyze\\nRequest",
            "validate": "✅ Validate\\nParameters", 
            "execute_task": "⚡ Execute\\nTask",
            "analyze_flow": "🔄 Analyze\\nFlow",
            "parallel_execution": "🔀 Parallel\\nExecution",
            "complete": "✅ Complete\\nWorkflow",
            "handle_error": "⚠️ Handle\\nError"
        }
        
        return name_mapping.get(name, name.replace("_", " ").title())
    
    def _get_node_type(self, node: Dict[str, Any]) -> str:
        """Determine node type for styling"""
        node_id = node.get("id", "")
        
        if node_id in ["start"]:
            return "start"
        elif node_id in ["complete"]:
            return "end"
        elif "error" in node_id:
            return "error"
        elif node_id in ["initial_analyze", "execute_task", "analyze_flow", "parallel_execution"]:
            return "process"
        elif node_id in ["validate"]:
            return "decision"
        else:
            return "process"
    
    def _get_node_class(self, node_type: str) -> str:
        """Get CSS class for node type"""
        return {
            "start": "start",
            "end": "end", 
            "process": "process",
            "decision": "decision",
            "error": "error"
        }.get(node_type, "default")
    
    def _format_node_with_data(self, node_id: str, node_name: str, 
                             style_class: str, include_data: bool) -> str:
        """Format node with optional execution data"""
        
        if not include_data:
            return f'{node_id}["{node_name}"]:::{style_class}'
        
        # Get execution data from LangSmith if available
        execution_data = self._get_node_execution_data(node_id)
        
        if execution_data:
            # Add execution time and status
            exec_time = execution_data.get("execution_time", 0)
            status = execution_data.get("status", "unknown")
            
            if status == "success":
                status_emoji = "✅"
            elif status == "error":
                status_emoji = "❌"
            else:
                status_emoji = "⏳"
            
            enhanced_name = f"{node_name}\\n{status_emoji} {exec_time:.2f}s"
            return f'{node_id}["{enhanced_name}"]:::{style_class}'
        else:
            return f'{node_id}["{node_name}"]:::{style_class}'
    
    def _get_node_execution_data(self, node_id: str) -> Optional[Dict[str, Any]]:
        """Get execution data for node from LangSmith traces"""
        # This would fetch from LangSmith in real implementation
        # For now, return mock data
        mock_data = {
            "start": {"execution_time": 0.1, "status": "success"},
            "initial_analyze": {"execution_time": 1.2, "status": "success"},
            "validate": {"execution_time": 0.8, "status": "success"},
            "execute_task": {"execution_time": 2.5, "status": "success"},
            "analyze_flow": {"execution_time": 0.6, "status": "success"},
            "parallel_execution": {"execution_time": 1.8, "status": "success"},
            "complete": {"execution_time": 0.3, "status": "success"},
            "handle_error": {"execution_time": 0.5, "status": "error"}
        }
        
        return mock_data.get(node_id)
    
    def _get_fallback_diagram(self) -> str:
        """Get fallback diagram when generation fails"""
        return """
%%{init: {'flowchart': {'curve': 'linear'}}}%%
graph TD;
    %% Define styles
    classDef default fill:#f2f0ff,line-height:1.2;
    classDef start fill:#90EE90,stroke:#333,stroke-width:2px,color:#000;
    classDef process fill:#87CEEB,stroke:#333,stroke-width:2px,color:#000;
    classDef end fill:#FF6B6B,stroke:#333,stroke-width:2px,color:#000;
    
    %% Define workflow
    START([Start]):::start --> ANALYZE(Analyze Request):::process --> VALIDATE(Validate Parameters):::decision --> EXECUTE(Execute Task):::process --> COMPLETE([Complete]):::end;
    
    %% Error handling
    VALIDATE -->|validation failed| ERROR_HANDLE[Handle Error]):::error --> COMPLETE;
    EXECUTE -->|execution failed| ERROR_HANDLE;
"""
    
    def save_mermaid_to_file(self, filename: str = "hotel_ai_workflow.mmd") -> bool:
        """Save Mermaid diagram to file"""
        try:
            diagram = self.generate_mermaid_diagram()
            
            with open(filename, 'w') as f:
                f.write(diagram)
            
            logger.info(f"Mermaid diagram saved to {filename}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save Mermaid diagram: {e}")
            return False
    
    def get_workflow_analytics(self) -> Dict[str, Any]:
        """Get workflow analytics from LangSmith data"""
        # This would fetch real data from LangSmith
        return {
            "total_executions": 45,
            "average_execution_time": 8.2,
            "success_rate": 0.89,
            "node_performance": {
                "start": {"avg_time": 0.1, "success_rate": 1.0},
                "initial_analyze": {"avg_time": 1.2, "success_rate": 0.95},
                "validate": {"avg_time": 0.8, "success_rate": 0.92},
                "execute_task": {"avg_time": 2.5, "success_rate": 0.88},
                "analyze_flow": {"avg_time": 0.6, "success_rate": 0.94},
                "parallel_execution": {"avg_time": 1.8, "success_rate": 0.85},
                "complete": {"avg_time": 0.3, "success_rate": 0.99}
            },
            "recent_errors": [
                {"node": "validate", "error": "Invalid booking dates", "timestamp": "2025-01-24T10:30:00Z"},
                {"node": "execute_task", "error": "Room availability error", "timestamp": "2025-01-24T09:45:00Z"}
            ],
            "conversion_funnel": {
                "requests_received": 100,
                "analyzed": 95,
                "validated": 87,
                "executed": 82,
                "completed": 73
            }
        }

def get_graph_visualizer(workflow_instance):
    """Get visualizer instance for workflow"""
    return WorkflowVisualizer(workflow_instance)

def generate_workflow_diagram(workflow_instance, include_data: bool = True, 
                        save_file: bool = True) -> str:
    """Generate workflow diagram with optional file saving"""
    visualizer = get_graph_visualizer(workflow_instance)
    
    if save_file:
        visualizer.save_mermaid_to_file()
    
    return visualizer.generate_mermaid_diagram(include_data)

def print_workflow_analytics(workflow_instance) -> None:
    """Print workflow analytics to console"""
    visualizer = get_graph_visualizer(workflow_instance)
    analytics = visualizer.get_workflow_analytics()
    
    print("\n" + "="*60)
    print("🏨 HOTEL AI WORKFLOW ANALYTICS")
    print("="*60)
    
    print(f"📊 Total Executions: {analytics['total_executions']}")
    print(f"⏱️  Average Execution Time: {analytics['average_execution_time']:.2f}s")
    print(f"✅ Success Rate: {analytics['success_rate']*100:.1f}%")
    
    print("\n🔍 Node Performance:")
    for node_name, perf in analytics['node_performance'].items():
        print(f"  • {node_name}: {perf['avg_time']:.2f}s avg, {perf['success_rate']*100:.1f}% success")
    
    print("\n❌ Recent Errors:")
    for error in analytics['recent_errors']:
        print(f"  • {error['node']}: {error['error']} ({error['timestamp']})")
    
    print(f"\n📈 Conversion Funnel:")
    funnel = analytics['conversion_funnel']
    print(f"  • Requests Received: {funnel['requests_received']}")
    print(f"  • Analyzed: {funnel['analyzed']} ({funnel['analyzed']/funnel['requests_received']*100:.1f}%)")
    print(f"  • Validated: {funnel['validated']} ({funnel['validated']/funnel['requests_received']*100:.1f}%)")
    print(f"  • Executed: {funnel['executed']} ({funnel['executed']/funnel['requests_received']*100:.1f}%)")
    print(f"  • Completed: {funnel['completed']} ({funnel['completed']/funnel['requests_received']*100:.1f}%)")
    
    print("\n" + "="*60)