import { hilog } from '@kit.PerformanceAnalysisKit';

const DOMAIN: number = 0x0000;

/**
 * 应用日志封装
 * 统一日志格式，便于后续接入日志上报或分级控制
 */
export class AppLogger {
  static info(tag: string, message: string): void {
    hilog.info(DOMAIN, tag, '%{public}s', message);
  }

  static error(tag: string, message: string): void {
    hilog.error(DOMAIN, tag, '%{public}s', message);
  }

  static warn(tag: string, message: string): void {
    hilog.warn(DOMAIN, tag, '%{public}s', message);
  }

  static debug(tag: string, message: string): void {
    hilog.debug(DOMAIN, tag, '%{public}s', message);
  }
}
