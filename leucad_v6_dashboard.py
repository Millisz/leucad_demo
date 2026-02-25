# leucad_v6_dashboard.py
"""
Leucad v6 - Enterprise Dashboard with Sidebar Navigation
Professional layout with Dashboard, Upload, Insights, and Reports pages
"""

import dash
from dash import dcc, html, Input, Output, State, dash_table, callback_context
from dash.exceptions import PreventUpdate
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import base64
import io
import tempfile
import os
from datetime import datetime

# Core imports
from leucad_core_v3_demo import (
    analyze_incident_report, detect_temporal_patterns,
    detect_sequential_patterns, detect_anomalies,
    generate_summary, generate_insights
)
from leucad_report_generator import generate_leucad_report
from leucad_security import (
    validate_file_upload, sanitize_dataframe, rate_limiter,
    get_safe_error_message, log_security_event, hash_identifier
)
from leucad_auto_classifier import auto_classify_incidents

# Initialize
app = dash.Dash(__name__, suppress_callback_exceptions=True)
server = app.server
app.title = "Leucad v6 – Enterprise Dashboard"

# Professional Dashboard CSS
app.index_string = '''
<!DOCTYPE html>
<html>
<head>
    {%metas%}
    <title>{%title%}</title>
    {%favicon%}
    {%css%}
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', sans-serif;
            background: #f5f7fb;
            color: #1f2937;
        }
        
        /* SIDEBAR */
        .sidebar {
            width: 260px;
            height: 100vh;
            background: #1f2937;
            color: white;
            position: fixed;
            left: 0;
            top: 0;
            padding: 30px 0;
            box-shadow: 2px 0 10px rgba(0,0,0,0.1);
            transition: all 0.3s ease;
            z-index: 1000;
        }
        
        .sidebar.collapsed {
            width: 80px;
        }
        
        .sidebar.collapsed .nav-text,
        .sidebar.collapsed .sidebar-tagline,
        .sidebar.collapsed .sidebar-company {
            display: none;
        }
        
        .sidebar.collapsed .sidebar-logo {
            text-align: center;
        }
        
        .toggle-btn {
            position: absolute;
            right: -15px;
            top: 20px;
            width: 30px;
            height: 30px;
            background: #5b6cff;
            border: none;
            border-radius: 50%;
            color: white;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 2px 8px rgba(0,0,0,0.2);
            transition: all 0.3s;
        }
        
        .toggle-btn:hover {
            background: #7c3aed;
            transform: scale(1.1);
        }
        
        .sidebar-header {
            padding: 0 25px 30px 25px;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }
        
        .sidebar-logo {
            font-size: 1.5rem;
            font-weight: 800;
            margin-bottom: 5px;
        }
        
        .sidebar-company {
            font-size: 0.75rem;
            color: rgba(255,255,255,0.5);
            font-weight: 500;
            margin-top: 3px;
        }
        
        .sidebar-tagline {
            font-size: 0.85rem;
            color: rgba(255,255,255,0.7);
        }
        
        .sidebar-nav {
            padding: 25px 0;
        }
        
        .nav-item {
            padding: 14px 25px;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            gap: 12px;
            font-weight: 500;
            color: rgba(255,255,255,0.8);
        }
        
        .nav-item:hover {
            background: rgba(255,255,255,0.1);
            color: white;
        }
        
        .nav-item.active {
            background: linear-gradient(90deg, #5b6cff, #7c3aed);
            color: white;
            border-left: 4px solid white;
        }
        
        .nav-icon {
            font-size: 1.2rem;
        }
        
        /* MAIN CONTENT */
        .main-content {
            margin-left: 260px;
            padding: 30px 40px;
            min-height: 100vh;
            transition: all 0.3s ease;
        }
        
        .main-content.expanded {
            margin-left: 80px;
        }
        
        .page-header {
            margin-bottom: 30px;
        }
        
        .page-title {
            font-size: 2rem;
            font-weight: 800;
            color: #1f2937;
            margin-bottom: 8px;
        }
        
        .page-subtitle {
            font-size: 1rem;
            color: #6b7280;
        }
        
        /* METRIC CARDS */
        .metric-cards {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .metric-card {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
            transition: all 0.3s;
        }
        
        .metric-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 8px 20px rgba(0,0,0,0.1);
        }
        
        .metric-label {
            font-size: 0.85rem;
            color: #6b7280;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-bottom: 10px;
        }
        
        .metric-value {
            font-size: 2.5rem;
            font-weight: 800;
            color: #1f2937;
            line-height: 1;
            margin-bottom: 8px;
        }
        
        .metric-trend {
            font-size: 0.9rem;
            font-weight: 600;
        }
        
        .trend-up {
            color: #ef4444;
        }
        
        .trend-down {
            color: #10b981;
        }
        
        /* CHARTS GRID */
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 25px;
            margin-bottom: 30px;
        }
        
        .chart-card {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }
        
        .chart-title {
            font-size: 1.2rem;
            font-weight: 700;
            color: #1f2937;
            margin-bottom: 20px;
        }
        
        /* CARD */
        .card {
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
            margin-bottom: 25px;
        }
        
        .card-header {
            font-size: 1.3rem;
            font-weight: 700;
            color: #1f2937;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        /* UPLOAD ZONE */
        .upload-container {
            max-width: 800px;
            margin: 0 auto;
        }
        
        .upload-zone {
            background: white;
            border: 3px dashed #5b6cff;
            border-radius: 15px;
            padding: 60px 40px;
            text-align: center;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .upload-zone:hover {
            border-color: #7c3aed;
            background: #f8f9ff;
            transform: scale(1.02);
        }
        
        .upload-icon {
            font-size: 4rem;
            margin-bottom: 20px;
            color: #5b6cff;
        }
        
        .upload-title {
            font-size: 1.5rem;
            font-weight: 700;
            color: #1f2937;
            margin-bottom: 10px;
        }
        
        .upload-subtitle {
            font-size: 1rem;
            color: #6b7280;
            margin-bottom: 25px;
        }
        
        .upload-requirements {
            background: #f3f4f6;
            padding: 20px;
            border-radius: 10px;
            text-align: left;
            margin-top: 25px;
        }
        
        .upload-requirements p {
            font-size: 0.9rem;
            color: #4b5563;
            margin: 8px 0;
        }
        
        /* INSIGHTS */
        .insight-item {
            background: linear-gradient(135deg, #f8f9ff, #f0f1ff);
            border-left: 4px solid #5b6cff;
            padding: 20px 25px;
            border-radius: 10px;
            margin-bottom: 15px;
            font-size: 1.05rem;
            line-height: 1.7;
            color: #1f2937;
        }
        
        /* BUTTONS */
        .btn-primary {
            background: linear-gradient(135deg, #5b6cff, #7c3aed);
            color: white;
            padding: 14px 32px;
            border: none;
            border-radius: 10px;
            font-weight: 600;
            font-size: 1rem;
            cursor: pointer;
            transition: all 0.3s;
            box-shadow: 0 4px 15px rgba(91,108,255,0.3);
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(91,108,255,0.4);
        }
        
        .btn-secondary {
            background: white;
            color: #5b6cff;
            padding: 14px 32px;
            border: 2px solid #5b6cff;
            border-radius: 10px;
            font-weight: 600;
            font-size: 1rem;
            cursor: pointer;
            transition: all 0.3s;
        }
        
        .btn-secondary:hover {
            background: #f8f9ff;
        }
        
        /* STATUS */
        .status-success {
            background: linear-gradient(135deg, #10b981, #059669);
            color: white;
            padding: 18px 25px;
            border-radius: 12px;
            font-weight: 600;
            margin-bottom: 25px;
            box-shadow: 0 4px 15px rgba(16,185,129,0.3);
        }
        
        .status-error {
            background: linear-gradient(135deg, #ef4444, #dc2626);
            color: white;
            padding: 18px 25px;
            border-radius: 12px;
            font-weight: 600;
            margin-bottom: 25px;
            box-shadow: 0 4px 15px rgba(239,68,68,0.3);
        }
        
        /* TABLES */
        .dash-table-container {
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }
        
        .dash-table-container th {
            background: linear-gradient(135deg, #5b6cff, #7c3aed) !important;
            color: white !important;
            font-weight: 600 !important;
            padding: 15px !important;
        }
        
        .dash-table-container td {
            color: #1f2937 !important;
            padding: 14px !important;
            background: white !important;
            border-bottom: 1px solid #f3f4f6 !important;
        }
        
        .dash-table-container tr:nth-child(even) td {
            background: #f9fafb !important;
        }
        
        .dash-table-container tr:hover td {
            background: #f3f4f6 !important;
        }
        
        /* LOADING */
        .loading-overlay {
            text-align: center;
            padding: 60px;
        }
        
        .loading-spinner {
            width: 60px;
            height: 60px;
            border: 5px solid #e5e7eb;
            border-top-color: #5b6cff;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 25px;
        }
        
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        
        /* HIDDEN */
        .hidden {
            display: none;
        }
    </style>
</head>
<body>
    {%app_entry%}
    <footer>{%config%}{%scripts%}{%renderer%}</footer>
</body>
</html>
'''

