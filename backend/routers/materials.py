"""
Materials Router
API endpoints for PDF upload and 80-20 analysis
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from models.database import get_db
from models.subject import Subject
from models.material import Material, Concept, MaterialType
from services.pdf_analyzer import PDFAnalyzer, create_analysis_summary

router = APIRouter(prefix="/materials", tags=["materials"])


class ConceptResponse(BaseModel):
    """Response for a concept"""
    id: int
    name: str
    importance_score: float
    frequency_count: int
    is_definition: bool
    is_formula: bool
    is_core_concept: bool
    chapter: Optional[str] = None
    
    class Config:
        from_attributes = True


class MaterialResponse(BaseModel):
    """Response for a material"""
    id: int
    filename: str
    material_type: str
    total_pages: int
    is_analyzed: bool
    concepts_count: int
    
    class Config:
        from_attributes = True


class AnalysisResult(BaseModel):
    """Result of 80-20 analysis"""
    total_concepts: int
    core_concepts_count: int
    core_concepts: List[dict]
    ai_explanation: str


@router.post("/upload/{subject_id}", response_model=MaterialResponse)
async def upload_material(
    subject_id: int,
    file: UploadFile = File(...),
    material_type: str = Form("other"),
    db: Session = Depends(get_db)
):
    """Upload a PDF material or exam paper"""
    # Verify subject exists
    subject = db.query(Subject).filter(Subject.id == subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="科目不存在")
    
    # Verify file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="只支援 PDF 格式")
    
    # Read file content
    content = await file.read()
    
    # Extract text from PDF
    analyzer = PDFAnalyzer(db)
    try:
        text_content, page_count = analyzer.extract_text_from_pdf(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Create material record
    mat_type = MaterialType(material_type) if material_type in [e.value for e in MaterialType] else MaterialType.OTHER
    
    material = Material(
        subject_id=subject_id,
        filename=file.filename,
        material_type=mat_type,
        content_text=text_content,
        total_pages=page_count,
        is_analyzed=0
    )
    
    db.add(material)
    db.commit()
    db.refresh(material)
    
    return MaterialResponse(
        id=material.id,
        filename=material.filename,
        material_type=material.material_type.value,
        total_pages=material.total_pages,
        is_analyzed=bool(material.is_analyzed),
        concepts_count=0
    )


@router.post("/analyze/{material_id}", response_model=AnalysisResult)
async def analyze_material(
    material_id: int,
    db: Session = Depends(get_db)
):
    """Analyze a material using 80-20 rule"""
    material = db.query(Material).filter(Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="教材不存在")
    
    analyzer = PDFAnalyzer(db)
    
    # Extract concepts from this material
    concepts = analyzer.analyze_material(material)
    
    # Get exam frequencies from exam papers of the same subject
    exam_papers = db.query(Material).filter(
        Material.subject_id == material.subject_id,
        Material.material_type == MaterialType.EXAM_PAPER
    ).all()
    
    # Combine all exam frequencies
    all_exam_freq = {}
    for exam in exam_papers:
        freq = analyzer.analyze_exam(exam)
        for term, count in freq.items():
            all_exam_freq[term] = all_exam_freq.get(term, 0) + count
    
    # Calculate 80-20 scores
    scored_concepts = analyzer.calculate_8020_scores(concepts, all_exam_freq)
    
    # Save concepts to database
    for concept in scored_concepts:
        db.add(concept)
    
    material.is_analyzed = 1
    material.chapters_detected = len(set(c.chapter for c in scored_concepts if c.chapter))
    
    db.commit()
    
    # Create summary
    summary = create_analysis_summary(scored_concepts)
    
    return AnalysisResult(**summary)


@router.get("/subject/{subject_id}", response_model=List[MaterialResponse])
async def get_subject_materials(
    subject_id: int,
    db: Session = Depends(get_db)
):
    """Get all materials for a subject"""
    materials = db.query(Material).filter(Material.subject_id == subject_id).all()
    
    return [
        MaterialResponse(
            id=m.id,
            filename=m.filename,
            material_type=m.material_type.value,
            total_pages=m.total_pages,
            is_analyzed=bool(m.is_analyzed),
            concepts_count=len(m.concepts)
        )
        for m in materials
    ]


@router.get("/concepts/{subject_id}", response_model=List[ConceptResponse])
async def get_subject_concepts(
    subject_id: int,
    core_only: bool = False,
    db: Session = Depends(get_db)
):
    """Get all concepts for a subject"""
    query = db.query(Concept).join(Material).filter(Material.subject_id == subject_id)
    
    if core_only:
        query = query.filter(Concept.is_core_concept == 1)
    
    concepts = query.order_by(Concept.importance_score.desc()).all()
    
    return [
        ConceptResponse(
            id=c.id,
            name=c.name,
            importance_score=c.importance_score,
            frequency_count=c.frequency_count,
            is_definition=bool(c.is_definition),
            is_formula=bool(c.is_formula),
            is_core_concept=bool(c.is_core_concept),
            chapter=c.chapter
        )
        for c in concepts
    ]


@router.delete("/{material_id}")
async def delete_material(
    material_id: int,
    db: Session = Depends(get_db)
):
    """Delete a material"""
    material = db.query(Material).filter(Material.id == material_id).first()
    if not material:
        raise HTTPException(status_code=404, detail="教材不存在")
    
    db.delete(material)
    db.commit()
    
    return {"message": "教材已刪除"}
