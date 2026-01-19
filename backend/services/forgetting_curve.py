"""
Forgetting Curve Service
Implements Ebbinghaus-inspired spaced repetition scheduling
"""
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from models.study_plan import ReviewSchedule
from models.material import Concept


class Familiarity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class ReviewEvent:
    """Represents a scheduled review event"""
    concept_id: int
    concept_name: str
    review_date: datetime
    review_number: int  # 1st, 2nd, 3rd... review
    is_high_importance: bool
    reason: str


class ForgettingCurveService:
    """
    Service implementing Ebbinghaus forgetting curve for review scheduling
    
    Base intervals (days): 1, 3, 7, 14, 30
    
    Adjustments:
    - Low familiarity: intervals × 0.7 (more frequent)
    - High familiarity: intervals × 1.3 (less frequent)
    - High importance: add extra review at day 2
    - Near exam: compress all remaining intervals
    """
    
    # Base review intervals in days (Ebbinghaus-inspired)
    BASE_INTERVALS = [1, 3, 7, 14, 30]
    
    # Familiarity multipliers
    FAMILIARITY_MULTIPLIERS = {
        Familiarity.LOW: 0.7,
        Familiarity.MEDIUM: 1.0,
        Familiarity.HIGH: 1.3
    }
    
    def __init__(self):
        pass
    
    def calculate_review_schedule(
        self,
        concept: Concept,
        first_learned: datetime,
        familiarity: Familiarity,
        exam_date: Optional[datetime] = None,
        importance_threshold: float = 70.0
    ) -> List[ReviewEvent]:
        """
        Calculate the review schedule for a single concept
        
        Returns: List of ReviewEvent objects
        """
        multiplier = self.FAMILIARITY_MULTIPLIERS[familiarity]
        is_high_importance = concept.importance_score >= importance_threshold
        
        reviews = []
        current_date = first_learned
        intervals = self._get_adjusted_intervals(multiplier, is_high_importance)
        
        # Compress if near exam
        if exam_date:
            days_until_exam = (exam_date - first_learned).days
            if days_until_exam < 30:
                intervals = self._compress_intervals(intervals, days_until_exam)
        
        for i, interval in enumerate(intervals):
            review_date = current_date + timedelta(days=interval)
            
            # Don't schedule beyond exam
            if exam_date and review_date > exam_date:
                break
            
            reason = self._generate_review_reason(i, interval, is_high_importance, familiarity)
            
            reviews.append(ReviewEvent(
                concept_id=concept.id,
                concept_name=concept.name,
                review_date=review_date,
                review_number=i + 1,
                is_high_importance=is_high_importance,
                reason=reason
            ))
            
            current_date = review_date
        
        return reviews
    
    def _get_adjusted_intervals(self, multiplier: float, is_high_importance: bool) -> List[int]:
        """Get intervals adjusted by familiarity and importance"""
        intervals = [max(1, int(i * multiplier)) for i in self.BASE_INTERVALS]
        
        # Add extra early review for high importance concepts
        if is_high_importance and 2 not in intervals:
            intervals.insert(1, 2)
        
        return intervals
    
    def _compress_intervals(self, intervals: List[int], days_available: int) -> List[int]:
        """Compress intervals when exam is approaching"""
        if days_available <= 0:
            return [1]  # Just one review tomorrow
        
        total_days = sum(intervals)
        if total_days <= days_available:
            return intervals  # No compression needed
        
        # Compress by ratio
        ratio = days_available / total_days * 0.8  # Keep 20% buffer
        compressed = [max(1, int(i * ratio)) for i in intervals]
        
        # Ensure they fit
        cumulative = 0
        result = []
        for interval in compressed:
            if cumulative + interval <= days_available:
                result.append(interval)
                cumulative += interval
            else:
                break
        
        return result if result else [1]
    
    def _generate_review_reason(
        self, 
        review_index: int, 
        interval: int, 
        is_high_importance: bool,
        familiarity: Familiarity
    ) -> str:
        """Generate human-readable reason for this review"""
        
        ordinal = ["第一次", "第二次", "第三次", "第四次", "第五次", "第六次"]
        review_ordinal = ordinal[min(review_index, 5)]
        
        base_reason = f"{review_ordinal}複習，距離上次學習 {interval} 天"
        
        explanations = []
        
        if is_high_importance:
            explanations.append("此概念為核心重點，需要更多鞏固")
        
        if familiarity == Familiarity.LOW:
            explanations.append("熟悉度較低，間隔較短以加強記憶")
        elif familiarity == Familiarity.HIGH:
            explanations.append("熟悉度較高，間隔稍長但仍需複習")
        
        if review_index == 0:
            explanations.append("根據遺忘曲線，學習後 24 小時內記憶衰退最快")
        elif review_index == 2:
            explanations.append("一週後的複習能將資訊轉入長期記憶")
        
        if explanations:
            return f"{base_reason}。{explanations[0]}"
        return base_reason
    
    def generate_bulk_schedule(
        self,
        concepts: List[Concept],
        first_learned: datetime,
        familiarity: Familiarity,
        exam_date: Optional[datetime] = None
    ) -> Tuple[List[ReviewEvent], str]:
        """
        Generate review schedule for multiple concepts
        
        Returns: (list of review events, AI explanation)
        """
        all_reviews = []
        
        for concept in concepts:
            reviews = self.calculate_review_schedule(
                concept=concept,
                first_learned=first_learned,
                familiarity=familiarity,
                exam_date=exam_date
            )
            all_reviews.extend(reviews)
        
        # Sort by date
        all_reviews.sort(key=lambda r: r.review_date)
        
        # Generate explanation
        explanation = self._generate_bulk_explanation(concepts, all_reviews, familiarity, exam_date)
        
        return all_reviews, explanation
    
    def _generate_bulk_explanation(
        self,
        concepts: List[Concept],
        reviews: List[ReviewEvent],
        familiarity: Familiarity,
        exam_date: Optional[datetime]
    ) -> str:
        """Generate AI explanation for the entire review schedule"""
        
        high_importance_count = len([c for c in concepts if c.importance_score >= 70])
        total_reviews = len(reviews)
        
        # Group by date
        reviews_by_date = {}
        for r in reviews:
            date_str = r.review_date.strftime("%Y-%m-%d")
            reviews_by_date[date_str] = reviews_by_date.get(date_str, 0) + 1
        
        max_daily = max(reviews_by_date.values()) if reviews_by_date else 0
        
        explanation = f"""## 遺忘曲線複習計畫

### 計畫概要

- 📚 共 **{len(concepts)}** 個概念需要複習
- 🎯 其中 **{high_importance_count}** 個為核心重點（80-20 分析結果）
- 📅 預計 **{total_reviews}** 次複習事件
- ⏰ 單日最多 **{max_daily}** 個概念

### 排程邏輯

根據 **Ebbinghaus 遺忘曲線**，我安排了以下複習間隔：

1. **短期複習**（1-3 天）：對抗快速遺忘
2. **中期複習**（7-14 天）：鞏固記憶
3. **長期複習**（30 天）：維持長期記憶

"""
        
        familiarity_text = {
            Familiarity.LOW: "由於整體熟悉度較低，複習間隔已縮短 30%。",
            Familiarity.MEDIUM: "複習間隔維持標準設定。",
            Familiarity.HIGH: "由於整體熟悉度較高，複習間隔已延長 30%。"
        }
        
        explanation += f"### 個人化調整\n\n{familiarity_text[familiarity]}\n\n"
        
        if exam_date:
            days_until = (exam_date - datetime.utcnow()).days
            explanation += f"### 考試壓力\n\n距離考試還有 **{days_until}** 天"
            if days_until < 30:
                explanation += "，複習間隔已適當壓縮。"
            else:
                explanation += "，時間充裕。"
            explanation += "\n\n"
        
        explanation += """### 建議

- 每次複習不需要重新閱讀全部內容
- 嘗試「主動回憶」：先試著想起內容，再查看答案
- 如果某個概念仍感困難，可以手動增加複習次數
"""
        
        return explanation


def create_review_schedule_db(
    db_session,
    concept: Concept,
    reviews: List[ReviewEvent]
) -> ReviewSchedule:
    """Create a ReviewSchedule database record"""
    
    schedule = ReviewSchedule(
        concept_id=concept.id,
        first_learned=datetime.utcnow(),
        scheduled_reviews=[r.review_date.isoformat() for r in reviews],
        completed_reviews=[],
        next_review=reviews[0].review_date if reviews else None
    )
    
    db_session.add(schedule)
    return schedule
