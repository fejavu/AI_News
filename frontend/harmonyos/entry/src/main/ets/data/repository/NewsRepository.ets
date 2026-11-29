import { ApiClient } from '../ApiClient';
import { AppLogger } from '../../common/AppLogger';
import { NewsItem, NewsListResult } from '../../common/NewsModel';

const TAG: string = 'NewsRepository';

/**
 * 单页缓存数据
 */
interface CacheEntry {
  result: NewsListResult;
  timestamp: number;
}

/**
 * 新闻数据仓库
 * 负责新闻数据的获取、内存缓存（TTL 5分钟）、分页管理
 * 数据源为 ApiClient（自建后台 REST API），网络失败时 ApiClient 内部已降级 Mock
 */
export class NewsRepository {
  private static instance: NewsRepository | null = null;

  /** API 客户端 */
  private apiClient: ApiClient = ApiClient.getInstance();

  /** 分页缓存：key = `${dateStr}_${page}_${pageSize}` */
  private pageCache: Map<string, CacheEntry> = new Map();

  /** 按日期合并后的全量列表缓存：key = dateStr */
  private dateItemsCache: Map<string, NewsItem[]> = new Map();

  /** 缓存 TTL：5分钟 */
  private readonly CACHE_TTL: number = 5 * 60 * 1000;

  private constructor() {
  }

  static getInstance(): NewsRepository {
    if (!NewsRepository.instance) {
      NewsRepository.instance = new NewsRepository();
    }
    return NewsRepository.instance;
  }

  /**
   * 按日期分页获取新闻列表（带缓存）
   * @param dateStr 日期 YYYY-MM-DD
   * @param page 页码，从1开始
   * @param pageSize 每页条数
   */
  async fetchByDate(dateStr: string, page: number, pageSize: number): Promise<NewsListResult> {
    const cacheKey = `${dateStr}_${page}_${pageSize}`;
    const cached = this.pageCache.get(cacheKey);
    const now = Date.now();

    if (cached && (now - cached.timestamp) < this.CACHE_TTL) {
      AppLogger.info(TAG, `命中分页缓存: ${cacheKey}`);
      return cached.result;
    }

    try {
      const result = await this.apiClient.fetchNewsByDate(dateStr, page, pageSize);

      // 更新缓存
      this.pageCache.set(cacheKey, { result, timestamp: now });

      // 合并到日期全量缓存（用于摘要页左右滑动）
      this.mergeDateItems(dateStr, result.items);

      AppLogger.info(TAG, `获取成功: ${cacheKey}, ${result.items.length}条, hasMore=${result.has_more}`);
      return result;
    } catch (error) {
      AppLogger.error(TAG, `获取新闻失败: ${JSON.stringify(error)}`);
      // 降级：返回旧缓存
      if (cached) {
        AppLogger.warn(TAG, '网络失败，返回旧缓存');
        return cached.result;
      }
      const empty = new NewsListResult();
      empty.page = page;
      empty.page_size = pageSize;
      empty.last_updated_at = now;
      return empty;
    }
  }

  /**
   * 下拉刷新：清除指定日期的所有分页缓存并重新获取第一页
   */
  async refresh(dateStr: string, pageSize: number = 20): Promise<NewsListResult> {
    this.clearDateCache(dateStr);
    return this.fetchByDate(dateStr, 1, pageSize);
  }

  /**
   * 按 id 获取单条新闻
   */
  async fetchById(id: string): Promise<NewsItem | null> {
    // 先从日期缓存中查找
    for (const items of this.dateItemsCache.values()) {
      const found = items.find(item => item.id === id);
      if (found) {
        return found;
      }
    }
    // 缓存未命中，走 API
    return this.apiClient.fetchNewsById(id);
  }

  /**
   * 获取指定日期已缓存的全部新闻（用于摘要页左右滑动切换）
   * 若缓存为空则返回空数组，调用方应先调用 fetchByDate 加载
   */
  getCachedItems(dateStr: string): NewsItem[] {
    return this.dateItemsCache.get(dateStr) || [];
  }

  /**
   * 清除所有缓存
   */
  clearAllCache(): void {
    this.pageCache.clear();
    this.dateItemsCache.clear();
    AppLogger.info(TAG, '清除所有缓存');
  }

  /**
   * 清除指定日期的缓存
   */
  private clearDateCache(dateStr: string): void {
    const keysToDelete: string[] = [];
    this.pageCache.forEach((_, key) => {
      if (key.startsWith(`${dateStr}_`)) {
        keysToDelete.push(key);
      }
    });
    for (const key of keysToDelete) {
      this.pageCache.delete(key);
    }
    this.dateItemsCache.delete(dateStr);
    AppLogger.info(TAG, `清除日期缓存: ${dateStr}`);
  }

  /**
   * 将新拉取的页合并到日期全量缓存（按 id 去重，按发布时间倒序）
   */
  private mergeDateItems(dateStr: string, newItems: NewsItem[]): void {
    const existing = this.dateItemsCache.get(dateStr) || [];
    const idSet = new Set(existing.map(item => item.id));
    const merged = existing.slice();

    for (const item of newItems) {
      if (!idSet.has(item.id)) {
        merged.push(item);
        idSet.add(item.id);
      }
    }

    merged.sort((a, b) => b.published_at - a.published_at);
    this.dateItemsCache.set(dateStr, merged);
  }
}
