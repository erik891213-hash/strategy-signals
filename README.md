# 策略訊號 API（免費靜態版）

每個交易日開盤前更新的台股策略訊號，以 JSON 提供。你用自己的程式下載訊號，再用**自己的券商帳號與金鑰**決定要不要下單。這個服務不會碰你的券商金鑰，也不會替任何人下單。

> 本訊號為策略研究與紙上交易實驗的輸出，不構成投資建議；使用者自行決定是否交易並自負盈虧。

## 網址

基底：`https://erik891213-hash.github.io/strategy-signals/v1`

| 用途 | 網址 |
|---|---|
| 所有策略清單 | `/v1/index.json` |
| 某策略最新訊號 | `/v1/<策略 id>/latest.json` |
| 某策略某天的訊號（存檔） | `/v1/<策略 id>/signals/YYYY-MM-DD.json` |
| 策略規則與參數 | `/v1/<策略 id>/strategy.json` |
| 策略驗證（紙上交易淨值、歷史回測） | `/v1/<策略 id>/validation.json` |

目前的策略：

| id | 名稱 |
|---|---|
| `buyback_drift` | 庫藏股宣告後漂移 |

不需要金鑰，直接 GET 即可。GitHub Pages 有快取，更新後最多約 10 分鐘才會看到新內容。

## 更新時間（台灣時間，交易日）

- 早上 07:30、08:10：產生當天的訊號（`latest.json` 的 `trading_date` 會變成今天）。
- 晚上 18:30、21:00、23:00：記錄模型組合的成交、更新策略驗證。

下單前務必檢查兩件事：`trading_date` 必須是今天，`status` 必須是 `ready`。不要用舊訊號下單。

## 訊號格式（`latest.json`）

```json
{
  "schema": "strategy-signals/v1",
  "strategy": {"id": "buyback_drift", "name": "庫藏股宣告後漂移", "rules_version": "…", "params": {"hold_days": 20, "slots": 20, "stop_loss": -0.08, "rotate_after_days": 10}},
  "trading_date": "2026-12-02",
  "generated_at": "2026-12-02T07:41:10+08:00",
  "status": "ready",
  "entries": [
    {
      "code": "3224", "name": "三顧", "market": "上櫃",
      "event": {"type": "buyback_announcement", "board_date": "2026-12-01", "purpose": "轉讓股份予員工",
                "buyback_price_low": 22.0, "buyback_price_high": 43.0, "planned_shares": 1000000, "period": ["2026-12-02", "2027-02-01"]},
      "action": "buy", "timing": "open",
      "order_hint": {"type": "limit", "price": 32.15, "prev_close": 29.25, "window": "08:30–09:00 開盤集合競價"},
      "exit_rules": {"hold_days": 20, "planned_exit_date": "2026-12-31", "exit_timing": "close", "stop_loss": -0.08},
      "model_portfolio_action": "未買（模型組合格數已滿）"
    }
  ],
  "model_portfolio": {"slots": 20, "holdings_count": 20, "exits": [{"code": "…", "reason": "停損", "timing": "open"}]},
  "disclaimer": "…"
}
```

欄位說明：

| 欄位 | 說明 |
|---|---|
| `entries` | 今天開盤可以進場的**每一件**事件。不受模型組合格數限制，你可以依自己的資金決定要買幾件 |
| `order_hint.price` | 前一交易日收盤的漲停價。以這個價格限價參加開盤集合競價，實際成交在開盤價；開盤一字漲停就不會成交 |
| `exit_rules` | 出場規則。持有 `hold_days` 個交易日後收盤賣出；收盤跌破**你自己的進場價** × (1 + `stop_loss`) 時，隔天開盤賣出 |
| `model_portfolio` | 策略驗證用的模型組合（固定資金與格數的紙上交易）當天的動作。**每個人的持股不同**，這只用來參考與驗證，不代表你的部位 |
| `rules_version` | 規則或參數一改就會變。你的程式可以檢查這個值，發現規則變了就先暫停 |

## 範例程式

[`examples/signal_client.py`](examples/signal_client.py)：下載訊號、依自己的資金算股數，並示範在哪裡接自己的券商。只用 Python 標準函式庫，預設是演練模式，不會送出委託。

```
python examples/signal_client.py --capital 3000000 --slots 30
```

## 注意

- 零股不能參加開盤集合競價，要在盤中零股時段另外處理，成交價會不同。
- 歷史回測與紙上交易的條件、限制寫在 `validation.json` 的 `basis` 欄位。
- 券商金鑰只放在你自己的環境，不要寫進程式碼或上傳到任何地方。
