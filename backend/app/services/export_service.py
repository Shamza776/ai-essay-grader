import csv
import io
import pandas as pd
from fastapi.responses import StreamingResponse
from typing import List, Dict, Any
from datetime import datetime

def _max_score(essay: Dict[str, Any]):
    return sum(float(c.get('max_score') or 0) for c in (essay.get('criteria_scores') or [])) or ''


def _review_status(essay: Dict[str, Any]) -> str:
    if essay.get('status') != 'graded':
        return ''
    if essay.get('reviewed_at'):
        return 'approved'
    return 'needs review' if essay.get('needs_review') else 'not reviewed'


def export_to_csv(essays_data: List[Dict[str, Any]]) -> StreamingResponse:
    """Export essays data to CSV"""
    
    # Create a string buffer
    output = io.StringIO()
    
    # Define CSV columns
    fieldnames = [
        'essay_id', 'filename', 'uploaded_at', 'graded_at', 
        'status', 'total_score', 'max_score', 'grading_mode', 'review_status',
        'criteria_scores', 'feedback'
    ]
    
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    
    for essay in essays_data:
        # Flatten the data for CSV
        row = {
            'essay_id': essay['id'],
            'filename': essay['filename'],
            'uploaded_at': essay.get('uploaded_at', ''),
            'graded_at': essay.get('graded_at', ''),
            'status': essay.get('status', ''),
            'total_score': essay.get('total_score', ''),
            'max_score': _max_score(essay),
            'grading_mode': essay.get('grading_mode') or '',
            'review_status': _review_status(essay),
            'criteria_scores': '; '.join(f"{c.get('criterion')}: {c.get('score')}/{c.get('max_score')}" for c in (essay.get('criteria_scores') or [])),
            'feedback': essay.get('feedback', '')
        }
        writer.writerow(row)
    
    # Prepare response
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=essay_grades_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        }
    )

def export_to_excel(essays_data: List[Dict[str, Any]]) -> StreamingResponse:
    """Export essays data to Excel with multiple sheets"""
    
    # Create a bytes buffer
    output = io.BytesIO()
    
    # Create Excel writer
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        
        # Sheet 1: Summary
        summary_data = []
        for essay in essays_data:
            summary_data.append({
                'Essay ID': essay['id'],
                'Filename': essay['filename'],
                'Upload Date': essay.get('uploaded_at', ''),
                'Grade Date': essay.get('graded_at', ''),
                'Status': essay.get('status', ''),
                'Total Score': essay.get('total_score', ''),
                'Max Score': _max_score(essay),
                'Grading Mode': essay.get('grading_mode') or '',
                'Review Status': _review_status(essay),
                'Feedback': essay.get('feedback', '')
            })
        
        df_summary = pd.DataFrame(summary_data)
        df_summary.to_excel(writer, sheet_name='Summary', index=False)
        
        # Sheet 2: Detailed Scores
        detailed_data = []
        for essay in essays_data:
            essay_id = essay['id']
            filename = essay['filename']
            criteria_scores = essay.get('criteria_scores', [])
            
            if criteria_scores:
                for criterion in criteria_scores:
                    detailed_data.append({
                        'Essay ID': essay_id,
                        'Filename': filename,
                        'Criterion': criterion.get('criterion', ''),
                        'Score': criterion.get('score', 0),
                        'Max Score': criterion.get('max_score', 0),
                        'Percentage': f"{(criterion.get('score', 0) / criterion.get('max_score', 1)) * 100:.1f}%",
                        'AI Pass Scores': ', '.join(str(x) for x in criterion.get('pass_scores') or []),
                        'Marking Scheme Score': criterion.get('scheme_score', ''),
                        'Teacher Override': 'yes' if criterion.get('teacher_override') else '',
                        'Justification': criterion.get('justification', ''),
                    })
        
        if detailed_data:
            df_detailed = pd.DataFrame(detailed_data)
            df_detailed.to_excel(writer, sheet_name='Criterion Details', index=False)
        
        # Sheet 3: Statistics
        if essays_data:
            scores = [e.get('total_score', 0) for e in essays_data if e.get('total_score')]
            if scores:
                stats_data = [{
                    'Metric': 'Number of Essays',
                    'Value': len(scores)
                }, {
                    'Metric': 'Average Score',
                    'Value': f"{sum(scores) / len(scores):.2f}"
                }, {
                    'Metric': 'Highest Score',
                    'Value': max(scores)
                }, {
                    'Metric': 'Lowest Score',
                    'Value': min(scores)
                }, {
                    'Metric': 'Median Score',
                    'Value': sorted(scores)[len(scores) // 2]
                }]
                
                df_stats = pd.DataFrame(stats_data)
                df_stats.to_excel(writer, sheet_name='Statistics', index=False)
    
    # Prepare response
    output.seek(0)
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename=essay_grades_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        }
    )

def generate_report(essays_data: List[Dict[str, Any]], format_type: str = 'csv'):
    """Generate export in requested format"""
    
    if not essays_data:
        # Return empty CSV with headers
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['id', 'filename', 'uploaded_at', 'graded_at', 'status', 'total_score', 'feedback'])
        output.seek(0)
        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=empty_export.csv"}
        )
    
    if format_type.lower() == 'csv':
        return export_to_csv(essays_data)
    elif format_type.lower() in ['excel', 'xlsx']:
        return export_to_excel(essays_data)
    else:
        raise ValueError(f"Unsupported format: {format_type}")