from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime, JSON, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
from enum import Enum
from typing import List
from .database import Base

class PlanType(str, Enum):
    SEMESTER = "semester"
    WEEKLY = "weekly"
    DAILY = "daily"

class BlockType(str, Enum):
    LEARN = "learn"  # 新學
    REVIEW = "review"  # 複習
    PRACTICE = "practice"  # 作業/練習

class StudyPlan(Base):
    __tablename__ = "study_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    plan_type = Column(SQLEnum(PlanType), default=PlanType.SEMESTER)
    
    # Date range
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    
    # Allocation ratios
    learn_ratio = Column(Float, default=0.4)  # 40%
    review_ratio = Column(Float, default=0.35)  # 35%
    practice_ratio = Column(Float, default=0.25)  # 25%
    
    # AI Explanation
    ai_explanation = Column(Text, nullable=True)
    risk_level = Column(String(20), default="medium")  # low, medium, high
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    subject = relationship("Subject", back_populates="study_plans")
    weekly_plans = relationship("WeeklyPlan", back_populates="study_plan", cascade="all, delete-orphan")

class WeeklyPlan(Base):
    __tablename__ = "weekly_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    study_plan_id = Column(Integer, ForeignKey("study_plans.id"), nullable=False)
    week_number = Column(Integer, nullable=False)
    
    # Week date range
    week_start = Column(DateTime, nullable=False)
    week_end = Column(DateTime, nullable=False)
    
    # Study blocks as JSON: [{"day": "Mon", "type": "learn", "topic": "Ch.1", "duration": 60}]
    blocks = Column(JSON, default=list)
    
    # Summary
    total_learn_minutes = Column(Integer, default=0)
    total_review_minutes = Column(Integer, default=0)
    total_practice_minutes = Column(Integer, default=0)
    
    # AI Explanation for this week
    ai_explanation = Column(Text, nullable=True)
    
    # Relationships
    study_plan = relationship("StudyPlan", back_populates="weekly_plans")

class ReviewSchedule(Base):
    """
    Forgetting curve-based review schedule for individual concepts
    Based on Ebbinghaus intervals: 1, 3, 7, 14, 30 days
    """
    __tablename__ = "review_schedules"
    
    id = Column(Integer, primary_key=True, index=True)
    concept_id = Column(Integer, ForeignKey("concepts.id"), nullable=False)
    
    # Initial learning date
    first_learned = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Review dates as JSON array: ["2024-01-20", "2024-01-22", ...]
    scheduled_reviews = Column(JSON, default=list)
    completed_reviews = Column(JSON, default=list)
    
    # Current interval index (0 = first review)
    current_interval_index = Column(Integer, default=0)
    
    # Familiarity adjustment factor (0.7 = more frequent, 1.0 = normal, 1.3 = less frequent)
    interval_multiplier = Column(Float, default=1.0)
    
    # Next review date
    next_review = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    concept = relationship("Concept", back_populates="review_schedules")
    
    # Base intervals in days (Ebbinghaus-inspired)
    BASE_INTERVALS = [1, 3, 7, 14, 30]
    
    def calculate_next_review(self, familiarity: str = "medium") -> datetime:
        """
        Calculate next review date based on forgetting curve
        
        Familiarity adjustments:
        - low: intervals * 0.7 (more frequent reviews)
        - medium: intervals * 1.0 (normal)
        - high: intervals * 1.3 (less frequent)
        """
        multipliers = {"low": 0.7, "medium": 1.0, "high": 1.3}
        self.interval_multiplier = multipliers.get(familiarity, 1.0)
        
        if self.current_interval_index >= len(self.BASE_INTERVALS):
            # After completing all base intervals, extend with 30-day intervals
            interval_days = 30
        else:
            interval_days = self.BASE_INTERVALS[self.current_interval_index]
        
        adjusted_interval = int(interval_days * self.interval_multiplier)
        adjusted_interval = max(1, adjusted_interval)  # At least 1 day
        
        base_date = datetime.utcnow()
        if self.completed_reviews:
            # Calculate from last completed review
            pass
        
        self.next_review = base_date + timedelta(days=adjusted_interval)
        return self.next_review
    
    def generate_all_reviews(self, familiarity: str = "medium", exam_date: datetime = None) -> List[datetime]:
        """
        Generate all scheduled review dates for this concept
        """
        multipliers = {"low": 0.7, "medium": 1.0, "high": 1.3}
        self.interval_multiplier = multipliers.get(familiarity, 1.0)
        
        reviews = []
        current_date = self.first_learned
        
        for interval in self.BASE_INTERVALS:
            adjusted_interval = int(interval * self.interval_multiplier)
            adjusted_interval = max(1, adjusted_interval)
            review_date = current_date + timedelta(days=adjusted_interval)
            
            # Don't schedule beyond exam date
            if exam_date and review_date > exam_date:
                break
                
            reviews.append(review_date.isoformat())
            current_date = review_date
        
        self.scheduled_reviews = reviews
        if reviews:
            self.next_review = datetime.fromisoformat(reviews[0])
        
        return [datetime.fromisoformat(r) for r in reviews]
