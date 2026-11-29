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
 * 基于 @kit.NetKit 的 http 模块对接自建后台 REST API
 * 网络不可达时自动降级返回内置 Mock 数据，保证 UI 可预览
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
    try {
      const data = await this.get<RawEventListData>('/api/events', {
        date: dateStr,
        page: page.toString(),
        page_size: pageSize.toString()
      });
      return this.toEventListResult(data);
    } catch (error) {
      AppLogger.warn(TAG, `fetchNewsByDate 网络失败，降级Mock: ${JSON.stringify(error)}`);
      return this.buildMockList(dateStr, page, pageSize);
    }
  }

  /**
   * 按 id 获取单条新闻详情
   */
  async fetchNewsById(id: string): Promise<NewsItem | null> {
    try {
      const data = await this.get<RawEventItem>(`/api/events/${encodeURIComponent(id)}`);
      return this.toEventItem(data);
    } catch (error) {
      AppLogger.warn(TAG, `fetchNewsById 网络失败，降级Mock: ${JSON.stringify(error)}`);
      const mockList = this.getMockItems();
      const found = mockList.find(item => item.id === id);
      return found ? found : null;
    }
  }

  /**
   * 获取有新闻的日期列表
   */
  async fetchAvailableDates(): Promise<string[]> {
    try {
      const data = await this.get<RawDatesData>('/api/news/dates');
      return data.dates || [];
    } catch (error) {
      AppLogger.warn(TAG, `fetchAvailableDates 网络失败，降级Mock: ${JSON.stringify(error)}`);
      // Mock: 返回最近7天日期
      const dates: string[] = [];
      const now = new Date();
      for (let i = 0; i < 7; i++) {
        const d = new Date(now.getTime() - i * 86400000);
        const y = d.getFullYear().toString();
        const m = (d.getMonth() + 1).toString().padStart(2, '0');
        const day = d.getDate().toString().padStart(2, '0');
        dates.push(`${y}-${m}-${day}`);
      }
      return dates;
    }
  }

  /**
   * 获取最新新闻（最近5条）
   */
  async fetchLatestNews(): Promise<NewsListResult> {
    try {
      const data = await this.get<RawNewsListData>('/api/news/latest');
      return this.toListResult(data);
    } catch (error) {
      AppLogger.warn(TAG, `fetchLatestNews 网络失败，降级Mock: ${JSON.stringify(error)}`);
      const mock = this.getMockItems().slice(0, 5);
      const result = new NewsListResult();
      result.items = mock;
      result.total = mock.length;
      result.page = 1;
      result.page_size = 5;
      result.has_more = false;
      result.last_updated_at = Date.now();
      return result;
    }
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

  // ============ Mock 降级数据 ============

  /**
   * 内置 Mock 新闻数据（覆盖4个分类，来源为工信部/OpenAI/arXiv/红杉等一级信息源）
   * 时间戳为当天，按发布时间倒序
   */
  private getMockItems(): NewsItem[] {
    const now = Date.now();
    const hour = 3600000;
    const day = 86400000;

    const list: NewsItem[] = [
      {
        id: 'mock-policy-miit',
        title: '工信部印发《人工智能产业创新发展行动计划（2026-2028年）》',
        summary: '工信部正式印发AI产业三年行动计划，提出到2028年AI核心产业规模突破万亿元，重点支持大模型在工业、医疗等领域的应用落地。计划同时明确了算力基础设施建设和人才培养的具体目标。',
        category: NewsCategory.POLICY,
        source_name: '工信部官网',
        source_url: 'https://www.miit.gov.cn/',
        source_type: 'government',
        published_at: now - hour * 2,
        collected_at: now - hour * 1.5,
        image_url: '',
        is_headline: true
      } as NewsItem,
      {
        id: 'mock-product-openai',
        title: 'OpenAI 发布 GPT-5 系列模型，支持原生多模态与长上下文',
        summary: 'OpenAI 正式发布 GPT-5 系列模型，新增原生多模态理解能力，上下文窗口扩展至百万级Token。官方称在编程、推理和多语言任务上较上代有显著提升，API 同步开放。',
        category: NewsCategory.PRODUCT,
        source_name: 'OpenAI',
        source_url: 'https://openai.com/blog',
        source_type: 'company',
        published_at: now - hour * 4,
        collected_at: now - hour * 3.5,
        image_url: '',
        is_headline: false
      } as NewsItem,
      {
        id: 'mock-invest-sequoia',
        title: '具身智能公司银河通用完成数亿元B轮融资，红杉中国领投',
        summary: '具身智能公司银河通用宣布完成数亿元B轮融资，由红杉中国领投，深创投跟投。资金将用于人形机器人整机研发和通用操作能力的量产落地。该公司此前已完成多轮融资。',
        category: NewsCategory.INVEST,
        source_name: '红杉中国',
        source_url: 'https://www.sequoiacap.cn/',
        source_type: 'investor',
        published_at: now - hour * 6,
        collected_at: now - hour * 5.5,
        image_url: '',
        is_headline: false
      } as NewsItem,
      {
        id: 'mock-tech-arxiv',
        title: 'arXiv: 清华团队提出新型高效长上下文注意力机制，显存占用降低60%',
        summary: '清华大学电子工程系团队在arXiv发表论文，提出FlashAttention-3变体，通过分块稀疏注意力计算将长上下文推理显存占用降低约60%，在百万Token序列上保持接近线性的速度提升。',
        category: NewsCategory.TECH,
        source_name: 'arXiv',
        source_url: 'https://arxiv.org/',
        source_type: 'research',
        published_at: now - hour * 8,
        collected_at: now - hour * 7,
        image_url: '',
        is_headline: false
      } as NewsItem,
      {
        id: 'mock-policy-eu',
        title: '欧盟委员会发布AI法案实施指南，高风险系统合规截止日临近',
        summary: '欧盟委员会发布人工智能法案实施指南，明确高风险AI系统的合规评估流程和数据治理要求。指南要求相关企业在2026年底前完成合规整改，违规企业最高可被处以全球营业额7%的罚款。',
        category: NewsCategory.POLICY,
        source_name: '欧盟委员会',
        source_url: 'https://commission.europa.eu/',
        source_type: 'government',
        published_at: now - day - hour * 2,
        collected_at: now - day - hour * 1.5,
        image_url: '',
        is_headline: false
      } as NewsItem,
      {
        id: 'mock-product-google',
        title: 'Google DeepMind 发布 Gemini 2.5，推理能力对标头部模型',
        summary: 'Google DeepMind 发布 Gemini 2.5 系列模型，在 MMLU、GSM8K 等推理基准上取得领先成绩。新模型支持原生视频理解和代码生成，将通过 Gemini API 和 Google AI Studio 开放使用。',
        category: NewsCategory.PRODUCT,
        source_name: 'Google DeepMind',
        source_url: 'https://deepmind.google/',
        source_type: 'company',
        published_at: now - day - hour * 5,
        collected_at: now - day - hour * 4,
        image_url: '',
        is_headline: false
      } as NewsItem,
      {
        id: 'mock-invest-cv',
        title: 'AI Infra公司硅基智能完成3亿元C轮融资，高瓴创投投资',
        summary: 'AI基础设施公司硅基智能宣布完成3亿元C轮融资，由高瓴创投独家投资。公司专注于GPU算力调度和大模型训练优化，本轮资金将用于扩建算力集群和扩展企业客户。',
        category: NewsCategory.INVEST,
        source_name: '高瓴创投',
        source_url: 'https://www.hillhousecap.com/',
        source_type: 'investor',
        published_at: now - day - hour * 8,
        collected_at: now - day - hour * 7,
        image_url: '',
        is_headline: false
      } as NewsItem,
      {
        id: 'mock-tech-deepmind',
        title: 'DeepMind 发表数学推理新论文，AlphaGeometry-2 在 IMO 级别题目通过率达 80%',
        summary: 'DeepMind 在 Nature 发表 AlphaGeometry-2 研究成果，该系统在国际数学奥林匹克级别几何题目上的解题通过率达到约80%，较上一代提升显著。研究展示了神经符号方法在复杂推理任务上的潜力。',
        category: NewsCategory.TECH,
        source_name: 'DeepMind',
        source_url: 'https://deepmind.google/research/',
        source_type: 'research',
        published_at: now - day * 2 - hour * 3,
        collected_at: now - day * 2 - hour * 2,
        image_url: '',
        is_headline: false
      } as NewsItem
    ];

    // 按发布时间倒序
    list.sort((a, b) => b.published_at - a.published_at);
    const industries: string[] = ['ai', 'ai', 'embodied', 'ai', 'ai', 'ai', 'semiconductor', 'ai'];
    for (let i = 0; i < list.length; i++) {
      list[i].industry = industries[i] || 'ai';
      list[i].report_count = 1;
      list[i].sources = [];
    }
    return list;
  }

  /**
   * 构造 Mock 分页结果
   */
  private buildMockList(dateStr: string, page: number, pageSize: number): NewsListResult {
    const all = this.getMockItems();

    // 如果查询的不是今天，则返回空列表（模拟该日期无新闻）
    const now = new Date();
    const y = now.getFullYear().toString();
    const m = (now.getMonth() + 1).toString().padStart(2, '0');
    const d = now.getDate().toString().padStart(2, '0');
    const todayStr = `${y}-${m}-${d}`;

    let filtered: NewsItem[];
    if (dateStr === todayStr) {
      filtered = all;
    } else {
      // 历史日期返回少量数据，保证切换日期也能看到内容
      filtered = all.slice(0, Math.min(4, all.length));
    }

    const start = (page - 1) * pageSize;
    const items = filtered.slice(start, start + pageSize);
    const hasMore = start + pageSize < filtered.length;

    const result = new NewsListResult();
    result.items = items;
    result.total = filtered.length;
    result.page = page;
    result.page_size = pageSize;
    result.has_more = hasMore;
    result.last_updated_at = Date.now();
    return result;
  }
}
