import { NewsItem, NewsCategory } from '../common/NewsModel';
import { CATEGORY_LABELS, CATEGORY_COLORS, INDUSTRY_LABELS, INDUSTRY_COLORS } from '../common/Categories';
import { formatTimeAgo } from '../common/DateUtils';

/**
 * 新闻卡片组件
 * 布局：
 *   第一行 = 分类标签(小色块) + 标题(最多2行省略)
 *   第二行 = 摘要(最多2行省略)
 *   第三行 = 来源名称 + 相对时间
 * 整体白色卡片，圆角12，padding 16，margin bottom 10
 */
@Component
export struct NewsCard {
  /** 新闻数据 */
  @Prop item: NewsItem = new NewsItem();
  /** 点击回调（由父页面处理跳转） */
  onClick: (item: NewsItem) => void = () => {};

  private getCategoryLabel(cat: NewsCategory): string {
    return CATEGORY_LABELS[cat] || '其他';
  }

  private getCategoryColor(cat: NewsCategory): string {
    return CATEGORY_COLORS[cat] || '#64748b';
  }

  build() {
    Column() {
      // 第一行：分类标签 + 标题
      Row() {
        if (this.item.industry) {
          Text(INDUSTRY_LABELS[this.item.industry] || this.item.industry)
            .fontSize(11)
            .fontColor('#ffffff')
            .padding({ left: 6, right: 6, top: 2, bottom: 2 })
            .backgroundColor(INDUSTRY_COLORS[this.item.industry] || '#64748b')
            .borderRadius(4)
            .margin({ right: 6 })
            .flexShrink(0)
        }

        Text(this.getCategoryLabel(this.item.category))
          .fontSize(11)
          .fontColor('#ffffff')
          .padding({ left: 6, right: 6, top: 2, bottom: 2 })
          .backgroundColor(this.getCategoryColor(this.item.category))
          .borderRadius(4)
          .margin({ right: 8 })
          .flexShrink(0)

        Text(this.item.title)
          .fontSize(16)
          .fontWeight(FontWeight.Medium)
          .fontColor('#1e293b')
          .maxLines(2)
          .textOverflow({ overflow: TextOverflow.Ellipsis })
          .layoutWeight(1)
      }
      .width('100%')
      .alignItems(VerticalAlign.Top)
      .margin({ bottom: 6 })

      // 第二行：摘要
      Text(this.item.summary)
        .fontSize(13)
        .fontColor('#64748b')
        .maxLines(2)
        .textOverflow({ overflow: TextOverflow.Ellipsis })
        .width('100%')
        .margin({ bottom: 10 })
        .lineHeight(19)

      // 第三行：来源 + 相对时间
      Row() {
        Text(this.item.report_count > 1 ? `${this.item.report_count} 篇来源` : this.item.source_name)
          .fontSize(12)
          .fontColor('#94a3b8')
          .layoutWeight(1)

        Text(formatTimeAgo(this.item.published_at))
          .fontSize(12)
          .fontColor('#94a3b8')
      }
      .width('100%')
    }
    .width('100%')
    .padding(16)
    .backgroundColor('#ffffff')
    .borderRadius(12)
    .margin({ bottom: 10 })
    .onClick(() => {
      this.onClick(this.item);
    })
  }
}
