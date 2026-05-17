# IP访问分析与封禁功能说明

## 功能概述

本系统新增了完整的IP访问监控、分析和封禁功能，帮助你有效防止恶意攻击和滥用。

## 主要功能

### 1. IP访问记录
- **自动记录**：系统会自动记录每次HTTP请求的详细信息
- **记录内容**：
  - IP地址
  - 请求URL
  - 请求方法（GET/POST等）
  - User-Agent
  - Referer
  - 状态码
  - 响应时间
  - 访问时间

### 2. IP统计分析
- **实时统计**：查看指定时间范围内的访问数据
- **统计指标**：
  - 总访问量
  - 独立IP数量
  - 已封禁IP数量
- **可视化图表**：使用时间线图表展示访问趋势
- **TOP 50排行**：显示访问最频繁的IP地址

### 3. IP封禁管理
- **快速封禁**：一键封禁可疑IP
- **封禁配置**：
  - 可设置封禁原因
  - 支持临时封禁（设置天数）或永久封禁
- **批量解封**：随时解封已封禁的IP
- **实时生效**：被封禁的IP会立即被拒绝访问

### 4. 安全防护
- **请求前检查**：每个请求都会先检查IP是否在黑名单中
- **代理支持**：正确识别通过代理访问的真实IP
- **异步日志**：使用异步方式记录日志，不影响响应速度

## 使用方法

### 访问IP分析页面

1. 以管理员身份登录系统
2. 在管理面板点击"IP分析"按钮
3. 或直接访问：`http://your-domain/admin/ip_analysis`

### 查看统计数据

1. 在IP分析页面，可以选择不同的时间范围：
   - 最近1小时
   - 最近6小时
   - 最近12小时
   - 最近24小时
   - 最近48小时
   - 最近72小时
   - 最近7天

2. 页面会显示：
   - 三个统计卡片（总访问量、独立IP数、已封禁IP数）
   - 访问趋势图（按小时统计）
   - IP访问排行榜（TOP 50）
   - 已封禁IP列表

### 封禁IP

**方法一：从IP排行榜封禁**
1. 在"IP访问排行 TOP 50"表格中找到要封禁的IP
2. 点击该行的"封禁"按钮
3. 在弹出的对话框中：
   - 填写封禁原因（可选）
   - 设置封禁天数（留空表示永久封禁）
4. 点击"确认封禁"

**方法二：手动封禁**
可以通过数据库直接添加封禁记录，或使用API接口

### 解封IP

1. 在"已封禁IP列表"中找到要解封的IP
2. 点击"解封"按钮
3. 确认操作后，该IP将立即恢复访问权限

## 技术实现

### 数据库表结构

#### ip_access_logs（IP访问日志表）
```sql
CREATE TABLE ip_access_logs (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    ip_address      VARCHAR(45) NOT NULL,
    request_url     VARCHAR(500),
    request_method  VARCHAR(10),
    user_agent      TEXT,
    referer         VARCHAR(500),
    access_time     DATETIME DEFAULT CURRENT_TIMESTAMP,
    status_code     INT,
    response_time   FLOAT,
    INDEX idx_ip (ip_address),
    INDEX idx_access_time (access_time)
);
```

#### ip_blacklist（IP黑名单表）
```sql
CREATE TABLE ip_blacklist (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    ip_address      VARCHAR(45) UNIQUE NOT NULL,
    reason          TEXT,
    blocked_by      VARCHAR(50),
    blocked_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at      DATETIME,
    is_active       BOOLEAN DEFAULT TRUE,
    INDEX idx_ip (ip_address),
    INDEX idx_active (is_active)
);
```

### Flask中间件

系统在 `app.py` 中添加了两个中间件：

1. **before_request**：请求前处理
   - 获取真实IP地址（支持代理）
   - 检查IP是否在黑名单中
   - 如果被封禁，返回403错误

2. **after_request**：请求后处理
   - 计算响应时间
   - 异步记录访问日志到数据库
   - 不阻塞正常响应

## 安全建议

### 1. 监控异常访问
- 定期检查IP访问排行榜
- 关注访问频率异常的IP
- 注意短时间内大量请求的IP

### 2. 合理设置封禁策略
- 对于明显的攻击行为，可以永久封禁
- 对于可疑但未确定的IP，建议临时封禁（如7天、30天）
- 封禁时务必填写原因，便于后续审计

### 3. 定期清理日志
- 访问日志会随着时间增长而变大
- 建议定期清理旧日志（如保留30天或90天）
- 可以使用以下SQL清理：
```sql
DELETE FROM ip_access_logs 
WHERE access_time < DATE_SUB(NOW(), INTERVAL 90 DAY);
```

### 4. 结合其他安全措施
- 启用HTTPS加密传输
- 设置合理的请求频率限制
- 使用Web应用防火墙（WAF）
- 定期备份数据库

## API接口

### 封禁IP
```
POST /admin/block_ip
参数：
- ip_address: IP地址（必填）
- reason: 封禁原因（可选）
- expire_days: 封禁天数（可选，留空为永久）
```

### 解封IP
```
POST /admin/unblock_ip
参数：
- ip_address: IP地址（必填）
```

### 获取IP统计数据
```
GET /admin/ip_analysis?hours=24
参数：
- hours: 统计时间范围（小时），默认24
```

## 常见问题

### Q1: 为什么有些IP显示的是内网地址？
A: 这可能是因为你使用了反向代理（如Nginx）。系统会通过 `X-Forwarded-For` 头获取真实IP。确保你的代理服务器正确设置了这个头部。

### Q2: 封禁IP后多久生效？
A: 立即生效。被封禁的IP在下一次请求时就会被拒绝。

### Q3: 如何防止误封？
A: 
- 封禁前仔细查看该IP的访问记录
- 优先使用临时封禁而非永久封禁
- 保持沟通渠道畅通，方便用户申诉

### Q4: 日志会不会占用太多空间？
A: 
- 每条日志记录大约几百字节
- 建议定期清理旧日志
- 可以设置定时任务自动清理

### Q5: 能否批量封禁IP？
A: 当前版本支持单个IP封禁。如需批量封禁，可以直接操作数据库或通过脚本调用API。

## 更新日志

### v1.0 (2026-05-17)
- ✅ 新增IP访问记录功能
- ✅ 新增IP统计分析页面
- ✅ 新增IP封禁/解封功能
- ✅ 新增访问趋势可视化图表
- ✅ 新增IP访问排行榜
- ✅ 自动检测并拦截黑名单IP
