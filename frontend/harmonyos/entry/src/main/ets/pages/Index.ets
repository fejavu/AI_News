import router from '@ohos.router';
import { NewsRepository } from '../data/repository/NewsRepository';
import { NewsItem, NewsListResult } from '../common/NewsModel';
import { AppLogger } from '../common/AppLogger';
import {
  formatDateStr,
  formatHHmm,
  getRecent7Days,
  DateOption
} from '../common/DateUtils';
import {
  LoadingStatus,
  LoadingView,
  ErrorView,
  EmptyView,
  SkeletonCard
} from '../components/UIKit';
import { NewsCard } from '../components/NewsCard';
import { DatePickerSheet } from '../components/DatePickerSheet';

const TAG: string = 'Index';
const PAGE_SIZE: number = 20;

/**
 * 主页
 * 顶部栏(左日期选择器 + 中"AI快报" + 右设置) + 刷新提示条 + 新闻平铺列表
 * 支持下拉刷新、上拉加载更多、日期切换、左右跳转摘要页
 */
@Entry
@Component
struct Index {
  // 当前选中日期
  @State currentDateStr: string = formatDateStr(new Date());
  @State currentDateLabel: string = '今天';

  // 新闻列表
  @State newsList: NewsItem[] = [];
  @State loadingStatus: LoadingStatus = LoadingStatus.IDLE;
  @State isRefreshing: boolean = false;
  @State isLoadingMore: boolean = false;
  @State hasMore: boolean = false;
  @State currentPage: number = 1;

  // 日期选择器面板
  @State showDatePicker: boolean = false;

  // 刷新提示条
  @State refreshMessage: string = '';
  @State showRefreshMessage: boolean = false;
  private refreshTimer: number = -1;

  // 上次更新时间
  @State lastUpdatedAt: number = 0;

  private newsRepo: NewsRepository = NewsRepository.getInstance();
  private listScroller: Scroller = new Scroller();

  async aboutToAppear(): Promise<void> {
    AppLogger.info(TAG, '主页加载，默认日期=' + this.currentDateStr);
    await this.loadFirstPage();
  }

  /**
   * 加载第一页（首次进入 / 切换日期）
   */
  private async loadFirstPage(): Promise<void> {
    this.loadingStatus = LoadingStatus.LOADING;
    this.currentPage = 1;
    this.hasMore = false;
    this.newsList = [];

    try {
      const result: NewsListResult = await this.newsRepo.fetchByDate(this.currentDateStr, 1, PAGE_SIZE);
      this.newsList = result.items;
      this.hasMore = result.has_more;
      this.lastUpdatedAt = result.last_updated_at;

      if (this.newsList.length === 0) {
        this.loadingStatus = LoadingStatus.EMPTY;
      } else {
        this.loadingStatus = LoadingStatus.SUCCESS;
      }
      AppLogger.info(TAG, `第一页加载完成: ${this.newsList.length}条, hasMore=${this.hasMore}`);
    } catch (error) {
      AppLogger.error(TAG, `第一页加载失败: ${JSON.stringify(error)}`);
      this.loadingStatus = LoadingStatus.ERROR;
    }
  }

  /**
   * 下拉刷新
   */
  private async doRefresh(): Promise<void> {
    if (this.isRefreshing) {
      return;
    }
    this.isRefreshing = true;
    this.showRefreshBar('正在拉取信息...');

    try {
      const result: NewsListResult = await this.newsRepo.refresh(this.currentDateStr, PAGE_SIZE);
      // 去重合并到顶部
      const existingIds = new Set(this.newsList.map(item => item.id));
      const newItems = result.items.filter(item => !existingIds.has(item.id));
      this.newsList = newItems.concat(this.newsList);
      this.hasMore = result.has_more;
      this.lastUpdatedAt = result.last_updated_at;
      this.currentPage = 1;

      if (this.newsList.length === 0) {
        this.loadingStatus = LoadingStatus.EMPTY;
      } else {
        this.loadingStatus = LoadingStatus.SUCCESS;
      }

      const timeStr = formatHHmm(Date.now());
      this.showRefreshBar(`已更新 ${timeStr}`, 2000);
      AppLogger.info(TAG, '下拉刷新成功');
    } catch (error) {
      AppLogger.error(TAG, `下拉刷新失败: ${JSON.stringify(error)}`);
      this.showRefreshBar('更新失败，请检查网络', 2000);
    } finally {
      this.isRefreshing = false;
    }
  }

