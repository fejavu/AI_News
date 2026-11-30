import { http } from '@kit.NetKit';
import { AppLogger } from '../common/AppLogger';
import { NewsItem, NewsListResult, NewsCategory, EventSource } from '../common/NewsModel';

const TAG: string = 'ApiClient';

/**
 * ============================================================
 * 后端 API 地址配置（唯一数据源入口）
 * ============================================================
 * 架构决策：新闻数据统一由自建 Python 后端（FastAPI）提供。
 *
 * 切换方式：
 * - 模拟器调试：http://10.0.2.2:8000（10.0.2.2 指向宿主机 localhost）
 * - 真机局域网调试：http://<电脑局域网IP>:8000
 * - 生产上线：http://<服务器公网IP>:8000 或 https://api.your-domain.com
 * ============================================================
 */
const API_BASE_URL: string = 'http://10.0.2.2:8000';

/** 请求超时（毫秒）：连接10秒，读取10秒 */
const REQUEST_TIMEOUT: number = 10000;

/**
 * 统一响应结构
 */
interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
}

/**
 * 单条新闻原始 JSON（与后台接口字段一致）
 */
interface RawNewsItem {
  id: string;
  title: string;
  summary: string;
  category: string;
  source_name: string;
  source_url: string;
  source_type: string;
  published_at: number;
  collected_at: number;
  image_url?: string;
  is_headline?: boolean;
}

/**
 * 新闻列表原始 data
 */
