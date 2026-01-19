'use client';

import { RiskOverview } from '@/lib/api';

interface RiskIndicatorProps {
    riskOverview: RiskOverview;
}

export default function RiskIndicator({ riskOverview }: RiskIndicatorProps) {
    const riskColors: Record<string, string> = {
        high: 'bg-red-500',
        medium: 'bg-yellow-500',
        low: 'bg-green-500',
    };

    const riskLabels: Record<string, string> = {
        high: '較高風險',
        medium: '中等風險',
        low: '較低風險',
    };

    return (
        <div className="bg-gray-900 rounded-2xl p-6 space-y-6">
            {/* Overall Risk Badge */}
            <div className="flex items-center justify-between">
                <h3 className="text-xl font-semibold text-white">📊 學期風險評估</h3>
                <span
                    className={`px-4 py-2 rounded-full text-white font-medium ${riskColors[riskOverview.overall_risk]
                        }`}
                >
                    {riskLabels[riskOverview.overall_risk]}
                </span>
            </div>

            {/* Subject Risk Lists */}
            <div className="grid grid-cols-3 gap-4">
                {/* High Risk */}
                <div className="p-4 bg-red-900/20 rounded-xl border border-red-900/30">
                    <p className="text-red-400 font-medium mb-2">🔴 高風險</p>
                    {riskOverview.high_risk_subjects.length > 0 ? (
                        <ul className="space-y-1">
                            {riskOverview.high_risk_subjects.map((s, i) => (
                                <li key={i} className="text-red-300 text-sm">{s}</li>
                            ))}
                        </ul>
                    ) : (
                        <p className="text-gray-500 text-sm">無</p>
                    )}
                </div>

                {/* Medium Risk */}
                <div className="p-4 bg-yellow-900/20 rounded-xl border border-yellow-900/30">
                    <p className="text-yellow-400 font-medium mb-2">🟡 中風險</p>
                    {riskOverview.medium_risk_subjects.length > 0 ? (
                        <ul className="space-y-1">
                            {riskOverview.medium_risk_subjects.map((s, i) => (
                                <li key={i} className="text-yellow-300 text-sm">{s}</li>
                            ))}
                        </ul>
                    ) : (
                        <p className="text-gray-500 text-sm">無</p>
                    )}
                </div>

                {/* Low Risk */}
                <div className="p-4 bg-green-900/20 rounded-xl border border-green-900/30">
                    <p className="text-green-400 font-medium mb-2">🟢 低風險</p>
                    {riskOverview.low_risk_subjects.length > 0 ? (
                        <ul className="space-y-1">
                            {riskOverview.low_risk_subjects.map((s, i) => (
                                <li key={i} className="text-green-300 text-sm">{s}</li>
                            ))}
                        </ul>
                    ) : (
                        <p className="text-gray-500 text-sm">無</p>
                    )}
                </div>
            </div>

            {/* Recommendations */}
            <div className="space-y-3">
                <p className="text-gray-400 font-medium">📌 建議事項</p>
                <ul className="space-y-2">
                    {riskOverview.recommendations.map((rec, i) => (
                        <li
                            key={i}
                            className="flex items-start gap-2 text-sm text-gray-300 p-3 bg-gray-800 rounded-lg"
                        >
                            <span className="text-lg">{rec.charAt(0)}</span>
                            <span>{rec.slice(2)}</span>
                        </li>
                    ))}
                </ul>
            </div>

            {/* AI Explanation */}
            <div className="p-4 bg-gray-800 rounded-xl border border-gray-700">
                <p className="text-gray-400 font-medium mb-3">🤖 AI 分析說明</p>
                <div className="prose prose-invert prose-sm max-w-none">
                    <pre className="whitespace-pre-wrap font-sans text-gray-300 text-sm">
                        {riskOverview.ai_explanation}
                    </pre>
                </div>
            </div>
        </div>
    );
}
