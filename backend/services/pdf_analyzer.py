"""
PDF Analyzer Service
Handles PDF parsing and 80-20 concept analysis
"""
import re
from typing import List, Dict, Tuple, Optional
from collections import Counter
from sqlalchemy.orm import Session
import fitz  # PyMuPDF

from models.material import Material, Concept, MaterialType


class PDFAnalyzer:
    """Service for analyzing PDF materials and exam papers"""
    
    # Keywords that indicate important concepts
    DEFINITION_MARKERS = [
        "定義", "definition", "是指", "是一種", "意思是",
        "def:", "define", "refers to", "means"
    ]
    
    FORMULA_MARKERS = [
        "公式", "formula", "=", "方程式", "equation",
        "∑", "∫", "∂", "→", "∝"
    ]
    
    HEADING_PATTERNS = [
        r'^第[一二三四五六七八九十\d]+[章節]',  # Chinese chapter markers
        r'^Chapter\s*\d+',  # English chapters
        r'^\d+\.\s+\S+',  # Numbered sections
        r'^[一二三四五六七八九十]+[、.]\s*\S+',  # Chinese numbered lists
    ]
    
    def __init__(self, db: Session):
        self.db = db
    
    def extract_text_from_pdf(self, file_content: bytes) -> Tuple[str, int]:
        """
        Extract text from PDF file
        Returns: (text_content, page_count)
        """
        try:
            doc = fitz.open(stream=file_content, filetype="pdf")
            text_content = ""
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                text_content += f"\n--- Page {page_num + 1} ---\n"
                text_content += page.get_text()
            
            page_count = len(doc)
            doc.close()
            
            return text_content, page_count
        except Exception as e:
            raise ValueError(f"Failed to parse PDF: {str(e)}")
    
    def analyze_material(self, material: Material) -> List[Concept]:
        """
        Analyze a material document and extract concepts
        """
        if not material.content_text:
            return []
        
        concepts = []
        text = material.content_text
        
        # Extract chapters/sections
        chapters = self._extract_chapters(text)
        
        # Extract potential concepts
        raw_concepts = self._extract_concepts(text)
        
        # Identify definitions and formulas
        for concept_name, context in raw_concepts:
            concept = Concept(
                material_id=material.id,
                name=concept_name,
                chapter=self._find_chapter(concept_name, chapters),
                is_definition=1 if self._is_definition(context) else 0,
                is_formula=1 if self._is_formula(context) else 0
            )
            concepts.append(concept)
        
        return concepts
    
    def analyze_exam(self, exam_material: Material) -> Dict[str, int]:
        """
        Analyze exam paper to count concept frequencies
        Returns: {concept_name: frequency_count}
        """
        if not exam_material.content_text:
            return {}
        
        text = exam_material.content_text.lower()
        
        # Extract keywords from exam
        keywords = self._extract_keywords(text)
        
        # Count frequencies
        word_counts = Counter(keywords)
        
        return dict(word_counts.most_common(50))
    
    def calculate_8020_scores(
        self, 
        material_concepts: List[Concept], 
        exam_frequencies: Dict[str, int]
    ) -> List[Concept]:
        """
        Apply 80-20 rule to rank concepts by importance
        
        Scoring formula:
        Score = (exam_frequency * 3) + (is_definition * 2) + (is_formula * 2)
        
        Top 20% are marked as core concepts
        """
        for concept in material_concepts:
            # Find matching exam frequency
            concept_lower = concept.name.lower()
            freq = 0
            for exam_term, count in exam_frequencies.items():
                if exam_term in concept_lower or concept_lower in exam_term:
                    freq = max(freq, count)
            
            # Calculate importance score
            concept.calculate_importance(freq)
        
        # Sort by importance and mark top 20%
        sorted_concepts = sorted(
            material_concepts, 
            key=lambda c: c.importance_score, 
            reverse=True
        )
        
        top_20_count = max(1, len(sorted_concepts) // 5)
        
        for i, concept in enumerate(sorted_concepts):
            if i < top_20_count:
                concept.is_core_concept = 1
        
        return sorted_concepts
    
    def _extract_chapters(self, text: str) -> List[Dict[str, str]]:
        """Extract chapter/section headings"""
        chapters = []
        lines = text.split('\n')
        
        for line in lines:
            line = line.strip()
            for pattern in self.HEADING_PATTERNS:
                if re.match(pattern, line, re.IGNORECASE):
                    chapters.append({
                        "title": line,
                        "content_preview": ""
                    })
                    break
        
        return chapters
    
    def _extract_concepts(self, text: str) -> List[Tuple[str, str]]:
        """
        Extract potential concept names and their context
        Returns: [(concept_name, context_text), ...]
        """
        concepts = []
        
        # Pattern 1: Terms in parentheses after Chinese text
        pattern1 = r'([^(（\s]+)[（(]([A-Za-z\s]+)[)）]'
        for match in re.finditer(pattern1, text):
            chinese = match.group(1).strip()
            english = match.group(2).strip()
            if len(chinese) >= 2 and len(english) >= 3:
                # Get surrounding context
                start = max(0, match.start() - 50)
                end = min(len(text), match.end() + 50)
                context = text[start:end]
                concepts.append((f"{chinese} ({english})", context))
        
        # Pattern 2: Bold/emphasized terms (indicated by repeating characters or quotes)
        pattern2 = r'[「「『《]([^」」』》]+)[」」』》]'
        for match in re.finditer(pattern2, text):
            term = match.group(1).strip()
            if 2 <= len(term) <= 20:
                start = max(0, match.start() - 50)
                end = min(len(text), match.end() + 50)
                context = text[start:end]
                concepts.append((term, context))
        
        # Pattern 3: Numbered definitions
        pattern3 = r'(?:定義|Definition)\s*[：:]\s*([^\n。.]+)'
        for match in re.finditer(pattern3, text, re.IGNORECASE):
            term = match.group(1).strip()[:50]
            start = max(0, match.start() - 50)
            end = min(len(text), match.end() + 50)
            context = text[start:end]
            concepts.append((term, context))
        
        # Deduplicate
        seen = set()
        unique_concepts = []
        for name, context in concepts:
            if name not in seen:
                seen.add(name)
                unique_concepts.append((name, context))
        
        return unique_concepts[:100]  # Limit to 100 concepts
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text"""
        # Remove common words and punctuation
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        
        # Split into words
        words = text.split()
        
        # Filter by length (keep meaningful terms)
        keywords = [w for w in words if len(w) >= 2]
        
        # For Chinese text, also extract consecutive characters
        chinese_pattern = r'[\u4e00-\u9fff]{2,6}'
        chinese_terms = re.findall(chinese_pattern, text)
        keywords.extend(chinese_terms)
        
        return keywords
    
    def _is_definition(self, context: str) -> bool:
        """Check if context indicates a definition"""
        context_lower = context.lower()
        return any(marker in context_lower for marker in self.DEFINITION_MARKERS)
    
    def _is_formula(self, context: str) -> bool:
        """Check if context indicates a formula"""
        return any(marker in context for marker in self.FORMULA_MARKERS)
    
    def _find_chapter(self, concept_name: str, chapters: List[Dict]) -> Optional[str]:
        """Find which chapter a concept belongs to (simplified)"""
        if chapters:
            return chapters[0]["title"]  # Simplified: return first chapter
        return None


def create_analysis_summary(concepts: List[Concept]) -> Dict:
    """Create a summary of the 80-20 analysis"""
    core_concepts = [c for c in concepts if c.is_core_concept]
    
    return {
        "total_concepts": len(concepts),
        "core_concepts_count": len(core_concepts),
        "core_concepts": [
            {
                "name": c.name,
                "importance_score": c.importance_score,
                "is_definition": bool(c.is_definition),
                "is_formula": bool(c.is_formula),
                "exam_frequency": c.frequency_count
            }
            for c in core_concepts
        ],
        "ai_explanation": _generate_8020_explanation(concepts, core_concepts)
    }


def _generate_8020_explanation(all_concepts: List[Concept], core_concepts: List[Concept]) -> str:
    """Generate AI explanation for 80-20 analysis"""
    
    definition_count = sum(1 for c in core_concepts if c.is_definition)
    formula_count = sum(1 for c in core_concepts if c.is_formula)
    high_freq_count = sum(1 for c in core_concepts if c.frequency_count >= 2)
    
    explanation = f"""## 80-20 分析結果

我從教材中識別出 **{len(all_concepts)}** 個概念，並根據以下規則找出最重要的 **{len(core_concepts)}** 個（約 20%）：

### 評分依據

1. **歷屆試題出現頻率** × 3 分
2. **是否為定義/原理** × 2 分  
3. **是否為公式/方程式** × 2 分

### 核心概念特徵

"""
    
    if high_freq_count > 0:
        explanation += f"- 🔥 **{high_freq_count}** 個概念在歷屆試題中多次出現\n"
    if definition_count > 0:
        explanation += f"- 📝 **{definition_count}** 個是基礎定義/原理\n"
    if formula_count > 0:
        explanation += f"- 🔢 **{formula_count}** 個包含公式/方程式\n"
    
    explanation += """
### 建議

專注於這些核心概念可以幫助你用較少的時間掌握考試的重點。
我會根據這些概念的重要性，在學習計畫中安排適當的複習頻率。
"""
    
    return explanation
