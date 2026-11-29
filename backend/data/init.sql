-- ============================================================
-- AI Express 数据库初始化脚本（MySQL 8.0）
-- docker-compose 首次启动时自动执行
-- ============================================================
CREATE DATABASE IF NOT EXISTS ai_express
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_general_ci;

USE ai_express;

-- ---------- 新闻条目表 ----------
CREATE TABLE IF NOT EXISTS news_items (
  id              VARCHAR(64)  NOT NULL COMMENT '主键：来源+原文URL的sha256前16位',
  title           VARCHAR(500) NOT NULL COMMENT '标题',
  summary         TEXT         NOT NULL DEFAULT '' COMMENT 'AI生成摘要（空串=待摘要worker处理）',
  content         TEXT                  COMMENT '正文快照（截断存储，供离线摘要）',
  category        VARCHAR(20)  NOT NULL COMMENT 'policy/product/invest/tech',
  source_name     VARCHAR(200) NOT NULL COMMENT '来源名称',
  source_url      VARCHAR(1000) NOT NULL COMMENT '原文链接',
  source_type     VARCHAR(20)  NOT NULL COMMENT 'government/investor/company/research',
  published_at    BIGINT       NOT NULL COMMENT '发布时间(ms时间戳)',
  collected_at    BIGINT       NOT NULL COMMENT '采集时间(ms时间戳)',
  companies       JSON                  COMMENT '涉及公司列表(v1.0可空)',
  is_headline     TINYINT      DEFAULT 0 COMMENT '是否头条',
  content_hash    VARCHAR(64)           COMMENT 'SimHash值，用于内容去重',
  industry        VARCHAR(32)           COMMENT 'ai/semiconductor/embodied/other',
  event_id        VARCHAR(64)           COMMENT '所属事件',
  rerank_score    FLOAT                 COMMENT 'Search 相关分',
  authority       INT                   COMMENT 'Search 权威等级',
  has_date        TINYINT      NOT NULL DEFAULT 1 COMMENT '是否有发布时间',
  query_key       VARCHAR(200)          COMMENT '命中的查询主干',
  PRIMARY KEY (id),
  INDEX idx_published_at (published_at),
  INDEX idx_category (category),
  INDEX idx_source_url (source_url(255)),
  INDEX idx_content_hash (content_hash),
  INDEX idx_event_id (event_id),
  INDEX idx_industry (industry)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='新闻条目';

-- ---------- 事件表 ----------
CREATE TABLE IF NOT EXISTS events (
  id                   VARCHAR(64)  NOT NULL,
  industry             VARCHAR(32)  NOT NULL,
  category             VARCHAR(20)  NOT NULL,
  provisional_title    VARCHAR(500) NOT NULL,
  title                VARCHAR(500)          COMMENT '小模型标题，空则仍用 provisional_title',
  summary              TEXT         NOT NULL,
  latest_published_at  BIGINT       NOT NULL,
  first_published_at   BIGINT       NOT NULL,
  report_count         INT          DEFAULT 1,
  lead_rerank          FLOAT        DEFAULT 0,
  centroid             JSON,
  entities             JSON,
  created_at           BIGINT,
  updated_at           BIGINT,
  PRIMARY KEY (id),
  INDEX idx_event_latest (latest_published_at),
  INDEX idx_event_industry (industry)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='事件';

-- ---------- 来源配置表 ----------
CREATE TABLE IF NOT EXISTS sources (
  source_id              VARCHAR(32)  NOT NULL COMMENT '来源ID，如CN-GOV-001',
  source_name            VARCHAR(200) NOT NULL COMMENT '来源名称',
  country                VARCHAR(50)           COMMENT '国家/地区',
  source_type            VARCHAR(20)  NOT NULL COMMENT 'government/investor/company/research',
  priority               VARCHAR(10)  NOT NULL COMMENT 'P0/P1/P2',
  official_url           VARCHAR(500)          COMMENT '官网',
  rss_or_api_url          VARCHAR(1000)         COMMENT 'RSS/搜索/栏目URL',
  crawl_frequency_minutes INT         NOT NULL COMMENT '采集频率(分钟)',
  keywords               TEXT                  COMMENT '|分隔关键词',
  category               VARCHAR(20)           COMMENT '政策/产品/技术/投资',
  sub_category           VARCHAR(50)           COMMENT '子分类',
  requires_login         TINYINT      DEFAULT 0 COMMENT '是否需登录',
  crawl_allowed          TINYINT      DEFAULT 1 COMMENT '是否允许采集',
  crawl_rules            TEXT                  COMMENT '采集规则',
  keyword_rules          TEXT                  COMMENT '关键词规则',
  notes                  TEXT                  COMMENT '备注',
  requires_render        TINYINT      DEFAULT 0 COMMENT '是否需Playwright渲染',
  is_active              TINYINT      DEFAULT 1 COMMENT '是否启用',
  last_crawled_at        BIGINT                COMMENT '最近采集时间',
  created_at             BIGINT                COMMENT '创建时间',
  updated_at             BIGINT                COMMENT '更新时间',
  PRIMARY KEY (source_id),
  INDEX idx_priority (priority),
  INDEX idx_source_type (source_type),
  INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='来源配置';

-- ---------- 采集日志表（监控采集健康度，识别"运行但无数据"假正常） ----------
CREATE TABLE IF NOT EXISTS crawl_logs (
  id              BIGINT       NOT NULL AUTO_INCREMENT,
  source_id       VARCHAR(32)           COMMENT '来源ID',
  started_at      BIGINT                COMMENT '开始时间(ms)',
  finished_at     BIGINT                COMMENT '结束时间(ms)',
  duration_ms     INT                   COMMENT '本次采集耗时(ms)',
  status          VARCHAR(20)           COMMENT 'success/failed/partial',
  pages_fetched   INT          DEFAULT 0 COMMENT '抓取页数',
  new_items       INT          DEFAULT 0 COMMENT '新增条数',
  duplicate_items INT          DEFAULT 0 COMMENT '重复条数',
  retry_count     INT          DEFAULT 0 COMMENT 'HTTP请求累计重试次数',
  error_message   TEXT                  COMMENT '错误信息',
  PRIMARY KEY (id),
  INDEX idx_source_id (source_id),
  INDEX idx_started_at (started_at),
  INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='采集日志';
