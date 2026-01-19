"""
Onboarding Router
API endpoints for semester initialization
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date
from pydantic import BaseModel, Field

from models.database import get_db
from models.subject import Subject
from services.onboarding import OnboardingService, SubjectInput, RiskOverview

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


class SemesterSetupRequest(BaseModel):
    """Request body for initial semester setup"""
    semester_start: date
    semester_end: date
    midterm_week: Optional[int] = None  # Week number for midterms
    final_week: Optional[int] = None  # Week number for finals
    weekly_available_hours: float = Field(ge=1, le=100, default=20)
    blocked_times: List[str] = []  # e.g., ["Mon 18:00-21:00"]


class SubjectCreateRequest(BaseModel):
    """Request body for creating subjects"""
    subjects: List[SubjectInput]


class SubjectResponse(BaseModel):
    """Response for a subject"""
    id: int
    name: str
    familiarity: str
    risk_score: float
    priority: int
    midterm_date: Optional[str] = None
    final_date: Optional[str] = None
    
    class Config:
        from_attributes = True


class OnboardingStateResponse(BaseModel):
    """Current onboarding state"""
    step: int  # 1-5
    step_name: str
    is_complete: bool
    subjects: List[SubjectResponse]
    weekly_hours: Optional[float] = None
    risk_overview: Optional[RiskOverview] = None


# In-memory state for MVP (would be in DB for production)
onboarding_state = {
    "step": 1,
    "semester_start": None,
    "semester_end": None,
    "weekly_hours": 20,
    "blocked_times": [],
    "subjects": []
}


@router.get("/state", response_model=OnboardingStateResponse)
async def get_onboarding_state(db: Session = Depends(get_db)):
    """Get current onboarding state"""
    subjects = db.query(Subject).all()
    
    step_names = {
        1: "歡迎 - 設定學期日期",
        2: "設定考試時間",
        3: "新增科目",
        4: "設定學習時間",
        5: "風險評估完成"
    }
    
    return OnboardingStateResponse(
        step=onboarding_state["step"],
        step_name=step_names.get(onboarding_state["step"], ""),
        is_complete=onboarding_state["step"] >= 5,
        subjects=[
            SubjectResponse(
                id=s.id,
                name=s.name,
                familiarity=s.familiarity_level.value,
                risk_score=s.risk_score,
                priority=s.priority,
                midterm_date=s.midterm_date.isoformat() if s.midterm_date else None,
                final_date=s.final_date.isoformat() if s.final_date else None
            )
            for s in subjects
        ],
        weekly_hours=onboarding_state["weekly_hours"],
        risk_overview=None  # Populated at step 5
    )


@router.post("/semester")
async def setup_semester(request: SemesterSetupRequest):
    """Step 1-2: Setup semester dates"""
    onboarding_state["semester_start"] = request.semester_start
    onboarding_state["semester_end"] = request.semester_end
    onboarding_state["weekly_hours"] = request.weekly_available_hours
    onboarding_state["blocked_times"] = request.blocked_times
    onboarding_state["step"] = 3
    
    return {
        "message": "學期資訊已儲存",
        "next_step": "請新增科目",
        "current_step": 3
    }


@router.post("/subjects", response_model=List[SubjectResponse])
async def create_subjects(
    request: SubjectCreateRequest,
    db: Session = Depends(get_db)
):
    """Step 3: Create subjects"""
    service = OnboardingService(db)
    
    try:
        subjects = service.create_subjects(request.subjects)
        onboarding_state["step"] = 4
        
        return [
            SubjectResponse(
                id=s.id,
                name=s.name,
                familiarity=s.familiarity_level.value,
                risk_score=s.risk_score,
                priority=s.priority,
                midterm_date=s.midterm_date.isoformat() if s.midterm_date else None,
                final_date=s.final_date.isoformat() if s.final_date else None
            )
            for s in subjects
        ]
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/complete", response_model=RiskOverview)
async def complete_onboarding(db: Session = Depends(get_db)):
    """Step 5: Complete onboarding and get risk overview"""
    service = OnboardingService(db)
    subjects = db.query(Subject).all()
    
    if not subjects:
        raise HTTPException(status_code=400, detail="請先新增科目")
    
    weekly_hours = onboarding_state.get("weekly_hours", 20)
    risk_overview = service.generate_risk_overview(subjects, weekly_hours)
    
    onboarding_state["step"] = 5
    
    return risk_overview


@router.delete("/reset")
async def reset_onboarding(db: Session = Depends(get_db)):
    """Reset onboarding (for testing)"""
    db.query(Subject).delete()
    db.commit()
    
    onboarding_state["step"] = 1
    onboarding_state["subjects"] = []
    
    return {"message": "Onboarding reset"}
