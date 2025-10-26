from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from app.core.security import get_user_id
from app.services.report_service import ReportService

router = APIRouter()

@router.get("/reports/user", summary="Get user report")
async def get_user_report(user_id: str = Depends(get_user_id)):
    """
    Generate user report for the last 7 days.
    User can only access their own report.
    """
    try:
        report_service = ReportService()
        report_data = report_service.get_user_report(user_id)
        
        return JSONResponse(
            content=report_data,
            media_type="application/json"
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating report: {str(e)}"
        )