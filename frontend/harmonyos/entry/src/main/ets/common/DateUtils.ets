/**
 * AI快报 日期工具
 * 统一全项目的日期格式化和日期选择逻辑
 */

/**
 * 将 Date 对象格式化为 YYYY-MM-DD
 */
export function formatDateStr(d: Date): string {
  const y = d.getFullYear().toString();
  const m = (d.getMonth() + 1).toString().padStart(2, '0');
  const day = d.getDate().toString().padStart(2, '0');
  return `${y}-${m}-${day}`;
}

/**
 * 格式化日期标签（用于顶部日期按钮和日期选择器）
 * @param timestamp 时间戳（毫秒）
 * @returns 今天 / 昨天 / M月D日
 */
export function formatDateLabel(timestamp: number): string {
  const date = new Date(timestamp);
  const now = new Date();

  const isToday = date.toDateString() === now.toDateString();
  const yesterday = new Date(now.getTime() - 86400000);
  const isYesterday = yesterday.toDateString() === date.toDateString();

  if (isToday) return '今天';
  if (isYesterday) return '昨天';
  return `${date.getMonth() + 1}月${date.getDate()}日`;
}

/**
 * 格式化相对时间（用于新闻卡片的时间显示）
 * @param timestamp 毫秒时间戳
 * @returns 刚刚 / N分钟前 / N小时前 / N天前 / MM-DD
 */
export function formatTimeAgo(timestamp: number): string {
  const now = Date.now();
  const diffMs = now - timestamp;
  const diffMin = Math.floor(diffMs / 60000);
  const diffHour = Math.floor(diffMin / 60);
  const diffDay = Math.floor(diffHour / 24);

  if (diffMin < 1) return '刚刚';
  if (diffMin < 60) return `${diffMin}分钟前`;
  if (diffHour < 24) return `${diffHour}小时前`;
  if (diffDay < 7) return `${diffDay}天前`;

  const date = new Date(timestamp);
  const m = (date.getMonth() + 1).toString().padStart(2, '0');
  const d = date.getDate().toString().padStart(2, '0');
  return `${m}-${d}`;
}

/**
 * 格式化为 HH:mm（24小时制）
 */
export function formatHHmm(timestamp: number): string {
  const d = new Date(timestamp);
  const h = d.getHours().toString().padStart(2, '0');
  const m = d.getMinutes().toString().padStart(2, '0');
  return `${h}:${m}`;
}

/**
 * 格式化为 YYYY-MM-DD HH:mm（用于摘要页发布时间）
 */
export function formatDateTime(timestamp: number): string {
  const d = new Date(timestamp);
  const y = d.getFullYear().toString();
  const m = (d.getMonth() + 1).toString().padStart(2, '0');
  const day = d.getDate().toString().padStart(2, '0');
  const hh = d.getHours().toString().padStart(2, '0');
  const mm = d.getMinutes().toString().padStart(2, '0');
  return `${y}-${m}-${day} ${hh}:${mm}`;
}

/**
 * 判断 YYYY-MM-DD 字符串是否为今天
 */
export function isToday(dateStr: string): boolean {
  return dateStr === formatDateStr(new Date());
}

/**
 * 单个日期选项
 */
export interface DateOption {
  /** 日期字符串 YYYY-MM-DD */
  dateStr: string;
  /** 展示标签：今天 / 昨天 / 前天 / M月D日 */
  label: string;
}

/**
 * 获取最近7天的日期列表（从今天开始，共7天，按时间从新到旧排列）
 * 第0项为今天，第1项为昨天，第2项为前天，其余为 M月D日
 */
export function getRecent7Days(): DateOption[] {
  const result: DateOption[] = [];
  const now = new Date();

  for (let i = 0; i < 7; i++) {
    const d = new Date(now.getTime() - i * 86400000);
    const dateStr = formatDateStr(d);
    let label: string;
    if (i === 0) {
      label = '今天';
    } else if (i === 1) {
      label = '昨天';
    } else if (i === 2) {
      label = '前天';
    } else {
      label = `${d.getMonth() + 1}月${d.getDate()}日`;
    }
    result.push({ dateStr, label });
  }

  return result;
}
