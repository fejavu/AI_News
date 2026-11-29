import router from '@ohos.router';
import { promptAction } from '@kit.ArkUI';
import { common, wantConstant } from '@kit.AbilityKit';
import { systemShare } from '@kit.SystemShareKit';
import { NewsRepository } from '../data/repository/NewsRepository';
import { CATEGORY_LABELS, CATEGORY_COLORS, INDUSTRY_LABELS, INDUSTRY_COLORS } from '../common/Categories';
import { NewsItem, NewsCategory, EventSource } from '../common/NewsModel';
import { formatDateTime } from '../common/DateUtils';
import { AppLogger } from '../common/AppLogger';

const TAG: string = 'ArticleDetail';

/**
 * 摘要页（新闻详情）
 * 顶部栏：返回 + 分享
 * 内容：分类标签 + 标题 + 发布时间 + 摘要正文 + 来源链接
 * 手势：Swiper 左右滑动切换上一条/下一条
 */
@Entry
@Component
struct ArticleDetail {
  // 路由参数
  @State newsId: string = '';
  @State dateStr: string = '';
  @State startIndex: number = 0;

  // 原始列表（与主页一致，按发布时间倒序：index 0 最新）
  @State originalList: NewsItem[] = [];
  // 展示列表（反转后传给 Swiper：左滑=下一条=更新的）
  @State displayList: NewsItem[] = [];
  @State currentDisplayIndex: number = 0;

  // 首次进入提示
  @State showHint: boolean = false;
  private hintTimer: number = -1;

  private newsRepo: NewsRepository = NewsRepository.getInstance();
  private swiperController: SwiperController = new SwiperController();

  async aboutToAppear(): Promise<void> {
    // 读取路由参数
    const params = router.getParams() as Record<string, string>;
    if (params) {
      this.newsId = params.newsId || '';
      this.dateStr = params.dateStr || '';
      this.startIndex = parseInt(params.index || '0', 10) || 0;
    }

    AppLogger.info(TAG, `进入摘要页: newsId=${this.newsId}, dateStr=${this.dateStr}, index=${this.startIndex}`);

    await this.loadList();
    await this.enrich(this.newsId);

    // 显示左右滑动提示，3秒后消失
    this.showHint = true;
    this.hintTimer = setTimeout(() => {
      this.showHint = false;
      this.hintTimer = -1;
    }, 3000);
  }

  aboutToDisappear(): void {
    if (this.hintTimer !== -1) {
      clearTimeout(this.hintTimer);
      this.hintTimer = -1;
    }
  }

  /**
   * 加载当天新闻列表（优先取仓库缓存）
   */
  private async loadList(): Promise<void> {
    // 先从缓存取
    let cached: NewsItem[] = this.newsRepo.getCachedItems(this.dateStr);

    if (cached.length === 0) {
      // 缓存未命中，拉取第一页
      try {
        const result = await this.newsRepo.fetchByDate(this.dateStr, 1, 20);
        cached = result.items;
      } catch (error) {
        AppLogger.error(TAG, `加载新闻列表失败: ${JSON.stringify(error)}`);
      }
    }

    this.originalList = cached;

    // 反转为 Swiper 展示顺序（左滑=更新的）
    this.displayList = cached.slice().reverse();

    // 定位到当前新闻
    let targetIdx = this.startIndex;
    if (this.newsId) {
      const originalIdx = cached.findIndex(item => item.id === this.newsId);
      if (originalIdx >= 0) {
        targetIdx = originalIdx;
      }
    }
    // 转换为反转后的索引
    this.currentDisplayIndex = cached.length > 0
      ? Math.max(0, cached.length - 1 - targetIdx)
      : 0;
  }

  /**
   * 返回
   */
  private goBack(): void {
    router.back();
  }

  /**
   * 分享当前新闻
   * 内容 = 标题 + 摘要 + 原文链接
   */
  private shareCurrent(): void {
    const item = this.getCurrentItem();
    if (!item) {
      return;
    }
    const content = `${item.title}\n\n${item.summary}\n\n原文链接：${item.source_url}`;
    try {
      systemShare.share({
        selectContext: this.getUIContext(),
        text: content
      } as Record<string, Object>).catch((err: Error) => {
        AppLogger.error(TAG, `调起分享失败: ${err.message}`);
        promptAction.showToast({ message: '分享失败' });
      });
    } catch (error) {
      AppLogger.error(TAG, `分享异常: ${JSON.stringify(error)}`);
      promptAction.showToast({ message: '分享功能暂不可用' });
    }
  }

  private async enrich(id: string): Promise<void> {
    if (!id) {
      return;
    }
    const detail = await this.newsRepo.fetchById(id);
    if (!detail) {
      return;
    }
    const next: NewsItem[] = [];
    for (let i = 0; i < this.displayList.length; i++) {
      const item = this.displayList[i];
      if (item.id === id) {
        item.sources = detail.sources;
        item.summary = detail.summary || item.summary;
        item.title = detail.title || item.title;
        item.report_count = detail.report_count || item.report_count;
        item.source_name = detail.source_name || item.source_name;
        item.source_url = detail.source_url || item.source_url;
      }
      next.push(item);
    }
    this.displayList = next;
  }

  /**
   * 点击来源，调系统浏览器打开原文
   */
  private openUrl(url: string): void {
    if (!url) {
      promptAction.showToast({ message: '暂无原文链接' });
      return;
    }
    try {
      const context = getContext(this) as common.UIAbilityContext;
      context.startAbility({
        action: wantConstant.Action.ACTION_VIEW,
        uri: url
      }).catch((err: Error) => {
        AppLogger.error(TAG, `打开浏览器失败: ${err.message}`);
        promptAction.showToast({ message: '无法打开浏览器' });
      });
    } catch (error) {
      AppLogger.error(TAG, `openUrl 异常: ${JSON.stringify(error)}`);
    }
  }

