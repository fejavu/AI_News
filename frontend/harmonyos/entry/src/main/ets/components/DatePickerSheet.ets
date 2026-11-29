import { getRecent7Days, DateOption } from '../common/DateUtils';

/**
 * 日期选择器底部面板
 * 由父页面通过 bindSheet 弹出使用：
 *   .bindSheet($$this.showDatePicker, this.DatePickerBuilder(), { height: 300, ... })
 *
 * 功能：
 *   - 快捷选项：今天 / 昨天 / 前天（横向按钮）
 *   - 日历区域：最近7天，可选日期高亮，当前选中有标记
 *   - 选中后回调 onDateSelect(dateStr)
 */
@Component
export struct DatePickerSheet {
  /** 当前选中的日期 YYYY-MM-DD */
  @Prop selectedDate: string = '';
  /** 选中回调 */
  onDateSelect: (dateStr: string) => void = () => {};

  /** 最近7天日期列表 */
  private recentDays: DateOption[] = getRecent7Days();

  build() {
    Column() {
      // 面板标题
      Text('选择日期')
        .fontSize(16)
        .fontWeight(FontWeight.Bold)
        .fontColor('#1e293b')
        .margin({ top: 8, bottom: 12 })

      // 快捷选项：今天 / 昨天 / 前天
      Row() {
        ForEach(this.recentDays.slice(0, 3), (opt: DateOption) => {
          Text(opt.label)
            .fontSize(14)
            .fontWeight(this.selectedDate === opt.dateStr ? FontWeight.Bold : FontWeight.Medium)
            .fontColor(this.selectedDate === opt.dateStr ? '#ffffff' : '#475569')
            .padding({ left: 20, right: 20, top: 8, bottom: 8 })
            .backgroundColor(this.selectedDate === opt.dateStr ? '#2563eb' : '#f1f5f9')
            .borderRadius(20)
            .margin({ right: 10 })
            .onClick(() => {
              this.onDateSelect(opt.dateStr);
            })
        }, (opt: DateOption) => opt.dateStr)
      }
      .width('100%')
      .justifyContent(FlexAlign.Center)
      .margin({ bottom: 16 })

      // 最近7天日历区域（纵向列表）
      Column() {
        ForEach(this.recentDays, (opt: DateOption) => {
          Row() {
            Text(opt.label)
              .fontSize(15)
              .fontWeight(this.selectedDate === opt.dateStr ? FontWeight.Bold : FontWeight.Medium)
              .fontColor(this.selectedDate === opt.dateStr ? '#2563eb' : '#1e293b')
              .layoutWeight(1)

            if (this.selectedDate === opt.dateStr) {
              Text('✓')
                .fontSize(16)
                .fontColor('#2563eb')
                .fontWeight(FontWeight.Bold)
            }
          }
          .width('100%')
          .padding({ left: 16, right: 16, top: 10, bottom: 10 })
          .backgroundColor(this.selectedDate === opt.dateStr ? '#eff6ff' : Color.Transparent)
          .borderRadius(8)
          .margin({ bottom: 4 })
          .onClick(() => {
            this.onDateSelect(opt.dateStr);
          })
        }, (opt: DateOption) => opt.dateStr)
      }
      .width('100%')
      .layoutWeight(1)
      .padding({ left: 8, right: 8 })
    }
    .width('100%')
    .height('100%')
    .padding({ left: 16, right: 16 })
    .backgroundColor('#ffffff')
  }
}
