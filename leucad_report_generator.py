# leucad_report_generator.py
"""
Leucad v3 - Automated PDF Report Generator
Exports comprehensive safety analysis reports including:
- Executive summary with key insights
- Risk patterns table
- Heatmaps
- Temporal analysis charts
- Sequential patterns
- Anomaly detection results
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, 
    PageBreak, Image, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import tempfile
import os

class LeucadReportGenerator:
    """Generate professional PDF reports from Leucad analysis results"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=24,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=12,
            spaceBefore=20,
            borderWidth=1,
            borderColor=colors.HexColor('#667eea'),
            borderPadding=8,
            backColor=colors.HexColor('#f0f0ff')
        ))
        
        # Insight box style
        self.styles.add(ParagraphStyle(
            name='InsightBox',
            parent=self.styles['Normal'],
            fontSize=10,
            leftIndent=15,
            rightIndent=15,
            spaceAfter=8,
            spaceBefore=4,
            borderWidth=1,
            borderColor=colors.HexColor('#667eea'),
            borderPadding=12,
            backColor=colors.HexColor('#e8f4f8'),
            wordWrap='CJK'  # Better word wrapping
        ))
    
    def _create_header_footer(self, canvas, doc):
        """Add header and footer to each page"""
        canvas.saveState()
        
        # Header
        canvas.setFont('Helvetica-Bold', 10)
        canvas.setFillColor(colors.HexColor('#667eea'))
        canvas.drawString(inch, doc.height + doc.topMargin + 0.3*inch, 
                         "Leucad v3 - AI Workplace Risk Analysis Report")
        
        # Footer
        canvas.setFont('Helvetica', 9)
        canvas.setFillColor(colors.grey)
        canvas.drawString(inch, 0.5*inch, 
                         f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        canvas.drawRightString(doc.width + inch, 0.5*inch,
                              f"Page {doc.page}")
        
        canvas.restoreState()
    
    def _create_cover_page(self, report_title, incident_count, date_range):
        """Create report cover page"""
        story = []
        
        # Title
        title = Paragraph(
            "🛡️ Leucad v3<br/>Workplace Risk Analysis Report",
            self.styles['CustomTitle']
        )
        story.append(title)
        story.append(Spacer(1, 0.5*inch))
        
        # Report metadata
        meta_style = ParagraphStyle(
            'MetaStyle',
            parent=self.styles['Normal'],
            fontSize=12,
            alignment=TA_CENTER
        )
        
        story.append(Paragraph(f"<b>Report Title:</b> {report_title}", meta_style))
        story.append(Spacer(1, 12))
        story.append(Paragraph(f"<b>Total Incidents Analyzed:</b> {incident_count}", meta_style))
        story.append(Spacer(1, 12))
        story.append(Paragraph(f"<b>Analysis Period:</b> {date_range}", meta_style))
        story.append(Spacer(1, 12))
        story.append(Paragraph(
            f"<b>Generated:</b> {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", 
            meta_style
        ))
        
        story.append(PageBreak())
        return story
    
    def _create_insights_section(self, insights):
        """Create key insights section"""
        story = []
        
        story.append(Paragraph("🎯 Key Insights", self.styles['SectionHeader']))
        story.append(Spacer(1, 12))
        
        # Use KeepTogether to prevent ugly breaks
        for insight in insights:
            insight_para = Paragraph(f"• {insight}", self.styles['InsightBox'])
            story.append(KeepTogether([insight_para, Spacer(1, 4)]))
        
        story.append(Spacer(1, 20))
        return story
    
    def _create_summary_table(self, summary_df):
        """Create risk patterns summary table"""
        story = []
        
        story.append(Paragraph("📊 Top Risk Patterns", self.styles['SectionHeader']))
        story.append(Spacer(1, 12))
        
        # Limit to top 15 patterns
        summary_df = summary_df.head(15)
        
        # Prepare table data
        table_data = [['Location', 'Hazard', 'Freq.', 'Risk\nScore', 'Conf.', 'Priority']]
        
        for _, row in summary_df.iterrows():
            table_data.append([
                Paragraph(str(row['Location'])[:30], self.styles['Normal']),
                str(row['Hazard']),
                str(row['Frequency']),
                f"{row['RiskScore']:.1f}",
                f"{row['Confidence']:.2f}",
                str(row['Priority'])
            ])
        
        # Create table
        col_widths = [2.2*inch, 1.0*inch, 0.5*inch, 0.6*inch, 0.5*inch, 0.7*inch]
        table = Table(table_data, colWidths=col_widths, repeatRows=1)
        
        # Style table
        table_style = TableStyle([
            # Header
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            
            # Body
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (2, 1), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')]),
        ])
        
        # Color-code priorities
        for i, row in enumerate(summary_df.itertuples(), start=1):
            priority = row.Priority
            if priority == 'Critical':
                table_style.add('TEXTCOLOR', (5, i), (5, i), colors.red)
                table_style.add('FONTNAME', (5, i), (5, i), 'Helvetica-Bold')
            elif priority == 'High':
                table_style.add('TEXTCOLOR', (5, i), (5, i), colors.orange)
                table_style.add('FONTNAME', (5, i), (5, i), 'Helvetica-Bold')
            elif priority == 'Medium':
                table_style.add('TEXTCOLOR', (5, i), (5, i), colors.HexColor('#ffc107'))
        
        table.setStyle(table_style)
        story.append(table)
        story.append(PageBreak())
        
        return story
    
    def _create_chart_image(self, fig, width=6*inch, height=4*inch):
        """Convert plotly figure to image and return Image object"""
        # Save to temporary file
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            fig.write_image(tmp.name, width=800, height=600)
            img_path = tmp.name
        
        # Create reportlab Image
        img = Image(img_path, width=width, height=height)
        
        # Clean up temp file after a delay (reportlab needs it to exist)
        # We'll delete it in the calling function
        return img, img_path
    
    def _create_heatmap_section(self, patterns):
        """Create risk heatmap section"""
        story = []
        temp_files = []
        
        story.append(Paragraph("🗺️ Risk Heatmap", self.styles['SectionHeader']))
        story.append(Spacer(1, 12))
        
        if len(patterns['Location'].unique()) > 1 and len(patterns['Hazards'].unique()) > 1:
            # Create heatmap
            heat_df = patterns.pivot_table(
                index='Hazards',
                columns='Location',
                values='RiskScore',
                aggfunc='sum'
            ).fillna(0)
            
            fig = px.imshow(
                heat_df,
                labels=dict(x="Location", y="Hazard Type", color="Risk Score"),
                color_continuous_scale='Reds',
                aspect='auto',
                title="Risk Distribution by Location and Hazard Type"
            )
            fig.update_layout(height=500, font=dict(size=10))
            
            img, img_path = self._create_chart_image(fig)
            temp_files.append(img_path)
            story.append(img)
        else:
            story.append(Paragraph(
                "Insufficient data for heatmap (need multiple locations and hazard types)",
                self.styles['Normal']
            ))
        
        story.append(PageBreak())
        return story, temp_files
    
    def _create_temporal_section(self, temporal_patterns):
        """Create temporal analysis section"""
        story = []
        temp_files = []
        
        story.append(Paragraph("📅 Temporal Analysis", self.styles['SectionHeader']))
        story.append(Spacer(1, 12))
        
        # Day of week chart
        if 'by_day' in temporal_patterns and not temporal_patterns['by_day'].empty:
            story.append(Paragraph("<b>Risk by Day of Week</b>", self.styles['Heading2']))
            story.append(Spacer(1, 6))
            
            df = temporal_patterns['by_day']
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=df.index,
                y=df['sum'],
                marker_color='#667eea',
                text=df['count'],
                texttemplate='%{text} incidents',
                textposition='outside'
            ))
            fig.update_layout(
                xaxis_title="Day of Week",
                yaxis_title="Total Risk Score",
                height=400,
                showlegend=False
            )
            
            img, img_path = self._create_chart_image(fig, height=3*inch)
            temp_files.append(img_path)
            story.append(img)
            story.append(Spacer(1, 20))
        
        # Month chart
        if 'by_month' in temporal_patterns and not temporal_patterns['by_month'].empty:
            story.append(Paragraph("<b>Risk by Month</b>", self.styles['Heading2']))
            story.append(Spacer(1, 6))
            
            df = temporal_patterns['by_month']
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=df.index,
                y=df['sum'],
                marker_color='#764ba2'
            ))
            fig.update_layout(
                xaxis_title="Month",
                yaxis_title="Total Risk Score",
                height=400,
                showlegend=False
            )
            
            img, img_path = self._create_chart_image(fig, height=3*inch)
            temp_files.append(img_path)
            story.append(img)
        
        story.append(PageBreak())
        return story, temp_files
    
    def _create_sequential_section(self, sequential_patterns):
        """Create sequential patterns section"""
        story = []
        
        story.append(Paragraph("🔗 Hazard Combinations", self.styles['SectionHeader']))
        story.append(Spacer(1, 12))
        
        if sequential_patterns:
            story.append(Paragraph(
                "The following hazard combinations occur frequently together:",
                self.styles['Normal']
            ))
            story.append(Spacer(1, 12))
            
            # Create table
            table_data = [['Hazard 1', 'Hazard 2', 'Co-occurrences']]
            for pair, count in sequential_patterns[:15]:
                table_data.append([pair[0], pair[1], str(count)])
            
            table = Table(table_data, colWidths=[2*inch, 2*inch, 1.5*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')]),
            ]))
            
            story.append(table)
        else:
            story.append(Paragraph(
                "No significant hazard combinations detected in the data.",
                self.styles['Normal']
            ))
        
        story.append(PageBreak())
        return story
    
    def _create_anomalies_section(self, anomalies):
        """Create anomalies section"""
        story = []
        
        story.append(Paragraph("🚨 Anomalies Detected", self.styles['SectionHeader']))
        story.append(Spacer(1, 12))
        
        if not anomalies.empty:
            story.append(Paragraph(
                f"<b>{len(anomalies)} anomalous incidents</b> have been identified that require investigation:",
                self.styles['Normal']
            ))
            story.append(Spacer(1, 12))
            
            # Show top 20 anomalies
            anomalies_display = anomalies.head(20)
            table_data = [['Location', 'Hazard', 'Date', 'Reason']]
            
            for _, row in anomalies_display.iterrows():
                date_str = pd.to_datetime(row['Date']).strftime('%Y-%m-%d')
                table_data.append([
                    Paragraph(str(row['Location'])[:25], self.styles['Normal']),
                    str(row['Hazard']),
                    date_str,
                    Paragraph(str(row['Reason'])[:40], self.styles['Normal'])
                ])
            
            table = Table(table_data, colWidths=[1.8*inch, 1.0*inch, 0.9*inch, 2.3*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.red),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#fff5f5'), colors.white]),
            ]))
            
            story.append(table)
            
            if len(anomalies) > 20:
                story.append(Spacer(1, 12))
                story.append(Paragraph(
                    f"<i>Showing top 20 of {len(anomalies)} anomalies. Full list available in data export.</i>",
                    self.styles['Normal']
                ))
        else:
            story.append(Paragraph(
                "No anomalous patterns detected in the analyzed data.",
                self.styles['Normal']
            ))
        
        return story
    
    def generate_report(self, output_path, report_data):
        """
        Generate comprehensive PDF report
        
        Args:
            output_path: Path where PDF should be saved
            report_data: Dictionary containing:
                - report_title: str
                - incident_count: int
                - date_range: str
                - insights: list of str
                - summary_df: pandas DataFrame
                - patterns: pandas DataFrame
                - temporal_patterns: dict
                - sequential_patterns: list
                - anomalies: pandas DataFrame
        """
        # Create document
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=1*inch,
            bottomMargin=0.75*inch
        )
        
        # Build story
        story = []
        temp_files = []
        
        try:
            # Cover page
            story.extend(self._create_cover_page(
                report_data['report_title'],
                report_data['incident_count'],
                report_data['date_range']
            ))
            
            # Key insights
            story.extend(self._create_insights_section(report_data['insights']))
            
            # Summary table
            story.extend(self._create_summary_table(report_data['summary_df']))
            
            # Heatmap
            heatmap_content, heatmap_files = self._create_heatmap_section(report_data['patterns'])
            story.extend(heatmap_content)
            temp_files.extend(heatmap_files)
            
            # Temporal analysis
            temporal_content, temporal_files = self._create_temporal_section(report_data['temporal_patterns'])
            story.extend(temporal_content)
            temp_files.extend(temporal_files)
            
            # Sequential patterns
            story.extend(self._create_sequential_section(report_data['sequential_patterns']))
            
            # Anomalies
            story.extend(self._create_anomalies_section(report_data['anomalies']))
            
            # Build PDF
            doc.build(story, onFirstPage=self._create_header_footer, onLaterPages=self._create_header_footer)
            
            print(f"✅ Report generated successfully: {output_path}")
            
        finally:
            # Clean up temporary image files
            for temp_file in temp_files:
                try:
                    if os.path.exists(temp_file):
                        os.unlink(temp_file)
                except Exception as e:
                    print(f"Warning: Could not delete temp file {temp_file}: {e}")

