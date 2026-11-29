// 华住会每日签到 · 合体脚本（抓取 + 签到二合一）
// - 被 http-request 触发时（打开华住会 App 点签到）：抓下你的签到请求存起来
// - 被 cron 触发时（每天 00:05）：把存好的请求重放一次完成签到，并弹通知
// 只处理你自己账号的请求，只存本机 Surge 的持久化存储，不上传任何地方。

const KEY = "huazhu_sign_request";
const KEY_BRIDGE = "huazhu_bridge_url";

const isCapture = typeof $request !== "undefined" && $request && $request.url;

if (isCapture) {
  // ---------- 抓取模式 ----------
  const url = $request.url || "";
  const method = $request.method || "GET";

  if (/bridge\/jump/i.test(url)) {
    $persistentStore.write(url, KEY_BRIDGE);
  }

  const isSign =
    /(sign|qiandao|checkin|check-in|attendance|dailysign)/i.test(url) &&
    !/\.(js|css|png|jpg|jpeg|gif|svg|webp|woff2?|ico|map)(\?|$)/i.test(url);

  if (isSign) {
    const headers = {};
    const src = $request.headers || {};
    Object.keys(src).forEach(function (k) {
      if (!/^(host|content-length|connection|accept-encoding)$/i.test(k)) {
        headers[k] = src[k];
      }
    });
    const saved = {
      url: url,
      method: method,
      headers: headers,
      body: $request.body || "",
      time: new Date().toISOString()
    };
    $persistentStore.write(JSON.stringify(saved), KEY);
    $notification.post("华住会签到", "✅ 已抓到签到请求", url.split("?")[0]);
  }

  $done({});
} else {
  // ---------- 签到模式 ----------
  const raw = $persistentStore.read(KEY);

  if (!raw) {
    $notification.post(
      "华住会签到",
      "⚠️ 还没有抓到签到请求",
      "请打开华住会 App，进会员页手动点一次签到，脚本会自动抓取"
    );
    $done();
  } else {
    const req = JSON.parse(raw);
    const options = { url: req.url, headers: req.headers || {}, timeout: 30 };

    function callback(error, response, data) {
      if (error) {
        $notification.post("华住会签到", "❌ 签到请求发送失败", String(error));
      } else {
        const text = (data || "").toString();
        let msg;
        if (/签到成功|获得.*积分|成功.*积分/.test(text)) {
          msg = "✅ 签到成功";
        } else if (/已经签到|已签到|重复签到|今日已签/.test(text)) {
          msg = "☑️ 今天已经签到过了";
        } else if (/登录|登陆|login|unauthor|过期|失效|token/i.test(text)) {
          msg = "⚠️ 登录态可能失效，请打开华住会 App 重新手动签到一次，会自动重新抓取";
        } else {
          msg = "已重放签到请求，接口返回：" + text.slice(0, 120);
        }
        $notification.post("华住会签到", msg, "抓取时间：" + (req.time || "未知"));
      }
      $done();
    }

    if ((req.method || "GET").toUpperCase() === "POST") {
      options.body = req.body || "";
      $httpClient.post(options, callback);
    } else {
      $httpClient.get(options, callback);
    }
  }
}
