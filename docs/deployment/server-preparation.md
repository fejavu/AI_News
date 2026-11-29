# 服务器准备

## 系统

- Linux x86_64（Ubuntu 22.04 LTS 或同类）  
- 建议 ≥ 2 vCPU / 2 GB RAM（启用 fastembed 时内存更宽裕更好）  
- 磁盘：系统盘 + 预留数据库与日志空间  

## 软件

任选其一：

**A. Docker**

- Docker Engine + Compose 插件  

**B. 裸机 Python**

- Python 3.11+  
- MariaDB 10.11+ / MySQL 8  
- （可选）Redis  

## 安全基线

- SSH 密钥登录；禁用密码或限制来源  
- 仅开放 22（或堡垒机）、80/443  
- 应用以非 root 用户运行（Docker 用户命名空间或 systemd `User=`）  
- 定期备份 MySQL 卷  

## 时区

建议 `Asia/Shanghai`（调度器默认此时区）。
