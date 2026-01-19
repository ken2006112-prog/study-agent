"""
Study Planner Service
Generates comprehensive study plans combining 80-20 analysis and forgetting curve
"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from enum import Enum
from sqlalchemy.orm import Session

from models.subject import Subject, FamiliarityLevel
from models.material import Concept
from models.study_plan import StudyPlan, WeeklyPlan, PlanType, BlockType
from services.forgetting_curve import ForgettingCurveService, Familiarity


class TimeBlock:
    """Represents a study time block"""
    def __init__(
        self,
        day: str,
        block_type: BlockType,
        topic: str,
        duration_minutes: int,
        subject_id: int,
        concept_ids: List[int] = None,
        reason: str = ""
    ):
        self.day = day
        self.block_type = block_type
        self.topic = topic
        self.duration_minutes = duration_minutes
        self.subject_id = subject_id
        self.concept_ids = concept_ids or []
        self.reason = reason
    
    def to_dict(self) -> Dict:
        return {
            "day": self.day,
            "type": self.block_type.value,
            "topic": self.topic,
            "duration": self.duration_minutes,
            "subject_id": self.subject_id,
            "concept_ids": self.concept_ids,
            "reason": self.reason
        }


class StudyPlannerService:
    """
    Service for generating comprehensive study plans
    
    Combines:
    - Subject risk assessment
    - 80-20 concept prioritization  
    - Forgetting curve review scheduling
    - Time allocation optimization
    """
    
    # Default ratios
    DEFAULT_LEARN_RATIO = 0.40
    DEFAULT_REVIEW_RATIO = 0.35
    DEFAULT_PRACTICE_RATIO = 0.25
    
    # Days of the week
    DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    
    def __init__(self, db: Session):
        self.db = db
        self.forgetting_curve = ForgettingCurveService()
    
    def generate_semester_plan(
        self,
        subjects: List[Subject],
        weekly_hours: float,
        blocked_times: List[str] = None,
        study_start_date: datetime = None
    ) -> Dict[str, Any]:
        """
        Generate a complete semester study plan
        
        Returns:
        {
            "macro_plan": {...},
            "weekly_template": {...},
            "review_schedule": {...},
            "ai_explanation": "...",
            "adjustable_parameters": {...}
        }
        """
        if not study_start_date:
            study_start_date = datetime.utcnow()
        
        # Step 1: Calculate time allocation per subject
        allocations = self._calculate_time_allocations(subjects, weekly_hours)
        
        # Step 2: Generate macro plan
        macro_plan = self._generate_macro_plan(subjects, allocations)
        
        # Step 3: Generate weekly template
        weekly_template = self._generate_weekly_template(
            subjects, allocations, blocked_times
        )
        
        # Step 4: Integrate review schedule for core concepts
        core_concepts = self._get_all_core_concepts(subjects)
        review_schedule = self._integrate_reviews(
            subjects, core_concepts, study_start_date
        )
        
        # Step 5: Generate comprehensive explanation
        explanation = self._generate_plan_explanation(
            subjects, allocations, weekly_hours, core_concepts
        )
        
        # Step 6: Adjustable parameters for user interaction
        adjustable = self._get_adjustable_parameters(subjects, weekly_hours)
        
        return {
            "macro_plan": macro_plan,
            "weekly_template": weekly_template,
            "review_schedule": review_schedule,
            "ai_explanation": explanation,
            "adjustable_parameters": adjustable
        }
    
    def _calculate_time_allocations(
        self, 
        subjects: List[Subject], 
        weekly_hours: float
    ) -> Dict[int, Dict]:
        """
        Allocate weekly hours to subjects based on risk
        
        Risk multipliers:
        - High risk: × 1.5
        - Medium risk: × 1.0
        - Low risk: × 0.7
        """
        # Calculate raw weights
        weights = {}
        for subject in subjects:
            if subject.risk_score >= 0.6:
                weights[subject.id] = 1.5
            elif subject.risk_score >= 0.3:
                weights[subject.id] = 1.0
            else:
                weights[subject.id] = 0.7
        
        # Normalize to get proportions
        total_weight = sum(weights.values())
        
        allocations = {}
        for subject in subjects:
            proportion = weights[subject.id] / total_weight
            hours = weekly_hours * proportion
            
            allocations[subject.id] = {
                "subject_name": subject.name,
                "weekly_hours": round(hours, 1),
                "learn_hours": round(hours * self.DEFAULT_LEARN_RATIO, 1),
                "review_hours": round(hours * self.DEFAULT_REVIEW_RATIO, 1),
                "practice_hours": round(hours * self.DEFAULT_PRACTICE_RATIO, 1),
                "risk_level": "high" if subject.risk_score >= 0.6 else (
                    "medium" if subject.risk_score >= 0.3 else "low"
                )
            }
        
        return allocations
    
    def _generate_macro_plan(
        self, 
        subjects: List[Subject], 
        allocations: Dict
    ) -> Dict:
        """Generate semester-level macro plan"""
        
        subject_plans = []
        for subject in subjects:
            alloc = allocations[subject.id]
            
            # Get core concepts count
            core_count = sum(
                1 for m in subject.materials 
                for c in m.concepts if c.is_core_concept
            ) if subject.materials else 0
            
            subject_plans.append({
                "subject_id": subject.id,
                "subject_name": subject.name,
                "risk_level": alloc["risk_level"],
                "weekly_hours": alloc["weekly_hours"],
                "core_concepts_count": core_count,
                "learn_ratio": self.DEFAULT_LEARN_RATIO,
                "review_ratio": self.DEFAULT_REVIEW_RATIO,
                "practice_ratio": self.DEFAULT_PRACTICE_RATIO,
                "midterm_date": subject.midterm_date.isoformat() if subject.midterm_date else None,
                "final_date": subject.final_date.isoformat() if subject.final_date else None
            })
        
        # Sort by risk (high first)
        subject_plans.sort(key=lambda x: -{"high": 3, "medium": 2, "low": 1}[x["risk_level"]])
        
        return {
            "subjects": subject_plans,
            "total_weekly_hours": sum(s["weekly_hours"] for s in subject_plans)
        }
    
    def _generate_weekly_template(
        self,
        subjects: List[Subject],
        allocations: Dict,
        blocked_times: List[str] = None
    ) -> Dict:
        """
        Generate weekly study template
        
        Rules:
        - Maximum 2-3 blocks per day
        - Mix of Learn/Review/Practice
        - Balance across subjects
        """
        blocks_by_day = {day: [] for day in self.DAYS}
        
        # Distribute blocks across days
        subject_list = sorted(
            subjects, 
            key=lambda s: -s.risk_score
        )
        
        for i, subject in enumerate(subject_list):
            alloc = allocations[subject.id]
            
            # Calculate number of blocks per week
            total_minutes = alloc["weekly_hours"] * 60
            blocks_needed = max(1, int(total_minutes / 45))  # 45-min blocks
            
            # Distribute to different days
            for block_num in range(blocks_needed):
                day_index = (i + block_num) % 7
                day = self.DAYS[day_index]
                
                # Determine block type based on ratio
                if len(blocks_by_day[day]) % 3 == 0:
                    block_type = BlockType.LEARN
                elif len(blocks_by_day[day]) % 3 == 1:
                    block_type = BlockType.REVIEW
                else:
                    block_type = BlockType.PRACTICE
                
                reason = self._generate_block_reason(subject, block_type, alloc["risk_level"])
                
                block = TimeBlock(
                    day=day,
                    block_type=block_type,
                    topic=f"{subject.name}",
                    duration_minutes=45,
                    subject_id=subject.id,
                    reason=reason
                )
                
                if len(blocks_by_day[day]) < 3:  # Max 3 per day
                    blocks_by_day[day].append(block.to_dict())
        
        return {
            "days": blocks_by_day,
            "summary": {
                "total_blocks": sum(len(b) for b in blocks_by_day.values()),
                "learn_blocks": sum(
                    1 for day in blocks_by_day.values() 
                    for b in day if b["type"] == "learn"
                ),
                "review_blocks": sum(
                    1 for day in blocks_by_day.values() 
                    for b in day if b["type"] == "review"
                ),
                "practice_blocks": sum(
                    1 for day in blocks_by_day.values() 
                    for b in day if b["type"] == "practice"
                )
            }
        }
    
    def _get_all_core_concepts(self, subjects: List[Subject]) -> List[Concept]:
        """Get all core concepts from all subjects"""
        concepts = []
        for subject in subjects:
            for material in subject.materials:
                concepts.extend([c for c in material.concepts if c.is_core_concept])
        return concepts
    
    def _integrate_reviews(
        self,
        subjects: List[Subject],
        concepts: List[Concept],
        start_date: datetime
    ) -> Dict:
        """Integrate forgetting curve reviews into the schedule"""
        
        reviews_by_subject = {}
        
        for subject in subjects:
            familiarity = Familiarity(subject.familiarity_level.value)
            subject_concepts = [
                c for m in subject.materials 
                for c in m.concepts if c.is_core_concept
            ] if subject.materials else []
            
            if subject_concepts:
                reviews, _ = self.forgetting_curve.generate_bulk_schedule(
                    concepts=subject_concepts,
                    first_learned=start_date,
                    familiarity=familiarity,
                    exam_date=subject.final_date
                )
                
                reviews_by_subject[subject.id] = {
                    "subject_name": subject.name,
                    "total_reviews": len(reviews),
                    "upcoming_reviews": [
                        {
                            "concept": r.concept_name,
                            "date": r.review_date.isoformat(),
                            "review_number": r.review_number,
                            "reason": r.reason
                        }
                        for r in reviews[:10]  # First 10 reviews
                    ]
                }
        
        return reviews_by_subject
    
    def _generate_block_reason(
        self, 
        subject: Subject, 
        block_type: BlockType,
        risk_level: str
    ) -> str:
        """Generate reason for a specific study block"""
        
        type_reasons = {
            BlockType.LEARN: "學習新內容，建立基礎理解",
            BlockType.REVIEW: "複習已學內容，對抗遺忘",
            BlockType.PRACTICE: "練習題目，檢驗理解程度"
        }
        
        base = type_reasons[block_type]
        
        if risk_level == "high":
            return f"{base}。此科風險較高，需要更多投入。"
        elif block_type == BlockType.REVIEW:
            return f"{base}。根據遺忘曲線，此時複習效果最佳。"
        else:
            return base
    
    def _generate_plan_explanation(
        self,
        subjects: List[Subject],
        allocations: Dict,
        weekly_hours: float,
        core_concepts: List[Concept]
    ) -> str:
        """Generate comprehensive AI explanation"""
        
        high_risk = [s for s in subjects if s.risk_score >= 0.6]
        low_familiarity = [s for s in subjects if s.familiarity_level == FamiliarityLevel.LOW]
        
        explanation = f"""## 學習計畫說明

