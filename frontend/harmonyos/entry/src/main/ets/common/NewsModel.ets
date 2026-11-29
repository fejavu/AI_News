/**
 * AI快报 数据模型定义
 * 对应后台 API 返回的 JSON 结构，字段名与接口保持一致（snake_case）
 */

/**
 * 新闻分类枚举
 * policy=政策, product=产品, invest=投资, tech=技术
 */
export enum NewsCategory {
  POLICY = 'policy',
  PRODUCT = 'product',
  INVEST = 'invest',
  TECH = 'tech'
}

/**
 * 来源类型
 * government=政府, investor=投资机构, company=科技公司, research=研究机构/高校
 */
export type SourceType = 'government' | 'investor' | 'company' | 'research';

/**
 * 单条新闻数据模型
 */
export class NewsItem {
  /** 唯一标识（来源+原文URL的hash） */
  id: string = '';
  /** 新闻标题（原文标题） */
  title: string = '';
  /** AI生成的严肃摘要（2-3句） */
  summary: string = '';
  /** 新闻分类 */
  category: NewsCategory = NewsCategory.TECH;
  /** 来源机构名称（如"工信部"、"OpenAI"） */
  source_name: string = '';
  /** 原文链接 */
  source_url: string = '';
  /** 来源类型：government/investor/company/research */
  source_type: string = 'company';
  /** 新闻发布时间（毫秒时间戳，从原文提取） */
  published_at: number = 0;
  /** 采集时间（毫秒时间戳） */
  collected_at: number = 0;
  /** 配图URL（可选，v1.0暂未使用） */
  image_url: string = '';
  /** 是否头条（v2.0热度排名使用） */
  is_headline: boolean = false;
  /** 主行业：ai / semiconductor / embodied */
  industry: string = '';
  /** 同一事件下的报道数 */
  report_count: number = 1;
  /** 事件详情里的来源列表 */
  sources: EventSource[] = [];

  constructor() {
  }
}

/** 事件下的一篇来源报道 */
export class EventSource {
  title: string = '';
  source_name: string = '';
  source_url: string = '';
}

/**
 * 新闻列表分页结果
 * 对应 GET /api/news?date=...&page=...&page_size=... 的 data 字段
 */
export class NewsListResult {
  /** 当前页新闻列表（按 published_at 倒序） */
  items: NewsItem[] = [];
  /** 总条数 */
  total: number = 0;
  /** 当前页码（从1开始） */
  page: number = 1;
  /** 每页条数 */
  page_size: number = 20;
  /** 是否还有下一页 */
  has_more: boolean = false;
  /** 最新数据更新时间（毫秒时间戳） */
  last_updated_at: number = 0;

  constructor() {
  }
}
