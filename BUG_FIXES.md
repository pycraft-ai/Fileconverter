# FileConverter 项目 Bug 修复总结

## 修复时间
2026-05-16

## 修复的 Bug 列表

### 🔴 严重 Bug（已全部修复）

#### 1. ✅ 前端模式切换逻辑错误
**文件**: `templates/index.html`  
**问题**: 在模式改变前获取的是新选中的模式而非旧模式，导致文件清空判断失效  
**修复**: 
- 在模式切换前先保存两个 input 的文件列表
- 简化逻辑，只要有旧文件就提示并清空
- 移除了错误的 prevInputType 判断

#### 2. ✅ 缺少文件类型验证
**文件**: `routes/converter.py`  
**问题**: 用户可以上传任意格式的文件，没有验证是否与选择的模式匹配  
**修复**:
- 添加 `allowed_file()` 函数检查文件扩展名
- 在单文件、多文件、目录模式下都进行验证
- 返回友好的错误提示

#### 3. ✅ CSV/Excel 转换时 index_col=0 导致数据丢失
**文件**: `converter/converter_engine.py`  
**问题**: 强制将第一列作为索引，可能导致数据错位  
**修复**:
- `csv_to_excel`: 移除 `index_col=0`，添加 `index=False`
- `excel_to_csv`: 移除 `index_col=0`，添加 `index=False`
- 保留原始数据结构

#### 4. ✅ Session remaining_times 更新逻辑有误
**文件**: `routes/converter.py`  
**问题**: 当 login_type 为 'time' 时使用旧值，数据不一致  
**修复**:
- 转换成功后重新从数据库获取用户信息
- 使用最新的 remaining_times 更新 session
- 确保数据一致性

#### 5. ✅ 图片排序问题（字符串排序）
**文件**: `converter/converter_engine.py`  
**问题**: 字符串排序导致 1.jpg, 10.jpg, 2.jpg 的错误顺序  
**修复**:
- 在 `image_to_pdf` 和 `img_to_ppt` 中添加自然排序
- 使用正则表达式分割数字和文本
- 正确排序：1.jpg, 2.jpg, 10.jpg

#### 6. ✅ PDF 转图片后 ZIP 打包缺少错误处理
**文件**: `routes/converter.py`  
**问题**: 空目录会创建空 ZIP，没有检查文件是否写入  
**修复**:
- 检查是否有生成的图片文件
- 验证 ZIP 文件是否创建成功且非空
- 添加异常处理和错误提示

#### 7. ✅ 数据库连接池可能泄漏
**文件**: `database/db_manager.py`  
**问题**: 异常情况下事务未回滚，连接可能泄漏  
**修复**:
- 在所有写操作（register, update, block, increase, decrease）的 except 块中添加 `conn.rollback()`
- 确保事务完整性
- 防止脏数据

#### 8. ✅ 调试代码未清理
**文件**: `routes/converter.py`  
**问题**: 大量 print 调试语句影响性能和日志  
**修复**:
- 移除所有 "调试 -" 开头的 print 语句
- 保留必要的错误日志
- 代码更简洁

#### 9. ✅ Bootstrap Toast API 使用不一致
**文件**: `templates/index.html`  
**问题**: Bootstrap 5 中 alert('close') 后需要手动移除 DOM  
**修复**:
- 在 close 后添加 `$alert.remove()`
- 确保 DOM 元素被完全清除
- 防止内存泄漏

#### 10. ✅ 缺少文件大小限制检查
**文件**: `routes/converter.py`  
**问题**: 虽然配置有 MAX_CONTENT_LENGTH，但没有在转换前检查  
**修复**:
- 在文件上传后检查大小（最大 50MB）
- 使用 seek/tell 获取文件大小
- 重置文件指针避免影响后续读取

#### 11. ✅ OCR 识别缺少超时控制
**文件**: `converter/converter_engine.py`  
**问题**: OCR 处理可能非常耗时，没有超时机制  
**修复**:
- 在 `pdf_ocr` 和 `image_ocr` 中添加 signal.alarm 超时控制
- 设置 60 秒超时
- Windows 系统跳过（不支持 signal.alarm）
- 超时后返回 False 而不是阻塞

## 次要改进

### 12. ✅ 导入语句优化
**文件**: `routes/converter.py`  
- 将 `re`, `zipfile`, `datetime` 移到文件顶部
- 移除函数内部的重复 import

### 13. ✅ 错误提示优化
- 所有文件验证失败都返回具体的错误信息
- 用户能清楚知道哪里出了问题

## 测试建议

### 功能测试
1. **文件上传测试**
   - 上传正确格式的文件（应该成功）
   - 上传错误格式的文件（应该被拒绝）
   - 上传超大文件（>50MB，应该被拒绝）

2. **模式切换测试**
   - 选择模式 → 上传文件 → 切换模式（应该提示清空）
   - 切换模式后重新上传文件

3. **转换测试**
   - 测试所有 10 种转换模式
   - 特别是图片转 PDF/PPT 的排序是否正确
   - CSV/Excel 转换是否保留完整数据

4. **次数扣减测试**
   - 使用 times 登录模式
   - 执行转换后检查剩余次数是否正确更新
   - 刷新页面确认 session 同步

5. **OCR 超时测试**
   - 上传大型 PDF 或多张图片
   - 确认 60 秒后会超时返回

### 边界测试
1. 上传空文件
2. 上传损坏的 PDF/图片
3. 并发多个用户上传
4. 数据库连接断开重连

## 注意事项

1. **Windows 兼容性**: OCR 超时控制在 Windows 上不生效（signal.alarm 不支持），如需支持需要使用 threading.Timer 或其他方案

2. **密码安全**: 当前使用 SHA256 + salt，建议未来升级为 bcrypt 或 argon2

3. **生产环境**: 
   - 移除所有 print 语句，改用 logging
   - 配置合适的日志级别
   - 启用 HTTPS
   - 设置更强的 SECRET_KEY

4. **性能优化**:
   - 考虑使用 Celery 异步处理大文件转换
   - 添加转换队列
   - 实现进度回调

## 已修复的文件清单

1. ✅ `routes/converter.py` - 主要业务逻辑
2. ✅ `templates/index.html` - 前端交互
3. ✅ `converter/converter_engine.py` - 转换引擎
4. ✅ `database/db_manager.py` - 数据库管理

## 下一步建议

1. 添加单元测试
2. 集成日志系统（logging）
3. 升级密码哈希算法
4. 添加速率限制（防刷）
5. 实现文件自动清理（定时删除旧文件）
6. 添加转换历史记录
7. 支持更多文件格式

---

**修复完成时间**: 2026-05-16  
**修复人**: AI Assistant  
**状态**: ✅ 全部修复完成
