/**
 * AI快报 分类配置
 * 分类标签颜色与文案，全项目统一引用
 */

export interface CategoryColorMap {
  policy: string;
  product: string;
  invest: string;
  tech: string;
}

/** 分类标签背景色 */
export const CATEGORY_COLORS: CategoryColorMap = {
  policy: '#ef4444',
  product: '#0ea5e9',
  invest: '#f59e0b',
  tech: '#6366f1'
};

/** 分类标签文案 */
export const CATEGORY_LABELS: Record<string, string> = {
  policy: '政策',
  product: '产品',
  invest: '投资',
  tech: '技术'
};

/** 行业标签文案 */
export const INDUSTRY_LABELS: Record<string, string> = {
  ai: '人工智能',
  semiconductor: '半导体',
  embodied: '具身智能'
};

/** 行业标签颜色 */
export const INDUSTRY_COLORS: Record<string, string> = {
  ai: '#0f766e',
  semiconductor: '#1d4ed8',
  embodied: '#7c3aed'
};