interface RawNewsListData {
  items: RawNewsItem[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
  last_updated_at: number;
}

/**
 * 可用日期列表原始 data
 */
interface RawEventArticle {
  id: string;
  title: string;
  summary: string;
  source_name: string;
  source_url: string;
  published_at: number;
}

/**
 * 事件列表项，对应 GET /api/events
 */
interface RawEventItem {
  id: string;
  title: string;
  summary: string;
  industry: string;
  category: string;
  latest_published_at: number;
  first_published_at: number;
  report_count: number;
  articles?: RawEventArticle[];
}

interface RawEventListData {
  items: RawEventItem[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

interface RawDatesData {
  dates: string[];
}

/**
 * API 客户端
 * 基于 @kit.NetKit 的 http 模块对接自建后台 REST API。
 * 网络失败直接抛错，不上线假数据。
 */
export class ApiClient {
  private static instance: ApiClient | null = null;

  private constructor() {
  }

  static getInstance(): ApiClient {
    if (!ApiClient.instance) {
      ApiClient.instance = new ApiClient();
    }
    return ApiClient.instance;
  }

  /**
   * 发起 GET 请求并解析统一响应
   * @param path 接口路径，如 /api/news
   * @param params 查询参数
   * @returns 解析后的 data 字段
   */
  private async get<T>(path: string, params: Record<string, string> = {}): Promise<T> {
    const query = Object.keys(params)
      .map(k => `${encodeURIComponent(k)}=${encodeURIComponent(params[k])}`)
      .join('&');
    const url = query ? `${API_BASE_URL}${path}?${query}` : `${API_BASE_URL}${path}`;

    AppLogger.info(TAG, `GET ${url}`);

    const httpRequest = http.createHttp();
    try {
      const response = await httpRequest.request(url, {
        method: http.RequestMethod.GET,
        connectTimeout: REQUEST_TIMEOUT,
        readTimeout: REQUEST_TIMEOUT,
        expectDataType: http.HttpDataType.STRING,
        header: { 'Content-Type': 'application/json' }
      });

      if (response.responseCode !== 200) {
        throw new Error(`HTTP ${response.responseCode}`);
      }

      const body: ApiResponse<T> = JSON.parse(response.result as string) as ApiResponse<T>;
      if (body.code !== 0) {
        throw new Error(`业务错误: code=${body.code}, message=${body.message}`);
      }
      return body.data;
    } finally {
      httpRequest.destroy();
    }
  }

  /**
   * 按日期分页获取新闻列表
   * @param dateStr 日期 YYYY-MM-DD
   * @param page 页码，从1开始
   * @param pageSize 每页条数
   */
  async fetchNewsByDate(dateStr: string, page: number, pageSize: number): Promise<NewsListResult> {
    const data = await this.get<RawEventListData>('/api/events', {
      date: dateStr,
      page: page.toString(),
      page_size: pageSize.toString()
    });
    return this.toEventListResult(data);
  }

  /**
   * 按 id 获取单条新闻详情
   */
  async fetchNewsById(id: string): Promise<NewsItem | null> {
    const data = await this.get<RawEventItem>(`/api/events/${encodeURIComponent(id)}`);
    return this.toEventItem(data);
  }

  /**
   * 获取有新闻的日期列表
   */
  async fetchAvailableDates(): Promise<string[]> {
    const data = await this.get<RawDatesData>('/api/news/dates');
    return data.dates || [];
  }

  /**
   * 获取最新新闻（最近5条）
   */
  async fetchLatestNews(): Promise<NewsListResult> {
    const data = await this.get<RawNewsListData>('/api/news/latest');
    return this.toListResult(data);
  }

  /**
   * 健康检查
   * @returns 服务是否可达
   */
  async checkHealth(): Promise<boolean> {
    try {
      await this.get<Record<string, string>>('/api/health');
      return true;
    } catch (error) {
      AppLogger.warn(TAG, `checkHealth 失败: ${JSON.stringify(error)}`);
      return false;
    }
  }

  // ============ 数据转换 ============

  private toEventListResult(data: RawEventListData): NewsListResult {
    const result = new NewsListResult();
    result.items = (data.items || []).map(item => this.toEventItem(item));
    result.total = data.total || 0;
    result.page = data.page || 1;
    result.page_size = data.page_size || 20;
    result.has_more = data.has_more || false;
    result.last_updated_at = Date.now();
    return result;
  }

  private toEventItem(raw: RawEventItem): NewsItem {
    const item = new NewsItem();
    const articles = raw.articles || [];
    item.id = raw.id || '';
    item.title = raw.title || '';
    item.summary = raw.summary || '';
    item.category = (raw.category as NewsCategory) || NewsCategory.TECH;
    item.industry = raw.industry || '';
    item.report_count = raw.report_count || articles.length || 1;
    item.published_at = raw.latest_published_at || 0;
    item.collected_at = raw.latest_published_at || 0;
    item.sources = articles.map((art: RawEventArticle) => {
      const source = new EventSource();
      source.title = art.title || '';
      source.source_name = art.source_name || '';
      source.source_url = art.source_url || '';
      return source;
    });
    if (item.sources.length > 0) {
      item.source_name = item.sources[0].source_name;
      item.source_url = item.sources[0].source_url;
    } else if (item.report_count > 1) {
      item.source_name = `${item.report_count} 篇来源`;
    }
    return item;
  }

  private toListResult(data: RawNewsListData): NewsListResult {
    const result = new NewsListResult();
    result.items = (data.items || []).map(item => this.toNewsItem(item));
    result.total = data.total || 0;
    result.page = data.page || 1;
    result.page_size = data.page_size || 20;
    result.has_more = data.has_more || false;
    result.last_updated_at = data.last_updated_at || Date.now();
    return result;
  }

  private toNewsItem(raw: RawNewsItem): NewsItem {
    const item = new NewsItem();
    item.id = raw.id || '';
    item.title = raw.title || '';
    item.summary = raw.summary || '';
    item.category = (raw.category as NewsCategory) || NewsCategory.TECH;
    item.source_name = raw.source_name || '';
    item.source_url = raw.source_url || '';
    item.source_type = raw.source_type || 'company';
    item.published_at = raw.published_at || 0;
    item.collected_at = raw.collected_at || 0;
    item.image_url = raw.image_url || '';
    item.is_headline = raw.is_headline || false;
    return item;
  }

}

