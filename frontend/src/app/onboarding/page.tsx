'use client';

import { useState } from 'react';
import OnboardingChat from '@/components/OnboardingChat';
import RiskIndicator from '@/components/RiskIndicator';
import FileUploader from '@/components/FileUploader';
import PlannerView from '@/components/PlannerView';
import { Subject, RiskOverview, Concept } from '@/lib/api';

type AppState = 'onboarding' | 'materials' | 'planner';

export default function OnboardingPage() {
    const [appState, setAppState] = useState<AppState>('onboarding');
    const [subjects, setSubjects] = useState<Subject[]>([]);
    const [riskOverview, setRiskOverview] = useState<RiskOverview | null>(null);
    const [selectedSubjectId, setSelectedSubjectId] = useState<number | null>(null);
    const [weeklyHours, setWeeklyHours] = useState(20);
    const [concepts, setConcepts] = useState<Concept[]>([]);

    const handleOnboardingComplete = (newSubjects: Subject[], newRiskOverview: RiskOverview) => {
        setSubjects(newSubjects);
        setRiskOverview(newRiskOverview);
        if (newSubjects.length > 0) {
            setSelectedSubjectId(newSubjects[0].id);
        }
        setAppState('materials');
    };

    const handleConceptsUpdate = (newConcepts: Concept[]) => {
        setConcepts(prev => [...prev, ...newConcepts]);
    };

    return (
        <div className="min-h-screen bg-gray-950">
            {/* Navigation */}
            <nav className="border-b border-gray-800 bg-gray-900/50 backdrop-blur-sm sticky top-0 z-50">
                <div className="max-w-7xl mx-auto px-4 py-4">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <span className="text-2xl">🧠</span>
                            <span className="text-xl font-bold text-white">Study Agent</span>
                            <span className="px-2 py-1 bg-purple-600/20 text-purple-300 text-xs rounded-full">
                                Phase 1.5
                            </span>
                        </div>

                        {/* Step Indicator */}
                        <div className="flex items-center gap-6">
                            <button
                                onClick={() => setAppState('onboarding')}
                                className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${appState === 'onboarding'
                                        ? 'bg-blue-600 text-white'
                                        : 'text-gray-400 hover:text-white'
                                    }`}
                            >
                                <span>1️⃣</span>
                                <span>初始化</span>
                            </button>
                            <button
                                onClick={() => subjects.length > 0 && setAppState('materials')}
                                disabled={subjects.length === 0}
                                className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${appState === 'materials'
                                        ? 'bg-blue-600 text-white'
                                        : subjects.length > 0
                                            ? 'text-gray-400 hover:text-white'
                                            : 'text-gray-600 cursor-not-allowed'
                                    }`}
                            >
                                <span>2️⃣</span>
                                <span>教材分析</span>
                            </button>
                            <button
                                onClick={() => subjects.length > 0 && setAppState('planner')}
                                disabled={subjects.length === 0}
                                className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-colors ${appState === 'planner'
                                        ? 'bg-blue-600 text-white'
                                        : subjects.length > 0
                                            ? 'text-gray-400 hover:text-white'
                                            : 'text-gray-600 cursor-not-allowed'
                                    }`}
                            >
                                <span>3️⃣</span>
                                <span>學習計畫</span>
                            </button>
                        </div>
                    </div>
                </div>
            </nav>

            {/* Main Content */}
            <main className="max-w-7xl mx-auto px-4 py-8">
                {/* Onboarding State */}
                {appState === 'onboarding' && (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                        <div className="bg-gray-900 rounded-2xl overflow-hidden h-[600px]">
                            <OnboardingChat onComplete={handleOnboardingComplete} />
                        </div>
                        <div>
                            {riskOverview ? (
                                <RiskIndicator riskOverview={riskOverview} />
                            ) : (
                                <div className="bg-gray-900 rounded-2xl p-8 h-full flex items-center justify-center">
                                    <div className="text-center text-gray-500">
                                        <p className="text-6xl mb-4">📊</p>
                                        <p className="text-lg">完成初始化後</p>
                                        <p>這裡會顯示風險分析結果</p>
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>
                )}

                {/* Materials State */}
                {appState === 'materials' && (
                    <div className="space-y-6">
                        {/* Subject Tabs */}
                        <div className="flex gap-2 flex-wrap">
                            {subjects.map((subject) => (
                                <button
                                    key={subject.id}
                                    onClick={() => setSelectedSubjectId(subject.id)}
                                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${selectedSubjectId === subject.id
                                            ? 'bg-blue-600 text-white'
                                            : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
                                        }`}
                                >
                                    {subject.name}
                                    <span
                                        className={`ml-2 w-2 h-2 rounded-full inline-block ${subject.risk_score >= 0.6 ? 'bg-red-500' :
                                                subject.risk_score >= 0.3 ? 'bg-yellow-500' : 'bg-green-500'
                                            }`}
                                    />
                                </button>
                            ))}
                        </div>

                        {/* File Uploader */}
                        {selectedSubjectId && (
                            <FileUploader
                                subjectId={selectedSubjectId}
                                subjectName={subjects.find(s => s.id === selectedSubjectId)?.name || ''}
                                onAnalysisComplete={handleConceptsUpdate}
                            />
                        )}

                        {/* Continue Button */}
                        <div className="flex justify-end">
                            <button
                                onClick={() => setAppState('planner')}
                                className="px-6 py-3 bg-purple-600 hover:bg-purple-700 text-white rounded-xl font-medium transition-colors"
                            >
                                生成學習計畫 →
                            </button>
                        </div>
                    </div>
                )}

                {/* Planner State */}
                {appState === 'planner' && (
                    <PlannerView
                        weeklyHours={weeklyHours}
                        onHoursChange={setWeeklyHours}
                    />
                )}
            </main>

            {/* Footer */}
            <footer className="border-t border-gray-800 mt-12 py-6">
                <div className="max-w-7xl mx-auto px-4 text-center text-gray-500 text-sm">
                    <p>Study Agent Phase 1.5 • AI-powered Study Planner</p>
                    <p className="mt-1">使用 80-20 法則 + 遺忘曲線 認知科學驅動的學習系統</p>
                </div>
            </footer>
        </div>
    );
}
