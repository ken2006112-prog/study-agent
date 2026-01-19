import Link from 'next/link';

export default function Home() {
  return (
    <div className="min-h-screen bg-gray-950 flex flex-col">
      {/* Hero Section */}
      <main className="flex-1 flex items-center justify-center p-8">
        <div className="max-w-4xl mx-auto text-center">
          {/* Logo */}
          <div className="mb-8">
            <span className="text-8xl">🧠</span>
          </div>

          {/* Title */}
          <h1 className="text-5xl font-bold text-white mb-4">
            Study Agent
          </h1>
          <p className="text-xl text-gray-400 mb-2">
            AI-Powered Study Planner
          </p>
          <span className="inline-block px-3 py-1 bg-purple-600/20 text-purple-300 text-sm rounded-full mb-8">
            Phase 1.5 MVP
          </span>

          {/* Description */}
          <p className="text-lg text-gray-300 max-w-2xl mx-auto mb-12">
            基於認知科學的學習規劃系統。使用 <span className="text-blue-400 font-semibold">80-20 法則</span> 找出最重要的概念，
            透過 <span className="text-purple-400 font-semibold">遺忘曲線</span> 安排最佳複習時間。
          </p>

          {/* Features */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
            <div className="bg-gray-900 p-6 rounded-2xl border border-gray-800">
              <span className="text-4xl mb-4 block">📊</span>
              <h3 className="text-lg font-semibold text-white mb-2">
                風險評估
              </h3>
              <p className="text-sm text-gray-400">
                分析學期狀況，識別高風險科目
              </p>
            </div>
            <div className="bg-gray-900 p-6 rounded-2xl border border-gray-800">
              <span className="text-4xl mb-4 block">🎯</span>
              <h3 className="text-lg font-semibold text-white mb-2">
                80-20 分析
              </h3>
              <p className="text-sm text-gray-400">
                從教材中找出最重要的 20% 概念
              </p>
            </div>
            <div className="bg-gray-900 p-6 rounded-2xl border border-gray-800">
              <span className="text-4xl mb-4 block">🔄</span>
              <h3 className="text-lg font-semibold text-white mb-2">
                遺忘曲線
              </h3>
              <p className="text-sm text-gray-400">
                根據記憶衰退規律安排複習
              </p>
            </div>
          </div>

          {/* CTA Button */}
          <Link
            href="/onboarding"
            className="inline-flex items-center gap-2 px-8 py-4 bg-blue-600 hover:bg-blue-700 text-white text-lg font-medium rounded-xl transition-colors"
          >
            開始使用
            <span>→</span>
          </Link>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-800 py-6">
        <div className="max-w-7xl mx-auto px-4 text-center text-gray-500 text-sm">
          <p>Study Agent • 認知科學驅動的學習系統</p>
        </div>
      </footer>
    </div>
  );
}
