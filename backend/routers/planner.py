"""
Planner Router
API endpoints for study plan generation and adjustment
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional, Dict
from datetime import datetime
from pydantic import BaseModel

from models.database import get_db
from models.subject import Subject
from models.study_plan import StudyPlan, WeeklyPlan
from services.planner import StudyPlannerService

router = APIRouter(prefix="/planner", tags=["planner"])


class GeneratePlanRequest(BaseModel):
    """Request for generating a study plan"""
    weekly_hours: float = 20
    blocked_times: List[str] = []
    start_date: Optional[str] = None  # ISO format


class AdjustPlanRequest(BaseModel):
    """Request for adjusting an existing plan"""
    weekly_hours: Optional[float] = None
    priorities: Optional[Dict[int, int]] = None  # subject_id -> priority
    ratios: Optional[Dict[str, float]] = None  # learn/review/practice ratios


class WeeklyPlanResponse(BaseModel):
    """Response for weekly plan"""
    days: Dict
    summary: Dict


class PlanResponse(BaseModel):
    """Complete plan response"""
    macro_plan: Dict
    weekly_template: WeeklyPlanResponse
    review_schedule: Dict
    ai_explanation: str
    adjustable_parameters: Dict


@router.post("/generate", response_model=PlanResponse)
async def generate_study_plan(
    request: GeneratePlanRequest,
    db: Session = Depends(get_db)
):
    """Generate a comprehensive study plan"""
    subjects = db.query(Subject).all()
    
    if not subjects:
        raise HTTPException(
            status_code=400, 
            detail="請先完成 Onboarding 並新增科目"
        )
    
    planner = StudyPlannerService(db)
    
    start_date = None
    if request.start_date:
        try:
            start_date = datetime.fromisoformat(request.start_date)
        except ValueError:
            pass
    
    plan = planner.generate_semester_plan(
        subjects=subjects,
        weekly_hours=request.weekly_hours,
        blocked_times=request.blocked_times,
        study_start_date=start_date
    )
    
    return PlanResponse(
        macro_plan=plan["macro_plan"],
        weekly_template=WeeklyPlanResponse(
            days=plan["weekly_template"]["days"],
            summary=plan["weekly_template"]["summary"]
        ),
        review_schedule=plan["review_schedule"],
        ai_explanation=plan["ai_explanation"],
        adjustable_parameters=plan["adjustable_parameters"]
    )


@router.post("/adjust", response_model=PlanResponse)
async def adjust_study_plan(
    request: AdjustPlanRequest,
    db: Session = Depends(get_db)
):
    """Adjust an existing study plan"""
    subjects = db.query(Subject).all()
    
    if not subjects:
        raise HTTPException(status_code=400, detail="沒有已存在的科目")
    
    planner = StudyPlannerService(db)
    
    # Apply adjustments
    weekly_hours = request.weekly_hours or 20
    
    plan = planner.recalculate_with_adjustments(
        subjects=subjects,
        new_weekly_hours=weekly_hours,
        new_priorities=request.priorities,
        new_ratios=request.ratios
    )
    
    return PlanResponse(
        macro_plan=plan["macro_plan"],
        weekly_template=WeeklyPlanResponse(
            days=plan["weekly_template"]["days"],
            summary=plan["weekly_template"]["summary"]
        ),
        review_schedule=plan["review_schedule"],
        ai_explanation=plan["ai_explanation"],
        adjustable_parameters=plan["adjustable_parameters"]
    )


@router.get("/impact")
async def analyze_adjustment_impact(
    weekly_hours: float,
    db: Session = Depends(get_db)
):
    """Analyze impact of potential adjustments without applying them"""
    subjects = db.query(Subject).all()
    
    if not subjects:
        return {"impacts": [], "warning": "沒有科目可分析"}
    
    planner = StudyPlannerService(db)
    impacts = planner._analyze_impact(subjects, weekly_hours)
    
    # Calculate risk changes
    risk_summary = {
        "high_risk_count": len([s for s in subjects if s.risk_score >= 0.6]),
        "estimated_hours_per_subject": weekly_hours / len(subjects) if subjects else 0,
        "time_pressure": "high" if weekly_hours / len(subjects) < 3 else "normal"
    }
    
    return {
        "impacts": impacts,
        "risk_summary": risk_summary,
        "recommendation": "建議每科至少 3 小時" if risk_summary["time_pressure"] == "high" else "時間分配合理"
    }


@router.get("/review-calendar")
async def get_review_calendar(
    days_ahead: int = 14,
    db: Session = Depends(get_db)
):
    """Get upcoming reviews in calendar format"""
    subjects = db.query(Subject).all()
    
    if not subjects:
        return {"dates": {}, "message": "沒有已排程的複習"}
    
    planner = StudyPlannerService(db)
    
    # Generate calendar view
    calendar = {}
    today = datetime.utcnow()
    
    for subject in subjects:
        if not subject.materials:
            continue
            
        core_concepts = [
            c for m in subject.materials 
            for c in m.concepts if c.is_core_concept
        ]
        
        if not core_concepts:
            continue
        
        from services.forgetting_curve import ForgettingCurveService, Familiarity
        fc = ForgettingCurveService()
        
        for concept in core_concepts[:5]:  # Limit to top 5 per subject
            reviews = fc.calculate_review_schedule(
                concept=concept,
                first_learned=today,
                familiarity=Familiarity(subject.familiarity_level.value),
                exam_date=subject.final_date
            )
            
            for review in reviews:
                if review.review_date > today:
                    date_str = review.review_date.strftime("%Y-%m-%d")
                    if date_str not in calendar:
                        calendar[date_str] = []
                    
                    calendar[date_str].append({
                        "subject": subject.name,
                        "concept": concept.name,
                        "review_number": review.review_number,
                        "reason": review.reason
                    })
    
    return {
        "dates": dict(sorted(calendar.items())[:days_ahead]),
        "total_reviews": sum(len(v) for v in calendar.values())
    }
