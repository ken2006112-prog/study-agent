'use client';

import { useState } from 'react';
import { Subject, RiskOverview, onboardingApi } from '@/lib/api';

interface SubjectInput {
    name: string;
    familiarity: 'low' | 'medium' | 'high';
    priority: number;
    midterm_date: string;
    final_date: string;
}

interface OnboardingChatProps {
    onComplete: (subjects: Subject[], riskOverview: RiskOverview) => void;
}

type Step = 'welcome' | 'semester' | 'subjects' | 'time' | 'complete';

export default function OnboardingChat({ onComplete }: OnboardingChatProps) {
    const [step, setStep] = useState<Step>('welcome');
    const [messages, setMessages] = useState<{ role: 'ai' | 'user'; content: string }[]>([
        {
            role: 'ai',
            content: '👋 歡迎使用 Study Agent！我是你的學習規劃助手。\n\n接下來我會問你一些問題，幫助我了解你的學期狀況，然後根據認知科學原理為你規劃最佳學習策略。\n\n準備好了嗎？'
        }
    ]);

    const [semesterStart, setSemesterStart] = useState('');
    const [semesterEnd, setSemesterEnd] = useState('');
    const [weeklyHours, setWeeklyHours] = useState(20);
    const [subjects, setSubjects] = useState<SubjectInput[]>([]);
    const [currentSubject, setCurrentSubject] = useState<SubjectInput>({
        name: '',
        familiarity: 'medium',
        priority: 3,
        midterm_date: '',
        final_date: ''
    });
    const [isLoading, setIsLoading] = useState(false);

    const addMessage = (role: 'ai' | 'user', content: string) => {
        setMessages(prev => [...prev, { role, content }]);
    };

    const handleStartOnboarding = () => {
        addMessage('user', '準備好了！');
        addMessage('ai', '太好了！首先，請告訴我你的學期時間範圍：\n\n📅 學期開始日期和結束日期是什麼時候？');
        setStep('semester');
    };

    const handleSemesterSubmit = async () => {
        if (!semesterStart || !semesterEnd) return;

        setIsLoading(true);
        addMessage('user', `學期從 ${semesterStart} 到 ${semesterEnd}`);

        try {
            await onboardingApi.setupSemester({
                semester_start: semesterStart,
                semester_end: semesterEnd,
                weekly_available_hours: weeklyHours
            });

            addMessage('ai', '收到！現在讓我們來新增你這學期要準備的科目。\n\n📚 請輸入科目名稱，並評估你對這個科目的熟悉程度。\n\n你可以新增多個科目，完成後點擊「繼續」。');
            setStep('subjects');
        } catch (error) {
            addMessage('ai', '❌ 發生錯誤，請稍後再試。');
        }
        setIsLoading(false);
    };

    const handleAddSubject = () => {
        if (!currentSubject.name) return;

        setSubjects(prev => [...prev, currentSubject]);
        addMessage('user', `新增科目：${currentSubject.name}（熟悉度：${currentSubject.familiarity === 'low' ? '低' :
                currentSubject.familiarity === 'medium' ? '中' : '高'
            }）`);

        setCurrentSubject({
            name: '',
            familiarity: 'medium',
            priority: 3,
            midterm_date: '',
            final_date: ''
        });
    };

    const handleSubjectsSubmit = async () => {
        if (subjects.length === 0) return;

        setIsLoading(true);
        addMessage('user', `共 ${subjects.length} 個科目`);

        try {
            await onboardingApi.createSubjects(subjects);
            addMessage('ai', '太棒了！接下來，請告訴我你每週大約有多少時間可以用來學習？\n\n⏰ 請考慮扣除打工、社團等固定時段。');
            setStep('time');
        } catch (error) {
            addMessage('ai', '❌ 發生錯誤，請稍後再試。');
        }
        setIsLoading(false);
    };

    const handleTimeSubmit = async () => {
        setIsLoading(true);
        addMessage('user', `每週約 ${weeklyHours} 小時`);

        try {
            await onboardingApi.setupSemester({
                semester_start: semesterStart,
                semester_end: semesterEnd,
                weekly_available_hours: weeklyHours
            });

            const riskOverview = await onboardingApi.complete();

            addMessage('ai', '✅ 分析完成！我已經評估了你的學期風險，並準備好接下來的步驟。');
            setStep('complete');

            // Get subjects from state
            const state = await onboardingApi.getState();
            onComplete(state.subjects, riskOverview);
        } catch (error) {
            addMessage('ai', '❌ 發生錯誤，請稍後再試。');
        }
        setIsLoading(false);
    };

    return (
        <div className="flex flex-col h-full max-w-2xl mx-auto">
            {/* Chat Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
                {messages.map((msg, i) => (
                    <div
                        key={i}
                        className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                    >
                        <div
                            className={`max-w-[80%] p-4 rounded-2xl ${msg.role === 'user'
                                    ? 'bg-blue-600 text-white'
                                    : 'bg-gray-800 text-gray-100'
                                }`}
                        >
                            <pre className="whitespace-pre-wrap font-sans">{msg.content}</pre>
                        </div>
                    </div>
                ))}
            </div>

            {/* Input Area */}
            <div className="border-t border-gray-700 p-4 bg-gray-900">
                {step === 'welcome' && (
                    <button
                        onClick={handleStartOnboarding}
                        className="w-full py-3 px-6 bg-blue-600 hover:bg-blue-700 text-white rounded-xl font-medium transition-colors"
                    >
                        開始 →
                    </button>
                )}

                {step === 'semester' && (
                    <div className="space-y-4">
                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm text-gray-400 mb-1">學期開始</label>
                                <input
                                    type="date"
                                    value={semesterStart}
                                    onChange={(e) => setSemesterStart(e.target.value)}
                                    className="w-full p-3 bg-gray-800 border border-gray-700 rounded-lg text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm text-gray-400 mb-1">學期結束</label>
                                <input
                                    type="date"
                                    value={semesterEnd}
                                    onChange={(e) => setSemesterEnd(e.target.value)}
                                    className="w-full p-3 bg-gray-800 border border-gray-700 rounded-lg text-white"
                                />
                            </div>
                        </div>
                        <button
                            onClick={handleSemesterSubmit}
                            disabled={!semesterStart || !semesterEnd || isLoading}
                            className="w-full py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white rounded-xl font-medium transition-colors"
                        >
                            {isLoading ? '處理中...' : '繼續 →'}
                        </button>
                    </div>
                )}

                {step === 'subjects' && (
                    <div className="space-y-4">
                        {subjects.length > 0 && (
                            <div className="flex flex-wrap gap-2">
                                {subjects.map((s, i) => (
                                    <span
                                        key={i}
                                        className={`px-3 py-1 rounded-full text-sm ${s.familiarity === 'low' ? 'bg-red-900/50 text-red-300' :
                                                s.familiarity === 'medium' ? 'bg-yellow-900/50 text-yellow-300' :
                                                    'bg-green-900/50 text-green-300'
                                            }`}
                                    >
                                        {s.name}
                                    </span>
                                ))}
                            </div>
                        )}

                        <div className="flex gap-2">
                            <input
                                type="text"
                                placeholder="科目名稱"
                                value={currentSubject.name}
                                onChange={(e) => setCurrentSubject({ ...currentSubject, name: e.target.value })}
                                className="flex-1 p-3 bg-gray-800 border border-gray-700 rounded-lg text-white"
                            />
                            <select
                                value={currentSubject.familiarity}
                                onChange={(e) => setCurrentSubject({
                                    ...currentSubject,
                                    familiarity: e.target.value as 'low' | 'medium' | 'high'
                                })}
                                className="p-3 bg-gray-800 border border-gray-700 rounded-lg text-white"
                            >
                                <option value="low">低熟悉度</option>
                                <option value="medium">中熟悉度</option>
                                <option value="high">高熟悉度</option>
                            </select>
                            <button
                                onClick={handleAddSubject}
                                disabled={!currentSubject.name}
                                className="px-4 py-3 bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 text-white rounded-lg"
                            >
                                新增
                            </button>
                        </div>

                        <button
                            onClick={handleSubjectsSubmit}
                            disabled={subjects.length === 0 || isLoading}
                            className="w-full py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white rounded-xl font-medium transition-colors"
                        >
                            {isLoading ? '處理中...' : `繼續（${subjects.length} 個科目）→`}
                        </button>
                    </div>
                )}

                {step === 'time' && (
                    <div className="space-y-4">
                        <div>
                            <label className="block text-sm text-gray-400 mb-2">
                                每週可用時間：{weeklyHours} 小時
                            </label>
                            <input
                                type="range"
                                min="5"
                                max="40"
                                value={weeklyHours}
                                onChange={(e) => setWeeklyHours(Number(e.target.value))}
                                className="w-full accent-blue-600"
                            />
                            <div className="flex justify-between text-xs text-gray-500 mt-1">
                                <span>5 小時</span>
                                <span>40 小時</span>
                            </div>
                        </div>
                        <button
                            onClick={handleTimeSubmit}
                            disabled={isLoading}
                            className="w-full py-3 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white rounded-xl font-medium transition-colors"
                        >
                            {isLoading ? '分析中...' : '完成並分析 ✓'}
                        </button>
                    </div>
                )}

                {step === 'complete' && (
                    <div className="text-center text-gray-400">
                        ✅ Onboarding 完成！請查看右側的分析結果。
                    </div>
                )}
            </div>
        </div>
    );
}