# Layout
app.layout = html.Div([
    # SIDEBAR
    html.Div([
        # Toggle button
        html.Button("☰", id='sidebar-toggle', className='toggle-btn'),
        
        # Logo
        html.Div([
            html.Div("🛡️ Leucad v6", className='sidebar-logo'),
            html.Div("AI Risk Intelligence", className='sidebar-tagline'),
            html.Div("by OpsFera", className='sidebar-company')
        ], className='sidebar-header'),
        
        # Navigation
        html.Div([
            html.Div([
                html.Span("📊", className='nav-icon'),
                html.Span("Dashboard", className='nav-text')
            ], className='nav-item active', id='nav-dashboard'),
            
            html.Div([
                html.Span("📤", className='nav-icon'),
                html.Span("Upload Incidents", className='nav-text')
            ], className='nav-item', id='nav-upload'),
            
            html.Div([
                html.Span("🤖", className='nav-icon'),
                html.Span("AI Insights", className='nav-text')
            ], className='nav-item', id='nav-insights'),
            
            html.Div([
                html.Span("📄", className='nav-icon'),
                html.Span("Reports", className='nav-text')
            ], className='nav-item', id='nav-reports'),
        ], className='sidebar-nav')
    ], className='sidebar', id='sidebar'),
    
    # MAIN CONTENT
    html.Div([
        # Page content (changes based on navigation)
        html.Div(id='page-content'),
        
        # Hidden upload component
        dcc.Upload(id='upload-data', children=html.Div(), style={'display': 'none'}, multiple=False),
        
        # Hidden storage
        dcc.Store(id='stored-analysis-data'),
        dcc.Store(id='current-page', data='dashboard'),
        dcc.Store(id='sidebar-collapsed', data=False),
        dcc.Download(id='download-pdf')
    ], className='main-content', id='main-content')
])