  /**
   * 上拉加载更多
   */
  private async loadMore(): Promise<void> {
    if (!this.hasMore || this.isLoadingMore || this.isRefreshing) {
      return;
    }
    this.isLoadingMore = true;
    try {
      const nextPage = this.currentPage + 1;
      const result: NewsListResult = await this.newsRepo.fetchByDate(this.currentDateStr, nextPage, PAGE_SIZE);

      const existingIds = new Set(this.newsList.map(item => item.id));
      for (const item of result.items) {
        if (!existingIds.has(item.id)) {
          this.newsList.push(item);
        }
      }
      this.currentPage = nextPage;
      this.hasMore = result.has_more;
      AppLogger.info(TAG, `加载更多成功: 第${nextPage}页, 累计${this.newsList.length}条`);
    } catch (error) {
      AppLogger.error(TAG, `加载更多失败: ${JSON.stringify(error)}`);
    } finally {
      this.isLoadingMore = false;
    }
  }

  /**
   * 日期选择回调
   */
  private async onDateSelected(dateStr: string): Promise<void> {
    this.showDatePicker = false;
    if (this.currentDateStr === dateStr) {
      return;
    }
    this.currentDateStr = dateStr;
    this.currentDateLabel = this.getDateLabel(dateStr);
    AppLogger.info(TAG, `切换日期到 ${dateStr}`);

    // 列表回顶部并重新加载
    this.listScroller.scrollTo(0);
    await this.loadFirstPage();
  }

  /**
   * 打开摘要页
   */
  private openArticle(item: NewsItem): void {
    // 计算当前索引
    const index = this.newsList.findIndex(n => n.id === item.id);
    const params: Record<string, string> = {
      newsId: item.id,
      dateStr: this.currentDateStr,
      index: index >= 0 ? index.toString() : '0'
    };
    router.pushUrl({
      url: 'pages/ArticleDetail',
      params: params
    }).catch((err: Error) => {
      AppLogger.error(TAG, `跳转摘要页失败: ${err.message}`);
    });
  }

  /**
   * 跳转到设置页
   */
  private openSettings(): void {
    router.pushUrl({ url: 'pages/Settings' }).catch((err: Error) => {
      AppLogger.error(TAG, `跳转设置页失败: ${err.message}`);
    });
  }

  /**
   * 根据 dateStr 获取展示标签
   */
  private getDateLabel(dateStr: string): string {
    const days: DateOption[] = getRecent7Days();
    for (const d of days) {
      if (d.dateStr === dateStr) {
        return d.label;
      }
    }
    // 兜底解析
    const parts = dateStr.split('-');
    if (parts.length === 3) {
      return `${parseInt(parts[1], 10)}月${parseInt(parts[2], 10)}日`;
    }
    return dateStr;
  }

  /**
   * 显示刷新提示条
   * @param text 提示文字
   * @param autoHideMs 自动隐藏毫秒数（0表示不自动隐藏）
   */
  private showRefreshBar(text: string, autoHideMs: number = 0): void {
    this.refreshMessage = text;
    this.showRefreshMessage = true;

    if (this.refreshTimer !== -1) {
      clearTimeout(this.refreshTimer);
      this.refreshTimer = -1;
    }
    if (autoHideMs > 0) {
      this.refreshTimer = setTimeout(() => {
        this.showRefreshMessage = false;
        this.refreshTimer = -1;
      }, autoHideMs);
    }
  }

