from typing import Dict, List, Optional, Any
import json
import base64
from io import BytesIO
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import networkx as nx
from graphviz import Digraph
import plotly.graph_objects as go
import plotly.express as px
from dataclasses import dataclass

@dataclass
class VisualizationConfig:
    width: int = 800
    height: int = 600
    theme: str = "light"
    interactive: bool = True
    format: str = "svg"

class VisualizationService:
    """Generate various code visualizations"""
    
    def __init__(self, config: Optional[VisualizationConfig] = None):
        self.config = config or VisualizationConfig()
        self.color_schemes = {
            "light": {
                "background": "#ffffff",
                "node": "#4CAF50",
                "edge": "#2196F3",
                "error": "#f44336",
                "warning": "#ff9800",
                "text": "#333333"
            },
            "dark": {
                "background": "#1e1e1e",
                "node": "#81C784",
                "edge": "#64B5F6",
                "error": "#EF5350",
                "warning": "#FFB74D",
                "text": "#ffffff"
            }
        }
    
    def generate_all_visualizations(self, code_analysis: Dict) -> Dict:
        """Generate all available visualizations for code"""
        visualizations = {
            "flowchart": self.create_flowchart(code_analysis),
            "execution_trace": self.create_execution_trace(code_analysis),
            "memory_diagram": self.create_memory_diagram(code_analysis),
            "complexity_chart": self.create_complexity_chart(code_analysis),
            "dependency_graph": self.create_dependency_graph(code_analysis),
            "code_structure_tree": self.create_structure_tree(code_analysis),
            "error_highlights": self.create_error_visualization(code_analysis),
            "variable_timeline": self.create_variable_timeline(code_analysis)
        }
        
        return visualizations
    
    def create_flowchart(self, analysis: Dict) -> Dict:
        """Create flowchart visualization of code execution"""
        try:
            dot = Digraph(comment='Code Flowchart')
            dot.attr(rankdir='TB')
            dot.attr('node', shape='box', style='rounded,filled')
            
            structure = analysis.get('structure', {})
            functions = structure.get('functions', [])
            
            # Create nodes for each function
            for func in functions:
                node_id = f"func_{func['name']}"
                label = f"{func['name']}\n({', '.join(p['name'] for p in func.get('parameters', []))})"
                
                if func.get('is_async'):
                    label += '\n[async]'
                
                dot.node(node_id, label, fillcolor='#4CAF50', fontcolor='white')
                
                # Add edges between functions if they call each other
                if 'body_stats' in func:
                    dot.node(node_id, label)
                
                # Add return node if function returns
                if func.get('body_stats', {}).get('has_return'):
                    return_id = f"return_{func['name']}"
                    dot.node(return_id, f"Return", shape='oval', fillcolor='#FF9800')
                    dot.edge(node_id, return_id, 'returns')
            
            # Convert to base64 for embedding
            png_data = dot.pipe(format='png')
            encoded = base64.b64encode(png_data).decode('utf-8')
            
            return {
                "type": "flowchart",
                "format": "png",
                "data": f"data:image/png;base64,{encoded}",
                "interactive": False,
                "source": dot.source
            }
        except Exception as e:
            return {"error": str(e), "type": "flowchart"}
    
    def create_execution_trace(self, analysis: Dict) -> Dict:
        """Create step-by-step execution trace visualization"""
        try:
            structure = analysis.get('structure', {})
            
            # Create Plotly figure for interactive execution trace
            fig = go.Figure()
            
            # Create execution timeline
            steps = []
            current_step = 0
            
            # Add import statements
            for imp in structure.get('imports', []):
                current_step += 1
                steps.append({
                    "step": current_step,
                    "action": f"Import {imp.get('module', 'module')}",
                    "type": "import",
                    "line": imp.get('line', 0)
                })
            
            # Add function definitions
            for func in structure.get('functions', []):
                current_step += 1
                steps.append({
                    "step": current_step,
                    "action": f"Define function {func['name']}",
                    "type": "definition",
                    "line": func.get('line', 0)
                })
            
            # Create visualization
            if steps:
                step_nums = [s['step'] for s in steps]
                actions = [s['action'] for s in steps]
                
                fig.add_trace(go.Scatter(
                    x=step_nums,
                    y=[1] * len(steps),
                    mode='markers+text',
                    text=actions,
                    textposition='top center',
                    marker=dict(size=15, color='lightblue'),
                    name='Execution Steps'
                ))
                
                fig.update_layout(
                    title='Code Execution Trace',
                    xaxis_title='Step',
                    showlegend=False,
                    height=200
                )
            
            return {
                "type": "execution_trace",
                "data": fig.to_json(),
                "interactive": True,
                "steps": steps
            }
        except Exception as e:
            return {"error": str(e), "type": "execution_trace"}
    
    def create_memory_diagram(self, analysis: Dict) -> Dict:
        """Create memory state diagram"""
        try:
            structure = analysis.get('structure', {})
            variables = structure.get('global_variables', [])
            
            if not variables:
                # Extract variables from functions
                for func in structure.get('functions', []):
                    for param in func.get('parameters', []):
                        variables.append({
                            "name": param['name'],
                            "type": param.get('annotation', 'unknown')
                        })
            
            # Create memory layout visualization
            fig = go.Figure()
            
            memory_addresses = list(range(len(variables)))
            var_names = [v['name'] for v in variables]
            
            # Create memory blocks
            fig.add_trace(go.Bar(
                x=memory_addresses,
                y=[1] * len(variables),
                text=var_names,
                textposition='auto',
                marker_color='lightgreen',
                name='Variables'
            ))
            
            fig.update_layout(
                title='Memory Layout',
                xaxis_title='Memory Address',
                yaxis_title='',
                showlegend=False,
                height=300
            )
            
            return {
                "type": "memory_diagram",
                "data": fig.to_json(),
                "interactive": True
            }
        except Exception as e:
            return {"error": str(e), "type": "memory_diagram"}
    
    def create_complexity_chart(self, analysis: Dict) -> Dict:
        """Create code complexity visualization"""
        try:
            metrics = analysis.get('metrics', {})
            
            # Create complexity indicators
            fig = go.Figure()
            
            categories = ['Lines', 'Functions', 'Classes', 'Complexity']
            values = [
                metrics.get('code_lines', 0),
                metrics.get('functions_count', 0),
                metrics.get('classes_count', 0),
                metrics.get('complexity', 0)
            ]
            
            colors = ['#2196F3', '#4CAF50', '#FF9800', '#f44336']
            
            fig.add_trace(go.Bar(
                x=categories,
                y=values,
                marker_color=colors,
                text=values,
                textposition='auto'
            ))
            
            fig.update_layout(
                title='Code Complexity Analysis',
                xaxis_title='Metrics',
                yaxis_title='Count',
                showlegend=False,
                height=400
            )
            
            return {
                "type": "complexity_chart",
                "data": fig.to_json(),
                "interactive": True
            }
        except Exception as e:
            return {"error": str(e), "type": "complexity_chart"}
    
    def create_dependency_graph(self, analysis: Dict) -> Dict:
        """Create dependency graph visualization"""
        try:
            G = nx.DiGraph()
            
            dependencies = analysis.get('dependencies', {})
            
            # Add import nodes
            for imp in dependencies.get('imports', []):
                G.add_node(imp, type='import', color='lightblue')
            
            # Add function call edges
            for call in dependencies.get('function_calls', []):
                G.add_node(call, type='function', color='lightgreen')
                G.add_edge('main', call)
            
            # Create Plotly network graph
            pos = nx.spring_layout(G)
            
            edge_trace = go.Scatter(
                x=[], y=[], 
                line=dict(width=0.5, color='#888'),
                hoverinfo='none',
                mode='lines')
            
            node_trace = go.Scatter(
                x=[], y=[], 
                mode='markers+text',
                hoverinfo='text',
                text=[],
                marker=dict(
                    showscale=False,
                    colorscale='YlGnBu',
                    size=20,
                    line_width=2))
            
            for edge in G.edges():
                x0, y0 = pos[edge[0]]
                x1, y1 = pos[edge[1]]
                edge_trace['x'] += (x0, x1, None)
                edge_trace['y'] += (y0, y1, None)
            
            for node in G.nodes():
                x, y = pos[node]
                node_trace['x'] += (x,)
                node_trace['y'] += (y,)
                node_trace['text'] += (node,)
            
            fig = go.Figure(data=[edge_trace, node_trace],
                          layout=go.Layout(
                              title='Dependency Graph',
                              showlegend=False,
                              hovermode='closest',
                              margin=dict(b=20,l=5,r=5,t=40)))
            
            return {
                "type": "dependency_graph",
                "data": fig.to_json(),
                "interactive": True
            }
        except Exception as e:
            return {"error": str(e), "type": "dependency_graph"}
    
    def create_structure_tree(self, analysis: Dict) -> Dict:
        """Create tree visualization of code structure"""
        try:
            structure = analysis.get('structure', {})
            
            # Create tree data for D3.js or Plotly
            tree_data = {
                "name": "root",
                "children": []
            }
            
            # Add functions
            func_node = {
                "name": "Functions",
                "children": []
            }
            for func in structure.get('functions', []):
                func_node["children"].append({
                    "name": func['name'],
                    "value": func.get('body_stats', {}).get('total_statements', 0)
                })
            tree_data["children"].append(func_node)
            
            # Add classes
            class_node = {
                "name": "Classes",
                "children": []
            }
            for cls in structure.get('classes', []):
                class_child = {
                    "name": cls['name'],
                    "children": []
                }
                for method in cls.get('methods', []):
                    class_child["children"].append({
                        "name": method['name'],
                        "value": method.get('body_stats', {}).get('total_statements', 0)
                    })
                class_node["children"].append(class_child)
            tree_data["children"].append(class_node)
            
            return {
                "type": "structure_tree",
                "data": tree_data,
                "interactive": True
            }
        except Exception as e:
            return {"error": str(e), "type": "structure_tree"}
    
    def create_error_visualization(self, analysis: Dict) -> Dict:
        """Create error highlighting visualization"""
        try:
            errors = analysis.get('errors', [])
            
            if not errors:
                return {"type": "error_visualization", "data": None, "message": "No errors found"}
            
            # Create error locations visualization
            lines = []
            error_types = []
            severities = []
            
            for error in errors:
                lines.append(error.get('line', 0))
                error_types.append(error.get('error_type', 'unknown'))
                severities.append(1 if error.get('severity') == 'error' else 0.5)
            
            fig = go.Figure()
            
            # Add error markers
            fig.add_trace(go.Scatter(
                x=lines,
                y=[1] * len(lines),
                mode='markers+text',
                text=error_types,
                textposition='top center',
                marker=dict(
                    size=[s * 20 for s in severities],
                    color=['red' if s == 1 else 'orange' for s in severities]
                ),
                name='Errors'
            ))
            
            fig.update_layout(
                title='Code Error Locations',
                xaxis_title='Line Number',
                showlegend=False,
                height=200
            )
            
            return {
                "type": "error_visualization",
                "data": fig.to_json(),
                "interactive": True,
                "error_count": len(errors)
            }
        except Exception as e:
            return {"error": str(e), "type": "error_visualization"}
    
    def create_variable_timeline(self, analysis: Dict) -> Dict:
        """Create variable usage timeline"""
        try:
            symbols = analysis.get('symbols', {})
            all_vars = symbols.get('global', []) + symbols.get('local', [])
            
            if not all_vars:
                return {"type": "variable_timeline", "data": None}
            
            # Create timeline showing variable lifetime
            fig = go.Figure()
            
            for var in all_vars:
                if hasattr(var, 'line_defined') and hasattr(var, 'line_used'):
                    start = var.line_defined
                    end = max(var.line_used) if var.line_used else start
                    
                    fig.add_trace(go.Scatter(
                        x=[start, end],
                        y=[var.name, var.name],
                        mode='lines+markers',
                        name=var.name,
                        line=dict(width=2)
                    ))
            
            fig.update_layout(
                title='Variable Usage Timeline',
                xaxis_title='Line Number',
                yaxis_title='Variable',
                showlegend=False,
                height=400
            )
            
            return {
                "type": "variable_timeline",
                "data": fig.to_json(),
                "interactive": True
            }
        except Exception as e:
            return {"error": str(e), "type": "variable_timeline"}
    
    def create_html_visualization(self, code: str, analysis: Dict) -> str:
        """Create complete HTML page with all visualizations"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Code Visualization</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 20px;
                    background-color: {self.color_schemes[self.config.theme]['background']};
                    color: {self.color_schemes[self.config.theme]['text']};
                }}
                .visualization-container {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
                    gap: 20px;
                    margin-top: 20px;
                }}
                .viz-card {{
                    background: white;
                    border-radius: 8px;
                    padding: 15px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }}
                .code-block {{
                    background: #f5f5f5;
                    padding: 15px;
                    border-radius: 5px;
                    font-family: monospace;
                    white-space: pre-wrap;
                }}
                .error-line {{
                    background-color: #ffe6e6;
                    border-left: 3px solid #ff0000;
                }}
                .correct-line {{
                    background-color: #e6ffe6;
                    border-left: 3px solid #00ff00;
                }}
            </style>
        </head>
        <body>
            <h1>Code Analysis Visualization</h1>
            
            <div class="visualization-container">
                <div class="viz-card">
                    <h2>Original Code</h2>
                    <div class="code-block">{code}</div>
                </div>
                
                <div class="viz-card">
                    <h2>Code Structure</h2>
                    <div id="structure-tree"></div>
                </div>
                
                <div class="viz-card">
                    <h2>Execution Flow</h2>
                    <div id="flowchart"></div>
                </div>
                
                <div class="viz-card">
                    <h2>Complexity Metrics</h2>
                    <div id="complexity-chart"></div>
                </div>
            </div>
            
            <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
            <script>
                // Render interactive visualizations
                const visualizations = {json.dumps(analysis.get('visualizations', {}))};
                
                for (const [key, viz] of Object.entries(visualizations)) {{
                    if (viz.data && viz.interactive) {{
                        const element = document.getElementById(key);
                        if (element) {{
                            Plotly.newPlot(element, JSON.parse(viz.data));
                        }}
                    }}
                }}
            </script>
        </body>
        </html>
        """
        
        return html