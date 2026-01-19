'use client';

import { useState, useRef } from 'react';
import { Material, Concept, materialsApi } from '@/lib/api';

interface FileUploaderProps {
    subjectId: number;
    subjectName: string;
    onAnalysisComplete: (concepts: Concept[]) => void;
}

export default function FileUploader({
    subjectId,
    subjectName,
    onAnalysisComplete,
}: FileUploaderProps) {
    const [materials, setMaterials] = useState<Material[]>([]);
    const [isUploading, setIsUploading] = useState(false);
    const [isAnalyzing, setIsAnalyzing] = useState(false);
    const [analysisResult, setAnalysisResult] = useState<any>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);

    const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        setIsUploading(true);
        try {
            // Determine material type based on filename
            const isExam = file.name.toLowerCase().includes('exam') ||
                file.name.toLowerCase().includes('考') ||
                file.name.toLowerCase().includes('試題');
            const materialType = isExam ? 'exam_paper' : 'textbook';

            const material = await materialsApi.upload(subjectId, file, materialType);
            setMaterials(prev => [...prev, material]);
        } catch (error) {
            console.error('Upload failed:', error);
        }
        setIsUploading(false);
    };

    const handleAnalyze = async (materialId: number) => {
        setIsAnalyzing(true);
        try {
            const result = await materialsApi.analyze(materialId);
            setAnalysisResult(result);

            // Get updated concepts
            const concepts = await materialsApi.getSubjectConcepts(subjectId, true);
            onAnalysisComplete(concepts);

            // Update material list
            const updatedMaterials = await materialsApi.getSubjectMaterials(subjectId);
            setMaterials(updatedMaterials);
        } catch (error) {
            console.error('Analysis failed:', error);
        }
        setIsAnalyzing(false);
    };

    const handleDelete = async (materialId: number) => {
        try {
            await materialsApi.delete(materialId);
            setMaterials(prev => prev.filter(m => m.id !== materialId));
        } catch (error) {
            console.error('Delete failed:', error);
        }
    };

    return (
        <div className="bg-gray-900 rounded-2xl p-6 space-y-6">
            <div className="flex items-center justify-between">
                <h3 className="text-xl font-semibold text-white">
                    📄 {subjectName} - 教材上傳
                </h3>
                <input
                    ref={fileInputRef}
                    type="file"
                    accept=".pdf"
                    onChange={handleFileSelect}
                    className="hidden"
                />
                <button
                    onClick={() => fileInputRef.current?.click()}
                    disabled={isUploading}
                    className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white rounded-lg text-sm font-medium transition-colors"
                >
                    {isUploading ? '上傳中...' : '+ 上傳 PDF'}
                </button>
            </div>

            {/* Materials List */}
            {materials.length > 0 && (
                <div className="space-y-3">
                    {materials.map((material) => (
                        <div
                            key={material.id}
                            className="flex items-center justify-between p-4 bg-gray-800 rounded-xl"
                        >
                            <div className="flex items-center gap-3">
                                <span className="text-2xl">
                                    {material.material_type === 'exam_paper' ? '📝' : '📚'}
                                </span>
                                <div>
                                    <p className="text-white font-medium">{material.filename}</p>
                                    <p className="text-sm text-gray-400">
                                        {material.total_pages} 頁 ·
                                        {material.material_type === 'exam_paper' ? ' 歷屆試題' : ' 教材'}
                                    </p>
                                </div>
                            </div>
                            <div className="flex items-center gap-2">
                                {material.is_analyzed ? (
                                    <span className="px-3 py-1 bg-green-900/50 text-green-300 rounded-full text-sm">
                                        ✓ 已分析 ({material.concepts_count} 概念)
                                    </span>
                                ) : (
                                    <button
                                        onClick={() => handleAnalyze(material.id)}
                                        disabled={isAnalyzing}
                                        className="px-4 py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 text-white rounded-lg text-sm font-medium transition-colors"
                                    >
                                        {isAnalyzing ? '分析中...' : '🔍 80-20 分析'}
                                    </button>
                                )}
                                <button
                                    onClick={() => handleDelete(material.id)}
                                    className="p-2 text-gray-400 hover:text-red-400 transition-colors"
                                >
                                    🗑
                                </button>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Analysis Result */}
            {analysisResult && (
                <div className="p-4 bg-gray-800 rounded-xl space-y-4">
                    <h4 className="text-lg font-semibold text-white">
                        📊 80-20 分析結果
                    </h4>
                    <div className="grid grid-cols-2 gap-4">
                        <div className="p-3 bg-gray-700 rounded-lg">
                            <p className="text-sm text-gray-400">總概念數</p>
                            <p className="text-2xl font-bold text-white">{analysisResult.total_concepts}</p>
                        </div>
                        <div className="p-3 bg-purple-900/50 rounded-lg">
                            <p className="text-sm text-purple-300">核心概念 (Top 20%)</p>
                            <p className="text-2xl font-bold text-purple-300">{analysisResult.core_concepts_count}</p>
                        </div>
                    </div>

                    {/* Core Concepts List */}
                    <div>
                        <p className="text-sm text-gray-400 mb-2">🎯 關鍵概念：</p>
                        <div className="flex flex-wrap gap-2">
                            {analysisResult.core_concepts.slice(0, 10).map((concept: any, i: number) => (
                                <span
                                    key={i}
                                    className={`px-3 py-1 rounded-full text-sm ${concept.is_formula ? 'bg-blue-900/50 text-blue-300' :
                                            concept.is_definition ? 'bg-green-900/50 text-green-300' :
                                                'bg-purple-900/50 text-purple-300'
                                        }`}
                                >
                                    {concept.name}
                                    {concept.exam_frequency > 0 && (
                                        <span className="ml-1 text-xs opacity-70">
                                            (考{concept.exam_frequency}次)
                                        </span>
                                    )}
                                </span>
                            ))}
                        </div>
                    </div>

                    {/* AI Explanation */}
                    <div className="p-4 bg-gray-900 rounded-lg border border-gray-700">
                        <p className="text-sm text-gray-400 mb-2">🤖 AI 分析說明</p>
                        <pre className="text-gray-300 text-sm whitespace-pre-wrap font-sans">
                            {analysisResult.ai_explanation}
                        </pre>
                    </div>
                </div>
            )}

            {/* Empty State */}
            {materials.length === 0 && (
                <div className="text-center py-8 text-gray-500">
                    <p className="text-4xl mb-2">📤</p>
                    <p>上傳教材或歷屆試題</p>
                    <p className="text-sm mt-1">我會用 80-20 法則找出最重要的概念</p>
                </div>
            )}
        </div>
    );
}