# Helper functions
def create_metric_card(label, value, trend=None):
    """Create a metric card component"""
    trend_html = html.Div()
    if trend:
        trend_class = 'trend-up' if '+' in trend else 'trend-down'
        trend_html = html.Div(trend, className=f'metric-trend {trend_class}')
    
    return html.Div([
        html.Div(label, className='metric-label'),
        html.Div(value, className='metric-value'),
        trend_html
    ], className='metric-card')

def calculate_risk_score(df_exploded, patterns):
    """Calculate overall workplace risk score"""
    if patterns.empty:
        return 0, "Low"
    
    total_risk = patterns['RiskScore'].sum()
    incident_count = len(df_exploded)
    # Check if Priority column exists, if not use RiskScore thresholds
    if 'Priority' in patterns.columns:
        critical_count = len(patterns[patterns['Priority'] == 'Critical'])
        high_count = len(patterns[patterns['Priority'] == 'High'])
    else:
        critical_count = len(patterns[patterns['RiskScore'] >= 8])
        high_count = len(patterns[(patterns['RiskScore'] >= 6) & (patterns['RiskScore'] < 8)])
    
    base_score = min(100, (total_risk / incident_count) * 10)
    final_score = min(100, base_score + (critical_count * 5) + (high_count * 2))
    
    if final_score >= 75:
        risk_level = "Critical"
    elif final_score >= 50:
        risk_level = "High"
    elif final_score >= 25:
        risk_level = "Moderate"
    else:
        risk_level = "Low"
    
    return int(final_score), risk_level

# Toggle sidebar callback
@app.callback(
    Output('sidebar', 'className'),
    Output('main-content', 'className'),
    Output('sidebar-collapsed', 'data'),
    Input('sidebar-toggle', 'n_clicks'),
    State('sidebar-collapsed', 'data'),
    prevent_initial_call=True
)
def toggle_sidebar(n_clicks, is_collapsed):
    if n_clicks:
        new_state = not is_collapsed
        sidebar_class = 'sidebar collapsed' if new_state else 'sidebar'
        main_class = 'main-content expanded' if new_state else 'main-content'
        return sidebar_class, main_class, new_state
    raise PreventUpdate