  build() {
    Column() {
      // ===== 顶部栏 =====
      Row() {
        // 左侧：日期按钮
        Row() {
          Text(this.currentDateLabel)
            .fontSize(15)
            .fontColor('#1e293b')
            .fontWeight(FontWeight.Medium)
          Text(' ▼')
            .fontSize(11)
            .fontColor('#64748b')
        }
        .padding({ left: 4, right: 4, top: 6, bottom: 6 })
        .onClick(() => {
          this.showDatePicker = true;
        })

        // 中间：标题
        Text('AI快报')
          .fontSize(20)
          .fontWeight(FontWeight.Bold)
          .fontColor('#1a1a2e')
          .layoutWeight(1)
          .textAlign(TextAlign.Center)

        // 右侧：设置图标
        Text('⚙')
          .fontSize(22)
          .fontColor('#475569')
          .padding({ left: 4, right: 4, top: 6, bottom: 6 })
          .onClick(() => {
            this.openSettings();
          })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 10, bottom: 10 })
      .backgroundColor('#ffffff')

      // ===== 刷新提示条 =====
      if (this.showRefreshMessage) {
        Row() {
          Text(this.refreshMessage)
            .fontSize(12)
            .fontColor('#64748b')
        }
        .width('100%')
        .padding({ top: 6, bottom: 6 })
        .justifyContent(FlexAlign.Center)
        .backgroundColor('#f1f5f9')
      }

      // ===== 内容区域 =====
      if (this.loadingStatus === LoadingStatus.LOADING && this.newsList.length === 0) {
        // 骨架屏
        Column() {
          ForEach([0, 1, 2, 3, 4], (_: number) => {
            SkeletonCard()
          }, (i: number) => i.toString())
        }
        .width('100%')
        .layoutWeight(1)
        .backgroundColor('#f8fafc')
        .padding({ left: 12, right: 12, top: 10 })
        .alignItems(HorizontalAlign.Center)
      } else if (this.loadingStatus === LoadingStatus.ERROR) {
        ErrorView({
          message: '新闻加载失败，请检查网络连接',
          onRetry: () => {
            this.loadFirstPage();
          }
        })
      } else if (this.loadingStatus === LoadingStatus.EMPTY) {
        EmptyView({ message: '该日期暂无相关新闻' })
      } else {
        // 新闻列表（下拉刷新 + 上拉加载）
        Refresh({ refreshing: $$this.isRefreshing }) {
          List({ scroller: this.listScroller }) {
            ForEach(this.newsList, (item: NewsItem) => {
              ListItem() {
                NewsCard({
                  item: item,
                  onClick: (it: NewsItem) => {
                    this.openArticle(it);
                  }
                })
              }
            }, (item: NewsItem) => item.id)

            // 底部：加载更多中
            if (this.isLoadingMore) {
              ListItem() {
                LoadingView()
              }
            }

            // 底部：已经到底
            if (!this.hasMore && this.newsList.length > 0) {
              ListItem() {
                Row() {
                  Text('— 已经到底啦 —')
                    .fontSize(12)
                    .fontColor('#cbd5e1')
                }
                .width('100%')
                .height(40)
                .justifyContent(FlexAlign.Center)
              }
            }
          }
          .width('100%')
          .layoutWeight(1)
          .backgroundColor('#f8fafc')
          .padding({ left: 12, right: 12, top: 10 })
          .scrollBar(BarState.Auto)
          .onReachEnd(() => {
            this.loadMore();
          })
        }
        .width('100%')
        .layoutWeight(1)
        .onRefreshing(() => {
          this.doRefresh();
        })
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor('#f8fafc')
    // 日期选择器底部弹窗
    .bindSheet($$this.showDatePicker, this.DatePickerBuilder(), {
      height: 300,
      dragBar: true,
      backgroundColor: Color.White,
      onDisappear: () => {
        AppLogger.info(TAG, '日期选择器关闭');
      }
    })
  }

  @Builder
  DatePickerBuilder() {
    DatePickerSheet({
      selectedDate: this.currentDateStr,
      onDateSelect: (date: string) => {
        this.onDateSelected(date);
      }
    })
  }
}
