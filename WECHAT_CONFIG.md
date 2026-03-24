# 微信公众号配置

## 凭证信息

请在下方填写你的微信公众号凭证：

```powershell
# 设置环境变量（临时，仅当前会话）
$env:WECHAT_APPID = "你的AppID"
$env:WECHAT_SECRET = "你的AppSecret"

# 或设置为永久环境变量
[System.Environment]::SetEnvironmentVariable('WECHAT_APPID', '你的AppID', 'User')
[System.Environment]::SetEnvironmentVariable('WECHAT_SECRET', '你的AppSecret', 'User')
```

## 获取凭证步骤

1. 登录 [微信公众号平台](https://mp.weixin.qq.com/)
2. 进入「设置与开发」→「基本配置」
3. 获取 **AppID** 和 **AppSecret**
4. 将服务器 IP 加入 IP 白名单

## 查看当前 IP

访问 https://ifconfig.me 获取你的公网 IP

## 使用示例

```bash
# 发布文章
node C:\Users\Administrator\.agents\skills\wechat-auto-publish\scripts\publish.js --title "文章标题" --content "@D:\path\to\article.md"
```

---

**⚠️ 注意事项：**
- 需要认证服务号才能使用 API
- AppSecret 不要泄露给他人
- IP 白名单必须配置正确