### 整體規劃

我根據以下資訊為你生成了這份學習計畫：
- 每週可用時間：**{weekly_hours}** 小時
- 科目數量：**{len(subjects)}** 科
- 核心概念：**{len(core_concepts)}** 個

### 時間分配原則

我使用「風險加權」來分配時間：

| 風險等級 | 時間比重 | 原因 |
|---------|---------|------|
| 高風險 | × 1.5 | 需要更多練習和複習 |
| 中風險 | × 1.0 | 正常分配 |
| 低風險 | × 0.7 | 熟悉度高，維護即可 |

"""
        
        if high_risk:
            names = ", ".join(s.name for s in high_risk)
            explanation += f"### ⚠️ 需要注意\n\n**{names}** 被標記為高風險，我安排了較多的複習時間。\n\n"
        
        explanation += """### 區塊類型說明

每週的學習安排中，我混合了三種類型：

1. **新學 (Learn)** - 40%
   - 閱讀教材、看講義
   - 建立基礎理解
   - 重點放在核心概念

2. **複習 (Review)** - 35%
   - 根據遺忘曲線安排
   - 主動回憶 > 被動閱讀
   - 高頻考點優先

3. **練習 (Practice)** - 25%
   - 做習題、練歷屆試題
   - 安排在學習/複習後
   - 用於檢驗理解