# Navigation callback
@app.callback(
    Output('current-page', 'data'),
    Output('nav-dashboard', 'className'),
    Output('nav-upload', 'className'),
    Output('nav-insights', 'className'),
    Output('nav-reports', 'className'),
    Input('nav-dashboard', 'n_clicks'),
    Input('nav-upload', 'n_clicks'),
    Input('nav-insights', 'n_clicks'),
    Input('nav-reports', 'n_clicks'),
    prevent_initial_call=True
)
def navigate(dash_clicks, upload_clicks, insights_clicks, reports_clicks):
    ctx = callback_context
    if not ctx.triggered:
        raise PreventUpdate
    
    button_id = ctx.triggered[0]['prop_id'].split('.')[0]
    
    # Reset all to inactive
    nav_classes = ['nav-item'] * 4
    
    # Set active based on click
    page_map = {
        'nav-dashboard': ('dashboard', 0),
        'nav-upload': ('upload', 1),
        'nav-insights': ('insights', 2),
        'nav-reports': ('reports', 3)
    }
    
    if button_id in page_map:
        page, index = page_map[button_id]
        nav_classes[index] = 'nav-item active'
        return page, *nav_classes
    
    raise PreventUpdate
# "View All Insights" button callback
@app.callback(
    Output('current-page', 'data', allow_duplicate=True),
    Input('goto-insights-btn', 'n_clicks'),
    prevent_initial_call=True
)
def go_to_insights(n_clicks):
    if n_clicks:
        return 'insights'
    raise PreventUpdate
# "Upload Data" button on Dashboard callback
@app.callback(
    Output('current-page', 'data', allow_duplicate=True),
    Input('goto-upload-btn', 'n_clicks'),
    prevent_initial_call=True
)
def go_to_upload(n_clicks):
    if n_clicks:
        return 'upload'
    raise PreventUpdate
# Page content callback
# Page content callback
@app.callback(
    Output('page-content', 'children'),
    Input('current-page', 'data'),
    State('stored-analysis-data', 'data')
)
def display_page(page, stored_data):
    if page == 'dashboard':
        return create_dashboard_page(stored_data)
    elif page == 'upload':
        return create_upload_page()
    elif page == 'insights':
        return create_insights_page(stored_data)
    elif page == 'reports':
        return create_reports_page(stored_data)
    
    return create_dashboard_page(None)

def create_dashboard_page(stored_data):
    """Dashboard page with metrics and charts"""
    
    if not stored_data:
        # Empty state
        return html.Div([
            html.Div([
                html.H1("👋 Welcome to Leucad", className='page-title'),
                html.P("Upload incident data to see your workplace risk dashboard", className='page-subtitle')
            ], className='page-header'),
            
            html.Div([
                create_metric_card("Total Incidents", "—"),
                create_metric_card("Risk Score", "—"),
                create_metric_card("High Risk Areas", "—"),
                create_metric_card("Anomalies", "—")
            ], className='metric-cards'),
            
            html.Div([
                html.Div([
                    html.H3("📊 Get Started", className='card-header'),
                    html.P("Upload your incident reports to unlock AI-powered insights", 
                           style={'marginBottom': '20px', 'color': '#6b7280'}),
                    html.Button("Upload Data", className='btn-primary', id='goto-upload-btn')
                ], className='card')
            ])
        ])
    
    # With data
    df_exploded = pd.read_json(io.StringIO(stored_data['df_exploded']))
    patterns = pd.read_json(io.StringIO(stored_data['patterns']))
    summary_df = pd.read_json(io.StringIO(stored_data['summary_df']))
    
    temporal_patterns = {}
    if stored_data['temporal_patterns']['by_day']:
        temporal_patterns['by_day'] = pd.read_json(io.StringIO(stored_data['temporal_patterns']['by_day']))
    
    anomalies = pd.DataFrame()
    if stored_data['anomalies']:
        anomalies = pd.read_json(io.StringIO(stored_data['anomalies']))
    
    risk_score, risk_level = calculate_risk_score(df_exploded, patterns)
    # Calculate high risk count (check if Priority column exists)
    if 'Priority' in patterns.columns:
         high_risk_count = len(patterns[patterns['Priority'].isin(['Critical', 'High'])])
    else:
         high_risk_count = len(patterns[patterns['RiskScore'] >= 6])
    
    # Metric cards
    metrics = html.Div([
        create_metric_card("Total Incidents", str(len(df_exploded))),
        create_metric_card("Risk Score", f"{risk_score}/100"),
        create_metric_card("High Risk Areas", str(high_risk_count)),
        create_metric_card("Anomalies", str(len(anomalies)))
    ], className='metric-cards')
    
    # Charts
    charts = html.Div([
        # Temporal chart
        html.Div([
            html.H3("Incident Trend", className='chart-title'),
            dcc.Graph(
                figure=create_trend_chart(temporal_patterns) if temporal_patterns else go.Figure(),
                config={'displayModeBar': False}
            )
        ], className='chart-card'),
        
        # Location risk chart
        html.Div([
            html.H3("Risk by Location", className='chart-title'),
            dcc.Graph(
                figure=create_location_chart(patterns) if not patterns.empty else go.Figure(),
                config={'displayModeBar': False}
            )
        ], className='chart-card')
    ], className='charts-grid')
    
    # AI Insights preview
    insights_preview = html.Div([
        html.H3("🤖 AI Detected Patterns", className='card-header'),
        html.Div([
            html.Div(insight, className='insight-item') 
            for insight in stored_data['insights'][:3]
        ]),
        html.Button("View All Insights", className='btn-secondary', id='goto-insights-btn',
                   style={'marginTop': '15px'})
    ], className='card')
    
    return html.Div([
        html.Div([
            html.H1("Dashboard", className='page-title'),
            html.P("Real-time workplace safety intelligence", className='page-subtitle')
        ], className='page-header'),
        
        metrics,
        charts,
        insights_preview
    ])

