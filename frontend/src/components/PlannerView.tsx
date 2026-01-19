'use client';

import { useState, useEffect } from 'react';
import { StudyPlan, plannerApi } from '@/lib/api';

interface PlannerViewProps {
    weeklyHours: number;
    onHoursChange: (hours: number) => void;
}

export default function PlannerView({ weeklyHours, onHoursChange }: PlannerViewProps) {
    const [plan, setPlan] = useState<StudyPlan | null>(null);
    const [isLoading, setIsLoading] = useState(false);
    const [activeTab, setActiveTab] = useState<'macro' | 'weekly' | 'review'>('macro');

    const loadPlan = async () => {
        setIsLoading(true);
        try {
            const generatedPlan = await plannerApi.generate(weeklyHours);
            setPlan(generatedPlan);
        } catch (error) {
            console.error('Failed to generate plan:', error);
        }
        setIsLoading(false);
    };

    useEffect(() => {
        loadPlan();
    }, []);

    const handleHoursChange = async (newHours: number) => {
        onHoursChange(newHours);
        setIsLoading(true);
        try {
            const adjustedPlan = await plannerApi.adjust({ weekly_hours: newHours });
            setPlan(adjustedPlan);
        } catch (error) {
            console.error('Failed to adjust plan:', error);
        }
        setIsLoading(false);
    };

    const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    const DAY_NAMES: Record<string, string> = {
        Mon: '週一',
        Tue: '週二',
        Wed: '週三',
        Thu: '週四',
        Fri: '週五',
        Sat: '週六',
        Sun: '週日',
    };

    const BLOCK_COLORS: Record<string, string> = {
        learn: 'bg-blue-600',
        review: 'bg-purple-600',
        practice: 'bg-green-600',
    };

    const BLOCK_LABELS: Record<string, string> = {
        learn: '新學',
        review: '複習',
        practice: '練習',
    };

    if (isLoading || !plan) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="text-center text-gray-400">
                    <div className="animate-spin text-4xl mb-4">⚙️</div>
                    <p>正在生成學習計畫...</p>
                </div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Header with Time Slider */}
            <div className="bg-gray-900 rounded-2xl p-6">
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-xl font-semibold text-white">📅 學習計畫</h2>
                    <div className="flex items-center gap-4">
                        <span className="text-gray-400">每週時間：</span>
                        <input
                            type="range"
                            min="5"
                            max="40"
                            value={weeklyHours}
                            onChange={(e) => handleHoursChange(Number(e.target.value))}
                            className="w-32 accent-blue-600"
                        />
                        <span className="text-white font-medium w-20">{weeklyHours} 小時</span>
                    </div>
                </div>

                {/* Tabs */}
                <div className="flex gap-2 border-b border-gray-700 pb-4">
                    <button
                        onClick={() => setActiveTab('macro')}
                        className={`px-4 py-2 rounded-lg font-medium transition-colors ${activeTab === 'macro'
                                ? 'bg-blue-600 text-white'
                                : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
                            }`}
                    >
                        📊 學期總覽
                    </button>
                    <button
                        onClick={() => setActiveTab('weekly')}
                        className={`px-4 py-2 rounded-lg font-medium transition-colors ${activeTab === 'weekly'
                                ? 'bg-blue-600 text-white'
                                : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
                            }`}
                    >
                        🗓 每週計畫
                    </button>
                    <button
                        onClick={() => setActiveTab('review')}
                        className={`px-4 py-2 rounded-lg font-medium transition-colors ${activeTab === 'review'
                                ? 'bg-blue-600 text-white'
                                : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
                            }`}
                    >
                        🔄 複習排程
                    </button>
                </div>
            </div>

            {/* Macro Plan View */}
            {activeTab === 'macro' && (
                <div className="bg-gray-900 rounded-2xl p-6 space-y-6">
                    <h3 className="text-lg font-semibold text-white">學期總覽</h3>

                    {/* Subject Cards */}
                    <div className="grid gap-4">
                        {plan.macro_plan.subjects.map((subject: any) => (
                            <div
                                key={subject.subject_id}
                                className="p-4 bg-gray-800 rounded-xl flex items-center justify-between"
                            >
                                <div className="flex items-center gap-4">
                                    <span
                                        className={`w-3 h-3 rounded-full ${subject.risk_level === 'high' ? 'bg-red-500' :
                                                subject.risk_level === 'medium' ? 'bg-yellow-500' : 'bg-green-500'
                                            }`}
                                    />
                                    <div>
                                        <p className="text-white font-medium">{subject.subject_name}</p>
                                        <p className="text-sm text-gray-400">
                                            核心概念: {subject.core_concepts_count} 個
                                        </p>
                                    </div>
                                </div>
                                <div className="text-right">
                                    <p className="text-white font-medium">{subject.weekly_hours} 小時/週</p>
                                    <p className="text-sm text-gray-400">
                                        {subject.risk_level === 'high' ? '⚠️ 高風險' :
                                            subject.risk_level === 'medium' ? '📌 中風險' : '✅ 低風險'}
                                    </p>
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Total */}
                    <div className="p-4 bg-blue-900/30 rounded-xl">
                        <p className="text-blue-300 font-medium">
                            總計：每週 {plan.macro_plan.total_weekly_hours.toFixed(1)} 小時
                        </p>
                    </div>
                </div>
            )}

            {/* Weekly View */}
            {activeTab === 'weekly' && (
                <div className="bg-gray-900 rounded-2xl p-6 space-y-6">
                    <div className="flex items-center justify-between">
                        <h3 className="text-lg font-semibold text-white">每週計畫模板</h3>
                        <div className="flex gap-3">
                            <span className="flex items-center gap-1 text-sm text-gray-400">
                                <span className="w-3 h-3 rounded bg-blue-600"></span>新學
                            </span>
                            <span className="flex items-center gap-1 text-sm text-gray-400">
                                <span className="w-3 h-3 rounded bg-purple-600"></span>複習
                            </span>
                            <span className="flex items-center gap-1 text-sm text-gray-400">
                                <span className="w-3 h-3 rounded bg-green-600"></span>練習
                            </span>
                        </div>
                    </div>

                    {/* Calendar Grid */}
                    <div className="grid grid-cols-7 gap-2">
                        {DAYS.map((day) => (
                            <div key={day} className="space-y-2">
                                <p className="text-center text-gray-400 text-sm font-medium">
                                    {DAY_NAMES[day]}
                                </p>
                                <div className="space-y-2 min-h-32">
                                    {(plan.weekly_template.days[day] || []).map((block: any, i: number) => (
                                        <div
                                            key={i}
                                            className={`p-2 rounded-lg ${BLOCK_COLORS[block.type]} text-white text-xs`}
                                        >
                                            <p className="font-medium truncate">{block.topic}</p>
                                            <p className="opacity-70">{block.duration}分鐘</p>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Summary Stats */}
                    <div className="grid grid-cols-3 gap-4">
                        <div className="p-4 bg-blue-900/30 rounded-xl text-center">
                            <p className="text-2xl font-bold text-blue-300">
                                {plan.weekly_template.summary.learn_blocks}
                            </p>
                            <p className="text-sm text-blue-400">新學區塊</p>
                        </div>
                        <div className="p-4 bg-purple-900/30 rounded-xl text-center">
                            <p className="text-2xl font-bold text-purple-300">
                                {plan.weekly_template.summary.review_blocks}
                            </p>
                            <p className="text-sm text-purple-400">複習區塊</p>
                        </div>
                        <div className="p-4 bg-green-900/30 rounded-xl text-center">
                            <p className="text-2xl font-bold text-green-300">
                                {plan.weekly_template.summary.practice_blocks}
                            </p>
                            <p className="text-sm text-green-400">練習區塊</p>
                        </div>
                    </div>
                </div>
            )}

            {/* Review Schedule View */}
            {activeTab === 'review' && (
                <div className="bg-gray-900 rounded-2xl p-6 space-y-6">
                    <h3 className="text-lg font-semibold text-white">🔄 遺忘曲線複習排程</h3>

                    {Object.keys(plan.review_schedule).length > 0 ? (
                        <div className="space-y-4">
                            {Object.entries(plan.review_schedule).map(([subjectId, data]: [string, any]) => (
                                <div key={subjectId} className="p-4 bg-gray-800 rounded-xl">
                                    <div className="flex items-center justify-between mb-3">
                                        <p className="text-white font-medium">{data.subject_name}</p>
                                        <span className="text-sm text-purple-300">
                                            {data.total_reviews} 次複習
                                        </span>
                                    </div>
                                    <div className="space-y-2">
                                        {(data.upcoming_reviews || []).slice(0, 5).map((review: any, i: number) => (
                                            <div
                                                key={i}
                                                className="flex items-center justify-between text-sm p-2 bg-gray-700/50 rounded-lg"
                                            >
                                                <div className="flex items-center gap-2">
                                                    <span className="text-purple-400">#{review.review_number}</span>
                                                    <span className="text-gray-300">{review.concept}</span>
                                                </div>
                                                <div className="text-gray-400">
                                                    {new Date(review.date).toLocaleDateString('zh-TW')}
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="text-center py-8 text-gray-500">
                            <p className="text-4xl mb-2">📤</p>
                            <p>尚無複習排程</p>
                            <p className="text-sm mt-1">請先上傳教材並完成 80-20 分析</p>
                        </div>
                    )}
                </div>
            )}

            {/* AI Explanation */}
            <div className="bg-gray-900 rounded-2xl p-6">
                <h3 className="text-lg font-semibold text-white mb-4">🤖 AI 說明</h3>
                <div className="prose prose-invert prose-sm max-w-none">
                    <pre className="whitespace-pre-wrap font-sans text-gray-300 text-sm">
                        {plan.ai_explanation}
                    </pre>
                </div>
            </div>
        </div>
    );
}