### 為什麼這樣安排？

這個計畫的核心理念是：

> **用最少的時間，在對的時機，學習最重要的內容。**

- **80-20 法則** 幫我找出最重要的 20% 概念
- **遺忘曲線** 幫我決定何時複習最有效
- **風險評估** 幫我把精力放在最需要的科目

### 調整建議

這份計畫是「保守但可執行」的起點，你可以：

1. 調整每週投入時間 → 我會重新分配比例
2. 調整科目優先順序 → 改變時間權重
3. 標記已完成的複習 → 系統會更新後續安排

"""
        
        return explanation
    
    def _get_adjustable_parameters(
        self, 
        subjects: List[Subject], 
        weekly_hours: float
    ) -> Dict:
        """Get parameters that users can adjust"""
        return {
            "weekly_hours": {
                "current": weekly_hours,
                "min": 5,
                "max": 40,
                "step": 1,
                "impact": "調整總時間會影響所有科目的學習深度"
            },
            "subjects": [
                {
                    "id": s.id,
                    "name": s.name,
                    "priority": s.priority,
                    "priority_range": [1, 5],
                    "familiarity": s.familiarity_level.value,
                    "impact": "提高優先順序會增加該科時間分配"
                }
                for s in subjects
            ],
            "ratios": {
                "learn": self.DEFAULT_LEARN_RATIO,
                "review": self.DEFAULT_REVIEW_RATIO,
                "practice": self.DEFAULT_PRACTICE_RATIO,
                "impact": "調整比例會改變學習、複習、練習的時間分配"
            }
        }
    
    def recalculate_with_adjustments(
        self,
        subjects: List[Subject],
        new_weekly_hours: float,
        new_priorities: Dict[int, int] = None,
        new_ratios: Dict[str, float] = None
    ) -> Dict:
        """
        Recalculate plan with user adjustments
        Returns updated plan with impact analysis
        """
        # Apply priority changes
        if new_priorities:
            for subject in subjects:
                if subject.id in new_priorities:
                    subject.priority = new_priorities[subject.id]
        
        # Apply ratio changes
        if new_ratios:
            self.DEFAULT_LEARN_RATIO = new_ratios.get("learn", self.DEFAULT_LEARN_RATIO)
            self.DEFAULT_REVIEW_RATIO = new_ratios.get("review", self.DEFAULT_REVIEW_RATIO)
            self.DEFAULT_PRACTICE_RATIO = new_ratios.get("practice", self.DEFAULT_PRACTICE_RATIO)
        
        # Regenerate plan
        new_plan = self.generate_semester_plan(subjects, new_weekly_hours)
        
        # Add impact analysis
        new_plan["impact_analysis"] = {
            "message": "計畫已根據你的調整重新生成",
            "changes": self._analyze_impact(subjects, new_weekly_hours)
        }
        
        return new_plan
    
    def _analyze_impact(self, subjects: List[Subject], weekly_hours: float) -> List[str]:
        """Analyze impact of changes"""
        impacts = []
        
        high_risk = [s for s in subjects if s.risk_score >= 0.6]
        if high_risk:
            avg_hours = weekly_hours / len(subjects) if subjects else 0
            if avg_hours < 3:
                impacts.append(f"⚠️ 平均每科不足 3 小時，高風險科目可能準備不足")
        
        return impacts