def create_upload_page():
    """Upload page"""
    return html.Div([
        html.Div([
            html.H1("Upload Incidents", className='page-title'),
            html.P("Import your incident reports for AI analysis", className='page-subtitle')
        ], className='page-header'),
        
        html.Div([
            dcc.Upload(
                id='upload-data-main',
                children=html.Div([
                    html.Div("📁", className='upload-icon'),
                    html.Div("Drop Your File Here", className='upload-title'),
                    html.Div("or click to browse", className='upload-subtitle'),
                    html.Div([
                        html.P("📋 Required Columns:", style={'fontWeight': '600', 'marginBottom': '10px'}),
                        html.P("• Description - Incident description"),
                        html.P("• Location - Where it happened"),
                        html.P("• Date - When it happened"),
                        html.P(""),
                        html.P("✨ Optional: Severity, Likelihood (AI auto-fills these)")
                    ], className='upload-requirements')
                ], className='upload-zone'),
                multiple=False
            ),
            
            html.Div(id='upload-status')
        ], className='upload-container')
    ])

def create_insights_page(stored_data):
    """AI Insights page"""
    if not stored_data:
        return html.Div([
            html.Div([
                html.H1("AI Insights", className='page-title'),
                html.P("No data available. Upload incidents to see AI insights.", className='page-subtitle')
            ], className='page-header'),
            
            html.Div([
                html.H3("No Data Yet", className='card-header'),
                html.P("Upload incident data to unlock AI-powered insights and pattern detection."),
                html.Button("Go to Upload", className='btn-primary', id='goto-upload-btn2',
                           style={'marginTop': '20px'})
            ], className='card')
        ])
    
    insights = stored_data['insights']
    df_exploded = pd.read_json(io.StringIO(stored_data['df_exploded']))
    patterns = pd.read_json(io.StringIO(stored_data['patterns']))
    
    risk_score, risk_level = calculate_risk_score(df_exploded, patterns)
    
    return html.Div([
        html.Div([
            html.H1("AI Insights", className='page-title'),
            html.P("Advanced pattern detection and risk analysis", className='page-subtitle')
        ], className='page-header'),
        
        # Risk Summary
        html.Div([
            html.H3("🎯 Risk Summary", className='card-header'),
            html.Div([
                html.Div([
                    html.Div("Workplace Risk Score", className='metric-label'),
                    html.Div(f"{risk_score}/100", className='metric-value'),
                    html.Div(f"{risk_level} Risk Level", style={'color': '#6b7280', 'marginTop': '8px'})
                ], style={'textAlign': 'center', 'padding': '30px', 'background': '#f8f9ff', 
                         'borderRadius': '12px'})
            ])
        ], className='card'),
        
        # All Insights
        html.Div([
            html.H3("🤖 AI Detected Patterns", className='card-header'),
            html.Div([
                html.Div(insight, className='insight-item') for insight in insights
            ])
        ], className='card')
    ])

