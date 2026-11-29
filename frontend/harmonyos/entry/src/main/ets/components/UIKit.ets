/**
 * AI快报 通用 UI 组件
 * 包含加载态、错误态、空状态、骨架屏占位
 */

/** 页面加载状态机 */
export enum LoadingStatus {
  IDLE = 0,
  LOADING = 1,
  SUCCESS = 2,
  ERROR = 3,
  EMPTY = 4
}

/** 通用加载中视图 */
@Component
export struct LoadingView {
  build() {
    Column() {
      Progress()
        .width(40)
        .height(40)
        .color('#0ea5e9')

      Text('加载中...')
        .fontSize(14)
        .fontColor('#94a3b8')
        .margin({ top: 12 })
    }
    .width('100%')
    .height(240)
    .justifyContent(FlexAlign.Center)
  }
}

/** 通用错误视图（带重试按钮） */
@Component
export struct ErrorView {
  message: string = '加载失败，请稍后重试';
  onRetry: () => void = () => {};

  build() {
    Column() {
      Text('😕')
        .fontSize(40)
        .margin({ bottom: 12 })

      Text(this.message)
        .fontSize(14)
        .fontColor('#94a3b8')
        .margin({ bottom: 16 })

      Button('重新加载')
        .fontSize(14)
        .backgroundColor('#0ea5e9')
        .borderRadius(20)
        .height(36)
        .onClick(() => {
          this.onRetry();
        })
    }
    .width('100%')
    .height(280)
    .justifyContent(FlexAlign.Center)
  }
}

/** 通用空状态视图 */
@Component
export struct EmptyView {
  message: string = '暂无新闻';

  build() {
    Column() {
      Text('📭')
        .fontSize(40)
        .margin({ bottom: 12 })

      Text(this.message)
        .fontSize(14)
        .fontColor('#94a3b8')
    }
    .width('100%')
    .height(240)
    .justifyContent(FlexAlign.Center)
  }
}

/**
 * 骨架屏占位卡片
 * 模拟新闻卡片布局，灰色块带呼吸动画
 */
@Component
export struct SkeletonCard {
  @State private opacityValue: number = 0.4;

  aboutToAppear(): void {
    // 启动呼吸动画
    this.animateShimmer();
  }

  private animateShimmer(): void {
    animateTo({
      duration: 1200,
      iterations: -1,
      playMode: PlayMode.Alternate,
      curve: Curve.EaseInOut
    }, () => {
      this.opacityValue = 0.9;
    });
  }

  build() {
    Column() {
      // 第一行：标签块 + 标题块
      Row() {
        Column()
          .width(40)
          .height(16)
          .backgroundColor('#e2e8f0')
          .borderRadius(4)
          .opacity(this.opacityValue)
          .margin({ right: 8 })

        Column()
          .layoutWeight(1)
          .height(16)
          .backgroundColor('#e2e8f0')
          .borderRadius(4)
          .opacity(this.opacityValue)
      }
      .width('100%')
      .margin({ bottom: 10 })

      // 摘要行
      Column()
        .width('100%')
        .height(14)
        .backgroundColor('#eef2f7')
        .borderRadius(4)
        .opacity(this.opacityValue)
        .margin({ bottom: 8 })

      Column()
        .width('85%')
        .height(14)
        .backgroundColor('#eef2f7')
        .borderRadius(4)
        .opacity(this.opacityValue)
        .margin({ bottom: 14 })

      // 底部行
      Row() {
        Column()
          .width(80)
          .height(12)
          .backgroundColor('#eef2f7')
          .borderRadius(4)
          .opacity(this.opacityValue)

        Column()
          .width(50)
          .height(12)
          .backgroundColor('#eef2f7')
          .borderRadius(4)
          .opacity(this.opacityValue)
          .margin({ left: 'auto' })
      }
      .width('100%')
    }
    .width('100%')
    .padding(16)
    .backgroundColor('#ffffff')
    .borderRadius(12)
    .margin({ bottom: 10 })
  }
}
