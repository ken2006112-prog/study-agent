from sqlalchemy import Column, Integer, String, Float, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum
from .database import Base

class FamiliarityLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class Subject(Base):
    __tablename__ = "subjects"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    familiarity_level = Column(SQLEnum(FamiliarityLevel), default=FamiliarityLevel.MEDIUM)
    risk_score = Column(Float, default=0.5)  # 0-1, higher = more risky
    weekly_hours_allocated = Column(Float, default=0.0)
    priority = Column(Integer, default=1)  # 1-5, higher = more priority
    
    # Exam dates
    midterm_date = Column(DateTime, nullable=True)
    final_date = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    materials = relationship("Material", back_populates="subject", cascade="all, delete-orphan")
    study_plans = relationship("StudyPlan", back_populates="subject", cascade="all, delete-orphan")
    
    def calculate_risk_score(self):
        """Calculate risk based on familiarity and time to exam"""
        base_risk = {"low": 0.7, "medium": 0.4, "high": 0.2}
        risk = base_risk.get(self.familiarity_level.value, 0.5)
        
        # Adjust for upcoming exams
        now = datetime.utcnow()
        for exam_date in [self.midterm_date, self.final_date]:
            if exam_date and exam_date > now:
                days_until = (exam_date - now).days
                if days_until < 14:
                    risk = min(1.0, risk + 0.3)
                elif days_until < 30:
                    risk = min(1.0, risk + 0.15)
        
        self.risk_score = round(risk, 2)
        return self.risk_score
