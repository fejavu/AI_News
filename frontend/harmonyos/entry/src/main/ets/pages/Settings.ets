import router from '@ohos.router';
import { promptAction } from '@kit.ArkUI';
import { common, wantConstant } from '@kit.AbilityKit';
import { NewsRepository } from '../data/repository/NewsRepository';
import { PreferencesRepository } from '../data/repository/PreferencesRepository';
import { AppLogger } from '../common/AppLogger';

const TAG: string = 'Settings';
const PUSH_KEY: string = 'push_morning_report';

/**
 * 设置页
 * 分组列表：推送设置 / 账号设置 / 缓存管理 / 关于我们
 */
@Entry
@Component
struct Settings {
  // 推送开关（从 Preferences 读取，默认关）
  @State pushEnabled: boolean = false;

  private prefs: PreferencesRepository = PreferencesRepository.getInstance();
  private newsRepo: NewsRepository = NewsRepository.getInstance();

  async aboutToAppear(): Promise<void> {
    // 读取推送开关状态
    this.pushEnabled = await this.prefs.getBoolean(PUSH_KEY, false);
  }

  /**
   * 返回主页
   */
  private goBack(): void {
    router.back();
  }

  /**
   * 推送开关变更
   */
  private async onPushToggleChange(isOn: boolean): Promise<void> {
    this.pushEnabled = isOn;
    await this.prefs.putBoolean(PUSH_KEY, isOn);
    AppLogger.info(TAG, `推送开关: ${isOn ? '开启' : '关闭'}`);
    if (isOn) {
      promptAction.showToast({ message: '早报推送已开启，每天09:00推送' });
    } else {
      promptAction.showToast({ message: '早报推送已关闭' });
    }
  }

  /**
   * 占位功能提示
   */
  private showTodoToast(): void {
    promptAction.showToast({ message: '功能开发中' });
  }

  /**
   * 清除缓存
   */
  private clearCache(): void {
    this.newsRepo.clearAllCache();
    promptAction.showToast({ message: '缓存已清除' });
    AppLogger.info(TAG, '用户手动清除缓存');
  }

  /**
   * 跳转隐私政策
   */
  private openPrivacy(): void {
    router.pushUrl({ url: 'pages/Privacy' }).catch((err: Error) => {
      AppLogger.error(TAG, `跳转隐私政策失败: ${err.message}`);
    });
  }

  /**
   * 调起邮件客户端反馈
   */
  private openFeedback(): void {
    try {
      const context = getContext(this) as common.UIAbilityContext;
      context.startAbility({
        action: wantConstant.Action.ACTION_SENDTO,
        uri: 'mailto:feedback@aikuaibao.com?subject=AI快报意见反馈'
      }).catch((err: Error) => {
        AppLogger.error(TAG, `调起邮件失败: ${err.message}`);
        promptAction.showToast({ message: '未找到邮件客户端' });
      });
    } catch (error) {
      AppLogger.error(TAG, `openFeedback 异常: ${JSON.stringify(error)}`);
      promptAction.showToast({ message: '调起邮件失败' });
    }
  }

  build() {
    Column() {
      // ===== 顶部栏 =====
      Row() {
        Text('←')
          .fontSize(24)
          .fontColor('#1e293b')
          .padding({ left: 4, right: 12, top: 8, bottom: 8 })
          .onClick(() => {
            this.goBack();
          })

        Text('设置')
          .fontSize(18)
          .fontWeight(FontWeight.Bold)
          .fontColor('#1a1a2e')
          .layoutWeight(1)
          .margin({ left: 4 })
      }
      .width('100%')
      .padding({ left: 16, right: 16, top: 10, bottom: 12 })
      .backgroundColor('#ffffff')

      Scroll() {
        Column() {
          // ===== 推送设置分组 =====
          this.GroupTitle('推送设置')
          this.CardContainer() {
            this.SettingRow('给我推送早报') {
              Toggle({ type: ToggleType.Switch, isOn: this.pushEnabled })
                .selectedColor('#2563eb')
                .onChange((isOn: boolean) => {
                  this.onPushToggleChange(isOn);
                })
            }
            this.DividerRow()
            this.SettingRow('推送时间') {
              Text('09:00')
                .fontSize(14)
                .fontColor('#9ca3af')
            }
          }

          // ===== 账号设置分组 =====
          this.GroupTitle('账号设置')
          this.CardContainer() {
            this.NavRow('绑定华为账号', () => {
              this.showTodoToast();
            })
          }

          // ===== 缓存管理分组 =====
          this.GroupTitle('缓存管理')
          this.CardContainer() {
            this.NavRow('清除缓存', () => {
              this.clearCache();
            })
          }

          // ===== 关于我们分组 =====
          this.GroupTitle('关于我们')
          this.CardContainer() {
            this.SettingRow('版本号') {
              Text('v1.0.0')
                .fontSize(14)
                .fontColor('#9ca3af')
            }
            this.DividerRow()
            this.NavRow('隐私政策', () => {
              this.openPrivacy();
            })
            this.DividerRow()
            this.NavRow('用户协议', () => {
              this.showTodoToast();
            })
            this.DividerRow()
            this.NavRow('意见反馈', () => {
              this.openFeedback();
            })
          }
        }
        .width('100%')
        .padding({ left: 12, right: 12, top: 8, bottom: 24 })
      }
      .width('100%')
      .layoutWeight(1)
      .backgroundColor('#f5f6f8')
      .scrollBar(BarState.Auto)
    }
    .width('100%')
    .height('100%')
    .backgroundColor('#f5f6f8')
  }

  /** 分组标题（灰色小字） */
  @Builder
  GroupTitle(title: string) {
    Text(title)
      .fontSize(12)
      .fontColor('#9ca3af')
      .margin({ left: 8, top: 16, bottom: 8 })
      .width('100%')
  }

  /** 卡片容器（白色圆角） */
  @Builder
  CardContainer(content: () => void) {
    Column() {
      content()
    }
    .width('100%')
    .backgroundColor('#ffffff')
    .borderRadius(12)
    .clip(true)
  }

  /** 普通设置行（左侧标题 + 右侧自定义内容） */
  @Builder
  SettingRow(title: string, content: () => void) {
    Row() {
      Text(title)
        .fontSize(15)
        .fontColor('#1e293b')
        .layoutWeight(1)
      content()
    }
    .width('100%')
    .padding({ left: 16, right: 16, top: 14, bottom: 14 })
  }

  /** 可点击导航行（左侧标题 + 右侧箭头） */
  @Builder
  NavRow(title: string, onTap: () => void) {
    Row() {
      Text(title)
        .fontSize(15)
        .fontColor('#1e293b')
        .layoutWeight(1)
      Text('›')
        .fontSize(20)
        .fontColor('#cbd5e1')
    }
    .width('100%')
    .padding({ left: 16, right: 16, top: 14, bottom: 14 })
    .backgroundColor(Color.Transparent)
    .onClick(() => {
      onTap();
    })
  }

  /** 行内分隔线 */
  @Builder
  DividerRow() {
    Divider()
      .strokeWidth(0.5)
      .color('#f1f5f9')
      .margin({ left: 16 })
  }
}
