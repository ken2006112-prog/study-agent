# Study Agent

## AI-Powered Study Planner (Phase 1.5)

基於認知科學的學習規劃系統，使用 **80-20 法則** 和 **遺忘曲線** 優化學習效率。

![Study Agent](https://img.shields.io/badge/Phase-1.5-purple)
![Status](https://img.shields.io/badge/Status-MVP-blue)

## 功能特色

### 1. Onboarding（學期初始化）
- 對話式介面收集學期資訊
- 科目風險評估
- AI 生成學期風險概覽

### 2. 教材分析（80-20 法則）
- PDF 教材/歷屆試題上傳
- 自動提取概念與關鍵詞
- 識別最重要的 20% 核心概念
- 重要性評分（考試頻率 + 定義 + 公式）

### 3. 學習計畫（遺忘曲線）
- 基於風險的時間分配
- 每週學習區塊規劃（新學/複習/練習）
- 遺忘曲線複習排程
- AI 解釋每個決策

## 技術架構

```
study-agent/
├── backend/              # Python FastAPI
│   ├── main.py           # API 入口
│   ├── models/           # 資料模型
│   ├── services/         # 商業邏輯
│   └── routers/          # API 路由
│
└── frontend/             # Next.js + TypeScript
    └── src/
        ├── app/          # 頁面
        ├── components/   # UI 元件
        └── lib/          # API 客戶端
```

## 快速開始

### 1. 啟動後端

```bash
cd backend

# 安裝依賴
pip install -r requirements.txt

# 啟動 API 服務
uvicorn main:app --reload --port 8000
```

API 文件：http://localhost:8000/docs

### 2. 啟動前端

```bash
cd frontend

# 安裝依賴
npm install

# 啟動開發伺服器
npm run dev
```

前端：http://localhost:3000

## API 端點

### Onboarding
- `GET /onboarding/state` - 取得當前狀態
- `POST /onboarding/semester` - 設定學期資訊
- `POST /onboarding/subjects` - 新增科目
- `POST /onboarding/complete` - 完成初始化

### Materials
- `POST /materials/upload/{subject_id}` - 上傳 PDF
- `POST /materials/analyze/{material_id}` - 80-20 分析
- `GET /materials/concepts/{subject_id}` - 取得概念列表

### Planner
- `POST /planner/generate` - 生成學習計畫
- `POST /planner/adjust` - 調整計畫
- `GET /planner/review-calendar` - 複習日曆

## 核心演算法

### 80-20 分析
```
分數 = (考試頻率 × 3) + (是定義 × 2) + (是公式 × 2)
取前 20% 為核心概念
```

### 遺忘曲線
```
基礎間隔: 1, 3, 7, 14, 30 天
低熟悉度: 間隔 × 0.7
高熟悉度: 間隔 × 1.3
```

## Phase 2 升級路線

| 元件 | 目前 | 未來 |
|------|------|------|
| 80-20 分析 | 關鍵詞頻率 | NLP + TF-IDF |
| 遺忘曲線 | 固定間隔 | FSRS 演算法 |
| AI 解釋 | 規則生成 | LLM 生成 |
| PDF 解析 | PyMuPDF | OCR + 結構偵測 |

## License

MIT