  private openSource(item: NewsItem): void {
    this.openUrl(item.source_url);
  }

  /**
   * 获取当前 Swiper 页对应的新闻
   */
  private getCurrentItem(): NewsItem | null {
    if (this.displayList.length === 0) {
      return null;
    }
    if (this.currentDisplayIndex < 0 || this.currentDisplayIndex >= this.displayList.length) {
      return null;
    }
    return this.displayList[this.currentDisplayIndex];
  }

  private getCategoryLabel(cat: NewsCategory): string {
    return CATEGORY_LABELS[cat] || '其他';
  }

  private getCategoryColor(cat: NewsCategory): string {
    return CATEGORY_COLORS[cat] || '#64748b';
  }

  build() {
    Column() {
      // ===== 顶部栏 =====
      Row() {
        // 返回按钮
        Text('←')
          .fontSize(24)
          .fontColor('#1e293b')
          .padding({ left: 4, right: 12, top: 8, bottom: 8 })
          .onClick(() => {
            this.goBack();
          })

        Blank()

        // 分享按钮
        Text('↗')
          .fontSize(22)
          .fontColor('#1e293b')
          .padding({ left: 12, right: 4, top: 8, bottom: 8 })
          .onClick(() => {
            this.shareCurrent();
          })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 10, bottom: 10 })
      .backgroundColor('#ffffff')

      // ===== 内容区（Swiper 左右滑动） =====
      Swiper(this.swiperController) {
        ForEach(this.displayList, (item: NewsItem) => {
          this.DetailPage(item)
        }, (item: NewsItem) => item.id)
      }
      .width('100%')
      .layoutWeight(1)
      .loop(false)
      .index(this.currentDisplayIndex)
      .duration(300)
      .onChange((index: number) => {
        this.currentDisplayIndex = index;
        const current = this.displayList[index];
        if (current) {
          this.enrich(current.id);
        }
        // 切换后隐藏提示
        if (this.showHint) {
          this.showHint = false;
          if (this.hintTimer !== -1) {
            clearTimeout(this.hintTimer);
            this.hintTimer = -1;
          }
        }
      })

      // ===== 首次进入手势提示 =====
      if (this.showHint) {
        Row() {
          Text('← 右滑看上一条  左滑看下一条 →')
            .fontSize(12)
            .fontColor('#94a3b8')
        }
        .width('100%')
        .padding({ top: 8, bottom: 12 })
        .justifyContent(FlexAlign.Center)
        .backgroundColor('#ffffff')
      }
    }
    .width('100%')
    .height('100%')
    .backgroundColor('#ffffff')
  }

  /**
   * 单条新闻详情页内容
   */
  @Builder
  DetailPage(item: NewsItem) {
    Scroll() {
      Column() {
        // 分类标签
        Row() {
          if (item.industry) {
            Text(INDUSTRY_LABELS[item.industry] || item.industry)
              .fontSize(12)
              .fontColor('#ffffff')
              .padding({ left: 8, right: 8, top: 3, bottom: 3 })
              .backgroundColor(INDUSTRY_COLORS[item.industry] || '#64748b')
              .borderRadius(4)
              .margin({ right: 8 })
          }
          Text(this.getCategoryLabel(item.category))
            .fontSize(12)
            .fontColor('#ffffff')
            .padding({ left: 8, right: 8, top: 3, bottom: 3 })
            .backgroundColor(this.getCategoryColor(item.category))
            .borderRadius(4)
        }
        .width('100%')
        .margin({ bottom: 12 })

        // 标题（大号加粗，可换行）
        Text(item.title)
          .fontSize(22)
          .fontWeight(FontWeight.Bold)
          .fontColor('#1a1a2e')
          .width('100%')
          .lineHeight(30)
          .margin({ bottom: 10 })

        // 发布时间
        Text(formatDateTime(item.published_at))
          .fontSize(13)
          .fontColor('#94a3b8')
          .width('100%')
          .margin({ bottom: 16 })

        // 分隔线
        Divider()
          .strokeWidth(1)
          .color('#e5e7eb')
          .margin({ bottom: 16 })

        // 摘要正文（完整显示，行高1.8）
        Text(item.summary)
          .fontSize(16)
          .fontColor('#1e293b')
          .width('100%')
          .lineHeight(29)
          .margin({ bottom: 16 })

        // 分隔线
        Divider()
          .strokeWidth(1)
          .color('#e5e7eb')
          .margin({ bottom: 16 })

        // 来源
        if (item.sources.length > 0) {
          Text('来源')
            .fontSize(14)
            .fontColor('#6b7280')
            .width('100%')
            .margin({ bottom: 8 })
          ForEach(item.sources, (src: EventSource) => {
            Text(src.source_name || src.title)
              .fontSize(14)
              .fontColor('#2563eb')
              .fontWeight(FontWeight.Medium)
              .width('100%')
              .margin({ bottom: 8 })
              .onClick(() => {
                this.openUrl(src.source_url);
              })
          }, (src: EventSource) => src.source_url + src.title)
        } else {
          Row() {
            Text('来源：')
              .fontSize(14)
              .fontColor('#6b7280')
            Text(item.source_name)
              .fontSize(14)
              .fontColor('#2563eb')
              .fontWeight(FontWeight.Medium)
              .onClick(() => {
                this.openSource(item);
              })
          }
          .width('100%')
          .margin({ bottom: 24 })
        }
      }
      .width('100%')
      .padding({ left: 20, right: 20, top: 16, bottom: 24 })
    }
    .width('100%')
    .layoutWeight(1)
    .scrollBar(BarState.Auto)
    .align(Alignment.Top)
  }
}