def create_reports_page(stored_data):
    """Reports page"""
    if not stored_data:
        return html.Div([
            html.Div([
                html.H1("Reports", className='page-title'),
                html.P("No data available to generate reports", className='page-subtitle')
            ], className='page-header'),
            
            html.Div([
                html.H3("No Reports Available", className='card-header'),
                html.P("Upload incident data first to generate professional safety reports."),
                html.Button("Go to Upload", className='btn-primary', id='goto-upload-btn3',
                           style={'marginTop': '20px'})
            ], className='card')
        ])
    
    return html.Div([
        html.Div([
            html.H1("Reports", className='page-title'),
            html.P("Generate and export professional safety reports", className='page-subtitle')
        ], className='page-header'),
        
        html.Div([
            html.H3("📄 Export Safety Report", className='card-header'),
            html.P("Generate a comprehensive PDF report with charts, insights, and recommendations.",
                   style={'marginBottom': '25px', 'color': '#6b7280'}),
            html.Button("📥 Download PDF Report", className='btn-primary', id='export-pdf-btn', n_clicks=0),
            html.Div(id='export-status', style={'marginTop': '20px'})
        ], className='card')
    ])

def create_trend_chart(temporal_patterns):
    """Create incident trend chart"""
    if not temporal_patterns or 'by_day' not in temporal_patterns:
        return go.Figure()
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=temporal_patterns['by_day'].index,
        y=temporal_patterns['by_day']['sum'],
        marker_color='#5b6cff',
        name='Risk Score'
    ))
    fig.update_layout(
        template='plotly_white',
        paper_bgcolor='white',
        plot_bgcolor='white',
        font={'color': '#1f2937'},
        margin=dict(l=20, r=20, t=20, b=20),
        showlegend=False
    )
    return fig

def create_location_chart(patterns):
    """Create location risk chart"""
    if patterns.empty:
        return go.Figure()
    
    location_risk = patterns.groupby('Location')['RiskScore'].sum().sort_values(ascending=True).tail(10)
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=location_risk.index,
        x=location_risk.values,
        marker_color='#7c3aed',
        orientation='h',
        name='Risk Score'
    ))
    fig.update_layout(
        template='plotly_white',
        paper_bgcolor='white',
        plot_bgcolor='white',
        font={'color': '#1f2937'},
        margin=dict(l=20, r=20, t=20, b=20),
        showlegend=False
    )
    return fig

# File parser
def parse_uploaded_file(contents, filename):
    is_valid, error_msg = validate_file_upload(contents, filename)
    if not is_valid:
        log_security_event('UPLOAD_REJECTED', f"File: {filename}")
        return None, error_msg
    
    try:
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        
        if filename.endswith('.csv'):
            df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
        elif filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(io.BytesIO(decoded))
        else:
            return None, "Unsupported file format"
        
        required_cols = ['Description', 'Location', 'Date']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            return None, f"Missing: {', '.join(missing_cols)}"
        
        if 'Severity' not in df.columns or 'Likelihood' not in df.columns:
            df = auto_classify_incidents(df)
        
        df = sanitize_dataframe(df)
        return df, None
        
    except Exception as e:
        return None, get_safe_error_message(e)

