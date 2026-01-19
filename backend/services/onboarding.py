"""
Onboarding Service
Handles semester initialization and data collection
"""
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from models.subject import Subject, FamiliarityLevel


class OnboardingData(BaseModel):
    """Schema for onboarding input data"""
    semester_start: date
    semester_end: date
    midterm_date: Optional[date] = None
    final_date: Optional[date] = None
    weekly_available_hours: float = Field(ge=0, le=168)
    blocked_times: List[str] = []  # e.g., ["Mon 18:00-21:00", "Sat all day"]
    subjects: List[Dict[str, Any]] = []


class SubjectInput(BaseModel):
    """Schema for individual subject input"""
    name: str
    familiarity: str = "medium"  # low, medium, high
    priority: int = Field(ge=1, le=5, default=3)
    midterm_date: Optional[date] = None
    final_date: Optional[date] = None


class RiskOverview(BaseModel):
    """Schema for semester risk analysis output"""
    overall_risk: str  # low, medium, high
    high_risk_subjects: List[str]
    medium_risk_subjects: List[str]
    low_risk_subjects: List[str]
    recommendations: List[str]
    ai_explanation: str


class OnboardingService:
    """Service for handling onboarding flow"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_subjects(self, subjects_data: List[SubjectInput]) -> List[Subject]:
        """Create subjects from onboarding data"""
        created_subjects = []
        
        for subject_data in subjects_data:
            familiarity = FamiliarityLevel(subject_data.familiarity)
            
            subject = Subject(
                name=subject_data.name,
                familiarity_level=familiarity,
                priority=subject_data.priority,
                midterm_date=datetime.combine(subject_data.midterm_date, datetime.min.time()) if subject_data.midterm_date else None,
                final_date=datetime.combine(subject_data.final_date, datetime.min.time()) if subject_data.final_date else None
            )
            
            # Calculate initial risk score
            subject.calculate_risk_score()
            
            self.db.add(subject)
            created_subjects.append(subject)
        
        self.db.commit()
        
        for s in created_subjects:
            self.db.refresh(s)
        
        return created_subjects
    
    def generate_risk_overview(self, subjects: List[Subject], weekly_hours: float) -> RiskOverview:
        """Generate semester risk analysis"""
        
        high_risk = [s.name for s in subjects if s.risk_score >= 0.6]
        medium_risk = [s.name for s in subjects if 0.3 <= s.risk_score < 0.6]
        low_risk = [s.name for s in subjects if s.risk_score < 0.3]
        
        # Calculate overall risk
        avg_risk = sum(s.risk_score for s in subjects) / len(subjects) if subjects else 0
        
        # Estimate hours needed
        estimated_hours_needed = sum(
            self._estimate_hours_per_subject(s) for s in subjects
        )
        
        time_pressure = estimated_hours_needed / weekly_hours if weekly_hours > 0 else 999
        
        if avg_risk >= 0.6 or time_pressure > 1.5:
            overall = "high"
        elif avg_risk >= 0.3 or time_pressure > 1.0:
            overall = "medium"
        else:
            overall = "low"
        
        # Generate recommendations
        recommendations = self._generate_recommendations(subjects, weekly_hours, time_pressure)
        
        # Generate AI explanation
        ai_explanation = self._generate_ai_explanation(
            subjects, overall, high_risk, time_pressure, weekly_hours
        )
        
        return RiskOverview(
            overall_risk=overall,
            high_risk_subjects=high_risk,
            medium_risk_subjects=medium_risk,
            low_risk_subjects=low_risk,
            recommendations=recommendations,
            ai_explanation=ai_explanation
        )
    
    def _estimate_hours_per_subject(self, subject: Subject) -> float:
        """Estimate weekly hours needed per subject based on risk"""
        base_hours = 3.0
        
        if subject.risk_score >= 0.6:
            return base_hours * 1.8
        elif subject.risk_score >= 0.3:
            return base_hours * 1.2
        else:
            return base_hours * 0.8
    
    def _generate_recommendations(
        self, 
        subjects: List[Subject], 
        weekly_hours: float,
        time_pressure: float
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if time_pressure > 1.5:
            recommendations.append(
                "⚠️ 預估所需時間超出可用時間 50% 以上，建議增加學習時間或調整優先順序"
            )
        
        high_risk = [s for s in subjects if s.risk_score >= 0.6]
        if high_risk:
            names = ", ".join(s.name for s in high_risk[:3])
            recommendations.append(
                f"🔴 高風險科目 ({names}) 建議提前開始準備，增加複習頻率"
            )
        
        low_familiarity = [s for s in subjects if s.familiarity_level == FamiliarityLevel.LOW]
        if low_familiarity:
            names = ", ".join(s.name for s in low_familiarity[:3])
            recommendations.append(
                f"📚 低熟悉度科目 ({names}) 需要更多新學習時間，建議儘早上傳教材進行分析"
            )
        
        recommendations.append(
            "📄 請上傳教材和歷屆試題，我會用 80-20 法則找出最重要的 20% 概念"
        )
        
        return recommendations
    
    def _generate_ai_explanation(
        self,
        subjects: List[Subject],
        overall_risk: str,
        high_risk_names: List[str],
        time_pressure: float,
        weekly_hours: float
    ) -> str:
        """Generate human-readable AI explanation"""
        
        risk_level_text = {
            "high": "較高",
            "medium": "中等",
            "low": "較低"
        }
        
        explanation = f"""## 學期風險評估

根據你提供的資訊，我評估這學期的整體風險為 **{risk_level_text[overall_risk]}**。

### 分析依據

1. **科目數量**: 共 {len(subjects)} 科需要準備
2. **可用時間**: 每週 {weekly_hours} 小時
3. **時間壓力**: {"偏高，需要謹慎安排" if time_pressure > 1.0 else "尚可，但仍需有效規劃"}

"""
        
        if high_risk_names:
            explanation += f"""### 需要特別注意

{"、".join(high_risk_names)} 被標記為高風險，原因可能包括：
- 熟悉度較低
- 考試時間較近
- 或兩者兼具

"""
        
        explanation += """### 接下來的步驟

我會根據你上傳的教材和歷屆試題：
1. 使用 **80-20 法則** 找出最重要的概念
2. 根據 **遺忘曲線** 安排最佳複習時間
3. 生成一份 **保守但可執行** 的學習計畫

這個計畫不會是完美的時間表，而是一個 **適應性的學習框架**，你可以隨時調整。
"""
        
        return explanation
