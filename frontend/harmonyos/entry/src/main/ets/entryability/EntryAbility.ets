import { UIAbility, Want, AbilityConstant } from '@kit.AbilityKit';
import { window } from '@kit.ArkUI';
import { hilog } from '@kit.PerformanceAnalysisKit';
import { PreferencesRepository } from '../data/repository/PreferencesRepository';
import { AppLogger } from '../common/AppLogger';

const DOMAIN: number = 0x0000;
const TAG: string = 'EntryAbility';

export default class EntryAbility extends UIAbility {
  onCreate(want: Want, launchParam: AbilityConstant.LaunchParam): void {
    hilog.info(DOMAIN, TAG, 'onCreate called');
    // 初始化偏好设置仓库
    PreferencesRepository.getInstance().init(this.context).catch((err: Error) => {
      AppLogger.error(TAG, `Preferences初始化失败: ${err.message}`);
    });
  }

  onDestroy(): void {
    hilog.info(DOMAIN, TAG, 'onDestroy called');
  }

  onWindowStageCreate(windowStage: window.WindowStage): void {
    hilog.info(DOMAIN, TAG, 'onWindowStageCreate called, loading pages/Index');
    windowStage.loadContent('pages/Index', (err) => {
      if (err && err.code) {
        hilog.error(DOMAIN, TAG, 'loadContent failed, code: %{public}d', err.code);
        return;
      }
      hilog.info(DOMAIN, TAG, 'loadContent success');
    });
  }

  onWindowStageDestroy(): void {
    hilog.info(DOMAIN, TAG, 'onWindowStageDestroy called');
  }

  onForeground(): void {
    hilog.info(DOMAIN, TAG, 'onForeground called');
  }

  onBackground(): void {
    hilog.info(DOMAIN, TAG, 'onBackground called');
  }
}
