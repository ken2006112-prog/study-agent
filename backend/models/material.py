from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
from enum import Enum
from .database import Base

class MaterialType(str, Enum):
    TEXTBOOK = "textbook"
    LECTURE_NOTES = "lecture_notes"
    EXAM_PAPER = "exam_paper"
    ASSIGNMENT = "assignment"
    OTHER = "other"

class Material(Base):
    __tablename__ = "materials"
    
    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=True)
    material_type = Column(SQLEnum(MaterialType), default=MaterialType.OTHER)
    content_text = Column(Text, nullable=True)  # Extracted text from PDF
    total_pages = Column(Integer, default=0)
    
    # Analysis metadata
    is_analyzed = Column(Integer, default=0)  # Boolean as int for SQLite
    chapters_detected = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    subject = relationship("Subject", back_populates="materials")
    concepts = relationship("Concept", back_populates="material", cascade="all, delete-orphan")

class Concept(Base):
    __tablename__ = "concepts"
    
    id = Column(Integer, primary_key=True, index=True)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    name = Column(String(255), nullable=False)
    
    # 80-20 Analysis fields
    importance_score = Column(Float, default=0.0)  # 0-100
    frequency_count = Column(Integer, default=0)  # Times appeared in exams
    is_definition = Column(Integer, default=0)  # Boolean
    is_formula = Column(Integer, default=0)  # Boolean
    is_core_concept = Column(Integer, default=0)  # Boolean - top 20%
    
    # Content
    description = Column(Text, nullable=True)
    page_numbers = Column(String(100), nullable=True)  # e.g., "5,12,45"
    chapter = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    material = relationship("Material", back_populates="concepts")
    review_schedules = relationship("ReviewSchedule", back_populates="concept", cascade="all, delete-orphan")
    
    def calculate_importance(self, exam_frequency: int = 0):
        """
        Calculate importance score using 80-20 principle
        Score = (exam_frequency * 3) + (is_definition * 2) + (is_formula * 2) + (is_core_concept * 1)
        """
        self.frequency_count = exam_frequency
        score = (exam_frequency * 3.0) + \
                (self.is_definition * 2.0) + \
                (self.is_formula * 2.0) + \
                (self.is_core_concept * 1.0)
        
        # Normalize to 0-100
        self.importance_score = min(100.0, score * 5.0)
        return self.importance_score