# Convenience function for easy import
def generate_leucad_report(output_path, df_exploded, patterns, temporal_patterns, 
                          sequential_patterns, anomalies, summary_df, insights,
                          report_title="Workplace Safety Analysis"):
    """
    Convenience function to generate Leucad report
    
    Args:
        output_path: Where to save the PDF
        df_exploded: Analyzed incident dataframe
        patterns: Risk patterns dataframe
        temporal_patterns: Dict of temporal analysis
        sequential_patterns: List of hazard combinations
        anomalies: Anomalies dataframe
        summary_df: Summary dataframe
        insights: List of key insights
        report_title: Title for the report
    """
    # Prepare date range
    if not df_exploded.empty:
        min_date = df_exploded['Date'].min().strftime('%Y-%m-%d')
        max_date = df_exploded['Date'].max().strftime('%Y-%m-%d')
        date_range = f"{min_date} to {max_date}"
        incident_count = len(df_exploded)
    else:
        date_range = "N/A"
        incident_count = 0
    
    report_data = {
        'report_title': report_title,
        'incident_count': incident_count,
        'date_range': date_range,
        'insights': insights,
        'summary_df': summary_df,
        'patterns': patterns,
        'temporal_patterns': temporal_patterns,
        'sequential_patterns': sequential_patterns,
        'anomalies': anomalies
    }
    
    generator = LeucadReportGenerator()
    generator.generate_report(output_path, report_data)
