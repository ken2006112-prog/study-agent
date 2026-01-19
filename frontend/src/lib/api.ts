const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface Subject {
    id: number;
    name: string;
    familiarity: string;
    risk_score: number;
    priority: number;
    midterm_date?: string;
    final_date?: string;
}

export interface Concept {
    id: number;
    name: string;
    importance_score: number;
    frequency_count: number;
    is_definition: boolean;
    is_formula: boolean;
    is_core_concept: boolean;
    chapter?: string;
}

export interface Material {
    id: number;
    filename: string;
    material_type: string;
    total_pages: number;
    is_analyzed: boolean;
    concepts_count: number;
}

export interface RiskOverview {
    overall_risk: string;
    high_risk_subjects: string[];
    medium_risk_subjects: string[];
    low_risk_subjects: string[];
    recommendations: string[];
    ai_explanation: string;
}

export interface StudyPlan {
    macro_plan: {
        subjects: any[];
        total_weekly_hours: number;
    };
    weekly_template: {
        days: Record<string, any[]>;
        summary: {
            total_blocks: number;
            learn_blocks: number;
            review_blocks: number;
            practice_blocks: number;
        };
    };
    review_schedule: Record<string, any>;
    ai_explanation: string;
    adjustable_parameters: any;
}

// Onboarding API
export const onboardingApi = {
    getState: async () => {
        const res = await fetch(`${API_BASE}/onboarding/state`);
        return res.json();
    },

    setupSemester: async (data: {
        semester_start: string;
        semester_end: string;
        weekly_available_hours: number;
        blocked_times?: string[];
    }) => {
        const res = await fetch(`${API_BASE}/onboarding/semester`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
        return res.json();
    },

    createSubjects: async (subjects: {
        name: string;
        familiarity: string;
        priority: number;
        midterm_date?: string;
        final_date?: string;
    }[]) => {
        const res = await fetch(`${API_BASE}/onboarding/subjects`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ subjects }),
        });
        return res.json();
    },

    complete: async (): Promise<RiskOverview> => {
        const res = await fetch(`${API_BASE}/onboarding/complete`, {
            method: 'POST',
        });
        return res.json();
    },

    reset: async () => {
        const res = await fetch(`${API_BASE}/onboarding/reset`, {
            method: 'DELETE',
        });
        return res.json();
    },
};

// Materials API
export const materialsApi = {
    upload: async (subjectId: number, file: File, materialType: string) => {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('material_type', materialType);

        const res = await fetch(`${API_BASE}/materials/upload/${subjectId}`, {
            method: 'POST',
            body: formData,
        });
        return res.json();
    },

    analyze: async (materialId: number) => {
        const res = await fetch(`${API_BASE}/materials/analyze/${materialId}`, {
            method: 'POST',
        });
        return res.json();
    },

    getSubjectMaterials: async (subjectId: number): Promise<Material[]> => {
        const res = await fetch(`${API_BASE}/materials/subject/${subjectId}`);
        return res.json();
    },

    getSubjectConcepts: async (subjectId: number, coreOnly = false): Promise<Concept[]> => {
        const res = await fetch(
            `${API_BASE}/materials/concepts/${subjectId}?core_only=${coreOnly}`
        );
        return res.json();
    },

    delete: async (materialId: number) => {
        const res = await fetch(`${API_BASE}/materials/${materialId}`, {
            method: 'DELETE',
        });
        return res.json();
    },
};

// Planner API
export const plannerApi = {
    generate: async (
        weeklyHours: number,
        blockedTimes: string[] = [],
        startDate?: string
    ): Promise<StudyPlan> => {
        const res = await fetch(`${API_BASE}/planner/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                weekly_hours: weeklyHours,
                blocked_times: blockedTimes,
                start_date: startDate,
            }),
        });
        return res.json();
    },

    adjust: async (params: {
        weekly_hours?: number;
        priorities?: Record<number, number>;
        ratios?: { learn?: number; review?: number; practice?: number };
    }): Promise<StudyPlan> => {
        const res = await fetch(`${API_BASE}/planner/adjust`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(params),
        });
        return res.json();
    },

    getImpact: async (weeklyHours: number) => {
        const res = await fetch(`${API_BASE}/planner/impact?weekly_hours=${weeklyHours}`);
        return res.json();
    },

    getReviewCalendar: async (daysAhead = 14) => {
        const res = await fetch(`${API_BASE}/planner/review-calendar?days_ahead=${daysAhead}`);
        return res.json();
    },
};
