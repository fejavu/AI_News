import { preferences } from '@kit.ArkData';
import { common } from '@kit.AbilityKit';
import { AppLogger } from '../../common/AppLogger';

const TAG: string = 'PreferencesRepository';
const STORE_NAME: string = 'ai_express_prefs';

/**
 * 偏好设置仓库
 * 基于 ArkData preferences 实现轻量级键值存储
 */
export class PreferencesRepository {
  private static instance: PreferencesRepository | null = null;
  private prefs: preferences.Preferences | null = null;
  private context: common.UIAbilityContext | null = null;

  private constructor() {
  }

  static getInstance(): PreferencesRepository {
    if (!PreferencesRepository.instance) {
      PreferencesRepository.instance = new PreferencesRepository();
    }
    return PreferencesRepository.instance;
  }

  /**
   * 初始化，必须在使用前调用
   */
  async init(context: common.UIAbilityContext): Promise<void> {
    if (this.prefs) {
      return;
    }
    try {
      this.context = context;
      this.prefs = await preferences.getPreferences(context, STORE_NAME);
      AppLogger.info(TAG, 'Preferences初始化成功');
    } catch (error) {
      AppLogger.error(TAG, `Preferences初始化失败: ${JSON.stringify(error)}`);
    }
  }

  private ensureReady(): boolean {
    if (!this.prefs) {
      AppLogger.warn(TAG, 'Preferences未初始化，请先调用 init()');
      return false;
    }
    return true;
  }

  async getString(key: string, def: string): Promise<string> {
    if (!this.ensureReady()) return def;
    try {
      return (await this.prefs!.get(key, def)) as string;
    } catch (error) {
      AppLogger.error(TAG, `getString失败: ${key}`);
      return def;
    }
  }

  async putString(key: string, value: string): Promise<void> {
    if (!this.ensureReady()) return;
    try {
      await this.prefs!.put(key, value);
      await this.prefs!.flush();
    } catch (error) {
      AppLogger.error(TAG, `putString失败: ${key}`);
    }
  }

  async getBoolean(key: string, def: boolean): Promise<boolean> {
    if (!this.ensureReady()) return def;
    try {
      return (await this.prefs!.get(key, def)) as boolean;
    } catch (error) {
      AppLogger.error(TAG, `getBoolean失败: ${key}`);
      return def;
    }
  }

  async putBoolean(key: string, value: boolean): Promise<void> {
    if (!this.ensureReady()) return;
    try {
      await this.prefs!.put(key, value);
      await this.prefs!.flush();
    } catch (error) {
      AppLogger.error(TAG, `putBoolean失败: ${key}`);
    }
  }

  async getNumber(key: string, def: number): Promise<number> {
    if (!this.ensureReady()) return def;
    try {
      return (await this.prefs!.get(key, def)) as number;
    } catch (error) {
      AppLogger.error(TAG, `getNumber失败: ${key}`);
      return def;
    }
  }

  async putNumber(key: string, value: number): Promise<void> {
    if (!this.ensureReady()) return;
    try {
      await this.prefs!.put(key, value);
      await this.prefs!.flush();
    } catch (error) {
      AppLogger.error(TAG, `putNumber失败: ${key}`);
    }
  }

  async remove(key: string): Promise<void> {
    if (!this.ensureReady()) return;
    try {
      await this.prefs!.delete(key);
      await this.prefs!.flush();
    } catch (error) {
      AppLogger.error(TAG, `remove失败: ${key}`);
    }
  }

  async clearAll(): Promise<void> {
    if (!this.ensureReady()) return;
    try {
      await this.prefs!.clear();
      await this.prefs!.flush();
      AppLogger.info(TAG, '已清除所有偏好设置');
    } catch (error) {
      AppLogger.error(TAG, 'clearAll失败');
    }
  }
}