# Upload callback
@app.callback(
    Output('stored-analysis-data', 'data'),
    Output('upload-status', 'children'),
    Output('current-page', 'data', allow_duplicate=True),
    Input('upload-data-main', 'contents'),
    State('upload-data-main', 'filename'),
    prevent_initial_call=True
)
def process_upload(contents, filename):
    if not contents:
        raise PreventUpdate
    
    # Loading
    loading = html.Div([
        html.Div(className='loading-spinner'),
        html.H3("Analyzing data..."),
        html.P("This may take a moment", style={'color': '#6b7280'})
    ], className='loading-overlay')
    
    # Parse
    df, error = parse_uploaded_file(contents, filename)
    if error:
        error_msg = html.Div([
            html.H3("❌ Upload Error"),
            html.P(error)
        ], className='status-error')
        return None, error_msg, 'upload'
    
    # Analyze
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='') as tmp:
            df.to_csv(tmp.name, index=False)
            temp_path = tmp.name
        
        df_exploded, patterns, df_no_hazards = analyze_incident_report(temp_path)
        temporal_patterns = detect_temporal_patterns(df_exploded)
        sequential_patterns = detect_sequential_patterns(df_exploded)
        anomalies = detect_anomalies(df_exploded, patterns)
        summary_df = generate_summary(patterns)
        insights = generate_insights(df_exploded, patterns, temporal_patterns, sequential_patterns, anomalies)
        
        os.unlink(temp_path)
        
    except Exception as e:
        error_msg = html.Div([
            html.H3("❌ Analysis Error"),
            html.P(str(e))
        ], className='status-error')
        return None, error_msg, 'upload'
    
    # Store
    stored_data = {
        'filename': filename,
        'df_exploded': df_exploded.reset_index(drop=True).to_json(date_format='iso'),
        'patterns': patterns.reset_index(drop=True).to_json(),
        'temporal_patterns': {
            'by_day': temporal_patterns.get('by_day', pd.DataFrame()).to_json() if 'by_day' in temporal_patterns else None,
            'by_month': temporal_patterns.get('by_month', pd.DataFrame()).to_json() if 'by_month' in temporal_patterns else None,
        },
        'sequential_patterns': sequential_patterns,
        'anomalies': anomalies.reset_index(drop=True).to_json() if not anomalies.empty else None,
        'summary_df': summary_df.reset_index(drop=True).to_json(),
        'insights': insights
    }
    
    success = html.Div([
        html.H3("✅ Analysis Complete!"),
        html.P(f"Successfully analyzed {len(df)} incidents"),
        html.Button("View Dashboard", className='btn-primary', id='goto-dashboard-btn',
                   style={'marginTop': '15px'})
    ], className='status-success')
    
    return stored_data, success, 'dashboard'

# PDF Export
@app.callback(
    Output('download-pdf', 'data'),
    Output('export-status', 'children'),
    Input('export-pdf-btn', 'n_clicks'),
    State('stored-analysis-data', 'data'),
    prevent_initial_call=True
)
def export_pdf(n_clicks, stored_data):
    if n_clicks == 0 or not stored_data:
        raise PreventUpdate
    
    try:
        df_exploded = pd.read_json(io.StringIO(stored_data['df_exploded']))
        patterns = pd.read_json(io.StringIO(stored_data['patterns']))
        summary_df = pd.read_json(io.StringIO(stored_data['summary_df']))
        
        temporal_patterns = {}
        if stored_data['temporal_patterns']['by_day']:
            temporal_patterns['by_day'] = pd.read_json(io.StringIO(stored_data['temporal_patterns']['by_day']))
        if stored_data['temporal_patterns']['by_month']:
            temporal_patterns['by_month'] = pd.read_json(io.StringIO(stored_data['temporal_patterns']['by_month']))
        
        sequential_patterns = stored_data['sequential_patterns']
        anomalies = pd.read_json(io.StringIO(stored_data['anomalies'])) if stored_data['anomalies'] else pd.DataFrame()
        insights = stored_data['insights']
        
        pdf_filename = f"leucad_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.pdf', delete=False) as tmp:
            pdf_path = tmp.name
        
        generate_leucad_report(
            pdf_path, df_exploded, patterns, temporal_patterns,
            sequential_patterns, anomalies, summary_df, insights,
            report_title=f"Leucad Safety Analysis: {stored_data['filename']}"
        )
        
        with open(pdf_path, 'rb') as f:
            pdf_data = f.read()
        
        os.unlink(pdf_path)
        
        return (
            dcc.send_bytes(pdf_data, pdf_filename),
            html.Div("✅ Report downloaded successfully!", className='status-success')
        )
        
    except Exception as e:
        return None, html.Div(f"❌ Error: {str(e)}", className='status-error')

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 8050))
    print("="*60)
    print("🚀 Leucad v6 Enterprise Dashboard - Starting...")
    print("="*60)
    print("✨ Features:")
    print("  • Sidebar navigation")
    print("  • Dashboard with metrics")
    print("  • Upload page")
    print("  • AI Insights page")
    print("  • Reports page")
    print("  • Professional enterprise layout")
    print("="*60)
    print("🌐 Starting server...")
    print("="*60)
    app.run(debug=False, host='0.0.0.0', port=port)
